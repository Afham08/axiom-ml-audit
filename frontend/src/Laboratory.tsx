import { useState } from "react";
import { ArrowUpRight } from "lucide-react";
import { useLoad, Wait, Stats, Json } from "./shared";
import { api, type Audit, type Benchmark } from "./types";
export function Lab() {
  const { data, error } = useLoad<string[]>("demo/scenarios"),
    models =
      useLoad<Record<string, Record<string, number>>>("demo/experiments");
  const [busy, B] = useState(""),
    [err, E] = useState("");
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
      <h1>Demo laboratory</h1>
      <p>Run a seeded fixture and inspect the evidence in its audit report.</p>
      <section>
        <h2>Scenarios</h2>
        {data ? (
          data.map((k, i) => (
            <div className="row" key={k}>
              <div>
                <small>Fixture {String(i + 1).padStart(2, "0")}</small>
                <b className="capitalize">{k}</b>
              </div>
              <button
                disabled={!!busy}
                className="secondary"
                onClick={() => run(k)}
              >
                {busy === k ? "Runningâ€¦" : "Run demo"}{" "}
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
        {models.data ? (
          Object.entries(models.data).map(([k, v]) => (
            <details key={k}>
              <summary>{k.replaceAll("_", " ")}</summary>
              <Json value={v} />
            </details>
          ))
        ) : (
          <Wait error={models.error} />
        )}
      </section>
    </>
  );
}
export function Bench() {
  const { data: b, error } = useLoad<Benchmark>("benchmarks");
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
              {b.cases.length} labeled scenarioâ€“detector pairs Â·{" "}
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
