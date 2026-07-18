/**
 * AgriAI ESP32-CAM firmware
 * ==========================
 *
 * Camera-only sketch for an AI-Thinker ESP32-CAM.
 * It captures crop images, posts them to the backend, and exposes the shared
 * WiFi portal so the network credentials can be updated from the browser.
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include "esp_camera.h"
#include "time.h"
#include "../common/AgriAiWifiPortal.h"
#include "config.h"

AgriAiWifiPortal portal("agriwifi", "AgriAI-Setup", "AgriAi12345", {
  WIFI_LED_PIN,
  BACKEND_LED_PIN,
  WIFI_LED_ACTIVE_LOW == 1,
  BACKEND_LED_ACTIVE_LOW == 1,
});

unsigned long lastPhotoCap = 0;
unsigned long lastReconnectAttempt = 0;
bool cameraReady = false;

void setFlash(bool enabled) {
  pinMode(FLASH_LED_PIN, OUTPUT);
  digitalWrite(FLASH_LED_PIN, enabled ? LOW : HIGH);
}

bool connectWiFiNow() {
  portal.connectStation();
  unsigned long start = millis();
  while (millis() - start < 15000) {
    portal.loop();
    if (portal.stationConnected()) {
      Serial.printf("\n[WiFi] Connected - IP: %s\n", portal.stationIp().c_str());
      return true;
    }
    delay(250);
  }

  Serial.println("\n[WiFi] FAILED - will retry");
  return false;
}

bool initCamera() {
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = CAM_Y2_GPIO_NUM;
  config.pin_d1 = CAM_Y3_GPIO_NUM;
  config.pin_d2 = CAM_Y4_GPIO_NUM;
  config.pin_d3 = CAM_Y5_GPIO_NUM;
  config.pin_d4 = CAM_Y6_GPIO_NUM;
  config.pin_d5 = CAM_Y7_GPIO_NUM;
  config.pin_d6 = CAM_Y8_GPIO_NUM;
  config.pin_d7 = CAM_Y9_GPIO_NUM;
  config.pin_xclk = CAM_XCLK_GPIO_NUM;
  config.pin_pclk = CAM_PCLK_GPIO_NUM;
  config.pin_vsync = CAM_VSYNC_GPIO_NUM;
  config.pin_href = CAM_HREF_GPIO_NUM;
  config.pin_sscb_sda = CAM_SIOD_GPIO_NUM;
  config.pin_sscb_scl = CAM_SIOC_GPIO_NUM;
  config.pin_pwdn = CAM_PWDN_GPIO_NUM;
  config.pin_reset = CAM_RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;
  config.frame_size = CAM_FRAME_SIZE;
  config.jpeg_quality = CAM_JPEG_QUALITY;
  config.fb_count = 1;

  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("[CAM] Init failed: 0x%x\n", err);
    return false;
  }

  sensor_t *s = esp_camera_sensor_get();
  if (s) {
    s->set_brightness(s, 1);
    s->set_saturation(s, 0);
    s->set_contrast(s, 1);
    s->set_whitebal(s, 1);
    s->set_awb_gain(s, 1);
    s->set_exposure_ctrl(s, 1);
    s->set_aec2(s, 1);
  }

  Serial.println("[CAM] Ready");
  return true;
}

String contextDeviceId() {
  if (String(CAMERA_CONTEXT_DEVICE_ID).length() > 0) {
    return String(CAMERA_CONTEXT_DEVICE_ID);
  }
  return String(DEVICE_ID);
}

void captureAndSendPhoto() {
  if (!cameraReady) {
    Serial.println("[CAM] Not ready");
    return;
  }

  if (!portal.stationConnected() && !connectWiFiNow()) {
    portal.setBackendConnected(false);
    return;
  }

  Serial.println("[CAM] Capturing image...");
  setFlash(ENABLE_FLASH_ON_CAP);
  delay(200);

  camera_fb_t *fb = esp_camera_fb_get();
  setFlash(false);

  if (!fb) {
    Serial.println("[CAM] Capture failed");
    portal.setBackendConnected(false);
    return;
  }

  Serial.printf("[CAM] Image: %u bytes\n", fb->len);

  WiFiClient client;
  String apiBaseUrl = portal.currentBackendUrl();
  if (apiBaseUrl.length() == 0) {
    apiBaseUrl = API_BASE_URL;
  }

  String host = apiBaseUrl;
  host.replace("http://", "");

  int colonIdx = host.indexOf(':');
  String serverHost = colonIdx >= 0 ? host.substring(0, colonIdx) : host;
  int serverPort = colonIdx >= 0 ? host.substring(colonIdx + 1).toInt() : 80;

  if (!client.connect(serverHost.c_str(), serverPort)) {
    Serial.println("[CAM] TCP connect failed");
    portal.setBackendConnected(false);
    esp_camera_fb_return(fb);
    return;
  }

  String boundary = "----ESP32Boundary7374";
  String head = "--" + boundary + "\r\n"
    "Content-Disposition: form-data; name=\"image\"; filename=\"crop.jpg\"\r\n"
    "Content-Type: image/jpeg\r\n\r\n";
  String tail = "\r\n--" + boundary + "--\r\n";
  int contentLength = head.length() + fb->len + tail.length();

  client.printf("POST /api/v1/iot/auto-detect HTTP/1.1\r\n");
  client.printf("Host: %s:%d\r\n", serverHost.c_str(), serverPort);
  client.printf("X-Device-Token: %s\r\n", DEVICE_TOKEN);
  client.printf("X-Device-ID: %s\r\n", DEVICE_ID);
  client.printf("X-Field-ID: %d\r\n", FARMER_FIELD_ID);
  String ctxDevice = contextDeviceId();
  if (ctxDevice.length() > 0) {
    client.printf("X-Context-Device-ID: %s\r\n", ctxDevice.c_str());
  }
  client.printf("Content-Type: multipart/form-data; boundary=%s\r\n", boundary.c_str());
  client.printf("Content-Length: %d\r\n\r\n", contentLength);
  client.print(head);
  client.write(fb->buf, fb->len);
  client.print(tail);

  long timeout = millis() + 15000;
  while (client.available() == 0 && millis() < timeout) {
    delay(10);
  }

  String response = client.readString();
  Serial.println("[CAM] Server response: " + response.substring(0, 200));
  client.stop();

  bool ok = response.startsWith("HTTP/1.1 200") ||
            response.startsWith("HTTP/1.0 200") ||
            response.startsWith("HTTP/1.1 201") ||
            response.startsWith("HTTP/1.0 201");
  portal.setBackendConnected(ok);
  esp_camera_fb_return(fb);
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  Serial.println();
  Serial.println("=== AgriAI ESP32-CAM ===");

  portal.begin(DEVICE_ID, WIFI_SSID, WIFI_PASSWORD, API_BASE_URL);
  setFlash(false);
  cameraReady = initCamera();
  connectWiFiNow();

#if ENABLE_NTP
  configTime(NTP_TIMEZONE_OFFSET, 0, "pool.ntp.org", "time.nist.gov");
#endif
}

void loop() {
  portal.loop();

  if (!portal.stationConnected() && millis() - lastReconnectAttempt > WIFI_RETRY_DELAY) {
    lastReconnectAttempt = millis();
    connectWiFiNow();
  }

  unsigned long now = millis();
  if (cameraReady && (now - lastPhotoCap >= PHOTO_INTERVAL_MS || lastPhotoCap == 0)) {
    lastPhotoCap = now;
    captureAndSendPhoto();
  }

  delay(1000);
}
