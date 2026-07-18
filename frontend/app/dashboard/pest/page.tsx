"use client";
import { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { Bug, Upload, CheckCircle, AlertTriangle } from "lucide-react";
import toast from "react-hot-toast";
import Image from "next/image";
import { pesticideApi, PesticideResult } from "@/lib/api";
import { ComplianceBadge, ConfidenceBar, SeverityBadge, Spinner } from "@/components/ui/shared";

export default function PestPage() {
  const [file,    setFile]    = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [result,  setResult]  = useState<PesticideResult | null>(null);
  const [loading, setLoading] = useState(false);

  const onDrop = useCallback((accepted: File[]) => {
    const f = accepted[0];
    if (!f) return;
    setFile(f);
    setPreview(URL.createObjectURL(f));
    setResult(null);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop, accept: { "image/jpeg": [], "image/png": [], "image/webp": [] }, maxFiles: 1, maxSize: 10_000_000,
  });

  const handleDetect = async () => {
    if (!file) return;
    setLoading(true);
    try {
      const res = await pesticideApi.detect(file);
      setResult(res.data);
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Detection failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <Bug className="text-agri-green" size={24} /> Pest Detection
        </h1>
        <p className="text-sm text-gray-500 mt-1">
          Upload a crop photo to identify pests and get a compliant pesticide recommendation.
        </p>
      </div>

      {/* Upload zone */}
      <div className="card">
        <div
          {...getRootProps()}
          className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-colors
            ${isDragActive ? "border-agri-green bg-green-50" : "border-gray-200 hover:border-agri-green hover:bg-green-50/30"}`}
        >
          <input {...getInputProps()} />
          <Upload size={32} className="mx-auto text-gray-300 mb-3" />
          <p className="text-sm font-medium text-gray-600">
            {isDragActive ? "Drop image here…" : "Drag & drop a crop photo, or click to browse"}
          </p>
          <p className="text-xs text-gray-400 mt-1">JPEG, PNG, WebP — max 10 MB</p>
        </div>

        {preview && (
          <div className="mt-6 flex flex-col items-center gap-4">
            <div className="relative w-72 h-52 rounded-xl overflow-hidden border border-gray-100">
              <img src={preview} alt="Uploaded crop" className="object-cover w-full h-full" />
            </div>
            <button onClick={handleDetect} disabled={loading} className="btn-primary flex gap-2">
              {loading ? <><Spinner size={18} /> Detecting pest…</> : "Run pest detection"}
            </button>
          </div>
        )}
      </div>

      {/* Result */}
      {result && (
        <div className="card space-y-6">
          {/* Pest header */}
          <div className="flex items-start justify-between">
            <div>
              <p className="text-xs text-gray-400 uppercase tracking-wide mb-1">Pest detected</p>
              <h2 className="text-2xl font-bold text-gray-900">{result.pest_detected}</h2>
            </div>
            <SeverityBadge severity={result.severity} />
          </div>

          {/* Confidence */}
          <div>
            <p className="text-xs text-gray-400 mb-2">Detection confidence</p>
            <ConfidenceBar value={result.confidence} />
          </div>

          {/* Top predictions */}
          {result.top_predictions.length > 0 && (
            <div>
              <p className="text-xs font-medium text-gray-500 mb-2">All predictions</p>
              <div className="space-y-1">
                {result.top_predictions.map((p, i) => (
                  <div key={i} className="flex items-center gap-3 text-sm">
                    <span className="w-28 text-gray-600">{p.pest}</span>
                    <div className="flex-1 h-1.5 bg-gray-100 rounded-full overflow-hidden">
                      <div className="h-full bg-agri-green rounded-full"
                        style={{ width: `${Math.round(p.probability * 100)}%` }} />
                    </div>
                    <span className="text-gray-400 w-10 text-right">
                      {Math.round(p.probability * 100)}%
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <hr className="border-gray-100" />

          {/* Pesticide */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <p className="text-xs text-gray-400 uppercase tracking-wide">Recommended pesticide</p>
              <ComplianceBadge status={result.compliance_status} />
            </div>
            <h3 className="text-xl font-bold text-gray-900">{result.pesticide}</h3>
            {result.regulatory_ref && (
              <p className="text-xs text-gray-400 mt-1">Reg. {result.regulatory_ref} · {result.regulatory_body}</p>
            )}

            {result.substituted && result.original_recommendation && (
              <div className="mt-3 bg-amber-50 border border-amber-100 rounded-lg p-3 flex items-start gap-2">
                <AlertTriangle size={14} className="text-amber-600 mt-0.5 shrink-0" />
                <p className="text-xs text-amber-700">
                  Original AI recommendation (<strong>{result.original_recommendation}</strong>) was restricted/banned.
                  Automatically substituted with the NAFDAC-approved alternative above.
                </p>
              </div>
            )}
          </div>

          {/* Application notes */}
          <div className="bg-green-50 border border-green-100 rounded-lg p-4 space-y-2">
            <div className="flex items-center gap-2 text-xs font-medium text-green-700">
              <CheckCircle size={14} /> Application guidance
            </div>
            <p className="text-xs text-green-800">{result.application_tip}</p>
            <p className="text-xs text-green-700 font-medium">{result.dosage_note}</p>
          </div>
        </div>
      )}
    </div>
  );
}
