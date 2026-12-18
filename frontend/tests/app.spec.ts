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

test("sign in, project management and vault correction", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/workspace");
  await page.getByRole("heading", { name: "Sign in" }).waitFor();
  await capture(page, "login");
  await audit(page);
  await page.getByText("Create an account").click();
  await capture(page, "signup");
  const email = "qa" + Date.now() + "@example.invalid";
  const password = "sample-only-credential";
  const fill = async () => {
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password").fill(password);
  };
  await fill();
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByLabel("Company name").waitFor();
  await audit(page);
  await page.getByText("Skip for now").click();
  await page.getByText("New tender").click();
  await capture(page, "new-project");
  await audit(page);
  await page.getByLabel("Tender name").fill("Demo maintenance");
  await page.getByText("Create tender").click();
  await page.getByText(/Upload the original/).waitFor();
  await page.getByRole("button", { name: "Tenders", exact: true }).click();
  await page.getByLabel("Search tenders").fill("maintenance");
  page.once("dialog", (dialog) => dialog.accept("Renamed contract"));
  await page.getByRole("button", { name: "Rename" }).click();
  await expect(page.getByText(/No tenders here/)).toBeVisible();
  await page.getByLabel("Search tenders").clear();
  await page.getByText("Renamed contract").waitFor();
  await page.getByRole("button", { name: "Archive" }).click();
  await expect(page.getByText(/No tenders here/)).toBeVisible();
  await page.getByLabel("Project status").selectOption("1");
  await page.getByRole("button", { name: "Restore" }).click();
  await expect(page.getByText(/No tenders here/)).toBeVisible();
  await page.getByRole("button", { name: "Document vault" }).click();
  const file = page.locator("input[type=file]");
  await file.setInputFiles("../demo/ISO.pdf");
  await page.getByLabel("Expiry").fill("2028-01-01");
  await page.getByText("Save correction").click();
  await expect(page.getByText(/User reviewed/)).toBeVisible();
  await file.setInputFiles("../demo/ISO.pdf");
  await expect(
    page.getByRole("alert").filter({ hasText: "already exists" }),
  ).toBeVisible();
  await audit(page);
  await page.getByRole("button", { name: "Dismiss message" }).click();
  await page.getByText("Sign out").click();
  await expect(page).toHaveURL("/");
  await page.getByText("Sign in", { exact: true }).click();
  await fill();
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByRole("button", { name: "Document vault" }).click();
  await expect(page.getByLabel("Expiry")).toHaveValue("2028-01-01");
  expect(errors).toEqual([]);
});

test("responsive review across workspace, vault, reports and settings", async ({
  page,
}) => {
  await page.goto("/workspace?demo");
  await page.getByRole("heading", { name: "Dashboard" }).waitFor();
  async function inspect(name: string) {
    await page.setViewportSize({ width: 1280, height: 860 });
    await audit(page);
    await capture(page, name);
    for (const width of [360, 768]) {
      await page.setViewportSize({ width, height: 860 });
      expect
        .soft(
          await page.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth,
          ),
          name + " " + width,
        )
        .toBe(true);
    }
  }
  await page.getByText("Settings", { exact: true }).click();
  await inspect("settings");
  await page.getByText("Tenders", { exact: true }).click();
  await inspect("projects");
  await page.getByText("Document vault", { exact: true }).click();
  await page.getByText("Open PDF").waitFor();
  await inspect("vault");
  await page.getByText("Dashboard", { exact: true }).first().click();
  await page
    .getByRole("button", {
      name: "Electrical maintenance contract",
      exact: true,
    })
    .click();
  await page.getByText("Manage files and analysis").click();
  await page.getByText(/Source files/).click();
  await page
    .getByRole("button", { name: /Electrical-AMC-v1.pdf · 2 pages/ })
    .click();
  await expect(
    page.locator("iframe[title='Electrical-AMC-v1.pdf']"),
  ).toBeVisible();
  await page.getByText("Manage files and analysis").click();
  await page.getByText("Amendments", { exact: true }).click();
  await inspect("amendments");
  await page.getByText("Report", { exact: true }).click();
  await inspect("report");
  await page.getByLabel("Status").selectOption("Missing");
  await expect(page.locator("article")).toHaveCount(1);
  await page.emulateMedia({ media: "print" });
  const pdf = await page.pdf({ format: "A4" });
  expect(pdf.length).toBeGreaterThan(5000);
});

test("fixed AI demo separates rules, disabled service and read-only users", async ({
  page,
}) => {
  await page.goto("/workspace?demo");
  await page.getByRole("button", { name: "Live AI Demo" }).click();
  await expect(page.getByText(/Deterministic rules/)).toBeVisible();
  await expect(page.locator("input, textarea")).toHaveCount(0);
  await page.setViewportSize({ width: 360, height: 800 });
  await audit(page);
  await capture(page, "demo-rules");
  // No real inference in automated browser tests.
  await page.route("**/demo/turnover", async (route) => {
    expect(route.request().postData()).toBeNull();
    await route.fulfill({
      status: 503,
      json: { detail: "Live demo unavailable." },
    });
  });
  await page.getByRole("button", { name: "Run Gemini demo" }).click();
  await expect(
    page.getByRole("alert").filter({ hasText: "Live demo unavailable" }),
  ).toBeVisible();
  await expect(page.getByText("Live Gemini result")).toHaveCount(0);
  await page.evaluate(() => sessionStorage.setItem("tt", "snapshot"));
  await page.reload();
  await page.getByRole("button", { name: "Live AI Demo" }).click();
  await expect(
    page.getByRole("link", { name: "Sign in to run Gemini" }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Run Gemini demo" }),
  ).toHaveCount(0);

  await page
    .getByRole("button", { name: "View recorded Gemini result" })
    .click();
  await expect(
    page.getByRole("heading", { name: "Cached Gemini result" }),
  ).toBeVisible();
  await expect(page.getByText(/Cosine similarity/)).toHaveCount(2);
  await capture(page, "demo-mobile");
  await page.setViewportSize({ width: 1280, height: 900 });
  await capture(page, "demo-cached");
  await audit(page);
});
