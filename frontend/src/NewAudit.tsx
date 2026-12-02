import React, { useState } from "react";
import { api, type Audit } from "./types";
export function NewAudit() {
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget),
      body = new FormData(),
      options: Record<string, unknown> = {};
    for (const [k, v] of form) {
      if (v instanceof File) {
        if (v.size) body.set(k, v);
      } else if (v.trim())
        options[k] = ["exclude", "available_at_prediction"].includes(k)
          ? v.split(",").map((s) => s.trim())
          : v;
    }
    body.set("options", JSON.stringify(options));
    setBusy(true);
    setError("");
    try {
      const res = await api<Audit>("audits", { method: "POST", body });
      location.hash = "audit/" + res.id;
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <small>Workspace</small>
      <h1>New audit</h1>
      <p>Analyze tabular data, Python source, or both.</p>
      <form onSubmit={submit}>
        <section>
          <h2>Inputs</h2>
          {[
            ["train", "Training dataset", ".csv,.parquet"],
            ["test", "Testing dataset", ".csv,.parquet"],
            ["source", "Python or notebook", ".py,.ipynb"],
          ].map(([id, label, accept]) => (
            <label key={id}>
              {label}
              <input type="file" name={id} accept={accept} />
            </label>
          ))}
          <small>8 MiB per dataset · 512 KiB source</small>
        </section>
        <section>
          <h2>Evaluation design</h2>
          <div className="grid">
            <label>
              <input type="checkbox" name="returning_entities" value="true" />
              Returning identifiers are expected
            </label>
            <label>
              Split design
              <select name="split">
                <option>unspecified</option>
                <option>random</option>
                <option>chronological</option>
                <option>grouped</option>
              </select>
            </label>
            <label>
              Task
              <select name="task">
                <option>classification</option>
                <option>regression</option>
              </select>
            </label>
            {[
              ["target", "Target column"],
              ["identifier", "Identifier column"],
              ["group", "Group column"],
              ["time", "Time column (chronological split)"],
              ["exclude", "Excluded columns (comma-separated)"],
              [
                "available_at_prediction",
                "Known prediction-time columns (comma-separated)",
              ],
              ["metric", "Reported metric (accuracy, mae or rmse)"],
              ["prediction", "Test prediction column"],
              ["reported", "Reported metric value"],
            ].map(([id, label]) => (
              <label key={id}>
                {label}
                <input name={id} />
              </label>
            ))}
          </div>
        </section>
        {error && <p role="alert">{error}</p>}
        <button disabled={busy}>{busy ? "Analyzing…" : "Run audit"}</button>
      </form>
    </>
  );
}
