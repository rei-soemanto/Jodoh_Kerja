import { CircleCheck, CircleHelp, CircleX, type LucideIcon } from "lucide-react";
import type { MatchReport } from "@/lib/api/types";
import {
  VERDICT_TITLES,
  verdictText,
  verdictView,
  type VerdictView,
} from "@/lib/report/summary";

const TONES: Record<VerdictView, { tone: string; Icon: LucideIcon }> = {
  qualified: { tone: "matched", Icon: CircleCheck },
  not_qualified: { tone: "missing", Icon: CircleX },
  undetermined: { tone: "uncertain", Icon: CircleHelp },
  nothing_read: { tone: "uncertain", Icon: CircleHelp },
};

export function VerdictBanner({ report }: { report: MatchReport }) {
  const view = verdictView(report);
  const { tone, Icon } = TONES[view];
  return (
    <section className={`verdict verdict--${tone}`} aria-label="Verdict">
      <Icon className="icon" aria-hidden />
      <div>
        <p className="verdict__title">{VERDICT_TITLES[view]}</p>
        <p className="verdict__count">{verdictText(report)}</p>
      </div>
      {report.skills.length > 0 && (
        <a className="btn btn--text" href="#skills">
          See why
        </a>
      )}
    </section>
  );
}
