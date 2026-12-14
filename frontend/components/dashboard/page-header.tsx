import type { ReactNode } from "react";

export function PageHeader({
  title,
  summary,
  actions,
}: {
  title: string;
  summary?: ReactNode;
  actions?: ReactNode;
}) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
      <div className="min-w-0">
        <h1 className="text-ink text-xl font-semibold tracking-[-0.028em]">{title}</h1>
        {summary && <p className="text-ink-2 mt-1.5 max-w-[68ch] text-sm">{summary}</p>}
      </div>
      {actions && <div className="flex shrink-0 items-center gap-2">{actions}</div>}
    </header>
  );
}
