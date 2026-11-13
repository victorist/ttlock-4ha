"""TTLock BLE Passcode Manager — кастомный сервис управления PIN-кодами.

Этот компонент добавляет сервисы для создания, просмотра и удаления PIN-кодов
в замках TTLock напрямую через BLE, используя инфраструктуру ha-ttlock-ble.

Сервисы:
  - ttlock_ble_passcode.add_passcode
  - ttlock_ble_passcode.get_passcodes
  - ttlock_ble_passcode.delete_passcode

Требования:
  - ha-ttlock-ble установлен и настроен
  - Замки добавлены с Admin Key (для изменения PIN-кодов)
"""

from __future__ import annotations

import datetime as dt
import logging

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
import homeassistant.helpers.config_validation as cv

DOMAIN = "ttlock_ble_passcode"
TTLOCK_BLE_DOMAIN = "ttlock_ble"

_LOGGER = logging.getLogger(__name__)

SERVICE_ADD_PASSCODE = "add_passcode"
SERVICE_GET_PASSCODES = "get_passcodes"
SERVICE_DELETE_PASSCODE = "delete_passcode"

# --- Service schemas ---
# cv.entity_ids принимает и одну строку (из скриптов), и список entity_id
# (так их передаёт UI/Dev Tools через target) — нормализует всё к списку.
SCHEMA_ADD_PASSCODE = vol.Schema(
    {
        vol.Required("entity_id"): cv.entity_ids,
        vol.Required("passcode"): vol.All(str, vol.Length(min=4, max=9)),
        vol.Optional("name", default=""): str,
        vol.Required("start_time"): str,
        vol.Required("end_time"): str,
    }
)

SCHEMA_GET_PASSCODES = vol.Schema(
    {
        vol.Required("entity_id"): cv.entity_ids,
    }
)

SCHEMA_DELETE_PASSCODE = vol.Schema(
    {
        vol.Required("entity_id"): cv.entity_ids,
        vol.Required("passcode"): vol.All(str, vol.Length(min=4, max=9)),
    }
)


def _parse_datetime(value: str) -> dt.datetime:
    """Разбирает дату из строки YYYY-MM-DD HH:MM[:SS], ISO или ДД.ММ.ГГГГ."""
    if isinstance(value, dt.datetime):
        return value
    text = str(value).strip()
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M",  # ISO без секунд — так отдаёт selector datetime
        "%d.%m.%Y %H:%M:%S",
        "%d.%m.%Y %H:%M",
    ):
        try:
            return dt.datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise ValueError(f"Не удалось распознать дату: {value!r}")


def _to_sdk_time(d: dt.datetime) -> str:
    """Конвертирует datetime в формат SDK TTLock: YYMMDDHHmm."""
    return d.strftime("%y%m%d%H%M")


def _get_connection(hass: HomeAssistant, entity_id: str):
    """Находит TtlockBleConnection для указанного entity_id замка.

    Возвращает TtlockBleConnection или поднимает ServiceValidationError.
    """
    ent_reg = er.async_get(hass)
    entry_data = ent_reg.async_get(entity_id)
    if entry_data is None:
        raise ServiceValidationError(
            f"Сущность {entity_id!r} не найдена в реестре HA"
        )

    config_entry_id = entry_data.config_entry_id
    if config_entry_id is None:
        raise ServiceValidationError(
            f"Сущность {entity_id!r} не привязана к config entry"
        )

    config_entry = hass.config_entries.async_get_entry(config_entry_id)
    if config_entry is None or config_entry.domain != TTLOCK_BLE_DOMAIN:
        raise ServiceValidationError(
            f"Сущность {entity_id!r} не принадлежит интеграции {TTLOCK_BLE_DOMAIN!r}"
        )

    runtime_data = config_entry.runtime_data
    if runtime_data is None:
        raise ServiceValidationError(
            "Интеграция ttlock_ble не инициализирована. Проверьте её статус."
        )

    # runtime_data.virtual_keys — список VirtualKey (один per config entry)
    # runtime_data.connections  — dict[lockMac, TtlockBleConnection]
    virtual_keys = getattr(runtime_data, "virtual_keys", [])
    connections = getattr(runtime_data, "connections", {})

    if not virtual_keys:
        raise ServiceValidationError(
            f"Нет ключей (VirtualKey) в интеграции для {entity_id!r}"
        )

    key = virtual_keys[0]
    connection = connections.get(key.lockMac)

    if connection is None:
        raise ServiceValidationError(
            f"Не найдено BLE-соединение для замка {key.lockMac}"
        )

    return key, connection


async def _async_add_passcode_via_connection(connection, code: str, start_sdk: str, end_sdk: str) -> None:
    """Добавить PIN через TtlockBleConnection — повторяет паттерн _async_run_command."""
    from ttlock_ble import TTLockClient, TTLockError  # noqa: PLC0415
    from ttlock_ble.constants import KeyboardPwdType  # noqa: PLC0415

    # Используем внутренние механизмы connection в точности как это делает сам connection.py:
    # _lock -> _async_ensure_connected_locked -> client.add_passcode
    async with connection._lock:  # noqa: SLF001
        client = await connection._async_ensure_connected_locked()  # noqa: SLF001
        if client is None:
            raise HomeAssistantError("Замок недоступен по BLE")
        try:
            await client.add_passcode(
                code,
                pwd_type=KeyboardPwdType.PERIOD,
                start_date=start_sdk,
                end_date=end_sdk,
            )
        except TTLockError as exc:
            await connection._async_disconnect_locked()  # noqa: SLF001
            raise HomeAssistantError(f"Ошибка BLE при добавлении PIN: {exc}") from exc
        except Exception as exc:  # noqa: BLE001
            await connection._async_disconnect_locked()  # noqa: SLF001
            raise HomeAssistantError(f"Ошибка BLE при добавлении PIN: {exc}") from exc


