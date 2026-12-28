# TTLock BLE — local PIN code management

Adaptation of the project to work through the **ttlock-ble** integration (ESP32 BLE Proxy) without using the TTLock cloud.

> 🌐 Русская версия: [README_RU.md](README_RU.md)

## Repository layout
```
/config/
├── custom_components/
│   └── ttlock_ble_passcode/    ← component code only
│     ├── __init__.py             # Main component file
│     ├── manifest.json           # Component manifest
│     └── services.yaml           # Descriptions of the provided services
│     └── strings.json.           # In recent Home Assistant versions, registering services
│                                 # via 'hass.services.async_register' requires a 'strings.json'
│                                 # file in the integration folder that describes the service fields.
│                                 # Without it, HA may silently ignore the registration or
│                                 # fail with an error that is not always visible in the main log.
├── ble_passcode_scripts/       ← component scripts only
│   ├── ble_script.yaml           # PIN code creation script (BLE)
│   ├── ble_list_script.yaml      # PIN code list script (BLE)
│   ├── ble_delete_script.yaml    # Expired PIN code removal script (BLE)
│   ├── ble_select_delete_script.yaml   # Popup to pick PIN codes for deletion
│   ├── ble_delete_selected_script.yaml # Delete selected PIN codes (BLE)
│   ├── ble_rename_script.yaml          # Popup to rename a PIN code
│   └── ble_rename_apply_script.yaml    # Apply the new PIN code name
├── ble_passcode_cards/          ← dashboard cards
│   ├── ble_card.yaml             # PIN code creation card (multiple lock selection)
│   ├── ble_rename_card.yaml      # PIN code rename card
│   ├── ble_delete_card.yaml      # Expired PIN code removal card
│   └── ble_passcodes_card.yaml   # PIN code list card


```
## How it works

```
TTLock lock ←──BLE──→ ESP32 BLE Proxy ←──WiFi──→ Home Assistant
                                                          │
                                                    ttlock_ble_passcode
                                                    (custom component)
                                                          │
                                                    YAML scripts
                                                    (ble_script.yaml etc.)
```

1. **`ttlock-ble`** — an already installed integration that handles lock/unlock over BLE
2. **`ttlock_ble_passcode`** — a custom component (from the `custom_component/` folder) that adds PIN code services
3. **YAML scripts** — call the custom component services

## Step 1: Installing the custom component

Copy the `custom_component/` folder **from this repository** to the
`/config/custom_components/ttlock_ble_passcode/` directory on your Home Assistant server:

```bash
# From the repository root (on the machine hosting the repository):
cp -r ttlock_ble/custom_component/ /config/custom_components/ttlock_ble_passcode/
```

Or manually create the `config/custom_components/ttlock_ble_passcode/` folder
and copy the component files into it (at least):
```
config/custom_components/ttlock_ble_passcode/__init__.py
config/custom_components/ttlock_ble_passcode/manifest.json
config/custom_components/ttlock_ble_passcode/services.yaml
config/custom_components/ttlock_ble_passcode/strings.json   # REQUIRED
```

> ⚠️ Do not confuse the folders in `custom_components/`: `ttlock_ble` is the
> third-party lock integration, `ttlock_ble_passcode` is this component
> (PIN code services). `strings.json` is required: without it the services
> may not register in HA.

> ⚠️ This is the **custom Python component only** (not the YAML scripts).
> The YAML scripts are copied separately — see Step 2.

### Add to `configuration.yaml`:

```yaml
ttlock_ble_passcode:
  # Optional: how many seconds (10–600) the component passively waits
  # for the lock's own advertisement. The lock emits advertisements on
  # its own schedule — the component connects in the short listening
  # window right after a packet. If your locks have a long period
  # (30 s and more), increase the value:
  default_timeout: 240
```

Restart Home Assistant.

## Step 2: Copying the YAML scripts to HA and registering them

> ℹ️ The YAML scripts (`ble_script.yaml` etc.) are **separate files** from the custom
> component. They do not go into `custom_components/` — put them into the
> `/config/ble_passcode_scripts/` folder.

