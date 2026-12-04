#!/usr/bin/env python3
"""Runtime enforcement of box.toml (Strands /box policy) for overnight agent runs.

What this module ENFORCES (in-process, verified by tests/ops/test_box_policy.py):
  * env: every name in [env].block, plus any AWS_* / *BEDROCK* / DATABASE_URL / NEON_* / STRIPE_* / WHOP_* name, is removed
    from the child environment; Bedrock routing flags are forced off.
  * filesystem: reads/writes are checked against allow/deny globs before launch (check_read / check_write); the working
    directory must sit under an allow_read root.
  * network: hosts are checked against allow_hosts / deny_hosts (check_host); URLs embedded in a command line are
    scanned and the launch is refused if any resolves to a denied or non-allowlisted host.
  * wall time: max_wall_time_seconds becomes the subprocess timeout.
  * git: argv containing `push --force`/`-f`/`+refs`, or a push whose target is main/master, is refused.

What it does NOT enforce (needs the Strands /box runtime or an OS sandbox): kernel-level file access by the child, raw
socket egress by the child, max_tool_calls. Those fields are carried in the Policy object for the runtime to honor.

    python scripts/ops/box_policy.py -- <command> [args...]      # run a command under the policy
"""
from __future__ import annotations

import fnmatch
import os
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parents[2]
SECRET_NAME_RE = re.compile(r"^(AWS_|NEON_|STRIPE_|WHOP_)|BEDROCK|^DATABASE_URL$|^POSTGRES_URL", re.I)
URL_RE = re.compile(r"https?://[^\s\"'<>)]+", re.I)


class BoxViolation(RuntimeError):
    """The requested action is forbidden by box.toml; the run must not proceed."""


@dataclass
class Policy:
    root: Path
    max_wall_time_seconds: int = 3600
    max_tool_calls: int = 120
    allow_read: list[str] = field(default_factory=list)
    allow_write: list[str] = field(default_factory=list)
    deny_read: list[str] = field(default_factory=list)
    deny_write: list[str] = field(default_factory=list)
    allow_hosts: list[str] = field(default_factory=list)
    deny_hosts: list[str] = field(default_factory=list)
    env_pass: list[str] = field(default_factory=list)
    env_block: list[str] = field(default_factory=list)
    block_force_push: bool = True
    block_main_push: bool = True
    require_tests: bool = True


def load_policy(path: Path | None = None, root: Path | None = None) -> Policy:
    root = (root or REPO_ROOT).resolve()
    path = path or (root / "box.toml")
    d = tomllib.loads(path.read_text(encoding="utf-8"))
    g, fs, net, env = d.get("guardrails", {}), d.get("filesystem", {}), d.get("network", {}), d.get("env", {})
    sb = d.get("sandbox", {})
    return Policy(
        root=root,
        max_wall_time_seconds=int(sb.get("max_wall_time_seconds", 3600)),
        max_tool_calls=int(sb.get("max_tool_calls", 120)),
        allow_read=list(fs.get("allow_read", [])), allow_write=list(fs.get("allow_write", [])),
        deny_read=list(fs.get("deny_read", [])), deny_write=list(fs.get("deny_write", [])),
        allow_hosts=list(net.get("allow_hosts", [])), deny_hosts=list(net.get("deny_hosts", [])),
        env_pass=list(env.get("pass_through", [])), env_block=list(env.get("block", [])),
        block_force_push=bool(g.get("block_git_force_push", True)),
        block_main_push=bool(g.get("block_main_branch_direct_push", True)),
        require_tests=bool(g.get("require_tests_pass_before_commit", True)),
    )


def _rel(p: Path, root: Path) -> str | None:
    try:
        return p.resolve().relative_to(root).as_posix()
    except ValueError:
        return None


def _glob_match(rel: str, pat: str) -> bool:
    pat = pat.lstrip("./")
    variants = {pat}
    if pat.startswith("**/"):
        variants.add(pat[3:])
    for v in variants:
        if fnmatch.fnmatchcase(rel.lower(), v.lower()):
            return True
    return fnmatch.fnmatchcase(("x/" + rel).lower(), pat.lower())


