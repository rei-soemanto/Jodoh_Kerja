import {
  CircleCheck,
  CircleDashed,
  CircleHelp,
  CirclePlus,
  CircleX,
  type LucideIcon,
} from "lucide-react";
import type { SkillStatus } from "@/lib/api/types";
import { STATUS_WORDS, type SkillGroup } from "@/lib/report/summary";

export const STATUS_ICONS: Record<SkillGroup["key"], LucideIcon> = {
  matched: CircleCheck,
  missing: CircleX,
  uncertain: CircleHelp,
  unknown: CircleDashed,
  preferred: CirclePlus,
};

export function StatusBadge({
  status,
  word = STATUS_WORDS[status],
}: {
  status: SkillStatus;
  word?: string;
}) {
  const Icon = STATUS_ICONS[status];
  return (
    <span className={`badge badge--${status}`}>
      <Icon className="icon" aria-hidden />
      <span className="badge__word">{word}</span>
    </span>
  );
}
