# TTLock BLE — локальное управление PIN-кодами

Адаптация проекта для работы через интеграцию **ttlock-ble** (BLE Proxy на ESP32) без использования облака TTLock.

> 🌐 English version: [README_EN.md](README_EN.md)

## Новая структура репозитория
```
/config/
├── custom_components/
    └── ttlock_ble_passcode/    ← только код компонента
      ├── __init__.py             # Основной файл компонента
      ├── manifest.json           # Манифест компонента
      └── services.yaml           # Описание предоставляемых сервисов
      └── strings.json.           # В современных версиях Home Assistant регистрация сервисов 
                                  # через 'hass.services.async_register' требует наличия файла
                                  # 'strings.json' в папке интеграции для описания полей сервисов. 
                                  # Без него HA может молча игнорировать регистрацию или 
                                  # падать с ошибкой, которая не всегда явно видна в основном логе.
└── ble_passcode_scripts/       ← только скрипты компонента
    ├── ble_script.yaml           # Скрипт создания PIN-кода (BLE)
    ├── ble_list_script.yaml      # Скрипт просмотра списка PIN-кодов (BLE)
    ├── ble_delete_script.yaml    # Скрипт удаления истёкших PIN-кодов (BLE)
    ├── ble_select_delete_script.yaml   # Popup выбора PIN-кодов для удаления
    ├── ble_delete_selected_script.yaml # Удаление выбранных PIN-кодов (BLE)
    ├── ble_rename_script.yaml          # Popup переименования PIN-кода
    └── ble_rename_apply_script.yaml    # Применение нового имени PIN-кода
└── ble_passcode_cards/          ← карточки для дашборда
    ├── ble_card.yaml             # Карточка создания PIN-кода (выбор нескольких замков)
    ├── ble_rename_card.yaml      # Карточка переименования PIN-кода
    ├── ble_delete_card.yaml      # Карточка удаления истёкших PIN-кодов
    └── ble_passcodes_card.yaml   # Карточка просмотра PIN-кодов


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

1. **`ttlock-ble`** — уже установленная интеграция, управляет lock/unlock через BLE
2. **`ttlock_ble_passcode`** — кастомный компонент (из папки `custom_component/`), добавляет сервисы для PIN-кодов
3. **YAML-скрипты** — вызывают сервисы кастомного компонента

## Шаг 1: Установка кастомного компонента

Скопируй папку `custom_component/` **из этого репозитория** в директорию
`/config/custom_components/ttlock_ble_passcode/` на сервере Home Assistant:

```bash
# Из корня репозитория (на машине с репозиторием):
cp -r ttlock_ble/custom_component/ /config/custom_components/ttlock_ble_passcode/
```

Или вручную создай папку `config/custom_components/ttlock_ble_passcode/`
и скопируй в неё файлы компонента (как минимум):
```
config/custom_components/ttlock_ble_passcode/__init__.py
config/custom_components/ttlock_ble_passcode/manifest.json
config/custom_components/ttlock_ble_passcode/services.yaml
config/custom_components/ttlock_ble_passcode/strings.json   # ОБЯЗАТЕЛЕН
```

> ⚠️ Не путай папки в `custom_components/`: `ttlock_ble` — сторонняя
> интеграция замков, `ttlock_ble_passcode` — этот компонент (сервисы
> PIN-кодов). `strings.json` обязателен: без него сервисы могут
> не зарегистрироваться в HA.

> ⚠️ Это **только кастомный Python-компонент** (не YAML-скрипты).
> YAML-скрипты копируются отдельно — см. Шаг 2.

### Добавить в `configuration.yaml`:

```yaml
ttlock_ble_passcode:
  # Опционально: сколько секунд (10–600) компонент пассивно ждёт
  # естественного объявления замка. Замок сам выпускает рекламу
  # с тем или иным периодом — компонент подключается в коротком
  # интервале слушания после пакета. Если период у ваших замков
  # большой (30 с и более) — увеличьте значение:
  default_timeout: 240
```

Перезапусти Home Assistant.

## Шаг 2: Копирование YAML-скриптов на HA и их подключение

> ℹ️ YAML-скрипты (`ble_script.yaml` и др.) — это **отдельные файлы** от кастомного
> компонента. Они идут не в `custom_components/`, а в папку `/config/ble_passcode_scripts/`.

### 2а. Скопируй YAML-файлы скриптов и карточек на HA:

```bash
# Создать папку на HA и скопировать скрипты:
cp -r ttlock_ble/ /config/ble_passcode_scripts/
```

В итоге на HA должна появиться структура:
```
/config/ble_passcode_scripts/
├── ble_script.yaml
├── ble_list_script.yaml
├── ble_delete_script.yaml
├── ble_card.yaml
├── ble_passcodes_card.yaml
└── ble_delete_card.yaml
```

### 2б. Добавь включения в `/config/scripts.yaml`:

```yaml
sozdat_pin_kod_ttlock_ble:
  !include ble_passcode_scripts/ble_script.yaml

