import * as React from "react";
import type { ChartSlot } from "@/types/charts";
import type { SchemaColumn } from "@/types/schema";

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "outline" | "ghost" | "danger" | "pagination";
  size?: "sm" | "md" | "lg" | "icon" | "square";
  isLoading?: boolean;
}

export interface BadgeProps {
  children: React.ReactNode;
  variant?: "muted" | "accent" | "danger" | "success" | "indigo";
  className?: string;
}

export interface LabelProps {
  children: React.ReactNode;
  variant?: "dim" | "mute" | "accent";
  size?: "xs" | "sm";
  className?: string;
  tracking?: "normal" | "wide" | "wider";
}

export interface InlineChipProps {
  column: SchemaColumn;
  cellId: string;
  onAssign?: () => void;
}

export interface MultiSelectProps {
  label: string;
  options: string[];
  selected: string[];
  onChange: (vals: string[]) => void;
  placeholder?: string;
}

export interface SlotProps {
  cellId: string;
  slot: ChartSlot;
}

export interface SimpleTooltipProps {
  content: React.ReactNode;
  children: React.ReactNode;
  side?: "top" | "right" | "bottom" | "left";
}
