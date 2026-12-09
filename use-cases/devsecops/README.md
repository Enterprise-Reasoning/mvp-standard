# DevSecOps use case: scope note

Discussion draft for the standards committee. Not an adopted requirement. All organizations, services and identifiers are fictional.

## Summary
- **The model fits security decisions.** A severity score is evidence, "exploitable here" is a claim, options are ranked with fallbacks, and authority depends on the option (an agent may patch alone; a risk acceptance needs a named person).
- **Eleven gaps, ten of them core.** They reduce to four general concepts (plans, time limits, authority, external references) plus a few small fixes. Only one is security-specific.
- **Why a security team would adopt it.** The records that explain each decision also produce program metrics with no extra work: time to remediate, SLA compliance, open exceptions and who approved them, and outcomes per plan version (white paper section 8).
- **Next:** a time-limited risk acceptance for a container image with no upstream fix.

## Scope
- **In:** corporate production and development environments, and any device or third-party system with a direct or indirect path into them (an administrator's laptop, a build agent, a vendor-run CI server).
- **Out for now:** the office network, unless it has such a path.

Two angles:
- **A. Security decisions as a use case:** what this folder covers. *In progress.*
- **B. Security of Enterprise Reasoning itself:** tampered records, planted precedents that grant agents autonomy, prompt injection through evidence, agent impersonation, confidentiality of records. *Later; needs A's examples first. Record integrity is pulled forward as gap DS-11.*

## Actors
The smallest set that keeps the process reliable in an organization with dev teams, a small DevSecOps team, a product and marketing team and a program team. Each maps to a record `contributor` type.

| Actor | Type | Team | Role in the record |
|---|---|---|---|
| Finding agent | AI agent | DevSecOps | Writes the `event` and `evidence`; re-scans after the change and writes the `outcome` |
| Remediation agent | AI agent | Dev teams | Proposes `options` and `claims`; makes the change (`execution`) |
| CI/CD pipeline | Software | Dev teams | Supplies test, scan and deploy results as `evidence`, tied to the exact build; deploys only an approved build |
| Guardrail agent | AI agent | DevSecOps | Approves only what a plan allows; escalates everything else |
| Impact agent | AI agent | Product | Assesses customer impact; drafts customer and disclosure messages |
| Program agent | AI agent | Program | Tracks deadlines, open exceptions and metrics across records |
| Security lead, tech lead, product owner, program manager | Human | One per team | Own their team's plan; approve what no plan covers |

Rules:
- The actor that proposes a change never approves it.
- Plan conditions are checked against pipeline evidence, not the proposer's word.
- An outcome is confirmed by a different actor from the one that made the change.
- Every agent works under a plan approved by a named person.

Routine fixes need no human. A person is brought in only when no plan covers the decision; product joins only when customers are affected. The standard cannot yet express approval granted by a plan or the rule against self-approval (gaps DS-9 and DS-6), so today these rules are followed, not validated.

## Topic areas
| Area | Decisions it covers | Status |
|---|---|---|
| **Vulnerability management** | Patch, mitigate or accept a weakness in code, images, third-party products or devices | Example 1 drafted |
| **Threat detection and incident response** | Respond to a suspected intrusion (security alert, secondary alert, unusual outbound transfer, repeated attempts): contain, preserve evidence or keep the service up; whether to notify regulators (for example GDPR's 72 hours) | Example 3 planned |
| **Access and privilege** | Grant roles to people, pipelines and AI agents; break-glass during incidents; support access to customer data with the customer's approval; agents acting for customers | Example 4 planned |
| **Configuration and policy compliance** | Allow or block a change that breaks a baseline: a publicly readable object store, an endpoint open to any IP, missing DDoS protection (CIS Benchmarks, AWS Well-Architected, vendor hardening guides) | Backlog |
| **Data protection and governance** | Handle PII and payment data (PCI DSS); residency, cross-border transfer, retention and data-subject rights under regimes such as GDPR, including for the records themselves | Backlog |
| **AI agent guardrails** | What an agent may do alone, and who grants it | Covered by the plan and authority concepts |

## Vulnerability sources, and what each asks of the Decision Record
| Source | Who owns the fix | What the Decision Record must capture |
|---|---|---|
| Code, configuration and dependencies owned by the organization | The organization | Reachability as a **claim**, separate from the published score (**evidence**); **authority** pre-approved by a plan for routine fixes |
| Container and OS images built by the organization | The organization, depending on upstream fixes | **Options** beyond patching (compensating control, risk acceptance); a named **approver** and an **expiry** |
| Penetration tests | The organization | The tester's report as **evidence**; severity as a **claim** the service team may dispute, with both views kept |
| Third-party products (self-hosted or SaaS) | The vendor builds the fix; the organization owns the follow-up | Vendor communications (fix date, explanation, impact on the organization) as **evidence**; interim controls as **options**; a **due date** to revisit when the vendor responds |
| Devices (phones, laptops and their management agents, network hardware) | The vendor builds the fix; the organization deploys it through device management | The path into prod/dev as **context**; one decision applying to a whole fleet (**subjects**) |
| Leaked secrets (keys, tokens, passwords in code or logs) | The organization | **Options** of rotate and revoke; a **claim** about whether the secret was used, backed by access logs |
| Malicious packages (supply-chain attack, not a flaw) | The organization | A link to an incident record; containment as the **decision** |

## Worked examples
Each follows [the use-case template](../TEMPLATE.md). In priority order: exceptions, incidents and privileged access come first because that is where reasoning is lost today (spreadsheets, email approvals, incident chat channels) and what auditors and regulators ask for.
1. **Critical vulnerability in a library owned by the organization:** [library-vulnerability.md](library-vulnerability.md). Full record [`devsecops-library-vulnerability.json`](../../examples/devsecops-library-vulnerability.json); minimal record [`devsecops-minimal.json`](../../examples/devsecops-minimal.json) showing the least an adopter must produce. *Drafted.*
2. Container image with no upstream fix: time-limited risk acceptance.
3. Suspected data exfiltration detected by an unusual outbound transfer.
4. Break-glass access during an incident.
5. Vendor advisory for a SaaS product the organization cannot patch: vendor engagement plus interim controls.
6. Later: an infrastructure-as-code change that would open a public endpoint.

## Standards to reference, not reinvent
| Purpose | Standards |
|---|---|
| Identify what is affected | CVE, OSV, package URL, SPDX and CycloneDX (SBOMs) |
| Score and prioritize | CVSS, EPSS, known-exploited catalogs (CISA KEV), SSVC |
| State exploitability | VEX (CSAF or OpenVEX) |
| Exchange findings and intelligence | SARIF, STIX and TAXII |
| Respond to incidents | NIST SP 800-61, MITRE ATT&CK, CACAO (security playbooks, close to the reusable-plan idea) |
| Secure the supply chain | NIST SSDF, SLSA, in-toto |
| Map decisions to controls | CIS Benchmarks, NIST CSF, NIST 800-53, ISO 27001 |

## Open questions for the committee
1. Workstream, or a domain profile under AI-enabled SDLC or SRE? Decide after examples 2 and 3.
2. Are the four gap concepts (plans, time limits, authority, external references) the right core additions?
3. How should records that describe unfixed weaknesses or contain customer data be handled when exchanged, including across regions with different data-governance rules?
