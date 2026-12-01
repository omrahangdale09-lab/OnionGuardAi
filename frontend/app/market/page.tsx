"use client";

import { useEffect, useMemo, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiGet, apiPost } from "@/lib/api";

export default function MarketPage() {
  const [markets, setMarkets] = useState<string[]>(["Ahmedabad", "Hyderabad", "Mumbai"]);
  const [market, setMarket] = useState("Ahmedabad");
  const [horizon, setHorizon] = useState(14);
  const [start, setStart] = useState("2023-01-01");
  const [end, setEnd] = useState("2024-01-31");
  const [hist, setHist] = useState<any>(null);
  const [fc, setFc] = useState<any>(null);
  const [compare, setCompare] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setError(null);
    try {
      const prices = await apiGet<any>(
        `/api/market/prices?market=${encodeURIComponent(market)}&start=${start}&end=${end}`
      );
      setHist(prices);
      setMarkets(prices.markets || markets);
      const forecast = await apiPost<any>("/api/market/forecast", { market, horizon });
      setFc(forecast);
    } catch (e: any) {
      setError(e.message);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function loadCompare() {
    const rows = [];
    for (const m of markets) {
      const p = await apiGet<any>(`/api/market/prices?market=${m}`);
      rows.push(p.latest);
    }
    setCompare(rows);
  }

  const chartData = useMemo(() => {
    const observed = (hist?.history || []).map((r: any) => ({
      date: r.date,
      observed: r.modal_price,
    }));
    const forecast = (fc?.forecast || []).map((r: any) => ({
      date: r.date,
      forecast: r.modal_price,
      lower: r.lower,
      upper: r.upper,
    }));
    const map = new Map<string, any>();
    for (const row of [...observed, ...forecast]) {
      map.set(row.date, { ...map.get(row.date), ...row });
    }
    return Array.from(map.values()).sort((a, b) => a.date.localeCompare(b.date));
  }, [hist, fc]);

  const latest = hist?.latest;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-3xl font-semibold">Mandi price predictor</h2>
        <p className="text-sm text-forest-700/70">Solid line = observed history. Dashed = SARIMAX forecast.</p>
      </div>
      <div className="card p-4 grid md:grid-cols-5 gap-3">
        <select className="rounded-xl border px-3 py-2" value={market} onChange={(e) => setMarket(e.target.value)}>
          {markets.map((m) => (
            <option key={m}>{m}</option>
          ))}
        </select>
        <input className="rounded-xl border px-3 py-2" type="date" value={start} onChange={(e) => setStart(e.target.value)} />
        <input className="rounded-xl border px-3 py-2" type="date" value={end} onChange={(e) => setEnd(e.target.value)} />
        <select className="rounded-xl border px-3 py-2" value={horizon} onChange={(e) => setHorizon(Number(e.target.value))}>
          <option value={7}>7-day forecast</option>
          <option value={14}>14-day forecast</option>
          <option value={30}>30-day forecast</option>
        </select>
        <button onClick={load} className="rounded-xl bg-forest-800 text-white">Update</button>
      </div>
      {error && <p className="text-harvest text-sm">{error}</p>}
      {latest && (
        <div className="grid sm:grid-cols-4 gap-3">
          <Tile label="Latest observed date" value={latest.date} />
          <Tile label="Modal" value={`₹${latest.modal_price}`} />
          <Tile label="Min" value={latest.min_price ?? "—"} />
          <Tile label="Max" value={latest.max_price ?? "—"} />
        </div>
      )}
      <div className="card p-5">
        <div className="flex justify-between text-sm mb-3">
          <span>
            {hist?.state} / {hist?.district} / {market} · trend {fc?.trend || "n/a"}
          </span>
          <span className="text-forest-700/60">{fc?.interval}</span>
        </div>
        <div className="h-80">
          <ResponsiveContainer>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" minTickGap={28} tick={{ fontSize: 11 }} />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line dataKey="observed" name="Observed modal" stroke="#123326" dot={false} connectNulls={false} />
              <Line dataKey="forecast" name="Forecast" stroke="#e07a3d" strokeDasharray="6 4" dot={false} />
              <Line dataKey="lower" name="80% lower" stroke="#94a3b8" strokeDasharray="2 2" dot={false} />
              <Line dataKey="upper" name="80% upper" stroke="#94a3b8" strokeDasharray="2 2" dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
      <button onClick={loadCompare} className="text-sm underline">
        Compare latest observed prices across markets
      </button>
      {compare.length > 0 && (
        <div className="grid md:grid-cols-3 gap-3">
          {compare.map((c) => (
            <div key={c.market} className="card p-4">
              <p className="font-medium">{c.market}</p>
              <p className="text-xs">{c.date}</p>
              <p className="text-2xl mt-2">₹{c.modal_price}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function Tile({ label, value }: { label: string; value: any }) {
  return (
    <div className="card p-4">
      <p className="text-xs text-forest-700/60">{label}</p>
      <p className="text-xl font-semibold">{value}</p>
    </div>
  );
}
