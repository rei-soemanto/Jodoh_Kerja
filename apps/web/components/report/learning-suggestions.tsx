import { LearningPath } from "@/components/report/learning-path";
import { RuleTrace } from "@/components/report/rule-trace";
import type { MatchReport } from "@/lib/api/types";
import { hours, searchCaption } from "@/lib/report/summary";

function emptyText(report: MatchReport): string {
  return report.verdict === "qualified"
    ? "Nothing to learn for this job. Your CV covers every required skill."
    : "No suggestions yet. The skills still open are not in the Jodoh Kerja skill list, so their study hours are not known.";
}

interface LearningSuggestionsProps {
  report: MatchReport;
  notOptimalNote?: string;
}

export function LearningSuggestions({
  report,
  notOptimalNote,
}: LearningSuggestionsProps) {
  const suggestions = report.learningSuggestions;
  const { steps, totalHours } = suggestions;
  const names = new Map([
    ...steps.map((step) => [step.skillId, step.name] as const),
    ...report.skills.map((skill) => [skill.id, skill.name] as const),
  ]);
  return (
    <section className="card block" aria-labelledby="path-title">
      <div className="block__head">
        <h2 id="path-title">Learning suggestions</h2>
        {steps.length > 0 && (
          <span className="block__meta">{searchCaption(suggestions)}</span>
        )}
      </div>
      {steps.length === 0 ? (
        <p>{emptyText(report)}</p>
      ) : (
        <>
          <LearningPath steps={steps} names={names} />
          <div className="path-total">
            <b>{hours(totalHours)}</b>
            <p>
              {notOptimalNote ??
                "The order with the fewest total hours. Prerequisites are counted."}
            </p>
          </div>
          <details className="why">
            <summary>Why these steps</summary>
            <ol className="rows why__steps">
              {steps.map((step) => (
                <li key={step.skillId}>
                  <h3 className="skill__name">{step.name}</h3>
                  <div className="trace">
                    <RuleTrace steps={step.trace} />
                  </div>
                </li>
              ))}
            </ol>
          </details>
        </>
      )}
    </section>
  );
}
