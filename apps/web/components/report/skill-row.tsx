"use client";

import { ArrowRight } from "lucide-react";
import { useId, useState } from "react";
import { RuleTrace } from "@/components/report/rule-trace";
import { StatusBadge } from "@/components/ui/status";
import type { SkillResult } from "@/lib/api/types";
import { skillSource } from "@/lib/report/summary";

interface SkillRowProps {
  skill: SkillResult;
  startOpen?: boolean;
}

export function SkillRow({ skill, startOpen = false }: SkillRowProps) {
  const [open, setOpen] = useState(startOpen);
  const traceId = useId();
  return (
    <li className="skill">
      <div className="skill__line">
        <div>
          <div className="skill__name">{skill.name}</div>
          <div className="skill__src">{skillSource(skill)}</div>
        </div>
        <StatusBadge status={skill.status} />
        <button
          className="skill__toggle"
          type="button"
          aria-expanded={open}
          aria-controls={traceId}
          aria-label={`Reason for ${skill.name}`}
          onClick={() => setOpen(!open)}
        >
          <ArrowRight className="icon" aria-hidden />
        </button>
      </div>
      <div className="trace" id={traceId} hidden={!open}>
        <p className="trace__say">{skill.explanation}</p>
        <RuleTrace steps={skill.trace} />
      </div>
    </li>
  );
}
