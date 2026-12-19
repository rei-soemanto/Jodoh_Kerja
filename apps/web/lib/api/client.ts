import type { MatchReport, MatchStep } from "@/lib/api/types";
import { maxUploadMegabytes } from "@/lib/settings";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type MatchSource = File | string;

export interface Problem {
  title: string;
  advice: string;
}

export class ApiError extends Error {
  constructor(readonly status: number | null) {
    super(`The API answered ${status ?? "nothing"}`);
    this.name = "ApiError";
  }
}

async function call(path: string, init: RequestInit): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, init);
  } catch {
    throw new ApiError(null);
  }
  if (!response.ok) throw new ApiError(response.status);
  return response;
}

export function newProgressKey(): string {
  return [...crypto.getRandomValues(new Uint8Array(16))]
    .map((byte) => byte.toString(16).padStart(2, "0"))
    .join("");
}

export async function createMatch(
  cv: MatchSource,
  posting: MatchSource,
  progressKey: string,
): Promise<MatchReport> {
  const body = new FormData();
  body.append(typeof cv === "string" ? "cvText" : "cv", cv);
  body.append(
    typeof posting === "string" ? "postingText" : "postingImage",
    posting,
  );
  body.append("progressKey", progressKey);
  const response = await call("/match", { method: "POST", body });
  return response.json();
}

export async function matchStep(progressKey: string): Promise<MatchStep | null> {
  const response = await call(`/match/progress/${progressKey}`, {});
  const { step } = await response.json();
  return step;
}

export async function correctExperience(
  sessionId: string,
  match: boolean,
): Promise<MatchReport> {
  const response = await call(
    `/match/${encodeURIComponent(sessionId)}/experience`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ match }),
    },
  );
  return response.json();
}

export async function deleteMatch(sessionId: string): Promise<void> {
  await call(`/match/${encodeURIComponent(sessionId)}`, { method: "DELETE" });
}

export function problemFrom(error: unknown): Problem {
  const status = error instanceof ApiError ? error.status : undefined;
  switch (status) {
    case null:
      return {
        title: "The matching service cannot be reached",
        advice: "Check your connection, then try again in a moment.",
      };
    case 404:
      return {
        title: "This session has ended",
        advice: "Your CV has been deleted. Start a new match to continue.",
      };
    case 413:
      return {
        title: "The file is too large",
        advice: `Choose a file of at most ${maxUploadMegabytes} MB, or paste the text.`,
      };
    case 415:
      return {
        title: "A file could not be opened",
        advice:
          "Use a PDF for your CV and a PNG or JPEG for the job post, or paste the text.",
      };
    case 422:
      return {
        title: "Something is missing",
        advice: "Add one CV and one job post, then try again.",
      };
    default:
      return {
        title: "The match could not be finished",
        advice: "Try again, or paste the text instead of uploading a file.",
      };
  }
}
