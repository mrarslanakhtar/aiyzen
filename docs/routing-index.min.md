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
| the endpoint is unthrottled and a credential is worth guessing | `hunt-brute-force` |
| the payload class is already known but the move is missing | `escalation-on-landing` |
| the model needs the hub, identities or prior money chains | `obsidian-memory` |
| the auth bypass is the entry to a full account takeover | `hunt-auth-bypass` |
| which chain to pursue, or whether it reaches an asset | `total-kill` |
| a chain link exists but the transition will not fire | `exploit-completion` |
| the finding keeps failing and needs a different lens | `escalation-thinking` |
| the client deliverable must survive the hostile gate | `hostile-gate-runner` |
| thinking is exhausted, combine with another finding | `chain-hunt` |
| the assertion grants a session and can be replayed | `hunt-session` |
| suspect an untested surface is hiding the answer | `what-did-imiss` |
| the surface is mapped and the class needs tests | `test-matrix` |
| the finding set needs disposition, not coverage | `triage-audit` |
| GET is protected but PATCH/POST/DELETE are not | `hunt-write-gap` |
| the reset or invite flow leaks a token by mail | `hunt-forgot-password` |
| proof exists but the evidence package is thin | `evidence-hygiene`, `evidence-pack` |
| the `state` parameter is missing or reusable | `hunt-csrf` |
| the workspace belongs to an active campaign | `campaign-autopilot` |
| the evidence needs a self-contained package | `evidence-pack` |
| the body is merged into an object prototype | `hunt-prototype-pollution` |
