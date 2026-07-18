"use client";
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer, ReferenceLine,
} from "recharts";
import { SensorReading } from "@/lib/iot-api";

interface ChartData {
  time:         string;
  temperature:  number;
  humidity:     number;
  soil_moisture: number;
  lux_scaled:   number;   // lux / 1000 so it fits on same axis
}

function toChartData(readings: SensorReading[]): ChartData[] {
  return [...readings]
    .reverse()
    .map((r) => ({
      time:          new Date(r.created_at).toLocaleTimeString("en-NG", {
                       hour: "2-digit", minute: "2-digit",
                     }),
      temperature:   r.temperature,
      humidity:      r.humidity,
      soil_moisture: r.soil_moisture,
      lux_scaled:    Math.round(r.lux / 1000),
    }));
}

const TICK_STYLE = { fontSize: 11, fill: "#9CA3AF" };

export function SensorHistoryChart({ readings }: { readings: SensorReading[] }) {
  const data = toChartData(readings);
  if (!data.length) {
    return (
      <div className="flex items-center justify-center h-48 text-sm text-gray-400">
        No historical data yet.
      </div>
    );
  }

  // Deduplicate x-axis — show every nth label to avoid clutter
  const step = Math.max(1, Math.floor(data.length / 8));
  const xFormatter = (_: any, index: number) =>
    index % step === 0 ? data[index]?.time ?? "" : "";

  return (
    <div className="space-y-6">
      {/* Temperature + Humidity */}
      <div>
        <p className="text-xs font-medium text-gray-500 mb-3">Temperature (°C) &amp; Humidity (%)</p>
        <ResponsiveContainer width="100%" height={180}>
          <LineChart data={data} margin={{ left: -10, right: 10 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#F3F4F6" />
            <XAxis dataKey="time" tick={TICK_STYLE} tickFormatter={xFormatter}
                   interval={0} axisLine={false} tickLine={false} />
            <YAxis tick={TICK_STYLE} axisLine={false} tickLine={false} />
            <Tooltip
              contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #E5E7EB" }}
              formatter={(v: number, name: string) => [
                `${v}${name === "temperature" ? "°C" : "%"}`,
                name === "temperature" ? "Temperature" : "Humidity",
              ]}
            />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <ReferenceLine y={38} stroke="#FCA5A5" strokeDasharray="4 2" label={{ value: "Heat alert", fill: "#EF4444", fontSize: 10 }} />
            <Line type="monotone" dataKey="temperature" stroke="#EF4444"
                  strokeWidth={2} dot={false} name="temperature" />
            <Line type="monotone" dataKey="humidity" stroke="#2563EB"
                  strokeWidth={2} dot={false} name="humidity" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Soil Moisture */}
      <div>
        <p className="text-xs font-medium text-gray-500 mb-3">Soil Moisture (%)</p>
        <ResponsiveContainer width="100%" height={160}>
          <LineChart data={data} margin={{ left: -10, right: 10 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#F3F4F6" />
            <XAxis dataKey="time" tick={TICK_STYLE} tickFormatter={xFormatter}
                   interval={0} axisLine={false} tickLine={false} />
            <YAxis domain={[0, 100]} tick={TICK_STYLE} axisLine={false} tickLine={false} />
            <Tooltip
              contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #E5E7EB" }}
              formatter={(v: number) => [`${v}%`, "Soil Moisture"]}
            />
            <ReferenceLine y={20} stroke="#FCA5A5" strokeDasharray="4 2"
              label={{ value: "Drought threshold", fill: "#EF4444", fontSize: 10 }} />
            <ReferenceLine y={80} stroke="#93C5FD" strokeDasharray="4 2"
              label={{ value: "Waterlogged", fill: "#2563EB", fontSize: 10 }} />
            <Line type="monotone" dataKey="soil_moisture" stroke="#1D9E75"
                  strokeWidth={2.5} dot={false} name="soil_moisture" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Light (lux ÷ 1000) */}
      <div>
        <p className="text-xs font-medium text-gray-500 mb-3">Light Intensity (klux)</p>
        <ResponsiveContainer width="100%" height={140}>
          <LineChart data={data} margin={{ left: -10, right: 10 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#F3F4F6" />
            <XAxis dataKey="time" tick={TICK_STYLE} tickFormatter={xFormatter}
                   interval={0} axisLine={false} tickLine={false} />
            <YAxis tick={TICK_STYLE} axisLine={false} tickLine={false} />
            <Tooltip
              contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #E5E7EB" }}
              formatter={(v: number) => [`${v} klux`, "Light"]}
            />
            <Line type="monotone" dataKey="lux_scaled" stroke="#F59E0B"
                  strokeWidth={2} dot={false} name="lux_scaled" />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
