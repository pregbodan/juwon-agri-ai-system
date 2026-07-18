#pragma once

#include <Arduino.h>
#include <WiFi.h>
#include <Preferences.h>
#include <WebServer.h>

struct AgriAiLedConfig {
  int wifi_led_pin = -1;
  int backend_led_pin = -1;
  bool wifi_led_active_low = false;
  bool backend_led_active_low = false;
};

class AgriAiWifiPortal {
 public:
  AgriAiWifiPortal(const char *prefs_namespace, const char *ap_prefix, const char *ap_password, AgriAiLedConfig leds)
  : server(80), prefsNamespace(prefs_namespace), apPrefix(ap_prefix), apPassword(ap_password), ledConfig(leds) {}

  void begin(const String &device_id, const String &default_ssid, const String &default_password, const String &default_backend_url) {
    deviceId = device_id;
    fallbackSsid = default_ssid;
    fallbackPassword = default_password;
    fallbackBackendUrl = default_backend_url;

    if (ledConfig.wifi_led_pin >= 0) {
      pinMode(ledConfig.wifi_led_pin, OUTPUT);
    }
    if (ledConfig.backend_led_pin >= 0) {
      pinMode(ledConfig.backend_led_pin, OUTPUT);
    }

    WiFi.mode(WIFI_AP_STA);
    WiFi.softAP(apName().c_str(), apPassword);

    loadCredentials();
    setupRoutes();
    server.begin();
    syncLeds();
  }

  void loop() {
    server.handleClient();
    syncLeds();

    if (rebootAt > 0 && millis() >= rebootAt) {
      ESP.restart();
    }
  }

  void connectStation() {
    WiFi.mode(WIFI_AP_STA);
    WiFi.setAutoReconnect(true);
    WiFi.persistent(false);
    WiFi.begin(wifiSsid.c_str(), wifiPassword.c_str());
  }

  void setBackendConnected(bool connected) {
    backendConnected = connected;
    backendConnectedAt = connected ? millis() : backendConnectedAt;
    syncLeds();
  }

  bool stationConnected() const {
    return WiFi.status() == WL_CONNECTED;
  }

  String currentSsid() const {
    return wifiSsid;
  }

  String currentPassword() const {
    return wifiPassword;
  }

  String currentBackendUrl() const {
    return backendUrl;
  }

  String stationIp() const {
    return WiFi.localIP().toString();
  }

  String apIp() const {
    return WiFi.softAPIP().toString();
  }

  String apSsid() const {
    return apName();
  }

  String backendStatus() const {
    return backendConnected ? "Connected" : "Disconnected";
  }

 private:
  WebServer server;
  Preferences prefs;
  String prefsNamespace;
  String apPrefix;
  const char *apPassword;
  AgriAiLedConfig ledConfig;
  String deviceId;
  String fallbackSsid;
  String fallbackPassword;
  String fallbackBackendUrl;
  String wifiSsid;
  String wifiPassword;
  String backendUrl;
  bool backendConnected = false;
  unsigned long backendConnectedAt = 0;
  unsigned long rebootAt = 0;

  String apName() const {
    return String(apPrefix) + "-" + deviceId;
  }

  void loadCredentials() {
    prefs.begin(prefsNamespace.c_str(), false);
    wifiSsid = prefs.getString("wifi_ssid", fallbackSsid);
    wifiPassword = prefs.getString("wifi_password", fallbackPassword);
    backendUrl = prefs.getString("backend_url", fallbackBackendUrl.c_str());
    normalizeBackendUrl(backendUrl);
    prefs.end();
  }

  void saveCredentials(const String &ssid, const String &password, const String &apiBaseUrl) {
    prefs.begin(prefsNamespace.c_str(), false);
    prefs.putString("wifi_ssid", ssid);
    prefs.putString("wifi_password", password);
    prefs.putString("backend_url", apiBaseUrl);
    prefs.end();
  }

  void setupRoutes() {
    server.on("/", HTTP_GET, [this]() { renderHome(); });
    server.on("/wifi", HTTP_GET, [this]() { renderHome(); });
    server.on("/save", HTTP_POST, [this]() { handleSave(); });
    server.onNotFound([this]() { renderHome(); });
  }

  String htmlEscape(const String &value) const {
    String out;
    out.reserve(value.length() + 8);
    for (size_t i = 0; i < value.length(); ++i) {
      char c = value[i];
      switch (c) {
        case '&': out += F("&amp;"); break;
        case '<': out += F("&lt;"); break;
        case '>': out += F("&gt;"); break;
        case '"': out += F("&quot;"); break;
        default: out += c; break;
      }
    }
    return out;
  }

