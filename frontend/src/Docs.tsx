import { useLoad, Wait } from "./shared";
export function Docs() {
  const { data, error } = useLoad<Record<string, string>>("detectors");
  return (
    <>
      <small>Reference</small>
      <h1>Help &amp; guides</h1>
      <p>
        Use Axiom when you want to understand a table or check whether a model
        evaluation is trustworthy. It identifies issues and suggests
        corrections. Your original files stay unchanged.
      </p>
      <section>
        <h2>Choose your starting point</h2>
        <ul>
          <li>
            <a href="#new/dataset">One dataset</a> · Check quality with a .csv
            or .parquet table. Optionally select the outcome you want to
            predict.
          </li>
          <li>
            <a href="#new/compare">Two datasets</a> · Compare training and
            testing tables for repeated records and changing distributions.
          </li>
          <li>
            <a href="#new/code">Machine learning code</a> · Upload a .py script
            or .ipynb notebook to inspect recognized fitting and evaluation
            steps.
          </li>
          <li>
            <a href="#new/workflow">Complete workflow</a> · Supply a training
            table and code, plus a testing table if available.
          </li>
        </ul>
        <p>
          Tables can be up to 8 MiB each. Source files can be up to 512 KiB.
          Column inspection stays local. Sample values appear only if you
          request a preview.
        </p>
      </section>
      <section>
        <h2>What is data leakage?</h2>
        <p>
          Leakage happens when training or evaluation uses information that
          would be unavailable at prediction time. A hospital discharge outcome,
          for example, would reveal the answer to a model making a prediction at
          admission.
        </p>
        <a href="#lab">Try the target leakage example</a>
      </section>
      <section>
        <h2>Coverage and next steps</h2>
        <p>
          Axiom cannot establish when a feature became available or resolve all
          dynamic Python behavior. Expand a finding for affected columns or
          records, source lines, and a suggested correction. Check skipped and
          unsupported items for gaps.
        </p>
        <p>
          Open a saved analysis from Analysis history and choose HTML report for
          a readable copy or JSON report for structured evidence. Exports may
          include sensitive labels and code excerpts.
        </p>
      </section>
      <section>
        <h2>Reading a report</h2>
        <p>
          Detected findings establish measured properties such as overlap.
          Suspected findings need domain context. Expand each check to inspect
          evidence, the method used and its limits.
        </p>
        <p>
          Skipped checks identify missing inputs or insufficient observations. A
          clean report covers only the implemented checks.
        </p>
      </section>
      <section>
        <h2>Local data handling</h2>
        <p>
          Source analysis reads syntax trees. SQLite retains reports, including
          profile labels and source snippets. Deleting a saved audit removes its
          report from history. Use the service on a trusted local machine.
        </p>
      </section>
      <section>
        <h2>Detector catalog</h2>
        {data ? (
          Object.entries(data).map(([k, v]) => (
            <div className="row" key={k}>
              <code>{k}</code>
              <span>{v}</span>
            </div>
          ))
        ) : (
          <Wait error={error} />
        )}
      </section>
    </>
  );
}
