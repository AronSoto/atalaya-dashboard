import type { ReactNode } from "react";
import { InfoTip } from "@/components/ui/info-tip";
import { cn } from "@/lib/utils";

/* Cabecera de panel */
export function SectionHeader({
  title,
  tip,
  meta,
  action,
  className,
}: {
  title: string;
  tip?: string;
  meta?: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("border-line flex items-center gap-2.5 border-b px-4 py-3", className)}>
      <h3 className="text-ink text-base font-semibold tracking-[-0.008em]">{title}</h3>
      {tip && <InfoTip text={tip} label={`Qué muestra ${title}`} />}
      {meta && <span className="text-ink-3 text-xs">{meta}</span>}
      {action && <div className="ml-auto flex items-center gap-2">{action}</div>}
    </div>
  );
}
