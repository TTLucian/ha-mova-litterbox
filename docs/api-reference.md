# MOVA Litter Box Cloud API Reference

Reverse-engineered from the MOVAhome Android app (`com.dreame.movahome`).

## Server

Base URL: `https://{region}.iot.mova-tech.com:13267`

Known regions: `eu`, `cn`, `us`, `sg`, `in`, `ru`

## Authentication

### Credentials

| Parameter | Value |
|-----------|-------|
| Basic Auth | `mova_app:V7KoChLW8vHACqGb` |
| Tenant ID | `000002` |
| Password salt | `RAylYC%fmSKp7%Tq` |
| Request sign salt | `gigxlmqwZ]7oWZUF` |

Both salts are hardcoded in `libdreame-lib.so` (offsets `0xa51e2` and `0xa51d1`).

### Password Hashing

```
hash = MD5(plaintext_password + "RAylYC%fmSKp7%Tq")
```

### Request Signing

```
sign = MD5(sorted_key=value_pairs + "gigxlmqwZ]7oWZUF")
```

Sort body parameters alphabetically by key (excluding `sign`), concatenate as `key1=value1&key2=value2&...`, append the salt, MD5 the result.

### Login

```
POST /dreame-auth/oauth/token
Content-Type: application/x-www-form-urlencoded
Authorization: Basic bW92YV9hcHA6VjdLb0NoTFc4dkhBQ3FHYg==
tenant-id: 000002

grant_type=password&scope=all&platform=ANDROID&type=account&username={email}&password={hash}&country={country}&lang=en
```

Response:
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "expires_in": 7200,
  "uid": "{uid}",
  "region": "eu",
  "country": "PL"
}
```

Access token expires in 2 hours. Refresh token lasts ~90 days.

### Token Refresh

```
POST /dreame-auth/oauth/token
Content-Type: application/x-www-form-urlencoded

grant_type=refresh_token&refresh_token={token}
```

### Request Headers

All authenticated requests need:

```
authorization: Basic bW92YV9hcHA6VjdLb0NoTFc4dkhBQ3FHYg==
dreame-auth: {access_token}
tenant-id: 000002
content-type: application/json; charset=utf-8
```

## Device Control (MIoT Protocol)

### Get Properties

```
POST /dreame-iot-com-20000/device/sendCommand

