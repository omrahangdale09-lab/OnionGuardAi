"use client";

import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiGet } from "@/lib/api";

type Dash = Record<string, any>;

export default function OverviewPage() {
  const [data, setData] = useState<Dash | null>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiGet<Dash>("/api/dashboard")
      .then(setData)
      .catch((e) => setError(String(e.message || e)));
    apiGet<any>("/api/market/prices?market=Ahmedabad")
      .then((d) => setHistory((d.history || []).slice(-180)))
      .catch(() => undefined);
  }, []);

  if (error) {
    return (
      <div className="card p-6 text-harvest">
        Backend unavailable. Start FastAPI on port 8000. {error}
      </div>
    );
  }
  if (!data) return <div className="card p-8">Loading dashboard from live datasets…</div>;

  const dist = Object.entries(data.quality_distribution || {}).map(([name, value]) => ({
    name: name.replaceAll("_", " "),
    value,
  }));
  const forecasts = (data.latest_forecasts || []).filter((f: any) => f.available);

  return (
    <div className="space-y-6">
      <div>
        <p className="text-sm text-forest-700/70">Overview</p>
        <h2 className="text-3xl font-semibold">Onion intelligence dashboard</h2>
        <p className="text-sm text-forest-700/70 mt-1 max-w-3xl">
          Statistics below are computed from the supplied image folders and mandi CSV files. No
          hardcoded sample prices are used.
        </p>
      </div>
      <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <Stat label="Images in dataset" value={data.total_images_processed} />
        <Stat label="User batches analysed" value={data.total_onion_batches_analysed ?? 0} />
        <Stat
          label="Healthy label share"
          value={data.healthy_onion_pct != null ? `${data.healthy_onion_pct.toFixed(1)}%` : "—"}
        />
        <Stat
          label="Unhealthy label share"
          value={data.defective_onion_pct != null ? `${data.defective_onion_pct.toFixed(1)}%` : "—"}
        />
        <Stat
          label="Avg visual quality (labelled)"
          value={data.average_visual_quality_score != null ? data.average_visual_quality_score.toFixed(1) : "—"}
        />
        <Stat
          label="Mean historical modal price"
          value={
            data.current_average_mandi_price != null
              ? `₹${Number(data.current_average_mandi_price).toFixed(0)}`
              : "—"
          }
        />
        <Stat label="Valid price records" value={data.price_records} />
        <Stat label="Storage models" value="Awaiting data" />
      </div>

      <div className="grid lg:grid-cols-2 gap-4">
        <div className="card p-5">
          <h3 className="font-medium mb-3">Onion quality distribution</h3>
          <div className="h-72">
            <ResponsiveContainer>
              <BarChart data={dist}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} interval={0} angle={-20} textAnchor="end" height={70} />
                <YAxis />
                <Tooltip />
                <Bar dataKey="value" fill="#1c4a36" radius={6} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="card p-5">
          <h3 className="font-medium mb-1">Ahmedabad observed modal prices</h3>
          <p className="text-xs text-forest-700/60 mb-3">Historical only — last 180 observed dates.</p>
          <div className="h-72">
            <ResponsiveContainer>
              <LineChart data={history}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} minTickGap={24} />
                <YAxis />
                <Tooltip />
                <Line type="monotone" dataKey="modal_price" stroke="#2d6a4f" dot={false} name="Observed" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="card p-5">
        <h3 className="font-medium mb-3">Latest 14-day SARIMAX forecasts</h3>
        {forecasts.length === 0 ? (
          <p className="text-sm text-forest-700/70">Train the price model to populate forecasts.</p>
        ) : (
          <div className="grid md:grid-cols-3 gap-3">
            {forecasts.map((f: any) => (
              <div key={f.market} className="rounded-xl bg-cream p-4">
                <p className="text-sm font-medium">{f.market}</p>
                <p className="text-xs text-forest-700/60">Trend: {f.trend}</p>
                <p className="text-2xl mt-2">
                  ₹{Number(f.forecast?.[f.forecast.length - 1]?.modal_price || 0).toFixed(0)}
                </p>
                <p className="text-xs">Day {f.horizon_days} forecast endpoint</p>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="card p-5">
        <h3 className="font-medium mb-3">Model availability</h3>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2 text-sm">
          {Object.entries(data.model_status || {}).map(([k, v]) => (
            <div key={k} className="flex justify-between bg-cream rounded-lg px-3 py-2">
              <span>{k.replaceAll("_", " ")}</span>
              <span className="font-medium">{String(v)}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: any }) {
  return (
    <div className="card p-4">
      <p className="text-xs uppercase tracking-wide text-forest-700/60">{label}</p>
      <p className="text-2xl font-semibold mt-1">{value ?? "—"}</p>
    </div>
  );
}
