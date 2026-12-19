import { ExperienceCard } from "@/components/report/experience-card";
import { LearningSuggestions } from "@/components/report/learning-suggestions";
import { ProbabilityMeter } from "@/components/report/probability-meter";
import { SkillGroups } from "@/components/report/skill-groups";
import { VerdictBanner } from "@/components/report/verdict-banner";
import { Alert } from "@/components/ui/alert";
import type { MatchReport, ReportWarning } from "@/lib/api/types";
import { percent, verdictView } from "@/lib/report/summary";

const TOP_WARNINGS = {
  scanned_pdf: "This PDF has no text in it",
  few_skills_found: "Only a few skills were found in your CV",
  low_ocr_confidence: "Part of the job image is hard to read",
} as const;

type TopWarning = keyof typeof TOP_WARNINGS;

function isTopWarning(code: ReportWarning["code"]): code is TopWarning {
  return code in TOP_WARNINGS;
}

interface ReportBodyProps {
  report: MatchReport;
  previousPass?: number;
  saving: boolean;
  onCorrect: (match: boolean) => Promise<void>;
}

export function ReportBody({
  report,
  previousPass,
  saving,
  onCorrect,
}: ReportBodyProps) {
  const messages = new Map(
    report.warnings.map(({ code, message }) => [code, message]),
  );
  const nothingRead = verdictView(report) === "nothing_read";
  return (
    <>
      <div className="report">
        <div className="report__main">
          <VerdictBanner report={report} />
          {report.warnings.map(
            ({ code, message }) =>
              isTopWarning(code) && (
                <Alert key={code} title={TOP_WARNINGS[code]}>
                  {message}
                </Alert>
              ),
          )}
          <SkillGroups
            report={report}
            unknownNote={messages.get("unknown_requirement")}
          />
          {!nothingRead && (
            <LearningSuggestions
              report={report}
              notOptimalNote={messages.get("path_not_optimal")}
            />
          )}
        </div>
        {!nothingRead && (
          <aside className="report__aside" aria-label="Summary">
            <section className="card block" aria-labelledby="chance-title">
              <div className="block__head">
                <h2 id="chance-title">Chance of passing</h2>
              </div>
              <ProbabilityMeter
                probability={report.probability}
                previousPass={previousPass}
              />
            </section>
            <ExperienceCard
              experience={report.experience}
              note={messages.get("experience_unclear")}
              saving={saving}
              onCorrect={onCorrect}
            />
          </aside>
        )}
      </div>
      <p className="visually-hidden" role="status">
        {previousPass !== undefined &&
          `Experience saved. The chance is now ${percent(report.probability.pass)}, it was ${percent(previousPass)}.`}
      </p>
    </>
  );
}
