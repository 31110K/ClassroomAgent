import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDateTime(value?: string | null): string {
  if (!value || !value.trim()) return "No deadline";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(d);
}

export function formatShortDate(value?: string | null): string {
  if (!value || !value.trim()) return "No deadline";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(d);
}

export function formatRiskScore(score?: number | null): string {
  if (score === null || score === undefined) return "N/A";
  return `${Math.round(score * 100)}%`;
}

export function formatPriority(priority?: string | null): string {
  if (!priority) return "Unassigned";
  return priority.charAt(0).toUpperCase() + priority.slice(1).toLowerCase();
}

export function formatStatusLabel(status?: string | null): string {
  if (!status) return "Pending";
  return status
    .split("_")
    .map((s) => s.charAt(0).toUpperCase() + s.slice(1))
    .join(" ");
}
