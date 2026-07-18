# ESP32 IoT Node Setup Guide

This project now supports a split hardware setup:

- `SENSOR_HUB` on an ESP32 dev board for the field sensors
- `SENSOR_HUB` on an ESP32-S3 dev board for the field sensors
- `CAMERA_NODE` on the ESP32-CAM for crop photos

The backend already supports both devices as separate authenticated nodes. The camera node can point at the sensor hub device ID so image detections keep the latest field context.

---

## Hardware required

| Component | Qty | Notes |
|-----------|-----|-------|
| ESP32 dev board | 1 | Runs the sensor hub firmware |
| ESP32-S3 dev board | 1 | Runs the S3 sensor scaffold |
| ESP32-CAM (AI-Thinker) | 1 | Runs the camera firmware |
| Capacitive soil moisture sensor v1.2 | 1 | For the sensor hub |
| DHT22 (AM2302) | 1 | For the sensor hub |
| LDR module | 1 | Digital + analog output, for the sensor hub |
| 10k resistor | 1 | Pull-up for DHT22 DATA pin |
| USB-UART adapter | 1 | For flashing the ESP32-CAM |
| 5V power supply | 1 | Stable power for both boards |
| Jumper wires | 20+ | For wiring and testing |

---

## Step 1 - Configure the firmware

Open the folder that matches your board and set the values in its `config.h`:

- `esp32-firmware/esp32_dev_board/config.h`
- `esp32-firmware/esp32_s3/config.h`
- `esp32-firmware/esp32_cam/config.h`

```cpp
#define WIFI_SSID      "your_wifi_name"
#define WIFI_PASSWORD  "your_wifi_password"
#define API_BASE_URL   "http://192.168.1.100:8000"
#define DEVICE_TOKEN   "token_from_admin_panel"
#define DEVICE_ID      "ESP32-SENSOR-HUB-001"
#define FARMER_FIELD_ID 1
```

Then choose the role before flashing each board:

```cpp
#define DEVICE_ROLE DEVICE_ROLE_SENSOR_HUB
```

Each flashed board now also starts a local setup AP named
`AgriAI-Setup-<DEVICE_ID>`. For the sensor hub example, the AP will be
`AgriAI-Setup-ESP32-SENSOR-HUB-001`.

AP password: `AgriAi12345`

Setup link: `http://192.168.4.1`

How to use it:

1. Connect to the board's setup AP.
2. Open the setup page in a browser.
3. Change the WiFi SSID.
4. Change the WiFi password.
5. Change the App Base URL.
6. Save the settings.

After saving, the board will reconnect automatically and start using the new
URL without needing a reflash.

The firmware keeps two status
LEDs active when available:

- WiFi LED: on when the board is connected to the wireless network
- Backend LED: on when the latest request to the website succeeds

For the ESP32-CAM build:

```cpp
#define DEVICE_ROLE DEVICE_ROLE_CAMERA_NODE
#define DEVICE_ID "ESP32-CAM-FIELD-001"
#define DEVICE_TOKEN "camera_device_token"
#define CAMERA_CONTEXT_DEVICE_ID "ESP32-SENSOR-HUB-001"
```

---

## Step 2 - Register both devices

1. Log in to AgriAI.
2. Register the ESP32 dev board as the sensor hub.
3. Register the ESP32-CAM as a second device.
4. Copy each generated token into the matching firmware build.

Recommended naming:

- `ESP32-SENSOR-HUB-001`
- `ESP32-CAM-FIELD-001`

Both devices should use the same `FARMER_FIELD_ID` if they belong to the same plot.

---

## Step 3 - Wire the sensor hub

Use the ESP32 dev board for field sensors and any future relays or actuators.

| ESP32 dev board pin | Sensor / module |
|---------------------|------------------|
| GPIO27 | DHT22 DATA |
| GPIO34 | Soil moisture AOUT |
| GPIO26 | LDR DO |
| GPIO35 | LDR AO |
| 3.3V | Sensor VCC |
| GND | Sensor GND |

Optional expansion pins reserved in code:

- `GPIO25` for a relay or pump
- `GPIO2` for a status LED

Important notes:

- Use ADC1 pins for analog sensors when WiFi is active.
- Add a 10k resistor between DHT22 DATA and 3.3V.
- If your dev board uses different pins, change them in `config.h`.

---

## Step 4 - Wire the ESP32-CAM

The camera node only needs power and the camera module. It does not need the field sensors.

| ESP32-CAM pin | Use |
|---------------|-----|
| 5V | Power input |
| GND | Ground |
| IO4 | Flash LED |

Program the ESP32-CAM with `DEVICE_ROLE_CAMERA_NODE`.

---

## Step 5 - Flash the boards

For the ESP32 dev board:

1. Select board: `ESP32 Dev Module` or equivalent.
2. Flash the sketch with `DEVICE_ROLE_SENSOR_HUB`.
3. Open Serial Monitor at 115200 baud.

For the ESP32-CAM:

1. Select board: `AI-Thinker ESP32-CAM`.
2. Connect GPIO0 to GND for flashing.
3. Flash the sketch with `DEVICE_ROLE_CAMERA_NODE`.
4. Remove GPIO0 from GND and reset the board.

For the ESP32-S3 board:

1. Select board: `ESP32S3 Dev Module` or equivalent.
2. Flash the sketch in `esp32-firmware/esp32_s3/`.
3. Open Serial Monitor at 115200 baud.

---

## Step 6 - Verify operation

Sensor hub serial output should look like:

```text
=== AgriAI ESP32 Node ===
[BOOT] Role: sensor hub
[DHT22] Initialized
[WiFi] Connected - IP: 192.168.1.105
[DHT22] Temp: 28.5C  Humidity: 64.3%
[SOIL]  ADC: 1820  Moisture: 44.7%
[LDR]   ADC: 590  Lux: 38983  Condition: Bright
[IoT] Sensor data sent OK
```

Camera node output should look like:

```text
=== AgriAI ESP32 Node ===
[BOOT] Role: camera node
[CAM] Ready
[WiFi] Connected - IP: 192.168.1.106
[CAM] Capturing image...
[CAM] Image: 42308 bytes
[CAM] Server response: {"status":"ok", ...}
```

---

## Sensor intervals

| Event | Default interval |
|-------|------------------|
| Sensor reading | 30 seconds |
| Camera capture | 5 minutes |

Change them in `config.h` if needed.

---

## Backend behavior

- Sensor readings are stored against the sensor hub device ID.
- Photo detections are stored against the camera device ID.
- The camera node can send `X-Context-Device-ID` so the backend can fetch the latest sensor reading from the sensor hub.

This means one field can have one sensing node and one camera node without losing context in pest detection results.
