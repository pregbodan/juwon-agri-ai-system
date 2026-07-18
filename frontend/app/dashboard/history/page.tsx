"use client";
import { useEffect, useState } from "react";
import { History } from "lucide-react";
import { dashboardApi } from "@/lib/api";
import { ComplianceBadge, SeverityBadge, Spinner } from "@/components/ui/shared";

export default function HistoryPage() {
  const [records, setRecords] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [page,    setPage]    = useState(0);
  const PAGE_SIZE = 15;

  const load = (p: number) => {
    setLoading(true);
    dashboardApi.history(PAGE_SIZE, p * PAGE_SIZE)
      .then((r) => setRecords(r.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(page); }, [page]);

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <History className="text-agri-green" size={24} /> Recommendation History
        </h1>
        <p className="text-sm text-gray-500 mt-1">All past AI recommendations and compliance outcomes.</p>
      </div>

      <div className="card">
        {loading ? (
          <div className="flex justify-center py-16"><Spinner size={28} /></div>
        ) : records.length === 0 ? (
          <p className="text-sm text-gray-400 text-center py-12">No recommendations yet.</p>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-xs text-gray-400 border-b border-gray-100">
                    <th className="text-left pb-3 font-medium">Date</th>
                    <th className="text-left pb-3 font-medium">Type</th>
                    <th className="text-left pb-3 font-medium">Recommendation</th>
                    <th className="text-left pb-3 font-medium">Pest / Severity</th>
                    <th className="text-left pb-3 font-medium">Confidence</th>
                    <th className="text-left pb-3 font-medium">Compliance</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-50">
                  {records.map((r) => (
                    <tr key={r.id} className="hover:bg-gray-50/60 transition-colors">
                      <td className="py-3 text-gray-500 whitespace-nowrap">
                        {new Date(r.created_at).toLocaleDateString("en-NG", {
                          day: "2-digit", month: "short", year: "numeric",
                        })}
                      </td>
                      <td className="py-3">
                        <span className={`text-xs font-medium px-2 py-0.5 rounded-full
                          ${r.rec_type === "fertilizer"
                            ? "bg-green-100 text-green-700"
                            : "bg-blue-100 text-blue-700"}`}>
                          {r.rec_type}
                        </span>
                      </td>
                      <td className="py-3 font-medium text-gray-900 max-w-[180px] truncate">
                        {r.substance_name}
                      </td>
                      <td className="py-3">
                        {r.pest_detected ? (
                          <div className="flex flex-col gap-1">
                            <span className="text-xs text-gray-600">{r.pest_detected}</span>
                            {r.severity && <SeverityBadge severity={r.severity} />}
                          </div>
                        ) : <span className="text-gray-300">—</span>}
                      </td>
                      <td className="py-3 text-gray-600">
                        {Math.round(r.confidence_score * 100)}%
                      </td>
                      <td className="py-3">
                        <ComplianceBadge status={r.compliance_status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            <div className="flex items-center justify-between mt-5 pt-4 border-t border-gray-100">
              <button onClick={() => setPage(p => Math.max(0, p - 1))}
                disabled={page === 0} className="btn-secondary text-xs py-1.5 px-3">
                Previous
              </button>
              <span className="text-xs text-gray-400">Page {page + 1}</span>
              <button onClick={() => setPage(p => p + 1)}
                disabled={records.length < PAGE_SIZE} className="btn-secondary text-xs py-1.5 px-3">
                Next
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
