import { useLoad, Wait } from "./shared";
export function Docs() {
  const { data, error } = useLoad<Record<string, string>>("detectors");
  return (
    <>
      <small>Reference</small>
      <h1>Documentation</h1>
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
