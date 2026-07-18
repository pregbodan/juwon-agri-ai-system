/**
 * AgriAI ESP32-S3 firmware scaffold
 * =================================
 *
 * This sketch keeps the telemetry flow, but adds the shared WiFi setup portal
 * and two status LEDs:
 * - WiFi LED: on when the ESP32-S3 is connected to the wireless network
 * - Backend LED: on when the last telemetry post to the website succeeded
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include "DHT.h"
#include "time.h"
#include "../common/AgriAiWifiPortal.h"
#include "config.h"

DHT dht(DHT_PIN, DHT_TYPE);
AgriAiWifiPortal portal("agriwifi", "AgriAI-Setup", "AgriAi12345", {
  WIFI_LED_PIN,
  BACKEND_LED_PIN,
  WIFI_LED_ACTIVE_LOW == 1,
  BACKEND_LED_ACTIVE_LOW == 1,
});

unsigned long lastSensorSend = 0;
unsigned long lastReconnectAttempt = 0;

static const char *roleName() {
  return "esp32-s3 node";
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
  if (!portal.stationConnected() && !connectWiFiNow()) {
    portal.setBackendConnected(false);
    return;
  }

  HTTPClient http;
  String apiBaseUrl = portal.currentBackendUrl();
  if (apiBaseUrl.length() == 0) {
    apiBaseUrl = API_BASE_URL;
  }

  http.begin(apiBaseUrl + "/api/v1/iot/sensor-reading");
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
    portal.setBackendConnected(true);
  } else {
    Serial.printf("[IoT] Sensor POST failed: HTTP %d\n", code);
    Serial.println(http.getString());
    portal.setBackendConnected(false);
  }
  http.end();
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  Serial.println();
  Serial.println("=== AgriAI ESP32-S3 Node ===");
  Serial.printf("[BOOT] Role: %s\n", roleName());

  portal.begin(DEVICE_ID, WIFI_SSID, WIFI_PASSWORD, API_BASE_URL);
  pinMode(LDR_DIGITAL_PIN, INPUT);
  analogReadResolution(12);
  analogSetPinAttenuation(SOIL_MOISTURE_PIN, ADC_11db);
  analogSetPinAttenuation(LDR_ANALOG_PIN, ADC_11db);
  dht.begin();
  Serial.println("[DHT22] Initialized");

  connectWiFiNow();

#if ENABLE_NTP
  configTime(NTP_TIMEZONE_OFFSET, 0, "pool.ntp.org", "time.nist.gov");
#endif

  Serial.println("[BOOT] Ready - starting main loop");
}

void loop() {
  portal.loop();

  if (!portal.stationConnected() && millis() - lastReconnectAttempt > WIFI_RETRY_DELAY) {
    lastReconnectAttempt = millis();
    connectWiFiNow();
  }

  unsigned long now = millis();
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

  delay(1000);
}
