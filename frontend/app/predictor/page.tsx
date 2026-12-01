"use client";

import { useState, useRef } from "react";
import { apiUpload } from "@/lib/api";

const DEMO_SAMPLES = [
  { name: "Healthy Red", file: "bulb_healthy_red.jpg", label: "🧅 Healthy Red" },
  { name: "Healthy White", file: "bulb_healthy_white.jpg", label: "🧅 Healthy White" },
  { name: "Unhealthy Red", file: "bulb_unhealthy_red.jpg", label: "⚠️ Defective Red" },
  { name: "Unhealthy White", file: "bulb_unhealthy_white.jpg", label: "⚠️ Defective White" },
  { name: "Healthy Leaf", file: "leaf_healthy.jpg", label: "🌿 Healthy Leaf" },
  { name: "Unhealthy Leaf", file: "leaf_unhealthy.jpg", label: "🍂 Defective Leaf" },
];

export default function PredictorPage() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<any>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  function onFile(f: File | null) {
    setFile(f);
    setResult(null);
    setError(null);
    setPreview(f ? URL.createObjectURL(f) : null);
    if (!f && fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  }

  async function loadSample(sample: (typeof DEMO_SAMPLES)[0]) {
    try {
      setLoading(true);
      setError(null);
      const res = await fetch(`/samples/${sample.file}`);
      if (!res.ok) throw new Error("Could not load sample image");
      const blob = await res.blob();
      const sampleFile = new File([blob], sample.file, { type: "image/jpeg" });
      onFile(sampleFile);

      // Auto-analyse the sample
      const form = new FormData();
      form.append("file", sampleFile);
      const data = await apiUpload("/api/predict/image", form);
      setResult(data);
    } catch (e: any) {
      setError(e.message || "Failed to analyze sample image");
    } finally {
      setLoading(false);
    }
  }

  async function analyse() {
    if (!file) return;
    setLoading(true);
    setError(null);
    const form = new FormData();
    form.append("file", file);
    try {
      const data = await apiUpload("/api/predict/image", form);
      setResult(data);
    } catch (e: any) {
      setError(
        e.message?.includes("Failed to fetch")
          ? "Cannot connect to backend server. Make sure FastAPI is running at http://127.0.0.1:8000"
          : e.message || "Prediction failed"
      );
    } finally {
      setLoading(false);
    }
  }

  const vision = result?.vision;

  return (
    <div className="space-y-6">
      <div>
        <p className="text-sm text-forest-700/70">Computer vision</p>
        <h2 className="text-3xl font-semibold">Onion image predictor</h2>
        <p className="text-sm text-forest-700/80 mt-1">
          Deep learning model (EfficientNet-B0) with Grad-CAM visual explanations and Random Forest quality risk scoring.
        </p>
      </div>

      {/* Demo sample buttons */}
      <div className="card p-4 bg-cream/30">
        <p className="text-xs font-semibold uppercase tracking-wider text-forest-700/70 mb-2">
          Demo Prototype Samples (Click to test instantly)
        </p>
        <div className="flex flex-wrap gap-2">
          {DEMO_SAMPLES.map((s) => (
            <button
              key={s.file}
              type="button"
              onClick={() => loadSample(s)}
              disabled={loading}
              className="px-3 py-1.5 rounded-lg border border-forest-700/20 bg-white hover:bg-cream text-xs font-medium transition disabled:opacity-50"
            >
              {s.label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="card p-6">
          <label
            className="border-2 border-dashed border-forest-700/20 rounded-2xl p-8 grid place-items-center cursor-pointer bg-cream/60 hover:bg-cream/80 transition"
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              onFile(e.dataTransfer.files?.[0] || null);
            }}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={(e) => onFile(e.target.files?.[0] || null)}
            />
            {preview ? (
              <img src={preview} alt="Onion preview" className="max-h-80 rounded-xl object-contain shadow-sm" />
            ) : (
              <div className="text-center text-sm text-forest-700/70 py-10">
                <span className="text-3xl block mb-2">📸</span>
                Drag and drop a red or white onion photograph, or click to browse.
              </div>
            )}
          </label>
          <div className="flex gap-3 mt-4">
            <button
              onClick={analyse}
              disabled={!file || loading}
              className="px-5 py-2.5 rounded-xl bg-forest-800 text-white font-medium hover:bg-forest-900 disabled:opacity-50 transition"
            >
              {loading ? "Analysing…" : "Analyse image"}
            </button>
            <button
              onClick={() => onFile(null)}
              className="px-5 py-2.5 rounded-xl bg-white border hover:bg-gray-50 transition"
            >
              Clear / Upload another
            </button>
          </div>
          {loading && (
            <div className="mt-4 h-2 rounded-full bg-cream overflow-hidden">
              <div className="h-full w-1/2 bg-forest-600 animate-pulse" />
            </div>
          )}
          {error && <p className="mt-3 text-sm text-red-600 font-medium">{error}</p>}
        </div>

        <div className="card p-6 space-y-4">
          {!vision && (
            <div className="h-64 flex flex-col items-center justify-center text-center text-forest-700/60 text-sm">
              <span className="text-4xl mb-2">🧅</span>
              Results and Grad-CAM explanations will appear here after analysis.
            </div>
          )}

          {vision && !vision.available && (
            <div className="p-4 rounded-xl bg-amber-50 text-amber-800 text-sm border border-amber-200">
              <p className="font-semibold mb-1">Model Not Ready</p>
              <p>{vision.reason}</p>
            </div>
          )}

          {vision?.available && (
            <>
              <div className="flex items-center justify-between pb-2 border-b border-forest-700/10">
                <div>
                  <h3 className="font-semibold text-lg capitalize">{vision.predicted_class.replaceAll("_", " ")}</h3>
                  <p className="text-xs text-forest-700/60">Condition: {vision.health_label}</p>
                </div>
                <span
                  className={`px-3 py-1 rounded-full text-xs font-semibold ${
                    vision.health_label === "healthy"
                      ? "bg-emerald-100 text-emerald-800 border border-emerald-200"
                      : "bg-rose-100 text-rose-800 border border-rose-200"
                  }`}
                >
                  {vision.health_label.toUpperCase()}
                </span>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <Metric label="Detected Category" value={vision.part} />
                <Metric label="Colour Variety" value={vision.colour || "not resolved"} />
                <Metric label="Quality Score" value={`${vision.quality_score.toFixed(1)} / 100`} />
                <Metric
                  label="Visible Defect Probability"
                  value={`${(vision.defect_probability * 100).toFixed(1)}%`}
                />
                <Metric label="Confidence" value={`${(vision.confidence * 100).toFixed(1)}%`} />
                {result.quality_risk?.available && (
                  <Metric
                    label="RF Visual Risk"
                    value={`${result.quality_risk.quality_risk} (${(
                      result.quality_risk.defect_probability * 100
                    ).toFixed(0)}%)`}
                  />
                )}
              </div>

              <p className="text-xs text-forest-700/70 italic bg-cream/40 p-2.5 rounded-lg">
                ℹ️ {vision.disclaimer}
              </p>

              {vision.gradcam_png_base64 && (
                <div>
                  <p className="text-sm font-medium mb-2">Grad-CAM Heatmap (Attention Region)</p>
                  <img
                    src={`data:image/png;base64,${vision.gradcam_png_base64}`}
                    alt="Grad-CAM visual explanation"
                    className="rounded-xl max-h-72 border shadow-sm object-contain"
                  />
                </div>
              )}

              <div>
                <p className="text-sm font-medium mb-2">Class probabilities</p>
                {Object.entries(vision.probabilities).map(([k, v]) => (
                  <div key={k} className="flex items-center gap-2 text-xs mb-1.5">
                    <span className="w-44 text-forest-700/80">{k.replaceAll("_", " ")}</span>
                    <div className="flex-1 h-2 bg-cream rounded-full overflow-hidden">
                      <div
                        className="h-2 bg-forest-600 rounded-full transition-all"
                        style={{ width: `${Number(v) * 100}%` }}
                      />
                    </div>
                    <span className="w-12 text-right font-mono">{(Number(v) * 100).toFixed(1)}%</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl bg-cream p-3">
      <p className="text-[11px] uppercase tracking-wide text-forest-700/60">{label}</p>
      <p className="font-medium mt-1 capitalize text-sm">{value}</p>
    </div>
  );
}
