import { useState } from "react";
import { Download } from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
} from "recharts";
import { useLoad, Wait, Stats, Json } from "./shared";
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
          <ResponsiveContainer width="100%" height={160}>
            <BarChart
              data={Object.entries(p.classes).map(([name, count]) => ({
                name,
                count,
              }))}
            >
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="count" fill="#258477" />
            </BarChart>
          </ResponsiveContainer>
        </section>
      )}
      <section>
        <h2>Column profiles</h2>
        {Object.entries(p.columns).map(([name, info]) => (
          <details key={name}>
            <summary>
              {name} Â· {String(info.dtype)} Â· {String(info.missing)} missing
            </summary>
            <Json value={info} />
          </details>
        ))}
      </section>
      <section className="scroll">
        <h2>Pearson correlation</h2>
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
                        "rgba(47,145,126," + Math.abs(row[k] || 0) * 0.45 + ")",
                    }}
                  >
                    {row[k]?.toFixed(2) ?? "â€”"}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <section>
        <h2>Trainâ€“test comparisons</h2>
        {r.comparisons.length === 0 && (
          <p>No paired distributions available.</p>
        )}
        {r.comparisons.map((i) => (
          <details key={String(i.column)}>
            <summary>{String(i.column)}</summary>
            <Json value={i} />
          </details>
        ))}
        {r.findings
          .filter(
            (f) => f.detector.startsWith("overlap.") && f.status !== "skipped",
          )
          .map((f) => (
            <details key={f.id}>
              <summary>{f.title}</summary>
              <Json value={f.evidence} />
            </details>
          ))}
      </section>
    </>
  );
}
export function Results({ id }: { id: string }) {
  const { data, error } = useLoad<Detail>("audits/" + id);
  const [tab, T] = useState("Findings"),
    [filter, F] = useState("issues"),
    [err, E] = useState("");
  if (!data) return <Wait error={error} />;
  async function remove() {
    if (!confirm("Delete this audit and its saved report?")) return;
    try {
      await api("audits/" + id, { method: "DELETE" });
      location.hash = "overview";
    } catch (e) {
      E(String(e));
    }
  }
  return (
    <>
      <header>
        <div>
          <small>Audit report</small>
          <h1>{data.name}</h1>
        </div>
        {data.status === "completed" && (
          <a className="secondary" href={"/api/audits/" + id + "/report"}>
            <Download size={16} />
            JSON report
          </a>
        )}
      </header>
      {data.status === "completed" ? (
        <>
          <Stats
            items={[
              ["Completed", data.report.summary.completed || 0],
              ["Skipped", data.report.summary.skipped || 0],
              ["High severity", data.report.summary.by_severity?.high || 0],
            ]}
          />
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
              <label>
                Show checks
                <select value={filter} onChange={(e) => F(e.target.value)}>
                  {[
                    "issues",
                    "all",
                    "passed",
                    "skipped",
                    "detected",
                    "suspected",
                  ].map((k) => (
                    <option key={k}>{k}</option>
                  ))}
                </select>
              </label>
              {sev.map((level) => {
                const rows = data.report.findings.filter(
                  (f) =>
                    f.severity === level &&
                    (filter === "all" ||
                      (filter === "issues"
                        ? ["suspected", "detected"].includes(f.status)
                        : f.status === filter)),
                );
                return (
                  rows.length > 0 && (
                    <section key={level}>
                      <h2 className="capitalize">
                        {level} Â· {rows.length}
                      </h2>
                      {rows.map((f) => (
                        <details key={f.id}>
                          <summary>
                            {f.title} <small>{f.columns.join(", ")}</small>
                          </summary>
                          <small>
                            {f.detector} Â· {f.status} Â· {f.confidence}{" "}
                            confidence
                          </small>
                          <Json value={f.evidence} />
                          <h3>Suggested correction</h3>
                          <p>{f.correction}</p>
                          <h3>Method and limitations</h3>
                          <p>
                            {f.methodology} {f.limitations}
                          </p>
                        </details>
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
        <p>Audit status Â· {data.status}</p>
      )}
      <button className="secondary" onClick={remove}>
        Delete audit
      </button>
      {err && <p role="alert">{err}</p>}
    </>
  );
}
