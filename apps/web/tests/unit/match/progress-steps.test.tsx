import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import {
  ProgressSteps,
  STEP_COUNT,
  stepNumber,
} from "@/components/processing/progress-steps";

test("each step is done, running or waiting", () => {
  render(<ProgressSteps current={stepNumber("matching")} fromImage />);
  const states = screen
    .getAllByRole("listitem")
    .map((item) => item.querySelector(".state")?.textContent);
  expect(states).toEqual(["Done", "Done", "Running", "Waiting", "Waiting"]);
  expect(screen.getByText("Reading the job post image")).toBeDefined();
  expect(screen.getByRole("status").textContent).toBe(
    "Step 3 of 5, matching skills.",
  );
});

test("the first step runs until the server reports one", () => {
  expect(stepNumber(null)).toBe(0);
  expect(stepNumber("suggestions")).toBe(STEP_COUNT - 1);
});
