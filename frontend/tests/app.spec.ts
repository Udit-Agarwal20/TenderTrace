import { test, expect, Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
async function capture(page: Page, name: string) {
  await page.evaluate(() => document.fonts.ready);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  if (process.env.SHOTS)
    await page.screenshot({ path: "../docs/screenshots/" + name + ".png" });
}
async function audit(page: Page) {
  const issues = (
    await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
      .analyze()
  ).violations;
  expect
    .soft(issues.map((i) => [i.id, i.nodes.map((x) => x.target)]))
    .toEqual([]);
}
test("landing and keyboard", async ({ page }) => {
  await page.goto("/");
  await capture(page, "home");
  await page.keyboard.press("Tab");
  await expect(page.locator(".brand").first()).toBeFocused();
  await audit(page);
  await page.locator("body").click({ position: { x: 5, y: 5 } });
  for (const width of [820, 390]) {
    await page.setViewportSize({ width, height: 844 });
    await capture(page, "home-" + width);
  }
  await page.getByText("Who is TenderTrace for?").click();
  await expect(page.getByText(/Indian MSMEs, contractors/)).toBeVisible();
});
test("review, compare, export and revisit", async ({ page }) => {
  await page.goto("/");
  await page.getByText("Try live demo").first().click();
  await expect(page.getByText("Active tenders").first()).toBeVisible();
  await capture(page, "dashboard");
  await audit(page);
  await page
    .getByRole("button", {
      name: "Electrical maintenance contract",
      exact: true,
    })
    .click();
  await expect(page.getByText(/below the/)).toBeVisible();
  await page.getByText("Open PDF").waitFor();
  await capture(page, "evidence");
  await audit(page);
  await page.getByLabel("Analysis version").selectOption({ index: 1 });
  await expect(page.getByText(/meets the threshold/)).toBeVisible();
  await page.getByLabel("Analysis version").selectOption({ index: 0 });
  await page.getByRole("button", { name: "Amendments" }).click();
  await expect(page.getByText("2 changed clauses")).toBeVisible();
  await capture(page, "amendments");
  await page.getByRole("button", { name: "Report" }).click();
  const download = page.waitForEvent("download");
  await page.getByText("All rows CSV").click();
  expect((await download).suggestedFilename()).toContain("csv");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("button", { name: "Evidence", exact: true }).click();
  await capture(page, "mobile");
  await page.reload();
  await expect(page.getByText("Active tenders").first()).toBeVisible();
});
test("local account, vault, upload, review, logout", async ({ page }) => {
  await page.goto("/workspace?signup");
  await page.getByLabel("Email").fill("test" + Date.now() + "@example.org");
  await page.getByLabel("Password").fill("local-example-password");
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByLabel("Company name").fill("Example Co");
  await page.getByText("Save profile").click();
  await page.locator("input[type=file]").setInputFiles("../demo/GST.pdf");
  await expect(page.getByText("Save correction")).toBeVisible();
  await page.getByText("Dashboard").click();
  await page.getByText("New tender").click();
  await page.getByLabel("Tender name").fill("Test project");
  await page.getByText("Create tender").click();
  await page
    .locator("input[type=file]")
    .setInputFiles("../demo/Electrical-AMC-v1.pdf");
  await expect(page.getByText(/6 requirements/)).toBeVisible({
    timeout: 12000,
  });
  await page.getByText("Manual review").click();
  await page.getByLabel("Review note").fill("Check with purchaser");
  await page.getByText("Save review").click();
  await expect(page.getByText(/Reviewer · Check/)).toBeVisible();
  await page.getByText("Sign out").click();
  await expect(page).toHaveURL("/");
});
test("read-only hosted snapshot and PDF citations", async ({ page }) => {
  await page.addInitScript(() => {
    sessionStorage.setItem("tt", "snapshot");
    sessionStorage.setItem("sample", "1");
  });
  await page.goto("/workspace");
  await expect(page.getByText(/Read-only snapshot/)).toBeVisible();
  await page
    .getByRole("button", {
      name: "Electrical maintenance contract",
      exact: true,
    })
    .click();
  await page.getByRole("button", { name: /Turnover.pdf/ }).click();
  await expect(page.frameLocator("iframe").owner()).toHaveAttribute(
    "title",
    "Turnover.pdf",
  );
  await expect(page.getByText("Save review")).toHaveCount(0);
  await page.getByRole("button", { name: /need attention/ }).click();
  await expect(page.getByLabel("Status")).toHaveValue("Gaps");
});
