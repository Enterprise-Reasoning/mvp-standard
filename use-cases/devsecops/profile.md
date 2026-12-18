# DevSecOps profile (draft)

Discussion draft for the standards committee. Addresses gap DS-8. Everything here lives in `extensions`, so the core standard does not change and Consumers that don't know this profile ignore it (R12).

## Namespace
`org.enterprise-reasoning.devsecops` (provisional: it assumes the project controls `enterprise-reasoning.org`; the committee should confirm). One key is defined so far: `:finding`.

## What goes where
Use the core fields first; the profile adds only what is specific to security findings.

| Need | Use |
|---|---|
| Remediation deadline | Core `decision.due_by` |
| Services or assets the decision covers | Core `decision.subject_refs` |
| Change IDs, pull requests, image digests | Core `external_refs` on actions and approvals |
| Sensitivity of the record | Core `record.handling` |
| Scanner output, advisories, VEX statements | Core `evidence`, with `source_ref` pointing to the document |
| Vulnerability identity, scores, per-asset status | This profile |

## `org.enterprise-reasoning.devsecops:finding`
| Field | Required | Meaning | Reference standard |
|---|---|---|---|
| `vulnerability_id` | yes | The primary identifier | CVE, OSV or vendor ID |
| `aliases` | no | Other identifiers for the same flaw | CVE, OSV, GHSA |
| `affected_component` | yes | The affected package or image | Package URL (purl) |
| `fixed_in` | no | First fixed version, or `null` if none exists | — |
| `severity_score` | no | `{system, base}`, for example `{"system": "CVSS", "base": 9.8}` | CVSS |
| `exploit_probability` | no | Likelihood of exploitation in the next 30 days, 0 to 1 | EPSS |
| `known_exploited` | no | Listed in a known-exploited catalog | CISA KEV |
| `ssvc_decision` | no | The outcome of an SSVC decision tree: `track`, `track*`, `attend` or `act` | SSVC |
| `asset_dispositions` | no | Per asset: `asset`, `status` (`fixed`, `mitigated`, `accepted`, `not_affected`, `open`), optional `action_ref` and `remediate_by` | Status values follow VEX |

Scores are **evidence** inputs. Whether the flaw is reachable or exploitable in this environment is a **claim** in the core record, not a profile field.

## Open points
- Should the profile have a JSON Schema the validator applies when the key is present?
- Is `asset_dispositions` inventory that belongs in the tracker (DS-2), with only `subject_refs` in the record?
- Which keys do examples 2 to 6 need (container image, incident, break-glass access)?
