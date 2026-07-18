"use client";
import { useState } from "react";
import { useForm } from "react-hook-form";
import toast from "react-hot-toast";
import { Leaf, Info } from "lucide-react";
import { fertilizerApi, SoilInput, FertilizerResult } from "@/lib/api";
import { ComplianceBadge, ConfidenceBar, XAIChart, Spinner } from "@/components/ui/shared";

const CROPS = ["maize", "rice", "cassava", "yam", "tomato", "soybean", "wheat", "millet"];

export default function FertilizerPage() {
  const { register, handleSubmit, formState: { errors } } = useForm<SoilInput>();
  const [result,  setResult]  = useState<FertilizerResult | null>(null);
  const [loading, setLoading] = useState(false);

  const onSubmit = async (data: SoilInput) => {
    setLoading(true);
    try {
      const res = await fertilizerApi.recommend(data);
      setResult(res.data);
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Recommendation failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <Leaf className="text-agri-green" size={24} /> Fertilizer Recommendation
        </h1>
        <p className="text-sm text-gray-500 mt-1">
          Enter your soil data to get an AI-powered fertilizer recommendation.
        </p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="card space-y-6">
        {/* Crop type */}
        <div>
          <label className="label">Crop type *</label>
          <select className="input" {...register("crop_type", { required: true })}>
            {CROPS.map((c) => <option key={c} value={c}>{c.charAt(0).toUpperCase() + c.slice(1)}</option>)}
          </select>
        </div>

        {/* Soil nutrients */}
        <div>
          <h3 className="text-sm font-medium text-gray-700 mb-3">Soil parameters</h3>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            <div>
              <label className="label">pH (4.0 – 9.0) *</label>
              <input type="number" step="0.1" className="input" placeholder="6.5"
                {...register("ph", { required: true, min: 4, max: 9, valueAsNumber: true })} />
              {errors.ph && <p className="text-xs text-red-500 mt-1">Must be 4.0–9.0</p>}
            </div>
            <div>
              <label className="label">Nitrogen kg/ha *</label>
              <input type="number" className="input" placeholder="45"
                {...register("nitrogen", { required: true, min: 0, max: 500, valueAsNumber: true })} />
            </div>
            <div>
              <label className="label">Phosphorus kg/ha *</label>
              <input type="number" className="input" placeholder="30"
                {...register("phosphorus", { required: true, min: 0, max: 500, valueAsNumber: true })} />
            </div>
            <div>
              <label className="label">Potassium kg/ha *</label>
              <input type="number" className="input" placeholder="60"
                {...register("potassium", { required: true, min: 0, max: 500, valueAsNumber: true })} />
            </div>
            <div>
              <label className="label">Moisture % *</label>
              <input type="number" className="input" placeholder="42"
                {...register("moisture", { required: true, min: 0, max: 100, valueAsNumber: true })} />
            </div>
            <div>
              <label className="label">Temperature °C *</label>
              <input type="number" className="input" placeholder="28"
                {...register("temperature", { required: true, min: -10, max: 60, valueAsNumber: true })} />
            </div>
          </div>
        </div>

        {/* Optional GPS */}
        <div>
          <h3 className="text-sm font-medium text-gray-700 mb-3">Location (optional)</h3>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Latitude</label>
              <input type="number" step="any" className="input" placeholder="9.0820"
                {...register("location_lat", { valueAsNumber: true })} />
            </div>
            <div>
              <label className="label">Longitude</label>
              <input type="number" step="any" className="input" placeholder="8.6753"
                {...register("location_lng", { valueAsNumber: true })} />
            </div>
          </div>
        </div>

        <button type="submit" disabled={loading} className="btn-primary w-full flex justify-center gap-2">
          {loading ? <><Spinner size={18} /> Analysing soil data…</> : "Get fertilizer recommendation"}
        </button>
      </form>

      {/* Result */}
      {result && (
        <div className="card space-y-6">
          {/* Header */}
          <div className="flex items-start justify-between">
            <div>
              <p className="text-xs text-gray-400 uppercase tracking-wide mb-1">Recommended fertilizer</p>
              <h2 className="text-2xl font-bold text-gray-900">{result.fertilizer_type}</h2>
              {result.regulatory_ref && (
                <p className="text-xs text-gray-400 mt-1">Reg. {result.regulatory_ref} · {result.regulatory_body}</p>
              )}
            </div>
            <ComplianceBadge status={result.compliance_status} />
          </div>

          {/* Details */}
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            <div className="bg-gray-50 rounded-lg p-4">
              <p className="text-xs text-gray-400">Dosage</p>
              <p className="text-lg font-semibold text-gray-900">{result.dosage_kg_per_ha} <span className="text-sm font-normal">kg/ha</span></p>
            </div>
            <div className="bg-gray-50 rounded-lg p-4">
              <p className="text-xs text-gray-400">Application</p>
              <p className="text-sm font-medium text-gray-900">{result.application_method}</p>
            </div>
            <div className="bg-gray-50 rounded-lg p-4 col-span-2 md:col-span-1">
              <p className="text-xs text-gray-400 mb-2">AI confidence</p>
              <ConfidenceBar value={result.confidence_score} />
            </div>
          </div>

          {/* Schedule */}
          <div>
            <h3 className="text-sm font-semibold text-gray-700 mb-3">Application schedule</h3>
            <ol className="space-y-2">
              {result.schedule.map((s, i) => (
                <li key={i} className="flex items-center gap-3 text-sm text-gray-700">
                  <span className="w-6 h-6 bg-green-100 text-agri-green rounded-full flex items-center
                                   justify-center text-xs font-bold shrink-0">{i + 1}</span>
                  {s}
                </li>
              ))}
            </ol>
          </div>

          {/* XAI */}
          {result.xai_features?.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
                <Info size={14} className="text-gray-400" /> Why this recommendation?
              </h3>
              <XAIChart features={result.xai_features} />
              <p className="text-xs text-gray-400 mt-3">{result.explanation}</p>
            </div>
          )}

          {result.notes && (
            <div className="bg-amber-50 border border-amber-100 rounded-lg p-4">
              <p className="text-xs text-amber-700">{result.notes}</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
