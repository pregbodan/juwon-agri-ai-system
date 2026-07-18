"use client";
import { useEffect, useState, useCallback } from "react";
import {
  Wifi,
  RefreshCw,
  Plus,
  Cpu,
  AlertTriangle,
  Bug,
  Trash2,
} from "lucide-react";
import toast from "react-hot-toast";
import {
  iotApi,
  LatestReading,
  SensorReading,
  SensorStats,
  AutoDetectOut,
  DeviceOut,
} from "@/lib/iot-api";
import {
  CircularGauge,
  BarGauge,
  LightIndicator,
  AlertBanner,
  OnlineDot,
} from "@/components/ui/sensors";
import { ComplianceBadge, SeverityBadge, Spinner } from "@/components/ui/shared";
import { SensorHistoryChart } from "@/components/charts/SensorCharts";

const REFRESH_INTERVAL = 30_000;
const CONNECTION_WINDOW_MS = 10 * 60 * 1000;

const DEV_BOARD_FIRMWARE = {
  title: "ESP32 dev board firmware",
  note: "Use this for the sensor hub role.",
  files: [
    "esp32-firmware/esp32_dev_board/esp32_dev_board.ino",
    "esp32-firmware/esp32_dev_board/config.h",
    "esp32-firmware/HARDWARE_SETUP.md",
    "esp32-firmware/IOT_SETUP.md",
  ],
};

const CAM_FIRMWARE = {
  title: "AI Thinker ESP32-CAM firmware",
  note: "Use this for the camera node role.",
  files: [
    "esp32-firmware/esp32_cam/esp32_cam.ino",
    "esp32-firmware/esp32_cam/config.h",
    "esp32-firmware/IOT_SETUP.md",
    "esp32-firmware/wiring_diagram.svg",
  ],
};

const S3_FIRMWARE = {
  title: "ESP32 S3 firmware",
  note: "Use this scaffold for the S3 sensor hub role.",
  files: [
    "esp32-firmware/esp32_s3/esp32_s3.ino",
    "esp32-firmware/esp32_s3/config.h",
    "esp32-firmware/esp32_s3/README.md",
    "esp32-firmware/IOT_SETUP.md",
  ],
};

const DEVICE_TYPE_OPTIONS: Array<{
  value: DeviceOut["device_type"];
  label: string;
}> = [
  { value: "esp32_dev_board", label: "ESP32 dev board" },
  { value: "ai_thinker_esp32_cam", label: "AI Thinker ESP32-CAM" },
  { value: "esp32_s3", label: "ESP32 S3" },
];

function parseBackendDate(value: string | null | undefined): number {
  if (!value) {
    return 0;
  }

  const normalized = /z$|[+-]\d{2}:\d{2}$/i.test(value) ? value : `${value}Z`;
  const ms = Date.parse(normalized);
  return Number.isNaN(ms) ? 0 : ms;
}