  void renderHome() {
    String page;
    page.reserve(2200);
    page += F("<!doctype html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>");
    page += F("<title>AgriAI WiFi Setup</title>");
    page += F("<style>body{font-family:Arial,sans-serif;background:#f4f7f5;color:#102018;padding:24px;max-width:720px;margin:auto}");
    page += F("h1{color:#1f7a4d}.card{background:#fff;border-radius:16px;padding:20px;box-shadow:0 8px 24px rgba(0,0,0,.06);margin-bottom:18px}");
    page += F("input{width:100%;padding:12px;margin:8px 0 14px;border:1px solid #cfd8d3;border-radius:10px;font-size:16px}");
    page += F("button{background:#1f7a4d;color:#fff;border:0;border-radius:10px;padding:12px 18px;font-size:16px;cursor:pointer}");
    page += F(".muted{color:#607168;font-size:14px}.ok{color:#1f7a4d;font-weight:700}.bad{color:#b45309;font-weight:700}");
    page += F("</style></head><body>");
    page += F("<h1>AgriAI WiFi Setup</h1>");
    page += F("<div class='card'><p class='muted'>Device: <strong>");
    page += htmlEscape(deviceId);
    page += F("</strong></p><p class='muted'>Access point: <strong>");
    page += htmlEscape(apName());
    page += F("</strong></p><p class='muted'>AP IP: <strong>");
    page += apIp();
    page += F("</strong></p><p class='muted'>Station IP: <strong>");
    page += stationIp();
    page += F("</strong></p><p class='muted'>WiFi: <span class='");
    page += stationConnected() ? F("ok") : F("bad");
    page += F("'>");
    page += stationConnected() ? F("Connected") : F("Disconnected");
    page += F("</span></p><p class='muted'>Backend: <span class='");
    page += backendConnected ? F("ok") : F("bad");
    page += F("'>");
    page += backendStatus();
    page += F("</span></p></div>");
    page += F("<div class='card'><form method='POST' action='/save'>");
    page += F("<label>WiFi SSID</label><input name='ssid' value='");
    page += htmlEscape(wifiSsid);
    page += F("' required><label>WiFi Password</label><input name='password' type='password' value='");
    page += htmlEscape(wifiPassword);
    page += F("'><label>App Base URL</label><input name='backend_url' value='");
    page += htmlEscape(backendUrl);
    page += F("'>");
    page += F("<button type='submit'>Save settings</button></form>");
    page += F("<p class='muted'>After saving, the board reconnects to the new network automatically and uses the new backend URL.</p></div>");
    page += F("</body></html>");
    server.send(200, "text/html", page);
  }

  void handleSave() {
    if (!server.hasArg("ssid")) {
      server.send(400, "text/plain", "SSID is required");
      return;
    }

    String newSsid = server.arg("ssid");
    String newPassword = server.hasArg("password") ? server.arg("password") : "";
    String newBackendUrl = server.hasArg("backend_url") ? server.arg("backend_url") : fallbackBackendUrl;
    newSsid.trim();
    newBackendUrl.trim();

    if (newSsid.isEmpty()) {
      server.send(400, "text/plain", "SSID is required");
      return;
    }

    if (newBackendUrl.isEmpty()) {
      newBackendUrl = fallbackBackendUrl;
    }
    normalizeBackendUrl(newBackendUrl);

    wifiSsid = newSsid;
    wifiPassword = newPassword;
    backendUrl = newBackendUrl;
    saveCredentials(wifiSsid, wifiPassword, backendUrl);

    String reply = F("<!doctype html><html><body style='font-family:Arial;padding:24px'>");
    reply += F("<h2>Settings saved</h2><p>The board will reconnect now using the updated WiFi and backend URL.</p></body></html>");
    server.send(200, "text/html", reply);

    rebootAt = millis() + 1500;
  }

  void syncLeds() {
    setLed(ledConfig.wifi_led_pin, ledConfig.wifi_led_active_low, stationConnected());
    setLed(ledConfig.backend_led_pin, ledConfig.backend_led_active_low, backendConnected);
  }

  void setLed(int pin, bool activeLow, bool on) {
    if (pin < 0) {
      return;
    }
    digitalWrite(pin, activeLow ? (on ? LOW : HIGH) : (on ? HIGH : LOW));
  }

  void normalizeBackendUrl(String &value) const {
    value.trim();
    while (value.endsWith("/")) {
      value.remove(value.length() - 1);
    }
  }
};
