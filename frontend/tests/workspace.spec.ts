import { test, expect } from "@playwright/test";
import { resolve } from "node:path";
test("explorer measurements, notebook locations and persisted titles agree with exports", async ({
  page,
  request,
}) => {
  const table = Buffer.from(
    "up,down,flat,orthogonal,label\n1,3,1,1,A\n2,2,1,-2,B\n3,1,1,1,A\n",
  );
  const book = {
    nbformat: 4,
    nbformat_minor: 5,
    metadata: {},
    cells: [
      {
        id: "sample",
        cell_type: "code",
        metadata: {},
        outputs: [],
        execution_count: null,
        source: "model.fit(X_test, y_test)",
      },
    ],
  };
  const response = await request.post("/api/audits", {
    multipart: {
      train: { name: "cohort.csv", mimeType: "text/csv", buffer: table },
      source: {
        name: "review.ipynb",
        mimeType: "application/json",
        buffer: Buffer.from(JSON.stringify(book)),
      },
      options: JSON.stringify({ target: "label" }),
    },
  });
  expect(response.status()).toBe(201);
  const { id } = await response.json();
  const report = await (
    await request.get("/api/audits/" + id + "/report")
  ).json();
  await page.goto("/#audit/" + id + "/explorer");
  const matrix = page
    .getByRole("heading", { name: "Pearson correlation" })
    .locator("..");
  const up = matrix
    .getByRole("row")
    .filter({ has: page.getByRole("rowheader", { name: "up", exact: true }) });
  const negative = report.profiles.train.correlations.up.down;
  expect(negative).toBe(-1);
  await expect(up.locator("td").nth(1)).toHaveText(String(negative));
  await expect(up.locator("td").nth(2)).toHaveText("—");
  expect(report.profiles.train.correlations.up.orthogonal).toBe(0);
  await expect(up.locator("td").nth(3)).toHaveText("0");
  const counts = page
    .locator("table.classes tr")
    .filter({ has: page.getByRole("rowheader", { name: "A", exact: true }) });
  await expect(counts).toContainText(String(report.profiles.train.classes.A));
  await expect(counts).toContainText("66.7%");
  await page.goto("/#history");
  await page.getByRole("searchbox").fill("cohort.csv");
  await page
    .locator('a[href="#audit/' + id + '"]')
    .first()
    .click();
  await expect(
    page.getByRole("heading", { name: "Workflow · cohort.csv + review.ipynb" }),
  ).toBeVisible();
  const finding = report.findings.find(
    (f: { detector: string }) => f.detector === "static.test_fit",
  );
  await page.locator("summary").filter({ hasText: finding.title }).click();
  await expect(page.getByText(/review.ipynb.*line 1.*cell 1/)).toBeVisible();
  const html = await (
    await request.get("/api/audits/" + id + "/report?format=html")
  ).text();
  await page.setContent(html);
  await expect(
    page.getByRole("heading", { name: "Executive summary" }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Dataset profiles" }),
  ).toBeVisible();
  await expect(page.locator("pre code").first()).toContainText("cell 1");
  await page.emulateMedia({ media: "print" });
  await expect(page.locator("pre code").first()).toBeVisible();
  await request.delete("/api/audits/" + id);
});
test("workspace pages fit the six requested viewport widths", async ({
  page,
  request,
}) => {
  test.setTimeout(120000);
  const demo = await request.post("/api/demo/run?scenario=shift");
  const { id } = await demo.json();
  for (const width of [320, 375, 390, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    for (const path of [
      "overview",
      "new",
      "new/dataset",
      "new/compare",
      "new/code",
      "new/workflow",
      "history",
      "explorer",
      "lab",
      "benchmark",
      "docs",
      "audit/" + id,
      "audit/" + id + "/explorer",
    ]) {
      await page.goto("/#" + path);
      await expect(page.locator("main h1")).toBeVisible();
      await expect(
        page
          .locator("main")
          .getByText("Loading local records…", { exact: true }),
      ).toHaveCount(0);
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
        path + " @ " + width,
      ).toBeTruthy();
      if (path === "overview" && width <= 768) {
        const menu = page.getByRole("button", { name: "Menu" });
        await menu.click();
        await expect(
          page
            .getByRole("navigation")
            .getByRole("link", { name: "Audit history" }),
        ).toBeVisible();
        await page.keyboard.press("Escape");
        await expect(menu).toBeFocused();
      }
      if (
        path === "overview" &&
        (width === 375 || width === 1440) &&
        process.env.CAPTURE_REDESIGN
      )
        await page.screenshot({
          path: resolve("../docs/images/workspace-" + width + ".png"),
          fullPage: true,
        });
    }
  }
  await request.delete("/api/audits/" + id);
});

test("Back returns each audit mode to selection with a visible keyboard focus and a 44px target", async ({
  page,
}) => {
  for (const width of [320, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    for (const mode of ["dataset", "compare", "code", "workflow"]) {
      await page.goto("/#new/" + mode);
      const back = page.getByRole("link", { name: "Back to audit selection" });
      await expect(back).toHaveText("Back");
      await expect(back).toHaveAttribute("href", "#new");
      await expect(back.locator("svg")).toBeVisible();
      const bounds = await back.boundingBox();
      expect(bounds!.height).toBeGreaterThanOrEqual(44);
      expect(bounds!.width).toBeGreaterThanOrEqual(44);
      await back.focus();
      await page.keyboard.press("Tab");
      await page.keyboard.press("Shift+Tab");
      await expect(back).toBeFocused();
      await expect(back).toHaveCSS("outline-style", "solid");
      await page.keyboard.press("Enter");
      await expect(page).toHaveURL(/#new$/);
      await expect(page.locator(".mode-card")).toHaveCount(4);
    }
  }
});