export default function SensorsPage() {
  const [latest, setLatest] = useState<LatestReading[]>([]);
  const [devices, setDevices] = useState<DeviceOut[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [readings, setReadings] = useState<SensorReading[]>([]);
  const [stats, setStats] = useState<SensorStats | null>(null);
  const [detections, setDetections] = useState<AutoDetectOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [chartHours, setChartHours] = useState(24);
  const [showRegister, setShowRegister] = useState(false);
  const [regForm, setRegForm] = useState({
    device_id: "",
    field_name: "",
    device_type: "esp32_dev_board" as DeviceOut["device_type"],
  });
  const [regLoading, setRegLoading] = useState(false);
  const [newToken, setNewToken] = useState<string | null>(null);
  const loadOverview = useCallback(async () => {
    try {
      const [latRes, devRes, detRes] = await Promise.all([
        iotApi.latest(),
        iotApi.devices(),
        iotApi.autoDetections(10),
      ]);
      setLatest(latRes.data);
      setDevices(devRes.data);
      setDetections(detRes.data);
      setSelected((current) => {
        if (current && devRes.data.some((device) => device.device_id === current)) {
          return current;
        }
        return devRes.data[0]?.device_id ?? latRes.data[0]?.device_id ?? null;
      });
    } catch {
      // silently ignore live refresh hiccups
    } finally {
      setLoading(false);
    }
  }, []);

  const loadDeviceDetail = useCallback(
    async (deviceId: string) => {
      try {
        const [rRes, sRes] = await Promise.all([
          iotApi.readings(deviceId, chartHours),
          iotApi.stats(deviceId, chartHours),
        ]);
        setReadings(rRes.data);
        setStats(sRes.data);
      } catch {
        // leave the current detail view in place
      }
    },
    [chartHours]
  );

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  useEffect(() => {
    const id = setInterval(loadOverview, REFRESH_INTERVAL);
    return () => clearInterval(id);
  }, [loadOverview]);

  useEffect(() => {
    if (selected) {
      loadDeviceDetail(selected);
    } else {
      setReadings([]);
      setStats(null);
    }
  }, [selected, loadDeviceDetail]);

  const registerDevice = async () => {
    if (!regForm.device_id.trim()) {
      toast.error("Device ID is required");
      return;
    }

    setRegLoading(true);
    try {
      const res = await iotApi.registerDevice(regForm);
      setNewToken(res.data.device_token ?? null);
      toast.success("Device registered!");
      setRegForm({
        device_id: "",
        field_name: "",
        device_type: "esp32_dev_board",
      });
      await loadOverview();
    } catch (e: any) {
      toast.error(e?.response?.data?.detail ?? "Registration failed");
    } finally {
      setRegLoading(false);
    }
  };

  const removeDevice = async (deviceId: string) => {
    const confirmed = window.confirm(
      `Remove device ${deviceId}? This cannot be undone.`
    );
    if (!confirmed) return;

    try {
      await iotApi.deleteDevice(deviceId);
      toast.success("Device removed");
      setSelected((current) => (current === deviceId ? null : current));
      await loadOverview();
    } catch (e: any) {
      toast.error(e?.response?.data?.detail ?? "Failed to remove device");
    }
  };

  const selectedReading = latest.find((r) => r.device_id === selected);
  const selectedDevice = devices.find((d) => d.device_id === selected);

  const soilWarning = selectedReading ? selectedReading.soil_moisture < 35 : false;
  const soilDanger = selectedReading ? selectedReading.soil_moisture < 20 : false;
  const tempWarning = selectedReading ? selectedReading.temperature > 33 : false;
  const tempDanger = selectedReading ? selectedReading.temperature > 38 : false;
  const humWarning = selectedReading ? selectedReading.humidity < 30 : false;

  const getFreshestLastSeen = (device: DeviceOut) => {
    const latestReading = latest.find((r) => r.device_id === device.device_id);
    const deviceSeen = parseBackendDate(device.last_seen);
    const readingSeen = parseBackendDate(latestReading?.last_seen);
    const freshest = Math.max(deviceSeen, readingSeen);
    return freshest > 0 ? freshest : null;
  };

  const isConnected = (device: DeviceOut) => {
    const lastSeen = getFreshestLastSeen(device);
    if (!lastSeen) return false;
    return Date.now() - lastSeen <= CONNECTION_WINDOW_MS;
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center pt-20">
        <div className="text-center space-y-3">
          <Spinner size={32} />
          <p className="text-sm text-gray-400">Connecting to sensors...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto space-y-8">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Wifi className="text-agri-green" size={24} /> Device Manager
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Add ESP devices, check connection status, and open the matching firmware bundle.
          </p>
        </div>
        <div className="flex gap-2">
          <button onClick={loadOverview} className="btn-secondary flex items-center gap-2 text-sm py-2">
            <RefreshCw size={14} /> Refresh
          </button>
          <button
            onClick={() => {
              setNewToken(null);
              setRegForm({
                device_id: "",
                field_name: "",
                device_type: "esp32_dev_board",
              });
              setShowRegister(true);
            }}
            className="btn-primary flex items-center gap-2 text-sm py-2"
          >
            <Plus size={14} /> Add device
          </button>
        </div>
      </div>

      {devices.length === 0 && (
        <div className="card text-center py-16 space-y-4">
          <Cpu size={40} className="mx-auto text-gray-200" />
          <p className="text-gray-500 font-medium">No ESP32 nodes registered yet</p>
          <p className="text-sm text-gray-400 max-w-sm mx-auto">
            Add a device, choose the ESP type, and then open the firmware bundle below for the code paths you need.
          </p>
          <button
            onClick={() => {
              setNewToken(null);
              setRegForm({
                device_id: "",
                field_name: "",
                device_type: "esp32_dev_board",
              });
              setShowRegister(true);
            }}
            className="btn-primary mx-auto"
          >
            Register first device
          </button>
        </div>
      )}

      {devices.length > 0 && (
        <>
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {devices.map((device) => {
              const connected = isConnected(device);
              const liveReading = latest.find((r) => r.device_id === device.device_id);
              const deviceTypeLabel =
                DEVICE_TYPE_OPTIONS.find((item) => item.value === device.device_type)?.label ??
                device.device_type;
              const freshestSeen = getFreshestLastSeen(device);

              return (
                <button
                  key={device.device_id}
                  onClick={() => setSelected(device.device_id)}
                  className={`flex items-start justify-between gap-3 px-4 py-4 rounded-xl border transition-all text-left ${
                    selected === device.device_id
                      ? "border-agri-green bg-green-50 shadow-sm"
                      : "border-gray-200 bg-white hover:border-gray-300"
                  }`}
                >
                  <div className="flex items-start gap-3 min-w-0">
                    <Cpu
                      size={18}
                      className={selected === device.device_id ? "text-agri-green mt-0.5" : "text-gray-400 mt-0.5"}
                    />
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-gray-900 truncate">
                        {device.field_name ?? device.device_id}
                      </p>
                      <p className="text-xs text-gray-400 truncate">{deviceTypeLabel}</p>
                      <p className={`text-xs mt-1 ${connected ? "text-green-600" : "text-gray-400"}`}>
                        {connected ? "Connected" : "Disconnected"}
                      </p>
                      <p className="text-[11px] text-gray-400 mt-0.5">
                        {freshestSeen
                          ? `Last seen ${new Date(freshestSeen).toLocaleString("en-NG", {
                              day: "numeric",
                              month: "short",
                              hour: "2-digit",
                              minute: "2-digit",
                            })}`
                          : "No telemetry yet"}
                      </p>
                    </div>
                  </div>
                  <div className="flex flex-col items-end gap-2">
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        removeDevice(device.device_id);
                      }}
                      className="text-gray-400 hover:text-red-600 transition-colors"
                      aria-label={`Remove ${device.device_id}`}
                    >
                      <Trash2 size={16} />
                    </button>
                    {liveReading?.alerts?.length ? (
                      <span className="w-5 h-5 bg-red-500 text-white text-xs rounded-full flex items-center justify-center font-bold">
                        {liveReading.alerts.length}
                      </span>
                    ) : (
                      <span className="text-[11px] text-gray-400">No alerts</span>
                    )}
                  </div>
                </button>
              );
            })}
          </div>

          <div className="card space-y-5">
            <div className="flex items-center justify-between flex-wrap gap-2">
              <div>
                <h2 className="text-sm font-semibold text-gray-700 flex items-center gap-2">
                  <Cpu size={16} className="text-agri-green" />
                  Firmware code paths
                </h2>
                <p className="text-xs text-gray-400 mt-1">
                  Each board type has its own sketch and config folder below.
                </p>
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              {[DEV_BOARD_FIRMWARE, S3_FIRMWARE, CAM_FIRMWARE].map((firmware) => (
                <div key={firmware.title} className="rounded-xl border border-gray-100 bg-gray-50 p-4">
                  <h3 className="font-semibold text-gray-900">{firmware.title}</h3>
                  <p className="text-xs text-gray-500 mt-1">{firmware.note}</p>
                  <ul className="mt-3 space-y-1 text-sm text-gray-700">
                    {firmware.files.map((file) => (
                      <li key={file} className="font-mono text-xs break-all">
                        {file}
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>

          {selectedDevice && !selectedReading && (
            <div className="card text-center py-10 space-y-3">
              <AlertTriangle size={28} className="mx-auto text-amber-500" />
              <p className="text-gray-900 font-semibold">No live reading yet</p>
              <p className="text-sm text-gray-500 max-w-md mx-auto">
                {selectedDevice.field_name ?? selectedDevice.device_id} is registered, but it has not sent a sensor update yet.
              </p>
            </div>
          )}

          {selectedReading && (
            <>
              {selectedReading.alerts.length > 0 && (
                <AlertBanner alerts={selectedReading.alerts} />
              )}

              <div className="card">
                <div className="flex items-center justify-between mb-6">
                  <h2 className="text-sm font-semibold text-gray-700">
                    Live readings - {selectedReading.field_name ?? selectedReading.device_id}
                  </h2>
                  <OnlineDot lastSeen={selectedReading.last_seen} />
                </div>

                <div className="grid grid-cols-2 md:grid-cols-4 gap-6 place-items-center mb-8">
                  <CircularGauge
                    value={selectedReading.temperature}
                    max={50}
                    label="Temperature"
                    unit="C"
                    color="red"
                    size={130}
                    warning={tempWarning}
                    danger={tempDanger}
                  />
                  <CircularGauge
                    value={selectedReading.humidity}
                    max={100}
                    label="Humidity"
                    unit="%"
                    color="blue"
                    size={130}
                    warning={humWarning}
                  />
                  <CircularGauge
                    value={selectedReading.soil_moisture}
                    max={100}
                    label="Soil Moisture"
                    unit="%"
                    color="green"
                    size={130}
                    warning={soilWarning}
                    danger={soilDanger}
                  />
                  <LightIndicator
                    condition={selectedReading.light_condition}
                    lux={selectedReading.lux}
                    ldrDigital={selectedReading.ldr_digital}
                  />
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-4 border-t border-gray-50">
                  <BarGauge
                    value={selectedReading.temperature}
                    max={50}
                    label="Temperature"
                    unit="C"
                    thresholds={{ warn: 33, danger: 38 }}
                  />
                  <BarGauge value={selectedReading.humidity} max={100} label="Humidity" unit="%" />
                  <BarGauge
                    value={selectedReading.soil_moisture}
                    max={100}
                    label="Soil Moisture"
                    unit="%"
                    thresholds={{ warn: 35, danger: 20 }}
                  />
                  <BarGauge
                    value={Math.min(selectedReading.lux / 1000, 100)}
                    max={100}
                    label={`Light (${Math.round(selectedReading.lux).toLocaleString()} lux)`}
                    unit=" klux"
                  />
                </div>
              </div>

              {stats && (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  {[
                    { label: "Avg temperature", value: `${stats.avg_temperature}C` },
                    { label: "Avg humidity", value: `${stats.avg_humidity}%` },
                    { label: "Avg soil moisture", value: `${stats.avg_soil_moisture}%` },
                    { label: "Readings taken", value: stats.reading_count.toString() },
                  ].map(({ label, value }) => (
                    <div key={label} className="card py-4">
                      <p className="text-xs text-gray-400">{label}</p>
                      <p className="text-xl font-semibold text-gray-900 mt-1">{value}</p>
                    </div>
                  ))}
                </div>
              )}

              <div className="card">
                <div className="flex items-center justify-between mb-5">
                  <h2 className="text-sm font-semibold text-gray-700">Historical trends</h2>
                  <div className="flex gap-1">
                    {[6, 24, 48, 168].map((h) => (
                      <button
                        key={h}
                        onClick={() => setChartHours(h)}
                        className={`text-xs px-3 py-1.5 rounded-lg transition-colors ${
                          chartHours === h
                            ? "bg-agri-green text-white"
                            : "bg-gray-100 text-gray-500 hover:bg-gray-200"
                        }`}
                      >
                        {h < 24 ? `${h}h` : h === 168 ? "7d" : `${h / 24}d`}
                      </button>
                    ))}
                  </div>
                </div>
                <SensorHistoryChart readings={readings} />
              </div>
            </>
          )}

          {detections.length > 0 && (
            <div className="card">
              <h2 className="text-sm font-semibold text-gray-700 mb-4 flex items-center gap-2">
                <Bug size={16} className="text-agri-green" />
                Automatic pest detections
              </h2>
              <div className="divide-y divide-gray-50">
                {detections.map((d, i) => (
                  <div key={i} className="flex items-center justify-between py-3 text-sm">
                    <div>
                      <p className="font-medium text-gray-900">{d.pest_detected}</p>
                      <p className="text-xs text-gray-400">
                        {d.device_id} ·{" "}
                        {new Date(d.created_at).toLocaleString("en-NG", {
                          day: "numeric",
                          month: "short",
                          hour: "2-digit",
                          minute: "2-digit",
                        })}
                      </p>
                    </div>
                    <div className="flex items-center gap-3">
                      <SeverityBadge severity={d.severity} />
                      <div className="text-right">
                        <p className="text-xs font-medium text-gray-700">{d.pesticide_rec}</p>
                        <ComplianceBadge status={d.compliance_status} />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}

      {showRegister && (
        <div className="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-md p-6 space-y-5">
            {newToken ? (
              <>
                <h3 className="text-lg font-bold text-gray-900">Device registered ✅</h3>
                <p className="text-sm text-gray-500">
                  Copy this token into <code className="bg-gray-100 px-1 rounded">config.h</code>{" "}
                  as <code className="bg-gray-100 px-1 rounded">DEVICE_TOKEN</code>.
                  It will <strong>not be shown again.</strong>
                </p>
                <div className="bg-gray-900 text-green-400 font-mono text-xs rounded-lg p-4 break-all select-all">
                  {newToken}
                </div>
                <button
                  onClick={() => {
                    setShowRegister(false);
                    setNewToken(null);
                    setRegForm({
                      device_id: "",
                      field_name: "",
                      device_type: "esp32_dev_board",
                    });
                  }}
                  className="btn-primary w-full"
                >
                  Done
                </button>
              </>
            ) : (
              <>
                <h3 className="text-lg font-bold text-gray-900">Register ESP32 node</h3>
                <p className="text-sm text-gray-500">
                  Enter the Device ID you set in <code className="bg-gray-100 px-1 rounded">config.h</code>.
                </p>
                <div className="space-y-3">
                  <div>
                    <label className="label">Device ID *</label>
                    <input
                      type="text"
                      className="input"
                      placeholder="ESP32CAM-FIELD-001"
                      value={regForm.device_id}
                      onChange={(e) => setRegForm((p) => ({ ...p, device_id: e.target.value }))}
                    />
                  </div>
                  <div>
                    <label className="label">ESP type *</label>
                    <select
                      className="input"
                      value={regForm.device_type}
                      onChange={(e) =>
                        setRegForm((p) => ({
                          ...p,
                          device_type: e.target.value as DeviceOut["device_type"],
                        }))
                      }
                    >
                      {DEVICE_TYPE_OPTIONS.map((option) => (
                        <option key={option.value} value={option.value}>
                          {option.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="label">Field / Location name</label>
                    <input
                      type="text"
                      className="input"
                      placeholder="North field"
                      value={regForm.field_name}
                      onChange={(e) => setRegForm((p) => ({ ...p, field_name: e.target.value }))}
                    />
                  </div>
                </div>
                <div className="flex gap-3 pt-2">
                <button
                  onClick={() => {
                    setShowRegister(false);
                    setNewToken(null);
                  }}
                  className="btn-secondary flex-1"
                >
                  Cancel
                </button>
                  <button
                    onClick={registerDevice}
                    disabled={regLoading}
                    className="btn-primary flex-1 flex justify-center"
                  >
                    {regLoading ? <Spinner size={18} /> : "Register"}
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
