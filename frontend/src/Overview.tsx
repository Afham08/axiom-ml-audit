import { ArrowRight, ChevronRight } from "lucide-react";
import { useLoad, Wait, Stats } from "./shared";
import type { Audit, Detail } from "./types";
import { ModeCards } from "./Modes";

export function Overview() {
  return (
    <>
      <header className="intro">
        <div>
          <h1>Understand your data. Trust your models.</h1>
          <p>
            Axiom analyzes datasets and machine learning code to find data
            quality issues, potential leakage and unreliable evaluation
            practices.
          </p>
        </div>
      </header>
      <ModeCards />
      <div className="example-strip">
        <div>
          <h2>Try an example</h2>
          <p>
            Explore a sample workflow with a known issue and see how to read its
            evidence.
          </p>
        </div>
        <a className="primary" href="#lab">
          Try an example <ArrowRight size={16} />
        </a>
      </div>
    </>
  );
}
export function History({ explorer = false }: { explorer?: boolean }) {
  const { data, error } = useLoad<Audit[]>("audits");
  const registry = useLoad<Record<string, string>>("detectors");
  const latest = data?.find((a) => a.status === "completed");
  const rows = explorer ? data?.filter((a) => a.status === "completed") : data;
  return (
    <>
      <h1>{explorer ? "Data explorer" : "Analysis history"}</h1>
      <p>
        {explorer
          ? "Choose a completed analysis to explore its dataset profiles. Source-only analyses have no dataset profile."
          : "Open a saved analysis to review its findings and exports."}
      </p>
      {!explorer && data && (
        <Stats
          items={[
            ["Saved audits", data.length],
            [
              "Checks completed",
              data.reduce((s, a) => s + (a.summary.completed || 0), 0),
            ],
            [
              "Supported detectors",
              registry.data ? Object.keys(registry.data).length : "—",
            ],
          ]}
        />
      )}
      <section>
        {!rows ? (
          <Wait error={error} />
        ) : rows.length ? (
          rows.map((a) => (
            <a
              className="row"
              key={a.id}
              href={"#audit/" + a.id + (explorer ? "/explorer" : "")}
            >
              <span>
                <b>{a.name}</b>
                <small>{new Date(a.created).toLocaleString()}</small>
              </span>
              <span>
                {a.status}
                <ChevronRight size={16} />
              </span>
            </a>
          ))
        ) : (
          <p>
            No analyses to show. <a href="#new">Analyze files</a> or{" "}
            <a href="#lab">try an example</a>.
          </p>
        )}
      </section>
      {!explorer && latest && <Recent id={latest.id} />}
    </>
  );
}

function Recent({ id }: { id: string }) {
  const { data, error } = useLoad<Detail>("audits/" + id);
  return (
    <section>
      <h2>Latest findings</h2>
      {data ? (
        <>
          {data.report.findings
            .filter((f) => ["suspected", "detected"].includes(f.status))
            .slice(0, 4)
            .map((f) => (
              <div className="row" key={f.id}>
                <b>{f.title}</b>
                <span className={"tag " + f.severity}>{f.severity}</span>
              </div>
            ))}
          <a href={"#audit/" + id}>Inspect report →</a>
        </>
      ) : (
        <Wait error={error} />
      )}
    </section>
  );
}
