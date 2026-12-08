import { useState, type FormEvent } from "react";
import { ArrowLeft } from "lucide-react";
import { api, type Audit } from "./types";
import { modes, type Mode } from "./Modes";
import { UploadArea, type Selection, type Slot } from "./UploadArea";

export function NewAudit({ mode }: { mode: Mode }) {
  const [files, setFiles] = useState<Record<Slot, Selection>>({
    train: {},
    test: {},
    source: {},
  });
  const [target, setTarget] = useState(""),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const hasData = mode !== "code",
    hasTest = mode === "compare" || mode === "workflow",
    hasCode = mode === "code" || mode === "workflow";
  function update(slot: Slot, value: Selection) {
    if (slot === "train" && !value.info) setTarget("");
    setFiles((old) => ({ ...old, [slot]: value }));
    setError("");
  }
  const ready =
    (!hasData || files.train.info) &&
    (mode !== "compare" || files.test.info) &&
    (!hasCode || files.source.file) &&
    (!files.test.file || files.test.info) &&
    Object.values(files).every((v) => !v.error);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!ready || busy) return;
    const options: Record<string, unknown> = {},
      body = new FormData();
    for (const [key, v] of new FormData(e.currentTarget)) {
      if (typeof v === "string" && v.trim())
        options[key] = ["exclude", "available_at_prediction"].includes(key)
          ? v.split(",").map((s) => s.trim())
          : v;
    }
    for (const [key, v] of Object.entries(files))
      if (v.file) body.set(key, v.file);
    body.set("options", JSON.stringify(options));
    setBusy(true);
    setError("");
    try {
      const r = await api<Audit>("audits", { method: "POST", body });
      location.hash = "audit/" + r.id;
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  function area(slot: Slot, title: string, help: string, optional = false) {
    return (
      <UploadArea
        slot={slot}
        title={title}
        help={help}
        optional={optional}
        value={files[slot]}
        onChange={(v) => update(slot, v)}
      />
    );
  }
  return (
    <>
      <a className="back-link" href="#new" aria-label="Back to audit selection">
        <ArrowLeft size={20} strokeWidth={2.5} aria-hidden="true" />
        Back
      </a>
      <h1>{modes[mode].title}</h1>
      <p>{modes[mode].description}</p>
      <form onSubmit={submit}>
        <fieldset disabled={busy}>
          {hasData &&
            area(
              "train",
              mode === "dataset" ? "Dataset" : "Training dataset",
              "Inspect column types, missing values, duplicates and unusual values.",
            )}
          {hasTest &&
            area(
              "test",
              "Testing dataset",
              "Compare these held-out rows with training data for overlap and distribution differences.",
              mode === "workflow",
            )}
          {hasCode &&
            area(
              "source",
              "Machine learning source code",
              "Check preprocessing and evaluation steps in a Python script or notebook. Uploaded code is never executed.",
            )}
          {hasData && (
            <section>
              <label>
                Target column (optional)
                <select
                  name="target"
                  value={target}
                  disabled={!files.train.info}
                  onChange={(e) => setTarget(e.target.value)}
                >
                  <option value="">No target selected</option>
                  {files.train.info?.columns.map((c) => (
                    <option key={c}>{c}</option>
                  ))}
                </select>
              </label>
              <p>
                The outcome your model is trying to predict. Leave this blank
                for general data quality checks.
              </p>
              <details>
                <summary>Advanced settings</summary>
                <p>
                  Use classification for labels and regression for numeric
                  outcomes. An identifier names a record, a group links related
                  observations, and a timestamp identifies when a row occurred.
                </p>
                <div className="grid">
                  <label>
                    Task
                    <select name="task">
                      <option>classification</option>
                      <option>regression</option>
                    </select>
                  </label>
                  <label>
                    Split design
                    <select name="split">
                      {[
                        "unspecified",
                        "random",
                        "chronological",
                        "grouped",
                      ].map((k) => (
                        <option key={k}>{k}</option>
                      ))}
                    </select>
                  </label>
                  {[
                    ["identifier", "Identifier column"],
                    ["group", "Group column"],
                    ["time", "Time column"],
                    ["exclude", "Excluded columns (comma-separated)"],
                    [
                      "available_at_prediction",
                      "Known prediction-time columns (comma-separated)",
                    ],
                    ["metric", "Reported metric (accuracy, mae or rmse)"],
                    ["prediction", "Test prediction column"],
                    ["reported", "Reported metric value"],
                  ]
                    .filter(
                      ([name]) =>
                        Boolean(files.test.file) ||
                        !["metric", "reported", "prediction"].includes(name),
                    )
                    .map(([name, label]) => (
                      <label key={name}>
                        {label}
                        <input name={name} />
                      </label>
                    ))}
                  <label>
                    <input
                      type="checkbox"
                      name="returning_entities"
                      value="true"
                    />
                    Returning identifiers are expected
                  </label>
                </div>
              </details>
            </section>
          )}
          {!hasData && (
            <details>
              <summary>Advanced settings</summary>
              <label>
                Known target column (optional)
                <input name="target" />
              </label>
              <p>
                Enter the outcome name if you want Axiom to check for explicit
                use of it in the code.
              </p>
            </details>
          )}
          {error && <p role="alert">{error}</p>}
          <button disabled={!ready || busy}>
            {busy ? "Analyzing…" : "Run audit"}
          </button>
        </fieldset>
      </form>
    </>
  );
}
