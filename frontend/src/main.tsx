import { lazy, Suspense, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  History as HistoryIcon,
  Table2,
  LayoutDashboard,
  FilePlus2,
  FlaskConical,
  ChartNoAxesCombined,
  BookOpen,
  Database,
  ChevronRight,
} from "lucide-react";
import { Overview, History } from "./Overview";
import { modes, ModeCards, type Mode } from "./Modes";
import { NewAudit } from "./NewAudit";
const Results = lazy(() =>
  import("./Results").then((m) => ({ default: m.Results })),
);
import { Lab, Bench } from "./Laboratory";
import { Docs } from "./Docs";
import "./style.css";
const nav = [
  ["overview", "Home", LayoutDashboard],
  ["new", "Analyze files", FilePlus2],
  ["explorer", "Data explorer", Table2],
  ["history", "Analysis history", HistoryIcon],
  ["lab", "Try examples", FlaskConical],
  ["benchmark", "Benchmarks", ChartNoAxesCombined],
  ["docs", "Help & guides", BookOpen],
] as const;
const route = () => location.hash.slice(1) || "overview";
function App() {
  const [path, P] = useState(route());
  useEffect(() => {
    const f = () => P(route());
    window.addEventListener("hashchange", f);
    return () => window.removeEventListener("hashchange", f);
  }, []);
  const [area, item, view] = path.split("/");
  return (
    <div className="shell">
      <aside>
        <a className="brand" href="#overview">
          <img
            src="/brand/axiom-logo.svg"
            alt="AXIOM"
            width="136"
            height="32"
          />
        </a>
        <small>Reliability console</small>
        <nav>
          {nav.map(([k, label, Icon]) => (
            <a
              key={k}
              aria-current={area === k ? "page" : undefined}
              href={"#" + k}
            >
              <Icon size={17} />
              {label}
            </a>
          ))}
        </nav>
        <div className="local">
          <Database size={15} /> Local workspace
        </div>
      </aside>
      <main>
        <div className="crumb">
          <Activity size={15} /> Reliability console <ChevronRight size={13} />
          {nav.find((n) => n[0] === area)?.[1] || "Audit report"}
        </div>
        <article key={path}>
          {path.startsWith("audit/") ? (
            <Suspense fallback={<p role="status">Loading report…</p>}>
              <Results id={item} explorer={view === "explorer"} />
            </Suspense>
          ) : area === "new" ? (
            Object.hasOwn(modes, item) ? (
              <NewAudit mode={item as Mode} />
            ) : (
              <>
                <h1>Analyze files</h1>
                <p>Choose what you want to check.</p>
                <ModeCards />
              </>
            )
          ) : area === "history" || area === "explorer" ? (
            <History explorer={area === "explorer"} />
          ) : path === "lab" ? (
            <Lab />
          ) : path === "benchmark" ? (
            <Bench />
          ) : path === "docs" ? (
            <Docs />
          ) : (
            <Overview />
          )}
        </article>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
