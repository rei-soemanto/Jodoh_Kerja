import type {
  LearningSuggestions,
  MatchReport,
  PathStep,
  Probability,
  SkillResult,
  SkillsMet,
  SkillStatus,
} from "@/lib/api/types";

export const STATUS_WORDS: Record<SkillStatus, string> = {
  matched: "Matched",
  missing: "Missing",
  uncertain: "Uncertain",
  unknown: "Unknown",
};

export const STATUS_ORDER: SkillStatus[] = [
  "missing",
  "uncertain",
  "matched",
  "unknown",
];

export const UNKNOWN_ID = "unknown";

export const SKILL_LEVELS: { key: keyof SkillsMet; label: string }[] = [
  { key: "all", label: "All required skills met" },
  { key: "most", label: "Most met, two thirds or more" },
  { key: "some", label: "Some met, one third or more" },
  { key: "few", label: "Few or none met" },
];

export type Verdict = "qualified" | "not_qualified" | "undetermined";
export type VerdictView = Verdict | "nothing_read";

export interface SkillGroup {
  key: SkillStatus | "preferred";
  title: string;
  skills: SkillResult[];
}

export function count(amount: number, word: string): string {
  return `${amount} ${word}${amount === 1 ? "" : "s"}`;
}

export function hours(amount: number): string {
  return count(Math.round(amount * 10) / 10, "hour");
}

export function years(amount: number | null): string {
  return amount === null
    ? "Not mentioned"
    : count(Math.round(amount * 10) / 10, "year");
}

export function percent(chance: number): string {
  return `${Math.round(chance * 100)}%`;
}

export function joined(words: string[]): string {
  if (words.length < 2) return words.join("");
  return `${words.slice(0, -1).join(", ")} and ${words[words.length - 1]}`;
}

export function skillGroups(skills: SkillResult[]): SkillGroup[] {
  const required: SkillGroup[] = STATUS_ORDER.map((status) => ({
    key: status,
    title: STATUS_WORDS[status],
    skills: skills.filter((skill) => skill.mustHave && skill.status === status),
  }));
  const preferred: SkillGroup = {
    key: "preferred",
    title: "Nice to have",
    skills: skills.filter((skill) => !skill.mustHave),
  };
  return [...required, preferred].filter((group) => group.skills.length > 0);
}

export function verdictView(report: MatchReport): VerdictView {
  return report.skills.some((skill) => skill.mustHave)
    ? report.verdict
    : "nothing_read";
}

export const VERDICT_TITLES: Record<VerdictView, string> = {
  qualified: "Qualified",
  not_qualified: "Not qualified yet",
  undetermined: "Not certain yet",
  nothing_read: "No required skills found",
};

export function verdictText(report: MatchReport): string {
  const view = verdictView(report);
  if (view === "nothing_read") {
    return "Jodoh Kerja could not find a required skill in this job post. Try pasting the full text.";
  }
  const required = report.skills.filter((skill) => skill.mustHave);
  const matched = required.filter((skill) => skill.status === "matched");
  if (view === "qualified") {
    return required.length === 1
      ? "The one required skill is matched."
      : `All ${required.length} required skills are matched.`;
  }
  const open = STATUS_ORDER.filter((status) => status !== "matched")
    .map((status) => ({
      status,
      amount: required.filter((skill) => skill.status === status).length,
    }))
    .filter(({ amount }) => amount > 0)
    .map(({ status, amount }) => `${amount} ${STATUS_WORDS[status].toLowerCase()}`);
  const summary = `${matched.length} of ${required.length} required skills matched, ${joined(open)}.`;
  const total = report.learningSuggestions.totalHours;
  if (view === "undetermined") {
    const unsure = required
      .filter((skill) => skill.status === "uncertain")
      .map((skill) => skill.name);
    return unsure.length > 0
      ? `${summary} Check ${joined(unsure)} in the list below.`
      : `${summary} Ask the company about the unknown ones.`;
  }
  return total > 0
    ? `${summary} The learning suggestions take ${hours(total)}.`
    : summary;
}

export function skillSource(skill: SkillResult): string {
  if (skill.status === "unknown") return "Not in the skill list yet";
  if (skill.status === "uncertain") {
    const read = skill.confidence ?? 0;
    return read > 0
      ? `Read in your CV with ${percent(read)} confidence`
      : `Read in the job image with ${percent(skill.requirementConfidence)} confidence`;
  }
  if (skill.status === "missing") {
    return skill.mustHave ? "Asked for by the job" : "Preferred by the job";
  }
  if (skill.id === UNKNOWN_ID) return "Matched by name in your CV";
  return skill.source === "derived"
    ? "Covered by another skill in your CV"
    : "In your CV";
}

export function probabilityWord(chance: number): string {
  if (chance === 1) return "Yes, 1";
  if (chance === 0) return "No, 0";
  if (chance < 0.005) return "Below 0.01";
  if (chance > 0.995) return "Above 0.99";
  return String(Math.round(chance * 100) / 100);
}

export function tableRow(probability: Probability): string | null {
  const certain = [
    ...Object.values(probability.skillsMet),
    probability.expMatch,
  ].every((chance) => chance === 0 || chance === 1);
  return certain ? `P = ${probability.pass.toFixed(2)}` : null;
}

export function stepNote(
  step: PathStep,
  index: number,
  names: Map<string, string>,
): string {
  if (step.uncertain) return "Not certain, skip it if you know it";
  if (step.covers.length === 0) return `Step ${index + 1}, needed first`;
  const others = step.covers.filter((skillId) => skillId !== step.skillId);
  if (others.length === 0) return `Step ${index + 1}`;
  return `Step ${index + 1}, covers ${joined(others.map((id) => names.get(id) ?? id))}`;
}

const ALGORITHMS: Record<LearningSuggestions["algorithm"], string> = {
  astar: "A*",
  ucs: "uniform-cost search",
  bfs: "breadth-first search",
  greedy: "greedy search",
};

export function searchCaption(suggestions: LearningSuggestions): string {
  return `Found with ${ALGORITHMS[suggestions.algorithm]}, ${count(suggestions.nodesExpanded, "node")} expanded`;
}

export function postingLabel(posting: File | string): string {
  if (typeof posting !== "string") return posting.name;
  const first =
    posting
      .split("\n")
      .map((line) => line.trim())
      .find((line) => line.length > 0) ?? "";
  return first.length > 80 ? `${first.slice(0, 79).trimEnd()}…` : first;
}
