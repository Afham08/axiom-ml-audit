import { ChevronRight, FilePlus2, ScanLine } from "lucide-react";
import { useLoad, Wait, Stats } from "./shared";
import type { Audit, Detail } from "./types";
export function Overview() {
  const { data, error } = useLoad<Audit[]>("audits"),
    registry = useLoad<Record<string, string>>("detectors");
  const latest = data?.find((a) => a.status === "completed");
  return (
    <>
      <header>
        <div>
          <small>Workspace</small>
          <h1>Audit overview</h1>
          <p>Reliable models begin with reliable foundations.</p>
        </div>
        <a className="primary" href="#new">
          <FilePlus2 size={16} />
          New audit
        </a>
      </header>
      {!data ? (
        <Wait error={error} />
      ) : (
        <>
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
          <section>
            <h2>Audit history</h2>
            {data.length === 0 ? (
              <div className="empty">
                <ScanLine />
                <h3>Your audit history starts here</h3>
                <p>
                  Analyze a dataset or source file, or try a reproducible demo.
                </p>
                <a href="#lab">Open demo laboratory →</a>
              </div>
            ) : (
              data.map((a) => (
                <a className="row" key={a.id} href={"#audit/" + a.id}>
                  <span>
                    <b>{a.name}</b>
                    <small>{new Date(a.created).toLocaleString()}</small>
                  </span>
                  <span>
                    {a.status} <ChevronRight size={14} />
                  </span>
                </a>
              ))
            )}
          </section>
          {latest && <Recent id={latest.id} />}
        </>
      )}
      {registry.error && <Wait error={registry.error} />}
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
