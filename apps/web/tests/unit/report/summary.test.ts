import { expect, test } from "vitest";
import {
  hours,
  postingLabel,
  probabilityWord,
  skillSource,
  stepNote,
  tableRow,
  verdictText,
  years,
} from "@/lib/report/summary";
import {
  analystReport,
  dockerReport,
  reportWith,
  skill,
} from "@/tests/unit/reports";

test("amounts are rounded and use the right word", () => {
  expect(hours(1)).toBe("1 hour");
  expect(hours(24)).toBe("24 hours");
  expect(years(1.46)).toBe("1.5 years");
  expect(years(null)).toBe("Not mentioned");
});

test("the verdict text counts every required skill", () => {
  expect(verdictText(analystReport)).toBe(
    "1 of 4 required skills matched, 3 missing. The learning suggestions take 24 hours.",
  );
  expect(verdictText(dockerReport)).toContain("Check Docker in the list below");
});

test("an unknown skill sends the user to the company", () => {
  const report = reportWith({
    verdict: "undetermined",
    skills: [skill("python", "matched"), skill("figma", "unknown")],
  });
  expect(verdictText(report)).toBe(
    "1 of 2 required skills matched, 1 unknown. Ask the company about the unknown ones.",
  );
});

test("an uncertain skill says where the doubt comes from", () => {
  const inCv = skill("docker", "uncertain", { confidence: 0.42 });
  const inImage = skill("docker", "uncertain", { requirementConfidence: 0.31 });
  expect(skillSource(inCv)).toBe("Read in your CV with 42% confidence");
  expect(skillSource(inImage)).toBe(
    "Read in the job image with 31% confidence",
  );
});

test("the table row is shown only when both inputs are certain", () => {
  expect(probabilityWord(1)).toBe("Yes, 1");
  expect(probabilityWord(0.5)).toBe("0.5");
  expect(probabilityWord(0.0001)).toBe("Below 0.01");
  expect(probabilityWord(0.9999)).toBe("Above 0.99");
  const few = { all: 0, most: 0, some: 0, few: 1 };
  const mixed = { all: 0.4, most: 0.6, some: 0, few: 0 };
  expect(tableRow({ pass: 0.08, skillsMet: few, expMatch: 1 })).toBe(
    "P = 0.08",
  );
  expect(tableRow({ pass: 0.67, skillsMet: mixed, expMatch: 1 })).toBeNull();
  expect(tableRow({ pass: 0.06, skillsMet: few, expMatch: 0.5 })).toBeNull();
});

test("a skill matched by name says so", () => {
  const named = skill("unknown", "matched", { name: "Grafana" });
  expect(skillSource(named)).toBe("Matched by name in your CV");
  expect(skillSource(skill("python", "matched"))).toBe("In your CV");
});

test("a step says what it covers", () => {
  const [step] = analystReport.learningSuggestions.steps;
  const names = new Map([["sql", "SQL"]]);
  const django = { ...step, skillId: "django", name: "Django" };
  expect(stepNote(step, 0, names)).toBe("Step 1");
  expect(stepNote(django, 1, names)).toBe("Step 2, covers SQL");
  expect(stepNote({ ...step, covers: [] }, 0, names)).toBe(
    "Step 1, needed first",
  );
  expect(stepNote({ ...step, uncertain: true }, 0, names)).toBe(
    "Not certain, skip it if you know it",
  );
});

test("the posting label is its first line or its file name", () => {
  expect(postingLabel("\n  Junior Data Analyst \nPT Contoh")).toBe(
    "Junior Data Analyst",
  );
  expect(postingLabel(new File([], "flyer.png"))).toBe("flyer.png");
  expect(postingLabel("a".repeat(200))).toHaveLength(80);
});