async def _async_delete_passcode_via_connection(connection, code: str) -> None:
    """Удалить PIN через TtlockBleConnection."""
    from ttlock_ble import TTLockError  # noqa: PLC0415
    from ttlock_ble.constants import KeyboardPwdType  # noqa: PLC0415

    async with connection._lock:  # noqa: SLF001
        client = await connection._async_ensure_connected_locked()  # noqa: SLF001
        if client is None:
            raise HomeAssistantError("Замок недоступен по BLE")
        try:
            # PERIOD — для временных кодов, которые мы создаём через этот компонент
            await client.delete_passcode(code, pwd_type=KeyboardPwdType.PERIOD)
        except TTLockError as exc:
            await connection._async_disconnect_locked()  # noqa: SLF001
            raise HomeAssistantError(f"Ошибка BLE при удалении PIN: {exc}") from exc
        except Exception as exc:  # noqa: BLE001
            await connection._async_disconnect_locked()  # noqa: SLF001
            raise HomeAssistantError(f"Ошибка BLE при удалении PIN: {exc}") from exc


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Регистрация компонента и его сервисов."""

    async def handle_add_passcode(call: ServiceCall) -> dict:
        """Добавить PIN-код в замок через BLE."""
        data = SCHEMA_ADD_PASSCODE(dict(call.data))
        entity_ids = data["entity_id"]
        passcode = data["passcode"]
        name = data.get("name", "")
        start_str = data["start_time"]
        end_str = data["end_time"]

        try:
            start_dt = _parse_datetime(start_str)
            end_dt = _parse_datetime(end_str)
        except ValueError as exc:
            raise ServiceValidationError(str(exc)) from exc

        start_sdk = _to_sdk_time(start_dt)
        end_sdk = _to_sdk_time(end_dt)

        for entity_id in entity_ids:
            _LOGGER.info(
                "add_passcode: entity=%s code=%s name=%r start=%s end=%s",
                entity_id, passcode, name, start_sdk, end_sdk,
            )

            _key, connection = _get_connection(hass, entity_id)

            await _async_add_passcode_via_connection(connection, passcode, start_sdk, end_sdk)

            _LOGGER.info("PIN %s добавлен в замок %s", passcode, entity_id)

        return {"success": True, "passcode": passcode, "entity_id": entity_ids}

    async def handle_get_passcodes(call: ServiceCall) -> dict:
        """Получить список PIN-кодов из памяти замка через BLE."""
        data = SCHEMA_GET_PASSCODES(dict(call.data))
        entity_ids = data["entity_id"]

        result_list: list[dict] = []
        for entity_id in entity_ids:
            _LOGGER.info("get_passcodes: entity=%s", entity_id)

            _key, connection = _get_connection(hass, entity_id)

            # async_get_passcodes уже есть в TtlockBleConnection (connection.py строка 305)
            passcode_entries = await connection.async_get_passcodes()

            if passcode_entries is None:
                raise HomeAssistantError(
                    f"Замок {entity_id} недоступен по BLE или отклонил запрос (нет Admin Key)"
                )

            for entry in passcode_entries:
                item: dict = {}
                # PasscodeEntry атрибуты из SDK
                for attr in ("passcode", "new_passcode", "type", "pwd_type", "start_date", "end_date"):
                    val = getattr(entry, attr, None)
                    if val is not None:
                        item[attr] = str(val) if not isinstance(val, str) else val
                # Нормализуем имя поля типа
                if "pwd_type" in item and "type" not in item:
                    item["type"] = _type_name(item["pwd_type"])
                result_list.append(item)

        return {"passcodes": result_list, "count": len(result_list)}

    async def handle_delete_passcode(call: ServiceCall) -> dict:
        """Удалить PIN-код из замка через BLE."""
        data = SCHEMA_DELETE_PASSCODE(dict(call.data))
        entity_ids = data["entity_id"]
        passcode = data["passcode"]

        for entity_id in entity_ids:
            _LOGGER.info("delete_passcode: entity=%s code=%s", entity_id, passcode)

            _key, connection = _get_connection(hass, entity_id)

            await _async_delete_passcode_via_connection(connection, passcode)

            _LOGGER.info("PIN %s удалён из замка %s", passcode, entity_id)

        return {"success": True, "passcode": passcode, "entity_id": entity_ids}

    # --- Регистрация сервисов ---
    hass.services.async_register(
        DOMAIN,
        SERVICE_ADD_PASSCODE,
        handle_add_passcode,
        schema=SCHEMA_ADD_PASSCODE,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_PASSCODES,
        handle_get_passcodes,
        schema=SCHEMA_GET_PASSCODES,
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_DELETE_PASSCODE,
        handle_delete_passcode,
        schema=SCHEMA_DELETE_PASSCODE,
        supports_response=SupportsResponse.OPTIONAL,
    )

    _LOGGER.info(
        "TTLock BLE Passcode Manager запущен. Зарегистрированы сервисы: "
        "%s.%s, %s.%s, %s.%s",
        DOMAIN, SERVICE_ADD_PASSCODE,
        DOMAIN, SERVICE_GET_PASSCODES,
        DOMAIN, SERVICE_DELETE_PASSCODE,
    )
    return True


def _type_name(pwd_type: int | str) -> str:
    """Возвращает человекочитаемое название типа PIN-кода."""
    try:
        return {1: "permanent", 2: "erase", 3: "period", 5: "circle"}.get(
            int(pwd_type), f"type_{pwd_type}"
        )
    except (TypeError, ValueError):
        return str(pwd_type)
