import type { LucideIcon } from "lucide-react";
import { CircleHelp, TriangleAlert } from "lucide-react";
import type { ReactNode } from "react";

interface AlertProps {
  title: string;
  tone?: "uncertain" | "missing";
  icon?: LucideIcon;
  urgent?: boolean;
  children: ReactNode;
}

export function Alert({
  title,
  tone = "uncertain",
  icon,
  urgent = false,
  children,
}: AlertProps) {
  const Icon = icon ?? (tone === "missing" ? TriangleAlert : CircleHelp);
  return (
    <div
      className={tone === "missing" ? "alert alert--missing" : "alert"}
      role={urgent ? "alert" : "note"}
    >
      <Icon className="icon" aria-hidden />
      <div>
        <b>{title}</b>
        <p>{children}</p>
      </div>
    </div>
  );
}
