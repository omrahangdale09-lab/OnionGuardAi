"use client";

import { useState } from "react";
import { apiPost } from "@/lib/api";

export default function DecisionPage() {
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const body: Record<string, any> = {
      quantity_kg: Number(fd.get("quantity_kg")),
      current_price_per_quintal: Number(fd.get("current_price_per_quintal")),
      future_price_per_quintal: Number(fd.get("future_price_per_quintal")),
      weight_loss_pct: Number(fd.get("weight_loss_pct")),
      spoilage_pct: Number(fd.get("spoilage_pct")),
      storage_cost: Number(fd.get("storage_cost")),
      transport_cost: Number(fd.get("transport_cost")),
      other_costs: Number(fd.get("other_costs")),
      immediate_selling_costs: Number(fd.get("immediate_selling_costs")),
      storage_days: Number(fd.get("storage_days")),
      market: String(fd.get("market") || ""),
      use_forecast_price: fd.get("use_forecast_price") === "on",
      forecast_horizon: Number(fd.get("forecast_horizon")),
    };
    setLoading(true);
    setError(null);
    try {
      setResult(await apiPost("/api/decision/recommend", body));
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-3xl font-semibold">Sell or store decision centre</h2>
        <p className="text-sm text-forest-700/70 max-w-3xl">
          Compares immediate sale versus storing. Storage loss percentages are user scenario values
          because no validated weight-loss dataset is available. Enable forecast to replace the future
          price with the SARIMAX endpoint for a selected market.
        </p>
      </div>
      <form onSubmit={onSubmit} className="card p-6 grid md:grid-cols-3 gap-3">
        {[
          ["quantity_kg", "Quantity kg", 2000],
          ["current_price_per_quintal", "Current ₹/quintal", 1800],
          ["future_price_per_quintal", "Future ₹/quintal", 2100],
          ["weight_loss_pct", "Expected weight loss %", 4],
          ["spoilage_pct", "Expected spoilage %", 6],
          ["storage_cost", "Storage cost", 2000],
          ["transport_cost", "Transport", 900],
          ["other_costs", "Other costs", 300],
          ["immediate_selling_costs", "Immediate selling costs", 250],
          ["storage_days", "Storage days", 14],
        ].map(([name, label, val]) => (
          <label key={String(name)} className="text-sm">
            {label}
            <input name={String(name)} type="number" step="any" defaultValue={val as number} className="mt-1 w-full rounded-xl border px-3 py-2" />
          </label>
        ))}
        <label className="text-sm">
          Market
          <select name="market" className="mt-1 w-full rounded-xl border px-3 py-2">
            <option>Ahmedabad</option>
            <option>Hyderabad</option>
            <option>Mumbai</option>
          </select>
        </label>
        <label className="text-sm">
          Forecast horizon
          <select name="forecast_horizon" className="mt-1 w-full rounded-xl border px-3 py-2">
            <option value="7">7</option>
            <option value="14">14</option>
            <option value="30">30</option>
          </select>
        </label>
        <label className="text-sm flex items-center gap-2 mt-6">
          <input type="checkbox" name="use_forecast_price" /> Use SARIMAX future price
        </label>
        <button className="md:col-span-3 rounded-xl bg-forest-800 text-white py-2.5" disabled={loading}>
          {loading ? "Optimising…" : "Recommend action"}
        </button>
      </form>
      {error && <p className="text-sm text-harvest">{error}</p>}
      {result && (
        <div className="grid lg:grid-cols-2 gap-4">
          <div className="card p-6">
            <p className="text-xs uppercase tracking-wide">Option A — sell now</p>
            <p className="text-3xl font-semibold mt-2">₹{Number(result.current_net).toFixed(0)}</p>
            <p className="text-sm mt-2">Revenue ₹{Number(result.current_revenue).toFixed(0)}</p>
          </div>
          <div className="card p-6">
            <p className="text-xs uppercase tracking-wide">Option B — store then sell</p>
            <p className="text-3xl font-semibold mt-2">₹{Number(result.future_net).toFixed(0)}</p>
            <p className="text-sm mt-2">Remaining {Number(result.future_sale_quantity_kg).toFixed(1)} kg</p>
          </div>
          <div className="lg:col-span-2 card p-6">
            <p className="text-sm uppercase text-forest-700/60">Recommended action</p>
            <p className="text-2xl font-semibold capitalize mt-1">{result.recommended_action.replaceAll("_", " ")}</p>
            <p className="mt-2">{result.summary}</p>
            <p className="text-sm mt-2">
              Advantage ₹{Number(result.net_difference).toFixed(0)} · break-even future price ₹
              {Number(result.break_even_future_price || 0).toFixed(0)} · scenario {result.scenario_type}
            </p>
            <p className="text-xs text-forest-700/70 mt-3">{(result.assumptions || []).join(" ")}</p>
          </div>
        </div>
      )}
    </div>
  );
}
