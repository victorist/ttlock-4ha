# Анализ миграции TTlock → TTlock BLE
## Ключевые различия API
### Облачная интеграция (`ttlock`)

| Сервис | Описание |
| - | - |
| `ttlock.create_passcode` | Создание PIN через облако |
| `ttlock.list_passcodes` | Список PIN через облако |
| `ttlock.delete_passcode` | Удаление PIN через облако |

### BLE интеграция (`ttlock_ble`)

Текущая версия `ha-ttlock-ble` НЕ предоставляет сервисов PIN-кодов.

Только:

- `lock / unlock` — через BLE
- `switch.sound` — включить/выключить звук
- События, батарея, сенсоры

### Python SDK поддерживает BLE PIN-коды!


SDK `ttlock-ble` имеет команды:

- `get_passcodes` (CMD 0x07) — чтение кодов из памяти замка
- `payload_passcode_add` (COMM_MANAGE_KEYBOARD_PASSWORD) — добавление кода

### Важное ограничение `get_passcode`!
Из кода `passcode_list.py`:
```
"this query does NOT surface every passcode active on the lock"
```
Причина: По BLE видны только `Custom Timed Passcode` — коды, физически записанные в флеш замка. `Random Timed Passcode` (генерируемые облаком) хранятся как алгоритм, а не в памяти — через BLE их не видно.

### Поддерживаемые типы через BLE

| Тип | Облако | BLE |
| --- | --- | --- |
| Custom Timed Passcode | ✅ | ✅ |
| Permanent Passcode | ✅ | ✅ |
| Cyclic Passcode | ✅ | ✅ |
| Random Timed Passcode | ✅ | ❌ |

### Стратегия адаптации

#### Вариант A: Кастомные HA сервисы (рекомендуется)
Создать `python_script` в HA, который вызывает SDK напрямую через BLE:
``` yaml

# configuration.yaml
python_script:
```
ИЛИ создать `shell_command` с Python-скриптом.

#### Вариант B: AppDaemon
Написать AppDaemon приложение, которое:

1) Слушает вызовы событий HA
2) Использует ttlock-ble Python SDK напрямую
3) Возвращает результат через HA events

#### Вариант C: Расширить ha-ttlock-ble
Форк репозитория + добавить `services.yaml` и файлы сервисов для:

- `ttlock_ble.add_passcode`
- `ttlock_ble.get_passcodes`
- `ttlock_ble.delete_passcode`

### Идентификаторы TTlock BLE сущностей

Домен: `ttlock_ble`

Формат `entity_id`: `lock.<alias>` (тот же, что облачный `ttlock!`)

Для фильтрации в selector нужно использовать:

``` yaml
entity:
  filter:
    - integration: ttlock_ble
      domain: lock
```

## Немедленно доступные адаптации
Без кастомных сервисов уже можно:

1) Открыть/закрыть замок → `lock.lock` / `lock.unlock` (те же сервисы HA)
2) Звук → `switch.turn_on` / `switch.turn_off` для `switch.<alias>_sound`
3) Проверить доступность → `states(entity_id) not in ['unavailable', 'unknown']`

Это значит что основная логика распределения PIN-кодов (ветки 1xx/2xx) и Browser Mod уведомления могут остаться теми же.

Изменить нужно только:

- Фильтр selector: `ttlock` → `ttlock_ble`
- Вызов сервиса создания PIN
- Вызов сервиса просмотра списка PIN
- Вызов сервиса удаления PIN