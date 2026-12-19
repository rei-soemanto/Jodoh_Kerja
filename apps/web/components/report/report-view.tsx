"use client";

import { RefreshCw, Trash2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMatch } from "@/components/match/match-provider";
import { ReportBody } from "@/components/report/report-body";
import { Alert } from "@/components/ui/alert";

export function ReportView() {
  const router = useRouter();
  const {
    report,
    label,
    previous,
    problem,
    saving,
    correct,
    tryAnotherJob,
    endSession,
  } = useMatch();

  if (!report) {
    return (
      <>
        <h1>No report yet</h1>
        <p className="app__intro">
          A report lives for one session only. Match your CV with a job post to
          see one here.
        </p>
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
          <h1>Match result</h1>
          <p className="app__intro">{label}</p>
        </div>
        <div className="endrow">
          <button
            className="btn btn--quiet btn--app"
            type="button"
            onClick={() => {
              tryAnotherJob();
              router.push("/upload");
            }}
          >
            <RefreshCw className="icon" aria-hidden />
            Try another job
          </button>
          <button
            className="btn btn--quiet btn--app"
            type="button"
            onClick={() => {
              void endSession();
              router.push("/");
            }}
          >
            <Trash2 className="icon" aria-hidden />
            End session
          </button>
        </div>
      </div>
      {problem && (
        <div className="app__problem">
          <Alert title={problem.title} tone="missing" urgent>
            {problem.advice}
          </Alert>
        </div>
      )}
      <ReportBody
        key={report.sessionId}
        report={report}
        previousPass={previous?.pass}
        saving={saving}
        onCorrect={correct}
      />
    </>
  );
}
