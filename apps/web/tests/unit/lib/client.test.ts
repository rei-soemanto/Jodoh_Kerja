import { afterEach, expect, test, vi } from "vitest";
import {
  ApiError,
  correctExperience,
  createMatch,
  problemFrom,
} from "@/lib/api/client";
import { fileProblem, fileSize } from "@/lib/upload";
import { analystReport } from "@/tests/unit/reports";

afterEach(() => vi.unstubAllGlobals());

function answer(response: Response | Error) {
  const fetch = vi.fn<(url: string, init: RequestInit) => Promise<Response>>(async () => {
    if (response instanceof Error) throw response;
    return response;
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

test("files and text are sent in their own form fields", async () => {
  const fetch = answer(Response.json(analystReport));
  await createMatch(new File(["%PDF"], "cv.pdf"), "Python");
  const body = fetch.mock.calls[0][1].body as FormData;
  expect([...body.keys()]).toEqual(["cv", "postingText"]);

  const again = answer(Response.json(analystReport));
  await createMatch("Python", new File(["x"], "job.png"));
  const second = again.mock.calls[0][1].body as FormData;
  expect([...second.keys()]).toEqual(["cvText", "postingImage"]);
});

test("the experience answer goes to the session", async () => {
  const fetch = answer(Response.json(analystReport));
  await correctExperience("abc", true);
  const [url, init] = fetch.mock.calls[0];
  expect(url).toMatch(/\/match\/abc\/experience$/);
  expect(init.body).toBe('{"match":true}');
});

test("a failed call becomes a problem the user can act on", async () => {
  answer(new Response(null, { status: 413 }));
  const tooLarge = await createMatch("a", "b").catch(problemFrom);
  expect(tooLarge).toMatchObject({ title: "The file is too large" });
  answer(new TypeError("Failed to fetch"));
  const offline = await createMatch("a", "b").catch(problemFrom);
  expect(offline).toMatchObject({
    title: "The matching service cannot be reached",
  });
  expect(problemFrom(new ApiError(500)).title).toBe(
    "The match could not be finished",
  );
});

test("a wrong or oversized file is refused before it is sent", () => {
  const word = new File(["x"], "cv.docx", { type: "application/msword" });
  const pdf = new File(["x"], "cv.pdf", { type: "application/pdf" });
  const huge = new File([new Uint8Array(50 * 1024 * 1024)], "cv.pdf", {
    type: "application/pdf",
  });
  expect(fileProblem(word, "cv")).toContain("not a PDF");
  expect(fileProblem(pdf, "posting")).toContain("PNG or JPEG");
  expect(fileProblem(huge, "cv")).toContain("larger than");
  expect(fileProblem(pdf, "cv")).toBeNull();
  expect(fileSize(2048)).toBe("2 KB");
});
