import { useState } from "react";
import { ArrowRight, ChevronRight, Plus, FlaskConical } from "lucide-react";
import { useLoad, Wait, Stats } from "./shared";
import type { Audit, Detail } from "./types";
import { ModeCards } from "./Modes";
function kind(name: string) {
  if (name.startsWith("Demo / ")) return "Sample";
  return (
    /^(Dataset|Comparison|Source|Workflow) · /.exec(name)?.[1] || "Saved audit"
  );
}
function findingCount(a: Audit) {
  if (a.status !== "completed" || !a.summary.by_severity) return "—";
  const count = Object.values(a.summary.by_severity).reduce((n, v) => n + v, 0);
  return count + " " + (count === 1 ? "finding" : "findings");
}
function AuditRows({
  rows,
  explorer = false,
}: {
  rows: Audit[];
  explorer?: boolean;
}) {
  return (
    <div className="audit-list">
      {rows.map((a) => (
        <a
          className="row audit-row"
          key={a.id}
          href={"#audit/" + a.id + (explorer ? "/explorer" : "")}
        >
          <div>
            <strong>{a.name}</strong>
            <small>
              {kind(a.name)} ·{" "}
              <time dateTime={a.created}>
                {new Date(a.created).toLocaleString()}
              </time>
            </small>
          </div>
          <div className="row-meta">
            <span className={"badge " + a.status}>{a.status}</span>
            <small>{findingCount(a)}</small>
            <ChevronRight size={14} />
          </div>
        </a>
      ))}
    </div>
  );
}
export function Overview() {
  const { data, error } = useLoad<Audit[]>("audits");
  return (
    <>
      <header className="workspace-head">
        <div>
          <small>Machine learning reliability auditor</small>
          <h1>Evaluate the reliability of your machine learning workflow.</h1>
          <p>
            Inspect datasets and source code for leakage, contamination and
            unreliable evaluation practices.
          </p>
          <div className="actions">
            <a className="primary" href="#new">
              <Plus size={16} />
              New audit
            </a>
            <a className="secondary" href="#lab">
              <FlaskConical size={16} />
              Try a sample audit
            </a>
          </div>
        </div>
      </header>
      <h2>Analysis modes</h2>
      <ModeCards />
      <section className="ledger">
        <header>
          <h2>Recent audits</h2>
          <a href="#history">
            View history <ArrowRight size={14} />
          </a>
        </header>
        {!data ? (
          <Wait error={error} />
        ) : data.length ? (
          <AuditRows rows={data.slice(0, 4)} />
        ) : (
          <p>No saved audits yet. Run an audit to review its findings here.</p>
        )}
      </section>
    </>
  );
}
export function History({ explorer = false }: { explorer?: boolean }) {
  const { data, error } = useLoad<Audit[]>("audits"),
    registry = useLoad<Record<string, string>>("detectors");
  const [query, Q] = useState(""),
    [status, S] = useState("all"),
    [sort, O] = useState("newest");
  const available =
    data?.filter((a) => !explorer || a.status === "completed") || [];
  const rows = available
    .filter(
      (a) =>
        a.name.toLowerCase().includes(query.toLowerCase()) &&
        (status === "all" || a.status === status),
    )
    .sort((a, b) =>
      sort === "name"
        ? a.name.localeCompare(b.name)
        : sort === "oldest"
          ? a.created.localeCompare(b.created)
          : b.created.localeCompare(a.created),
    );
  const latest = data?.find((a) => a.status === "completed");
  return (
    <>
      <h1>{explorer ? "Data explorer" : "Audit history"}</h1>
      <p>
        {explorer
          ? "Open a completed audit to explore available column profiles and train-test comparisons."
          : "Search the latest 100 saved audits and reopen their evidence."}
      </p>
      {!explorer && data && (
        <Stats
          items={[
            ["Saved audits", data.length],
            [
              "Checks completed",
              data.reduce((n, a) => n + (a.summary.completed || 0), 0),
            ],
            [
              "Supported detectors",
              registry.data ? Object.keys(registry.data).length : "—",
            ],
          ]}
        />
      )}
      <section>
        <div className="filters">
          <label>
            Search audits
            <input
              type="search"
              value={query}
              onChange={(e) => Q(e.target.value)}
            />
          </label>
          {!explorer && (
            <label>
              Status
              <select value={status} onChange={(e) => S(e.target.value)}>
                {["all", "completed", "failed", "running"].map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
            </label>
          )}
          <label>
            Sort by
            <select value={sort} onChange={(e) => O(e.target.value)}>
              <option value="newest">Newest first</option>
              <option value="oldest">Oldest first</option>
              <option value="name">Audit name</option>
            </select>
          </label>
        </div>
        {!data ? (
          <Wait error={error} />
        ) : rows.length ? (
          <AuditRows rows={rows} explorer={explorer} />
        ) : (
          <p>
            No matching audits. <a href="#new">Start a new audit</a>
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
      {!data ? (
        <Wait error={error} />
      ) : (
        <>
          {data.report.findings
            .filter((f) => ["detected", "suspected"].includes(f.status))
            .slice(0, 4)
            .map((f) => (
              <div className="row" key={f.id}>
                {f.title}
                <span className={"badge " + f.severity}>{f.severity}</span>
              </div>
            ))}
          <a href={"#audit/" + id}>Inspect latest report →</a>
        </>
      )}
    </section>
  );
}
