import { StatusBadge } from "@/components/ui/status";
import { sampleExtraSkills, sampleJob, sampleReport } from "@/lib/report/sample";
import { joined, VERDICT_TITLES } from "@/lib/report/summary";

const ROW_STEP = 68;
const ROW_MIDDLE = 28;
const WIDTH = 128;

function middle(row: number): number {
  return ROW_MIDDLE + row * ROW_STEP;
}

function tied(from: number, to: number): string {
  const half = WIDTH / 2;
  return `M0 ${middle(from)} C ${half} ${middle(from)}, ${half} ${middle(to)}, ${WIDTH} ${middle(to)}`;
}

function loose(row: number): string {
  const y = middle(row);
  return `M${WIDTH} ${y} C 104 ${y}, 92 ${y + 8}, 80 ${y + 20}`;
}

export function SampleMatch() {
  const required = sampleReport.skills.filter((skill) => skill.mustHave);
  const matched = required.filter((skill) => skill.status === "matched");
  const open = required.filter((skill) => skill.status !== "matched");
  const inCv = [...sampleExtraSkills, ...matched.map((skill) => skill.name)];
  const matchedNames = joined(matched.map((skill) => skill.name));
  const openNames = joined(open.map((skill) => skill.name));
  return (
    <figure
      className="sample"
      aria-label={`Sample result. ${matchedNames} in the CV meets the ${matchedNames} requirement. ${openNames} are not in the CV.`}
    >
      <div className="sample__head">
        <span className="sample__title">{sampleJob.title}</span>
        <span className="sample__meta">{sampleJob.company}</span>
      </div>
      <div className="sample__body">
        <div className="match">
          <span className="match__head">Skills in your CV</span>
          <span />
          <span className="match__head">Job requirements</span>
          <ul className="match__list match__col--cv">
            {inCv.map((name) => (
              <li
                key={name}
                className={
                  sampleExtraSkills.includes(name)
                    ? "match__item match__item--idle"
                    : "match__item is-tied"
                }
              >
                {name}
              </li>
            ))}
          </ul>
          <svg
            className="match__threads"
            viewBox={`0 0 ${WIDTH} 260`}
            preserveAspectRatio="none"
            aria-hidden
            focusable="false"
          >
            {required.map((skill, row) =>
              skill.status === "matched" ? (
                <path
                  key={skill.id}
                  vectorEffect="non-scaling-stroke"
                  d={tied(inCv.indexOf(skill.name), row)}
                />
              ) : (
                <path
                  key={skill.id}
                  className="loose"
                  vectorEffect="non-scaling-stroke"
                  d={loose(row)}
                />
              ),
            )}
          </svg>
          <ul className="match__list match__col--job">
            {required.map((skill) => (
              <li
                key={skill.id}
                className={
                  skill.status === "matched"
                    ? "match__item is-tied"
                    : "match__item is-loose"
                }
              >
                {skill.name}
                <StatusBadge status={skill.status} />
              </li>
            ))}
          </ul>
        </div>
        <figcaption className="match__foot">
          <StatusBadge
            status="missing"
            word={VERDICT_TITLES[sampleReport.verdict]}
          />
          <span className="sample__meta">
            {matched.length} of {required.length} required skills matched
          </span>
        </figcaption>
      </div>
    </figure>
  );
}
