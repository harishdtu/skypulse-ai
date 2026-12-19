import { test, expect } from "@playwright/test";
test.beforeEach(async ({ page }) => {
  await page.goto("./");
  await expect(
    page.getByRole("heading", { name: "Agent playground." }),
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

test("compact desktop and intact wordmark", async ({ page }) => {
 await page.setViewportSize({width:1366,height:768});
 const brand=page.locator(".brand-word");
 const header=await page.locator("header").boundingBox();
 const word=await brand.boundingBox();
 const desktop=await page.locator(".desktop").boundingBox();
 expect(word!.y+word!.height).toBeLessThanOrEqual(header!.y+header!.height);
 expect(desktop!.y).toBeLessThan(450);
 expect(await brand.evaluate(e=>getComputedStyle(e).backgroundImage)).toBe("none");
 await page.setViewportSize({width:390,height:844});
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});
