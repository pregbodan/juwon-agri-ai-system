/**
 * AgriAI ESP32 Dev Board configuration
 * ====================================
 *
 * Use this sketch on a regular ESP32 dev board for the sensor hub role.
 */

#ifndef AGRI_DEV_BOARD_CONFIG_H
#define AGRI_DEV_BOARD_CONFIG_H

// WiFi
#define WIFI_SSID         "AOEmpire.dev"
#define WIFI_PASSWORD     "@aoempire@@@"
#define WIFI_RETRY_MAX    30
#define WIFI_RETRY_DELAY  500

// Backend API
#define API_BASE_URL      "http://192.168.0.18:3000/"
#define DEVICE_TOKEN      "bcc5ab8f87201e8d1f9be9a1868d5d1a397f0684cfee547a978d545cafe88383"
#define DEVICE_ID         "ESP32-SENSOR-HUB-001"
#define FARMER_FIELD_ID   1

// Intervals
#define SENSOR_INTERVAL_MS  30000

// Soil moisture calibration
#define DRY_VALUE           3200
#define WET_VALUE           1100

// LDR calibration
#define LDR_FULL_SUN_ADC    400
#define LDR_NIGHT_ADC       3800

// Sensor pins
#define DHT_PIN             27
#define DHT_TYPE            DHT22
#define SOIL_MOISTURE_PIN   34
#define LDR_DIGITAL_PIN     26
#define LDR_ANALOG_PIN      35

// Optional expansion pins
#define RELAY_PIN           25
#define STATUS_LED_PIN      -1

// Status LEDs
#define WIFI_LED_PIN        2
#define WIFI_LED_ACTIVE_LOW 0
#define BACKEND_LED_PIN     4
#define BACKEND_LED_ACTIVE_LOW 0

// Debug
#define SERIAL_BAUD         115200
#define DEBUG_VERBOSE       1

// Time
#define ENABLE_NTP          1
#define NTP_TIMEZONE_OFFSET 3600

#endif // AGRI_DEV_BOARD_CONFIG_H
