#!/usr/bin/env python3
"""Add a family-specific INPUTS block to skills that hunt without context.

The block is short by design: where to get the material, what to read first, and
who owns the missing piece. It links the shared map in docs/FEEDERS.md.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SK = ROOT / "skills"

FAMILY = {
"auth": [
 ("engine state", "`state/identities.tsv`, `state/scope.json`, login and session captures", "who exists and which stage each identity reached"),
 ("vault", "`Targets/<t>/Identities/`, `Sessions/`, `Root Causes/`", "accounts already created and flows already seen"),
 ("IdP and app config", "discovery doc, `.well-known`, SAML metadata, OAuth client list", "the trust relationships to abuse"),
 ("token samples", "one live token per role, decoded", "claims, lifetime, binding"),
 ("prior findings", "`findings/`, filed exclusions", "do not re-file a closed auth item"),
],
"access": [
 ("engine state", "`mine/urls.txt`, `state/params.txt`, `state/loop.jsonl`", "the object surface and what was already replayed"),
 ("vault", "`Overview.md`, `Identities/`, prior IDOR findings", "roles, tenants, earlier object tests"),
 ("two live identities", "one per role and per tenant where possible", "an IDOR needs two principals"),
 ("object inventory", "IDs captured from list endpoints, exports and emails", "what to replay"),
 ("API shape", "OpenAPI, JS route tables, error bodies", "batch and alternate selectors"),
],
"injection": [
 ("engine state", "`state/params.txt`, `urls/`, `mine/`", "the injectable parameter surface"),
 ("vault", "`Overview.md`, prior injection findings, `Chains/`", "what was tried and what fired"),
 ("JS and source", "handlers, route tables, bundles with source maps", "where the value is consumed"),
 ("error bodies", "full stack traces, verbose errors, DB/ORM hints", "the parser and the engine"),
 ("WAF notes", "blocked payload log", "which filter shape is already known"),
],
"infra": [
 ("engine state", "`recon/`, host matrix, `state/scope.json`", "hosts, ports, protocols in scope"),
 ("vault", "`Overview.md`, `Chains/`, prior protocol findings", "what was concluded"),
 ("headers and config", "CDN, cache, CORS, HSTS, certificate chain", "the front-end behaviour"),
 ("DNS and CT", "CNAME, SAN, PTR", "origins and names behind the edge"),
 ("proxy notes", "request smuggling and cache tests already run", "avoid repeating a failed parser test"),
],
"client": [
 ("JS bundles", "`urls/js.txt`, `mine/`, source maps", "sinks, handlers, postMessage listeners"),
 ("engine state", "`state/params.txt`, DOM sink inventory", "which parameters reach a sink"),
 ("vault", "prior XSS/DOM findings, `Chains/`", "what was proven and what it reached"),
 ("CSP and headers", "policy, trusted types, frame options", "the control to bypass"),
 ("privileged origins", "admin and support surfaces that render the value", "where stored script pays"),
],
"platform": [
 ("fingerprint", "server header, generator meta, asset paths", "the version gate"),
 ("plugin and theme list", "HTML, JS, readme, changelog", "what is installed and at what version"),
 ("source or changelog", "public repo, release notes", "the vulnerable code path"),
 ("vault", "prior platform findings, filed exclusions", "what was already reported"),
 ("error bodies", "debug page, stack trace", "the actual runtime"),
],
"mobile": [
 ("artifact", "APK/IPA path, version, signer", "what the client actually ships"),
 ("manifest", "exported components, deep links, permissions", "the entry points"),
 ("strings", "endpoints, keys, storage hosts", "the backend surface"),
 ("vault", "prior mobile findings, `Identities/`", "accounts and flows already used"),
 ("runtime notes", "pinning, instrumentation, device state", "what a replay needs"),
],
"ai": [
 ("engine state", "model and tool config, prompts, tool schemas", "what the agent can do"),
 ("vault", "prior AI findings, `Chains/`", "what fired and what it reached"),
 ("corpus", "documents and pages the model reads", "the indirect injection surface"),
 ("tool inventory", "MCP servers, scopes, approval gates", "the confused-deputy path"),
 ("session notes", "cross-session memory, retention", "poisoning persistence"),
],
"web3": [
 ("artifacts", "contract source, ABI, deployed address, verified bytecode", "what is live"),
 ("engine state", "chain, RPC, token params, holder distribution", "the economic model"),
 ("vault", "prior contract findings, `Chains/`", "what was proven"),
 ("docs", "tokenomics, admin keys, upgrade path", "the trust assumptions"),
 ("fork notes", "local fork and test harness", "where a PoC can run safely"),
],
"recon": [
 ("scope", "`state/scope.json`, `scope.md`, program rules", "what may be touched"),
 ("vault", "`Overview.md`, `Sessions/`, `Evidence/`", "what was already mapped"),
 ("corpus", "subs, DNS, CT, ASN, JS-derived hosts", "the raw surface"),
 ("engine state", "`recon/`, `mine/`, coverage ledger", "what is tested and what is not"),
 ("prior findings", "filed exclusions", "do not re-map a closed host as new"),
],
"escalation": [
 ("finding", "request, response, control, evidence path", "what actually fired"),
 ("engine state", "`ESCALATION_LEDGER.md`, `state/thinking.jsonl`", "which premises were already mutated"),
 ("vault", "`Root Causes/`, `Chains/`, prior escalations", "the class and its siblings"),
 ("class matrix", "`escalation-on-landing`", "the ladder for this class"),
 ("hard gates", "what is missing: second tenant, victim capture, owned domain", "the exact unlock"),
],
"kill": [
 ("findings", "confirmed results with evidence", "candidate paths"),
 ("engine state", "kill queue, chains, coverage", "what is open"),
 ("vault", "`Chains/`, `Root Causes/`, `Reports/`", "what is already composed"),
 ("asset inventory", "what counts as terminal for this target", "the endpoint of the path"),
 ("gates", "what is missing to prove the last hop", "the unlock"),
],
"chaining": [
 ("findings", "two or more confirmed results with captures", "the links"),
 ("engine state", "`state/chains.jsonl`, transition attempts", "what was already joined"),
 ("vault", "`Chains/`, `Root Causes/`", "the graph"),
 ("identities", "who can perform each step", "the actor per edge"),
 ("gates", "missing transition, missing tenant, missing capture", "the unlock"),
],
"verification": [
 ("claim", "finding, request, response, control", "what must be proven"),
 ("engine state", "`state/verification/`, retest log", "what was run"),
 ("vault", "`Evidence/`, `Reports/`", "the proof on record"),
 ("scope", "program rules, exclusions", "whether it counts"),
 ("repro", "clean run notes, environment delta", "reproducibility"),
],
"reporting": [
 ("findings", "the validated set and their evidence", "what is reportable"),
 ("engine state", "`state/reports/`, triage verdicts", "what is ready"),
 ("vault", "`Reports/`, `Evidence/`, `Root Causes/`", "the narrative and the leaf links"),
 ("platform rules", "scope, severity model, caps, exclusions", "the format"),
 ("gate output", "`hostile-gate-runner` verdict", "whether it may be delivered"),
],
"hostile": [
 ("report", "the draft and its exact reproduction steps", "what is being tested"),
 ("bundle", "evidence package, hashes, captures", "what exists to check"),
 ("engine state", "gate runs, prior verdicts", "what was already run"),
 ("vault", "`Reports/`, `Evidence/`", "the leaf links"),
 ("gates", "operator input needed to run the repro", "the unlock"),
],
"audit": [
 ("engine state", "`state/`, `audit/`, `findings/`, coverage ledger", "what was actually tested"),
 ("vault", "`vault-graph.json`, `vault-gaps.tsv`, `Sessions/`", "which claims exist and how they connect"),
 ("database", "findings, assets, intents, activity", "the authoritative set"),
 ("prior audits", "`MISSED.md`, followups", "what was already found missing"),
 ("scope", "program rules", "what counts as a gap"),
],
"memory": [
 ("engine state", "`state/`, `audit/`, `findings/`", "the machine truth"),
 ("vault", "`Work Hub.md`, `Targets/`, `Sessions/`", "the readable mirror"),
 ("findings", "the nodes to write with provenance", "what to record"),
 ("graph", "`vault-graph.json`, `vault-gaps.tsv`", "what is broken"),
 ("prior session", "latest session note", "where the last run stopped"),
],
"orchestration": [
 ("scope", "`state/scope.json`, program rules", "the boundary"),
 ("engine state", "`state/loop.jsonl`, `state/rank.tsv`, budget", "where the campaign is"),
 ("vault", "`Overview.md`, latest `Sessions/`", "the state a human can read"),
 ("categories", "`categories.json`, `route-skills`", "which set to launch"),
 ("gates", "budget, stall, operator decision", "when to stop"),
],
"tooling": [
 ("payload references", "`security-arsenal`, wordlists, gf patterns", "what to send"),
 ("engine state", "`state/params.txt`, `urls/`", "where to send it"),
 ("vault", "prior tests and dead ends", "do not repeat"),
 ("capture setup", "proxy, CA, scope filters", "how to record"),
 ("rate rules", "program limits", "how fast"),
],
"business": [
 ("state", "`state/business/model.json`", "the model"),
 ("vault", "`Overview.md`, `Identities/`, `Chains/`", "actors and money paths"),
 ("bundle", "price, plan, seat, coupon strings", "client-side rules"),
 ("api", "plan objects, quota, errors", "server-side rules"),
 ("docs", "pricing, help, ToS, invoices", "the intended rules"),
],
}

SKIP = {"route-skills", "categories"}


def family_of(cat_ids):
    for c in cat_ids:
        if c in FAMILY and c not in ("testing",):
            return c
    for c in cat_ids:
        if c == "testing":
            return "injection"
    return None


def main():
    cats = json.loads((ROOT / "categories.json").read_text(encoding="utf-8"))["categories"]
    cat_of = {}
    for c in cats:
        for s in c["skills"]:
            cat_of.setdefault(s, []).append(c["id"])

    added = 0
    for p in sorted(SK.glob("*/SKILL.md")):
        n = p.parent.name
        t = p.read_text(encoding="utf-8")
        if "superseded_by:" in t or n in SKIP:
            continue
        if re.search(r"## (FEEDERS|CONTEXT|INPUTS)\b", t, re.I):
            continue
        fam = family_of(cat_of.get(n, []))
        if not fam:
            continue
        rows = FAMILY[fam]
        table = "\n".join(f"| {a} | {b} | {c} |" for a, b, c in rows)
        block = f"""## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
|---|---|---|
{table}

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

"""
        if "## ROUTING AND BOUNDARY" in t:
            t = t.replace("## ROUTING AND BOUNDARY", block + "## ROUTING AND BOUNDARY", 1)
        else:
            t = t.rstrip() + "\n\n" + block
        p.write_text(t, encoding="utf-8")
        added += 1
    print("inputs blocks added:", added)
    return 0


if __name__ == "__main__":
    sys.exit(main())
