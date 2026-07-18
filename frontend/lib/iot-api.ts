import api from "@/lib/api";

// ── IoT / Sensor types ────────────────────────────────────────────────────────

export interface LatestReading {
  device_id:       string;
  field_name:      string | null;
  temperature:     number;
  humidity:        number;
  soil_moisture:   number;
  lux:             number;
  light_condition: string;
  ldr_digital:     boolean;
  alerts:          string[];
  last_seen:       string;
}

export interface SensorReading {
  id:              number;
  device_id:       string;
  temperature:     number;
  humidity:        number;
  soil_moisture:   number;
  lux:             number;
  light_condition: string;
  ldr_digital:     boolean;
  alert_drought:   boolean;
  alert_heat:      boolean;
  alert_frost:     boolean;
  alert_dark:      boolean;
  created_at:      string;
}

export interface SensorStats {
  avg_temperature:   number;
  avg_humidity:      number;
  avg_soil_moisture: number;
  avg_lux:           number;
  min_temperature:   number;
  max_temperature:   number;
  reading_count:     number;
  period_hours:      number;
}

export interface DeviceOut {
  id:          number;
  device_id:   string;
  field_name:  string | null;
  user_id?:    number | null;
  device_type: string;
  is_active:   boolean;
  last_seen:   string | null;
  created_at:  string;
  device_token?: string; // only returned on register
}

export interface AutoDetectOut {
  device_id:         string;
  pest_detected:     string;
  severity:          string;
  confidence:        number;
  pesticide_rec:     string;
  compliance_status: string;
  created_at:        string;
}

// ── IoT API calls ─────────────────────────────────────────────────────────────

export const iotApi = {
  latest:        ()                      => api.get<LatestReading[]>("/api/v1/iot/latest"),
  devices:       ()                      => api.get<DeviceOut[]>("/api/v1/iot/devices"),
  readings:      (deviceId: string, hours = 24, limit = 200) =>
    api.get<SensorReading[]>(`/api/v1/iot/readings/${deviceId}?hours=${hours}&limit=${limit}`),
  stats:         (deviceId: string, hours = 24) =>
    api.get<SensorStats>(`/api/v1/iot/stats/${deviceId}?hours=${hours}`),
  autoDetections: (limit = 20)           => api.get<AutoDetectOut[]>(`/api/v1/iot/auto-detections?limit=${limit}`),
  registerDevice: (payload: { device_id: string; field_name?: string; device_type: DeviceOut["device_type"] }) =>
    api.post<DeviceOut>("/api/v1/iot/devices/register", payload),
  deleteDevice: (deviceId: string) =>
    api.delete(`/api/v1/iot/devices/${deviceId}`),
};
