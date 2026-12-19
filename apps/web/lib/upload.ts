import { maxUploadMegabytes } from "@/lib/settings";

export type UploadKind = "cv" | "posting";

const TYPES: Record<UploadKind, string[]> = {
  cv: ["application/pdf"],
  posting: ["image/png", "image/jpeg"],
};

const WRONG_TYPE: Record<UploadKind, string> = {
  cv: "This file is not a PDF. Choose a PDF, or paste your CV as text.",
  posting:
    "This file is not a PNG or JPEG image. Choose an image, or paste the text.",
};

export function accepted(kind: UploadKind): string {
  return TYPES[kind].join(",");
}

export function fileProblem(file: File, kind: UploadKind): string | null {
  if (!TYPES[kind].includes(file.type)) return WRONG_TYPE[kind];
  if (file.size > maxUploadMegabytes * 1024 * 1024) {
    return `This file is larger than ${maxUploadMegabytes} MB. Choose a smaller file, or paste the text.`;
  }
  return null;
}

export function fileSize(bytes: number): string {
  const kilobytes = bytes / 1024;
  return kilobytes < 1024
    ? `${Math.max(1, Math.round(kilobytes))} KB`
    : `${(kilobytes / 1024).toFixed(1)} MB`;
}
