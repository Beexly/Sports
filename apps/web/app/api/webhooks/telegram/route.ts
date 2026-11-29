import { createHash, timingSafeEqual } from "node:crypto";
import { NextResponse } from "next/server";
import { sendTelegramMessage } from "@/lib/integrations/telegram";
import { LIVE_PACKAGE_CATALOG } from "@/lib/packages/catalog";
import { applyStorefrontPackCopy } from "@/lib/packages/slate-aware-copy";
import {
  LIVE_SLATE_COACH_WRITEUPS,
  LIVE_WEEK8_2026_BOARD,
  getActiveUpcomingWriteups,
} from "@/lib/writeups/coach-writeup-engine";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";
import { loadVerifiedMemberSniperCard } from "@/lib/packages/member-sniper-card-server";
import { loadMember360Bundle } from "@/lib/engine/engine-live-bridge";
import { verifyPackagePurchase } from "@/lib/packages/verify-purchase";

/**
 * Server-side verified Telegram buyer chat ledger.
 * A chatId is ONLY added here after passing `verifyPackagePurchase` via `/unlock <token>`.
 */
const VERIFIED_VIP_CHAT_IDS = new Set<string>();

export function isTelegramChatUnlocked(chatId: string): boolean {
  return VERIFIED_VIP_CHAT_IDS.has(String(chatId));
}

function constantTimeDigestEquals(a: string, b: string): boolean {
  const digestA = createHash("sha256").update(a, "utf8").digest();
  const digestB = createHash("sha256").update(b, "utf8").digest();
  return timingSafeEqual(digestA, digestB);
}

