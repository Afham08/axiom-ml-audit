import type { Finding } from "./types";
import { Json } from "./shared";
const labels: Record<string, string> = {
  pearson: "Pearson correlation",
  spearman: "Spearman rank correlation",
  equal_fraction: "Matching target values",
  mutual_information_nats: "Mutual information (nats)",
  heldout_balanced_accuracy: "Held-out balanced accuracy",
  heldout_r2: "Held-out R²",
  n_train: "Training observations",
  n_test: "Test observations",
  ks: "KS statistic",
  wasserstein: "Wasserstein distance",
  psi: "Population Stability Index",
  p: "P-value",
  q: "Adjusted q-value",
  js_divergence: "Jensen–Shannon divergence",
  missing_delta: "Missing-rate difference",
  percent: "Overlap percentage",
  paired_sample: "Paired observations",
};
function display(key: string, v: unknown): string {
  if (v == null) return "Unavailable";
  if (typeof v === "number") {
    if (
      [
        "equal_fraction",
        "heldout_balanced_accuracy",
        "missing_delta",
        "unseen_fraction",
      ].includes(key)
    )
      return (v * 100).toFixed(1) + "%";
    if (key === "percent") return v.toFixed(1) + "%";
    return Number.isInteger(v)
      ? String(v)
      : Number(v.toPrecision(4)).toString();
  }
  if (Array.isArray(v)) return v.map((i) => display("", i)).join(", ");
  if (typeof v === "object")
    return Object.entries(v)
      .map(([k, n]) => k + " · " + display(k, n))
      .join(", ");
  return String(v);
}
export function Measurements({ data }: { data: Record<string, unknown> }) {
  return (
    <dl className="measurements">
      {Object.entries(data).map(([k, v]) => (
        <div key={k}>
          <dt>{labels[k] || k.replaceAll("_", " ")}</dt>
          <dd>{display(k, v)}</dd>
        </div>
      ))}
    </dl>
  );
}
function PythonLine({ line }: { line: string }) {
  return (
    <pre className="source">
      <code>
        {line
          .split(
            /(\b(?:def|return|fit_transform|fit|train_test_split|transform|fit_resample|cross_val_score|score)\b)/g,
          )
          .map((s, i) => (i % 2 ? <strong key={i}>{s}</strong> : s))}
      </code>
    </pre>
  );
}
export function ShiftEvidence({ data }: { data: Record<string, unknown> }) {
  return (
    <>
      <Measurements data={data} />
      <p>
        KS measures the largest gap between cumulative distributions. The
        adjusted q-value accounts for testing multiple columns. Interpret it
        alongside the effect size and sample counts.
      </p>
    </>
  );
}
export function Evidence({ f }: { f: Finding }) {
  const e = f.evidence,
    rule = f.detector;
  let panel;
  if (rule === "target.association") {
    panel = (
      <>
        <p>
          A feature that tracks the outcome closely can inflate evaluation
          results if it becomes available after prediction time.
        </p>
        <Measurements data={{ feature: f.columns.join(", "), ...e }} />
      </>
    );
  } else if (
    rule.startsWith("overlap.") &&
    typeof e.matching_rows === "number"
  ) {
    const matched = e.matching_rows,
      total = Number(e.test_rows);
    panel = (
      <>
        <p>
          {rule === "overlap.time"
            ? "Matching records have a timestamp at or before the training cutoff."
            : "Matching test records share the selected values with training records."}
          {e.expected_repeated_entities === true &&
            " Shared identifiers are expected for the declared returning-entity cohort."}
        </p>
        <Measurements
          data={{
            test_records: total,
            matching_records: matched,
            nonmatching_records: total - matched,
            percent: e.percent,
          }}
        />
        <progress
          aria-label="Matching test records"
          value={matched}
          max={total}
        />
      </>
    );
  } else if (rule === "shift.distribution") panel = <ShiftEvidence data={e} />;
  else if (rule.startsWith("static.") && typeof e.snippet === "string")
    panel = (
      <>
        <p>
          <b>{String(e.filename)}</b> · line {String(e.line)}
          {e.cell != null ? " · cell " + e.cell : ""}
          {e.scope ? " · " + e.scope : ""}
        </p>
        <PythonLine line={e.snippet} />
        <p>
          {rule === "static.before_split"
            ? "The transformation can learn from rows later used for evaluation."
            : f.title}{" "}
          {String(e.flow || "")}
        </p>
        {rule === "static.test_transform" && (
          <>
            <small>Training-fitted transformer example</small>
            <PythonLine line="X_test_scaled = fitted_scaler.transform(X_test)" />
          </>
        )}
      </>
    );
  else panel = <Measurements data={e} />;
  return (
    <>
      {panel}
      <details>
        <summary>Raw evidence</summary>
        <Json value={e} />
      </details>
    </>
  );
}
