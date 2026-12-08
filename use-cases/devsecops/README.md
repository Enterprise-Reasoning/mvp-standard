# DevSecOps use case: scope note

Discussion draft for the standards committee. Not an adopted requirement. All organizations, services and identifiers are fictional.

## Purpose
Test whether the v0.2 Decision Record carries security decisions in software delivery and operations without losing their meaning, and record what is missing. Method, as in the SRE and live-event examples: worked example, element-by-element mapping, gaps.

Security fits the standard well: a severity score is evidence but "exploitable here" is a claim; options are ranked with routine fallbacks; authority depends on the option (an agent may patch alone, a risk acceptance needs a named person); and the same triage plan is reused for every advisory (white paper sections 4–5, core requirement 2).

## Scope
- **In:** corporate production and development environments, and any device or third-party system with a direct or indirect path into them (an administrator's laptop, a build agent, a vendor-run CI server).
- **Out for now:** the office network, unless it has such a path.

## Two angles
- **A. Security decisions as a use case** — findings, triage, remediation, detection and incident response, access and risk decisions. *In progress.*
- **B. Security of Enterprise Reasoning itself** — tampered records or planted precedents that grant agents autonomy, prompt injection through evidence, agent impersonation, confidentiality of records. *Later; needs A's examples first.*

## Topic areas
| Area | Covers | Status |
|---|---|---|
| **Vulnerability management** | Findings in code, libraries and runtimes; container and OS images; penetration tests; vendor advisories for self-hosted and SaaS products; devices with a path into prod/dev | Example 1 drafted, for review |
| **Threat detection and incident response** | A suspected intrusion signalled by a security alert, a secondary alert (for example an unusual login after a phishing report), an unusual increase in outbound data transfer (possible exfiltration), or repeated intrusion attempts; triage (real or false positive), containment, eradication, recovery and notification duties | Not started. Strong fit: claims under high uncertainty, objectives that conflict (contain fast vs preserve forensic evidence vs keep the service up), staged decisions, and regulatory notification clocks (for example GDPR's 72 hours to notify a supervisory authority). Example 1's compromise assessment of partner-gateway belongs here |
| **Configuration and policy compliance** | Infrastructure-as-code and live-configuration checks against baselines (no publicly readable object stores, no endpoints open to any IP, DDoS protection in place); vendor guidance (AWS Well-Architected, database and API vendor hardening guides) | Not started |
| **Access and privilege** | Roles of developers, operators, security operators, pipelines and AI agents on code, infrastructure, logs and metrics; break-glass during incidents; roles on customer-facing applications, support access to customer data with customer approval, AI agents acting on behalf of customers | Not started; partly touched by gap DS-6 |
| **Data protection and governance** | Storage standards for PII and payment data (for example PCI DSS); regional and global data-governance regimes such as GDPR: data residency, cross-border transfer, retention and deletion, lawful basis, data-subject rights | Not started; touched by gap DS-7. Also applies to the records themselves: a record that cites personal data, or is exchanged between agents in different regions, is subject to the same rules |
| **AI agent guardrails** | What an agent may do alone, and who grants it | Touched by gap DS-9 (authority granted by a plan) |

These areas are a backlog of what was raised, not a commitment to cover each one. Incident response and break-glass access are the strongest candidates outside vulnerability management: both are time-pressured, approved and audited decisions.

## Vulnerability sources, and what each asks of the Decision Record
Each source produces a differently shaped decision. The last column says which parts of the record carry the weight, so examples can be chosen to test each shape.

| Source | Who owns the fix | What the Decision Record must capture |
|---|---|---|
| Code, configuration and dependencies owned by the organization | The organization | Reachability as a **claim**, separate from the published score (**evidence**); **authority** pre-approved by a plan for routine fixes (DS-9) |
| Container and OS images built by the organization | The organization, depending on upstream fixes | **Options** beyond patching (compensating control, risk acceptance); a named **approver** and an **expiry** (DS-3, DS-6) |
| Penetration tests | The organization | The tester's report as **evidence**; severity as a **claim** the service team may dispute, with both views kept |
| Third-party products (self-hosted or SaaS) | The vendor builds the fix; the organization owns the follow-up | Vendor communications (fix date, explanation, impact on the organization) as **evidence**; interim controls as **options**; a **due date** to revisit when the vendor responds (DS-3) |
| Devices (phones, laptops and their management agents, network hardware) | The vendor builds the fix; the organization deploys it through device management | The path into prod/dev as **context**; one decision applying to a whole fleet (**subjects**, DS-2) |
| Leaked secrets (keys, tokens, passwords in code or logs) | The organization | **Options** of rotate and revoke; a **claim** about whether the secret was used, backed by access logs |
| Malicious packages (supply-chain attack, not a flaw) | The organization | A link to an incident record; containment as the **decision** |

## Worked examples
In priority order. Examples 2 to 4 come first because exceptions, incidents and privileged access are where reasoning is lost today (spreadsheets, email approvals, incident chat channels) and what auditors and regulators ask for.
1. **Critical vulnerability in a library owned by the organization** — [library-vulnerability.md](library-vulnerability.md), record [`examples/devsecops-library-vulnerability.json`](../../examples/devsecops-library-vulnerability.json). Drafted, for review.
2. Container image with no upstream fix: time-limited risk acceptance. *Tests DS-3, DS-6, DS-9.*
3. Suspected data exfiltration detected by an unusual outbound transfer: contain, preserve evidence, or keep the service up, and whether to notify. *Tests objective priority, staged decisions (open issue 16), DS-3, DS-7.*
4. Break-glass access during an incident. *Tests DS-3, DS-6, DS-10.*
5. Vendor advisory for a SaaS product the organization cannot patch: vendor engagement (fix date, explanation, impact) plus interim controls. *Tests DS-3, DS-8.*
6. Later: an IaC change that would open a public endpoint.

## Standards to reference, not reinvent
CVE and OSV (identifiers), CVSS and EPSS (scoring), known-exploited catalogs such as CISA KEV, SPDX and CycloneDX (SBOMs), VEX and SSVC (exploitability statements and decision outcomes), SARIF (scanner output), NIST SSDF, SLSA and in-toto (supply chain), CIS Benchmarks (configuration baselines), NIST CSF, NIST 800-53 and ISO 27001 (control frameworks, for mapping decisions to controls), NIST SP 800-61 (incident handling), MITRE ATT&CK (adversary techniques), STIX and TAXII (threat-intelligence exchange), and CACAO (security playbooks, close to the reusable-plan idea).

## Open questions for the committee
1. Workstream, or a domain profile under AI-enabled SDLC or SRE? Decide after examples 2 and 3.
2. Which gaps are core (every domain) and which belong to a DevSecOps profile? Example 1 proposes a split.
3. How should records that describe unfixed weaknesses or contain customer data be handled when exchanged, including across regions with different data-governance rules?
