import { test, expect } from "@playwright/test";
for (const width of [390, 1280]) {
  test("upload, inspect and delete at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 850 });
    await page.goto("/#new/dataset");
    await page.locator('input[aria-label="Dataset"]').setInputFiles({
      name: "train.csv",
      mimeType: "text/csv",
      buffer: Buffer.from("x,label\n1,1\n2,0\n"),
    });
    await page.getByLabel("Target column").selectOption("label");
    await page.getByRole("button", { name: "Run audit" }).click();
    await expect(
      page.getByRole("heading", { name: "Dataset · train.csv" }),
    ).toBeVisible();
    await page.getByRole("button", { name: "Dataset explorer" }).click();
    await expect(
      page.getByRole("heading", { name: "Column profiles" }),
    ).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBeTruthy();
    page.once("dialog", (d) => d.accept());
    await page.getByRole("button", { name: "Delete audit" }).click();
    await expect(
      page.getByRole("heading", { name: "Audit history" }),
    ).toBeVisible();
  });
}
test("run a demo and read the benchmark", async ({ page }) => {
  await page.goto("/#lab");
  await page
    .locator(".row")
    .filter({ hasText: "target" })
    .getByRole("button")
    .click();
  await expect(
    page.locator("summary").filter({ hasText: "Potential target proxy" }),
  ).toBeVisible();
  await page
    .locator("summary")
    .filter({ hasText: "Potential target proxy" })
    .click();
  await expect(page.getByText("Suggested correction")).toBeVisible();
  await page.getByRole("link", { name: "Benchmarks & validation" }).click();
  await expect(
    page.getByRole("heading", { name: "Fixture outcomes" }),
  ).toBeVisible();
});