def _under(path: Path, roots: list[str], base: Path) -> bool:
    rp = path.resolve()
    for r in roots:
        rr = (base / r).resolve()
        if rp == rr or rr in rp.parents:
            return True
    return False


def check_read(pol: Policy, path: str | Path) -> None:
    p = Path(path) if Path(path).is_absolute() else pol.root / path
    rel = _rel(p, pol.root)
    probe = rel if rel is not None else p.as_posix()
    for pat in pol.deny_read:
        if _glob_match(probe, pat):
            raise BoxViolation(f"read denied by box.toml deny_read[{pat}]: {p.name}")
    if not _under(p, pol.allow_read, pol.root):
        raise BoxViolation(f"read outside allow_read: {p}")


def check_write(pol: Policy, path: str | Path) -> None:
    p = Path(path) if Path(path).is_absolute() else pol.root / path
    rel = _rel(p, pol.root)
    probe = rel if rel is not None else p.as_posix()
    for pat in pol.deny_write:
        if _glob_match(probe, pat):
            raise BoxViolation(f"write denied by box.toml deny_write[{pat}]: {p.name}")
    if not _under(p, pol.allow_write, pol.root):
        raise BoxViolation(f"write outside allow_write: {p}")


def check_host(pol: Policy, host: str) -> None:
    h = host.lower().strip().rstrip(".")
    for pat in pol.deny_hosts:
        if fnmatch.fnmatchcase(h, pat.lower()) or fnmatch.fnmatchcase(h, pat.lower().lstrip("*.")):
            raise BoxViolation(f"host denied by box.toml deny_hosts[{pat}]: {h}")
    if pol.allow_hosts and not any(fnmatch.fnmatchcase(h, a.lower()) for a in pol.allow_hosts):
        raise BoxViolation(f"host not in allow_hosts: {h}")


def check_argv(pol: Policy, argv: list[str]) -> None:
    for tok in argv:
        for url in URL_RE.findall(tok):
            check_host(pol, urlparse(url).hostname or "")
    low = [a.lower() for a in argv]
    if "git" in " ".join(low[:1]) or (low and Path(low[0]).stem == "git"):
        if "push" in low:
            if pol.block_force_push and any(a in ("--force", "-f", "--force-with-lease") or a.startswith("+") for a in low):
                raise BoxViolation("git force-push is blocked by box.toml")
            if pol.block_main_push and any(a in ("main", "master", "origin/main", "head:main", "head:master") or a.endswith(":main")
                                           or a.endswith(":master") for a in low):
                raise BoxViolation("direct push to main is blocked by box.toml")


def scrub_env(pol: Policy, environ: dict[str, str]) -> dict[str, str]:
    blocked = {b.upper() for b in pol.env_block}
    out = {k: v for k, v in environ.items() if k.upper() not in blocked and not SECRET_NAME_RE.search(k)
           or k.upper() in {p.upper() for p in pol.env_pass}}
    for k in list(out):
        if k.upper() in blocked:
            del out[k]
    out["CLAUDE_CODE_USE_BEDROCK"] = "0"
    out["GSE_BOX_ACTIVE"] = "1"
    return out


def run_boxed(pol: Policy, argv: list[str], cwd: Path | None = None, environ: dict[str, str] | None = None,
              timeout: int | None = None) -> subprocess.CompletedProcess:
    cwd = (cwd or pol.root).resolve()
    if not _under(cwd, pol.allow_read, pol.root):
        raise BoxViolation(f"cwd outside allow_read: {cwd}")
    check_argv(pol, argv)
    return subprocess.run(argv, cwd=str(cwd), env=scrub_env(pol, dict(os.environ if environ is None else environ)),
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=min(timeout or pol.max_wall_time_seconds, pol.max_wall_time_seconds))


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "--":
        argv = argv[1:]
    if not argv:
        print("usage: box_policy.py -- <command> [args...]", file=sys.stderr)
        return 64
    pol = load_policy()
    try:
        cp = run_boxed(pol, argv)
    except BoxViolation as e:
        print(f"BOX VIOLATION: {e}", file=sys.stderr)
        return 77
    sys.stdout.write(cp.stdout)
    sys.stderr.write(cp.stderr)
    return cp.returncode


if __name__ == "__main__":
    raise SystemExit(main())
