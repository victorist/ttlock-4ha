# TTLock BLE — локальное управление PIN-кодами

Адаптация проекта для работы через интеграцию **ha-ttlock-ble** (BLE Proxy на ESP32) без использования облака TTLock.

## Структура файлов

```
ttlock_ble/
├── README.md                   # Эта документация
├── ble_script.yaml             # Скрипт создания PIN-кода (BLE)
├── ble_list_script.yaml        # Скрипт просмотра списка PIN-кодов (BLE)
├── ble_delete_script.yaml      # Скрипт удаления истёкших PIN-кодов (BLE)
├── ble_card.yaml               # Карточка создания PIN (для дашборда)
├── ble_passcodes_card.yaml     # Карточка просмотра PIN-кодов
├── ble_delete_card.yaml        # Карточка удаления истёкших PIN-кодов
└── custom_component/           # Кастомный компонент HA для BLE PIN-сервисов
    ├── __init__.py             # Основной файл компонента
    ├── manifest.json           # Манифест компонента
    └── services.yaml           # Описание предоставляемых сервисов
```

## Как это работает

```
Замок TTLock ←──BLE──→ ESP32 BLE Proxy ←──WiFi──→ Home Assistant
                                                          │
                                                    ttlock_ble_passcode
                                                    (кастомный компонент)
                                                          │
                                                    YAML Scripts
                                                    (ble_script.yaml и др.)
```

1. **`ha-ttlock-ble`** — уже установленная интеграция, управляет lock/unlock через BLE
2. **`ttlock_ble_passcode`** — кастомный компонент (из папки `custom_component/`), добавляет сервисы для PIN-кодов
3. **YAML-скрипты** — вызывают сервисы кастомного компонента

## Шаг 1: Установка кастомного компонента

Скопируй папку `custom_component/` как `ttlock_ble_passcode` в директорию `custom_components/` Home Assistant:

```bash
# Пример пути для Home Assistant OS / Supervised:
cp -r /config/custom_components/ttlock_ble_passcode/ custom_component/

# Или вручную скопируй три файла в:
# /config/custom_components/ttlock_ble_passcode/__init__.py
# /config/custom_components/ttlock_ble_passcode/manifest.json
# /config/custom_components/ttlock_ble_passcode/services.yaml
```

### Добавить в `configuration.yaml`:

```yaml
ttlock_ble_passcode:
```

Перезапусти Home Assistant.

## Шаг 2: Добавление скриптов в HA

Добавь в файл `scripts.yaml`:

```yaml
sozdat_pin_kod_ttlock_ble:
  !include ttlock_ble/ble_script.yaml

ttlock_ble_pokazat_spisok_pin_kodov:
  !include ttlock_ble/ble_list_script.yaml

ttlock_ble_udalit_istekshie_pin_kody:
  !include ttlock_ble/ble_delete_script.yaml
```

Затем перезагрузи скрипты: **Инструменты разработчика → YAML → Перезагрузить скрипты**.

## Шаг 3: Добавление карточек дашборда

Добавь карточки из файлов `ble_card.yaml`, `ble_passcodes_card.yaml`, `ble_delete_card.yaml` через Lovelace Dashboard → Edit → Add Card → Manual.

## Что изменилось по сравнению с облачной версией

| | Облачная (`ttlock/`) | BLE (`ttlock_ble/`) |
|--|--|--|
| Замок | `integration: ttlock` | `integration: ttlock_ble` |
| Создание PIN | `ttlock.create_passcode` | `ttlock_ble_passcode.add_passcode` |
| Список PIN | `ttlock.list_passcodes` | `ttlock_ble_passcode.get_passcodes` |
| Удаление | `ttlock.delete_passcode` + ID | `ttlock_ble_passcode.delete_passcode` + код |
| Задержки | 20 сек (облако) | 10 сек (BLE прямой) |
| Облако | Требуется | Не используется |

## Важное ограничение

Через BLE видны только **Custom Passcode** (те, что физически записаны в память замка):
- ✅ Period Passcode (с датами начала/конца)
- ✅ Permanent Passcode
- ✅ Circle Passcode (циклические)
- ❌ Random Timed Passcode (алгоритмические) — не хранятся в замке, только в облаке

Это значит, что если до перехода на BLE создавались Random Timed Passcode через приложение TTLock, они не будут видны в BLE-списке. Новые коды, созданные через этот скрипт, будут Custom Period Passcode и будут видны.

## Требования

- Home Assistant с интеграцией `ha-ttlock-ble` (HACS)
- ESP32 BLE Proxy в зоне видимости замков
- Замки добавлены с **Admin Key** (нужен для создания/удаления PIN-кодов)
