"""Generates schema/er-record-0.2.schema.json. Kept as a script so definitions stay DRY."""
import json, sys
ID = {"type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9._-]*$", "maxLength": 128}
TS = {"type": ["string", "null"], "format": "date-time"}
TSR = {"type": "string", "format": "date-time"}
STR = {"type": "string", "minLength": 1}
NSTR = {"type": ["string", "null"]}
def ids(): return {"type": "array", "items": {"$ref": "#/$defs/id"}}
def obj(props, required, **kw):
    d = {"type": "object", "properties": props, "required": required, "additionalProperties": False}
    d.update(kw); return d
text_item = obj({"id": {"$ref": "#/$defs/id"}, "description": STR}, ["description"])
defs = {
 "id": ID,
 "text_item": text_item,
 "contributor": obj({
   "id": {"$ref": "#/$defs/id"},
   "type": {"enum": ["human", "ai_agent", "software", "organization"]},
   "name": STR, "role": STR}, ["id", "type", "name"]),
 "objective": obj({
   "id": {"$ref": "#/$defs/id"}, "description": STR,
   "priority": {"type": "integer", "minimum": 1, "description": "PROPOSED. Rank when objectives conflict; 1 wins."},
   "success_criteria": {"type": "array", "items": {"$ref": "#/$defs/text_item"}}},
   ["id", "description", "success_criteria"]),
 "evidence": obj({
   "id": {"$ref": "#/$defs/id"}, "description": STR,
   "kind": {"enum": ["observation", "test_result", "record", "history", "document", "other"], "description": "PROPOSED."},
   "source_ref": NSTR, "observed_at": TS,
   "measurement_window": {"type": ["object", "null"], "properties": {"start": TSR, "end": TSR}, "required": ["start", "end"], "additionalProperties": False},
   "limitations": {"type": "array", "items": {"$ref": "#/$defs/text_item"}}},
   ["id", "description", "source_ref", "observed_at", "limitations"]),
 "claim": obj({
   "id": {"$ref": "#/$defs/id"}, "statement": STR,
   "about": {"enum": ["situation", "action_effect", "other"], "description": "PROPOSED. Separates diagnosis confidence from action confidence."},
   "evidence_refs": ids(),
   "conflicting_evidence_refs": ids(),
   "uncertainty": obj({"description": STR, "assessment": NSTR,
       "would_change_if": {"type": "string", "description": "PROPOSED. New evidence that would change the conclusion."}},
       ["description", "assessment"])},
   ["id", "statement", "evidence_refs", "uncertainty"]),
 "activation_condition": obj({"id": {"$ref": "#/$defs/id"}, "description": STR,
   "reevaluate_after": {"type": "string", "description": "ISO 8601 duration, e.g. PT5M"}}, ["description"]),
 "option": obj({
   "id": {"$ref": "#/$defs/id"}, "description": STR,
   "rank": {"type": "integer", "minimum": 1, "description": "PROPOSED. Producer preference, 1 = most preferred. Unique within the record. Agents use it to choose the next option when a preferred one is unavailable or not approved."},
   "proposed_by_ref": {"$ref": "#/$defs/id"},
   "supporting_evidence_refs": ids(), "opposing_evidence_refs": ids(),
   "objectives_advanced_refs": ids(), "objectives_compromised_refs": ids(),
   "possible_outcomes": {"type": "array", "items": {"$ref": "#/$defs/text_item"}, "description": "Anticipated results, benefits and harms."},
   "uncertainties": {"type": "array", "items": {"$ref": "#/$defs/text_item"}, "description": "What is unknown about the option."},
   "tested_status": obj({"status": {"enum": ["production", "load_test", "never", "unknown"]},
       "evidence_refs": ids()}, ["status"]),
   "time_to_effect": {"type": "string", "description": "PROPOSED. ISO 8601 duration."}},
   ["id", "rank", "description", "supporting_evidence_refs", "opposing_evidence_refs", "objectives_advanced_refs",
    "objectives_compromised_refs", "possible_outcomes", "uncertainties"]),
 "rejected_option": obj({"option_ref": {"$ref": "#/$defs/id"}, "rationale": STR}, ["option_ref", "rationale"]),
 "fallback_option": obj({"option_ref": {"$ref": "#/$defs/id"},
   "activation_conditions": {"type": "array", "items": {"$ref": "#/$defs/activation_condition"}},
   "rationale": NSTR}, ["option_ref", "activation_conditions"]),
 "step": obj({
   "id": {"$ref": "#/$defs/id"}, "producer_ref": {"$ref": "#/$defs/id"}, "description": STR,
   "type": {"enum": ["calculation", "comparison", "inference", "judgment", "validation", "other"], "description": "PROPOSED; from white paper step types."},
   "performed_at": TS,
   "input_refs": ids(), "output_refs": ids(), "rationale": NSTR},
   ["id", "producer_ref", "description", "input_refs", "output_refs", "rationale"]),
 "requirement": obj({
   "id": {"$ref": "#/$defs/id"}, "description": STR,
   "option_refs": dict(ids(), description="PROPOSED. Options this approval applies to; empty/absent = whole record."),
   "approver_role": STR, "approver_ref": {"$ref": "#/$defs/id"}, "policy_refs": ids()},
   ["id", "description"]),
 "approval": obj({
   "id": {"$ref": "#/$defs/id"}, "requirement_ref": {"$ref": "#/$defs/id"},
   "result": {"enum": ["approved", "rejected"]},
   "decided_by_ref": {"$ref": "#/$defs/id"}, "decided_at": TS, "rationale": NSTR},
   ["id", "requirement_ref", "result", "decided_by_ref"]),
 "action": obj({"id": {"$ref": "#/$defs/id"}, "description": STR, "option_ref": {"$ref": "#/$defs/id"},
   "performed_by_ref": {"$ref": "#/$defs/id"}, "performed_at": TS}, ["id", "description"]),
 "outcome": obj({"id": {"$ref": "#/$defs/id"}, "description": STR, "observed_at": TS,
   "decision_ref": {"$ref": "#/$defs/id"}, "evidence_refs": ids()}, ["id", "description"]),
}
schema = {
 "$schema": "https://json-schema.org/draft/2020-12/schema",
 "$id": "https://example.org/enterprise-reasoning/er-record-0.2.schema.json",
 "title": "Enterprise Reasoning Decision Record 0.2 (DRAFT)",
 "description": "Working draft. Fields marked PROPOSED are not in the original sample and need committee review. Cross-reference integrity is checked by tools/validate.py, not by this schema.",
 "type": "object",
 "required": ["schema_version", "record", "objectives", "question", "event", "context", "evidence",
              "claims", "options", "reasoning", "recommendation", "decision_authority", "decision",
              "execution", "outcomes", "extensions"],
 "additionalProperties": False,
 "properties": {
  "schema_version": {"const": "0.2"},
  "record": obj({
    "id": {"$ref": "#/$defs/id"}, "version": STR,
    "status": {"enum": ["draft", "in_review", "approved", "superseded", "withdrawn"]},
    "created_at": TSR, "updated_at": TSR,
    "previous_version_ref": NSTR, "plan_ref": NSTR,
    "contributors": {"type": "array", "minItems": 1, "items": {"$ref": "#/$defs/contributor"}}},
    ["id", "version", "status", "created_at", "updated_at", "previous_version_ref", "plan_ref", "contributors"]),
  "objectives": {"type": "array", "minItems": 1, "items": {"$ref": "#/$defs/objective"}},
  "question": STR,
  "event": obj({"description": STR, "occurred_at": TS,
      "scope": {"type": "string", "description": "PROPOSED."}}, ["description", "occurred_at"]),
  "context": obj({"description": STR,
      "baseline": {"oneOf": [{"type": "null"}, {"$ref": "#/$defs/text_item"}]},
      "service_targets": {"type": "array", "items": {"$ref": "#/$defs/text_item"}, "description": "PROPOSED. SLOs / service targets."},
      "constraints": {"type": "array", "items": {"$ref": "#/$defs/text_item"}},
      "definition_refs": {"type": "array", "items": STR}},
      ["description", "baseline", "constraints", "definition_refs"]),
  "evidence": {"type": "array", "items": {"$ref": "#/$defs/evidence"}},
  "claims": {"type": "array", "items": {"$ref": "#/$defs/claim"}},
  "options": {"type": "array", "minItems": 1, "items": {"$ref": "#/$defs/option"}},
  "reasoning": {"type": "array", "items": {"$ref": "#/$defs/step"}},
  "recommendation": {"oneOf": [{"type": "null"}, obj({"recommended_option_refs": ids(), "rationale": STR,
      "producer_ref": {"$ref": "#/$defs/id"}}, ["recommended_option_refs", "rationale", "producer_ref"])]},
  "decision_authority": obj({
    "oversight_mode": {"type": "string", "description": "Vocabulary undefined; open issue."},
    "policy_refs": {"type": "array", "items": STR},
    "requirements": {"type": "array", "items": {"$ref": "#/$defs/requirement"}},
    "approvals": {"type": "array", "items": {"$ref": "#/$defs/approval"}},
    "escalation_conditions": {"type": "array", "items": {"$ref": "#/$defs/text_item"}}},
    ["oversight_mode", "policy_refs", "requirements", "approvals", "escalation_conditions"]),
  "decision": obj({"id": {"$ref": "#/$defs/id"},
    "status": {"enum": ["pending", "made", "deferred"]},
    "selected_option_refs": ids(),
    "rejected_options": {"type": "array", "items": {"$ref": "#/$defs/rejected_option"}},
    "fallback_options": {"type": "array", "items": {"$ref": "#/$defs/fallback_option"}},
    "decided_by_ref": {"$ref": "#/$defs/id"},
    "decided_at": TS, "rationale": NSTR}, ["id", "status", "selected_option_refs", "rejected_options", "fallback_options"]),
  "execution": obj({"status": {"enum": ["not_recorded", "planned", "in_progress", "completed", "failed", "rolled_back"]},
    "actions": {"type": "array", "items": {"$ref": "#/$defs/action"}},
    "deviations": {"type": "array", "items": {"$ref": "#/$defs/text_item"}, "description": "PROPOSED. Failures or departures from the decision."}},
    ["status", "actions"]),
  "outcomes": {"type": "array", "items": {"$ref": "#/$defs/outcome"}},
  "extensions": {"type": "object", "propertyNames": {"pattern": "^[a-z0-9-]+(\\.[a-z0-9-]+)+:[A-Za-z0-9_.-]+$"},
      "description": "Keys must be namespaced, e.g. org.example:key."},
 },
 "$defs": defs,
}
json.dump(schema, open(sys.argv[1], "w"), indent=2); print("wrote", sys.argv[1])
