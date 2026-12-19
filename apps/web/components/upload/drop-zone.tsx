"use client";

import { FileText, ScanText, TriangleAlert, Upload, X } from "lucide-react";
import Image from "next/image";
import { type DragEvent, useId, useState } from "react";
import { accepted, fileProblem, fileSize, type UploadKind } from "@/lib/upload";
import { maxUploadMegabytes } from "@/lib/settings";

const WORDS: Record<
  UploadKind,
  { drag: string; choose: string; hint: string }
> = {
  cv: {
    drag: "Drag your CV here",
    choose: "choose a PDF",
    hint: `One PDF with text in it, at most ${maxUploadMegabytes} MB.`,
  },
  posting: {
    drag: "Drag the job image here",
    choose: "choose an image",
    hint: `A PNG or JPEG, at most ${maxUploadMegabytes} MB. The text is read with OCR.`,
  },
};

interface DropZoneProps {
  kind: UploadKind;
  file: File | null;
  preview: string | null;
  onFile: (file: File | null) => void;
}

export function DropZone({ kind, file, preview, onFile }: DropZoneProps) {
  const inputId = useId();
  const errorId = useId();
  const [dragging, setDragging] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const words = WORDS[kind];

  function choose(chosen: File | undefined) {
    if (!chosen) return;
    const found = fileProblem(chosen, kind);
    setProblem(found);
    if (!found) onFile(chosen);
  }

  function drop(event: DragEvent) {
    event.preventDefault();
    setDragging(false);
    choose(event.dataTransfer.files[0]);
  }

  if (file) {
    return (
      <div className="stack">
        <div className="file">
          <FileText className="icon icon--24" aria-hidden />
          <div>
            <div className="file__name">{file.name}</div>
            <div className="file__meta">Ready to read, {fileSize(file.size)}</div>
          </div>
          <button
            className="iconbtn"
            type="button"
            aria-label={`Remove ${file.name}`}
            onClick={() => onFile(null)}
          >
            <X className="icon" aria-hidden />
          </button>
        </div>
        {preview && (
          <Image
            className="preview"
            src={preview}
            alt="Preview of the job post image"
            width={480}
            height={480}
            unoptimized
          />
        )}
      </div>
    );
  }

  const Icon = problem ? TriangleAlert : kind === "cv" ? Upload : ScanText;
  const tone = dragging ? " drop--dragging" : problem ? " drop--error" : "";
  return (
    <div
      className={`drop${tone}`}
      data-testid={`drop-${kind}`}
      onDragOver={(event) => {
        event.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={drop}
    >
      <Icon className="icon icon--24" aria-hidden />
      <div>
        <strong>{dragging ? "Drop to upload" : words.drag}</strong> or{" "}
        <input
          className="visually-hidden drop__input"
          id={inputId}
          type="file"
          accept={accepted(kind)}
          aria-describedby={problem ? errorId : undefined}
          onChange={(event) => {
            choose(event.target.files?.[0]);
            event.target.value = "";
          }}
        />
        <label className="btn btn--text" htmlFor={inputId}>
          {words.choose}
        </label>
      </div>
      {problem ? (
        <p className="drop__error" id={errorId} role="alert">
          {problem}
        </p>
      ) : (
        <p className="drop__hint">{words.hint}</p>
      )}
    </div>
  );
}
