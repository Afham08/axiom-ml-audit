import { test, expect } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
for (const width of [390, 1280]) {
  test(
    "review the independent source and export at " + width,
    async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto("/#new/code");
      await expect(page).toHaveTitle("New audit · AXIOM");
      const logo = page.getByRole("img", { name: "AXIOM" });
      await expect(logo).toBeVisible();
      await expect
        .poll(() =>
          logo.evaluate((el) => (el as HTMLImageElement).naturalWidth),
        )
        .toBeGreaterThan(0);
      const icon = await page.locator('link[rel="icon"]').getAttribute("href");
      expect(icon).toBe("/brand/favicon.svg");
      expect(
        (await page.request.get(icon!)).headers()["content-type"],
      ).toContain("image/svg+xml");
      await page
        .locator('input[aria-label="Machine learning source code"]')
        .setInputFiles(resolve("../examples/independent_preprocessing.py"));
      await page.getByRole("button", { name: "Run audit" }).click();
      await page
        .locator("summary")
        .filter({ hasText: "Full-data operation feeds a split" })
        .click();
      await expect(page.locator("pre.source")).toContainText(
        "scaler.fit_transform(X)",
      );
      await expect(
        page.getByText(/independent_preprocessing.py.*line 7/),
      ).toBeVisible();
      await expect(page.getByRole("main")).not.toContainText(/Â|â€|�/);
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      ).toBeTruthy();
      const url = page.url(),
        id = url.split("/").at(-1)!;
      const download = page.waitForEvent("download");
      await page.getByRole("link", { name: "JSON report" }).click();
      const file = await download;
      const report = JSON.parse(await readFile((await file.path())!, "utf8"));
      expect(report.coverage.source.state).toBe("analyzed");
      expect(
        report.findings.find(
          (f: { detector: string }) => f.detector === "static.before_split",
        ).evidence.line,
      ).toBe(7);
      if (width <= 850)
        await page.getByRole("button", { name: "Menu" }).click();
      await page
        .getByRole("link", { name: "Audit history", exact: true })
        .click();
      await page.reload();
      await expect(
        page.locator('a.row[href="#audit/' + id + '"]'),
      ).toBeVisible();
      await page.goto(url);
      page.once("dialog", (d) => d.accept());
      await page.getByRole("button", { name: "Delete audit" }).click();
      await expect(
        page.getByRole("heading", { name: "Audit history" }),
      ).toBeVisible();
      await expect(page.locator('a[href="#audit/' + id + '"]')).toHaveCount(0);
    },
  );
}
test("clean demo, structured target measurements and readable scenarios", async ({
  page,
}) => {
  await page.goto("/#lab");
  await expect(
    page.getByText("Train-Test Contamination", { exact: true }),
  ).toBeVisible();
  await page
    .locator(".row")
    .filter({ hasText: "Clean ML Pipeline" })
    .getByRole("button")
    .click();
  await expect(
    page.getByText("No issues detected in the completed checks."),
  ).toBeVisible();
  await page.goto("/#lab");
  await page
    .locator(".row")
    .filter({ hasText: "Target Leakage" })
    .getByRole("button")
    .click();
  await page
    .locator("summary")
    .filter({ hasText: "Potential target proxy" })
    .click();
  await expect(
    page.getByText("Pearson correlation", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText("Matching target values", { exact: true }),
  ).toBeVisible();
});
