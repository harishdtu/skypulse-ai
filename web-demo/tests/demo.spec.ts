import { test, expect } from "@playwright/test";
test.beforeEach(async ({ page }) => {
  await page.goto("./");
  await expect(
    page.getByRole("heading", { name: /Agent playground/i }),
  ).toBeVisible();
  await expect(page.getByText(/Web Speech/).first()).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Hold to talk" }),
  ).toBeEnabled();
});
test("commands operate the real sandbox elements", async ({ page }) => {
  const input = page.getByRole("textbox", { name: "Command" });
  async function run(text: string) {
    await input.fill(text);
    await input.press("Enter");
  }
  await run("Click the green button");
  await expect(page.getByTestId("last")).toHaveText("Green");
  await run("Click the blue button");
  await expect(page.getByTestId("last")).toHaveText("Blue");
  const list = page.getByRole("region", { name: "Scrollable task list" });
  await run("Scroll down");
  await expect.poll(() => list.evaluate((e) => e.scrollTop)).toBeGreaterThan(0);
  await run("Scroll up");
  await expect.poll(() => list.evaluate((e) => e.scrollTop)).toBe(0);
  await run("Click next and type hello");
  await expect(page.getByText("Page 02")).toBeVisible();
  await expect(page.getByRole("textbox", { name: "Text editor" })).toHaveValue(
    "hello",
  );
  await run("Click the button");
  await expect(page.getByText(/Which button/)).toBeVisible();
  await run("Stop");
  await expect(input).toBeDisabled();
});
test("replacement, stale layout and emergency stop", async ({ page }) => {
  const click = async (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  await click("Interrupt");
  await click("Start Blue");
  await click("Replace with Green");
  await expect(page.getByTestId("last")).toHaveText("Green");
  await expect(page.getByText("Cancelled revision 1")).toBeVisible();
  await click("Stale layout");
  await click("Plan click");
  await click("Swap now");
  await expect(page.getByText(/Layout changed/)).toBeVisible({ timeout: 7500 });
  await expect(page.getByTestId("last")).toHaveText("Green");
  await click("Stop");
  await click("Start action");
  await page.keyboard.press("Escape");
  await expect(page.getByText("Stopped", { exact: true })).toBeVisible();
  await click("Resume");
  await expect(page.getByText("Page 01")).toBeVisible();
});
test("unsupported speech still permits typed action on mobile", async ({
  page,
}) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, "webkitSpeechRecognition", {
      value: undefined,
    });
    Object.defineProperty(window, "SpeechRecognition", { value: undefined });
  });
  await page.setViewportSize({ width: 375, height: 812 });
  await page.reload();
  await expect(page.getByText(/Web Speech unavailable/)).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Hold to talk" }),
  ).toBeDisabled();
  await page.getByRole("button", { name: "Try example" }).click();
  await expect(page.getByTestId("last")).toHaveText("Green");
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(375);
});
test("denied recognition shows actionable feedback and no click", async ({
  page,
}) => {
  await page.addInitScript(() => {
    class Denied {
      onerror!: (arg: { error: string }) => void;
      start() {
        this.onerror({ error: "not-allowed" });
      }
      abort() {}
    }
    for (const key of ["SpeechRecognition", "webkitSpeechRecognition"])
      Object.defineProperty(window, key, { value: Denied });
  });
  await page.reload();
  await page.getByRole("button", { name: "Hold to talk" }).click();
  await expect(page.getByText(/service blocked/)).toBeVisible();
  await expect(page.getByTestId("last")).toHaveText("None yet");
});

test("visual check and sandbox keyboard entry", async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 1366, height: 940 });
  await page.screenshot({ path: testInfo.outputPath("desktop.png") });
  const command = page.getByRole("textbox", { name: "Command" });
  await command.fill("Type hello");
  await command.press("Enter");
  await expect(page.getByRole("textbox", { name: "Text editor" })).toHaveValue(
    "hello",
  );
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: testInfo.outputPath("mobile.png") });
  await page.getByRole("button", { name: "Swap layout" }).click();
  await command.fill("Click the leftmost button");
  await command.press("Enter");
  await expect(page.getByText("Page 02")).toBeVisible();
});

test("browser denies microphone permission without granting access", async ({
  page,
  context,
}) => {
  await context.grantPermissions([], { origin: new URL(page.url()).origin });
  expect(
    await page.evaluate(
      async () =>
        (
          await navigator.permissions.query({
            name: "microphone" as PermissionName,
          })
        ).state,
    ),
  ).toBe("denied");
  const mic = page.getByRole("button", { name: "Hold to talk" });
  await mic.hover();
  await page.mouse.down();
  try {
    await expect(page.getByText(/service blocked/)).toBeVisible({
      timeout: 8000,
    });
  } finally {
    await page.mouse.up();
  }
  await expect(page.getByTestId("last")).toHaveText("None yet");
});

 test("brand marks, favicon and navigation render correctly", async ({ page }) => {
  const brand = page.locator("nav .brand");
  await expect(brand.locator(".brand-name")).toHaveText("SkyPulse AI");
  await expect(brand.locator("svg")).toBeVisible();
  const ids = await page.locator(".pulse-mark linearGradient").evaluateAll(nodes => nodes.map(n => n.id));
  expect(ids.length).toBeGreaterThanOrEqual(3);
  expect(new Set(ids).size).toBe(ids.length);
  const href = await page.locator('link[rel="icon"]').first().getAttribute("href");
  expect(href).toBeTruthy();
  const response = await page.request.get(new URL(href!, page.url()).href);
  expect(response.ok()).toBeTruthy();
  await expect(page.getByRole("link", {name:"GitHub repository"})).toHaveAttribute("href", "https://github.com/harishdtu/skypulse-ai");
  for (const width of [375, 768, 1366]) {
    await page.setViewportSize({width, height: 900});
    await expect(brand).toBeVisible();
    const geometry = await brand.evaluate(el => {
      const word = el.querySelector(".brand-name")!;
      const ai = word.querySelector("b")!;
      const a = word.getBoundingClientRect();
      const b = ai.getBoundingClientRect();
      const nav = el.closest("nav")!.getBoundingClientRect();
      return { singleLine: Math.abs(a.top - b.top) < 5, contained: a.top >= nav.top && a.bottom <= nav.bottom, background: getComputedStyle(word).backgroundColor };
    });
    expect(geometry.singleLine).toBeTruthy();
    expect(geometry.contained).toBeTruthy();
    expect(geometry.background).toBe("rgba(0, 0, 0, 0)");
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  }
});

test("published Gemini evidence stays separate from human mock timings", async ({ page }) => {
  const live = page.locator(".evidence").filter({ hasText: "Live Gemini" });
  await expect(live).toContainText("2827.611 ms");
  await expect(live).toContainText("voice-to-Gemini");
  await expect(live).not.toContainText("203.411 ms");
  await expect(page.locator(".evidence").filter({ hasText: "local Vosk" })).toContainText("203.411 ms");
});
