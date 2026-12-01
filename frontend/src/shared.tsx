import { useEffect, useState } from "react";
import { api } from "./types";
export function useLoad<T>(path: string, revision = 0) {
  const [state, set] = useState<{ data?: T; error?: string; path?: string }>(
    {},
  );
  useEffect(() => {
    let live = true;
    set({});
    api<T>(path)
      .then((data) => live && set({ data, path }))
      .catch((e) => live && set({ error: e.message, path }));
    return () => {
      live = false;
    };
  }, [path, revision]);
  return state.path === path ? state : {};
}
export function Wait({ error }: { error?: string }) {
  return (
    <p role="status" className="notice">
      {error || "Loading local recordsâ€¦"}
    </p>
  );
}
export function Json({ value }: { value: unknown }) {
  return <pre>{JSON.stringify(value, null, 2)}</pre>;
}
export function Stats({ items }: { items: [string, string | number][] }) {
  return (
    <div className="stats">
      {items.map(([label, n]) => (
        <div key={label}>
          <small>{label}</small>
          <strong>{n}</strong>
        </div>
      ))}
    </div>
  );
}
