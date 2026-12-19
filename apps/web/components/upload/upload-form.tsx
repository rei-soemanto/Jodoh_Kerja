"use client";

import { ShieldCheck } from "lucide-react";
import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";
import { sourceOf, useMatch } from "@/components/match/match-provider";
import { DocumentPanel } from "@/components/upload/document-panel";
import { Alert } from "@/components/ui/alert";

function missingInput(cv: boolean, posting: boolean): string | null {
  if (!cv && !posting) return "Add your CV and a job post first.";
  if (!cv) return "Add your CV first.";
  if (!posting) return "Add a job post first.";
  return null;
}

export function UploadForm() {
  const router = useRouter();
  const { cv, posting, setCv, setPosting, start, status, problem } = useMatch();
  const [asked, setAsked] = useState(false);
  const missing = missingInput(Boolean(sourceOf(cv)), Boolean(sourceOf(posting)));

  function submit(event: FormEvent) {
    event.preventDefault();
    setAsked(true);
    if (start()) {
      setAsked(false);
      router.push("/processing");
    }
  }

  return (
    <form onSubmit={submit} noValidate>
      {status === "failed" && problem && (
        <div className="upload-problem">
          <Alert title={problem.title} tone="missing" urgent>
            {problem.advice}
          </Alert>
        </div>
      )}
      <div className="upload">
        <DocumentPanel kind="cv" input={cv} onChange={setCv} />
        <DocumentPanel kind="posting" input={posting} onChange={setPosting} />
      </div>
      <div className="submit">
        <p className="privacy-line">
          <ShieldCheck className="icon" aria-hidden />
          Your CV is processed, then deleted when the session ends.
        </p>
        <div className="endrow">
          {asked && missing && (
            <p className="submit__problem" role="alert">
              {missing}
            </p>
          )}
          <button className="btn" type="submit">
            Match
          </button>
        </div>
      </div>
    </form>
  );
}
