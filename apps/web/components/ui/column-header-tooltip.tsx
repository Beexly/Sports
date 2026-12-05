import React from "react";

export interface ColumnHeaderTooltipProps {
  readonly label: string;
  readonly tip: string;
  readonly align?: "left" | "center" | "right";
  readonly tooltipAlign?: "left" | "center" | "right";
  readonly className?: string;
}

/**
 * Accessible table column header with native title fallback plus a styled FIELD
 * hover/focus popover that opens downward so sticky table headers never clip it.
 */
export function ColumnHeaderTooltip({
  label,
  tip,
  align = "left",
  tooltipAlign = "center",
  className = "",
}: ColumnHeaderTooltipProps) {
  const thAlign =
    align === "right" ? "text-right" : align === "center" ? "text-center" : "text-left";
  const popPosition =
    tooltipAlign === "left"
      ? "left-0"
      : tooltipAlign === "right"
        ? "right-0"
        : "left-1/2 -translate-x-1/2";

  return (
    <th scope="col" title={tip} className={`${thAlign} ${className}`}>
      <span
        tabIndex={0}
        aria-label={`${label}: ${tip}`}
        className="group relative inline-flex cursor-help items-center gap-1 border-b border-dotted border-current/50 pb-0.5 focus-visible:rounded-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-plasma"
      >
        <span>{label}</span>
        <span
          role="tooltip"
          className={`pointer-events-none invisible absolute top-full z-30 mt-2 w-60 whitespace-normal rounded-lg border border-mineral-hi bg-[#0D0F14] px-3 py-2 text-left font-sans text-xs font-normal normal-case leading-5 tracking-normal text-[#EDE8E0] opacity-0 shadow-xl transition-opacity duration-150 group-hover:visible group-hover:opacity-100 group-focus:visible group-focus:opacity-100 group-focus-within:visible group-focus-within:opacity-100 ${popPosition}`}
        >
          <span className="block font-semibold text-[#EDE8E0]">{label}</span>
          <span className="mt-0.5 block text-[#C4BFB6]">{tip}</span>
        </span>
      </span>
    </th>
  );
}
