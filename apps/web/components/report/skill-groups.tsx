import { SkillRow } from "@/components/report/skill-row";
import { STATUS_ICONS } from "@/components/ui/status";
import type { MatchReport } from "@/lib/api/types";
import { count, joined, skillGroups } from "@/lib/report/summary";

interface SkillGroupsProps {
  report: MatchReport;
  unknownNote?: string;
}

export function SkillGroups({ report, unknownNote }: SkillGroupsProps) {
  const groups = skillGroups(report.skills);
  const rules = report.rulesUsed;
  return (
    <section className="card block" id="skills" aria-labelledby="skills-title">
      <div className="block__head">
        <h2 id="skills-title">Skills from the job</h2>
        {rules.length > 0 && (
          <span className="block__meta">
            {rules.length === 1 ? "Rule" : "Rules"} {joined(rules)}
          </span>
        )}
      </div>
      {groups.length === 0 && <p>No skills were found in this job post.</p>}
      {groups.map(({ key, title, skills }, groupIndex) => {
        const Icon = STATUS_ICONS[key];
        const isOpenGroup =
          groupIndex === 0 && (key === "missing" || key === "uncertain");
        return (
          <div className="group" key={key}>
            <h3 className="group__title">
              <Icon className="icon" aria-hidden />
              {title}, {count(skills.length, "skill")}
            </h3>
            {key === "unknown" && unknownNote && (
              <p className="group__note">{unknownNote}</p>
            )}
            <ul className="rows">
              {skills.map((skill, index) => (
                <SkillRow
                  key={`${skill.id} ${skill.name}`}
                  skill={skill}
                  startOpen={isOpenGroup && index === 0}
                />
              ))}
            </ul>
          </div>
        );
      })}
      {report.otherPhrases.length > 0 && (
        <details className="why">
          <summary>
            Other text we read, {count(report.otherPhrases.length, "phrase")},
            not counted
          </summary>
          <p>
            These phrases are in the job post but do not look like the name of a
            tool or skill, so they change neither the result nor the chance.
          </p>
          <p>{report.otherPhrases.join(", ")}</p>
        </details>
      )}
    </section>
  );
}
