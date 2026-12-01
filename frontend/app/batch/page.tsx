"use client";

import { useState } from "react";
import { apiUpload } from "@/lib/api";

export default function BatchPage() {
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setLoading(true);
    setError(null);
    try {
      setResult(await apiUpload("/api/predict/batch", form));
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-3xl font-semibold">Batch analysis</h2>
        <p className="text-sm text-forest-700/70 mt-1">
          Each photograph is scored independently. Batch defect rate is the share of images with
          defect probability ≥ 0.5.
        </p>
      </div>
      <form onSubmit={onSubmit} className="card p-6 grid md:grid-cols-2 gap-4">
        <Field name="batch_id" label="Batch ID" required />
        <Field name="variety" label="Onion variety" />
        <Field name="quantity_kg" label="Total quantity (kg)" type="number" required />
        <Field name="market" label="Market location" />
        <Field name="current_price" label="Current price (₹/quintal)" type="number" />
        <label className="text-sm md:col-span-2">
          Onion images
          <input name="files" type="file" accept="image/*" multiple required className="mt-1 block w-full" />
        </label>
        <button className="md:col-span-2 rounded-xl bg-forest-800 text-white py-2.5" disabled={loading}>
          {loading ? "Scoring batch…" : "Analyse batch"}
        </button>
      </form>
      {error && <p className="text-harvest text-sm">{error}</p>}
      {result && (
        <div className="card p-6 space-y-3">
          <h3 className="font-medium">Batch {result.batch_id}</h3>
          <div className="grid sm:grid-cols-4 gap-3">
            <Metric label="Images" value={result.n_images} />
            <Metric label="Defective samples" value={`${Number(result.defective_sample_pct || 0).toFixed(1)}%`} />
            <Metric label="Avg quality" value={Number(result.average_predicted_quality || 0).toFixed(1)} />
            <Metric label="Risk" value={result.batch_risk} />
          </div>
          <p className="text-xs text-forest-700/70">{result.aggregation}</p>
        </div>
      )}
    </div>
  );
}

function Field({ name, label, type = "text", required = false }: any) {
  return (
    <label className="text-sm">
      {label}
      <input
        name={name}
        type={type}
        required={required}
        step="any"
        className="mt-1 w-full rounded-xl border px-3 py-2"
      />
    </label>
  );
}

function Metric({ label, value }: { label: string; value: any }) {
  return (
    <div className="rounded-xl bg-cream p-3">
      <p className="text-[11px] uppercase text-forest-700/60">{label}</p>
      <p className="font-medium capitalize">{value}</p>
    </div>
  );
}