{
  "data": {
    "did": "{device_did}",
    "from": "",
    "id": 1,
    "method": "get_properties",
    "params": [
      {"did": "{device_did}", "siid": 3, "piid": 1}
    ]
  },
  "did": "{device_did}",
  "id": 1,
  "timestamp": 1774199293273
}
```

Response:
```json
{
  "code": 0,
  "data": {
    "result": [
      {"siid": 3, "piid": 1, "code": 0, "value": 0}
    ]
  }
}
```

Result codes: `0` = success, `-4001` = property doesn't exist, `-4003` = device offline.

### Set Properties

Same endpoint, method `set_properties`:
```json
{
  "data": {
    "method": "set_properties",
    "params": [
      {"did": "{device_did}", "siid": 3, "piid": 1, "value": 1}
    ]
  }
}
```

## Pet & Health Endpoints

All under base path `/mova/mova-pet/mova-pet-cat-litter/`.

### Device Info

```
POST /deviceInfo/query
{"did": "{device_did}", "uid": "{uid}", "sign": "...", "timestamp": ...}
```

Returns: `model`, `customName`, `mac`, `sn`, `curVersion`, `timeZone`

### Pet Info

```
POST /userPet/info
{"deviceFlag": 0, "did": "{device_did}", "uid": "{uid}", "sign": "...", "timestamp": ...}
```

Returns `petInfos` array:
```json
{
  "id": 1002,
  "nickName": "Whiskers",
  "varietyName": "Maine Coon",
  "sex": 0,
  "sterilization": 2,
  "birthDate": "2016-03-19",
  "weight": 6100,
  "petAvatar": "https://..."
}
```

### Visit Summary

```
GET /visitToilet/currentInfo?date={date}&zone={timezone}&did={device_did}&uid={uid}
```

Returns:
```json
{
  "toiletsCount": 7,
  "durationAvg": 84048.0,
  "toiletDifferenceCount": 3,
  "currentCountList": [
    {"petId": 1001, "petName": "Mittens", "toiletsCount": 5}
  ],
  "yesterdayCountList": [
    {"petId": 1001, "petName": "Mittens", "toiletsCount": 4}
  ]
}
```

Note: `durationAvg` is in milliseconds.

### Visit Details (paginated)

```
POST /visitToilet/detail
{
  "all": true,
  "date": "{date}",
  "did": "{device_did}",
  "filterType": 0,
  "pageNo": 1,
  "pageSize": 20,
  "petId": "",
  "uid": "{uid}",
  "unknown": false,
  "zone": "{timezone}"
}
```

Returns `toiletDetailInfoRespList` array:
```json
{
  "id": 3702168,
  "petId": 1002,
  "nickName": "Whiskers",
  "weight": 6117,
  "timeDuration": 105251,
  "startTimestamp": "{datetime}",
  "eventType": 1,
  "operationType": 0,
  "pissOrPoop": 2
}
```

| Field | Values |
|-------|--------|
| `eventType` | 1 = cat visit, 2 = cleaning cycle, 10 = other |
| `operationType` | 0 = normal, 2 = system |
| `pissOrPoop` | 0 = unknown, 2 = poop |
| `weight` | Grams |
| `timeDuration` | Milliseconds |

### Consumables

```
POST /consumeMaterial/getMaterialRemainDays?did={device_did}
{"did": "{device_did}", "uid": "{uid}", "sign": "...", "timestamp": ...}
```

Returns array of `{materialType, remainDays}`. Known types: 1, 2, 3 (exact mapping TBD).

### Other Endpoints

| Endpoint | Description |
|----------|-------------|
| `POST /visitToilet/info` | Visit details filtered by pet IDs |
| `POST /visitToilet/queryToiletStatus` | Per-pet toilet health status |
| `POST /visitToilet/abnormal` | Abnormal visit alerts |
| `POST /userPet/getAbnormalCollection` | Health abnormalities |
| `POST /noticeSwitch/query` | Notification preferences |

## Device List

```
POST /dreame-user-iot/iotuserbind/device/listV4
{
  "current": 1,
  "size": 200,
  "lang": "en",
  "sharedStatus": 1,
  "sign": "...",
  "timestamp": ...
}
```

Returns `data.page.records` array with device objects including `did`, `model`, `mac`, `ver`, `customName`, `bindDomain`.

## MQTT live property updates

Real-time updates use MQTT over TLS. The MOVA app selects `app.mt.<region>.iot.mova-tech.com:19974`; regional discovery and the device list may return another MOVA hostname, such as the device's `bindDomain`.

EU endpoint: `20000.mt.eu.iot.mova-tech.com:19974`

Regional endpoint discovery: `GET /dreame-user-iot/iotmqttdomain/v2/list?region=eu&qrCodePair=false`. The response's `data.regionUrl` contains the broker host and port. The device-list response may also include the selected device's `bindDomain`.

The integration discovers broker endpoints during setup, validates TLS with the bundled MOVA/Dreame root CA and hostname verification, then authenticates with the MOVA account UID and current access token. Certificate loading is run in Home Assistant's executor so it does not block the event loop. It subscribes only to `/status/<did>/<masterUid>/<model>/<region>/` for the configured device, applies recognized `properties_changed` values to coordinator state immediately, and reconnects with backoff if the connection ends. Property `3.13` is mapped to a **Manual Clean / Air Purification** momentary button; both app actions have been observed to toggle this property. Property `3.14` is mapped to **Manual Deodorizing**. The observed device status values `1` and `5`, and active values of either button property, temporarily make the action buttons unavailable; they become available again when telemetry returns to idle. The deodorizing spray duration is controlled separately by property `3.18`. MQTT is receive-only; it does not publish commands.

Unknown property sensors expose the raw values for `2.6`, `2.9`, `2.10`, `3.2`, `3.7`, `3.12`, `3.17`, and `3.19`. Experimental test switches for `3.2`, `3.12`, `3.17`, and `3.19` write integer `0`/`1`; property `3.7` has a text test control that writes a string. These properties are currently documented as read-only or have unconfirmed types/writability, so the device may reject writes. The integration checks the per-property result code and reports rejections as errors.

The existing 60-second REST coordinator refresh remains enabled as a backup and for data not observed on MQTT, including pet, visit, and consumable information. The MQTT listener runs as a Home Assistant background task and does not hold up startup.

At DEBUG level, MQTT logs include candidate/verified brokers, the exact subscription topic, message topic/QoS/retain/message ID/size, parsed property coordinates and mapped keys, event service/event/argument IDs, and raw payload. Payloads and topics may contain personal identifiers or pet/visit data; redact them before sharing. MQTT credentials are never logged. Raw payload and topic logging must be removed or redacted before release. The app-selected host and the API's `bindDomain` may differ, so the integration tries only verified MOVA regional endpoints.
