import type { Metadata } from "next";
import { ReportView } from "@/components/report/report-view";
import { Shell } from "@/components/site/shell";

export const metadata: Metadata = {
  title: "Report",
  description: "How your CV matches the job post.",
};

export default function ReportPage() {
  return (
    <Shell variant="app">
      <div className="app">
        <div className="container">
          <ReportView />
        </div>
      </div>
    </Shell>
  );
}
