/**
 * AgriAI ESP32 node firmware
 * ===========================
 *
 * Compile this sketch for one of two roles:
 * - SENSOR_HUB   -> ESP32 dev board with the field sensors
 * - CAMERA_NODE  -> ESP32-CAM with the OV2640 camera
 *
 * The backend already accepts separate authenticated devices. The camera node
 * can optionally point at the sensor hub device ID so captures retain field
 * context even though the readings come from a different board.
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include "DHT.h"
#include "time.h"
#include "config.h"

#if DEVICE_ROLE == DEVICE_ROLE_CAMERA_NODE
#include "esp_camera.h"
#endif

#if DEVICE_ROLE == DEVICE_ROLE_SENSOR_HUB
DHT dht(DHT_PIN, DHT_TYPE);
#endif

unsigned long lastSensorSend = 0;
unsigned long lastPhotoCap = 0;
bool cameraReady = false;

static const char *roleName() {
#if DEVICE_ROLE == DEVICE_ROLE_CAMERA_NODE
  return "camera node";
#else
  return "sensor hub";
#endif
}

void setFlash(bool enabled) {
#if FLASH_LED_PIN >= 0
  digitalWrite(FLASH_LED_PIN, enabled ? LOW : HIGH);
#else
  (void)enabled;
#endif
}

void connectWiFi() {
  Serial.printf("[WiFi] Connecting to %s", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < WIFI_RETRY_MAX) {
    delay(WIFI_RETRY_DELAY);
    Serial.print(".");
    attempts++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.printf("\n[WiFi] Connected - IP: %s\n", WiFi.localIP().toString().c_str());
    setFlash(true);
    delay(100);
    setFlash(false);
  } else {
    Serial.println("\n[WiFi] FAILED - will retry");
  }
}

#if DEVICE_ROLE == DEVICE_ROLE_SENSOR_HUB
float soilMoisturePercent(int raw) {
  float pct = map(raw, DRY_VALUE, WET_VALUE, 0, 100);
  return constrain(pct, 0.0f, 100.0f);
}

float ldrToLux(int raw) {
  float voltage = (raw / 4095.0f) * 3.3f;
  if (voltage < 0.01f) {
    return 100000.0f;
  }
  return min(100000.0f, 500.0f / voltage);
}

String lightCondition(float lux) {
  bool isDark = digitalRead(LDR_DIGITAL_PIN);
  if (!isDark && lux > 50000) return "Full sunlight";
  if (!isDark && lux > 20000) return "Bright";
  if (!isDark && lux > 5000)  return "Partly cloudy";
  if (!isDark)                return "Overcast";
  return "Night / Low light";
}

void sendSensorData(float temperature, float humidity,
                    float soilMoisture, float lux,
                    const String &lightCond, int rawSoil, int rawLdr) {
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
    return;
  }

  HTTPClient http;
  http.begin(String(API_BASE_URL) + "/api/v1/iot/sensor-reading");
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Device-Token", DEVICE_TOKEN);
  http.addHeader("X-Device-ID", DEVICE_ID);

  JsonDocument doc;
  doc["device_id"] = DEVICE_ID;
  doc["field_id"] = FARMER_FIELD_ID;
  doc["temperature"] = round(temperature * 10) / 10.0;
  doc["humidity"] = round(humidity * 10) / 10.0;
  doc["soil_moisture"] = round(soilMoisture * 10) / 10.0;
  doc["lux"] = round(lux);
  doc["light_condition"] = lightCond;
  doc["raw_soil_adc"] = rawSoil;
  doc["raw_ldr_adc"] = rawLdr;
  doc["ldr_digital"] = (bool)!digitalRead(LDR_DIGITAL_PIN);

  String body;
  serializeJson(doc, body);

  int code = http.POST(body);
  if (code == 200 || code == 201) {
    Serial.println("[IoT] Sensor data sent OK");
  } else {
    Serial.printf("[IoT] Sensor POST failed: HTTP %d\n", code);
    Serial.println(http.getString());
  }
  http.end();
}
#endif

#if DEVICE_ROLE == DEVICE_ROLE_CAMERA_NODE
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
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
    return;
  }

  Serial.println("[CAM] Capturing image...");
  setFlash(ENABLE_FLASH_ON_CAP);
  delay(200);

  camera_fb_t *fb = esp_camera_fb_get();
  setFlash(false);

  if (!fb) {
    Serial.println("[CAM] Capture failed");
    return;
  }

  Serial.printf("[CAM] Image: %u bytes\n", fb->len);

  WiFiClient client;
  String host = String(API_BASE_URL);
  host.replace("http://", "");

  int colonIdx = host.indexOf(':');
  String serverHost = colonIdx >= 0 ? host.substring(0, colonIdx) : host;
  int serverPort = colonIdx >= 0 ? host.substring(colonIdx + 1).toInt() : 80;

  if (!client.connect(serverHost.c_str(), serverPort)) {
    Serial.println("[CAM] TCP connect failed");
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

  esp_camera_fb_return(fb);
}
#endif

void setup() {
  Serial.begin(SERIAL_BAUD);
  Serial.println();
  Serial.println("=== AgriAI ESP32 Node ===");
  Serial.printf("[BOOT] Role: %s\n", roleName());

#if DEVICE_ROLE == DEVICE_ROLE_SENSOR_HUB
  pinMode(LDR_DIGITAL_PIN, INPUT);
  #if STATUS_LED_PIN >= 0
  pinMode(STATUS_LED_PIN, OUTPUT);
  digitalWrite(STATUS_LED_PIN, LOW);
  #endif
  analogReadResolution(12);
  analogSetPinAttenuation(SOIL_MOISTURE_PIN, ADC_11db);
  analogSetPinAttenuation(LDR_ANALOG_PIN, ADC_11db);
  dht.begin();
  Serial.println("[DHT22] Initialized");
#endif

#if DEVICE_ROLE == DEVICE_ROLE_CAMERA_NODE
#if FLASH_LED_PIN >= 0
  pinMode(FLASH_LED_PIN, OUTPUT);
  setFlash(false);
#endif
  cameraReady = initCamera();
#endif

  connectWiFi();

#if ENABLE_NTP
  configTime(NTP_TIMEZONE_OFFSET, 0, "pool.ntp.org", "time.nist.gov");
#endif

  Serial.println("[BOOT] Ready - starting main loop");
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[WiFi] Reconnecting...");
    connectWiFi();
  }

  unsigned long now = millis();

#if DEVICE_ROLE == DEVICE_ROLE_SENSOR_HUB
  if (now - lastSensorSend >= SENSOR_INTERVAL_MS || lastSensorSend == 0) {
    lastSensorSend = now;

    float humidity = dht.readHumidity();
    float temperature = dht.readTemperature();
    if (isnan(humidity) || isnan(temperature)) {
      Serial.println("[DHT22] Read failed - skipping");
    } else {
      Serial.printf("[DHT22] Temp: %.1fC  Humidity: %.1f%%\n", temperature, humidity);

      int rawSoil = analogRead(SOIL_MOISTURE_PIN);
      float soilMoisture = soilMoisturePercent(rawSoil);
      Serial.printf("[SOIL]  ADC: %d  Moisture: %.1f%%\n", rawSoil, soilMoisture);

      int rawLdr = analogRead(LDR_ANALOG_PIN);
      float lux = ldrToLux(rawLdr);
      String lightC = lightCondition(lux);
      Serial.printf("[LDR]   ADC: %d  Lux: %.0f  Condition: %s\n", rawLdr, lux, lightC.c_str());

      sendSensorData(temperature, humidity, soilMoisture, lux, lightC, rawSoil, rawLdr);
    }
  }
#endif

#if DEVICE_ROLE == DEVICE_ROLE_CAMERA_NODE
  if (cameraReady && (now - lastPhotoCap >= PHOTO_INTERVAL_MS || lastPhotoCap == 0)) {
    lastPhotoCap = now;
    captureAndSendPhoto();
  }
#endif

  delay(1000);
}
