import { useState } from "react";
import { ArrowUpRight } from "lucide-react";
import { useLoad, Wait, Stats, Json } from "./shared";
import { api, type Audit, type Benchmark } from "./types";
const scenarios: Record<string, [string, string]> = {
  clean: [
    "Clean ML Pipeline",
    "A training-only pipeline provides a clean control. Inspect completed checks and coverage to see what the holdout supports.",
  ],
  target: [
    "Target Leakage",
    "A feature copies the outcome. Inspect matching values and single-feature prediction to understand why evaluation scores can inflate.",
  ],
  duplicates: [
    "Train-Test Contamination",
    "Repeated rows cross the split. Compare feature and full-row matches to identify affected test records.",
  ],
  preprocessing: [
    "Preprocessing Leakage",
    "A transform learns from all rows before the split. Follow its source line to see where the holdout influenced preprocessing.",
  ],
  selection: [
    "Feature Selection Leakage",
    "Selection uses the full dataset. Inspect the selection line to see how held-out labels influenced the choice of features.",
  ],
  imbalance: [
    "Class Imbalance",
    "One class is rare. Compare class counts to see why aggregate accuracy can obscure poor minority performance.",
  ],
  shift: [
    "Distribution Shift",
    "A feature changes distribution between partitions. Inspect effect sizes to gauge the difference.",
  ],
  groups: [
    "Group Leakage",
    "Groups cross the split. Inspect shared groups to assess whether the test represents unseen entities.",
  ],
  temporal: [
    "Temporal Leakage",
    "Testing includes earlier observations. Inspect the cutoff and affected rows to evaluate the time ordering.",
  ],
  "test-misuse": [
    "Test-Set Misuse",
    "An estimator fits on held-out rows. Review the reported line to see where the evaluation boundary breaks.",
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
      <h1>Sample audits</h1>
      <p>
        Choose a sample analysis. Each example opens a report with evidence you
        can explore.
      </p>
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
    overall: {
      scored: number;
      unsupported: number;
      tp: number;
      tn: number;
      fp: number;
      fn: number;
      precision: number;
      recall: number;
      f1: number;
    };
    elapsed_seconds: number;
    cases: unknown[];
    per_detector: Record<
      string,
      { tp: number; fp: number; tn: number; fn: number; unsupported: number }
    >;
  }>("benchmarks/expanded");
  return (
    <>
      <h1>Benchmarks &amp; validation</h1>
      <p>
        Recorded outcomes on labeled fixtures. These small, agent-labeled suites
        do not establish real-world accuracy.
      </p>
      {b ? (
        <>
          <section className="scroll">
            <h2>Benchmark comparison</h2>
            <table>
              <thead>
                <tr>
                  {[
                    "Suite",
                    "Scored",
                    "Abstained",
                    "TP",
                    "TN",
                    "FP",
                    "FN",
                    "Precision",
                    "Recall",
                    "F1",
                    "Runtime",
                  ].map((k) => (
                    <th key={k}>{k}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {[
                  [
                    "Original synthetic",
                    b,
                    b.cases.length,
                    0,
                    b.elapsed_seconds,
                  ] as const,
                  ...(validation.data
                    ? [
                        [
                          "Expanded validation",
                          validation.data.overall,
                          validation.data.overall.scored,
                          validation.data.overall.unsupported,
                          validation.data.elapsed_seconds,
                        ] as const,
                      ]
                    : []),
                ].map(([label, m, n, u, time]) => (
                  <tr key={label}>
                    <th>{label}</th>
                    {[
                      n,
                      u,
                      m.tp,
                      m.tn,
                      m.fp,
                      m.fn,
                      m.precision.toFixed(3),
                      m.recall.toFixed(3),
                      m.f1.toFixed(3),
                      time.toFixed(3) + " s",
                    ].map((v, i) => (
                      <td key={i}>{v}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
            <p>
              Precision is the fraction of alerts matching labels. Recall is the
              fraction of expected alerts found. F1 balances the two.
              Abstentions are excluded from these scores.
            </p>
          </section>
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
                <details>
                  <summary>Expanded case labels and rationale</summary>
                  <Json value={validation.data.cases} />
                </details>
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
            <h2>Frozen source-code challenge</h2>
            <p>
              The first evaluation found 6 of 8 expected alerts, with 5 true
              negatives, 0 false positives and 1 abstention (F1 0.857). The
              post-fix regression found all 8 on the same cases. These are
              recorded release results from validation/release/before.json and
              after.json. Cases reused after fixes do not measure held-out
              performance.
            </p>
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
