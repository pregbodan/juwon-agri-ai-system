"use client";
import { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from "recharts";
import { Leaf, Bug, ShieldCheck, TrendingUp, Wifi, AlertTriangle } from "lucide-react";
import Link from "next/link";
import { dashboardApi, DashboardStats } from "@/lib/api";
import { iotApi, LatestReading } from "@/lib/iot-api";
import { StatCard, ComplianceBadge, Spinner } from "@/components/ui/shared";
import { OnlineDot } from "@/components/ui/sensors";
import { useAuthStore } from "@/lib/store";

export default function DashboardPage() {
  const { user } = useAuthStore();
  const [stats,   setStats]   = useState<DashboardStats | null>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [sensors, setSensors] = useState<LatestReading[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      dashboardApi.stats(),
      dashboardApi.history(8),
      iotApi.latest().catch(() => ({ data: [] })),
    ])
      .then(([s, h, sr]) => {
        setStats(s.data);
        setHistory(h.data);
        setSensors((sr as any).data ?? []);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="flex justify-center pt-20"><Spinner size={32} /></div>;
  }

  const chartData = history.slice(0, 6).map((r) => ({
    name: r.substance_name.split(" ")[0],
    confidence: Math.round(r.confidence_score * 100),
  }));

  return (
    <div className="max-w-5xl mx-auto space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">
          Good day, {user?.full_name?.split(" ")[0]} 👋
        </h1>
        <p className="text-sm text-gray-500 mt-1">
          Here's your farm intelligence overview.
        </p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total recommendations" value={stats?.total_recommendations ?? 0}
          icon={<TrendingUp size={16} />} />
        <StatCard label="Avg. confidence" value={stats?.avg_confidence ?? 0} suffix="%"
          icon={<Leaf size={16} />} />
        <StatCard label="Compliance rate" value={stats?.compliance_rate ?? 100} suffix="%"
          icon={<ShieldCheck size={16} />} />
        <StatCard label="Hectares covered" value={stats?.hectares_covered ?? 0} suffix=" ha"
          icon={<Bug size={16} />} />
      </div>

      {/* Live sensor summary */}
      {sensors.length > 0 && (
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-gray-700 flex items-center gap-2">
              <Wifi size={15} className="text-agri-green" /> Live field sensors
            </h2>
            <Link href="/dashboard/sensors"
              className="text-xs text-agri-green font-medium hover:underline">
              View full dashboard →
            </Link>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {sensors.slice(0, 4).map((s) => (
              <div key={s.device_id}
                className="flex items-center justify-between bg-gray-50 rounded-xl px-4 py-3">
                <div>
                  <p className="text-sm font-medium text-gray-900">
                    {s.field_name ?? s.device_id}
                  </p>
                  <p className="text-xs text-gray-500 mt-0.5">
                    🌡 {s.temperature}°C &nbsp;
                    💧 {s.soil_moisture}% &nbsp;
                    {s.light_condition === "Full sunlight" ? "☀️" : "⛅"} {s.light_condition}
                  </p>
                </div>
                <div className="flex flex-col items-end gap-1">
                  <OnlineDot lastSeen={s.last_seen} />
                  {s.alerts.length > 0 && (
                    <span className="flex items-center gap-1 text-xs text-red-600">
                      <AlertTriangle size={11} />
                      {s.alerts.length} alert{s.alerts.length > 1 ? "s" : ""}
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Chart */}
      {chartData.length > 0 && (
        <div className="card">
          <h2 className="text-sm font-semibold text-gray-700 mb-5">
            Recent recommendation confidence
          </h2>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={chartData} barSize={32}>
              <XAxis dataKey="name" tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip formatter={(v) => [`${v}%`, "Confidence"]} />
              <Bar dataKey="confidence" radius={[4, 4, 0, 0]}>
                {chartData.map((_, i) => (
                  <Cell key={i} fill={_ .confidence >= 85 ? "#1D9E75" : "#D97706"} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Recent history */}
      <div className="card">
        <h2 className="text-sm font-semibold text-gray-700 mb-4">Recent recommendations</h2>
        {history.length === 0 ? (
          <p className="text-sm text-gray-400 text-center py-6">
            No recommendations yet. Try the Fertilizer or Pest Detection tabs.
          </p>
        ) : (
          <div className="divide-y divide-gray-50">
            {history.map((r) => (
              <div key={r.id} className="flex items-center justify-between py-3">
                <div>
                  <p className="text-sm font-medium text-gray-900">{r.substance_name}</p>
                  <p className="text-xs text-gray-400">
                    {r.rec_type === "pesticide" && r.pest_detected
                      ? `Pest: ${r.pest_detected} · `
                      : ""}
                    {new Date(r.created_at).toLocaleDateString("en-NG", {
                      day: "numeric", month: "short", year: "numeric",
                    })}
                  </p>
                </div>
                <ComplianceBadge status={r.compliance_status} />
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
