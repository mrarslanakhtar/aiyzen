#!/usr/bin/env python3
"""param_diff.py - parameter wordlist diff, live vs historical (backlog C14).

A parameter that the old frontend sent and the new one does not is a backend
assumption worth testing (mass assignment, ignored filter, legacy flag). This
tool is offline: it reads what is already on disk.

    python3 param_diff.py --campaign ~/work/example-campaign

Sources:
  live:  state/js-diff/ext/live_params.txt, query strings of urls/clean.txt
  hist:  state/js-diff/ext/hist_params.txt, query strings of urls/*.arch.txt and urls/archive*.txt
Output:
  state/params_live.txt  params_hist.txt  params_diff.txt (historical only)
  state/params_wordlist.txt   name<TAB>sources(live,hist)  ranked by historical-only first
"""
import argparse
import glob
import os
import re
import urllib.parse

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
HEXISH = re.compile(r"^[0-9a-f]{12,}$")
SKIP = {"", "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "fbclid", "gclid"}


def read(path):
    try:
        return [l.strip() for l in open(path, errors="replace") if l.strip()]
    except OSError:
        return []


def url_params(paths):
    out = set()
    for p in paths:
        for line in read(p):
            if "?" not in line:
                continue
            q = urllib.parse.urlsplit(line).query
            for k, _v in urllib.parse.parse_qsl(q, keep_blank_values=True):
                if k and k not in SKIP and not HEXISH.match(k):
                    out.add(k)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))

    live = set(read(os.path.join(camp, "state", "js-diff", "ext", "live_params.txt")))
    live |= url_params([os.path.join(camp, "urls", "clean.txt")])
    hist = set(read(os.path.join(camp, "state", "js-diff", "ext", "hist_params.txt")))
    hist |= url_params(glob.glob(os.path.join(camp, "urls", "*.arch.txt")) +
                       glob.glob(os.path.join(camp, "urls", "archive*.txt")))
    live = {x for x in live if x not in SKIP and not HEXISH.match(x)}
    hist = {x for x in hist if x not in SKIP and not HEXISH.match(x)}
    diff = sorted(hist - live)
    st = os.path.join(camp, "state")
    os.makedirs(st, exist_ok=True)
    for name, s in (("params_live.txt", live), ("params_hist.txt", hist), ("params_diff.txt", diff)):
        open(os.path.join(st, name), "w").write("\n".join(sorted(s)) + ("\n" if s else ""))
    rows = []
    for p in sorted(live | hist):
        src = ",".join(x for x in (("live" if p in live else ""), ("hist" if p in hist else "")) if x)
        rank = 0 if (p in hist and p not in live) else (1 if p in live else 2)
        rows.append((rank, p, src))
    with open(os.path.join(st, "params_wordlist.txt"), "w") as fh:
        fh.write("name\tsources\n")
        for _rank, p, src in sorted(rows):
            fh.write(f"{p}\t{src}\n")
    print(f"params: live {len(live)}, hist {len(hist)} -> {len(diff)} historical-only")
    for p in diff[:15]:
        print("  hist-only", p)


if __name__ == "__main__":
    main()
