import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

export function Alert({
  id,
  tone = "bad",
  title,
  hint,
  className,
}: {
  id?: string;
  tone?: "bad" | "warn";
  title: ReactNode;
  hint?: ReactNode;
  className?: string;
}) {
  return (
    <div
      id={id}
      role="alert"
      className={cn(
        "rounded-md border px-4 py-3 text-sm",
        tone === "bad" ? "border-bad/25 bg-bad-bg text-bad" : "border-warn/25 bg-warn-bg text-warn",
        className,
      )}
    >
      {title}
      {hint && <p className="mt-1.5 font-mono text-xs opacity-80">{hint}</p>}
    </div>
  );
}
