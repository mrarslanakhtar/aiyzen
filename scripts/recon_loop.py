#!/usr/bin/env python3
"""recon_loop.py - engine-level recon automation (vendored Zenguard loop).

The loop lives in the engine at ~/.aiyzen/zenguard/automations/loop and is
installed into any campaign on demand. Every campaign gets its own state and
its own model pool; nothing is shared between campaigns.

    aiyzen recon install --campaign ~/kraken
    aiyzen recon init    --campaign ~/kraken --skills host-coverage,url-js-harvest
    aiyzen recon probe   --campaign ~/kraken
    aiyzen recon run     --campaign ~/kraken --minutes 5
    aiyzen recon stop    --campaign ~/kraken
    aiyzen recon green   --campaign ~/kraken

`run --minutes N` is the only approved way to bound a run: it starts the
runner, waits N minutes, then stops the runner AND every worker it started.
A plain `timeout` kills only the runner and leaves workers sending requests.
"""
import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
ROOT = os.environ.get("AIYZEN_HOME") or os.path.join(HOME, ".aiyzen")
VENDOR = os.path.join(ROOT, "zenguard")
if not os.path.isdir(VENDOR) and os.path.isdir(os.path.join(ROOT, "vendor", "zenguard")):
    VENDOR = os.path.join(ROOT, "vendor", "zenguard")
LOOP = os.path.join(VENDOR, "automations", "loop")
LIB = os.path.join(VENDOR, "automations", "lib")
RESUME = os.path.join(VENDOR, "automations", "resume")
CONTRACT = os.path.join(VENDOR, "automations", "contract")


def say(msg):
    print(f"recon: {msg}")


def die(msg):
    print(f"recon: {msg}", file=sys.stderr)
    raise SystemExit(2)


def resolve(args, require_state=True):
    camp = getattr(args, "campaign", None) or os.environ.get("AIYZEN_CAMPAIGN")
    if not camp:
        d = os.getcwd()
        while d != "/":
            if os.path.isdir(os.path.join(d, "state")):
                camp = d
                break
            d = os.path.dirname(d)
    if not camp:
        die("no campaign: pass --campaign or set AIYZEN_CAMPAIGN")
    camp = os.path.abspath(os.path.expanduser(camp))
    if require_state and not os.path.isdir(os.path.join(camp, "state")):
        die(f"not a campaign (no state/): {camp}")
    return camp


def target_of(args, camp):
    return getattr(args, "target", None) or os.environ.get("AIYZEN_TARGET") or os.path.basename(camp)


def env_for(camp, target):
    return dict(os.environ, AIYZEN_CAMPAIGN=camp, AIYZEN_TARGET=target,
                AIYZEN_BASE=os.path.dirname(camp), AIYZEN_HOME=ROOT)


def run_loop_script(script, camp, target, argv):
    path = os.path.join(LOOP, script)
    if not os.path.isfile(path):
        die(f"missing engine loop script: {path}")
    return subprocess.call([sys.executable, path] + list(argv), cwd=camp, env=env_for(camp, target))


def _read_cmdline(pid):
    try:
        return open(f"/proc/{pid}/cmdline", "rb").read().decode("utf-8", "replace")
    except OSError:
        return ""


def _ppid(pid):
    try:
        rest = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()
        return int(rest[1])
    except (OSError, IndexError, ValueError):
        return None


