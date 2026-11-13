# Исправления в ttlock_ble (FIX)

## Причина ошибки

`Не удалось выполнить действие script/sozdat_pin_kod_ttlock_ble. not a valid option at 'data'`

В `ble_script.yaml` во всех четырёх вызовах сервиса `ttlock_ble_passcode.add_passcode`
поля передавались во вложенном блоке `data:` внутри `data:`:

```yaml
# БЫЛО (неправильно):
- action: ttlock_ble_passcode.add_passcode
  data:
    entity_id: "{{ lock_entity }}"
    data:                  # ← лишний уровень вложенности
      passcode: ...
      start_time: ...
```

Схема сервиса (`SCHEMA_ADD_PASSCODE` в `custom_component/__init__.py`) ожидает
`passcode`, `name`, `start_time`, `end_time` **напрямую в `data`**, а лишний ключ
`data` запрещён. Валидация данных вызова падает (vol.Invalid), и — важный нюанс HA —
`continue_on_error: true` такие ошибки **не глотает**: они считаются ошибками
конфигурации, а не рантайма. Скрипт обрывается на первом же `add_passcode`
(шаг 3в), поэтому вы видите ошибку ещё до обращения к замку.

Тот же паттерн (вложенный `data` → «not a valid option at 'data'») документирован
в issue home-assistant/core#123558.

## Что исправлено

### 1. `ble_script.yaml` — 4 вызова add_passcode расплющены

```yaml
# СТАЛО (правильно):
- action: ttlock_ble_passcode.add_passcode
  continue_on_error: true
  data:
    entity_id: "{{ lock_entity }}"
    passcode: "{{ target_pin }}"
    name: "{{ passcode_name }}"
    start_time: "{{ formatted_start_time }}"
    end_time: "{{ formatted_end_time }}"
```

Исправлены: основной замок (шаг 3в), Подъезд 1, Подъезд 2, Калитка.

### 2. `custom_component/__init__.py` — устойчивость сервиса

- `entity_id` теперь принимается и как строка, и как список (`cv.entity_ids`):
  при вызове сервиса из Dev Tools / UI через target-пикер HA кладёт в данные
  **список**, и старая схема с `cv.entity_id` падала бы следующим.
- `_parse_datetime`: добавлены форматы ISO без секунд (`2026-11-09T14:30` —
  именно так отдаёт `selector: datetime`) и ДД.ММ.ГГГГ.
- `_type_name`: защита от нечисловых значений `pwd_type` (enum из SDK).

## Установка

1. Замените `ble_script.yaml` в `/config/ttlock_ble_x/` (или обновите скрипт в UI).
2. Замените файлы в `/config/custom_components/ttlock_ble_passcode/` и перезапустите HA.
3. Перезагрузите скрипты: Инструменты разработчика → YAML → Перезагрузить скрипты.
