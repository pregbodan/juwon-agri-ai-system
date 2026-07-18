/**
 * AgriAI ESP32-CAM configuration
 * ===============================
 *
 * Use this sketch on an AI-Thinker ESP32-CAM.
 */

#ifndef AGRI_CAM_CONFIG_H
#define AGRI_CAM_CONFIG_H

// WiFi
#define WIFI_SSID         "your_wifi_name"
#define WIFI_PASSWORD     "your_wifi_password"
#define WIFI_RETRY_MAX    30
#define WIFI_RETRY_DELAY  500

// Backend API
#define API_BASE_URL      "http://192.168.1.100:8000"
#define DEVICE_TOKEN      "replace_with_device_token"
#define DEVICE_ID         "ESP32-CAM-FIELD-001"
#define FARMER_FIELD_ID   1
#define CAMERA_CONTEXT_DEVICE_ID "ESP32-SENSOR-HUB-001"

// Capture intervals
#define PHOTO_INTERVAL_MS   300000

// Camera image quality
#define CAM_FRAME_SIZE      FRAMESIZE_VGA
#define CAM_JPEG_QUALITY    12
#define ENABLE_FLASH_ON_CAP  1

// Status LEDs
// GPIO4 is the onboard flash LED on AI-Thinker ESP32-CAM and doubles as the WiFi LED here.
#define WIFI_LED_PIN        4
#define WIFI_LED_ACTIVE_LOW 1
#define BACKEND_LED_PIN     33
#define BACKEND_LED_ACTIVE_LOW 0

// Serial debug
#define SERIAL_BAUD         115200
#define DEBUG_VERBOSE       1

// AI-Thinker pinout
#define CAM_PWDN_GPIO_NUM   32
#define CAM_RESET_GPIO_NUM  -1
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

#define FLASH_LED_PIN       4

// Time
#define ENABLE_NTP          1
#define NTP_TIMEZONE_OFFSET 3600

#endif // AGRI_CAM_CONFIG_H
