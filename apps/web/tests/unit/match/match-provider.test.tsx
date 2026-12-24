import { act, renderHook, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";
import { MatchProvider, useMatch } from "@/components/match/match-provider";
import * as client from "@/lib/api/client";
import type { MatchReport } from "@/lib/api/types";
import { analystReport } from "@/tests/unit/reports";

vi.mock("@/lib/api/client", async (original) => ({
  ...(await original<typeof client>()),
  createMatch: vi.fn(),
  correctExperience: vi.fn(),
  deleteMatch: vi.fn(),
  matchStep: vi.fn(),
}));

const createMatch = vi.mocked(client.createMatch);
const correctExperience = vi.mocked(client.correctExperience);
const deleteMatch = vi.mocked(client.deleteMatch);
const matchStep = vi.mocked(client.matchStep);

beforeEach(() => {
  vi.resetAllMocks();
  deleteMatch.mockResolvedValue();
});

function report(sessionId: string): MatchReport {
  return { ...analystReport, sessionId };
}

function open() {
  const { result } = renderHook(useMatch, { wrapper: MatchProvider });
  act(() => {
    result.current.setCv({ mode: "text", text: "Python" });
    result.current.setPosting({ text: "Data Analyst\nSQL" });
  });
  return result;
}

test("nothing is sent while the CV or the job post is missing", () => {
  const { result } = renderHook(useMatch, { wrapper: MatchProvider });
  act(() => expect(result.current.start()).toBe(false));
  expect(createMatch).not.toHaveBeenCalled();
});

test("a finished match replaces and deletes the previous session", async () => {
  const match = open();
  createMatch.mockResolvedValueOnce(report("first"));
  await act(async () => void match.current.start());
  expect(match.current).toMatchObject({
    status: "done",
    label: "Data Analyst",
  });
  expect(deleteMatch).not.toHaveBeenCalled();

  createMatch.mockResolvedValueOnce(report("second"));
  await act(async () => void match.current.start());
  expect(match.current.report?.sessionId).toBe("second");
  expect(deleteMatch).toHaveBeenCalledExactlyOnceWith("first");
});

test("a report that arrives after cancel is deleted, not shown", async () => {
  const match = open();
  let finish: (value: MatchReport) => void = () => undefined;
  createMatch.mockReturnValueOnce(
    new Promise((resolve) => {
      finish = resolve;
    }),
  );
  act(() => void match.current.start());
  expect(match.current.status).toBe("running");
  act(() => match.current.cancel());
  await act(async () => finish(report("late")));
  expect(match.current.report).toBeNull();
  expect(match.current.status).toBe("idle");
  expect(deleteMatch).toHaveBeenCalledExactlyOnceWith("late");
});

test("the running step follows the server", async () => {
  vi.useFakeTimers();
  try {
    const match = open();
    createMatch.mockReturnValueOnce(new Promise(() => undefined));
    matchStep.mockResolvedValue("matching");
    act(() => void match.current.start());
    expect(match.current.step).toBeNull();
    await act(() => vi.advanceTimersByTimeAsync(500));
    expect(match.current.step).toBe("matching");
    expect(matchStep).toHaveBeenCalledWith(createMatch.mock.calls[0][2]);
    act(() => match.current.cancel());
    matchStep.mockClear();
    await act(() => vi.advanceTimersByTimeAsync(2000));
    expect(matchStep).not.toHaveBeenCalled();
  } finally {
    vi.useRealTimers();
  }
});

test("a failed match keeps the input and explains the problem", async () => {
  const match = open();
  createMatch.mockRejectedValueOnce(new client.ApiError(415));
  await act(async () => void match.current.start());
  expect(match.current.status).toBe("failed");
  expect(match.current.problem?.title).toBe("A file could not be opened");
  expect(match.current.cv.text).toBe("Python");
});

test("a correction keeps the old chance", async () => {
  const match = open();
  createMatch.mockResolvedValueOnce(report("one"));
  await act(async () => void match.current.start());
  correctExperience.mockResolvedValueOnce({
    ...report("one"),
    probability: {
      pass: 0.04,
      skillsMet: { all: 0, most: 0, some: 0, few: 1 },
      expMatch: 0,
    },
  });
  await act(() => match.current.correct(false));
  expect(correctExperience).toHaveBeenCalledWith("one", false);
  expect(match.current.previous).toEqual({ pass: 0.08 });
  expect(match.current.report?.probability.pass).toBe(0.04);
});

test("another job keeps the CV and clears the job post", async () => {
  const match = open();
  act(() => match.current.tryAnotherJob());
  expect(match.current.cv.text).toBe("Python");
  expect(match.current.posting.text).toBe("");
});

test.each([
  ["deleted", undefined, /your CV has been deleted/i],
  ["already gone", new client.ApiError(404), /your CV has been deleted/i],
  ["unreachable", new client.ApiError(null), /the server did not answer/i],
])(
  "ending the session clears everything when the server is %s",
  async (_, failure, toast) => {
    const match = open();
    createMatch.mockResolvedValueOnce(report("one"));
    await act(async () => void match.current.start());
    if (failure) deleteMatch.mockRejectedValueOnce(failure);
    await act(() => match.current.endSession());
    expect(deleteMatch).toHaveBeenCalledWith("one");
    expect(match.current).toMatchObject({ report: null, status: "idle" });
    expect(match.current.cv.text).toBe("");
    expect(match.current.posting.text).toBe("");
    await waitFor(() =>
      expect(screen.getByRole("status").textContent).toMatch(toast),
    );
  },
);
