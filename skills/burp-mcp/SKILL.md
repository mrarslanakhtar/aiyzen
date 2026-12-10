---
name: burp-mcp
part: test
description: "Use the Burp Suite MCP server (PortSwigger, http://127.0.0.1:9876/mcp) from inside OpenCode: capture real proxy traffic, replay and mutate in Repeater, run active checks, and bind every confirmed finding to the exact request/response Burp recorded. The hands-on evidence layer next to trace.py. Use whenever Burp is running and a test needs a real capture, a replay, or a mutation. 中文触发词：Burp、MCP、代理历史、Repeater、抓包、复现"
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# burp-mcp: the proxy in your pocket

## MISSION

Burp exposes its proxy, Repeater, history and scanner to OpenCode over MCP (tools named
`burp_*`, connected at `http://127.0.0.1:9876/mcp`). Use them to test the way a human
does: watch the real request in proxy history, replay it with one change, and keep the
exact request/response as evidence. This is the capture layer that makes evidence exist
by construction rather than the model retyping it.

## WHEN

- Burp is running with the MCP extension enabled (default `127.0.0.1:9876`).
- `burp_*` tools are available in the session (verify with `opencode mcp list` -> `burp connected`).
- If the connection drops, restart Burp or toggle the MCP `Enabled` checkbox; OpenCode reconnects.

## IRON RULES

1. **Capture, do not paste.** Take the request/response from proxy history; cite it, do
   not retype it.
2. **Replay in Repeater for proof.** A reproduction is a Repeater round trip with the
   expected observation, not a description of one.
3. **Mutate one axis.** Identity, parameter, method, path, or header, one at a time, so the
   delta is attributable.
4. **Mind the approval prompts.** Burp asks before sending a request or reading history;
   keep Burp visible. For unattended runs, enable auto-approve in the MCP tab.
5. **A hung tool is an approval.** If a `burp_*` call hangs, check Burp for a pending
   approval before retrying.
6. **Read-only by default.** Active/intrusive scans only after `scope_check` passes; record
   an operator approval for anything intrusive.
7. **Bind every finding to a Burp request.** The evidence path points at the history entry
   or Repeater round trip.

## DEPTH CONTRACT

| Stage | Work | Exit condition |
|---|---|---|
| B1 capture | send the request through the proxy or find it in history | a captured exchange |
| B2 replay | send to Repeater and reproduce the expected observation | a round trip with the expected result |
| B3 mutate | change one axis and observe the delta | each mutation recorded |
| B4 record | write the finding with the Burp request reference | evidence bound |
| B5 confirm | hand the confirmed exchange to `finding_value` and the critic | value scored |

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | Burp not connected | toggle MCP enabled, restart, `opencode mcp list` |
| B | a finding cites a paste, not a history entry | re-capture through Burp |
| C | two axes changed at once | split the test |
| D | a `burp_*` call hangs | check Burp approval |
| E | intrusive scan with no approval | get approval first |

## SEVERITY

Severity follows the demonstrated exchange, not the tool that produced it. A clean
Repeater round trip that shows cross-user data is High; the same request without the
cross-user delta is not.

## OUTPUT

```text
findings/<id>.md          the finding, citing the Burp request/response
state/traffic.jsonl       trace.py rows when the agent used the recording proxy too
```

## HANDOFF

- Confirmed exchange -> `finding_value.py` (score) and `hostile-triager-mock` (critic).
- Source->sink leads -> `hunt-variant` for the family.
- Weak finding -> `escalation-thinking` (iterate/escalate/chain).

## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish. Stop at READY_FOR_OPERATOR_REVIEW.