import clsx from "clsx";
import React from "react";

export interface LabelProps extends React.LabelHTMLAttributes<HTMLLabelElement> {
  variant?: "dim" | "mute" | "accent";
  size?: "xs" | "sm";
  tracking?: "normal" | "wide" | "wider";
}

export function Label({
  children,
  variant = "dim",
  size = "xs",
  className,
  tracking = "wide",
  ...props
}: LabelProps) {
  const variants = {
    dim: "text-textdim",
    mute: "text-textmute",
    accent: "text-accent",
  };

  const sizes = {
    xs: "text-[9px]",
    sm: "text-[10px]",
  };

  const trackings = {
    normal: "tracking-normal",
    wide: "tracking-[0.9px]",
    wider: "tracking-[1.4px]",
  };

  return (
    <label
      {...props}
      className={clsx(
        "uppercase font-semibold select-none",
        variants[variant],
        sizes[size],
        trackings[tracking],
        className,
      )}
    >
      {children}
    </label>
  );
}
