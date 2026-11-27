import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium transition-colors",
  {
    variants: {
      variant: {
        default: "border-transparent bg-primary/10 text-primary",
        secondary: "border-transparent bg-secondary text-secondary-foreground",
        outline: "border-border text-foreground",
        success: "border-emerald-500/20 bg-emerald-500/10 text-emerald-700 dark:text-emerald-400",
        warning: "border-amber-500/20 bg-amber-500/10 text-amber-700 dark:text-amber-400",
        danger: "border-red-500/20 bg-red-500/10 text-red-700 dark:text-red-400",
        info: "border-blue-500/20 bg-blue-500/10 text-blue-700 dark:text-blue-400",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <div className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export function StatusBadge({ status }: { status?: string | null }) {
  const s = (status || "pending").toLowerCase();
  if (s === "completed") return <Badge variant="success">Completed</Badge>;
  if (s === "in_progress") return <Badge variant="info">In Progress</Badge>;
  if (s === "planned") return <Badge variant="warning">Planned</Badge>;
  return <Badge variant="secondary">Pending</Badge>;
}

export function PriorityBadge({ priority }: { priority?: string | null }) {
  const p = (priority || "").toLowerCase();
  if (p === "high") return <Badge variant="danger">High</Badge>;
  if (p === "medium") return <Badge variant="warning">Medium</Badge>;
  if (p === "low") return <Badge variant="outline">Low</Badge>;
  return <Badge variant="secondary">Unassigned</Badge>;
}