export async function POST(req: Request) {
  const configuredSecret = process.env["TELEGRAM_WEBHOOK_SECRET"]?.trim();
  if (!configuredSecret) {
    return NextResponse.json(
      { ok: false, error: "TELEGRAM_WEBHOOK_SECRET is not configured." },
      { status: 503 },
    );
  }

  const secretHeader = (req.headers.get("x-telegram-bot-api-secret-token") ?? "").trim();
  if (!secretHeader || !constantTimeDigestEquals(secretHeader, configuredSecret)) {
    return NextResponse.json(
      { ok: false, error: "Invalid Telegram webhook secret token." },
      { status: 401 },
    );
  }

  try {
    const update = await req.json().catch(() => ({}));
    const message = update.message || update.edited_message;

    if (!message || !message.chat || !message.text) {
      return NextResponse.json({ ok: true, note: "No text message in update." });
    }

    const chatId = String(message.chat.id);
    const text = message.text.trim();
    const [command, ...args] = text.split(/\s+/);
    const cleanCmd = (command || "").toLowerCase();
    const vipUnlocked = isTelegramChatUnlocked(chatId);

    let reply = "";

    switch (cleanCmd) {
      case "/start": {
        const slateMeta = getActiveSlateMeta();
        reply = [
          `[GSE] *Welcome to Galaxy Sports Edge Intelligence Bot*`,
          `Active Slate: *${slateMeta.slateLabel}* (${slateMeta.matchupsSummary})`,
          ``,
          `*Available Commands:*`,
          `- \`/vip\` -- Active ${slateMeta.slateLabel} Full Member Desk (VIP Only)`,
          `- \`/picks\` -- Game Environment & Pace Teaser (VIP: Official Side & Total Calls)`,
          `- \`/props\` -- Target Concentration Teaser (VIP: Exact Prop Lines & Directions)`,
          `- \`/parlays\` -- Correlated SGP Edge Summary (VIP: Full Multi-Leg Tickets)`,
          `- \`/dfs\` -- Slate Ownership & Stack Thesis (VIP: Captain, Cash Core & GPP Stacks)`,
          `- \`/packages\` -- Purchase Galaxy Picks`,
          `- \`/unlock <sessionId | whopToken>\` -- Verify purchase & unlock VIP picks in this chat`,
          ``,
          `Status: ${vipUnlocked ? "[UNLOCKED] *VIP UNLOCKED*" : "[LOCKED] *FREE TEASER TIER (Use /packages or /unlock)*"}`,
        ].join("\n");
        break;
      }

      case "/vip": {
        const slateMeta = getActiveSlateMeta();
        const activeWriteups = getActiveUpcomingWriteups();
        if (!vipUnlocked) {
          const teaserList = activeWriteups.slice(0, 6).map((w) =>
            [
              `*${w.matchup}* (${w.windowSlot})`,
              `- Tempo: ${w.paceOfPlay.neutralSecPerSnap}s/snap | ${w.schemeMatchup.coverageShell}`,
              `- [LOCKED -- Official Side, Total, 360 Props & SGP Calls]`,
            ].join("\n"),
          ).join("\n\n");
          reply = [
            `[LOCKED] *${slateMeta.slateLabel} VIP Slate Preview*`,
            ``,
            teaserList || `Active slate: ${slateMeta.matchupsSummary}`,
            ``,
            `*Unlock Full VIP Access:*`,
            `https://www.galaxysportsedge.com/packages`,
          ].join("\n");
        } else {
          const sniper = loadVerifiedMemberSniperCard(true);
          const bundle360 = loadMember360Bundle(true);
          const vipList = activeWriteups.slice(0, 11).map((w) =>
            [
              `*${w.matchup}* (${w.windowSlot})`,
              `- Side: *${w.sideTotalCall.sideSelection}* (Conf: *${w.sideTotalCall.sideConfidence}*, Decision: ${w.sideTotalCall.sideDecision})`,
              `- Total: *${w.sideTotalCall.totalSelection}* (Conf: *${w.sideTotalCall.totalConfidence}*, Decision: ${w.sideTotalCall.totalDecision})`,
              `- Notes: ${w.schemeMatchup.coverageShell}`,
            ].join("\n"),
          ).join("\n\n");
          const sniperSummary =
            sniper.sniperPlays.length > 0
              ? sniper.sniperPlays
                  .map((p) => `- ${p.matchup}: *${p.selection}* (${p.confidence})`)
                  .join("\n")
              : `- Stage-5 Sniper status: PASS (no forced action; ${bundle360 ? `${bundle360.propsHighlights.length} prop highlights & ${bundle360.dfsLineups.length} DFS lineups live` : "full matchup dossier active"})`;
          reply = [
            `[UNLOCKED] *VIP UNLOCKED -- ${slateMeta.slateLabel} (${activeWriteups.length} Games)*`,
            ``,
            `*Sniper Card Summary:*`,
            sniperSummary,
            ``,
            vipList,
          ].join("\n");
        }
        break;
      }

      case "/picks": {
        if (!vipUnlocked) {
          const teaserList = LIVE_WEEK8_2026_BOARD.slice(0, 6).map((w) =>
            [
              `*${w.matchup}* (${w.windowSlot})`,
              `- Posted: *${w.postedDetails}* | Total *${w.postedTotal}*`,
              `- [LOCKED -- Official Side & Total Calls]`,
            ].join("\n"),
          ).join("\n\n");
          reply = [
            `[LOCKED] *Live Slate Game Environment Teaser (LOCKED)*`,
            ``,
            teaserList,
            ``,
            `*Unlock Official Calibrated Picks:*`,
            `https://www.galaxysportsedge.com/packages`,
          ].join("\n");
        } else {
          const vipList = LIVE_SLATE_COACH_WRITEUPS.slice(0, 6).map((w) =>
            [
              `*${w.matchup}* (${w.windowSlot})`,
              `- Official Side: *${w.sideTotalCall.sideSelection}* (Conf: *${w.sideTotalCall.sideConfidence}*, +${(w.sideTotalCall.sideExpectedClv * 100).toFixed(1)} pts CLV)`,
              `- Official Total: *${w.sideTotalCall.totalSelection}* (Conf: *${w.sideTotalCall.totalConfidence}*, +${(w.sideTotalCall.totalExpectedClv * 100).toFixed(1)} pts CLV)`,
              `- Pace & Scheme: ${w.paceOfPlay.neutralSecPerSnap}s/snap | ${w.schemeMatchup.coverageShell}`,
            ].join("\n"),
          ).join("\n\n");
          reply = [
            `[UNLOCKED] *VIP UNLOCKED -- Official Live Slate Game Picks*`,
            ``,
            vipList,
          ].join("\n");
        }
        break;
      }

      case "/props": {
        if (!vipUnlocked) {
          reply = [
            `[LOCKED] *Live Slate Player Props Teaser (LOCKED)*`,
            `- Calibrated Receiving, Rushing & Passing Props across Active ${getActiveSlateMeta().slateLabel} Games`,
            `- [LOCKED -- Verify with /unlock or purchase at https://www.galaxysportsedge.com/packages]`,
          ].join("\n");
        } else {
          const activeWriteups = getActiveUpcomingWriteups();
          const bundle360 = loadMember360Bundle(true);
          const propLines = activeWriteups
            .filter((w) => w.topProps.length > 0)
            .slice(0, 5)
            .map((w) => {
              const p = w.topProps[0]!;
              return `- *${w.matchup}*: *${p.playerName} ${p.side} ${p.line} ${p.propType}* (Conf: *${p.confidence}*) -- ${p.nEffTargetNotes}`;
            });
          const bundlePropLines =
            propLines.length > 0
              ? propLines
              : (bundle360?.propsHighlights ?? []).slice(0, 5).map((item) => {
                  const player = String(item.player ?? item.playerName ?? item.matchup ?? "Prop");
                  const market = String(item.market ?? item.propType ?? "");
                  const side = String(item.side ?? item.selection ?? "");
                  const line = item.line !== undefined ? String(item.line) : "";
                  const conf = String(item.confidence ?? "65/100");
                  return `- *${player}* ${side} ${line} ${market} (Conf: *${conf}*)`.trim();
                });
          reply = [
            `[UNLOCKED] *VIP UNLOCKED -- ${getActiveSlateMeta().slateLabel} Player Props*`,
            ``,
            bundlePropLines.length > 0
              ? bundlePropLines.join("\n")
              : `- Full 360 props board is available on https://www.galaxysportsedge.com/packages/sunday-full-slate-pack`,
          ].join("\n");
        }
        break;
      }

      case "/parlays":
      case "/dfs": {
        if (!vipUnlocked) {
          reply = [
            `[LOCKED] *LOCKED -- Verify purchase with /unlock or at https://www.galaxysportsedge.com/packages*`,
          ].join("\n");
        } else {
          const activeWriteups = getActiveUpcomingWriteups();
          const bundle360 = loadMember360Bundle(true);
          const lead = activeWriteups[0];
          const sgpCount = bundle360?.correlatedSgps.length ?? 0;
          const parlayCount = bundle360?.crossGameParlays.length ?? 0;
          const dfsCount = bundle360?.dfsLineups.length ?? 0;
          reply = [
            `[UNLOCKED] *VIP UNLOCKED -- ${getActiveSlateMeta().slateLabel} SGP & DFS Dossier*`,
            lead
              ? `- Lead Slate Matchup: ${lead.matchup} (${lead.correlatedSgpTicket.title})`
              : `- Active Slate: ${getActiveSlateMeta().matchupsSummary}`,
            `- Correlated SGPs: ${sgpCount} | Cross-Game Parlays: ${parlayCount} | DK DFS Lineups: ${dfsCount}`,
            lead && lead.dfsStacks.captainPicks.length > 0
              ? `- Captain: ${lead.dfsStacks.captainPicks.map((c) => c.player).join(", ")}`
              : `- Full interactive DFS & SGP board: https://www.galaxysportsedge.com/packages/sunday-full-slate-pack`,
          ].join("\n");
        }
        break;
      }

      case "/packages": {
        const packageList = applyStorefrontPackCopy(LIVE_PACKAGE_CATALOG).map((p) => {
          const price = (p.standardPriceCents / 100).toFixed(2);
          return `- *${p.title}* ($${price})\n  ${p.description}\n  https://www.galaxysportsedge.com/packages/${p.slug}`;
        }).join("\n\n");

        reply = [
          `*Available Galaxy Picks:*`,
          ``,
          packageList,
        ].join("\n");
        break;
      }

      case "/unlock": {
        const token = args[0];
        if (!token) {
          reply = `Please provide a paid Stripe Session ID or Whop Token:\nUsage: \`/unlock <stripe_session_id_or_whop_token>\``;
          break;
        }

        const check = await verifyPackagePurchase({
          sessionId: token.startsWith("cs_") ? token : null,
          whopToken: !token.startsWith("cs_") ? token : null,
        });

        if (check.authorized) {
          VERIFIED_VIP_CHAT_IDS.add(chatId);
          reply = [
            `[UNLOCKED] *VIP Access Verified (${check.authSource.toUpperCase()})!*`,
            `Your chat is now unlocked. Type \`/vip\`, \`/picks\`, \`/props\`, \`/parlays\`, or \`/dfs\` to view all unlocked plays directly in this chat, or open on web:`,
            `https://www.galaxysportsedge.com/packages/sunday-full-slate-pack?session_id=${encodeURIComponent(token)}`,
          ].join("\n");
        } else {
          reply = `Token or Session ID could not be verified as paid. Complete checkout at https://www.galaxysportsedge.com/packages first.`;
        }
        break;
      }

      default: {
        reply = `Unknown command. Type \`/start\` to view available GSE commands.`;
        break;
      }
    }

    const result = await sendTelegramMessage(chatId, reply);

    return NextResponse.json({
      ok: true,
      command: cleanCmd,
      vipUnlocked: isTelegramChatUnlocked(chatId),
      delivered: result.ok,
      messageId: result.messageId,
      previewReply: reply,
    });
  } catch (error) {
    return NextResponse.json(
      { ok: false, error: error instanceof Error ? error.message : "Telegram webhook error" },
      { status: 500 },
    );
  }
}
