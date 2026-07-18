/**
 * AgriAI ESP32-S3 configuration
 * =============================
 *
 * This scaffold uses the ESP32-S3 as a telemetry and expansion board.
 */

#ifndef AGRI_S3_CONFIG_H
#define AGRI_S3_CONFIG_H

// WiFi
#define WIFI_SSID         "your_wifi_name"
#define WIFI_PASSWORD     "your_wifi_password"
#define WIFI_RETRY_MAX    30
#define WIFI_RETRY_DELAY  500

// Backend API
#define API_BASE_URL      "http://192.168.1.100:8000"
#define DEVICE_TOKEN      "replace_with_device_token"
#define DEVICE_ID         "ESP32-S3-FIELD-001"
#define FARMER_FIELD_ID   1

// Telemetry intervals
#define SENSOR_INTERVAL_MS  30000

// Soil moisture calibration
#define DRY_VALUE           3200
#define WET_VALUE           1100

// LDR calibration
#define LDR_FULL_SUN_ADC    400
#define LDR_NIGHT_ADC       3800

// Optional peripherals
#define DHT_PIN             4
#define DHT_TYPE            DHT22
#define SOIL_MOISTURE_PIN   5
#define LDR_DIGITAL_PIN     6
#define LDR_ANALOG_PIN      7

// Optional expansion pins
#define RELAY_PIN           8
#define STATUS_LED_PIN      -1

// Status LEDs
#define WIFI_LED_PIN        2
#define WIFI_LED_ACTIVE_LOW 0
#define BACKEND_LED_PIN     9
#define BACKEND_LED_ACTIVE_LOW 0

// Serial debug
#define SERIAL_BAUD         115200
#define DEBUG_VERBOSE       1

// Feature toggles
#define ENABLE_NTP          1
#define NTP_TIMEZONE_OFFSET 3600

#endif // AGRI_S3_CONFIG_H
