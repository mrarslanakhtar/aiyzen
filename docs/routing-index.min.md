# Routing index (compact)

Full map: `ROUTING.md`.

| Need | Load |
|---|---|
| a finding is confirmed and needs to get stronger | `escalation-on-landing` |
| the payload will not land | `exploit-completion` |
| two findings should combine | `chain-hunt` |
| it needs formal proof | `verification-gate` |
| the campaign needs one path to an asset | `total-kill` |
| coverage doubt, something untested | `what-did-imiss` |
| the GraphQL layer sits in front of a ledger, wallet or payment backend | `hunt-fintech-graphql` |
| the response is cached under a static path and served to another user | `hunt-cache-deception` |
| the payload class is already known but the move is missing | `escalation-on-landing` |
| the auth bypass is the entry to a full account takeover | `hunt-auth-bypass` |
| which chain to pursue, or whether it reaches an asset | `total-kill` |
| a chain link exists but the transition will not fire | `exploit-completion` |
| the finding keeps failing and needs a different lens | `escalation-thinking` |
| the client deliverable must survive the hostile gate | `hostile-gate-runner` |
| thinking is exhausted, combine with another finding | `chain-hunt` |
| suspect an untested surface is hiding the answer | `what-did-imiss` |
| GET is protected but PATCH/POST/DELETE are not | `hunt-write-gap` |
| proof exists but the evidence package is thin | `evidence-hygiene`, `evidence-pack` |
| the whole set needs ranking before reporting | `triage-audit` |
| the proof should be a node with its evidence | `obsidian-memory` |
| the evidence needs a self-contained package | `evidence-pack` |
| the same shape should be checked elsewhere | `hunt-variant` |
| a failed verdict goes back to the author | `report-director` |
| variant hunting dried up, audit coverage | `host-coverage`, `what-did-imiss` |
| which finding deserves the next attempt | `impact-first`, `total-kill` |
| run and record one attempt in isolation | `escalation-attempts` |
| a proven claim needs its evidence node | `verification-gate` |
| a hole in the chain nobody has tested | `hunt-variant`, `what-did-imiss` |
