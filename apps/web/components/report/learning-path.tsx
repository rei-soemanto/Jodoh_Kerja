import type { CSSProperties } from "react";
import type { PathStep } from "@/lib/api/types";
import { hours, stepNote } from "@/lib/report/summary";

const LONGEST_ROW = 4;

interface LearningPathProps {
  steps: PathStep[];
  names: Map<string, string>;
  known?: string;
}

export function LearningPath({ steps, names, known }: LearningPathProps) {
  const columns = steps.length + (known ? 1 : 0);
  return (
    <ol
      className={columns > LONGEST_ROW ? "path path--long" : "path"}
      style={{ "--steps": columns } as CSSProperties}
      aria-label="Learning suggestions"
    >
      {known && (
        <li className="path__step path__step--done">
          <span className="path__name">{known}</span>
          <span className="path__hours">0 hours</span>
          <span className="path__note">Already in your CV</span>
        </li>
      )}
      {steps.map((step, index) => (
        <li
          key={step.skillId}
          className={
            step.uncertain ? "path__step path__step--uncertain" : "path__step"
          }
        >
          <span className="path__name">{step.name}</span>
          <span className="path__hours">{hours(step.hours)}</span>
          <span className="path__note">{stepNote(step, index, names)}</span>
        </li>
      ))}
    </ol>
  );
}
