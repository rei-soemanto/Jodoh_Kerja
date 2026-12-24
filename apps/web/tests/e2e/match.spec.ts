import { readFileSync } from "node:fs";
import path from "node:path";
import { expect, type Page, test } from "@playwright/test";

const FIXTURES = path.resolve(__dirname, "../../../../shared/fixtures");
const report = JSON.parse(
  readFileSync(
    path.join(FIXTURES, "reports/junior-data-analyst.json"),
    "utf-8",
  ),
);
const posting = readFileSync(
  path.join(FIXTURES, "postings/junior-data-analyst.txt"),
  "utf-8",
);
const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "*",
  "Access-Control-Allow-Headers": "*",
};

async function serve(page: Page, status = 200) {
  const calls: string[] = [];
  await page.route("http://localhost:8000/**", async (route) => {
    const request = route.request();
    if (request.method() === "OPTIONS") {
      return route.fulfill({ status: 204, headers: CORS });
    }
    const { pathname } = new URL(request.url());
    if (pathname.startsWith("/match/progress/")) {
      return route.fulfill({ headers: CORS, json: { step: "matching" } });
    }
    calls.push(`${request.method()} ${pathname}`);
    if (request.method() === "DELETE") {
      return route.fulfill({ status: 204, headers: CORS });
    }
    const answer = pathname.endsWith("/experience")
      ? {
          ...report,
          experience: { ...report.experience, match: false, source: "user" },
          probability: {
            pass: 0.04,
            skillsMet: { all: 0, most: 0, some: 0, few: 1 },
            expMatch: 0,
          },
        }
      : report;
    return route.fulfill({ status, headers: CORS, json: answer });
  });
  return calls;
}

async function fill(page: Page) {
  await page.goto("/upload");
  const cv = page.getByRole("region", { name: "Your CV" });
  await cv.locator("input[type=file]").setInputFiles({
    name: "sample-cv.pdf",
    mimeType: "application/pdf",
    buffer: Buffer.from("%PDF-1.4 sample"),
  });
  await expect(cv.getByText("sample-cv.pdf")).toBeVisible();
  await page.getByLabel("Job post text").fill(posting);
}

test("a job seeker gets a report, corrects it and ends the session", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(message.text());
  });
  const calls = await serve(page);
  await fill(page);
  await page.getByRole("button", { name: "Match", exact: true }).click();

  await expect(page).toHaveURL(/\/report$/);
  await expect(page.getByText("Not qualified yet")).toBeVisible();
  await expect(page.getByText("not a prediction of the company")).toBeVisible();

  await page.getByRole("button", { name: "Reason for pandas" }).click();
  await expect(page.getByText(/pandas does not appear/)).toBeVisible();

  await page.getByRole("button", { name: "Edit experience" }).click();
  await page.getByRole("button", { name: "Not yet" }).click();
  await expect(page.locator(".meter__value")).toContainText("4%");
  await expect(page.locator(".meter__value s")).toContainText("8%");

  await page.getByRole("button", { name: "End session" }).click();
  await expect(page.getByText("Your CV has been deleted")).toBeVisible();
  await expect(page).toHaveURL(/\/$/);
  expect(calls).toEqual([
    "POST /match",
    `POST /match/${report.sessionId}/experience`,
    `DELETE /match/${report.sessionId}`,
  ]);

  await page.goto("/report");
  await expect(
    page.getByRole("heading", { name: "No report yet" }),
  ).toBeVisible();
  expect(errors).toEqual([]);
});

test("trying another job keeps the CV", async ({ page }) => {
  await serve(page);
  await fill(page);
  await page.getByRole("button", { name: "Match", exact: true }).click();
  await page.getByRole("button", { name: "Try another job" }).click();
  await expect(page).toHaveURL(/\/upload$/);
  await expect(page.getByText("sample-cv.pdf")).toBeVisible();
  await expect(page.getByLabel("Job post text")).toHaveValue("");
});

test("a refused file sends the job seeker back with their input", async ({
  page,
}) => {
  await serve(page, 415);
  await fill(page);
  await page.getByRole("button", { name: "Match", exact: true }).click();
  await expect(page.getByText("A file could not be opened")).toBeVisible();
  await expect(page).toHaveURL(/\/upload$/);
  await expect(page.getByText("sample-cv.pdf")).toBeVisible();
});

test("the form says what is missing", async ({ page }) => {
  await page.goto("/upload");
  await page.getByRole("button", { name: "Match", exact: true }).click();
  await expect(
    page.getByText("Add your CV and a job post first."),
  ).toBeVisible();
  await page
    .getByRole("region", { name: "Your CV" })
    .locator("input[type=file]")
    .setInputFiles({
      name: "cv.txt",
      mimeType: "text/plain",
      buffer: Buffer.from("text"),
    });
  await expect(page.getByText("This file is not a PDF.")).toBeVisible();
});

for (const { url, heading } of [
  { url: "/", heading: "Know why you fit, or not yet." },
  { url: "/how-it-works", heading: "How Jodoh Kerja decides" },
  { url: "/privacy", heading: "Your privacy" },
]) {
  test(`${url} fits the screen`, async ({ page }) => {
    await page.goto(url);
    await expect(
      page.getByRole("heading", { level: 1, name: heading }),
    ).toBeVisible();
    const overflow = await page.evaluate(
      () => document.body.scrollWidth - document.documentElement.clientWidth,
    );
    expect(overflow).toBeLessThanOrEqual(0);
  });
}