ttlock_ble_pokazat_spisok_pin_kodov:
  !include ble_passcode_scripts/ble_list_script.yaml

ttlock_ble_udalit_istekshie_pin_kody:
  !include ble_passcode_scripts/ble_delete_script.yaml

ttlock_ble_vybor_pin_dlya_udaleniya:
  !include ble_passcode_scripts/ble_select_delete_script.yaml

ttlock_ble_udalit_vybrannye_pin_kody:
  !include ble_passcode_scripts/ble_delete_selected_script.yaml

ttlock_ble_pereimenovat_pin:
  !include ble_passcode_scripts/ble_rename_script.yaml

ttlock_ble_primenit_pereimenovanie:
  !include ble_passcode_scripts/ble_rename_apply_script.yaml
```

Перезагрузи скрипты: **Инструменты разработчика → YAML → Перезагрузить скрипты**.

## Шаг 3: Добавление карточек дашборда

Добавь карточки из файлов `ble_card.yaml`, `ble_passcodes_card.yaml`, `ble_delete_card.yaml`, `ble_rename_card.yaml` через Lovelace Dashboard → Edit → Add Card → Manual.

> ⚠️ **«Визуальный редактор не поддерживается»** при открытии карточки — это
> ожидаемо и не ошибка: карточки используют кастомное действие
> `fire-dom-event` из Browser Mod (встроенный редактор HA знает только
> стандартные действия: toggle/more-info/call-service/navigate/…).
> Карточки полностью работоспособны — редактируй и сохраняй их
> **в YAML-редакторе**. Не переключайся в визуальный редактор: HA при
> этом может потерять блоки `browser_mod` / `fire-dom-event` и сломать карточки.

## Создание PIN-кода в нескольких замках

Карточка **«Управление PIN-кодом TTLock BLE»** (`ble_card.yaml`) позволяет выбрать
**один или несколько замков** — поле «Замки» использует множественный выбор
(`entity` + `multiple: true`).

Скрипт `ble_script.yaml` (`sozdat_pin_kod_ttlock_ble`):

- создаёт **один и тот же PIN-код** (одинаковое имя и срок действия) **только в выбранных замках**;
- поля дат необязательны: пустое «Начало» = сегодня 14:00, пустое «Окончание» = завтра 11:00;
- обрабатывает замки по очереди: пробуждение (`get_passcodes`) → запись (`add_passcode`) →
  проверка (`get_passcodes`); между замками — пауза 10 секунд (BLE);
- каждый BLE-вызов ждёт объявления замка не дольше 120 с (`timeout: 120`) — при периоде
  объявлений 15–20 с подключение обычно происходит за 15–20 с; замок, не ответивший на
  пробуждение, пропускается без дальнейших долгих ожиданий;
- замки со статусом `unavailable` пропускаются и помечаются в итоговом отчёте;
- по завершении показывает сводный результат (popup + постоянное уведомление).

Формат PIN: **только цифры, 4–9 знаков**. Скрипт проверяет PIN и даты (начало должно
быть раньше окончания) **до** обращения к замкам — при некорректном вводе BLE-цикл
не запускается. Статусы в итоговом отчёте:

- `✅ Подтверждён` — код найден в памяти замка после записи;
- `❌ Не создан` — замок ответил, но кода в списке нет (замок отклонил запись);
- `⚠️ Нет связи с замком (BLE)` — за время ожидания объявления (до 120 с) от замка
  не поступило ни одной рекламы;
- `⚠️ Проверка не удалась (BLE)` — запись отправлена, но контрольное чтение не прошло;
- `⚠️ Замок недоступен` — сущность в статусе `unavailable`, замок пропущен.

> ⚠️ Прежняя логика автоматического дублирования кода в «связанные» замки
> (подъезд 1 / подъезд 2 / калитка — по имени замка) удалена. Если код нужен
> ещё и в соседних замках — просто выберите их в карточке вместе с основным.

> 📌 Поле скрипта переименовано: `lock_entity` → `lock_entities` (список).
> Один замок по-прежнему можно передать строкой — скрипт сам приведёт его к списку.
> Карточку и скрипт обновляйте вместе (см. Шаги 2–3).

## Переименование PIN-кода и удаление по выбору

Имена PIN-кодов **замок не хранит** — они живут только на стороне HA
(text-сущности интеграции `ttlock_ble`). Для кодов, созданных в облачном
приложении, поле «Имя» в списке пустое: сверьте имя в приложении TTLock
и задайте его вручную.

### Переименование

Карточка **«Переименовать PIN TTLock BLE»** (`ble_rename_card.yaml`):

1. Выберите замок → скрипт читает список PIN-кодов;
2. В popup выберите код и введите новое имя (сверьте с облачным значением);
3. Скрипт вызывает сервис `ttlock_ble_passcode.set_passcode_name` —
   имя записывается в text-сущность кода и появляется в списке.

Требуется компонент `ttlock_ble_passcode` **v1.2.1+**: обновите папку
`custom_components/ttlock_ble_passcode/` и **перезапустите Home Assistant**
(новый сервис, одной перезагрузки скриптов недостаточно).

Если замок не вышел в эфир за время ожидания (например, вне зоны прокси),
скрипт покажет форму ввода PIN вручную: введите код из приложения TTLock и
новое имя. Переименование выполнится без BLE, если код уже известен
интеграции `ttlock_ble` (облачные коды она узнаёт при синхронизации);
иначе появится ошибка «код ещё не известен интеграции» — считайте список
кодов этим замком и повторите.

### Удаление по выбору

В popup списка PIN-кодов («Показать PIN-коды») появилась кнопка
**«🗑️ Выбрать вручную…» / «🗑️ Выбрать для удаления…»**: открывается форма
с multi-select всех кодов (код — имя — срок — метка «ИСТЁК»). Выберите
один или несколько кодов → «🗑️ Удалить выбранные». Быстрый сценарий
«Удалить истёкшие (N)» сохранён.

Новые скрипты — добавьте включения в `scripts.yaml` (Шаг 2б):

```yaml
ttlock_ble_vybor_pin_dlya_udaleniya:
  !include ble_passcode_scripts/ble_select_delete_script.yaml

