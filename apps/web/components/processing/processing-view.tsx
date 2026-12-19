"use client";

import { X } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { useMatch } from "@/components/match/match-provider";
import {
  ProgressSteps,
  STEP_COUNT,
  stepNumber,
} from "@/components/processing/progress-steps";

export function ProcessingView() {
  const router = useRouter();
  const { status, step, cancel, fromImage } = useMatch();

  useEffect(() => {
    if (status === "done") router.replace("/report");
    if (status === "failed") router.replace("/upload");
  }, [status, router]);

  if (status === "idle") {
    return (
      <>
        <h1>Nothing to match yet</h1>
        <p className="app__intro">Add your CV and a job post to start.</p>
        <div className="actions">
          <Link className="btn" href="/upload">
            Start matching
          </Link>
        </div>
      </>
    );
  }

  return (
    <>
      <div className="app__head">
        <div>
          <h1>Matching now</h1>
          <p className="app__intro">
            The report opens by itself when every step is done.
          </p>
        </div>
        <div className="endrow">
          <button
            className="btn btn--quiet btn--app"
            type="button"
            onClick={() => {
              cancel();
              router.replace("/upload");
            }}
          >
            <X className="icon" aria-hidden />
            Cancel
          </button>
        </div>
      </div>
      <ProgressSteps
        current={status === "done" ? STEP_COUNT : stepNumber(step)}
        fromImage={fromImage}
      />
    </>
  );
}
