# Frameworks, business impact and consequence language

Use this file in the Impact Part 3. Add only the frameworks the finding actually touches. Do not paste a full compliance matrix into every report; choose the rows that are evidenced.

## Consequence selection

| Question | Section to add | Evidence needed |
|---|---|---|
| Personal data exposed | Privacy and data protection | data classes, record count, sample |
| Card or payment data touched | Payment and financial | PAN/SAD scope, transaction value |
| Money, credits or balances move | Financial exposure | amount, repeatability, capital required |
| Tenant or account boundary crossed | Technical blast radius | second tenant proof |
| Availability or workflow stops | Business continuity | duration, affected users, SLA |
| Sector rule applies | Regulatory compliance | rule name, obligation, notification duty |
| Trust or brand harm | Business consequence | public exposure, customer action, support cost |

## Privacy and data protection

State the data classes and volume. Distinguish direct identifiers, sensitive categories, and inferred data.

- GDPR: personal data breach, Article 33 notification within 72 hours where risk is likely.
- DPDPA: personal data breach notification to the Data Protection Board and affected persons.
- CCPA/CPRA: categories of personal information, sale or sharing exposure.
- Sector rules: HIPAA for health data, FERPA for education records.

Do not claim a regulator will act. State the obligation the exposure triggers and the evidence that the data class is present.

## Payment and financial

- PCI DSS: whether the exposed data is cardholder data, sensitive authentication data, or only a token.
- Transaction value: bounded by a single account, a tenant, or the platform maximum.
- Settlement exposure: refunds, chargebacks, credit notes, wallet balances.
- Repeatability: one time, per request, per cycle, or compounding.

## Business continuity

- Revenue at risk: monthly or annualized, with the assumption stated.
- User impact: number of accounts, tenants or regions.
- Workflow impact: blocked onboarding, checkout, support, or reporting.
- Contractual impact: SLA credits, enterprise commitments, audit findings.

## Regulatory and compliance

Name the rule, the obligation and the evidence. Common examples:

| Rule | Trigger | Report language |
|---|---|---|
| GDPR Art. 32 | missing technical control | "The missing control falls short of the technical measure expected for this data class." |
| GDPR Art. 33 | breach risk | "The exposure triggers the 72-hour assessment obligation." |
| PCI DSS 3.4 | PAN display | "The response returns the full PAN where masking is required." |
| PCI DSS 7.1 | access control | "Access is not limited by business need." |
| SOC 2 CC6 | logical access | "The control does not operate for the sampled path." |
| ISO 27001 A.8 | asset access | "Access to the asset is not restricted to the authorized role." |
| HIPAA 164.312 | ePHI access | "Access to ePHI is not unique to the authorized user." |

## Technical blast radius

Describe what the first success enables next: another service, a tenant, an admin plane, a data store, a CI pipeline, a partner integration, or a support channel. One noun per hop. Stop when the next hop requires an assumption.

## Neutral language

- Say "the response returns the full card number" not "the system leaks sensitive data".
- Say "a second tenant can read the record" not "tenants are not isolated".
- Say "the endpoint accepts the id without an ownership check" not "IDOR vulnerability exists".
- Quantify where possible. If a number is estimated, label it as an estimate and give the basis.
