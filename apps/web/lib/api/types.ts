import type { components } from "@/lib/api/schema";

type Schemas = components["schemas"];

export type MatchReport = Schemas["MatchReport"];
export type SkillResult = Schemas["SkillResult"];
export type SkillStatus = SkillResult["status"];
export type TraceStep = Schemas["TraceStep"];
export type Experience = Schemas["Experience"];
export type SkillsMet = Schemas["SkillsMet"];
export type Probability = Schemas["Probability"];
export type LearningSuggestions = Schemas["LearningSuggestions"];
export type PathStep = Schemas["PathStep"];
export type ReportWarning = Schemas["ReportWarning"];
export type MatchStep = NonNullable<Schemas["MatchProgress"]["step"]>;
