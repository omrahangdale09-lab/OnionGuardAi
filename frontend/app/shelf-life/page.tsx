"use client";

import { useEffect, useState } from "react";
import { apiGet } from "@/lib/api";

export default function ShelfLifePage() {
  const [data, setData] = useState<any>(null);
  useEffect(() => {
    apiGet("/api/shelf-life/status").then(setData).catch(() => setData({ error: true }));
  }, []);

  return (
    <div className="space-y-6">
      <h2 className="text-3xl font-semibold">Shelf-life & weight-loss</h2>
      <div className="card p-8 bg-forest-950 text-white">
        <p className="text-xl font-medium">Storage prediction model awaiting validated experimental dataset.</p>
        <p className="text-sm text-white/70 mt-3 max-w-3xl">
          The supplied workspace files do not contain labelled storage duration, daily weight, warehouse
          temperature or humidity series. XGBoost and LSTM pipelines are implemented but untrained.
          No fabricated shelf-life numbers are shown.
        </p>
      </div>
      <div className="grid md:grid-cols-2 gap-4">
        <div className="card p-5">
          <h3 className="font-medium">Interface ready for future data</h3>
          <ul className="mt-3 text-sm space-y-1 text-forest-700/80">
            <li>Initial weight — not in current datasets</li>
            <li>Current weight — not in current datasets</li>
            <li>Storage duration — not in current datasets</li>
            <li>Temperature / humidity history — not in current datasets</li>
          </ul>
        </div>
        <div className="card p-5 text-sm">
          <pre className="whitespace-pre-wrap text-xs bg-cream p-4 rounded-xl overflow-auto">
            {JSON.stringify(data, null, 2)}
          </pre>
        </div>
      </div>
    </div>
  );
}
