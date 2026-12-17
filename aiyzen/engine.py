"""Process orchestration for AIYZEN."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import config


def script(name: str) -> Path:
    return config.home() / "scripts" / name


def py(args: list[str], capture: bool = True) -> subprocess.CompletedProcess:
    cmd = [sys.executable] + args
    return subprocess.run(cmd, capture_output=capture, text=True)


def init_target(scope_file: str, target: str, platform: str,
                max_rounds: int, max_minutes: int, base: str) -> dict:
    d = config.target_dir(target, base)
    for sub in ("state", "urls", "mine", "deob", "disclosure", "osint", "identity", "audit", "findings", "evidence", "notes"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    scope_out = d / "state" / "scope.json"
    src = Path(scope_file).expanduser()
    if src.suffix.lower() == ".json":
        scope = json.loads(src.read_text(encoding="utf-8"))
        if not scope.get("name"):
            scope["name"] = target
        scope_out.write_text(json.dumps(scope, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    else:
        r = py([str(script("scope_check.py")), "init", "--input", str(src),
                "--name", target, "--out", str(scope_out)])
        if r.returncode != 0:
            raise SystemExit(r.stderr or r.stdout or "scope init failed")
    r = py([str(script("campaign_loop.py")), "--base", base, "init",
            "--scope", str(scope_out), "--target", target,
            "--max-rounds", str(max_rounds), "--max-minutes", str(max_minutes)])
    if r.returncode != 0:
        raise SystemExit(r.stderr or r.stdout or "campaign init failed")
    meta = {
        "target": target,
        "platform": platform,
        "scope": str(scope_out),
        "max_rounds": max_rounds,
        "max_minutes": max_minutes,
        "base": base,
    }
    config.save_target(target, meta, base)
    return meta


def run_campaign(target: str, agent_cmd: str | None, max_rounds: int | None,
                 max_minutes: int | None, phase_timeout: int | None,
                 dry_run: bool, once: bool, base: str) -> int:
    args = [str(script("campaign_loop.py")), "--base", base, "run", "--target", target]
    if agent_cmd:
        args += ["--agent-cmd", agent_cmd]
    if max_rounds is not None:
        args += ["--max-rounds", str(max_rounds)]
    if max_minutes is not None:
        args += ["--max-minutes", str(max_minutes)]
    if phase_timeout is not None:
        args += ["--phase-timeout", str(phase_timeout)]
    if dry_run:
        args.append("--dry-run")
    if once:
        args.append("--once")
    return subprocess.call([sys.executable] + args)


def status(target: str, base: str) -> int:
    r1 = py([str(script("campaign_loop.py")), "--base", base, "status", "--target", target], capture=False)
    print()
    py([str(script("deep_check.py")), "--target", target, "--base", base], capture=False)
    print()
    py([str(script("chain_log.py")), "--base", base, "summary", "--target", target], capture=False)
    print()
    py([str(script("reality_check.py")), "--target", target, "--base", base], capture=False)
    return r1.returncode


def audit(target: str, base: str, round_no: int | None = None) -> int:
    if round_no is None:
        p = config.target_dir(target, base) / "state" / "campaign.json"
        try:
            round_no = json.loads(p.read_text(encoding="utf-8")).get("round", 1)
        except Exception:
            round_no = 1
    return subprocess.call([sys.executable, str(script("round_audit.py")),
                            "--target", target, "--base", base, "--round", str(round_no)])


def chain(target: str, base: str) -> int:
    return subprocess.call([sys.executable, str(script("chain_log.py")),
                            "--base", base, "summary", "--target", target])


def reality(target: str, base: str) -> int:
    return subprocess.call([sys.executable, str(script("reality_check.py")),
                            "--target", target, "--base", base])


def advise(target: str, base: str) -> int:
    r = py([str(script("deep_check.py")), "--target", target, "--base", base, "--json"])
    if r.returncode != 0:
        print(r.stderr or r.stdout)
        return r.returncode
    print(r.stdout)
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError:
        return 0
    if data.get("advisor_due"):
        print("\nRun the advisor checkpoint:")
        print(f"  Use advisor-consult on {target}.")
        print("  Send only findings, chains, orphans, top gaps, dead ends, total-kill hypothesis and weakest assumptions.")
        print("  Merge only anchored advice, then re-run chain-hunt and what-did-imiss.")
    return 0


def reports(target: str, base: str) -> list[Path]:
    d = config.target_dir(target, base)
    dist = d / "dist"
    if not dist.exists():
        return []
    return sorted([p for p in dist.iterdir() if p.is_dir()])


def gate(target: str, base: str, report: str | None = None) -> int:
    packs = reports(target, base)
    if report:
        report_path = Path(report).expanduser()
        package = report_path.parent
    elif packs:
        package = packs[-1]
        report_path = package / "REPORT.md"
    else:
        print("no report package found under dist/")
        return 3
    if not report_path.exists():
        print(f"report not found: {report_path}")
        return 3
    return subprocess.call([sys.executable, str(script("hostile_gate.py")),
                            "--report", str(report_path), "--package", str(package),
                            "--json-out", str(config.target_dir(target, base) / "audit" / "hostile.json")])


def doctor(base: str | None = None) -> int:
    cfg = config.load()
    base = base or cfg["base"]
    checks = []
    py_ok = sys.version_info >= (3, 9)
    checks.append(("python>=3.9", py_ok, sys.version.split()[0]))
    for name in ("campaign_loop.py", "scope_check.py", "round_audit.py", "chain_log.py",
                 "deep_check.py", "hostile_gate.py", "state_log.py", "report_pack.py",
                 "reality_check.py", "obsidian_sync.py", "killshot_plan.py"):
        checks.append((f"script {name}", script(name).exists(), str(script(name))))
    skills_dir = config.home() / "skills"
    n = len(list(skills_dir.glob("*/SKILL.md"))) if skills_dir.exists() else 0
    checks.append(("skills", n >= 100, f"{n} skills"))
    agent = cfg.get("agent_cmd", "").split()
    agent_bin = shutil.which(agent[0]) if agent else None
    checks.append(("agent command", bool(agent_bin), cfg.get("agent_cmd", "")))
    for tool in ("curl", "jq", "git", "dig", "openssl"):
        checks.append((f"tool {tool}", bool(shutil.which(tool)), shutil.which(tool) or "missing"))
    vault = Path(cfg.get("vault", "")).expanduser()
    checks.append(("obsidian vault", vault.exists(), str(vault)))
    checks.append(("obsidian-mcp", bool(shutil.which("obsidian-mcp")), shutil.which("obsidian-mcp") or "optional"))
    print(f"AIYZEN_HOME={config.home()}")
    print(f"recon base={Path(base).expanduser()}")
    failed = 0
    for name, ok, detail in checks:
        print(("PASS" if ok else "FAIL"), name, detail)
        if not ok and name in ("python>=3.9", "agent command", "skills", "obsidian vault"):
            failed += 1
    return 0 if failed == 0 else 1
