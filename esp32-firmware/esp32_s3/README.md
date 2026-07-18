# ESP32-S3 Firmware Scaffold

This folder contains a real starter sketch for using an ESP32-S3 as an AgriAI telemetry node.

What it does:
- connects to WiFi
- reads DHT22, soil moisture, and LDR values
- posts authenticated sensor readings to the backend

What to change before flashing:
- `config.h` WiFi credentials
- `config.h` `API_BASE_URL`
- `config.h` `DEVICE_TOKEN`
- `config.h` `DEVICE_ID`
- the pin assignments in `config.h` for your specific S3 board

Recommended board in Arduino IDE:
- `ESP32S3 Dev Module`

Use this sketch when you want the ESP32-S3 to behave like the sensor hub.
