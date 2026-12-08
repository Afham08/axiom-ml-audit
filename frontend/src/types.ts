export type Summary = {
  completed?: number;
  skipped?: number;
  by_severity?: Record<string, number>;
};
export type Audit = {
  id: string;
  name: string;
  created: string;
  status: string;
  summary: Summary;
};
export type Finding = {
  id: string;
  detector: string;
  title: string;
  severity: string;
  status: string;
  confidence: string;
  evidence: Record<string, unknown>;
  columns: string[];
  methodology: string;
  correction: string;
  limitations: string;
};
export type Profile = {
  rows: number;
  width: number;
  duplicates: number;
  columns: Record<string, Record<string, unknown>>;
  correlations: Record<string, Record<string, number>>;
  classes: Record<string, number>;
};
export type Report = {
  product?: string;
  coverage?: {
    source?: {
      state: string;
      blocks: number;
      recognized_calls: number;
      reasons: { reason: string; scope: string; line: number }[];
    };
    missing_inputs?: string[];
  };
  summary: Summary;
  findings: Finding[];
  profiles: Record<string, Profile>;
  comparisons: Record<string, unknown>[];
  limitations: string;
};
export type Detail = {
  id: string;
  name: string;
  status: string;
  report: Report;
};
export type Benchmark = {
  tp: number;
  fp: number;
  tn: number;
  fn: number;
  f1: number;
  precision: number;
  recall: number;
  elapsed_seconds: number;
  environment: Record<string, unknown>;
  limitation: string;
  cases: {
    scenario: string;
    detector: string;
    expected: boolean;
    observed: boolean;
  }[];
};
export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch("/api/" + path, init);
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : data.detail?.message || "Request failed (" + res.status + ")",
    );
  }
  return res.status === 204 ? (undefined as T) : res.json();
}
