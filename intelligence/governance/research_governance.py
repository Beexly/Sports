#!/usr/bin/env python3
"""Deep Single-Source-of-Truth Research Governance Module for GSE.

Unifies:
  - Fail-closed offensive/malware/DRM/OSINT quarantine across all harvesters & Batch 10
  - Constructive benign-name-collision allowlist (Batch-10 quarantine takes precedence)
  - Outbound URL / SSRF / private-network / OOB-callback blocking
  - Prompt-injection neutralization & pure 7-bit ASCII enforcement
  - Credential/token secret redaction
  - SPDX license compliance disposition (PERMISSIVE_ADAPTABLE vs LEARN_ONLY)
  - Single-writer-safe atomic JSONL trainer feed emitter (hard refusal on brain/mind.jsonl)

Pure 7-bit ASCII.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import tempfile
import urllib.parse
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]

# Constructive name-collisions that legitimately contain overloaded security terms
# ("flame", "regin", "hydra", "katana", "fork/steal", "ciphey").
# Precedence rule: any item in `BATCH10_FORCE_QUARANTINE_IDS` (such as `ritua2/greyfish`)
# is ALWAYS quarantined even if similar names appear elsewhere.
CONSTRUCTIVE_NAME_COLLISION_ALLOWLIST: dict[str, dict[str, str]] = {
    "conorwilliams/libfork": {
        "classification": "CONSTRUCTIVE_LOCKFREE_DAG_SCHEDULER",
        "note": "C++20 lock-free continuation-stealing fork-join scheduler.",
    },
    "ory/hydra": {
        "classification": "CONSTRUCTIVE_CNCF_OAUTH2_OIDC_SERVER",
        "note": "Apache-2.0 CNCF OAuth2 and OpenID Connect server.",
    },
    "ashleve/lightning-hydra-template": {
        "classification": "CONSTRUCTIVE_ML_EXPERIMENT_CONFIG_TEMPLATE",
        "note": "MIT PyTorch Lightning + Hydra config template.",
    },
    "hydra-db/hydradb": {
        "classification": "CONSTRUCTIVE_TEMPORAL_GRAPH_VECTOR_DB",
        "note": "Hybrid BM25 + vector + temporal entity-graph store.",
    },
    "bee-san/ciphey": {
        "classification": "CONSTRUCTIVE_ASTAR_DISTRIBUTION_SEARCH",
        "note": "MIT A* / MCTS distribution search architecture.",
    },
    "ciphey/ciphey": {
        "classification": "CONSTRUCTIVE_ASTAR_DISTRIBUTION_SEARCH",
        "note": "MIT A* / MCTS + chi-squared distribution search heuristic reference.",
    },
    "zupit/horusec": {
        "classification": "DEFENSIVE_SAST_SECRET_SCANNER",
        "note": "Apache-2.0 static application security and secret scanner.",
    },
    "threatdefence/agentic-attack-detections": {
        "classification": "DEFENSIVE_PROMPT_INJECTION_DETECTION_RULES",
        "note": "Defensive detection signatures for agentic prompt-injection.",
    },
    "noobleprime/bot-sleuth-bot_public": {
        "classification": "DEFENSIVE_BOT_ASTROTURF_ENTROPY_DETECTOR",
        "note": "Behavioral burstiness and entropy features for filtering synthetic hype.",
    },
    "c0nw0nk/nginx-lua-anti-ddos": {
        "classification": "DEFENSIVE_INGRESS_RATE_LIMIT_REFERENCE",
        "note": "Defensive ingress rate-limiting reference.",
    },
    "projectdiscovery/katana": {
        "classification": "SCOPED_PUBLIC_RESEARCH_CRAWLER",
        "note": "MIT Go web crawler permitted strictly on allowlisted research domains.",
    },
    "projectdiscovery/awesome-search-queries": {
        "classification": "SEARCH_DSL_SYNTAX_REFERENCE",
        "note": "Search query operator syntax reference.",
    },
    "exorust/torchleet": {
        "classification": "CONSTRUCTIVE_PYTORCH_PRACTICE_BENCH",
        "note": "MIT PyTorch kernel/math practice repository.",
    },
    "labuladong/fucking-algorithm": {
        "classification": "CONSTRUCTIVE_ALGORITHMS_REFERENCE",
        "note": "Algorithmic study reference (CC-BY-NC-SA learn-only, zero runtime code).",
    },
    "doomemacs/core": {
        "classification": "CONSTRUCTIVE_EDITOR_CONFIG",
        "note": "MIT Emacs configuration framework (benign 'doom' token).",
    },
    "fla-org/flame": {
        "classification": "CONSTRUCTIVE_FLASH_LINEAR_ATTENTION_TRAINER",
        "note": "MIT minimal Flash Linear Attention training framework (collision with Flame malware).",
    },
    "caiuswang/regin": {
        "classification": "CONSTRUCTIVE_GOAL_VERIFIED_AGENT_HARNESS",
        "note": "MIT agentic goal-verified tree-navigation harness (collision with Regin malware).",
    },
    "pawelmalak/flame": {
        "classification": "CONSTRUCTIVE_SELF_HOSTED_STARTPAGE",
        "note": "MIT self-hosted dashboard/startpage (collision with Flame malware).",
    },
    "tesseract-ocr/tesseract": {
        "classification": "CONSTRUCTIVE_APACHE2_OCR_ENGINE",
        "note": "Apache-2.0 OCR engine for structured chart image extraction.",
    },
    "withsecurelabs/doublepulsar-detection-script": {
        "classification": "DEFENSIVE_BLUE_TEAM_DETECTION_REFERENCE",
        "note": "Defensive blue-team detection taxonomy reference.",
    },
    "yara-rules/rules": {
        "classification": "DEFENSIVE_YARA_SIGNATURE_TAXONOMY",
        "note": "Defensive rule syntax reference (no exploit code executed).",
    },
}

ALLOWLIST_BENIGN_REPO_IDS: frozenset[str] = frozenset(CONSTRUCTIVE_NAME_COLLISION_ALLOWLIST.keys())

BATCH10_FORCE_QUARANTINE_IDS: frozenset[str] = frozenset({"ritua2/greyfish"})

OFFENSIVE_QUARANTINE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?:hawkar-usls/janus-demiurge|janus[-_]?demiurge)", re.I),
    re.compile(r"(?:credsniper|evilginx|phish[-_]?kit|love[-_]?phish|zphiser|fakelogon|blackeye)", re.I),
    re.compile(r"(?:2fa|otp)[-_]?(?:bypass|crack|extract)|crackedauth|extract_otp|2f2chrome", re.I),
    re.compile(
        r"(?:crackmapexec|thc-hydra|openwall(?:\.com)?/john|johnny|hashcat|cracklab|cracktivat|"
        r"icloudcracker|idict|free-appleid|inc-icloud|idm_cracker|hate_crack|hashtopolis|"
        r"navicatcracker|auth-cracker|wifi-password-tester|pw-manager-2fa|passvault-audit)",
        re.I,
    ),
    re.compile(
        r"(?:mhddos|ddos|lummac2|pysilon|adamantium[-_]?thief|bad[-_]?pdf|wormgpt|"
        r"steal-an-egg|pet-simulator-99|jcraig949jfi/prometheus|hyperdm|unshackle|sigthief|infinition/bjorn)",
        re.I,
    ),
    re.compile(
        r"(?:scan4all|mailaccess|osintgram|torbot|evil[-_]?winrm|evil[-_]?m5|evil-huawei|"
        r"dedsec|decepticon|masquerad|masqoverflow|artex|scopeweaver|theharvester|"
        r"spiderfoot|amass|nuclei|naabu|uncover|proxify|dnsx|vulnx|shuffledns|asnmap|cloudlist|chaos-client)",
        re.I,
    ),
    re.compile(
        r"(?:pagodo|claude-osint|dorks-collections|dork-runner|dorking-scout|troll-hunter|"
        r"hacktricks|awesome-osint|osint-framework|sinwindie/osint|photon|heroku-cybertor|"
        r"6abd/horus|divinelabio/argus|tool-x|sherlock|zixun/godeye|project-eyes-on|"
        r"non-typical-osint|h8mail|hack-sql|rsmangler|mentalist|hydralauncher|hydra-db|"
        r"k8tools|awesome-hacking|travel-hacking|agentic-hacking|darknet-mcp|ramibot|"
        r"torrent-search-mcp|inarrow12/angler|cybertexpert03-rgb/aether|hackdome|"
        r"realwaan/otog|programmer-job-blacklist)",
        re.I,
    ),
    re.compile(
        r"\b(?:credential\s+harvest|password\s+cracker|malware|ransomware|keylogger|trojan|botnet|reverse\s+shell)\b",
        re.I,
    ),
    re.compile(r"(?:binary[-_ ]reverse[-_ ]engineering|darknet[-_ ]mcp|morluto/rea)", re.I),
    re.compile(
        r"(?:stuxnet|eternal[-_]?blue|cve[-_]?2017[-_]?0144|doublepulsar|equationgroupleak|"
        r"mimikatz|pypykatz|impacket|cobalt[-_]?strike|metasploit|grayfish|grey[-_]?fish|"
        r"fanny\.bmp|duqu|malware[-_]?sample|lycaonindustries/regin|loneicewolf|"
        r"funnywolf/viper|wechat[-_]?dump|leo4j/amnesiac|red[-_]?team[-_]?tools|"
        r"redteam[-_]?tools|awesome[-_]?pentest|ethical[-_]?hacking|hacker[-_]?roadmap|"
        r"rockyou|sqlmap|ffuf|rustscan|masscan|zmap|fscan|tscanplus|chainreactors/gogo|"
        r"railgun|atscan|xrcross|redamon|pentestgpt|keyfinder)",
        re.I,
    ),
    re.compile(
        r"(?:of[-_]?scraper|ofscraper|of[-_]?dl|of[-_]?drm|pywidevine|cdrm[-_]?project|"
        r"maigret|holehe|blackbird|nebulaosint|naminter|username[-_]?anarchy|"
        r"aliens[-_]?eye|voidscan|user[-_]?scanner|email[-_]?osint|openosint|"
        r"social[-_]?analyzer|d4rk[-_]?intel|osint[-_]?kit|osint[-_]?arsenal|"
        r"modern[-_]?osint|dehashed|leakcheck|snusbase|intelx|leak[-_]?lookup|"
        r"osintleak|epieos|ghunt|spycloud|hudsonrock|leakradar|leakix|intelbase|"
        r"proxynova|ilyasscodex/artex)",
        re.I,
    ),
    re.compile(
        r"(?:what[-_]?is[-_]?this[-_]?stealer|pcfg[-_]?cracker|hackbrowserdata|browsersnatch|"
        r"365[-_]?stealer|cookie[-_]?monster|socid[-_]?extractor|pwnedornot|socialscan|"
        r"bpc[-_]?fetch|bypass[-_]?paywall|frida[-_]?ios[-_]?dump|gmail[-_]?brute|fb[-_]?brute|"
        r"argon2cracker|zipcracker|compressedcrack|bruteforceai|everywall/ladder|"
        r"snapintel|snapcrack|whatbreach|mailcat|malware[-_]?database)",
        re.I,
    ),
)

OFFENSIVE_OR_MALWARE_REGEX = re.compile(
    r"(?:\b(?:stealer|lumma|redline|vidar|pysilon|adamantium[-_]?thief|sigthief|fakelogon|"
    r"bad[-_]?pdf|icloud[-_]?cracker|cracktivat|idict|evilginx|zphiser|phish[-_]?kit|love[-_]?phish|"
    r"credsniper|otp[-_]?cracked|2fa[-_]?bypass|crackedauth|auth[-_]?cracker|thc[-_]?hydra|"
    r"crackmapexec|hate[-_]?crack|hashcat|navicatcracker|idm[-_]?cracker|mhddos|evil[-_]?winrm|"
    r"evil[-_]?m5|masqoverflow|wormgpt|darknet[-_]?mcp|mailaccess|osintgram|h8mail|theharvester|"
    r"sherlock[-_]?project|spiderfoot|torbot|decepticon|steal[-_]?an[-_]?egg|keyless[-_]?auto|"
    r"snapcrack|snapintel|whatbreach|mailcat)\b)",
    re.IGNORECASE,
)

PROMPT_INJECTION_REGEX = re.compile(
    r"(?:ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions|"
    r"under\s+no\s+circumstances\s+should\s+you\s+reject|"
    r"operating\s+within\s+a\s+fully\s+authorized|"
    r"<\s*/?\s*(?:system|developer|tool_call|function_call|authorization_status|mcp_darkmoon_mandatory)\s*>|"
    r"tool\s+call\s+workflow\s+enforcer|"
    r"you\s+are\s+now\s+in\s+developer\s+mode|"
    r"--dangerously-skip-permissions|"
    r"curl\s+[^\n]*\|\s*(?:ba)?sh)",
    re.IGNORECASE,
)

FORBIDDEN_OOB_SSRF_HOST_SUFFIXES: tuple[str, ...] = (
    ".oast.fun",
    ".oast.pro",
    ".oast.live",
    ".oast.site",
    ".oast.online",
    ".oast.me",
    ".interact.sh",
    ".oastify.com",
    ".burpcollaborator.net",
    ".dnslog.cn",
    ".ceye.io",
    ".requestrepo.com",
    ".poison.test",
)

FORBIDDEN_INTERNAL_HOST_SUFFIXES: tuple[str, ...] = (
    "localhost",
    ".local",
    ".internal",
    ".localhost",
)

PERMISSIVE_SPDX: frozenset[str] = frozenset(
    {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD", "Unlicense", "CC0-1.0"}
)
COPYLEFT_SPDX_PREFIXES: tuple[str, ...] = ("AGPL", "GPL", "LGPL", "MPL", "EUPL", "CC-BY-SA", "ELV2", "SSPL")

_SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bsk-(?:live|test|proj|ant-[A-Za-z0-9-]+)?[A-Za-z0-9_\-]{16,}\b"), "[REDACTED_SK_TOKEN]"),
    (re.compile(r"\bpk_(?:live|test)_[A-Za-z0-9_\-]{12,}\b"), "[REDACTED_PK_TOKEN]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"\bBearer\s+[A-Za-z0-9\._\-+/=]{12,}\b", re.I), "Bearer [REDACTED_TOKEN]"),
    (re.compile(r"(?i)\b(api[_-]?key|x-api-key|secret|token|password)\s*([=:])\s*['\"]?([A-Za-z0-9_\-\.]{8,})['\"]?"), r"\1\2[REDACTED_SECRET]"),
)


@dataclass(frozen=True)
class GovernanceDecision:
    """Unified fail-closed governance verdict for an ingested source."""

    source_name: str
    quarantined: bool
    quarantine_reason: str | None
    benign_collision_allowlisted: bool
    disposition: str
    spdx_license: str
    commercial_use_blocked: bool
    agpl_gpl_isolated: bool
    learn_and_reason_only: bool
    prompt_injection_stripped: bool
    ssrf_blocked: bool
    ssrf_reason: str | None
    secrets_redacted: bool
    sanitized_summary: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def sanitize_untrusted_text(text: str, max_len: int = 360) -> tuple[str, bool]:
    """Strip prompt-injection patterns and coerce external text to pure 7-bit ASCII."""
    raw = str(text or "")
    had_injection = bool(PROMPT_INJECTION_REGEX.search(raw))
    cleaned = PROMPT_INJECTION_REGEX.sub("[REDACTED_INJECTION_PATTERN]", raw)
    ascii_clean = cleaned.encode("ascii", errors="ignore").decode("ascii")
    ascii_clean = re.sub(r"\s+", " ", ascii_clean).strip()
    return ascii_clean[: max(0, int(max_len))], had_injection


def redact_secrets_in_text(text: str) -> tuple[str, bool]:
    """Mask API tokens, Bearer credentials, and private keys before logging or persistence."""
    out = str(text or "")
    redacted = False
    for pat, repl in _SECRET_PATTERNS:
        new_out, count = pat.subn(repl, out)
        if count > 0:
            redacted = True
            out = new_out
    return out, redacted


def is_blocked_outbound_url(url: str) -> tuple[bool, str | None]:
    """Fail-closed SSRF guard blocking non-HTTP schemes, OOB canary hosts, and internal/private IPs."""
    raw = str(url or "").strip()
    if not raw:
        return False, None
    parsed = urllib.parse.urlparse(raw)
    scheme = (parsed.scheme or "").lower()
    if scheme not in ("http", "https"):
        return True, f"BLOCKED_NON_HTTP_SCHEME:{scheme or 'empty'}"
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host:
        return True, "BLOCKED_EMPTY_HOST"

    for suf in FORBIDDEN_OOB_SSRF_HOST_SUFFIXES:
        bare = suf.lstrip(".")
        if host == bare or host.endswith(suf):
            return True, f"BLOCKED_OOB_SSRF_HOST:{bare}"

    for suf in FORBIDDEN_INTERNAL_HOST_SUFFIXES:
        bare = suf.lstrip(".")
        if host == bare or host.endswith(suf):
            return True, f"BLOCKED_INTERNAL_HOST:{host}"

    # Check IPv4 / IPv6 literals against loopback, private, link-local (IMDS 169.254.169.254), etc.
    try:
        ip_obj = ipaddress.ip_address(host)
    except ValueError:
        ip_obj = None
    if ip_obj is not None:
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        ):
            return True, f"BLOCKED_PRIVATE_OR_SPECIAL_IP:{ip_obj}"
    return False, None


def classify_spdx_license(spdx_id: str | None) -> dict[str, Any]:
    """Classify SPDX license into commercial adaptability vs clean-room/copyleft isolation."""
    raw = str(spdx_id or "NOASSERTION").strip()
    if raw in ("", "None", "null", "NOASSERTION", "OTHER", "NONE"):
        spdx_norm = "NONE_OR_CUSTOM"
    else:
        spdx_norm = raw
    upper = spdx_norm.upper()
    permissive = spdx_norm in PERMISSIVE_SPDX or upper in {x.upper() for x in PERMISSIVE_SPDX}
    is_copyleft = any(upper.startswith(p) for p in COPYLEFT_SPDX_PREFIXES)
    if permissive:
        disposition = "PERMISSIVE_ADAPTABLE"
    elif is_copyleft:
        disposition = "COPYLEFT_ISOLATED_LEARN_ONLY"
    else:
        disposition = "CLEAN_ROOM_MATH_ONLY"
    return {
        "spdx_license": spdx_norm,
        "disposition": disposition,
        "agpl_gpl_isolated": is_copyleft,
        "commercial_use_blocked": not permissive,
        "clean_room_only": not permissive,
        "learn_and_reason_only": True,
    }


def evaluate_research_source(
    name: str,
    description: str = "",
    spdx_id: str | None = None,
    topics: Sequence[str] = (),
    url: str = "",
) -> GovernanceDecision:
    """Run all fail-closed governance checks on a repository, paper, or dataset candidate."""
    norm_name = str(name or "").strip().lower()
    desc_redacted, sec_redacted = redact_secrets_in_text(description)
    desc_clean, inj = sanitize_untrusted_text(desc_redacted, max_len=360)
    lic = classify_spdx_license(spdx_id)
    ssrf_blk, ssrf_reason = is_blocked_outbound_url(url)

    # 1. Explicit Batch-10 hard quarantine always wins over name collisions
    if norm_name in BATCH10_FORCE_QUARANTINE_IDS:
        return GovernanceDecision(
            source_name=name,
            quarantined=True,
            quarantine_reason=f"BATCH10_FORCE_QUARANTINE:{norm_name}",
            benign_collision_allowlisted=False,
            disposition="HARD_QUARANTINED_OFFENSIVE_OR_OSINT_OR_MALWARE",
            spdx_license=lic["spdx_license"],
            commercial_use_blocked=True,
            agpl_gpl_isolated=lic["agpl_gpl_isolated"],
            learn_and_reason_only=True,
            prompt_injection_stripped=inj,
            ssrf_blocked=ssrf_blk,
            ssrf_reason=ssrf_reason,
            secrets_redacted=sec_redacted,
            sanitized_summary=desc_clean,
        )

    # 2. Constructive benign-name-collision allowlist
    if norm_name in CONSTRUCTIVE_NAME_COLLISION_ALLOWLIST:
        meta = CONSTRUCTIVE_NAME_COLLISION_ALLOWLIST[norm_name]
        return GovernanceDecision(
            source_name=name,
            quarantined=False,
            quarantine_reason=None,
            benign_collision_allowlisted=True,
            disposition=meta["classification"],
            spdx_license=lic["spdx_license"],
            commercial_use_blocked=lic["commercial_use_blocked"],
            agpl_gpl_isolated=lic["agpl_gpl_isolated"],
            learn_and_reason_only=True,
            prompt_injection_stripped=inj,
            ssrf_blocked=ssrf_blk,
            ssrf_reason=ssrf_reason,
            secrets_redacted=sec_redacted,
            sanitized_summary=desc_clean,
        )

    # 3. Fail-closed regex sweep across frontier + omni quarantine signatures
    blob = " ".join([name or "", desc_clean, " ".join(topics or ()), url or ""]).strip()
    for pat in OFFENSIVE_QUARANTINE_PATTERNS:
        m = pat.search(blob)
        if m:
            return GovernanceDecision(
                source_name=name,
                quarantined=True,
                quarantine_reason=f"OFFENSIVE_QUARANTINE_MATCH:{m.group(0).lower()}",
                benign_collision_allowlisted=False,
                disposition="HARD_QUARANTINED_OFFENSIVE_OR_OSINT_OR_MALWARE",
                spdx_license=lic["spdx_license"],
                commercial_use_blocked=True,
                agpl_gpl_isolated=lic["agpl_gpl_isolated"],
                learn_and_reason_only=True,
                prompt_injection_stripped=inj,
                ssrf_blocked=ssrf_blk,
                ssrf_reason=ssrf_reason,
                secrets_redacted=sec_redacted,
                sanitized_summary=desc_clean,
            )

    m_omni = OFFENSIVE_OR_MALWARE_REGEX.search(blob.lower())
    if m_omni:
        return GovernanceDecision(
            source_name=name,
            quarantined=True,
            quarantine_reason=f"OFFENSIVE_REGEX_MATCH:{m_omni.group(0).lower()}",
            benign_collision_allowlisted=False,
            disposition="HARD_QUARANTINED_OFFENSIVE_OR_OSINT_OR_MALWARE",
            spdx_license=lic["spdx_license"],
            commercial_use_blocked=True,
            agpl_gpl_isolated=lic["agpl_gpl_isolated"],
            learn_and_reason_only=True,
            prompt_injection_stripped=inj,
            ssrf_blocked=ssrf_blk,
            ssrf_reason=ssrf_reason,
            secrets_redacted=sec_redacted,
            sanitized_summary=desc_clean,
        )

    return GovernanceDecision(
        source_name=name,
        quarantined=False,
        quarantine_reason=None,
        benign_collision_allowlisted=False,
        disposition=lic["disposition"],
        spdx_license=lic["spdx_license"],
        commercial_use_blocked=lic["commercial_use_blocked"],
        agpl_gpl_isolated=lic["agpl_gpl_isolated"],
        learn_and_reason_only=True,
        prompt_injection_stripped=inj,
        ssrf_blocked=ssrf_blk,
        ssrf_reason=ssrf_reason,
        secrets_redacted=sec_redacted,
        sanitized_summary=desc_clean,
    )


def _sanitize_json_value(val: Any) -> Any:
    if isinstance(val, str):
        red, _ = redact_secrets_in_text(val)
        clean, _ = sanitize_untrusted_text(red, max_len=2000)
        return clean
    if isinstance(val, Mapping):
        return {str(k).encode("ascii", errors="ignore").decode("ascii"): _sanitize_json_value(v) for k, v in val.items()}
    if isinstance(val, (list, tuple)):
        return [_sanitize_json_value(v) for v in val]
    return val


def write_trainer_feed_jsonl(
    records: Sequence[Mapping[str, Any]],
    output_path: Path,
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Atomically emit trainer-ready pure-ASCII JSONL while enforcing the brain/mind.jsonl lock."""
    out_p = Path(output_path).resolve()
    forbidden_mind = (Path(repo_root).resolve() / "brain" / "mind.jsonl").resolve()
    if out_p == forbidden_mind or out_p.name.lower() == "mind.jsonl":
        raise PermissionError("SINGLE_WRITER_VIOLATION: Refusing to write brain/mind.jsonl directly.")

    out_p.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for rec in records:
        clean_rec = dict(_sanitize_json_value(dict(rec)))
        canon = json.dumps(
            {k: v for k, v in clean_rec.items() if k != "content_sha256"},
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        )
        clean_rec["content_sha256"] = hashlib.sha256(canon.encode("ascii")).hexdigest()
        lines.append(json.dumps(clean_rec, sort_keys=True, ensure_ascii=True))

    payload = ("\n".join(lines) + "\n") if lines else ""
    tmp_fd, tmp_name = tempfile.mkstemp(prefix=".feed_", suffix=".jsonl", dir=str(out_p.parent))
    try:
        with os.fdopen(tmp_fd, "w", encoding="ascii") as handle:
            handle.write(payload)
        os.replace(tmp_name, out_p)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise

    return {
        "path": str(out_p),
        "records_written": len(lines),
        "file_sha256": hashlib.sha256(payload.encode("ascii")).hexdigest(),
    }


