import { useState } from "react";
import { ArrowUpRight } from "lucide-react";
import { useLoad, Wait, Stats, Json } from "./shared";
import { api, type Audit, type Benchmark } from "./types";
const scenarios: Record<string, [string, string]> = {
  clean: [
    "Clean ML Pipeline",
    "Follow a training-only pipeline with an independent holdout.",
  ],
  target: [
    "Target Leakage",
    "Inspect a copied target and its held-out prediction.",
  ],
  duplicates: [
    "Train-Test Contamination",
    "Count test records also found in training.",
  ],
  preprocessing: [
    "Preprocessing Leakage",
    "Trace a transformation fitted before splitting.",
  ],
  selection: [
    "Feature Selection Leakage",
    "Trace selection learned using the full dataset.",
  ],
  imbalance: ["Class Imbalance", "Inspect minority-class representation."],
  shift: [
    "Distribution Shift",
    "Compare feature distributions across partitions.",
  ],
  groups: ["Group Leakage", "Identify shared groups across the split."],
  temporal: [
    "Temporal Leakage",
    "Check whether test dates cross the training cutoff.",
  ],
  "test-misuse": [
    "Test-Set Misuse",
    "Inspect a fit that consumes held-out rows.",
  ],
};
export function Lab() {
  const { data, error } = useLoad<string[]>("demo/scenarios"),
    models =
      useLoad<Record<string, Record<string, number>>>("demo/experiments");
  const [busy, B] = useState(""),
    [err, E] = useState("");
  const measured = models.data;
  async function run(k: string) {
    B(k);
    try {
      const a = await api<Audit>("demo/run?scenario=" + encodeURIComponent(k), {
        method: "POST",
      });
      location.hash = "audit/" + a.id;
    } catch (e) {
      E(String(e));
    } finally {
      B("");
    }
  }
  return (
    <>
      <small>Experiments</small>
      <h1>Try examples</h1>
      <p>Choose a sample analysis. Each example opens a report with evidence you can explore.</p>
      <section>
        <h2>Scenarios</h2>
        {data ? (
          data.map((k) => (
            <div className="row" key={k}>
              <div>
                <b>{scenarios[k]?.[0] || k}</b>
                <small>{scenarios[k]?.[1]}</small>
              </div>
              <button
                disabled={!!busy}
                className="secondary"
                onClick={() => run(k)}
              >
                {busy === k ? "Running…" : "Run demo"}{" "}
                <ArrowUpRight size={14} />
              </button>
            </div>
          ))
        ) : (
          <Wait error={error} />
        )}
      </section>
      {err && <p role="alert">{err}</p>}
      <section>
        <h2>Outcome proxy experiments</h2>
        <p>
          Each pair uses the same records and holdout. The corrected model uses
          prediction-time inputs.
        </p>
        {measured ? (
          <div className="scroll">
            <table>
              <caption>
                Controlled model comparisons on the same evaluation rows
              </caption>
              <thead>
                <tr>
                  <th>Metric</th>
                  <th>Includes outcome</th>
                  <th>Prediction-time inputs</th>
                </tr>
              </thead>
              <tbody>
                {[
                  ["outcome_available", "prediction_time_only"],
                  ["regression_proxy", "regression_clean"],
                ].flatMap(([bad, good]) =>
                  Object.entries(measured[bad]).map(([metric, value]) => (
                    <tr key={metric}>
                      <th>{metric.toUpperCase()}</th>
                      <td>{value.toPrecision(4)}</td>
                      <td>{measured[good][metric].toPrecision(4)}</td>
                    </tr>
                  )),
                )}
              </tbody>
            </table>
          </div>
        ) : (
          <Wait error={models.error} />
        )}
      </section>
    </>
  );
}
export function Bench() {
  const { data: b, error } = useLoad<Benchmark>("benchmarks");
  const validation = useLoad<{
    overall: { scored: number; unsupported: number };
    per_detector: Record<
      string,
      { tp: number; fp: number; tn: number; fn: number; unsupported: number }
    >;
  }>("benchmarks/expanded");
  return (
    <>
      <small>Experiments</small>
      <h1>Detector benchmarks</h1>
      {b ? (
        <>
          <Stats
            items={[
              ["Precision", b.precision.toFixed(3)],
              ["Recall", b.recall.toFixed(3)],
              ["F1", b.f1.toFixed(3)],
            ]}
          />
          <section>
            <h2>Fixture outcomes</h2>
            <p>
              {b.cases.length} labeled scenario–detector pairs ·{" "}
              {b.elapsed_seconds.toFixed(2)} seconds
            </p>
            <Stats
              items={[
                ["True positive", b.tp],
                ["False positive", b.fp],
                ["True negative", b.tn],
                ["False negative", b.fn],
              ]}
            />
            <p>{b.limitation}</p>
            <details>
              <summary>Inspect fixture labels</summary>
              <Json value={b.cases} />
            </details>
          </section>
          <section>
            <h2>Expanded validation</h2>
            {validation.data ? (
              <>
                <p>
                  {validation.data.overall.scored} scored cases and{" "}
                  {validation.data.overall.unsupported} abstentions. Fixtures
                  and the external tutorial were labeled by the implementation
                  agent.
                </p>
                <div className="scroll">
                  <table>
                    <thead>
                      <tr>
                        {[
                          "Detector",
                          "TP",
                          "FP",
                          "TN",
                          "FN",
                          "Unsupported",
                        ].map((k) => (
                          <th key={k}>{k}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(validation.data.per_detector).map(
                        ([k, v]) => (
                          <tr key={k}>
                            <th>{k}</th>
                            {[v.tp, v.fp, v.tn, v.fn, v.unsupported].map(
                              (n, i) => (
                                <td key={i}>{n}</td>
                              ),
                            )}
                          </tr>
                        ),
                      )}
                    </tbody>
                  </table>
                </div>
              </>
            ) : (
              <Wait error={validation.error} />
            )}
          </section>
          <section>
            <h2>Execution environment</h2>
            <Json value={b.environment} />
          </section>
        </>
      ) : (
        <Wait error={error} />
      )}
    </>
  );
}
