import clsx from "clsx";

export interface PageBtnProps {
  label: string;
  title: string;
  onClick: () => void;
  disabled: boolean;
}

export function PageBtn({ label, title, onClick, disabled }: PageBtnProps) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      title={title}
      aria-label={title}
      className={clsx(
        "w-7 h-7 inline-flex items-center justify-center rounded-md text-[14px]",
        "border bg-panel transition-colors",
        disabled
          ? "text-textmute border-border opacity-40 cursor-not-allowed"
          : "text-text border-border hover:bg-accent50 hover:border-accent hover:text-accent",
      )}
    >
      {label}
    </button>
  );
}
