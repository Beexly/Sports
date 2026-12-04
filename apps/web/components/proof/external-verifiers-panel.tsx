import React from "react";
import type { ExternalVerifierConfig } from "@/lib/ledger/external-verifiers";
import { getActiveExternalVerifiers } from "@/lib/ledger/external-verifiers";

export interface ExternalVerifiersPanelProps {
  readonly verifiers?: readonly ExternalVerifierConfig[];
}

export function ExternalVerifiersPanel({
  verifiers,
}: ExternalVerifiersPanelProps): JSX.Element | null {
  const candidates = verifiers ?? getActiveExternalVerifiers();
  const active = candidates.filter(
    (v) => v.status === "active" && Boolean(v.profileUrl),
  );

  // Honest-0 guard: never display external verification badges until real profile URLs are claimed.
  if (active.length === 0) {
    return null;
  }

  return (
    <section
      className="mt-10 surface-card p-6 sm:p-8"
      data-testid="external-verifiers-panel"
      aria-labelledby="external-verifiers-heading"
    >
      <div className="font-mono text-[10px] uppercase tracking-[0.2em] text-ion-2">
        Independent Pre-Kickoff Monitors &amp; Leaderboards
      </div>
      <h2
        id="external-verifiers-heading"
        className="mt-2 font-display text-2xl uppercase tracking-tight text-ion-white"
      >
        Independently Tracked On
      </h2>
      <p className="mt-2 max-w-3xl text-sm leading-relaxed text-ion-2">
        Third-party sportsbooks monitors and computer-model leaderboards listed
        below timestamp selections independently ahead of kickoff. Paid member
        boards stay concealed until game start.
      </p>

      <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {active.map((verifier) => (
          <article
            key={verifier.id}
            className="flex flex-col justify-between rounded border border-mineral bg-eclipse/60 p-4"
            data-testid={`external-verifier-card-${verifier.id}`}
          >
            <div>
              <div className="flex items-center justify-between gap-2">
                <h3 className="font-display text-lg uppercase tracking-tight text-ion-white">
                  {verifier.name}
                </h3>
                <span className="rounded border border-verify/40 bg-verify/10 px-2 py-0.5 font-mono text-[10px] uppercase text-verify">
                  {verifier.hidesPicksUntilKickoff
                    ? "Hidden until kickoff"
                    : "Free showcase only"}
                </span>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-ion-2">
                {verifier.scopeLabel}
              </p>
            </div>
            <div className="mt-4">
              <a
                href={verifier.profileUrl ?? "#"}
                target="_blank"
                rel="noopener noreferrer"
                className="text-xs font-semibold text-orbital-cyan hover:text-ion-white"
              >
                View public record -&gt;
              </a>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
