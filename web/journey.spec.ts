import { execFileSync } from "node:child_process";
import { test, expect, type Page } from "@playwright/test";
import { AxeBuilder } from "@axe-core/playwright";
import { readFileSync } from "node:fs";
const password = readFileSync("../.env", "utf8").match(
  /^DEMO_PASSWORD=(.+)$/m,
)![1];
async function login(page: Page, user: string) {
  await page.goto("/");
  await page.getByText("University sign in").click();
  await page.locator("#username").fill(user);
  await page.locator("#password").fill(password);
  await page.locator("#kc-login").click();
  await expect(page.getByRole("navigation")).toBeVisible({ timeout: 12000 });
}
async function accessible(page: Page) {
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(
    results.violations.map((v) => [v.id, v.nodes.map((n) => n.target)]),
  ).toEqual([]);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
}
test("mobile intake through approval, work, reply, resolution and audit", async ({
  page,
  browserName,
}) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  const title = "Lecture hall " + browserName + " " + Date.now();
  const ticket = () => page.getByText(title, { exact: true }).first().click();
  async function change(user: string) {
    await button("Sign out").click();
    await page.getByText("University sign in").waitFor();
    await login(page, user);
  }
  await page.setViewportSize({ width: 360, height: 800 });
  await login(page, "student");
  await button("New ticket").click();
  await accessible(page);
  await page.getByLabel("Category").selectOption({ label: "Network" });
  await page.getByLabel("Title").fill(title);
  await page.getByLabel("Description").fill("All laptops lost Wi-Fi");
  await page.getByLabel("Impact").selectOption("High");
  await page.getByRole("checkbox").check();
  await button("Submit ticket").click();
  await expect(page.getByRole("heading", { name: title })).toBeVisible();
  await accessible(page);
  await page.setViewportSize({ width: 1280, height: 900 });
  await change("approver");
  await ticket();
  await button("Approve").click();
  await expect(page.getByText("Change approval · approved")).toBeVisible();
  await change("tech-1");
  await ticket();
  await button("Assign").click();
  await button("Start work").click();
  await expect(page.getByText(/HD-\d+ · In progress/)).toBeVisible();
  await page.getByLabel("Reply").fill("Checking the access point.");
  await button("Post reply").click();
  await expect(page.getByText("Checking the access point.")).toBeVisible();
  await page.getByLabel("Reply").fill("Internal diagnostic");
  await page.getByLabel("Internal note").check();
  await button("Post reply").click();
  await expect(page.getByText("Internal diagnostic")).toBeVisible();
  await button("Wait for requester").click();
  await expect(page.getByText(/HD-\d+ · Waiting/)).toBeVisible();
  await change("student");
  await ticket();
  await expect(page.getByText("Internal diagnostic")).toHaveCount(0);
  await page.getByLabel("Reply").fill("Hall 2");
  await button("Post reply").click();
  await expect(page.getByText("Hall 2")).toBeVisible();
  await change("tech-1");
  await ticket();
  await page.getByLabel("Public resolution code").fill("WIFI-RESET");
  await button("Resolve").click();
  await expect(page.getByText(/HD-\d+ · Resolved/)).toBeVisible();
  await change("student");
  await ticket();
  await button("Reopen ticket").click();
  await expect(page.getByText("Resolution · 2")).toBeVisible();
  await change("lead-1");
  await ticket();
  await page.getByText("Change priority").click();
  await page.getByLabel("Urgency").selectOption("High");
  await button("Apply priority").click();
  await expect(page.getByText("P1", { exact: true })).toBeVisible();
  await change("manager");
  await expect(page.getByText(/HD-\d+ · resolve$/).first()).toBeVisible();
  await accessible(page);
});

test("publish and search an article, then rate an auto-closed ticket", async ({
  page,
}) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  const title = "Reset network " + Date.now();
  await login(page, "tech-1");
  await button("Knowledge base").click();
  await page.getByText("New article").click();
  await page.getByLabel("Title", { exact: true }).fill(title);
  await page
    .getByLabel("Article", { exact: true })
    .fill("Forget the saved network and reconnect.");
  await button("Publish").click();
  await expect(page.getByText(title)).toBeVisible();
  await button("Sign out").click();
  await page.getByText("University sign in").waitFor();
  execFileSync(
    "docker",
    ["compose", "exec", "-T", "api", "python", "manage.py", "drill"],
    { cwd: "..", timeout: 75000 },
  );
  await login(page, "student");
  await button("Knowledge base").click();
  await page.getByLabel("Search articles").fill(title);
  await button("Search").click();
  await page.getByText(title).click();
  await expect(
    page.getByText("Forget the saved network and reconnect."),
  ).toBeVisible();
  await button("Inbox").click();
  await page
    .getByText(/Satisfaction survey/)
    .first()
    .click();
  await page.getByLabel("How satisfied were you?").selectOption("4");
  await button("Send rating").click();
  await expect(page.getByText("Your rating · 4/5")).toBeVisible();
});
