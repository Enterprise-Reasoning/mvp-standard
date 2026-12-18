# DevSecOps use case: scope note

Discussion draft for the standards committee. Not an adopted requirement. All organizations, services and identifiers are fictional.

## Summary
- **The model fits security decisions.** A severity score is evidence, "exploitable here" is a claim, options are ranked with fallbacks, and authority depends on the option (an agent may patch alone; a risk acceptance needs a named person).
- **Eleven gaps, ten of them core,** grouped into four concepts (plans, time limits, authority, external references) and small fixes. Nine are drafted as optional fields; plans are sufficient for now and record integrity stays open.
- **Why a security team would adopt it.** The same records produce program metrics with no extra work: time to remediate, SLA compliance, open exceptions and their approvers, outcomes per plan version (white paper section 8).
- **Next:** a time-limited risk acceptance for a container image with no upstream fix.

## Scope
- **In:** corporate production and development environments, and any device or third-party system with a path into them (an administrator's laptop, a vendor-run CI server).
- **Out for now:** the office network, unless it has such a path.

Two angles:
- **A. Security decisions as a use case:** what this folder covers. *In progress.*
- **B. Security of Enterprise Reasoning itself:** tampered records, planted precedents, prompt injection through evidence, agent impersonation. *Later; record integrity is pulled forward as gap DS-11.*

## Actors
The smallest reliable set for an organization with dev teams and small DevSecOps, product and program teams.

| Actor | Type | Team | Role in the record |
|---|---|---|---|
| Finding agent | AI agent | DevSecOps | `event`, `evidence`; re-scans and writes the `outcome` |
| Remediation agent | AI agent | Dev teams | `options`, `claims`, `execution` |
| CI/CD pipeline | Software | Dev teams | Test, scan and deploy results as `evidence`, tied to the build |
| Guardrail agent | AI agent | DevSecOps | Approves what a plan allows; escalates the rest |
| Impact agent | AI agent | Product | Customer impact; drafts customer messages |
| Program agent | AI agent | Program | Deadlines, open exceptions, metrics |
| Security lead, tech lead, product owner, program manager | Human | One per team | Own their team's plan; approve what no plan covers |

Rules: the actor that proposes a change never approves it; plan conditions are checked against pipeline evidence; a different actor confirms the outcome; every agent works under a plan approved by a named person. Routine fixes need no human; people join only when no plan covers the decision. The validator checks the first rule for agents (R17) and that a plan-based approval names its plan (R16).

## Topic areas
| Area | Decisions it covers | Status |
|---|---|---|
| **Vulnerability management** | Patch, mitigate or accept a weakness in code, images, third-party products or devices | Example 1 drafted |
| **Threat detection and incident response** | Respond to a suspected intrusion (alert, unusual outbound transfer, repeated attempts): contain, preserve evidence or keep the service up; whether to notify regulators | Example 3 planned |
| **Access and privilege** | Roles for people, pipelines and agents; break-glass; access to customer data with the customer's approval | Example 4 planned |
| **Configuration and policy compliance** | Allow or block a change that breaks a baseline, such as a public object store or an endpoint open to any IP | Backlog |
| **Data protection and governance** | PII and payment data (PCI DSS); residency, transfer, retention and data-subject rights (GDPR), including for the records themselves | Backlog |
| **AI agent guardrails** | What an agent may do alone, and who grants it | Covered by the plan and authority concepts |

## Vulnerability sources, and what each asks of the Decision Record
| Source | Who owns the fix | What the Decision Record must capture |
|---|---|---|
| Code, configuration and dependencies | The organization | Reachability as a **claim**, separate from the score (**evidence**); routine fixes pre-approved by a plan |
| Container and OS images | The organization, depending on upstream | **Options** beyond patching; a named **approver** and an **expiry** for risk acceptance |
| Penetration tests | The organization | The report as **evidence**; severity as a **claim** the team may dispute |
| Third-party products (self-hosted or SaaS) | The vendor fixes; the organization follows up | Vendor communications (fix date, explanation, impact) as **evidence**; interim controls as **options**; a **due date** |
| Devices and network hardware | The vendor fixes; the organization deploys | The path into prod/dev as **context**; one decision for a whole fleet (**subjects**) |
| Leaked secrets | The organization | Rotate and revoke as **options**; whether the secret was used as a **claim** |
| Malicious packages | The organization | A link to an incident record; containment as the **decision** |

## Worked examples
Each follows [the use-case template](../TEMPLATE.md). Exceptions, incidents and privileged access come first: that is where reasoning is lost today and what auditors ask for.
1. **Critical vulnerability in a library owned by the organization:** [library-vulnerability.md](library-vulnerability.md). Full record [`devsecops-library-vulnerability.json`](../../examples/devsecops-library-vulnerability.json); minimal record [`devsecops-minimal.json`](../../examples/devsecops-minimal.json): the least an adopter must produce, plus `granted_by` to show where an agent's approval comes from. *Drafted.*
2. Container image with no upstream fix: time-limited risk acceptance.
3. Suspected data exfiltration detected by an unusual outbound transfer.
4. Break-glass access during an incident.
5. Vendor advisory for a SaaS product the organization cannot patch: vendor engagement plus interim controls.
6. Later: an infrastructure-as-code change that would open a public endpoint.

## Standards to reference, not reinvent
Security identifiers and scores travel in the extension defined in the [DevSecOps profile](profile.md).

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
