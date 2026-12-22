#!/usr/bin/env python3
"""loop_paths.py - one resolver for every loop script.

Resolution order: exported env, then a `campaign.env` found by walking up from the
current directory (root, loop/ or zenguard/), then a directory that already looks
like a campaign (has state/), then a last-resort default.
"""
import os


def campaign():
    env = os.environ.get("AIYZEN_CAMPAIGN")
    if env:
        return os.path.abspath(os.path.expanduser(env))
    d = os.getcwd()
    while d != "/":
        for cand in (os.path.join(d, "campaign.env"),
                     os.path.join(d, "loop", "campaign.env"),
                     os.path.join(d, "zenguard", "campaign.env")):
            if os.path.isfile(cand):
                for line in open(cand, errors="replace"):
                    if line.strip().startswith("AIYZEN_CAMPAIGN="):
                        return os.path.abspath(os.path.expanduser(
                            line.split("=", 1)[1].strip().strip('"').strip("'")))
        if os.path.isdir(os.path.join(d, "state")):
            return d
        d = os.path.dirname(d)
    raise SystemExit("no campaign found: set AIYZEN_CAMPAIGN or run inside a campaign directory")


def target(c=None):
    return os.environ.get("AIYZEN_TARGET") or os.path.basename(c or campaign())


def base(c=None):
    return os.environ.get("AIYZEN_BASE") or os.path.dirname(c or campaign())