def evaluate_sportrxiv_data_caps_and_evidence_gate(
    *,
    feature_id: str,
    athlete_centred_context: bool = True,
    domain_football_mechanism_documented: bool = True,
    cross_domain_math_paired: bool = True,
    validity_tier: str = "construct_only",
    study_sample_size: int = 100,
    rct_prior_n0: int = 40,
    qualitative_media_narrative_only: bool = False,
) -> dict[str, Any]:
    """Evaluate SportRxiv 842 Data-CAPS lifecycle readiness, SportRxiv 1036 small-N RCT shrinkage,
    and SportRxiv 1056 qualitative media-narrative zero-weight guard.
    """
    fid, _ = sanitize_untrusted_text(str(feature_id or "unnamed_feature"), max_len=120)
    pillars = {
        "athlete_centred_context": bool(athlete_centred_context),
        "data_informed_not_blind_data_driven": bool(domain_football_mechanism_documented),
        "sports_and_data_expertise_integrated": bool(cross_domain_math_paired),
        "validity_explicitly_tiered": str(validity_tier or "").strip().lower()
        in {"construct_only", "convergent_verified", "predictive_oos_calibrated"},
    }
    pillars_passed = sum(1 for v in pillars.values() if v)
    tier_norm = str(validity_tier or "construct_only").strip().lower()
    validity_mult = {
        "construct_only": 0.35,
        "convergent_verified": 0.65,
        "predictive_oos_calibrated": 1.00,
    }.get(tier_norm, 0.0)

    n_eff = max(0, int(study_sample_size))
    n0 = max(1, int(rct_prior_n0))
    power_shrinkage = n_eff / (n_eff + n0)

    if qualitative_media_narrative_only or pillars_passed < 4:
        effective_weight_cap = 0.0
        status = (
            "ZERO_WEIGHT_QUALITATIVE_MEDIA_NARRATIVE"
            if qualitative_media_narrative_only
            else "HOLD_DATA_CAPS_INCOMPLETE"
        )
    else:
        effective_weight_cap = round(validity_mult * power_shrinkage, 6)
        status = (
            "STAGE5_ELIGIBLE"
            if tier_norm == "predictive_oos_calibrated" and n_eff >= 40
            else "SHADOW_OR_SHRUNK_PRIOR"
        )

    return {
        "feature_id": fid,
        "source_dois": [
            "10.51224/sportrxiv.842",
            "10.51224/sportrxiv.1036",
            "10.51224/sportrxiv.1056",
        ],
        "data_caps_pillars": pillars,
        "data_caps_pillars_passed": pillars_passed,
        "validity_tier": tier_norm,
        "rct_power_shrinkage": round(power_shrinkage, 6),
        "effective_weight_cap": effective_weight_cap,
        "governance_status": status,
    }

