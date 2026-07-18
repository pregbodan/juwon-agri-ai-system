/**
 * AgriAI ESP32 node configuration
 * =================================
 * This sketch can be compiled for either:
 * - SENSOR_HUB: runs on the ESP32 dev board and reads the field sensors
 * - CAMERA_NODE: runs on the ESP32-CAM and uploads crop images
 *
 * Keep credentials out of version control if they are real values.
 */

#ifndef AGRI_CONFIG_H
#define AGRI_CONFIG_H

// Device roles
#define DEVICE_ROLE_SENSOR_HUB  1
#define DEVICE_ROLE_CAMERA_NODE  2

// Set this per board before flashing.
// - ESP32 dev board with sensors: DEVICE_ROLE_SENSOR_HUB
// - ESP32-CAM with OV2640: DEVICE_ROLE_CAMERA_NODE
#define DEVICE_ROLE DEVICE_ROLE_SENSOR_HUB

// WiFi
#define WIFI_SSID         "AOEmpire.dev"
#define WIFI_PASSWORD     "@aoempire@@@"
#define WIFI_RETRY_MAX    30
#define WIFI_RETRY_DELAY  500

// Backend API
#define API_BASE_URL      "http://192.168.1.100:8000"
#define DEVICE_TOKEN      "e2919c498d167ede6af81a6b97d7aaf949d839e40abcaab2547be3445739ab0a"
#define DEVICE_ID         "ESP32-CAM-HUB-001"

#define FARMER_FIELD_ID   1

// When DEVICE_ROLE is CAMERA_NODE, set this to the sensor hub device ID so
// the backend can attach the latest field readings to each photo capture.
#define CAMERA_CONTEXT_DEVICE_ID "ESP32-SENSOR-HUB-001"

// Intervals
#define SENSOR_INTERVAL_MS  30000
#define PHOTO_INTERVAL_MS   300000
#define DEEP_SLEEP_MODE     0

// Soil moisture calibration
#define DRY_VALUE           3200
#define WET_VALUE           1100

// LDR calibration
#define LDR_FULL_SUN_ADC    400
#define LDR_NIGHT_ADC       3800

// Feature toggles
#define ENABLE_NTP          1
#define NTP_TIMEZONE_OFFSET 3600

// Camera image quality
#define CAM_FRAME_SIZE      FRAMESIZE_VGA
#define CAM_JPEG_QUALITY    12
#define ENABLE_FLASH_ON_CAP 1

// Serial debug
#define SERIAL_BAUD         115200
#define DEBUG_VERBOSE       1

// Sensor pins for the ESP32 dev board
#define DHT_PIN             27
#define DHT_TYPE            DHT22
#define SOIL_MOISTURE_PIN   34
#define LDR_DIGITAL_PIN     26
#define LDR_ANALOG_PIN      35

// Optional expansion pins on the dev board
#define RELAY_PIN           25
#define STATUS_LED_PIN     -1

// ESP32-CAM pinout for the AI-Thinker module
#define CAM_PWDN_GPIO_NUM   32
#define CAM_RESET_GPIO_NUM   -1
#define CAM_XCLK_GPIO_NUM    0
#define CAM_SIOD_GPIO_NUM   26
#define CAM_SIOC_GPIO_NUM   27
#define CAM_Y9_GPIO_NUM     35
#define CAM_Y8_GPIO_NUM     34
#define CAM_Y7_GPIO_NUM     39
#define CAM_Y6_GPIO_NUM     36
#define CAM_Y5_GPIO_NUM     21
#define CAM_Y4_GPIO_NUM     19
#define CAM_Y3_GPIO_NUM     18
#define CAM_Y2_GPIO_NUM      5
#define CAM_VSYNC_GPIO_NUM  25
#define CAM_HREF_GPIO_NUM   23
#define CAM_PCLK_GPIO_NUM   22

// Flash LED on the ESP32-CAM board. The dev board can ignore this.
#if DEVICE_ROLE == DEVICE_ROLE_CAMERA_NODE
#define FLASH_LED_PIN       4
#else
#define FLASH_LED_PIN      -1
#endif

#endif // AGRI_CONFIG_H
