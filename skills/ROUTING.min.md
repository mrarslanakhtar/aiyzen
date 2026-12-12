# Routing index (compact)

Read before choosing a skill. Full map: skills/ROUTING.md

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
| the finding keeps failing and needs a different lens | `escalation-thinking` |
| a chain link exists but the transition will not fire | `exploit-completion` |
| thinking is exhausted, combine with another finding | `chain-hunt` |
| suspect an untested surface is hiding the answer | `what-did-imiss` |
| GET is protected but PATCH/POST/DELETE are not | `hunt-write-gap` |
| proof exists but the evidence package is thin | `evidence-hygiene`, `evidence-pack` |
| the same shape should be checked elsewhere | `hunt-variant` |
| variant hunting dried up, audit coverage | `host-coverage`, `what-did-imiss` |
| which finding deserves the next attempt | `impact-first`, `total-kill` |
| run and record one attempt in isolation | `escalation-attempts` |
| attempt succeeded, needs formal proof | `verification-gate` |
| a hole in the chain nobody has tested | `hunt-variant`, `what-did-imiss` |
| surface mapped, no class identified | `security-arsenal`, `test-matrix` |
| signed or obfuscated client traffic | `hunt-api-misconfig`, `js-deobfuscation` |
| the campaign is stalled or drifting | `campaign-autopilot`, `total-kill` |
| coverage doubt or a suspected skip | `recon-ledger`, `what-did-imiss` |
| the class playbook for a finding | `escalation-on-landing`, `hunt-api-misconfig`, `hunt-llm-ai` |