### 2а. Copy the script and card YAML files to HA:

```bash
# Create the folder on HA and copy the scripts:
cp -r ttlock_ble/ /config/ble_passcode_scripts/
```

As a result, the following structure should appear on HA:
```
/config/ble_passcode_scripts/
├── ble_script.yaml
├── ble_list_script.yaml
├── ble_delete_script.yaml
├── ble_card.yaml
├── ble_passcodes_card.yaml
└── ble_delete_card.yaml
```

### 2б. Add the includes to `/config/scripts.yaml`:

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

Reload the scripts: **Developer Tools → YAML → Reload scripts**.

## Step 3: Adding dashboard cards

Add the cards from the `ble_card.yaml`, `ble_passcodes_card.yaml`, `ble_delete_card.yaml`, `ble_rename_card.yaml` files via Lovelace Dashboard → Edit → Add Card → Manual.

> ⚠️ **“Visual editor not supported”** when opening a card is expected and
> not an error: the cards use the custom `fire-dom-event` action from
> Browser Mod (the built-in HA editor only knows standard actions:
> toggle/more-info/call-service/navigate/…). The cards are fully functional —
> edit and save them **in the YAML editor**. Do not switch to the visual
> editor: HA may then drop the `browser_mod` / `fire-dom-event` blocks
> and break the cards.

## Creating a PIN code in multiple locks

The **“TTLock BLE PIN code management”** card (`ble_card.yaml`) lets you select
**one or several locks** — the “Locks” field uses multi-select
(`entity` + `multiple: true`).

The `ble_script.yaml` script (`sozdat_pin_kod_ttlock_ble`):

- creates **the same PIN code** (same name and validity period) **only in the selected locks**;
- the date fields are optional: empty “Start” = today at 14:00, empty “End” = tomorrow at 11:00;
- processes locks one by one: wake-up (`get_passcodes`) → write (`add_passcode`) →
  verification (`get_passcodes`); a 10-second BLE pause between locks;
- every BLE call waits for the lock's advertisement at most 120 s (`timeout: 120`) —
  with a 15–20 s advertisement period the lock usually connects within 15–20 s; a lock
  that fails to answer the wake-up is skipped without further long waits;
- locks with the `unavailable` state are skipped and marked in the summary report;
- when finished, it shows a summary result (popup + persistent notification).

PIN format: **digits only, 4–9 characters**. The script validates the PIN and the dates
(start must be earlier than the end) **before** touching the locks — the BLE cycle is not
started on invalid input. Statuses in the summary report:

- `✅ Подтверждён` (confirmed) — the code was found in the lock's memory after writing;
- `❌ Не создан` (not created) — the lock responded but the code is missing (write rejected);
- `⚠️ Нет связи с замком (BLE)` (no connection) — no advertisement from the lock was
  heard during the wait (up to 120 s);
- `⚠️ Проверка не удалась (BLE)` (verification failed) — the write was sent but the
  follow-up read failed;
- `⚠️ Замок недоступен` (unavailable) — the entity is `unavailable`, the lock is skipped.

> ⚠️ The previous logic that automatically duplicated the code into “related”
> locks (entrance 1 / entrance 2 / gate — by lock name) has been removed.
> If the code is also needed in the neighbouring locks — just select them
> in the card together with the main one.

> 📌 The script field has been renamed: `lock_entity` → `lock_entities` (a list).
> A single lock can still be passed as a string — the script converts it to a list
> automatically. Update the card and the script together (see Steps 2–3).

## Renaming a PIN code and deleting by selection

PIN code **names are not stored in the lock** — they live only on the HA side
(text entities of the `ttlock_ble` integration). For codes created in the cloud
app the “Name” field in the list is empty: check the name in the TTLock app
and enter it manually.

### Renaming

The **“Rename PIN TTLock BLE”** card (`ble_rename_card.yaml`):

1. Pick a lock → the script reads the PIN code list;
2. In the popup select the code and enter the new name (cross-check with the
   cloud value);
3. The script calls the `ttlock_ble_passcode.set_passcode_name` service —
   the name is written into the code's text entity and appears in the list.

