"use client";

import { useEffect, useState } from "react";
import { apiGet } from "@/lib/api";
import {
  Line,
  LineChart,
  ResponsiveContainer,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
} from "recharts";

export default function ModelsPage() {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    apiGet("/api/models/status")
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  if (error) return <p className="text-harvest">{error}</p>;
  if (!data) return <p>Loading model cards…</p>;

  const image = data.efficientnet_b0?.metrics;
  const rf = data.random_forest_quality_risk?.metrics;
  const price = data.sarimax_prices?.metrics;

  return (
    <div className="space-y-6">
      <h2 className="text-3xl font-semibold">Model performance</h2>
      <p className="text-sm text-forest-700/70">Only metrics from actual training runs are shown.</p>

      <section className="card p-6 space-y-4">
        <h3 className="font-medium">EfficientNet-B0 · {data.efficientnet_b0.status}</h3>
        {!image && <p className="text-sm">No evaluation file yet. Train the image model.</p>}
        {image && (
          <>
            <p className="text-sm">
              Train/val/test images used: {image.train_images_used}/{image.val_images_used}/{image.test_images_used}.
              Test macro F1 {image.test_classification_report?.["macro avg"]?.["f1-score"]?.toFixed(3)}.
            </p>
            <div className="h-64">
              <ResponsiveContainer>
                <LineChart data={image.history || []}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="epoch" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Line dataKey="train_acc" name="Train acc" stroke="#1c4a36" />
                  <Line dataKey="val_acc" name="Val acc" stroke="#e07a3d" />
                </LineChart>
              </ResponsiveContainer>
            </div>
            <Confusion matrix={image.confusion_matrix} labels={image.class_names} />
          </>
        )}
      </section>

      <section className="card p-6">
        <h3 className="font-medium">Random forest quality risk · {data.random_forest_quality_risk.status}</h3>
        {rf ? (
          <div className="mt-3">
            <p className="text-sm">Macro F1 {rf.classification_report?.["macro avg"]?.["f1-score"]?.toFixed(3)}</p>
            <Confusion matrix={rf.confusion_matrix} labels={["healthy", "unhealthy"]} />
            <div className="mt-3 text-sm">
              {Object.entries(rf.feature_importance || {}).map(([k, v]) => (
                <div key={k} className="flex justify-between">
                  <span>{k}</span>
                  <span>{Number(v).toFixed(3)}</span>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <p className="text-sm mt-2">Not trained yet.</p>
        )}
      </section>

      <section className="card p-6">
        <h3 className="font-medium">
          Defect detection (unhealthy bulbs) · {data.defect_detection_bulbs?.status}
        </h3>
        {data.defect_detection_bulbs?.metrics ? (
          <div className="mt-3 text-sm space-y-2">
            <p>
              Precision {data.defect_detection_bulbs.metrics.precision?.toFixed(3)} · recall{" "}
              {data.defect_detection_bulbs.metrics.recall?.toFixed(3)} · F1{" "}
              {data.defect_detection_bulbs.metrics.f1?.toFixed(3)}
            </p>
            <Confusion
              matrix={data.defect_detection_bulbs.metrics.confusion_matrix}
              labels={["healthy bulb", "unhealthy bulb"]}
            />
          </div>
        ) : (
          <p className="text-sm mt-2">Not trained yet.</p>
        )}
      </section>

      <section className="card p-6">
        <h3 className="font-medium">SARIMAX prices · {data.sarimax_prices.status}</h3>
        {(price?.markets || []).map((m: any) => (
          <div key={m.market} className="mt-3 rounded-xl bg-cream p-3 text-sm">
            <p className="font-medium">{m.market}</p>
            {m.status !== "trained" ? (
              <p>{m.status}</p>
            ) : (
              <p>
                Observed rows {m.n_observed}. Test MAE SARIMAX {m.sarimax_test_metrics.mae.toFixed(1)} vs naive{" "}
                {m.naive_persistence_test_metrics.mae.toFixed(1)}. RMSE {m.sarimax_test_metrics.rmse.toFixed(1)}. MAPE{" "}
                {m.sarimax_test_metrics.mape.toFixed(1)}%. Directional accuracy{" "}
                {(m.sarimax_test_metrics.directional_accuracy * 100).toFixed(1)}%.
              </p>
            )}
          </div>
        ))}
      </section>

      <section className="card p-6 text-sm space-y-2">
        <p>XGBoost shelf-life: {data.xgboost_shelf_life.status}</p>
        <p>LSTM weight-loss: {data.lstm_weight_loss.status}</p>
      </section>
    </div>
  );
}

function Confusion({ matrix, labels }: { matrix?: number[][]; labels?: string[] }) {
  if (!matrix || !labels) return null;
  return (
    <div className="overflow-auto">
      <table className="text-xs border-collapse">
        <thead>
          <tr>
            <th className="p-1" />
            {labels.map((l) => (
              <th key={l} className="p-1 font-normal">
                {l.replaceAll("_", " ")}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {matrix.map((row, i) => (
            <tr key={i}>
              <td className="p-1 font-medium">{labels[i]?.replaceAll("_", " ")}</td>
              {row.map((cell, j) => (
                <td key={j} className="p-1 text-center bg-emerald-50">
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
