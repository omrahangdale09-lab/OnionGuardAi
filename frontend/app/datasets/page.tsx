"use client";

import { useEffect, useState } from "react";
import { apiGet } from "@/lib/api";

export default function DatasetsPage() {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    apiGet("/api/datasets/summary")
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  if (error) return <p className="text-harvest">{error}</p>;
  if (!data) return <p>Inspecting dataset summary…</p>;
  if (data.error) return <p>{data.error}</p>;

  const img = data.images || {};
  const prices = data.prices || {};

  return (
    <div className="space-y-6">
      <h2 className="text-3xl font-semibold">Dataset explorer</h2>
      <p className="text-sm text-forest-700/70">
        Counts are from the files actually present after extraction. Original zips remain in the parent folder.
      </p>
      <section className="card p-6">
        <h3 className="font-medium">Image dataset</h3>
        <p className="text-sm mt-1">Total images: {img.total_images}</p>
        <p className="text-sm">Defective bulb subset: {img.defective_bulb_count}</p>
        <p className="text-sm">Corrupted: {img.corrupted_count} · duplicate groups: {img.duplicate_groups}</p>
        <div className="mt-3 grid sm:grid-cols-2 gap-2 text-sm">
          {Object.entries(img.class_counts || {}).map(([k, v]) => (
            <div key={k} className="flex justify-between bg-cream rounded-lg px-3 py-2">
              <span>{k.replaceAll("_", " ")}</span>
              <span>{String(v)}</span>
            </div>
          ))}
        </div>
        <ul className="mt-3 text-xs text-forest-700/70 list-disc pl-4">
          {(img.notes || []).map((n: string) => (
            <li key={n}>{n}</li>
          ))}
        </ul>
      </section>
      <section className="card p-6">
        <h3 className="font-medium">Mandi prices</h3>
        <p className="text-sm">Valid combined rows: {prices.valid_combined_rows}</p>
        {(prices.markets || []).map((m: any) => (
          <div key={m.market} className="mt-3 text-sm rounded-xl bg-cream p-3">
            <p className="font-medium">
              {m.market}, {m.state}
            </p>
            <p>
              Raw {m.raw_rows} · valid modal {m.valid_modal_rows} · {m.date_min} to {m.date_max}
            </p>
            <p>Missing cells: {JSON.stringify(m.missing_counts)}</p>
            <p>Columns: {(m.columns || []).join(", ")}</p>
          </div>
        ))}
        <div className="mt-3 text-xs">
          {Object.entries(prices.missing_schema_fields || {}).map(([k, v]) => (
            <p key={k}>
              <b>{k}</b>: {String(v)}
            </p>
          ))}
        </div>
      </section>
      <section className="card p-6 text-sm">
        <h3 className="font-medium">Source & licence notes</h3>
        <p className="mt-2">
          Image collection: “Image Dataset of Red and White Onion Bulbs and Leaves” nested archive supplied in the
          project workspace. No licence file was bundled inside the zip. Metadata workbook contains camera EXIF only.
        </p>
        <p className="mt-2">Price CSVs: Ahmedabad, Hyderabad and Mumbai onion series (Jan 2020 – Jan 2024).</p>
        <p className="mt-2">Software-only academic system for SIH problem statement SIH26031. No hardware integration.</p>
      </section>
    </div>
  );
}