Requires the `ttlock_ble_passcode` component **v1.2.1+**: update the
`custom_components/ttlock_ble_passcode/` folder and **restart Home Assistant**
(new service — reloading scripts alone is not enough).

If the lock did not come on air during the wait (e.g. out of the proxy's range),
the script shows a manual PIN entry form: enter the code from the TTLock app
and the new name. The rename will complete without BLE if the code is already
known to the `ttlock_ble` integration (it learns cloud codes during sync);
otherwise an error “code not yet known to the integration” appears — read the
code list with this lock and retry.

### Deleting by selection

The PIN code list popup (“Show PIN codes”) now has a
**“🗑️ Select manually…” / “🗑️ Select for deletion…”** button: a form opens with
a multi-select of all codes (code — name — expiry — “EXPIRED” mark). Choose one
or several codes → “🗑️ Delete selected”. The quick “Delete expired (N)”
scenario is kept.

New scripts — add the includes to `scripts.yaml` (Step 2б):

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

## What changed compared to the cloud version

| | Cloud (`ttlock/`) | BLE (`ttlock_ble/`) |
|--|--|--|
| Lock | `integration: ttlock` | `integration: ttlock_ble` |
| Create PIN | `ttlock.create_passcode` | `ttlock_ble_passcode.add_passcode` |
| List PINs | `ttlock.list_passcodes` | `ttlock_ble_passcode.get_passcodes` |
| Delete PIN | `ttlock.delete_passcode` + ID | `ttlock_ble_passcode.delete_passcode` + code |
| Delays | 20 sec (cloud) | 10 sec between locks; BLE call timeout 120 s |
| Cloud | Required | Not used |

## Important limitation

Over BLE only **Custom Passcodes** are visible (the ones physically stored in the lock's memory):
- ✅ Period Passcode (with start/end dates)
- ✅ Permanent Passcode
- ✅ Circle Passcode (recurring)
- ❌ Random Timed Passcode (algorithmic) — not stored in the lock, cloud only

This means that if Random Timed Passcodes were created via the TTLock app before switching to BLE, they will not appear in the BLE list. New codes created through this script are Custom Period Passcodes and will be visible.

## Requirements

- Home Assistant with the `ttlock-ble` integration (HACS)
- ESP32 BLE Proxy within range of the locks
- **Browser Mod** (HACS) — required for the popup cards and script notifications
- Locks added with an **Admin Key** (required to create/remove PIN codes)

## Troubleshooting common errors

- **"expected str at 'passcode'"** — Browser Mod sends a numeric PIN as a number;
  the `passcode` field in `ble_script.yaml` is intentionally declared **without** a
  `selector` (HA validates script fields against selectors), and the component
  uses `vol.Coerce(str)`.
- **"TypeError: 'int' object is not iterable" / PIN shown quoted in the popup** — a numeric PIN
  is sent by the browser as a number, and HA's native template parsing is ambiguous: "1920"
  may become an `int`, while quoting the value via `to_json` may keep a string with quotes.
  The script therefore does NOT rely on the `target_pin` type: every template that iterates
  or compares the value applies `| string` (`pin_val = target_pin | string` in validation,
  `| string` during verification).
- **"SecurityError: access to attribute 'append' of 'list' object is unsafe"** — HA templates
  run in the `ImmutableSandboxedEnvironment` sandbox: mutating calls like `list.append()`
  are forbidden. Accumulate strings with `~` concatenation (or `namespace(...)` attributes),
  not with a list.
- **"No response from the lock" / "BLE unavailable"** — a TTLock cannot be woken up
  by a BLE request: the lock only accepts a GATT connection while it is active
  (advertising after a keypad/sensor touch). Touch the lock's keypad and retry.
  The detailed reason is in the HA log (`get_passcodes: BLE error` /
  `No BLE connection for ...`).
- **A dormant lock may not advertise for minutes** — the advertising period is
  irregular and depends on the lock's state (the component log shows an estimate:
  “Период рекламы … медиана ~X с”). Touch the lock's keypad during the wait:
  it immediately emits a burst of advertisements and connects.
