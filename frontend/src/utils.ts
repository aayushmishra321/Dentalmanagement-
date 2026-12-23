import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
export function humanize(text: string) {
  return text.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
}
