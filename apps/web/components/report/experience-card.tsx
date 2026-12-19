"use client";

import { Pencil } from "lucide-react";
import { useId, useState } from "react";
import { StatusBadge } from "@/components/ui/status";
import type { Experience, SkillStatus } from "@/lib/api/types";
import { years } from "@/lib/report/summary";

function badge(match: Experience["match"]): {
  status: SkillStatus;
  word: string;
} {
  if (match === null) return { status: "uncertain", word: "Uncertain" };
  return match
    ? { status: "matched", word: "Matches" }
    : { status: "missing", word: "Not yet" };
}

function sentence({ match, source, requiredYears }: Experience): string {
  if (source === "user") {
    return match
      ? "You said you have the experience this job asks for."
      : "You said you do not have this experience yet.";
  }
  if (!requiredYears) return "This job does not ask for years of experience.";
  if (match === null) return "The experience in your CV is not certain.";
  return match
    ? "The experience in your CV is enough for this job."
    : "The job asks for more experience than your CV shows.";
}

interface ExperienceCardProps {
  experience: Experience;
  note?: string;
  saving: boolean;
  onCorrect: (match: boolean) => Promise<void>;
}

export function ExperienceCard({
  experience,
  note,
  saving,
  onCorrect,
}: ExperienceCardProps) {
  const [editing, setEditing] = useState(false);
  const choiceId = useId();
  const { status, word } = badge(experience.match);
  const asked = experience.requiredYears ?? 0;
  const open = editing || experience.match === null;

  async function choose(match: boolean) {
    await onCorrect(match);
    setEditing(false);
  }

  return (
    <section className="card block" aria-labelledby="experience-title">
      <div className="block__head">
        <h2 id="experience-title">Experience</h2>
        <StatusBadge status={status} word={word} />
      </div>
      <p>{note ?? sentence(experience)}</p>
      {experience.match !== null && (
        <button
          className="btn btn--text btn--app"
          type="button"
          aria-expanded={open}
          aria-controls={choiceId}
          onClick={() => setEditing(!editing)}
        >
          <Pencil className="icon" aria-hidden />
          Edit experience
        </button>
      )}
      <fieldset
        className="choice"
        id={choiceId}
        hidden={!open}
        disabled={saving}
      >
        <legend>
          {asked > 0
            ? `Do you have at least ${years(asked)} of experience for this job?`
            : "Do you have the experience this job needs?"}
        </legend>
        <button
          className="btn btn--quiet btn--app"
          type="button"
          onClick={() => choose(true)}
        >
          Yes
        </button>
        <button
          className="btn btn--quiet btn--app"
          type="button"
          onClick={() => choose(false)}
        >
          Not yet
        </button>
      </fieldset>
      <dl className="facts">
        <div>
          <dt>Asked for</dt>
          <dd>{years(asked)}</dd>
        </div>
        <div>
          <dt>In your CV</dt>
          <dd>{years(experience.foundYears)}</dd>
        </div>
      </dl>
    </section>
  );
}
