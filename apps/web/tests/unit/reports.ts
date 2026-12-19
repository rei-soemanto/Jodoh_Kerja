import backend from "@shared/fixtures/reports/backend-developer.json";
import docker from "@shared/fixtures/reports/junior-backend-docker.json";
import analyst from "@shared/fixtures/reports/junior-data-analyst.json";
import type { MatchReport, SkillResult, SkillStatus } from "@/lib/api/types";

export const backendReport = backend as MatchReport;
export const dockerReport = docker as MatchReport;
export const analystReport = analyst as MatchReport;

export function skill(
  id: string,
  status: SkillStatus,
  change: Partial<SkillResult> = {},
): SkillResult {
  return {
    id,
    name: id.toUpperCase(),
    status,
    source: status === "matched" ? "cv" : "posting",
    mustHave: true,
    confidence: status === "matched" ? 0.95 : 0,
    requirementConfidence: 1,
    explanation: `Reason for ${id}.`,
    trace: [{ step: `${status}(user, ${id})`, rule: "R2" }],
    ...change,
  };
}

export function reportWith(change: Partial<MatchReport>): MatchReport {
  return { ...analystReport, ...change };
}
