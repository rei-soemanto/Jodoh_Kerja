import sample from "@shared/fixtures/reports/junior-data-analyst.json";
import type { MatchReport } from "@/lib/api/types";

export const sampleReport = sample as MatchReport;
export const sampleJob = {
  title: "Junior Data Analyst",
  company: "PT Contoh Analitika, Surabaya",
};
export const sampleExtraSkills = ["Microsoft Excel"];
