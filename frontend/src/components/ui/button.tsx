import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/utils";
import type { ComponentProps } from "react";

const variants = cva(
  "inline-flex items-center justify-center gap-2 rounded-lg text-sm font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-500 disabled:pointer-events-none disabled:opacity-50 cursor-pointer min-h-10 px-4 py-2",
  {
    variants: {
      variant: {
        default: "bg-[var(--primary)] text-white hover:opacity-90",
        outline:
          "border border-[var(--line)] bg-[var(--surface)] text-[var(--text)] hover:bg-[var(--soft)]",
        ghost: "text-[var(--text)] hover:bg-[var(--soft)]",
        destructive: "bg-red-700 text-white hover:bg-red-800",
      },
      size: {
        default: "",
        sm: "min-h-8 px-3 py-1.5",
        lg: "min-h-12 px-6",
        icon: "size-10 p-0",
      },
    },
    defaultVariants: { variant: "default", size: "default" },
  },
);
export function Button({
  className,
  variant,
  size,
  asChild = false,
  ...props
}: ComponentProps<"button"> &
  VariantProps<typeof variants> & { asChild?: boolean }) {
  const Component = asChild ? Slot : "button";
  return (
    <Component
      className={cn(variants({ variant, size }), className)}
      {...props}
    />
  );
}
