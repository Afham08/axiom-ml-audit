import { test, expect } from "@playwright/test";
import { resolve } from "node:path";
const table = {
  name: "sample.csv",
  mimeType: "text/csv",
  buffer: Buffer.from("feature,outcome\nprivate,1\nother,0\n"),
};
test("choose a mode, inspect columns privately and analyze without a target", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 960 });
  await page.goto("/");
  await expect(page.locator(".mode-card")).toHaveCount(4);
  await expect(
    page.getByRole("link", { name: "Try an example", exact: true }),
  ).toBeVisible();
  if (process.env.CAPTURE_GUIDED)
    await page.screenshot({
      path: resolve("../docs/images/guided-home.png"),
      fullPage: true,
    });
  await page.getByRole("link", { name: /Analyze a dataset/ }).click();
  const zone = page.getByRole("region", { name: "Dataset", exact: true });
  await expect(zone.locator("input")).toHaveAttribute(
    "accept",
    ".csv,.parquet",
  );
  await zone.locator("input").setInputFiles(table);
  await expect(page.getByRole("status")).toContainText("2 rows · 2 columns");
  await expect(page.getByText("private", { exact: true })).toHaveCount(0);
  await page.getByRole("button", { name: "Preview sample values" }).click();
  await expect(page.getByRole("cell", { name: "private" })).toBeVisible();
  await page.getByRole("button", { name: "Hide preview" }).click();
  await expect(page.getByLabel("Target column")).toHaveValue("");
  if (process.env.CAPTURE_GUIDED)
    await page.screenshot({
      path: resolve("../docs/images/guided-upload.png"),
      fullPage: true,
    });
  await page.getByRole("button", { name: "Run analysis" }).click();
  await expect(
    page.getByRole("heading", { name: "What Axiom found" }),
  ).toBeVisible();
  await expect(page.getByText(/2 rows and 2 columns/)).toBeVisible();
});
test("comparison accepts drops and clears a rejected replacement", async ({
  page,
}) => {
  await page.goto("/#new/compare");
  const train = page.getByRole("region", { name: "Training dataset" }),
    testing = page.getByRole("region", { name: "Testing dataset" });
  await train.locator("input").setInputFiles(table);
  const run = page.getByRole("button", { name: "Run analysis" });
  await expect(run).toBeDisabled();
  await testing.evaluate((el) => {
    const transfer = new DataTransfer();
    transfer.items.add(new File(["feature,outcome\nother,0\n"], "test.csv"));
    el.dispatchEvent(
      new DragEvent("drop", { bubbles: true, dataTransfer: transfer }),
    );
  });
  await expect(run).toBeEnabled();
  await testing
    .locator("input")
    .setInputFiles({
      name: "wrong.py",
      mimeType: "text/plain",
      buffer: Buffer.from("x=1"),
    });
  await expect(testing.getByRole("alert")).toContainText(
    "Unsupported file format",
  );
  await expect(run).toBeDisabled();
  await testing.getByRole("button", { name: "Remove" }).click();
  await expect(testing.getByRole("alert")).toHaveCount(0);
  await testing.locator("input").setInputFiles(table);
  await run.click();
  await expect(
    page.getByText("Testing dataset", { exact: true }),
  ).toBeVisible();
});
test("workflow requires training data and code, with a separate optional testing area", async ({
  page,
}) => {
  await page.goto("/#new/workflow");
  const code = page.getByRole("region", {
    name: "Machine learning source code",
  });
  await expect(code.locator("input")).toHaveAttribute("accept", ".py,.ipynb");
  await expect(code).toContainText("512 KiB");
  await code.locator("input").setInputFiles(table);
  await expect(code.getByRole("alert")).toContainText(".py or .ipynb");
  await code
    .locator("input")
    .setInputFiles({
      name: "large.py",
      mimeType: "text/plain",
      buffer: Buffer.alloc(512 * 1024 + 1),
    });
  await expect(code.getByRole("alert")).toContainText("exceeds");
  await code
    .locator("input")
    .setInputFiles(resolve("../examples/independent_preprocessing.py"));
  await expect(
    page.getByRole("button", { name: "Run analysis" }),
  ).toBeDisabled();
  await page
    .getByRole("region", { name: "Training dataset" })
    .locator("input")
    .setInputFiles(table);
  await page.getByRole("button", { name: "Run analysis" }).click();
  await expect(page.getByText(/Code inspection covered/)).toBeVisible();
});
