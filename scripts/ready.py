#!/usr/bin/env python3
"""ready.py - print the readiness line only when the machine is actually configured.

Runs the verifier, then on success prints `AIYZEN IS CONFIGURED AND READY TO USE`.
On defects prints the list and exits 1. Optional key check warns without blocking.

    python3 ready.py [--require-keys]
"""
import os
import subprocess
import sys

HOME = os.path.expanduser("~")
S = os.path.dirname(os.path.abspath(__file__))


def main():
    v = subprocess.run([sys.executable, os.path.join(S, "verify_install.py")], capture_output=True, text=True)
    if v.returncode != 0:
        print((v.stdout or v.stderr).strip())
        print("AIYZEN IS NOT READY - fix the defects above and run this again")
        return 1
    env = os.path.join(HOME, ".aiyzen", "env")
    keys = []
    if os.path.isfile(env):
        keys = [l.split("=", 1)[0] for l in open(env, encoding="utf-8", errors="replace")
                if "=" in l and l.split("=", 1)[1].strip() and not l.startswith("#")]
    if not keys:
        print("keys: none set in ~/.aiyzen/env (add one, or run `opencode auth login`) - engine still works")
        if "--require-keys" in sys.argv:
            return 1
    else:
        print(f"keys: {len(keys)} configured")
    print("AIYZEN IS CONFIGURED AND READY TO USE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
