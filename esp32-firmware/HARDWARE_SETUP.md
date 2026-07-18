# ESP32 Hardware Setup Guide

The project now uses two boards for a cleaner pin layout:

- `ESP32 dev board` for the sensors and any future relays
- `ESP32-S3` for the sensor scaffold on newer hardware
- `ESP32-CAM` for image capture only

This avoids the pin limitations of the ESP32-CAM header and keeps the camera free to focus on photos.

---

## Board roles

| Board | Job |
|-------|-----|
| ESP32 dev board | Reads DHT22, soil moisture, LDR, and any extra peripherals |
| ESP32-S3 | Reads the same sensor set with the S3 scaffold |
| ESP32-CAM | Captures crop images and uploads them to the backend |

---

## Sensor hub wiring

Use the ESP32 dev board for the field sensors.

| Dev board pin | Module |
|---------------|--------|
| GPIO27 | DHT22 DATA |
| GPIO34 | Soil moisture AOUT |
| GPIO26 | LDR DO |
| GPIO35 | LDR AO |
| 3.3V | Sensor VCC |
| GND | Sensor GND |

Optional expansion pins:

- `GPIO25` for a relay or pump
- `GPIO2` for a status LED

Notes:

- GPIO34 and GPIO35 are input-only, which is fine for analog sensors.
- ADC1 pins are preferred because WiFi does not block them.
- If your board layout differs, update `config.h`.

---

## ESP32-S3 wiring

Use the ESP32-S3 scaffold if you want the same telemetry flow on an S3 dev kit.

| S3 pin | Module |
|--------|--------|
| GPIO4 | DHT22 DATA |
| GPIO5 | Soil moisture AOUT |
| GPIO6 | LDR DO |
| GPIO7 | LDR AO |
| 3.3V | Sensor VCC |
| GND | Sensor GND |

Notes:

- The S3 scaffold lives in `esp32-firmware/esp32_s3/`.
- Adjust the pin assignments in `config.h` for your exact board.
- The backend does not treat the S3 board differently from any other authenticated device.

---

## ESP32-CAM wiring

The camera board only needs power and the camera module.

| ESP32-CAM pin | Use |
|---------------|-----|
| 5V | Power input |
| GND | Ground |
| IO4 | Flash LED |

The camera sensor and its ribbon cable stay connected to the ESP32-CAM board. No field sensors should be attached to that board in the new split design.

---

## Backend pairing

The camera node should be configured with:

- its own `DEVICE_ID`
- its own `DEVICE_TOKEN`
- the sensor hub `DEVICE_ID` in `CAMERA_CONTEXT_DEVICE_ID`

That lets the backend attach the latest sensor reading to each photo capture.

---

## Practical layout

Recommended mounting:

- ESP32 dev board inside the sensor enclosure
- ESP32-CAM near the crop canopy or inside a camera housing
- Soil probe inserted at root depth
- DHT22 in a ventilated section away from direct sun
- LDR at the top of the enclosure with sky exposure

---

## Why this split helps

- The ESP32-CAM header exposes very few safe general-purpose pins.
- The camera uses many internal pins that are not available on the header.
- The dev board gives you stable access to more GPIO for sensors, relays, pumps, and future expansion.
- The camera board stays dedicated to image capture, which improves reliability.
