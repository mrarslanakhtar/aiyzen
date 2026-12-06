# Module: Cloud and Infrastructure

Load for cloud accounts, buckets, IAM, metadata, Kubernetes, CI/CD, and exposed services.

---

## Classes and what pays

| Class | Root cause to prove | Executed proof |
|---|---|---|
| Public storage | Bucket or blob policy allows anonymous access | Object listed and read |
| IAM privilege escalation | Policy allows a role to escalate via a permission | Escalated credential used |
| Metadata SSRF | Workload identity reachable from a request | Temporary credentials retrieved |
| Exposed service | Dashboard, registry, or admin endpoint unauthenticated | Authenticated action performed |
| Kubernetes | Anonymous API, kubelet, dashboard, RBAC | Pod exec or secret read |
| CI/CD | Workflow injection, runner poisoning, OIDC trust | Secret printed or artifact replaced |
| Secret leakage | Key in repo, image, bundle, or log | Key used against the service |
| Public snapshot | Database or disk snapshot shared publicly | Data read |
| Dangling DNS | Record points to an unclaimed resource | Resource claimed |

---

## Impact vocabulary

data exposure (state the object count and fields); credential theft; privilege escalation; compute abuse; supply-chain compromise; service takeover; cost amplification.

Quantify: objects, records, roles, spend, persistence.

---

## Proof bar

| Claim | Minimum proof |
|---|---|
| Public bucket | Anonymous list and get, with object names |
| IAM escalation | `sts get-caller-identity` before/after |
| Metadata | Credential JSON retrieved through the request |
| Exposed service | Unauthenticated request returning privileged data |
| Kubernetes | `kubectl` from outside, or raw API call |
| CI/CD | Workflow run with the injected value in the log |
| Secret | Key used successfully; scope stated |

Show the control: the same request without the credential fails.

---

## Severity anchors

- Data sensitivity and volume.
- Privilege reached and whether it can escalate further.
- Blast radius (account, organization, tenant).
- Persistence and detection.
- Whether the resource is production.
- Cost or availability impact.

---

## Typical conditionals

- Cloud provider and region.
- Organization or account boundary.
- IAM policy version.
- Public access block setting.
- Cluster version and admission controllers.
- Repository visibility.

---

## Common triager rebuttals

| Rebuttal | Answer |
|---|---|
| "Public by design" | Show the object class or the adjacent private bucket |
| "No sensitive data" | List the fields and the count |
| "Read-only key" | Show what the read reaches, or escalate |
| "Requires an account" | Show anonymous access |
| "Third-party service" | Check scope; if out, say so |

---

## Title nouns

bucket policy, trust policy, instance profile, metadata route, service account, role binding, runner, workflow, snapshot, registry, dashboard.

---

## Pitfalls

- Calling a bucket public without listing it.
- Reporting a key without using it.
- Ignoring that an organization-level policy blocks the path.
- Testing a staging account and reporting production impact.
- Forgetting that a metadata response may be cached or proxied.
