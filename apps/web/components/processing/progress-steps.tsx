import { Check, Circle, LoaderCircle } from "lucide-react";
import type { MatchStep } from "@/lib/api/types";

const STEPS: MatchStep[] = [
  "reading_cv",
  "reading_posting",
  "matching",
  "chance",
  "suggestions",
];

export const STEP_COUNT = STEPS.length;

export function stepNumber(step: MatchStep | null): number {
  return step ? STEPS.indexOf(step) : 0;
}

export function stepNames(fromImage: boolean): string[] {
  return [
    "Reading your CV",
    fromImage ? "Reading the job post image" : "Reading the job post",
    "Matching skills",
    "Working out your chance",
    "Building your learning suggestions",
  ];
}

const STATES = {
  done: { word: "Done", Icon: Check },
  running: { word: "Running", Icon: LoaderCircle },
  waiting: { word: "Waiting", Icon: Circle },
};

export function ProgressSteps({
  current,
  fromImage,
}: {
  current: number;
  fromImage: boolean;
}) {
  const names = stepNames(fromImage);
  return (
    <>
      <ol className="progress" aria-label="Matching steps">
        {names.map((name, index) => {
          const state =
            index < current ? "done" : index === current ? "running" : "waiting";
          const { word, Icon } = STATES[state];
          return (
            <li key={name} className={`is-${state}`}>
              <Icon className="icon" aria-hidden />
              <span>{name}</span>
              <span className="state">{word}</span>
            </li>
          );
        })}
      </ol>
      <p className="visually-hidden" role="status">
        {current < STEP_COUNT
          ? `Step ${current + 1} of ${STEP_COUNT}, ${names[current].toLowerCase()}.`
          : "Every step is done."}
      </p>
    </>
  );
}
