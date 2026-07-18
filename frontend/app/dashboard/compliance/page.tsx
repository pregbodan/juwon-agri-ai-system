"use client";
import { useState } from "react";
import { ShieldCheck } from "lucide-react";
import toast from "react-hot-toast";
import { complianceApi } from "@/lib/api";
import { ComplianceBadge, Spinner } from "@/components/ui/shared";

export default function CompliancePage() {
  const [substance, setSubstance] = useState("");
  const [type,      setType]      = useState("pesticide");
  const [result,    setResult]    = useState<any | null>(null);
  const [loading,   setLoading]   = useState(false);

  const check = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!substance.trim()) return;
    setLoading(true);
    try {
      const res = await complianceApi.check(substance.trim(), type);
      setResult(res.data);
    } catch {
      toast.error("Compliance check failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <ShieldCheck className="text-agri-green" size={24} /> Compliance Check
        </h1>
        <p className="text-sm text-gray-500 mt-1">
          Verify any agrochemical against the NAFDAC / FMARD regulatory database.
        </p>
      </div>

      <form onSubmit={check} className="card space-y-4">
        <div>
          <label className="label">Substance name</label>
          <input
            type="text" className="input" required
            placeholder="e.g. Chlorpyrifos 48 EC, Urea, DDT…"
            value={substance} onChange={(e) => setSubstance(e.target.value)}
          />
        </div>
        <div>
          <label className="label">Substance type</label>
          <select className="input" value={type} onChange={(e) => setType(e.target.value)}>
            <option value="pesticide">Pesticide / Insecticide / Fungicide</option>
            <option value="fertilizer">Fertilizer</option>
            <option value="herbicide">Herbicide</option>
          </select>
        </div>
        <button type="submit" disabled={loading} className="btn-primary w-full flex justify-center gap-2">
          {loading ? <><Spinner size={18} /> Checking…</> : "Check compliance"}
        </button>
      </form>

      {result && (
        <div className="card space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-gray-900">{result.substance}</h2>
            <ComplianceBadge status={result.status} />
          </div>

          <div className="divide-y divide-gray-50">
            {[
              { label: "Status",           value: result.status },
              { label: "Regulatory body",  value: result.regulatory_body ?? "—" },
              { label: "Registration No.", value: result.reg_number ?? "—" },
              { label: "Valid until",      value: result.valid_until ?? "—" },
              { label: "Reason",           value: result.reason ?? "—" },
              { label: "Notes",            value: result.notes || "—" },
            ].map(({ label, value }) => (
              <div key={label} className="flex justify-between py-3 text-sm">
                <span className="text-gray-500">{label}</span>
                <span className="font-medium text-gray-900 text-right max-w-xs">{value}</span>
              </div>
            ))}
          </div>

          {result.alternative && (
            <div className="bg-green-50 border border-green-100 rounded-lg p-4">
              <p className="text-xs text-green-700 font-medium mb-1">Approved alternative</p>
              <p className="text-sm font-bold text-green-900">{result.alternative}</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
