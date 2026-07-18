"use client";
import { clsx } from "clsx";

interface GaugeProps {
  value:    number;    // 0–100 (or for temp, normalised)
  max?:     number;
  label:    string;
  unit:     string;
  color?:   "green" | "blue" | "amber" | "red" | "purple";
  size?:    number;    // diameter in px
  warning?: boolean;
  danger?:  boolean;
}

export function CircularGauge({
  value, max = 100, label, unit,
  color = "green", size = 120,
  warning = false, danger = false,
}: GaugeProps) {
  const radius  = (size / 2) - 10;
  const circ    = 2 * Math.PI * radius;
  const pct     = Math.min(Math.max(value / max, 0), 1);
  const dash    = pct * circ;
  const gap     = circ - dash;

  const colorMap: Record<string, string> = {
    green:  "#1D9E75",
    blue:   "#2563EB",
    amber:  "#D97706",
    red:    "#DC2626",
    purple: "#7C3AED",
  };

  const stroke = danger ? "#DC2626" : warning ? "#D97706" : colorMap[color];

  return (
    <div className="flex flex-col items-center gap-2">
      <div style={{ width: size, height: size }} className="relative">
        <svg width={size} height={size} className="-rotate-90" viewBox={`0 0 ${size} ${size}`}>
          {/* Track */}
          <circle
            cx={size / 2} cy={size / 2} r={radius}
            fill="none" stroke="#F3F4F6" strokeWidth={10}
          />
          {/* Fill */}
          <circle
            cx={size / 2} cy={size / 2} r={radius}
            fill="none"
            stroke={stroke}
            strokeWidth={10}
            strokeLinecap="round"
            strokeDasharray={`${dash} ${gap}`}
            style={{ transition: "stroke-dasharray 0.6s ease, stroke 0.3s ease" }}
          />
        </svg>
        {/* Centre label */}
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-xl font-bold text-gray-900 leading-none">
            {Number.isFinite(value) ? Math.round(value) : "—"}
          </span>
          <span className="text-xs text-gray-400">{unit}</span>
        </div>
      </div>
      <span className={clsx(
        "text-xs font-medium",
        danger ? "text-red-600" : warning ? "text-amber-600" : "text-gray-500"
      )}>
        {label}
      </span>
    </div>
  );
}

// ── Horizontal bar gauge ───────────────────────────────────────────────────────
interface BarGaugeProps {
  value:   number;
  max?:    number;
  label:   string;
  unit:    string;
  thresholds?: { warn: number; danger: number };
}

export function BarGauge({ value, max = 100, label, unit, thresholds }: BarGaugeProps) {
  const pct  = Math.min((value / max) * 100, 100);
  const warn = thresholds && value >= thresholds.warn;
  const dng  = thresholds && value >= thresholds.danger;
  const barColor = dng ? "bg-red-500" : warn ? "bg-amber-400" : "bg-agri-green";

  return (
    <div>
      <div className="flex justify-between text-xs text-gray-500 mb-1">
        <span>{label}</span>
        <span className="font-medium text-gray-900">{Math.round(value)}{unit}</span>
      </div>
      <div className="h-2.5 bg-gray-100 rounded-full overflow-hidden">
        <div
          className={clsx("h-full rounded-full transition-all duration-700", barColor)}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

// ── Light indicator ────────────────────────────────────────────────────────────
export function LightIndicator({
  condition, lux, ldrDigital,
}: { condition: string; lux: number; ldrDigital: boolean }) {
  const icons: Record<string, string> = {
    "Full sunlight": "☀️",
    "Bright":        "🌤",
    "Partly cloudy": "⛅",
    "Overcast":      "☁️",
    "Night / Low light": "🌙",
  };
  const icon = icons[condition] ?? "🌤";
  const luxLabel =
    lux > 80000 ? "Intense" :
    lux > 40000 ? "Bright"  :
    lux > 10000 ? "Moderate" :
    lux > 1000  ? "Low"     : "Very low";

  return (
    <div className="flex flex-col items-center gap-1">
      <span className="text-4xl">{icon}</span>
      <span className="text-sm font-semibold text-gray-900">{condition}</span>
      <span className="text-xs text-gray-400">{Math.round(lux).toLocaleString()} lux · {luxLabel}</span>
      <span className={clsx(
        "text-xs px-2 py-0.5 rounded-full font-medium mt-1",
        ldrDigital ? "bg-yellow-50 text-yellow-700" : "bg-gray-100 text-gray-500"
      )}>
        {ldrDigital ? "Light detected" : "No light / Night"}
      </span>
    </div>
  );
}

// ── Alert banner ───────────────────────────────────────────────────────────────
export function AlertBanner({ alerts }: { alerts: string[] }) {
  if (!alerts.length) return null;
  return (
    <div className="bg-red-50 border border-red-100 rounded-xl p-4 space-y-1.5">
      {alerts.map((a, i) => (
        <p key={i} className="text-sm text-red-700 flex items-start gap-2">
          <span className="shrink-0 mt-0.5">⚠️</span>
          {a}
        </p>
      ))}
    </div>
  );
}

// ── Online / offline dot ───────────────────────────────────────────────────────
export function OnlineDot({ lastSeen }: { lastSeen: string | null }) {
  if (!lastSeen) {
    return (
      <span className="flex items-center gap-1.5 text-xs">
        <span className="w-2 h-2 rounded-full bg-gray-300" />
        <span className="text-gray-400">Offline</span>
      </span>
    );
  }

  const diff = Date.now() - parseBackendDate(lastSeen);
  const onlineThreshold = 2 * 60 * 1000;  // 2 minutes
  const online = diff < onlineThreshold;
  return (
    <span className="flex items-center gap-1.5 text-xs">
      <span className={clsx(
        "w-2 h-2 rounded-full",
        online ? "bg-green-500 animate-pulse" : "bg-gray-300"
      )} />
      <span className={online ? "text-green-600" : "text-gray-400"}>
        {online ? "Live" : `Last: ${formatAgo(lastSeen)}`}
      </span>
    </span>
  );
}

function formatAgo(iso: string): string {
  const sec = Math.floor((Date.now() - parseBackendDate(iso)) / 1000);
  if (sec < 60)   return `${sec}s ago`;
  if (sec < 3600) return `${Math.floor(sec / 60)}m ago`;
  return `${Math.floor(sec / 3600)}h ago`;
}

function parseBackendDate(value: string): number {
  const normalized = /z$|[+-]\d{2}:\d{2}$/i.test(value) ? value : `${value}Z`;
  const ms = Date.parse(normalized);
  return Number.isNaN(ms) ? 0 : ms;
}
