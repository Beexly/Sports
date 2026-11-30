/**
 * When a sealed member packet stops being a pre-kickoff packet.
 *
 * The bundled Sovereign slate is a PRE-KICKOFF artifact: it is compiled before
 * a game and sold as the packet for that game. Once that game has kicked off
 * the packet is history, not inventory, and the surface that renders it must
 * say so. Before this module /picks kept advertising the Black Friday packet
 * ("Pre-kickoff receipt ... 5/5 verification gates passed") on Saturday, hours
 * after DEN @ PIT had finished, while /pricing on the same site had already
 * labelled that door "Closed · Thanksgiving & Black Friday Completed". Two
 * surfaces disagreeing about whether a window is open is the reader's proof
 * that one of them is lying.
 *
 * Kickoffs come from the same schedule table that drives the pack windows
 * (lib/packages/current-slate-meta.ts), so this gate cannot drift from the
 * checkout gate.
 *
 * Known conservative bound: a Sunday game is gated on the slate's first Sunday
 * kickoff, not its own. A 4:25pm ET game therefore reads as kicked off from
 * 1:00pm ET onward. That direction is deliberate - the packet leaves the page
 * early rather than being advertised as live into a game that already started.
 */

import { resolveActiveNflSlate } from "@/lib/packages/current-slate-meta";

export type SealedPacketState = "PRE_KICKOFF" | "KICKED_OFF";

/** "DEN @ PIT (Black Friday)" -> "DEN @ PIT" */
export function normalizeMatchup(matchup: string): string {
  return matchup
    .replace(/\([^)]*\)/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .toUpperCase();
}

/**
 * The kickoff this sealed packet is bound to, or null when the schedule has no
 * kickoff for it (then the packet is treated as live, which is the same
 * fail-open the pack windows use).
 */
export function sealedPacketKickoffIso(
  primaryMatchup: string,
  now: Date = new Date(),
): string | null {
  const target = normalizeMatchup(primaryMatchup);
  if (!target) return null;

  const active = resolveActiveNflSlate(now);
  const tnf = active.tnfMatchup ? normalizeMatchup(active.tnfMatchup) : "";
  if (tnf && tnf === target) return active.tnfKickoffIso ?? null;

  const mnf = active.mnfMatchup ? normalizeMatchup(active.mnfMatchup) : "";
  if (mnf && mnf === target) return active.mnfKickoffIso ?? null;

  return active.sundayKickoffIso ?? null;
}

export function sealedPacketState(
  primaryMatchup: string,
  now: Date = new Date(),
): SealedPacketState {
  const kickoffIso = sealedPacketKickoffIso(primaryMatchup, now);
  if (!kickoffIso) return "PRE_KICKOFF";
  const kickoffMs = Date.parse(kickoffIso);
  if (!Number.isFinite(kickoffMs)) return "PRE_KICKOFF";
  return now.getTime() >= kickoffMs ? "KICKED_OFF" : "PRE_KICKOFF";
}

/**
 * True while the active slate still has a game window ahead of `now`.
 *
 * A Sunday & MNF packet reads as KICKED_OFF from the first Sunday kickoff, but
 * the late Sunday window and Monday night are still to play. Surfaces use this
 * to say "early games underway" instead of calling the whole packet complete
 * at 1:00pm ET while most of the slate has not kicked off.
 */
export function slateHasLaterWindows(now: Date = new Date()): boolean {
  const active = resolveActiveNflSlate(now);
  const lastIso = active.mnfKickoffIso ?? active.sundayKickoffIso ?? null;
  if (!lastIso) return false;
  const lastMs = Date.parse(lastIso);
  return Number.isFinite(lastMs) && now.getTime() < lastMs;
}

/** True while the active slate's Monday-night kickoff is still in the future. */
export function slateHasMnfAhead(now: Date = new Date()): boolean {
  const iso = resolveActiveNflSlate(now).mnfKickoffIso ?? null;
  if (!iso) return false;
  const ms = Date.parse(iso);
  return Number.isFinite(ms) && now.getTime() < ms;
}

/**
 * Reader-facing copy for a sealed packet whose own game has kicked off while the
 * active slate still has a window ahead (`slateHasLaterWindows`).
 *
 * It names only the window that is genuinely still ahead of `now`. The /picks
 * blurb this replaces hard-coded "the late Sunday window and Monday night are
 * still ahead" and kept printing it at 7:42pm ET on Nov 29, after the 4:05/4:25
 * pm ET late games had already kicked off and finished - a forward-looking claim
 * a reader disproves by checking the clock, the same honesty class as the
 * count-cap and banner defects before it.
 */
export function sealedPacketInProgressCopy(now: Date = new Date()): string {
  const upcoming = slateHasMnfAhead(now)
    ? "Monday night is still ahead."
    : "No further games remain on this slate.";
  return `Games that have kicked off are locked as sealed. ${upcoming}`;
}