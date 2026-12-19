import type { Metadata } from "next";
import { ProcessingView } from "@/components/processing/processing-view";
import { Shell } from "@/components/site/shell";

export const metadata: Metadata = {
  title: "Matching",
  description: "Jodoh Kerja is reading and matching.",
};

export default function ProcessingPage() {
  return (
    <Shell variant="app">
      <div className="app">
        <div className="container">
          <ProcessingView />
        </div>
      </div>
    </Shell>
  );
}
