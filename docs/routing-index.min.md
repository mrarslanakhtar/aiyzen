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
| the next move needs the SubQ council (Savant survey + Snap decision over the whole state) | `subq-council` |
| the proof needs a real browser: SPA route, login flow, click, or download | `browse-browser` |
| the GraphQL layer sits in front of a ledger, wallet or payment backend | `hunt-fintech-graphql` |
| the response is cached under a static path and served to another user | `hunt-cache-deception` |
| the ready set passed the gate and must enter the operator queue | `report-lifecycle` |
| the endpoint is unthrottled and a credential is worth guessing | `hunt-brute-force` |
| the payload class is already known but the move is missing | `escalation-on-landing` |
| the model needs the hub, identities or prior money chains | `obsidian-memory` |
| the exact request/response must be captured and replayed | `caido-traffic` |
| the edge is an identity-trust failure of any other shape | `identity-impersonation` |
| the auth bypass is the entry to a full account takeover | `hunt-auth-bypass` |
| which chain to pursue, or whether it reaches an asset | `total-kill` |
| a chain link exists but the transition will not fire | `exploit-completion` |
| the edge is federated identity, SSO or session trust | `hunt-ato`, `hunt-oauth-dcr`, `hunt-saml` |
| the finding keeps failing and needs a different lens | `escalation-thinking` |
| the client deliverable must survive the hostile gate | `hostile-gate-runner` |
| thinking is exhausted, combine with another finding | `chain-hunt` |
| the assertion grants a session and can be replayed | `hunt-session` |
| the relation graph is ready for archived endpoints | `historical-sweep` |
| suspect an untested surface is hiding the answer | `what-did-imiss` |
| the platform already holds a matching submission | `triage-audit` |
| too many weak leads to rank, outside the council | `impact-first` |
