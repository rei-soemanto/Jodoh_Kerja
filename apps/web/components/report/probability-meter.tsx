import { Info } from "lucide-react";
import type { Probability } from "@/lib/api/types";
import {
  percent,
  probabilityWord,
  SKILL_LEVELS,
  tableRow,
} from "@/lib/report/summary";

interface ProbabilityMeterProps {
  probability: Probability;
  previousPass?: number;
}

export function ProbabilityMeter({
  probability,
  previousPass,
}: ProbabilityMeterProps) {
  const { pass, skillsMet, expMatch } = probability;
  const chance = percent(pass);
  const changed =
    previousPass !== undefined && percent(previousPass) !== chance;
  return (
    <div className="meter">
      <div className="meter__value">
        {changed && (
          <s className="before">
            <span className="visually-hidden">Before: </span>
            {percent(previousPass)}
          </s>
        )}
        {chance}
      </div>
      <p className="meter__label">Estimated chance of passing CV screening</p>
      <div
        className="meter__track"
        role="img"
        aria-label={`${Math.round(pass * 100)} out of 100`}
      >
        <div className="meter__fill" style={{ width: chance }} />
      </div>
      <div className="meter__scale" aria-hidden>
        <span>0%</span>
        <span>100%</span>
      </div>
      <dl className="facts">
        {SKILL_LEVELS.map(({ key, label }) => (
          <div key={key}>
            <dt>{label}</dt>
            <dd>{probabilityWord(skillsMet[key])}</dd>
          </div>
        ))}
        <div>
          <dt>Experience matches</dt>
          <dd>{probabilityWord(expMatch)}</dd>
        </div>
        <div>
          <dt>Probability table row</dt>
          <dd>{tableRow(probability) ?? "Weighted mix"}</dd>
        </div>
      </dl>
      <p className="note">
        <Info className="icon" aria-hidden />
        <span>
          This estimate is a practice guide, not a prediction of the company’s
          decision.
        </span>
      </p>
    </div>
  );
}
