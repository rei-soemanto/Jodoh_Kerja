import type { Metadata } from "next";
import { Shell } from "@/components/site/shell";
import { UploadForm } from "@/components/upload/upload-form";

export const metadata: Metadata = {
  title: "Upload your CV and a job post",
  description: "Upload your CV and a job post to match them.",
};

export default function UploadPage() {
  return (
    <Shell variant="app">
      <div className="app">
        <div className="container">
          <h1>Match your CV with a job</h1>
          <p className="app__intro">
            Add your CV and the job post, as a file or as text.
          </p>
          <UploadForm />
        </div>
      </div>
    </Shell>
  );
}
