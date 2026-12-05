"use client";

import React, { useEffect, useId, useState } from "react";
import { PartnerLinkDisclosure } from "@/components/ui/partner-link-disclosure";

export interface AffiliateOddsButtonProps {
  readonly bookSlug: string;
  readonly bookName: string;
  readonly label: string;
  readonly marketType: string;
  readonly isSelected?: boolean;
  readonly onSelect?: () => void;
  readonly isPartnerActive?: boolean;
  readonly partnerCode?: string | null;
  readonly bonusText?: string | null;
  readonly gameSlug?: string;
  readonly className?: string;
  readonly affiliateSlot?: string;
  readonly affiliateMarket?: string;
  readonly affiliatePlayer?: string;
  readonly affiliateOdds?: string | number;
  readonly title?: string;
}

export function AffiliateOddsButton({
  bookSlug,
  bookName,
  label,
  marketType,
  isSelected = false,
  onSelect,
  isPartnerActive = false,
  partnerCode = null,
  bonusText = null,
  gameSlug,
  className = "",
  affiliateSlot,
  affiliateMarket,
  affiliatePlayer,
  affiliateOdds,
  title,
}: AffiliateOddsButtonProps): JSX.Element {
  const disclosureId = useId();
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  useEffect(() => {
    if (!toastMessage) return undefined;
    const timer = window.setTimeout(() => {
      setToastMessage(null);
    }, 1500);
    return () => window.clearTimeout(timer);
  }, [toastMessage]);

  const baseClass = [
    "inline-flex items-center justify-between gap-2 rounded border px-3 py-2 font-mono text-xs transition-colors",
    isSelected
      ? "border-plasma bg-plasma/20 text-ion-white"
      : "border-mineral bg-carbon/80 text-ion-1 hover:border-plasma/60 hover:text-ion-white",
    className,
  ]
    .filter(Boolean)
    .join(" ");

  const dataAttrs = {
    ...(affiliateSlot ? { "data-affiliate-slot": affiliateSlot } : {}),
    ...(affiliateMarket !== undefined ? { "data-affiliate-market": affiliateMarket } : {}),
    ...(affiliatePlayer !== undefined ? { "data-affiliate-player": affiliatePlayer } : {}),
    ...(affiliateOdds !== undefined ? { "data-affiliate-odds": String(affiliateOdds) } : {}),
  };

  if (!isPartnerActive) {
    return (
      <button
        type="button"
        onClick={() => onSelect?.()}
        aria-pressed={isSelected}
        title={title}
        className={baseClass}
        data-testid={`odds-pill-${bookSlug}-${marketType.toLowerCase().replace(/\s+/g, "-")}`}
        {...dataAttrs}
      >
        <span className="text-[11px] text-ion-2">{bookName}</span>
        <span className="font-semibold tabular-nums text-ion-white">{label}</span>
      </button>
    );
  }

  const params = new URLSearchParams();
  params.set("market", marketType);
  if (gameSlug) params.set("game", gameSlug);
  const href = `/go/${encodeURIComponent(bookSlug)}?${params.toString()}`;

  const handlePartnerClick = (): void => {
    onSelect?.();
    if (
      partnerCode &&
      typeof navigator !== "undefined" &&
      navigator.clipboard &&
      typeof navigator.clipboard.writeText === "function"
    ) {
      void navigator.clipboard.writeText(partnerCode).catch(() => {});
    }
    const codePart = partnerCode ? `Partner code ${partnerCode} pre-applied & copied - ` : "";
    const bonusPart = bonusText ? ` ${bonusText}` : "";
    setToastMessage(`${codePart}opening ${bookName}${bonusPart}...`);
  };

  return (
    <div className="inline-flex flex-col items-start gap-1">
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => onSelect?.()}
          aria-pressed={isSelected}
          title={title}
          className={baseClass}
          {...dataAttrs}
        >
          <span className="text-[11px] text-ion-2">{bookName}</span>
          <span className="font-semibold tabular-nums text-ion-white">{label}</span>
        </button>
        <a
          href={href}
          target="_blank"
          rel="sponsored noopener noreferrer"
          aria-describedby={disclosureId}
          onClick={handlePartnerClick}
          className="rounded border border-verify/50 bg-verify/10 px-2.5 py-1.5 font-mono text-[10px] uppercase tracking-[0.12em] text-verify transition-colors hover:bg-verify/20"
        >
          Open {bookName}
        </a>
      </div>
      <PartnerLinkDisclosure id={disclosureId} />
      {toastMessage ? (
        <div
          role="status"
          aria-live="polite"
          data-testid="affiliate-copy-toast"
          className="rounded border border-plasma/50 bg-eclipse px-3 py-1.5 font-mono text-[11px] text-ion-white shadow-lg"
        >
          {toastMessage}
        </div>
      ) : null}
    </div>
  );
}