ttlock_ble_udalit_vybrannye_pin_kody:
  !include ble_passcode_scripts/ble_delete_selected_script.yaml

ttlock_ble_pereimenovat_pin:
  !include ble_passcode_scripts/ble_rename_script.yaml

ttlock_ble_primenit_pereimenovanie:
  !include ble_passcode_scripts/ble_rename_apply_script.yaml
```

## Что изменилось по сравнению с облачной версией

| | Облачная (`ttlock/`) | BLE (`ttlock_ble/`) |
|--|--|--|
| Замок | `integration: ttlock` | `integration: ttlock_ble` |
| Создание PIN | `ttlock.create_passcode` | `ttlock_ble_passcode.add_passcode` |
| Список PIN | `ttlock.list_passcodes` | `ttlock_ble_passcode.get_passcodes` |
| Удаление | `ttlock.delete_passcode` + ID | `ttlock_ble_passcode.delete_passcode` + код |
| Задержки | 20 сек (облако) | 10 сек между замками; timeout BLE-вызова 120 с |
| Облако | Требуется | Не используется |

## Важное ограничение

Через BLE видны только **Custom Passcode** (те, что физически записаны в память замка):
- ✅ Period Passcode (с датами начала/конца)
- ✅ Permanent Passcode
- ✅ Circle Passcode (циклические)
- ❌ Random Timed Passcode (алгоритмические) — не хранятся в замке, только в облаке

Это значит, что если до перехода на BLE создавались Random Timed Passcode через приложение TTLock, они не будут видны в BLE-списке. Новые коды, созданные через этот скрипт, будут Custom Period Passcode и будут видны.

## Требования

- Home Assistant с интеграцией `ttlock-ble` (HACS)
- ESP32 BLE Proxy в зоне видимости замков
- **Browser Mod** (HACS) — обязателен для карточек-попапов и сообщений скриптов
- Замки добавлены с **Admin Key** (нужен для создания/удаления PIN-кодов)

## Отладка типовых ошибок

- **«expected str at 'passcode'»** — Browser Mod передаёт цифровой PIN как число;
  поле `passcode` в `ble_script.yaml` намеренно объявлено **без** `selector` (HA
  валидирует поля скрипта по selector'ам), а компонент использует `vol.Coerce(str)`.
- **«TypeError: 'int' object is not iterable» / PIN в кавычках во popup** — цифровой PIN
  браузер передаёт как число, а нативный разбор шаблонов HA неоднозначен: «1920» может
  стать `int`, а попытка «закавычить» значение через `to_json` может оставить строку
  с кавычками. Поэтому скрипт НЕ полагается на тип `target_pin`: все шаблоны,
  перебирающие или сравнивающие значение, применяют `| string`
  (`pin_val = target_pin | string` в валидации, `| string` при верификации).
- **«SecurityError: access to attribute 'append' of 'list' object is unsafe»** — шаблоны HA
  исполняются в песочнице `ImmutableSandboxedEnvironment`: изменяющие вызовы вроде
  `list.append()` запрещены. Накопление строк в шаблоне делается конкатенацией `~`
  (или через `namespace(...)`), а не через список.
- **«Нет ответа от замка» / «BLE недоступен»** — TTLock нельзя разбудить BLE-запросом:
  замок принимает GATT-соединение только пока сам активен (рекламируется после нажатия
  на клавиатуре/сенсоре). Нажмите на клавиатуре замка и повторите. Подробная причина —
  в логе HA (`get_passcodes: ошибка BLE` / `Нет BLE-соединения для ...`).
- **Спящий (dormant) замок может не выходить в эфир минутами** — период рекламы
  непостоянен и зависит от состояния замка (в логе компонента виден замер:
  «Период рекламы … медиана ~X с»). Нажмите на клавиатуру замка во время
  ожидания: он сразу выдаст пачку объявлений и подключится.

