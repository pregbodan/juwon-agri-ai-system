"use client";
import { ReactNode } from "react";
import { clsx } from "clsx";
import { CheckCircle, AlertTriangle, XCircle, HelpCircle } from "lucide-react";

// ── Compliance Badge ──────────────────────────────────────────────────────────
export function ComplianceBadge({ status }: { status: string }) {
  const map: Record<string, { cls: string; Icon: any; label: string }> = {
    Approved:              { cls: "badge-approved",    Icon: CheckCircle,    label: "NAFDAC Approved" },
    Restricted:            { cls: "badge-restricted",  Icon: AlertTriangle,  label: "Restricted" },
    Banned:                { cls: "badge-banned",       Icon: XCircle,        label: "Banned" },
    "Requires Verification": { cls: "badge-unknown",   Icon: HelpCircle,     label: "Verify with NAFDAC" },
  };
  const cfg = map[status] ?? map["Requires Verification"];
  return (
    <span className={cfg.cls}>
      <cfg.Icon size={12} />
      {cfg.label}
    </span>
  );
}

// ── Confidence Bar ────────────────────────────────────────────────────────────
export function ConfidenceBar({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  const color =
    pct >= 85 ? "bg-green-500" : pct >= 65 ? "bg-amber-400" : "bg-red-400";
  return (
    <div className="flex items-center gap-3">
      <div className="flex-1 h-2 bg-gray-100 rounded-full overflow-hidden">
        <div className={clsx("h-full rounded-full transition-all", color)} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-sm font-medium text-gray-700 w-10 text-right">{pct}%</span>
    </div>
  );
}

// ── XAI Bar Chart ─────────────────────────────────────────────────────────────
export function XAIChart({ features }: { features: { feature: string; importance: number }[] }) {
  const max = Math.max(...features.map((f) => f.importance), 0.001);
  const labels: Record<string, string> = {
    ph: "Soil pH", nitrogen: "Nitrogen", phosphorus: "Phosphorus",
    potassium: "Potassium", moisture: "Moisture", temperature: "Temperature",
    crop_encoded: "Crop Type",
  };
  return (
    <div className="space-y-2">
      {features.map((f) => (
        <div key={f.feature} className="flex items-center gap-3">
          <span className="text-xs text-gray-500 w-28 text-right shrink-0">
            {labels[f.feature] ?? f.feature}
          </span>
          <div className="flex-1 h-2.5 bg-gray-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-agri-green rounded-full transition-all"
              style={{ width: `${(f.importance / max) * 100}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}

// ── Stat Card ─────────────────────────────────────────────────────────────────
export function StatCard({
  label, value, suffix = "", icon,
}: {
  label: string; value: string | number; suffix?: string; icon?: ReactNode;
}) {
  return (
    <div className="card flex flex-col gap-1">
      <div className="flex items-center justify-between">
        <p className="text-xs text-gray-500">{label}</p>
        {icon && <span className="text-gray-400">{icon}</span>}
      </div>
      <p className="text-2xl font-semibold text-gray-900">
        {value}<span className="text-sm font-normal text-gray-500 ml-1">{suffix}</span>
      </p>
    </div>
  );
}

// ── Severity Badge ────────────────────────────────────────────────────────────
export function SeverityBadge({ severity }: { severity: string }) {
  const colors: Record<string, string> = {
    Severe:   "bg-red-100 text-red-700",
    Moderate: "bg-amber-100 text-amber-700",
    Mild:     "bg-green-100 text-green-700",
    Unknown:  "bg-gray-100 text-gray-600",
  };
  return (
    <span className={clsx("text-xs font-medium px-2.5 py-1 rounded-full", colors[severity] ?? colors.Unknown)}>
      {severity}
    </span>
  );
}

// ── Loading Spinner ───────────────────────────────────────────────────────────
export function Spinner({ size = 20 }: { size?: number }) {
  return (
    <svg
      className="animate-spin text-agri-green"
      width={size} height={size}
      viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}
    >
      <circle cx="12" cy="12" r="10" strokeOpacity={0.25} />
      <path d="M12 2a10 10 0 0 1 10 10" />
    </svg>
  );
}
