import { ArrowUpRight, Braces, Columns2, Layers3, Table2 } from "lucide-react";

export const modes = {
  dataset: {
    title: "Analyze a dataset",
    icon: Table2,
    files: "1 dataset",
    description:
      "Explore missing values, duplicates and outliers. Choose an outcome to check class balance and potential target leakage.",
  },
  compare: {
    title: "Compare training and testing datasets",
    icon: Columns2,
    files: "2 datasets",
    description:
      "Find overlapping records, possible contamination and differences between your training and testing data.",
  },
  code: {
    title: "Check machine learning code",
    icon: Braces,
    files: "1 script or notebook",
    description:
      "Look for supported preprocessing and evaluation mistakes. Axiom reads the code without executing it.",
  },
  workflow: {
    title: "Analyze a complete ML workflow",
    icon: Layers3,
    files: "Dataset + code",
    description:
      "Combine a training dataset and source file in one report. Add a testing dataset to check the split.",
  },
};
export type Mode = keyof typeof modes;
export function ModeCards() {
  return (
    <div className="mode-grid">
      {Object.entries(modes).map(([id, mode]) => (
        <a className="mode-card" key={id} href={"#new/" + id}>
          <div className="card-top">
            <mode.icon size={23} />
            <small>{mode.files}</small>
          </div>
          <h2>{mode.title}</h2>
          <p>{mode.description}</p>
          <div className="card-foot">
            <span>
              {id === "code"
                ? ".py · .ipynb"
                : id === "workflow"
                  ? "Table and source files"
                  : ".csv · .parquet"}
            </span>
            <ArrowUpRight size={17} />
          </div>
        </a>
      ))}
    </div>
  );
}