def _kill_group(pid, dry=False):
    cmd = _read_cmdline(pid)
    if "opencode" not in cmd or "matrix" not in cmd:
        say(f"skip pid {pid}: not a matrix worker")
        return False
    if dry:
        say(f"DRY would kill process group {pid}: {cmd[:90]}")
        return True
    try:
        os.killpg(pid, signal.SIGTERM)
    except ProcessLookupError:
        return False
    except PermissionError as exc:
        say(f"denied pid {pid}: {exc}")
        return False
    time.sleep(0.5)
    try:
        os.killpg(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    say(f"killed process group {pid}")
    return True


def orphan_matrix_pids():
    found = []
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        pid = int(name)
        if pid == os.getpid():
            continue
        cmd = _read_cmdline(pid)
        if "opencode" in cmd and "matrix " in cmd and _ppid(pid) == 1:
            found.append(pid)
    return found


def stop_campaign(camp, target, dry=False):
    stopped = 0
    matrix_path = os.path.join(camp, "state", "recon_matrix.json")
    data = None
    try:
        data = json.load(open(matrix_path, encoding="utf-8"))
    except (OSError, ValueError):
        pass
    if isinstance(data, dict) and isinstance(data.get("matrix"), dict):
        for skill, column in data["matrix"].items():
            for model, row in column.items():
                if row.get("status") != "running":
                    continue
                pid = row.get("pid")
                if pid and _kill_group(int(pid), dry):
                    stopped += 1
                if not dry:
                    row.update({"status": "failed", "ended": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                                "reason": "stopped by recon_loop stop"})
        if not dry:
            tmp = matrix_path + ".tmp"
            json.dump(data, open(tmp, "w", encoding="utf-8"), indent=2)
            os.replace(tmp, matrix_path)
    for pid in orphan_matrix_pids():
        if _kill_group(pid, dry):
            stopped += 1
    say(f"stopped {stopped} worker(s)")
    return 0


def cmd_install(args):
    camp = os.path.abspath(os.path.expanduser(args.campaign))
    target = args.target or os.path.basename(camp)
    for d in (camp, os.path.join(camp, "state"), os.path.join(camp, "01_working", "loop"),
              os.path.join(camp, "01_working", "lib"), os.path.join(camp, "01_working", "resume"),
              os.path.join(camp, "00_memory", "loop")):
        os.makedirs(d, exist_ok=True)
    for src, dst in ((LOOP, os.path.join(camp, "01_working", "loop")),
                     (RESUME, os.path.join(camp, "01_working", "resume"))):
        for name in os.listdir(src):
            s, d = os.path.join(src, name), os.path.join(dst, name)
            if os.path.isdir(s):
                shutil.copytree(s, d, dirs_exist_ok=True)
            else:
                shutil.copy2(s, d)
    shutil.copy2(os.path.join(LIB, "lib.sh"), os.path.join(camp, "01_working", "lib", "lib.sh"))

    env_file = os.path.join(camp, "01_working", "loop", "campaign.env")
    if not os.path.exists(env_file):
        text = open(os.path.join(LOOP, "campaign.env.example"), encoding="utf-8").read()
        text = (text.replace("AIYZEN_CAMPAIGN=/path/to/campaign", f"AIYZEN_CAMPAIGN={camp}")
                    .replace("AIYZEN_TARGET=taps_im", f"AIYZEN_TARGET={target}")
                    .replace("AIYZEN_BASE=$HOME/work", f"AIYZEN_BASE={os.path.dirname(camp)}")
                    .replace("AIYZEN_HOME=$HOME/.aiyzen", f"AIYZEN_HOME={ROOT}"))
        open(env_file, "w", encoding="utf-8").write(text)
        say(f"wrote {env_file}")
    else:
        say(f"kept existing {env_file}")

    contract_src = os.path.join(CONTRACT, "skill_contract.json")
    contract_dst = os.path.join(camp, "state", "skill_contract.json")
    if os.path.isfile(contract_src):
        if os.path.isfile(contract_dst):
            shutil.copy2(contract_dst, contract_dst + f".bak-{int(time.time())}")
        shutil.copy2(contract_src, contract_dst)
        say(f"installed contract -> {contract_dst}")

    if args.cron:
        rc = subprocess.call(["bash", os.path.join(camp, "01_working", "resume", "install_campaign_cron.sh"), camp],
                             env=env_for(camp, target))
        say(f"cron installer rc={rc}")
    else:
        say("cron not installed (pass --cron when the pilot is green)")
    say(f"installed into {camp} (target {target})")
    print(f"next: aiyzen recon init --campaign {camp}")
    return 0


def cmd_init(args):
    camp = resolve(args)
    argv = ["--force"] if args.force else []
    if args.skills:
        argv += ["--skills", args.skills]
    if args.models:
        argv += ["--models", args.models]
    if args.allow_paid:
        argv.append("--allow-paid")
    return run_loop_script("recon_matrix.py", camp, target_of(args, camp), ["init"] + argv)


def cmd_status(args):
    camp = resolve(args)
    argv = ["--json"] if args.json else []
    return run_loop_script("recon_matrix.py", camp, target_of(args, camp), ["status"] + argv)


def cmd_probe(args):
    camp = resolve(args)
    argv = ["--workers", str(args.workers), "--timeout", str(args.timeout)]
    if args.models:
        argv += ["--models", args.models]
    return run_loop_script("model_rotation.py", camp, target_of(args, camp), ["probe"] + argv)


def cmd_run(args):
    camp = resolve(args)
    target = target_of(args, camp)
    runner = subprocess.Popen(
        [sys.executable, os.path.join(LOOP, "recon_matrix.py"), "run", "--foreground"],
        cwd=camp, env=env_for(camp, target), start_new_session=True)
    say(f"runner started pid={runner.pid} for {args.minutes} minute(s)")
    try:
        rc = runner.wait(timeout=max(1, args.minutes * 60))
        say(f"runner exited rc={rc}")
        return rc
    except subprocess.TimeoutExpired:
        say(f"{args.minutes} minute budget reached; stopping")
        try:
            runner.terminate()
            runner.wait(timeout=5)
        except (subprocess.TimeoutExpired, OSError):
            try:
                os.killpg(runner.pid, signal.SIGKILL)
            except OSError:
                runner.kill()
        return stop_campaign(camp, target)


def cmd_stop(args):
    camp = resolve(args)
    return stop_campaign(camp, target_of(args, camp), dry=args.dry_run)


def cmd_green(args):
    camp = resolve(args)
    return run_loop_script("green_gate.py", camp, target_of(args, camp), [])


def cmd_monitor(args):
    camp = resolve(args)
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recon_monitor.py")
    argv = [sys.executable, script, "--campaign", camp, "--every", args.every, "--tz", args.tz]
    for flag in ("session",):
        if getattr(args, flag):
            argv += [f"--{flag}", getattr(args, flag)]
    for flag in ("off", "on", "status", "dry_run"):
        if getattr(args, flag):
            argv.append("--" + flag.replace("_", "-"))
    return subprocess.call(argv)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="aiyzen recon", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--campaign")
        p.add_argument("--target")

    p = sub.add_parser("install", help="install the loop into a campaign")
    p.add_argument("--campaign", required=True)
    p.add_argument("--target")
    p.add_argument("--cron", action="store_true")
    p.set_defaults(fn=cmd_install)

    p = sub.add_parser("init", help="build or refresh the skill x model matrix")
    common(p)
    p.add_argument("--skills")
    p.add_argument("--models")
    p.add_argument("--allow-paid", action="store_true")
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_init)

    p = sub.add_parser("status", help="matrix coverage")
    common(p)
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_status)

    p = sub.add_parser("probe", help="probe the free model pool")
    common(p)
    p.add_argument("--models")
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--timeout", type=int, default=150)
    p.set_defaults(fn=cmd_probe)

    p = sub.add_parser("run", help="run the matrix for a bounded number of minutes")
    common(p)
    p.add_argument("--minutes", type=int, default=5)
    p.set_defaults(fn=cmd_run)

    p = sub.add_parser("stop", help="kill running matrix workers")
    common(p)
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_stop)

    p = sub.add_parser("green", help="run the green gate")
    common(p)
    p.set_defaults(fn=cmd_green)

    p = sub.add_parser("monitor", help="install/update/off/status the periodic matrix monitor automation")
    common(p)
    p.add_argument("--session", help="OpenCode session id (default: latest for the campaign dir)")
    p.add_argument("--every", default="30m", help="cadence: 30m, 15m, 2h")
    p.add_argument("--tz", default="Asia/Karachi")
    p.add_argument("--off", action="store_true", help="pause the monitor")
    p.add_argument("--on", action="store_true", help="resume the monitor")
    p.add_argument("--status", action="store_true", help="print the monitor row")
    p.add_argument("--dry-run", action="store_true", help="print the prompt, write nothing")
    p.set_defaults(fn=cmd_monitor)

    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
