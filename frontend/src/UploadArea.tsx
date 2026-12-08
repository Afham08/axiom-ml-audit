import { useEffect, useRef, useState } from "react";
import { Upload, FileCode2, Table2 } from "lucide-react";
import { api } from "./types";

export type Inspection = {
  rows: number;
  columns: string[];
  preview?: string[][];
};
export type Selection = { file?: File; info?: Inspection; error?: string };
export type Slot = "train" | "test" | "source";
type Props = {
  slot: Slot;
  title: string;
  help: string;
  optional?: boolean;
  value: Selection;
  onChange: (value: Selection) => void;
};

export function UploadArea({
  slot,
  title,
  help,
  optional,
  value,
  onChange,
}: Props) {
  const source = slot === "source",
    extensions = source ? [".py", ".ipynb"] : [".csv", ".parquet"];
  const max = source ? 512 * 1024 : 8 * 1024 ** 2,
    limit = source ? "512 KiB" : "8 MiB";
  const input = useRef<HTMLInputElement>(null),
    current = useRef<AbortController | null>(null);
  const [drag, setDrag] = useState(false),
    [preview, setPreview] = useState<Inspection | null>(null);
  const [previewBusy, setPreviewBusy] = useState(false),
    [previewError, setPreviewError] = useState("");
  useEffect(() => () => current.current?.abort(), []);
  function reset() {
    current.current?.abort();
    setPreview(null);
    setPreviewBusy(false);
    setPreviewError("");
    if (input.current) input.current.value = "";
  }
  async function inspect(file: File, show: boolean) {
    const controller = new AbortController();
    current.current = controller;
    const body = new FormData();
    body.set("dataset", file);
    body.set("preview", String(show));
    try {
      const info = await api<Inspection>("datasets/inspect", {
        method: "POST",
        body,
        signal: controller.signal,
      });
      if (!controller.signal.aborted) {
        if (show) setPreview(info);
        else onChange({ file, info });
      }
    } catch (e) {
      if (!controller.signal.aborted) {
        if (show) setPreviewError(String(e));
        else onChange({ file, error: String(e) });
      }
    } finally {
      if (show && !controller.signal.aborted) setPreviewBusy(false);
    }
  }
  function choose(files: FileList | null) {
    if (!files?.length) return;
    const file = files[0],
      count = files.length;
    reset();
    let error = "";
    if (count !== 1) error = "Choose one file for this upload area.";
    else if (!extensions.some((ext) => file.name.toLowerCase().endsWith(ext)))
      error =
        "Unsupported file format. Choose " + extensions.join(" or ") + ".";
    else if (file.size > max)
      error = "This file exceeds the " + limit + " limit.";
    else if (!file.size) error = "Invalid input. This file is empty.";
    onChange({ file, error });
    if (!error && !source) void inspect(file, false);
  }
  const Icon = source ? FileCode2 : Table2;
  return (
    <section
      className={"upload-area" + (drag ? " over" : "")}
      aria-label={title}
      onDragOver={(e) => {
        e.preventDefault();
        setDrag(true);
      }}
      onDragLeave={() => setDrag(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDrag(false);
        choose(e.dataTransfer.files);
      }}
    >
      <div className="upload-title">
        <Icon size={22} />
        <h2>{title}</h2>
        <small>{optional ? "Optional" : "Required"}</small>
      </div>
      <p>{help}</p>
      <div className="dropbox">
        <Upload size={24} aria-hidden="true" />
        <strong>Drop {source ? "your code file" : "your dataset"} here</strong>
        <input
          hidden
          ref={input}
          type="file"
          aria-label={title}
          accept={extensions.join(",")}
          onChange={(e) => choose(e.target.files)}
        />
        <button
          type="button"
          className="secondary"
          onClick={() => input.current?.click()}
        >
          {value.file ? "Replace file" : "Browse files"}
        </button>
        <div className="formats">
          {extensions.map((ext) => (
            <code key={ext}>{ext}</code>
          ))}
          <small>Up to {limit}</small>
        </div>
      </div>
      {value.file && (
        <div className="row selected">
          <span>
            <b>{value.file.name}</b>
            <small>{value.file.size.toLocaleString()} bytes</small>
          </span>
          <button
            type="button"
            className="secondary"
            onClick={() => {
              reset();
              onChange({});
            }}
          >
            Remove
          </button>
        </div>
      )}
      {value.error && <p role="alert">{value.error}</p>}
      {value.file && !source && !value.error && !value.info && (
        <p role="status">Inspecting dataset…</p>
      )}
      {value.info && (
        <div>
          <p role="status">
            {value.info.rows.toLocaleString()} rows ·{" "}
            {value.info.columns.length} columns
          </p>
          <details>
            <summary>Column names</summary>
            <p className="column-list">{value.info.columns.join(", ")}</p>
          </details>
          <button
            type="button"
            className="secondary"
            disabled={previewBusy}
            onClick={() => {
              if (preview) {
                setPreview(null);
                return;
              }
              setPreviewError("");
              setPreviewBusy(true);
              void inspect(value.file!, true);
            }}
          >
            {preview
              ? "Hide preview"
              : previewBusy
                ? "Loading preview…"
                : "Preview sample values"}
          </button>
          {previewError && <p role="alert">{previewError}</p>}
          {preview && (
            <div className="scroll">
              <table>
                <caption>
                  Local preview · first 3 rows and 6 columns at most
                </caption>
                <thead>
                  <tr>
                    {preview.columns.slice(0, 6).map((c) => (
                      <th key={c}>{c}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {preview.preview?.map((row, i) => (
                    <tr key={i}>
                      {row.map((cell, j) => (
                        <td key={j}>{cell || "—"}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
