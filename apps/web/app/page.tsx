import Link from "next/link";
import { SampleMatch } from "@/components/home/sample-match";
import { LearningPath } from "@/components/report/learning-path";
import { ProbabilityMeter } from "@/components/report/probability-meter";
import { SkillRow } from "@/components/report/skill-row";
import { Shell } from "@/components/site/shell";
import { sampleReport } from "@/lib/report/sample";
import { hours } from "@/lib/report/summary";
import { sessionLifetimeMinutes } from "@/lib/settings";

const SHOWN_SKILLS = ["sql", "pandas", "python"];

const PROMISES = [
  { term: "In memory", text: "Processed without a database." },
  {
    term: `${sessionLifetimeMinutes} minutes`,
    text: `Deleted when the session ends, after ${sessionLifetimeMinutes} minutes at most.`,
  },
  { term: "No account", text: "No sign-up and no log-in." },
];

export default function Home() {
  const { skills, learningSuggestions, probability } = sampleReport;
  const shown = SHOWN_SKILLS.flatMap((id) =>
    skills.filter((skill) => skill.id === id),
  );
  const names = new Map(skills.map((skill) => [skill.id, skill.name]));
  const known = skills.find((skill) => skill.status === "matched")?.name;
  return (
    <Shell variant="field">
      <section className="field hero" aria-labelledby="title">
        <div className="container hero__inner">
          <div>
            <h1 id="title">Know why you fit, or not yet.</h1>
            <p className="lead">
              Compare your CV with a job post and get learning suggestions.
            </p>
            <div className="actions">
              <Link className="btn btn--field" href="/upload">
                Start matching
              </Link>
              <Link className="btn btn--field-quiet" href="/how-it-works">
                See how it works
              </Link>
            </div>
          </div>
          <SampleMatch />
        </div>
      </section>
      <section className="section" aria-labelledby="reasons">
        <div className="container split">
          <div className="headblock">
            <h2 id="reasons">Every skill has a reason</h2>
            <p className="lead">
              Open any skill to see the rule that decided it.
            </p>
          </div>
          <div className="sample card sample__body">
            <ul className="rows">
              {shown.map((skill, index) => (
                <SkillRow
                  key={skill.id}
                  skill={skill}
                  startOpen={index === 0}
                />
              ))}
            </ul>
          </div>
        </div>
      </section>
      <section className="section section--well" aria-labelledby="path">
        <div className="container">
          <div className="headblock headblock--wide">
            <h2 id="path">Learning suggestions</h2>
            <p className="lead">
              A* finds the order with the fewest study hours.
            </p>
          </div>
          <LearningPath
            steps={learningSuggestions.steps}
            names={names}
            known={known}
          />
          <div className="path-total">
            <b>{hours(learningSuggestions.totalHours)}</b>
            <p>
              Study hours for each skill come from the Jodoh Kerja skill graph.
            </p>
          </div>
        </div>
      </section>
      <section className="section" aria-labelledby="chance">
        <div className="container split split--mirror">
          <div className="sample card sample__body">
            <ProbabilityMeter probability={probability} />
          </div>
          <div className="headblock">
            <h2 id="chance">Your chance, with the working shown</h2>
            <p className="lead">
              A Bayesian network works it out from required skills and
              experience.
            </p>
          </div>
        </div>
      </section>
      <section className="field band section" aria-labelledby="privacy">
        <div className="container band__inner">
          <h2 id="privacy">Your CV is not stored</h2>
          <dl className="promises">
            {PROMISES.map(({ term, text }) => (
              <div key={term}>
                <dt>{term}</dt>
                <dd>{text}</dd>
              </div>
            ))}
          </dl>
          <div className="actions">
            <Link className="btn btn--field" href="/upload">
              Start matching
            </Link>
            <Link className="btn btn--field-quiet" href="/privacy">
              Read about privacy
            </Link>
          </div>
        </div>
      </section>
    </Shell>
  );
}
