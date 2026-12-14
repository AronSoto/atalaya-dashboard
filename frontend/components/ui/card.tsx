import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

export function Panel({
  className,
  children,
  as: Tag = "section",
}: {
  className?: string;
  children: ReactNode;
  as?: "section" | "div" | "article";
}) {
  return (
    <Tag className={cn("bg-surface border-line shadow-panel rounded-lg border", className)}>
      {children}
    </Tag>
  );
}

export { Panel as Surface };
