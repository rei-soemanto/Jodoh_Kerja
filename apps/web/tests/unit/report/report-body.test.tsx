import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test, vi } from "vitest";
import { ReportBody } from "@/components/report/report-body";
import type { MatchReport, ReportWarning } from "@/lib/api/types";
import { STATUS_WORDS } from "@/lib/report/summary";
import {
  analystReport,
  backendReport,
  dockerReport,
  reportWith,
  skill,
} from "@/tests/unit/reports";

const GUIDE =
  "This estimate is a practice guide, not a prediction of the company’s decision.";
const NO_STEPS = {
  ...analystReport.learningSuggestions,
  steps: [],
  totalHours: 0,
};

function show(report: MatchReport, previousPass?: number) {
  const onCorrect = vi.fn(async () => undefined);
  render(
    <ReportBody
      report={report}
      previousPass={previousPass}
      saving={false}
      onCorrect={onCorrect}
    />,
  );
  return onCorrect;
}

function rowOf(name: string): HTMLElement {
  const button = screen.getByRole("button", { name: `Reason for ${name}` });
  return button.closest("li") as HTMLElement;
}

test.each(Object.entries(STATUS_WORDS))(
  "a %s skill shows its icon, its word and its rule trace",
  (status, word) => {
    const result = skill("sql", status as keyof typeof STATUS_WORDS);
    show(reportWith({ skills: [result] }));
    const row = rowOf("SQL");
    const badge = within(row).getByText(word).closest(".badge");
    expect(badge?.querySelector("svg")).not.toBeNull();
    expect(row.textContent).toContain(result.explanation);
    expect(row.textContent).toContain(result.trace[0].step);
    expect(row.textContent).toContain("R2");
  },
);

test.each([
  ["analyst", analystReport, "Not qualified yet"],
  ["backend", backendReport, "Qualified"],
  ["docker", dockerReport, "Not certain yet"],
])(
  "the %s sample shows its verdict and the guide note",
  (_, report, verdict) => {
    show(report);
    const banner = screen.getByRole("region", { name: "Verdict" });
    expect(within(banner).getByText(verdict)).toBeDefined();
    expect(screen.getByText(GUIDE)).toBeDefined();
  },
);

test("only the first open skill starts with its reason visible", async () => {
  show(analystReport);
  const sql = screen.getByRole("button", { name: "Reason for SQL" });
  const pandas = screen.getByRole("button", { name: "Reason for pandas" });
  expect(sql.getAttribute("aria-expanded")).toBe("true");
  expect(pandas.getAttribute("aria-expanded")).toBe("false");
  await userEvent.click(pandas);
  expect(pandas.getAttribute("aria-expanded")).toBe("true");
});

test.each<ReportWarning["code"]>([
  "scanned_pdf",
  "few_skills_found",
  "low_ocr_confidence",
  "unknown_requirement",
  "experience_unclear",
  "path_not_optimal",
])("the %s warning is shown", (code) => {
  show(
    reportWith({
      skills: [skill("sql", "missing"), skill("figma", "unknown")],
      warnings: [{ code, message: `Message for ${code}.` }],
    }),
  );
  expect(screen.getByText(`Message for ${code}.`)).toBeDefined();
});

test("an unknown requirement is never listed as missing", () => {
  show(
    reportWith({
      verdict: "undetermined",
      skills: [skill("python", "matched"), skill("figma", "unknown")],
      learningSuggestions: NO_STEPS,
    }),
  );
  expect(screen.queryByText("Missing")).toBeNull();
  expect(
    screen.getByRole("heading", { name: "Unknown, 1 skill" }),
  ).toBeDefined();
  expect(screen.getByText(/not in the Jodoh Kerja skill list/)).toBeDefined();
});

test("several unknown requirements are listed one by one", () => {
  const errors = vi.spyOn(console, "error");
  show(
    reportWith({
      skills: ["Figma", "SAP"].map((name) =>
        skill("unknown", "unknown", { name }),
      ),
    }),
  );
  expect(rowOf("Figma")).toBeDefined();
  expect(rowOf("SAP")).toBeDefined();
  expect(errors).not.toHaveBeenCalled();
  errors.mockRestore();
});

test("text that names no skill is listed apart and not counted", () => {
  show(
    reportWith({
      skills: [skill("python", "matched")],
      otherPhrases: ["kebutuhan", "Bachelor's degree"],
    }),
  );
  const summary = screen.getByText(/Other text we read, 2 phrases/);
  expect(summary.closest("details")?.open).toBe(false);
  expect(screen.getByText("kebutuhan, Bachelor's degree")).toBeDefined();
  expect(screen.queryByText("Unknown")).toBeNull();
});

test("no list is shown when every phrase names a skill", () => {
  show(backendReport);
  expect(screen.queryByText(/Other text we read/)).toBeNull();
});

test("the chance shows every level it came from", () => {
  show(dockerReport);
  for (const [label, value] of [
    ["All required skills met", "0.58"],
    ["Most met, two thirds or more", "0.4"],
    ["Some met, one third or more", "0.03"],
    ["Few or none met", "Below 0.01"],
  ]) {
    expect(screen.getByText(label).nextSibling?.textContent).toBe(value);
  }
});

test("a post without required skills never reads as qualified", () => {
  show(
    reportWith({
      verdict: "qualified",
      skills: [],
      learningSuggestions: NO_STEPS,
    }),
  );
  expect(screen.queryByText("Qualified")).toBeNull();
  expect(screen.getByText("No required skills found")).toBeDefined();
  expect(screen.queryByText(GUIDE)).toBeNull();
});

test("a skill the job only prefers has its own group", () => {
  show(
    reportWith({
      skills: [
        skill("python", "matched"),
        skill("docker", "missing", { mustHave: false }),
      ],
    }),
  );
  expect(
    screen.getByRole("heading", { name: "Nice to have, 1 skill" }),
  ).toBeDefined();
  expect(
    within(screen.getByRole("region", { name: "Verdict" })).queryByText(
      /1 of 2/,
    ),
  ).toBeNull();
});

test("the experience answer is sent and the old chance is struck through", async () => {
  const onCorrect = show(dockerReport, 0.1);
  await userEvent.click(
    screen.getByRole("button", { name: "Edit experience" }),
  );
  await userEvent.click(screen.getByRole("button", { name: "Not yet" }));
  expect(onCorrect).toHaveBeenCalledWith(false);
  expect(screen.getByText("10%").tagName).toBe("S");
  expect(screen.getByRole("status").textContent).toContain("it was 10%");
});

test("unclear experience asks straight away", () => {
  show(
    reportWith({
      experience: {
        match: null,
        source: "unknown",
        requiredYears: 2,
        foundYears: null,
      },
    }),
  );
  expect(screen.getByRole("button", { name: "Yes" })).toBeDefined();
  expect(screen.getByText(/at least 2 years/)).toBeDefined();
});

test("a long list of steps is stacked", () => {
  const step = analystReport.learningSuggestions.steps[0];
  const steps = [1, 2, 3, 4, 5].map((number) => ({
    ...step,
    skillId: `step-${number}`,
    name: `Step skill ${number}`,
  }));
  show(
    reportWith({
      learningSuggestions: { ...analystReport.learningSuggestions, steps },
    }),
  );
  const path = screen.getByRole("list", { name: "Learning suggestions" });
  expect(path.className).toContain("path--long");
  expect(within(path).getAllByRole("listitem")).toHaveLength(5);
});
