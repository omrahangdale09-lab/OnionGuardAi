"use client";

import { useEffect, useState } from "react";
import { apiGet, apiPost } from "@/lib/api";

const defaults = {
  quantity_kg: 1000,
  current_price_per_quintal: 0,
  future_price_per_quintal: 0,
  weight_loss_pct: 5,
  spoilage_pct: 8,
  storage_cost: 1500,
  transport_cost: 800,
  other_costs: 400,
  immediate_selling_costs: 200,
  storage_days: 14,
};

export default function FinancialPage() {
  const [form, setForm] = useState(defaults);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  function set<K extends keyof typeof defaults>(key: K, value: number) {
    const next = { ...form, [key]: value };
    setForm(next);
  }

  useEffect(() => {
    apiGet<any>("/api/market/prices?market=Ahmedabad")
      .then((d) => {
        const modal = Number(d?.latest?.modal_price);
        if (!modal) return;
        setForm((prev) =>
          prev.current_price_per_quintal
            ? prev
            : { ...prev, current_price_per_quintal: modal, future_price_per_quintal: modal }
        );
      })
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    if (!form.current_price_per_quintal || !form.future_price_per_quintal) return;
    const t = setTimeout(() => {
      apiPost("/api/financial/calculate", form)
        .then(setResult)
        .catch((e) => setError(String(e.message || e)));
    }, 200);
    return () => clearTimeout(t);
  }, [form]);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-3xl font-semibold">Financial loss calculator</h2>
        <p className="text-sm text-forest-700/70">
          Current price defaults to the latest observed Ahmedabad modal price from the supplied CSV.
          Weight-loss and spoilage are user assumptions, not model predictions.
        </p>
      </div>
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="card p-6 grid gap-3">
          {Object.entries(form).map(([key, value]) => (
            <label key={key} className="text-sm">
              {key.replaceAll("_", " ")}
              <input
                type="number"
                step="any"
                value={value}
                onChange={(e) => set(key as any, Number(e.target.value))}
                className="mt-1 w-full rounded-xl border px-3 py-2"
              />
            </label>
          ))}
        </div>
        <div className="card p-6 space-y-3">
          {error && <p className="text-harvest text-sm">{error}</p>}
          {result && (
            <>
              <Row label="Current sale revenue" value={result.current_revenue} />
              <Row label="Current net" value={result.current_net} />
              <Row label="Future sale quantity (kg)" value={result.future_sale_quantity_kg} />
              <Row label="Expected future revenue" value={result.future_revenue} />
              <Row label="Future net" value={result.future_net} />
              <Row label="Net difference" value={result.net_difference} />
              <Row label="Break-even future price" value={result.break_even_future_price} />
              <p className="text-xs text-forest-700/70 pt-2">{result.summary}</p>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function Row({ label, value }: { label: string; value: number }) {
  return (
    <div className="flex justify-between border-b border-forest-900/5 py-2 text-sm">
      <span>{label}</span>
      <span className="font-medium">{value == null ? "—" : Number(value).toFixed(2)}</span>
    </div>
  );
}
