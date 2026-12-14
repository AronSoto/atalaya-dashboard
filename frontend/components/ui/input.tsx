import type { InputHTMLAttributes, ReactNode } from "react";
import { cn } from "@/lib/utils";

export function Input({
  className,
  icon,
  invalid = false,
  ...props
}: InputHTMLAttributes<HTMLInputElement> & {
  icon?: ReactNode;
  invalid?: boolean;
}) {
  const field = (
    <input
      aria-invalid={invalid || undefined}
      className={cn(
        "bg-surface text-ink placeholder:text-ink-3",
        "h-9.5 w-full rounded-md border px-3 text-sm",
        "transition-[border-color,box-shadow] duration-150 outline-none",
        invalid
          ? "border-bad focus:border-bad focus:ring-bad/25 focus:ring-2"
          : "border-line-strong hover:border-ink focus:border-ink focus:ring-ink/15 focus:ring-2",
        "disabled:bg-surface-2 disabled:text-ink-3 disabled:cursor-not-allowed",
        icon && "pl-9",
        className,
      )}
      {...props}
    />
  );

  if (!icon) return field;
  return (
    <div className="group relative">
      <span className="text-ink-3 group-focus-within:text-ink pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 transition-colors">
        {icon}
      </span>
      {field}
    </div>
  );
}
