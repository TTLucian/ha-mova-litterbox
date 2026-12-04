# MOVA Smart Litter Box - Home Assistant Integration

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)

Custom [Home Assistant](https://www.home-assistant.io/) integration for the MOVA MeowgicPod LB10 Prime self-cleaning smart litter box.

Reverse-engineered from the MOVAhome Android app.

## Supported Devices

| Model                      | Identifier              |
| -------------------------- | ----------------------- |
| MOVA MeowgicPod LB10 Prime | `mova.litterbox.q2504w` |

## Features

**Sensors:**

- Total visits today, yesterday comparison
- Average visit duration
- Per-pet: visit count (today + yesterday), weight (from scale), last visit details
- Pet photos as entity pictures
- Consumable remaining days
- Device status, error code, and human-readable device time
- Firmware version, serial number
- MQTT broker connection and MOVA device reachability diagnostics

**Controls:**

- Cleaning mode (auto / scheduled / manual)
- Air Purification Mode select (quick / standard / long)
- Delay cleaning (0-30 minutes)
- Deodorizing spray duration (seconds)
- Buttons: Manual Clean, Empty, Level, Manual Air Purification, Manual Deodorizing
- DND and DND Fresh Air schedule interval/time/enabled controls
- Experimental manual MIoT action service for testing candidate service/action IDs
- Switches: soft stool mode, DND mode, child mode, key light, key tone, auto air purification, deodorizing auto spray, plus experimental controls for unknown integer properties
- Diagnostic sensors for unknown properties, including live MQTT updates; an experimental text control is available for property 3.7

## Diagnostics

Home Assistant's **Download diagnostics** includes the device model and firmware, queried property values and result codes, and field/type schemas for pet, visit, and consumable responses. Credentials and personal payload values are omitted or redacted; device identifiers, serial numbers, custom names, pet identifiers, and the DND schedule are masked.

## API Debug Logging

To see the requests sent to MOVA and the responses it returns, enable debug logging for the integration's logger in `configuration.yaml`:

```yaml
logger:
  default: warning
  logs:
    custom_components.mova_litterbox: debug
```

Restart Home Assistant after changing the logger configuration. The logs include the HTTP method, endpoint, sanitized request parameters/body, response status, duration, and sanitized JSON response. The integration discovers and connects to MQTT during setup, independently of DEBUG logging, and applies recognized device-property updates to Home Assistant entities as they arrive. The MQTT listener verifies the broker against the bundled MOVA/Dreame CA, checks the hostname, and never publishes. Certificate loading runs in Home Assistant's executor to avoid blocking its event loop. After a property write is accepted by the API, the integration updates the local entity state optimistically; MQTT or the regular 60-second REST poll reconciles it with device state. REST reads already in flight cannot overwrite a newer write or MQTT update. A device-side rejection that is not returned by the API may not be visible until MQTT or the next poll. **Manual Air Purification** and **Manual Deodorizing** are momentary buttons; they are unavailable while the device reports a known active action, to avoid overlapping commands. Set deodorizing duration with **Deodorizing Spray Duration**. REST polling remains enabled every 60 seconds as a backup and for pet, visit, and consumable data that has not been observed on MQTT. During development, MQTT DEBUG logs include candidate and verified brokers, the exact subscription topic, message topic/QoS/retain/message ID/size, parsed property coordinates and mapped keys, event service/event/argument IDs, and raw payload. Payloads may contain personal data, including account/device identifiers or pet and visit details. Keep debug logs private, redact them before sharing, and disable debug logging after troubleshooting. Raw MQTT payload and topic logging must be removed or redacted before release. MQTT account credentials are never logged. The full device-list response is omitted from logs. Authorization headers are not logged. Passwords, tokens, account/device/pet identifiers, names, photos, serial numbers, and the serial-number and DND-schedule property values are redacted from HTTP diagnostics. Other HTTP response values (which may include visit or pet data) can still be personal.
Two diagnostic binary sensors distinguish separate connectivity signals: **MOVA MQTT Broker Connection** reports whether Home Assistant's MQTT listener is connected to the broker; its `last_message_received` attribute shows the last message on this device's topic. **MOVA Device Reachability** reports whether the last REST property probe received a device response. It turns off for MOVA's device timeout/offline results (`80001` or all property results `-4003`), turns on when property results indicate a response, and is unknown if the probe cannot determine device reachability. MQTT broker connectivity alone does not mean the litterbox is online, and a quiet device topic does not by itself mean it is disconnected.

## Installation

### HACS (recommended)

1. Open HACS in Home Assistant
2. Click the three dots in the top right > Custom repositories
3. Add `https://github.com/knowald/ha-mova-litterbox` as an Integration
4. Install "MOVA Smart Litter Box"
5. Restart Home Assistant

### Manual

Copy `custom_components/mova_litterbox/` to your Home Assistant `custom_components/` directory and restart.

## Configuration

Add via **Settings > Devices & Services > Add Integration > MOVA Smart Litter Box**.

| Field    | Description                                      |
| -------- | ------------------------------------------------ |
| Email    | Your MOVAhome account email                      |
| Password | Your MOVAhome account password                   |
| Country  | Your country (used for initial region detection) |

If your MOVAhome account uses Google sign-in, you must also set an email/password in the MOVAhome app under account settings.

## Device Property Reference

The litter box uses the MIoT protocol with service IDs (siid) and property IDs (piid), routed through Dreame's cloud.

### Service 1: Device Info

| piid | Name             | Type   | R/W |
| ---- | ---------------- | ------ | --- |
| 4    | Firmware version | string | R   |
| 5    | Serial number    | string | R   |

### Service 2: Device Status

| piid | Name          | Type | R/W | Values |
| ---- | ------------- | ---- | --- | ------ |
| 1    | Device status | int  | R   | 0 = idle; 1 = cleaning; 2 = cleaning pause; 3 = unconfirmed (seen during Empty); 5 = leveling; 7 = cleaning cancel; 17 = ventilating |
| 2    | Error code    | int  | R   | 0 = no error |
| 5    | Device time   | int  | R   | Unix epoch; exposed as a UTC timestamp sensor, with the raw value in `raw_timestamp` |
| 6    | Unknown       | int  | R   |        |
| 9    | Unknown       | int  | R   |        |
| 10   | Unknown       | int  | R   |        |

### Service 3: Settings

| piid | Name                       | Type   | R/W | Values                              |
| ---- | -------------------------- | ------ | --- | ----------------------------------- |
| 1    | Cleaning mode              | int    | RW  | 0 = auto, 1 = scheduled, 2 = manual |
| 2    | Unknown                    | int    | R   |                                     |
| 4    | Soft stool mode            | int    | RW  | 0 = off, 1 = on                     |
| 5    | DND mode                   | int    | RW  | 0 = off, 1 = on                     |
| 6    | DND schedule               | hex    | RW  | See format below                    |
| 7    | Unknown                    | string | R   |                                     |
| 8    | Child mode                 | int    | RW  | 0 = off, 1 = on                     |
| 9    | Key light                  | int    | RW  | 0 = off, 1 = on                     |
| 10   | Key tone                   | int    | RW  | 0 = off, 1 = on                     |
| 11   | Delay cleaning             | int    | RW  | 0-30 minutes                        |
| 12   | Unknown                    | int    | R   |                                     |
| 13   | Manual Air Purification    | int    | RW  | Momentary action                    |
| 14   | Manual Deodorizing         | int    | RW  | Momentary action                    |
| 15   | Auto air purification      | int    | RW  | 0 = off, 1 = on                     |
| 16   | Deodorizing auto spray     | int    | RW  | 0 = off, 1 = on                     |
| 17   | Air Purification Mode      | int    | RW  | 6 = quick, 18 = standard, 36 = long |
| 18   | Deodorizing spray duration | int    | RW  | Seconds                             |
| 19   | DND Fresh Air              | int    | R*  | 0 = off, 1 = on (observed)          |
| 20   | DND Fresh Air schedule     | hex    | R*  | Observed; see format below          |

### Diagnostic and Experimental Property Controls

The integration exposes sensors named by service/property coordinates for unknown properties `2.6`, `2.9`, `2.10`, `3.2`, `3.7`, and `3.12`. **Air Purification Mode** (`3.17`) is a writable select with Quick, Standard, and Long options, corresponding to values `6`, `18`, and `36`. Property `3.19` is mapped to **DND Fresh Air** instead of an unknown-property sensor.

Experimental switches are provided for integer properties `3.2`, `3.12`, and `3.19`; they send `0` or `1`. The `3.19` switch is named **DND Fresh Air Test**. Property `3.20` also has experimental schedule controls because its write acceptance has not been verified. Property `3.7` has an experimental text control that sends the entered value as a string. Writes may be rejected; successful cloud responses are checked for device-level result codes. `R*` means an experimental write control exists, but device acceptance is not confirmed.

### DND Schedule Encoding

The DND schedule (piid 3.6) and observed DND Fresh Air schedule (piid 3.20) are hex strings. Each time slot is 5 bytes:

```
[enabled] [start_hour] [start_min] [end_hour] [end_min]
```

`enabled`: `FF` = on, `7F` = off. Multiple entries are concatenated. For example, `FF173B0901` means enabled from 23:59 to 09:01; `7F00000800` means disabled from 00:00 to 08:00.

This observed byte order differs from an earlier description that placed `enabled` last. The earlier example `FF0600080CFF13000700FF16000100` decodes consistently with the flag first: enabled 06:00-08:12, enabled 19:00-07:00, and enabled 22:00-01:00. With `enabled` last, its first hour would be `FF` (255), which is not a valid time.

Property `3.20` (**DND Fresh Air Schedule**) has been observed as the DND Fresh Air schedule and uses the same five-byte slot layout, but this interpretation is based on device observations rather than a published API schema.

The **DND Schedule** and **DND Fresh Air Schedule** sensors show decoded intervals (for example, `Enabled 14:03-22:38`) and retain the original value in the `raw_value` state attribute. Each schedule has an interval selector, start/end Time entities, and an enabled switch. Editing a selected interval preserves every other interval in the raw schedule. These interval switches affect the selected schedule slot only; **Do Not Disturb** (`3.5`) independently enables or disables the DND feature. Malformed slot data is shown as `Invalid schedule`, with the raw value and parse error available as attributes.

**DND Schedule Raw Hex** and **DND Fresh Air Schedule Raw Hex (Test)** provide advanced raw editors for properties `3.6` and `3.20`. Use these to add/remove intervals; the structured controls edit existing slots. Inputs are validated before sending. A successful cloud response alone does not prove a schedule was applied; verify the values in the schedule sensors and MOVA app. Property `3.6` writes have been confirmed; property `3.20` writes remain experimental.

Observed schedule samples:

| Property | Value | Interpretation |
| -------- | ----- | -------------- |
| `3.6` | `7F00000800` | Disabled, 00:00-08:00 |
| `3.6` | `7F173B0901` | Disabled, 23:59-09:01 |
| `3.6` | `FF173B0901` | Enabled, 23:59-09:01 |
| `3.6` | `FF00000800` | Enabled, 00:00-08:00 |
| `3.20` | `FF0E031200` | Enabled, 14:03-18:00 |
| `3.20` | `FF0E03120A` | Enabled, 14:03-18:10 |
| `3.20` | `FF0E031626` | Enabled, 14:03-22:38 |
| `3.20` | `7F0E031626` | Disabled, 14:03-22:38 |

Property `3.6` is writable and its test write has been confirmed. Property `3.20` is still marked read-only in the property map; its editor is experimental.

### Observed App Actions and Unmapped Values

The app exposes controls whose command/property definitions are not available in the API reference. The table records observed outcomes; it does not imply the integration can invoke these app-only commands.

| App action or property | Observed device value | Current interpretation |
| ---------------------- | --------------------- | ---------------------- |
| Air Purification       | `3.13 = 1`            | Manual air purification; exposed as a button |
| Manual Clean           | Action `3.1`, no args | Starts cleaning; exposed as a button |
| Empty                  | Action `3.2`, no args | Starts emptying; exposed as a button |
| Main Level             | Action `3.3`, no args | Starts the main-screen Level action; exposed as a button |
| Smoothing              | Actions `3.7`-`3.12`, no args | Six directional/strength level commands observed; exact mapping to app choices is unconfirmed |
| `2.1` status           | `0`, `1`, `2`, `5`, `7`, `17` | Idle, cleaning, cleaning pause, leveling, cleaning cancel, ventilating |
| `3.17`                 | `6`, `18`, `36`        | Air purification quick, standard, long; writable select exposed |
| `3.19`                 | `0`, `1`               | DND Fresh Air off, on |
| `3.20`                 | Hex schedule           | Observed DND Fresh Air schedule; see encoding above |

### Experimental MIoT Action Service

The `mova_litterbox.send_miot_action` service is a manual developer tool for testing candidate MIoT actions. It sends `method: action` with `params: {did, siid, aiid, in}` where `in` is the ordered `arguments` list. `siid` and `aiid` must be positive integers; `arguments` must be a list whose value types and order depend on the action. Clean (`3.1`), Empty (`3.2`), and the main Level action (`3.3`) are now exposed as buttons and require no arguments.

Actions `3.4`, `3.5`, and `3.6` beeped and returned the device to idle during testing. They are plausible cancel, pause, or resume controls, but the exact meaning of each is not known. These control actions are deliberately exempt from the normal “another action in progress” guard so they can be tested while a cycle is running. New operations remain blocked while device status is active.

| Action family | `siid` | `aiid` | `arguments` | Notes |
| ------------- | ------ | ------ | ----------- | ----- |
| Clean         | 3      | 1      | `[]` | Confirmed; button exposed |
| Empty         | 3      | 2      | `[]` | Confirmed; button exposed |
| Main Level    | 3      | 3      | `[]` | Confirmed; button exposed |
| Possible cycle controls | 3 | 4-6 | `[]` | Beep/idle observed; exact cancel/pause/resume mapping unknown |
| Smoothing     | 3      | 7-12   | `[]` | Level motion observed; exact direction/strength mapping unknown |

This is the service-call shape. For example, this is equivalent to the Manual Clean button:

```yaml
action: mova_litterbox.send_miot_action
data:
  entity_id: sensor.litter_box_bedroom_device_status
  siid: 3
  aiid: 1
  arguments: []
  confirm: true
```

For `3.4`-`3.12`, verify the physical motion/state transition after every call. The repeated Level observations do not identify which command maps to Slightly/Moderately/Significantly left or right.

The service requires `confirm: true`, targets the device through one of its entity IDs, and is serialized with the integration's other momentary actions. New operations are blocked while `2.1` reports cleaning (`1`), paused (`2`), emptying (`3`), leveling (`5`), canceling (`7`), or ventilating (`17`). Candidate control actions `3.4`-`3.6` bypass that guard for pause/resume/cancel testing. Test manually with the litter box clear and the cat away from it. Check the sanitized API request/response logs; a successful API acknowledgement does not prove that the action performed the intended behavior.

## API Documentation

For full REST API details including authentication, endpoints, and visit data fields, see [docs/api-reference.md](docs/api-reference.md).

## Contributing

Contributions welcome. The meanings of properties `2.6`, `2.9`, `2.10`, `3.2`, `3.7`, and `3.12`, and the writability of experimental properties, remain unconfirmed. If you identify what they control in the MOVAhome app, please open an issue or PR.

## Disclaimer

This is an unofficial community project. It is not affiliated with, endorsed by, or supported by MOVA, Dreame Technology, or any of their subsidiaries. All product names, trademarks, and registered trademarks are property of their respective owners.

This integration was built for personal use and interoperability purposes under the principle that device owners should be able to access their own data and control their own devices. Use at your own risk.

## License

MIT
