import { test, expect, type Page } from "@playwright/test";
import { readFile, mkdir } from "node:fs/promises";
import { resolve } from "node:path";

async function demo(page: Page, name: string) {
  await page.goto("/#lab");
  const button = page
    .locator(".row")
    .filter({ hasText: name })
    .getByRole("button");
  await button.focus();
  await button.press("Enter");
  await expect(
    page.getByRole("heading", { name: "Audit coverage" }),
  ).toBeVisible();
  return page.url().split("/").at(-1)!;
}

test("contamination counts, exports and deletion agree", async ({
  page,
  request,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.location().url + " " + m.text());
  });
  page.on("requestfailed", (r) => {
    if (r.failure()?.errorText !== "net::ERR_ABORTED") errors.push(r.url());
  });
  const id = await demo(page, "Train-Test Contamination");
  await page.reload();
  await expect(page.getByText(/Their counts overlap/)).toBeVisible();
  const path = "/api/audits/" + id;
  const result = await (await request.get(path + "/report")).json();
  const exact = result.findings.find(
    (f: { detector: string }) => f.detector === "overlap.exact",
  );
  expect(exact.evidence.matching_rows).toBe(32);
  await page.locator("summary").filter({ hasText: exact.title }).click();
  await expect(page.getByRole("progressbar").first()).toHaveAttribute(
    "value",
    "32",
  );
  const event = page.waitForEvent("download");
  await page.getByRole("link", { name: "HTML report" }).click();
  const html = await readFile((await (await event).path())!, "utf8");
  expect(result.product).toBe("Axiom");
  expect(html).toContain("<title>Axiom audit report</title>");
  expect(html).toContain(exact.title);
  expect(html).toContain("sensitive");
  page.once("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "Delete audit" }).click();
  await expect(
    page.getByRole("heading", { name: "Analysis history" }),
  ).toBeVisible();
  expect((await request.get(path + "/report")).status()).toBe(404);
  expect(errors).toEqual([]);
});

test("shift and controlled metrics match the API", async ({
  page,
  request,
}) => {
  await page.goto("/#lab");
  const model = await (await request.get("/api/demo/experiments")).json();
  const measured = page.getByRole("row").filter({ hasText: "ACCURACY" });
  await expect(measured).toContainText(
    model.prediction_time_only.accuracy.toPrecision(4),
  );
  const id = await demo(page, "Distribution Shift");
  const r = await (await request.get("/api/audits/" + id + "/report")).json();
  const shift = r.findings.find(
    (f: { detector: string; status: string }) =>
      f.detector === "shift.distribution" && f.status === "suspected",
  );
  const section = page
    .locator("details")
    .filter({ has: page.locator("summary").filter({ hasText: shift.title }) })
    .filter({ hasText: shift.columns[0] })
    .first();
  await section.locator("summary").first().click();
  await expect(
    section.getByText("KS statistic", { exact: true }),
  ).toBeVisible();
  await expect(
    section
      .locator("dt")
      .filter({ hasText: "Wasserstein distance" })
      .locator("..")
      .locator("dd"),
  ).toHaveText(String(Number(shift.evidence.wasserstein.toPrecision(4))));
  if (process.env.CAPTURE_RELEASE_SCREENSHOT) {
    await page.setViewportSize({ width: 1280, height: 1000 });
    await page.evaluate(() => window.scrollTo(0, 0));
    await mkdir(resolve("../docs/images"), { recursive: true });
    await page.screenshot({
      path: resolve("../docs/images/shift-report.png"),
      fullPage: true,
    });
  }
});
test("unsupported source and invalid upload communicate coverage and errors", async ({
  page,
}) => {
  await page.goto("/#new/code");
  const input = page.locator(
    'input[aria-label="Machine learning source code"]',
  );
  await input.setInputFiles({
    name: "dynamic.py",
    mimeType: "text/plain",
    buffer: Buffer.from("getattr(estimator,operation)(rows)"),
  });
  await page.getByRole("button", { name: "Run analysis" }).click();
  await expect(page.getByText(/Source unsupported/)).toBeVisible();
  await expect(
    page.getByText("No issues detected in the completed checks."),
  ).toHaveCount(0);
  await page.goto("/#new/dataset");
  await page.locator('input[aria-label="Dataset"]').setInputFiles({
    name: "empty.csv",
    mimeType: "text/csv",
    buffer: Buffer.alloc(0),
  });
  await expect(
    page.getByRole("button", { name: "Run analysis" }),
  ).toBeDisabled();
  await expect(page.getByRole("alert")).toContainText("Invalid input");
});
