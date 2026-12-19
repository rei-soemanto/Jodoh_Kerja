import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import HomePage from "@/app/page";

test("the home page leads to the upload page", () => {
  render(<HomePage />);
  expect(
    screen.getByRole("heading", { level: 1, name: /know why you fit/i }),
  ).toBeDefined();
  const starts = screen.getAllByRole("link", { name: "Start matching" });
  expect(starts.every((link) => link.getAttribute("href") === "/upload")).toBe(
    true,
  );
});

test("the home page shows the sample result with its numbers", () => {
  render(<HomePage />);
  expect(screen.getByText("1 of 4 required skills matched")).toBeDefined();
  expect(screen.getByText("24 hours")).toBeDefined();
  expect(screen.getByText("10%")).toBeDefined();
});
