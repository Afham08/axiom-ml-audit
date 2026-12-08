import { useState } from "react";
import { Download } from "lucide-react";
import { Evidence, Measurements, ShiftEvidence } from "./Evidence";
import { useLoad, Wait, Stats } from "./shared";
import { api, type Detail, type Profile, type Report } from "./types";
const sev = ["critical", "high", "medium", "low", "informational"];
function Explorer({ r }: { r: Report }) {
  const [side, S] = useState("train");
  const p: Profile | undefined = r.profiles[side];
  if (!p) return <p>No dataset profile for this audit.</p>;
  return (
    <>
      <label>
        Partition
        <select value={side} onChange={(e) => S(e.target.value)}>
          {Object.keys(r.profiles).map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
      </label>
      <Stats
        items={[
          ["Rows", p.rows],
          ["Columns", p.width],
          ["Duplicate rows", p.duplicates],
        ]}
      />
      {Object.keys(p.classes).length > 0 && (
        <section>
          <h2>Class counts</h2>
          <p>
            Share of all {p.rows.toLocaleString()} partition rows. Up to 12
            recorded classes are shown.
          </p>
          <table className="classes">
            <thead>
              <tr>
                <th>Class</th>
                <th>Rows</th>
                <th>Share</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(p.classes).map(([name, count]) => (
                <tr key={name}>
                  <th scope="row">{name}</th>
                  <td>{count}</td>
                  <td>
                    <progress
                      aria-label={name + " share of rows"}
                      value={count}
                      max={p.rows}
                    />{" "}
                    {((100 * count) / p.rows).toFixed(1)}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
      <section>
        <h2>Column profiles</h2>
        {Object.entries(p.columns).map(([name, info]) => (
          <details key={name}>
            <summary>
              {name} · {String(info.dtype)} · {String(info.missing)} missing
            </summary>
            <progress
              aria-label={"Missing share for " + name}
              value={Number(info.missing)}
              max={p.rows}
            />
            <Measurements data={info} />
          </details>
        ))}
      </section>
      <section className="scroll">
        <h2>Pearson correlation</h2>
        <p className="scale-key">
          <i /> −1 negative · 0 neutral · +1 positive. A dash means unavailable.
        </p>
        <table>
          <thead>
            <tr>
              <th>Feature</th>
              {Object.keys(p.correlations).map((c) => (
                <th key={c}>{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Object.entries(p.correlations).map(([c, row]) => (
              <tr key={c}>
                <th>{c}</th>
                {Object.keys(p.correlations).map((k) => (
                  <td
                    key={k}
                    style={{
                      background:
                        row[k] == null
                          ? "#f1f2f3"
                          : "rgba(" +
                            (row[k] < 0 ? "190,113,55" : "34,135,137") +
                            "," +
                            Math.abs(row[k]) * 0.58 +
                            ")",
                    }}
                  >
                    {row[k] ?? "—"}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <section>
        <h2>Train–test comparisons</h2>
        {r.comparisons.length === 0 && (
          <p>No paired distributions available.</p>
        )}
        {r.comparisons.map((i) => (
          <details key={String(i.column)}>
            <summary>{String(i.column)}</summary>
            <ShiftEvidence data={i} />
          </details>
        ))}
        {r.findings
          .filter(
            (f) => f.detector.startsWith("overlap.") && f.status !== "skipped",
          )
          .map((f) => (
            <details key={f.id}>
              <summary>{f.title}</summary>
              <Evidence f={f} />
            </details>
          ))}
      </section>
    </>
  );
}
function AnalysisSummary({ report }: { report: Report }) {
  const detected = report.findings.filter((f) => f.status === "detected");
  const suspected = report.findings.filter((f) => f.status === "suspected");
  const first = [...detected, ...suspected].sort(
    (a, b) => sev.indexOf(a.severity) - sev.indexOf(b.severity),
  )[0];
  return (
    <section className="result-summary">
      <h2>What Axiom found</h2>
      {Object.entries(report.profiles).map(([side, p]) => (
        <p key={side}>
          <strong>
            {side === "train" ? "Primary dataset" : "Testing dataset"}
          </strong>{" "}
          · {p.rows.toLocaleString()} rows and {p.width} columns. {p.duplicates}{" "}
          duplicate rows and{" "}
          {Object.values(p.columns).filter((c) => Number(c.missing) > 0).length}{" "}
          columns with missing values.
        </p>
      ))}
      {report.coverage?.source && (
        <p>
          Code inspection covered {report.coverage.source.blocks} blocks.
          Coverage was {report.coverage.source.state}.
        </p>
      )}
      <p>
        {detected.length} measured findings and {suspected.length} suspected
        issues. Suspected issues need your knowledge of how the data was
        collected.
      </p>
      {first ? (
        <p>
          <strong>Investigate first</strong> · {first.title}
          {first.columns.length
            ? " (" + first.columns.join(", ") + ")"
            : ""}. {first.correction}
        </p>
      ) : (
        <p>
          Review the coverage below to see which questions the available files
          could answer.
        </p>
      )}
    </section>
  );
}
export function Results({
  id,
  explorer = false,
}: {
  id: string;
  explorer?: boolean;
}) {
  const { data, error } = useLoad<Detail>("audits/" + id);
  const [tab, T] = useState(explorer ? "Dataset explorer" : "Findings"),
    [filter, F] = useState("issues"),
    [category, setCategory] = useState("all"),
    [err, E] = useState("");
  if (!data) return <Wait error={error} />;
  async function remove() {
    if (!confirm("Delete this audit and its saved report?")) return;
    try {
      await api("audits/" + id, { method: "DELETE" });
      location.hash = "history";
    } catch (e) {
      E(String(e));
    }
  }
  return (
    <>
      <header>
        <div>
          <small>AXIOM audit report</small>
          <h1>{data.name}</h1>
        </div>
        {data.status === "completed" && (
          <a
            className="secondary"
            href={"/api/audits/" + id + "/report?format=html"}
          >
            HTML report
          </a>
        )}
        {data.status === "completed" && (
          <a className="secondary" href={"/api/audits/" + id + "/report"}>
            <Download size={16} />
            JSON report
          </a>
        )}
      </header>
      {data.status === "completed" ? (
        <>
          <AnalysisSummary report={data.report} />
          <Stats
            items={[
              ["Completed", data.report.summary.completed || 0],
              ["Skipped", data.report.summary.skipped || 0],
              ["High severity", data.report.summary.by_severity?.high || 0],
            ]}
          />
          <section aria-label="Coverage">
            <h2>Audit coverage</h2>
            {data.report.findings
              .filter(
                (f) =>
                  typeof f.evidence.predictive_check === "string" &&
                  f.evidence.predictive_check.startsWith("skipped"),
              )
              .map((f) => (
                <p key={f.id} className="subcheck">
                  <strong>Skipped sub-check · {f.columns.join(", ")}</strong> ·{" "}
                  {String(f.evidence.predictive_check)}
                </p>
              ))}
            {data.report.coverage ? (
              <>
                <p>
                  {data.report.coverage.source
                    ? "Source " +
                      data.report.coverage.source.state +
                      " · " +
                      data.report.coverage.source.recognized_calls +
                      " recognized calls across " +
                      data.report.coverage.source.blocks +
                      " inspected blocks."
                    : "Source analysis requires an uploaded script or notebook."}
                </p>
                {data.report.coverage.source?.reasons.map((x) => (
                  <p key={x.reason}>
                    {x.reason} · {x.scope}, line {x.line}
                  </p>
                ))}
              </>
            ) : (
              <p>
                Detailed coverage was unavailable when this audit was saved.
              </p>
            )}
            {data.report.findings.filter((f) =>
              ["skipped", "error", "unsupported"].includes(f.status),
            ).length > 0 && (
              <details>
                <summary>
                  Skipped, unsupported and failed checks (
                  {
                    data.report.findings.filter((f) =>
                      ["skipped", "error", "unsupported"].includes(f.status),
                    ).length
                  }
                  )
                </summary>
                {data.report.findings
                  .filter((f) =>
                    ["skipped", "error", "unsupported"].includes(f.status),
                  )
                  .map((f) => (
                    <p key={f.id}>
                      <b>{f.detector}</b> · {f.status} · {f.title}
                    </p>
                  ))}
              </details>
            )}
          </section>
          <div className="tabs">
            {["Findings", "Dataset explorer"].map((k) => (
              <button aria-pressed={tab === k} onClick={() => T(k)} key={k}>
                {k}
              </button>
            ))}
          </div>
          {tab === "Dataset explorer" ? (
            <Explorer r={data.report} />
          ) : (
            <>
              <div className="filters">
                <label>
                  Category
                  <select
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                  >
                    <option value="all">All categories</option>
                    {Array.from(
                      new Set(
                        data.report.findings.map(
                          (f) => f.detector.split(".")[0],
                        ),
                      ),
                    )
                      .sort()
                      .map((c) => (
                        <option key={c}>{c}</option>
                      ))}
                  </select>
                </label>
                <label>
                  Show checks
                  <select value={filter} onChange={(e) => F(e.target.value)}>
                    {[
                      "issues",
                      "all",
                      "passed",
                      "skipped",
                      "unsupported",
                      "error",
                      "detected",
                      "suspected",
                    ].map((k) => (
                      <option key={k}>{k}</option>
                    ))}
                  </select>
                </label>
              </div>
              {filter === "issues" &&
                !data.report.findings.some((f) =>
                  ["suspected", "detected"].includes(f.status),
                ) && (
                  <p className="notice">
                    {data.report.summary.completed
                      ? "No issues detected in the completed checks."
                      : "No checks completed with a finding or pass."}
                  </p>
                )}
              {data.report.findings.some(
                (f) =>
                  f.detector === "overlap.exact" && f.status === "detected",
              ) && (
                <p>
                  Feature and full-row overlap can describe the same records.
                  Their counts overlap.
                </p>
              )}
              {sev.map((level) => {
                const rows = data.report.findings.filter(
                  (f) =>
                    f.severity === level &&
                    (category === "all" ||
                      f.detector.split(".")[0] === category) &&
                    (filter === "all" ||
                      (filter === "issues"
                        ? ["suspected", "detected"].includes(f.status)
                        : f.status === filter)),
                );
                return (
                  rows.length > 0 && (
                    <section key={level}>
                      <h2 className="capitalize">
                        {level} · {rows.length}
                      </h2>
                      {Array.from(
                        new Set(rows.map((f) => f.detector.split(".")[0])),
                      ).map((group) => (
                        <div className="finding-group" key={group}>
                          <h3>
                            {group === "overlap" ? "Partition overlap" : group}
                          </h3>
                          {rows
                            .filter((f) => f.detector.split(".")[0] === group)
                            .map((f) => (
                              <details key={f.id}>
                                <summary>
                                  <span className={"badge " + f.status}>
                                    {f.status}
                                  </span>{" "}
                                  {f.title}{" "}
                                  <small>{f.columns.join(", ")}</small>
                                </summary>
                                <small>
                                  {f.detector} · {f.status} · {f.confidence}{" "}
                                  confidence
                                </small>
                                <Evidence f={f} />
                                <h3>Suggested correction</h3>
                                <p>{f.correction}</p>
                                <h3>Method and limitations</h3>
                                <p>
                                  {f.methodology} {f.limitations}
                                </p>
                              </details>
                            ))}
                        </div>
                      ))}
                    </section>
                  )
                );
              })}
              <p>{data.report.limitations}</p>
            </>
          )}
        </>
      ) : (
        <p>Audit status · {data.status}</p>
      )}
      <button className="secondary" onClick={remove}>
        Delete audit
      </button>
      {err && <p role="alert">{err}</p>}
    </>
  );
}
