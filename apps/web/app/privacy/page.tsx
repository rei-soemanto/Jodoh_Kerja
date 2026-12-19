import type { Metadata } from "next";
import Link from "next/link";
import { Shell } from "@/components/site/shell";
import { sessionLifetimeMinutes } from "@/lib/settings";

export const metadata: Metadata = {
  title: "Privacy",
  description: "What happens to your CV in Jodoh Kerja.",
};

const LEDGER = [
  {
    term: "What is processed",
    text: "The CV and job post you upload, and the skills found in them.",
  },
  {
    term: "Where",
    text: "In server memory or a temporary folder. No database and no accounts.",
  },
  {
    term: "How long",
    text: `Until you press End session, or ${sessionLifetimeMinutes} minutes at most. The report stays in your browser tab until you press End session, reload or close it.`,
  },
  {
    term: "What never happens",
    text: "CV text, names and emails never go into logs. Your results are never shared with companies.",
  },
  {
    term: "Legal basis",
    text: "Indonesia’s Personal Data Protection Law, No. 27 of 2022.",
  },
];

export default function PrivacyPage() {
  return (
    <Shell current="/privacy">
      <div className="doc">
        <div className="container">
          <div className="doc__head">
            <h1>Your privacy</h1>
            <p className="lead">
              A CV holds personal data. Jodoh Kerja uses it for one session,
              then deletes it.
            </p>
          </div>
          <dl className="ledger">
            {LEDGER.map(({ term, text }) => (
              <div key={term}>
                <dt>{term}</dt>
                <dd>{text}</dd>
              </div>
            ))}
          </dl>
          <div className="actions">
            <Link className="btn" href="/upload">
              Start matching
            </Link>
          </div>
        </div>
      </div>
    </Shell>
  );
}
