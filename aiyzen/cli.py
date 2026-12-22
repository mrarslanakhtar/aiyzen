"""AIYZEN command line."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import config, engine

# Keep in sync with install.sh REPO_URL.
REPO_URL = "https://github.com/mrarslanakhtar/aiyzen.git"


def cmd_init(args):
    cfg = config.load()
    base = str(config.resolve_base(args.target, args.base))
    scope_path = args.scope
    if args.bugcrowd:
        tdir = config.target_dir(args.target, base)
        scope_out = tdir / "state" / "scope.json"
        script = config.home() / "scripts" / "bugcrowd_fetch.py"
        if not script.exists():
            script = Path(__file__).resolve().parent.parent / "scripts" / "bugcrowd_fetch.py"
        r = subprocess.run([sys.executable, str(script), "--code", args.bugcrowd,
                            "--out", str(scope_out), "--md", str(tdir / "scope.md")])
        if r.returncode != 0:
            return r.returncode
        scope_path = str(scope_out)
    if not scope_path:
        print("provide --scope <file> or --bugcrowd <engagement-code>", file=sys.stderr)
        return 2
    platform = args.platform or ("bugcrowd" if args.bugcrowd else "hackerone")
    meta = engine.init_target(scope_path, args.target, platform,
                              args.max_rounds, args.max_minutes, base)
    tdir = config.target_dir(args.target, base)
    vdir = tdir / "03_vaults" / f"{args.target}_obsidian_vault"
    (vdir / ".obsidian").mkdir(parents=True, exist_ok=True)
    (vdir / ".obsidian" / "app.json").write_text("{}")
    if not (vdir / "Work Hub.md").exists():
        (vdir / "Work Hub.md").write_text("---\ntype: hub\ntags: [hub]\n---\n\n# Work Hub\n")
    st_dir = tdir / "state"
    st_dir.mkdir(parents=True, exist_ok=True)
    lp = st_dir / "leads.jsonl"
    if not lp.exists():
        lp.write_text("")
    # register the campaign so every consumer (hub, skill_sync, loop_monitor,
    # verify_install) discovers it even when it lives outside ~/recon
    reg = Path.home() / ".local" / "share" / "opencode" / "vault-sync.json"
    try:
        data = json.loads(reg.read_text(encoding="utf-8")) if reg.is_file() else {}
        if not isinstance(data, dict):
            data = {}
        data[args.target] = {"campaign": str(tdir), "base": str(base),
                             "target": args.target, "vault": str(vdir)}
        reg.parent.mkdir(parents=True, exist_ok=True)
        tmp = reg.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        tmp.replace(reg)
    except (OSError, ValueError):
        pass
    # install the recon loop into THIS campaign only (no cron, no matrix init)
    loop = config.home() / "scripts" / "recon_loop.py"
    if not loop.exists():
        loop = Path(__file__).resolve().parent.parent / "scripts" / "recon_loop.py"
    if loop.exists():
        r = subprocess.run([sys.executable, str(loop), "install", "--campaign", str(tdir)],
                           capture_output=True, text=True)
        print("recon loop: installed" if r.returncode == 0
              else f"recon loop: install failed rc={r.returncode} {(r.stderr or '').strip()[-160:]}")
    try:
        feeder = config.home() / "scripts" / "hub_feeder.py"
        if feeder.is_file():
            subprocess.run([sys.executable, str(feeder), "--auto", "--ensure"],
                           capture_output=True, text=True, timeout=20)
    except Exception:
        pass
    print(f"initialized {args.target}")
    print(f"scope: {meta['scope']}")
    print(f"campaign: {config.target_dir(args.target, base)}")
    print(f"next: aiyzen run --target {args.target}")
    return 0


def cmd_run(args):
    cfg = config.load()
    base = str(config.resolve_base(args.target, args.base))
    agent = args.agent_cmd or cfg.get("agent_cmd")
    rounds = args.max_rounds if args.max_rounds is not None else cfg.get("max_rounds")
    minutes = args.max_minutes if args.max_minutes is not None else cfg.get("max_minutes")
    phase_timeout = args.phase_timeout if args.phase_timeout is not None else cfg.get("phase_timeout")
    return engine.run_campaign(args.target, agent, rounds, minutes, phase_timeout,
                               args.dry_run, args.once, base)


def cmd_status(args):
    cfg = config.load()
    return engine.status(args.target, str(config.resolve_base(args.target, args.base)))


def cmd_audit(args):
    cfg = config.load()
    return engine.audit(args.target, str(config.resolve_base(args.target, args.base)), args.round)


def cmd_chain(args):
    cfg = config.load()
    return engine.chain(args.target, str(config.resolve_base(args.target, args.base)))


def cmd_reality(args):
    cfg = config.load()
    return engine.reality(args.target, str(config.resolve_base(args.target, args.base)))


def cmd_advise(args):
    cfg = config.load()
    return engine.advise(args.target, str(config.resolve_base(args.target, args.base)))


def cmd_gate(args):
    cfg = config.load()
    return engine.gate(args.target, str(config.resolve_base(args.target, args.base)), args.report)


def cmd_reports(args):
    cfg = config.load()
    packs = engine.reports(args.target, str(config.resolve_base(args.target, args.base)))
    if not packs:
        print("no packages yet")
        return 0
    for pack in packs:
        report = pack / "REPORT.md"
        print(f"{pack}  report={'yes' if report.exists() else 'no'}")
    return 0


def cmd_killshot(args):
    cfg = config.load()
    base = str(config.resolve_base(args.target, args.base))
    script = config.home() / "scripts" / "killshot_plan.py"
    if not script.exists():
        script = Path(__file__).resolve().parent.parent / "scripts" / "killshot_plan.py"
    cmd = [sys.executable, str(script), "--target", args.target, "--base", base]
    if args.vault:
        cmd += ["--vault", args.vault]
    return subprocess.run(cmd).returncode


def cmd_advisor(args):
    """ONE on-demand advisor round for a project. Operator-invoked only; never a daemon."""
    script = config.home() / "scripts" / "subq_advisor.py"
    if not script.exists():
        script = Path(__file__).resolve().parent.parent / "scripts" / "subq_advisor.py"
    cmd = [sys.executable, str(script), "--project", os.path.abspath(os.path.expanduser(args.project))]
    if args.model:
        cmd += ["--model", args.model]
    if args.timeout:
        cmd += ["--timeout", str(args.timeout)]
    return subprocess.run(cmd).returncode


def cmd_obsidian(args):
    cfg = config.load()
    base = str(config.resolve_base(args.target, args.base))
    vault = args.vault or cfg.get("vault") or os.path.expanduser("~/Documents/Obsidian/Main")
    script = config.home() / "scripts" / "obsidian_sync.py"
    if not script.exists():
        script = Path(__file__).resolve().parent.parent / "scripts" / "obsidian_sync.py"
    cmd = [sys.executable, str(script), "--target", args.target, "--vault", vault, "--base", base]
    if args.date:
        cmd += ["--date", args.date]
    return subprocess.run(cmd).returncode


def cmd_doctor(args):
    return engine.doctor(args.base)


def cmd_skills(args):
    skills = sorted((config.home() / "skills").glob("*/SKILL.md"))
    for path in skills:
        print(path.parent.name)
    print(f"total={len(skills)}")
    return 0


def cmd_recon(args):
    script = config.home() / "scripts" / "recon_loop.py"
    if not script.exists():
        script = Path(__file__).resolve().parent.parent / "scripts" / "recon_loop.py"
    if not script.exists():
        print("recon: engine loop wrapper not installed (scripts/recon_loop.py)", file=sys.stderr)
        return 2
    return subprocess.call([sys.executable, str(script)] + list(args.recon_args))


def cmd_fetch_scope(args):
    base = str(config.resolve_base(args.target, args.base))
    tdir = config.target_dir(args.target, base)
    scope_json = tdir / "state" / "scope.json"
    scope_md = tdir / "scope.md"
    # back up any existing scope so the fetch is recoverable
    for p in (scope_json, scope_md):
        if p.exists():
            shutil.copy2(p, p.with_suffix(p.suffix + ".bak"))
    script = config.home() / "scripts" / "bugcrowd_fetch.py"
    if not script.exists():
        script = Path(__file__).resolve().parent.parent / "scripts" / "bugcrowd_fetch.py"
    cmd = [sys.executable, str(script), "--out", str(scope_json), "--md", str(scope_md)]
    if args.bugcrowd:
        cmd += ["--code", args.bugcrowd]
    elif args.name:
        cmd += ["--name", args.name]
    elif args.id:
        cmd += ["--id", args.id]
    else:
        print("provide --bugcrowd <code>, --name or --id", file=sys.stderr)
        return 2
    rc = subprocess.run(cmd).returncode
    if rc != 0:
        return rc
    # Keep campaign.json's scope snapshot in sync, because status and the
    # phase prompts read the snapshot, not the live scope.json. Without this
    # the campaign would keep reporting and prompting the old scope.
    camp = tdir / "state" / "campaign.json"
    if camp.exists() and scope_json.exists():
        try:
            camp_data = json.loads(camp.read_text(encoding="utf-8"))
            camp_data["scope"] = json.loads(scope_json.read_text(encoding="utf-8"))
            camp_data["updated"] = __import__("datetime").datetime.now(
                __import__("datetime").timezone.utc).isoformat(timespec="seconds")
            camp.write_text(json.dumps(camp_data, indent=2, sort_keys=True) + "\n",
                            encoding="utf-8")
            print("synced campaign.json scope snapshot")
        except (json.JSONDecodeError, OSError) as exc:
            print(f"warning: could not sync campaign.json scope: {exc}", file=sys.stderr)
    return 0


def cmd_update(args):
    home = config.home()
    if (home / ".git").exists():
        r = subprocess.run(["git", "-C", str(home), "pull", "--ff-only"])
        if r.returncode != 0:
            return r.returncode
    else:
        # curl|bash installs have no .git, so "git pull" never runs and the
        # update silently only relinks. Re-fetch the repo and re-run the
        # installer against the same home so code, scripts and links refresh.
        with tempfile.TemporaryDirectory() as tmp:
            clone = os.path.join(tmp, "aiyzen")
            r = subprocess.run(["git", "clone", "--depth", "1", REPO_URL, clone],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print("update failed: could not fetch the repo; re-run install.sh manually",
                      file=sys.stderr)
                if r.stderr.strip():
                    print(r.stderr.strip(), file=sys.stderr)
                return r.returncode
            r = subprocess.run(["bash", os.path.join(clone, "install.sh"),
                                "--home", str(home), "--no-deps", "--no-obsidian"],
                               capture_output=True, text=True)
            print((r.stdout or r.stderr).strip())
            if r.returncode != 0:
                return r.returncode
    link = home / "scripts" / "link.sh"
    if link.exists():
        subprocess.run([str(link)])
    cmds = home / "scripts" / "opencode-commands.sh"
    if cmds.exists():
        subprocess.run([str(cmds)])
    print("updated")
    return 0


def cmd_config(args):
    cfg = config.load()
    if args.key and args.value is not None:
        cfg[args.key] = args.value
        config.save(cfg)
        print(f"{args.key}={args.value}")
        return 0
    if args.key:
        print(cfg.get(args.key, ""))
        return 0
    print(json.dumps(cfg, indent=2, sort_keys=True))
    return 0


def build_parser():
    ap = argparse.ArgumentParser(prog="aiyzen", description="AIYZEN autonomous offensive security engine")
    ap.add_argument("--base", help="recon base directory (default ~/recon)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="create a target from a scope file or a Bugcrowd engagement")
    p.add_argument("--scope")
    p.add_argument("--bugcrowd", help="Bugcrowd engagement code; fetches scope+brief via the Hacker API")
    p.add_argument("--target", required=True)
    p.add_argument("--platform", default=None)
    p.add_argument("--max-rounds", type=int, default=6)
    p.add_argument("--max-minutes", type=int, default=240)
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("run", help="run the autonomous campaign")
    p.add_argument("--target", required=True)
    p.add_argument("--agent-cmd")
    p.add_argument("--max-rounds", type=int)
    p.add_argument("--max-minutes", type=int)
    p.add_argument("--phase-timeout", type=int)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--once", action="store_true")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("status", help="show campaign, chain and advisor state")
    p.add_argument("--target", required=True)
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("audit", help="run the deterministic round audit")
    p.add_argument("--target", required=True)
    p.add_argument("--round", type=int)
    p.set_defaults(func=cmd_audit)

    p = sub.add_parser("chain", help="show the attack-chain ledger")
    p.add_argument("--target", required=True)
    p.set_defaults(func=cmd_chain)

    p = sub.add_parser("reality", help="detect agreement bias and unproven claims")
    p.add_argument("--target", required=True)
    p.set_defaults(func=cmd_reality)

    p = sub.add_parser("advise", help="show the advisor checkpoint decision")
    p.add_argument("--target", required=True)
    p.set_defaults(func=cmd_advise)

    p = sub.add_parser("gate", help="run the hostile gate on the latest package")
    p.add_argument("--target", required=True)
    p.add_argument("--report")
    p.set_defaults(func=cmd_gate)

    p = sub.add_parser("reports", help="list report packages")
    p.add_argument("--target", required=True)
    p.set_defaults(func=cmd_reports)

    p = sub.add_parser("killshot", help="derive the next high-impact leads from the vault")
    p.add_argument("--target", required=True)
    p.add_argument("--vault")
    p.set_defaults(func=cmd_killshot)

    p = sub.add_parser("obsidian", help="build the Obsidian work hub and graph")
    p.add_argument("--target", required=True)
    p.add_argument("--vault")
    p.add_argument("--date")
    p.set_defaults(func=cmd_obsidian)

    p = sub.add_parser("advisor", help="ONE on-demand advisor round for a project (operator-invoked only)")
    p.add_argument("--project", default=".", help="task/project directory to study (default: cwd)")
    p.add_argument("--model")
    p.add_argument("--timeout", type=int)
    p.set_defaults(func=cmd_advisor)

    p = sub.add_parser("fetch-scope", help="fetch Bugcrowd scope + brief via the Hacker API (needs BUGCROWD_API_TOKEN)")
    p.add_argument("--target", required=True)
    p.add_argument("--bugcrowd", help="engagement code (e.g. optus-mbb-og)")
    p.add_argument("--name", help="engagement name substring")
    p.add_argument("--id", help="engagement uuid")
    p.set_defaults(func=cmd_fetch_scope)

    p = sub.add_parser("doctor", help="check the environment")
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("skills", help="list installed skills")
    p.set_defaults(func=cmd_skills)

    p = sub.add_parser("recon", help="recon automation loop (install, matrix, probe, bounded run, stop, green)")
    p.add_argument("recon_args", nargs=argparse.REMAINDER,
                   help="subcommand and flags, e.g. status --campaign ~/kraken")
    p.set_defaults(func=cmd_recon)

    p = sub.add_parser("update", help="pull and relink")
    p.set_defaults(func=cmd_update)

    p = sub.add_parser("config", help="show or set configuration")
    p.add_argument("key", nargs="?")
    p.add_argument("value", nargs="?")
    p.set_defaults(func=cmd_config)
    return ap


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--base" in argv and argv.index("--base") > 0:
        i = argv.index("--base")
        if i + 1 < len(argv):
            argv = ["--base", argv[i + 1]] + argv[:i] + argv[i + 2:]
    ap = build_parser()
    args = ap.parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        print("\nstopped")
        return 130
    except Exception as exc:
        print(f"aiyzen: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
