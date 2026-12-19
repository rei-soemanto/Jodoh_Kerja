"use client";

import {
  createContext,
  type ReactNode,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import {
  correctExperience,
  createMatch,
  deleteMatch,
  matchStep,
  newProgressKey,
  type Problem,
  problemFrom,
} from "@/lib/api/client";
import type { MatchReport, MatchStep } from "@/lib/api/types";
import { postingLabel } from "@/lib/report/summary";
import { sessionLifetimeMinutes } from "@/lib/settings";
import { Toast } from "@/components/ui/toast";

export type InputMode = "file" | "text";

export interface DocumentInput {
  mode: InputMode;
  file: File | null;
  preview: string | null;
  text: string;
}

export type MatchStatus = "idle" | "running" | "done" | "failed";

export interface PreviousResult {
  pass: number;
}

interface MatchState {
  cv: DocumentInput;
  posting: DocumentInput;
  status: MatchStatus;
  step: MatchStep | null;
  report: MatchReport | null;
  label: string;
  fromImage: boolean;
  previous: PreviousResult | null;
  problem: Problem | null;
  saving: boolean;
  setCv: (change: Partial<DocumentInput>) => void;
  setPosting: (change: Partial<DocumentInput>) => void;
  start: () => boolean;
  cancel: () => void;
  correct: (match: boolean) => Promise<void>;
  tryAnotherJob: () => void;
  endSession: () => Promise<void>;
}

const TOAST_MILLISECONDS = 6000;
const POLL_MILLISECONDS = 400;
const EMPTY_CV: DocumentInput = {
  mode: "file",
  file: null,
  preview: null,
  text: "",
};
const EMPTY_POSTING: DocumentInput = { ...EMPTY_CV, mode: "text" };

const MatchContext = createContext<MatchState | null>(null);

export function useMatch(): MatchState {
  const state = useContext(MatchContext);
  if (!state) throw new Error("useMatch needs a MatchProvider");
  return state;
}

export function sourceOf(input: DocumentInput): File | string | null {
  if (input.mode === "file") return input.file;
  return input.text.trim() ? input.text : null;
}

function changed(
  current: DocumentInput,
  change: Partial<DocumentInput>,
): DocumentInput {
  if (change.file === undefined) return { ...current, ...change };
  if (current.preview) URL.revokeObjectURL(current.preview);
  const preview = change.file?.type.startsWith("image/")
    ? URL.createObjectURL(change.file)
    : null;
  return { ...current, ...change, preview };
}

export function MatchProvider({ children }: { children: ReactNode }) {
  const [cv, updateCv] = useState(EMPTY_CV);
  const [posting, updatePosting] = useState(EMPTY_POSTING);
  const [status, setStatus] = useState<MatchStatus>("idle");
  const [progressKey, setProgressKey] = useState("");
  const [step, setStep] = useState<MatchStep | null>(null);
  const [report, setReport] = useState<MatchReport | null>(null);
  const [label, setLabel] = useState("");
  const [fromImage, setFromImage] = useState(false);
  const [previous, setPrevious] = useState<PreviousResult | null>(null);
  const [problem, setProblem] = useState<Problem | null>(null);
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState("");
  const run = useRef(0);
  const session = useRef<string | null>(null);

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(""), TOAST_MILLISECONDS);
    return () => clearTimeout(timer);
  }, [toast]);

  useEffect(() => {
    if (status !== "running" || !progressKey) return;
    let listening = true;
    const timer = setInterval(() => {
      matchStep(progressKey).then(
        (reached) => {
          if (listening && reached) setStep(reached);
        },
        () => undefined,
      );
    }, POLL_MILLISECONDS);
    return () => {
      listening = false;
      clearInterval(timer);
    };
  }, [status, progressKey]);

  const setCv = useCallback(
    (change: Partial<DocumentInput>) => updateCv(changed(cv, change)),
    [cv],
  );
  const setPosting = useCallback(
    (change: Partial<DocumentInput>) => updatePosting(changed(posting, change)),
    [posting],
  );

  const start = useCallback(() => {
    const cvSource = sourceOf(cv);
    const postingSource = sourceOf(posting);
    if (!cvSource || !postingSource) return false;
    const current = ++run.current;
    const key = newProgressKey();
    setProgressKey(key);
    setStep(null);
    setStatus("running");
    setProblem(null);
    setLabel(postingLabel(postingSource));
    setFromImage(typeof postingSource !== "string");
    createMatch(cvSource, postingSource, key).then(
      (result) => {
        if (current !== run.current) {
          deleteMatch(result.sessionId).catch(() => undefined);
          return;
        }
        const replaced = session.current;
        session.current = result.sessionId;
        setReport(result);
        setPrevious(null);
        setStatus("done");
        if (replaced) deleteMatch(replaced).catch(() => undefined);
      },
      (error) => {
        if (current !== run.current) return;
        setProblem(problemFrom(error));
        setStatus("failed");
      },
    );
    return true;
  }, [cv, posting]);

  const cancel = useCallback(() => {
    run.current += 1;
    setProblem(null);
    setStatus(session.current ? "done" : "idle");
  }, []);

  const correct = useCallback(
    async (match: boolean) => {
      if (!report) return;
      const current = run.current;
      setSaving(true);
      setProblem(null);
      try {
        const updated = await correctExperience(report.sessionId, match);
        if (current !== run.current) return;
        setPrevious({ pass: report.probability.pass });
        setReport(updated);
      } catch (error) {
        if (current === run.current) setProblem(problemFrom(error));
      } finally {
        setSaving(false);
      }
    },
    [report],
  );

  const tryAnotherJob = useCallback(() => {
    updatePosting((current) => ({
      ...changed(current, { file: null }),
      text: "",
    }));
    setProblem(null);
  }, []);

  const endSession = useCallback(async () => {
    const ended = session.current;
    run.current += 1;
    session.current = null;
    updateCv((current) => {
      changed(current, { file: null });
      return EMPTY_CV;
    });
    updatePosting((current) => {
      changed(current, { file: null });
      return EMPTY_POSTING;
    });
    setReport(null);
    setPrevious(null);
    setProblem(null);
    setLabel("");
    setStatus("idle");
    if (!ended) return;
    try {
      await deleteMatch(ended);
      setToast("Session ended. Your CV has been deleted.");
    } catch (error) {
      setToast(
        problemFrom(error).title === "This session has ended"
          ? "Session ended. Your CV has been deleted."
          : `The server did not answer. Your CV is deleted there after ${sessionLifetimeMinutes} minutes at most.`,
      );
    }
  }, []);

  const value = useMemo(
    () => ({
      cv,
      posting,
      status,
      step,
      report,
      label,
      fromImage,
      previous,
      problem,
      saving,
      setCv,
      setPosting,
      start,
      cancel,
      correct,
      tryAnotherJob,
      endSession,
    }),
    [
      cv,
      posting,
      status,
      step,
      report,
      label,
      fromImage,
      previous,
      problem,
      saving,
      setCv,
      setPosting,
      start,
      cancel,
      correct,
      tryAnotherJob,
      endSession,
    ],
  );

  return (
    <MatchContext value={value}>
      {children}
      <Toast message={toast} />
    </MatchContext>
  );
}
