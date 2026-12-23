import type { ComponentProps } from "react";
import { cn } from "@/utils";
export function Card({ className, ...props }: ComponentProps<"section">) {
  return (
    <section
      className={cn(
        "rounded-2xl border border-[var(--line)] bg-[var(--surface)] shadow-[0_3px_16px_rgba(16,43,54,.04)] p-5 sm:p-6",
        className,
      )}
      {...props}
    />
  );
}
export function Badge({ className, ...props }: ComponentProps<"span">) {
  return (
    <span
      className={cn(
        "inline-flex rounded-full px-2.5 py-1 text-xs font-semibold bg-[var(--soft)] text-[var(--accent-text)]",
        className,
      )}
      {...props}
    />
  );
}
