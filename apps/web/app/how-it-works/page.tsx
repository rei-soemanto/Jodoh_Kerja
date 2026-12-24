import type { Metadata } from "next";
import { Shell } from "@/components/site/shell";

export const metadata: Metadata = {
  title: "How it works",
  description:
    "The five steps of Jodoh Kerja, from your CV to learning suggestions.",
};

const STAGES = [
  {
    name: "Reading",
    kind: "Pretrained model",
    detail: "pdfplumber for PDFs, EasyOCR for images.",
    by: "Libraries and pretrained models",
  },
  {
    name: "Finding skills",
    kind: "Pretrained model",
    detail:
      "Three Hugging Face models, then a synonym dictionary and embeddings.",
    by: "Pretrained models",
  },
  {
    name: "Matching",
    kind: "Our code",
    detail: "Forward and backward chaining over rules R1 to R9.",
    by: "Our code",
  },
  {
    name: "Working out the chance",
    kind: "Our code",
    detail: "A Bayesian network over how many required skills you meet and your experience.",
    by: "Our code",
  },
  {
    name: "Suggesting what to learn",
    kind: "Our code",
    detail: "A*, with UCS and BFS for comparison.",
    by: "Our code",
  },
];

export default function HowItWorksPage() {
  return (
    <Shell current="/how-it-works">
      <div className="doc">
        <div className="container">
          <div className="doc__head">
            <h1>How Jodoh Kerja decides</h1>
            <p className="lead">
              Five steps, from the file you upload to the learning suggestions.
            </p>
          </div>
          <ol
            className="pipeline"
            aria-label="Five steps, from reading the file to building the learning suggestions"
          >
            {STAGES.map(({ name, kind }) => (
              <li key={name}>
                <b>{name}</b>
                <span>{kind}</span>
              </li>
            ))}
          </ol>
          <table className="table">
            <caption>Who does what</caption>
            <thead>
              <tr>
                <th scope="col">Step</th>
                <th scope="col">What happens</th>
                <th scope="col">Done by</th>
              </tr>
            </thead>
            <tbody>
              {STAGES.map(({ name, detail, by }) => (
                <tr key={name}>
                  <th scope="row">{name}</th>
                  <td>{detail}</td>
                  <td>{by}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </Shell>
  );
}
