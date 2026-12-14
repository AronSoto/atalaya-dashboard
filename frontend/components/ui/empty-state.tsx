import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

export function EmptyState({
  title,
  hint,
  action,
  className,
}: {
  title: string;
  hint?: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <div role="status" className={cn("px-6 py-14 text-center", className)}>
      <p className="text-ink text-sm font-medium">{title}</p>
      {hint && <p className="text-ink-3 mx-auto mt-1.5 max-w-96 text-xs">{hint}</p>}
      {action && <div className="mt-4 flex justify-center">{action}</div>}
    </div>
  );
}
