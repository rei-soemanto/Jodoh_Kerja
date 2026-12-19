import type { TraceStep } from "@/lib/api/types";

export function RuleTrace({ steps }: { steps: TraceStep[] }) {
  return (
    <ol className="trace__steps">
      {steps.map(({ step, rule }) => (
        <li key={`${rule} ${step}`}>
          <code>{step}</code>
          <span className="trace__rule">{rule}</span>
        </li>
      ))}
    </ol>
  );
}
