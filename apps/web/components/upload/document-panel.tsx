"use client";

import { FileText, Image as ImageIcon, Pencil } from "lucide-react";
import { useId } from "react";
import type { DocumentInput, InputMode } from "@/components/match/match-provider";
import { DropZone } from "@/components/upload/drop-zone";
import type { UploadKind } from "@/lib/upload";

const WORDS: Record<
  UploadKind,
  { title: string; legend: string; file: string; label: string; order: InputMode[] }
> = {
  cv: {
    title: "Your CV",
    legend: "How to add your CV",
    file: "Upload PDF",
    label: "CV text",
    order: ["file", "text"],
  },
  posting: {
    title: "Job post",
    legend: "How to add the job post",
    file: "Upload image",
    label: "Job post text",
    order: ["text", "file"],
  },
};

interface DocumentPanelProps {
  kind: UploadKind;
  input: DocumentInput;
  onChange: (change: Partial<DocumentInput>) => void;
}

export function DocumentPanel({ kind, input, onChange }: DocumentPanelProps) {
  const id = useId();
  const words = WORDS[kind];
  const FileIcon = kind === "cv" ? FileText : ImageIcon;
  return (
    <section className="card panel" aria-labelledby={`${id}-title`}>
      <div className="panel__head">
        <h2 id={`${id}-title`}>{words.title}</h2>
      </div>
      <fieldset className="seg">
        <legend>{words.legend}</legend>
        {words.order.map((mode) => (
          <span key={mode}>
            <input
              type="radio"
              name={`${id}-mode`}
              id={`${id}-${mode}`}
              value={mode}
              checked={input.mode === mode}
              onChange={() => onChange({ mode })}
            />
            <label htmlFor={`${id}-${mode}`}>
              {mode === "file" ? (
                <FileIcon className="icon" aria-hidden />
              ) : (
                <Pencil className="icon" aria-hidden />
              )}
              {mode === "file" ? words.file : "Paste text"}
            </label>
          </span>
        ))}
      </fieldset>
      {input.mode === "file" ? (
        <DropZone
          kind={kind}
          file={input.file}
          preview={input.preview}
          onFile={(file) => onChange({ file })}
        />
      ) : (
        <div>
          <label className="visually-hidden" htmlFor={`${id}-content`}>
            {words.label}
          </label>
          <textarea
            className="textarea"
            id={`${id}-content`}
            rows={11}
            value={input.text}
            onChange={(event) => onChange({ text: event.target.value })}
          />
          <p className="counter">
            {input.text.length.toLocaleString("en")} characters
          </p>
        </div>
      )}
    </section>
  );
}
