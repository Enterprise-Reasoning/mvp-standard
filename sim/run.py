#!/usr/bin/env python3
"""Trigger an incident and run the Producer and Consumer agents, with a human commander in the loop.

  python3 sim/run.py --scenario a                      # live agents (needs ANTHROPIC_API_KEY), you are the commander
  python3 sim/run.py --scenario b --commander reject-first
  python3 sim/run.py --scenario a --mode stub          # no API key: deterministic stand-in agents
"""
import re, argparse, datetime, json, os, pathlib, sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "tools"))
try:
    import validate  # noqa: E402
except ModuleNotFoundError as e:
    sys.exit(f"Missing dependency '{e.name}'. Run sim/setup.sh once, then use sim/run.sh instead of python3 sim/run.py.")
import stub      # noqa: E402

MODEL = os.environ.get("ER_SIM_MODEL", "claude-sonnet-5-5")

class Env:
    """The world the agents can see: metrics up to 'now', events, and past decision records."""
    def __init__(self, scenario):
        d = json.load(open(HERE / "data" / f"{scenario}.json"))
        self.scenario, self.now, self.series, self.events = scenario, d["now"], d["series"], d["events"]
    def list_series(self):
        return [{"name": k, "latest": v[self.now]} for k, v in self.series.items()]
    def get_series(self, name, from_min=0, to_min=None):
        to = self.now if to_min is None else min(int(to_min), self.now)
        if name not in self.series: return {"error": f"unknown series {name}", "available": list(self.series)}
        return {"name": name, "start_minute": int(from_min), "values": self.series[name][int(from_min):to + 1]}
    def get_events(self, from_min=0, to_min=None):
        to = self.now if to_min is None else min(int(to_min), self.now)
        return [e for e in self.events if from_min <= e["minute"] <= to]
    def list_history(self):
        out = []
        for p in sorted((HERE / "history").glob("*.json")):
            r = json.load(open(p)); x = r["extensions"].get(stub.PREC, {})
            out.append({"id": r["record"]["id"], "question": r["question"], "decided": r["decision"]["status"],
                        "root_cause_class": x.get("root_cause_class"), "action_class": x.get("action_class")})
        return out
    def read_history(self, id):
        p = HERE / "history" / f"{id}.json"
        return p.read_text() if p.exists() else json.dumps({"error": f"no such record {id}"})

def check_record(rec):
    errs = [f"schema: {'/'.join(map(str, e.absolute_path))}: {e.message}" for e in validate.V.iter_errors(rec)]
    return errs or validate.check(rec)

class Commander:
    """The human incident commander. interactive = you; the others are scripted for tests/demos."""
    def __init__(self, mode, log):
        self.mode, self.log, self.asked = mode, log, 0
    def __call__(self, briefing, options):
        self.asked += 1
        opts = sorted(options, key=lambda o: o["rank"])
        if self.mode == "interactive":
            print("\n" + "=" * 70 + "\nCOMMANDER DECISION NEEDED\n" + briefing)
            for o in opts: print(f"  [{o['rank']}] {o['id']}: {o['description']}")
            print("Type the number or id of the option to APPROVE (e.g. 1), 'r <number> [reason]' to REJECT, or 'd' to defer.")
            def pick(tok):
                tok = tok.strip().strip("[]")
                for o in opts:
                    if tok == str(o["rank"]) or tok == o["id"]: return o
            while True:
                a = input("> ").strip()
                m = re.match(r"(?i)^(r|reject)\s+(\S+)\s*(.*)$", a)
                if m and pick(m.group(2)):
                    ans = {"answer": "rejected", "option_id": pick(m.group(2))["id"], "comment": m.group(3) or "Rejected by commander"}
                    break
                if a.lower() in ("d", "defer"):
                    ans = {"answer": "deferred", "option_id": None, "comment": "Commander deferred"}; break
                m = re.match(r"(?i)^(?:a|approve)?\s*(\S+)$", a)
                if m and pick(m.group(1)):
                    ans = {"answer": "approved", "option_id": pick(m.group(1))["id"],
                           "comment": input("Reason (optional): ").strip() or "Approved by commander"}
                    break
                print(f"  Not understood: {a!r}. Valid option numbers: {[o['rank'] for o in opts]}. Example: 1   or   r 1 too risky   or   d")
        else:
            first = opts[0]["id"]
            reject = self.mode == "reject-all" or (self.mode == "reject-first" and self.asked == 1)
            ans = ({"answer": "rejected", "option_id": first, "comment": "Too risky during the promotion"} if reject
                   else {"answer": "approved", "option_id": None if self.asked == 1 else opts[min(self.asked - 1, len(opts) - 1)]["id"],
                         "comment": "Approved by commander (scripted)"})
            print(f"\n[commander:{self.mode}] {ans['answer']} {ans['option_id'] or ''} - {ans['comment']}")
        self.log(f"HUMAN COMMANDER asked: {briefing}\n  answered: {json.dumps(ans)}")
        return ans

# ----- live agents -------------------------------------------------------------------------------------------------
def tool(name, desc, props=None, req=()):
    return {"name": name, "description": desc, "input_schema": {"type": "object", "properties": props or {}, "required": list(req)}}

DATA_TOOLS = [
    tool("list_series", "List metric series names with their latest value."),
    tool("get_series", "Per-minute values of one series. Minute 0 = 09:00Z. Cannot read past 'now'.",
         {"name": {"type": "string"}, "from_min": {"type": "integer"}, "to_min": {"type": "integer"}}, ["name"]),
    tool("get_events", "Deploys, flag changes, business events and alarms in a minute range.",
         {"from_min": {"type": "integer"}, "to_min": {"type": "integer"}}),
    tool("list_history", "List past decision records with their root_cause_class and action_class."),
    tool("read_history", "Read one past decision record in full.", {"id": {"type": "string"}}, ["id"]),
]

def run_agent(name, system, user, tools, handlers, done, log, max_turns=40):
    import anthropic
    client = anthropic.Anthropic()
    msgs = [{"role": "user", "content": user}]
    for _ in range(max_turns):
        resp = client.messages.create(model=MODEL, max_tokens=16000, system=system, tools=tools, messages=msgs)
        msgs.append({"role": "assistant", "content": resp.content})
        for b in resp.content:
            if b.type == "text" and b.text.strip(): log(f"{name}: {b.text.strip()}")
        if resp.stop_reason != "tool_use": return
        results = []
        for b in resp.content:
            if b.type != "tool_use": continue
            try: out = handlers[b.name](**b.input)
            except Exception as e: out = {"error": f"{type(e).__name__}: {e}"}
            log(f"{name} -> {b.name}({json.dumps(b.input)[:160]})  =>  {json.dumps(out)[:200]}")
            results.append({"type": "tool_result", "tool_use_id": b.id, "content": out if isinstance(out, str) else json.dumps(out)})
        msgs.append({"role": "user", "content": results})
        if done(): return
    raise RuntimeError(f"{name} did not finish in {max_turns} turns")

def prompt(name):
    return ((HERE / "prompts" / name).read_text()
            .replace("{POLICY}", (HERE / "policy.md").read_text())
            .replace("{SCHEMA}", (HERE.parent / "schema/er-record-0.2.schema.json").read_text()))

def live_producer(env, log, rid, alarm):
    box = {}
    def submit(record):
        errs = check_record(record)
        if errs: return {"ok": False, "errors": errs}
        box["rec"] = record; return {"ok": True}
    h = dict(list_series=env.list_series, get_series=env.get_series, get_events=env.get_events,
             list_history=env.list_history, read_history=env.read_history, submit_record=submit)
    tools = DATA_TOOLS + [tool("submit_record", "Validate and submit the Decision Record.", {"record": {"type": "object"}}, ["record"])]
    run_agent("PRODUCER", prompt("producer.md"), f"Alarm: {alarm}\nIncident minute (now): {env.now}\nUse record id: {rid}",
              tools, h, lambda: "rec" in box, log)
    if "rec" not in box: raise RuntimeError("Producer produced no valid record")
    return box["rec"]

def live_consumer(env, log, rec, commander):
    box = {}
    def finalize(record):
        errs = check_record(record)
        if errs: return {"ok": False, "errors": errs}
        box["rec"] = record; return {"ok": True}
    def ask(briefing, options): return commander(briefing, options)
    h = dict(list_series=env.list_series, get_series=env.get_series, get_events=env.get_events,
             list_history=env.list_history, read_history=env.read_history, finalize_record=finalize, ask_human=ask)
    tools = DATA_TOOLS + [
        tool("ask_human", "Ask the human incident commander to decide. Returns {answer: approved|rejected|deferred, option_id, comment}.",
             {"briefing": {"type": "string"}, "options": {"type": "array", "items": {"type": "object", "properties": {
                 "id": {"type": "string"}, "rank": {"type": "integer"}, "description": {"type": "string"}}, "required": ["id", "rank", "description"]}}},
             ["briefing", "options"]),
        tool("finalize_record", "Validate and submit the final Decision Record.", {"record": {"type": "object"}}, ["record"])]
    run_agent("CONSUMER", prompt("consumer.md"), "Decision Record to act on:\n" + json.dumps(rec, indent=1),
              tools, h, lambda: "rec" in box, log)
    if "rec" not in box: raise RuntimeError("Consumer produced no valid final record")
    return box["rec"]


# ----- CLI agents (claude -p, codex exec, ...) ----------------------------------------------------------------------
# CLI agents have no custom tools, so everything they need is in the prompt and they reply with JSON.
CLI_ADDENDUM = """

## IMPORTANT: no tools in this run
You cannot call tools. Everything you would fetch is in the DATA section below (metrics per minute from minute 0 to now,
events, and all past records). Ignore instructions above that mention calling tools; do the same work by reading the data.
Reply with ONE JSON object and nothing else (no prose, no code fences). {REPLY}
"""

def data_dump(env):
    return ("\n\n## DATA\nnow = minute %d (minute 0 = 2026-10-28T09:00:00Z)\n\nMETRICS (per-minute values, index = minute):\n%s\n\nEVENTS:\n%s\n\nHISTORY (past Decision Records):\n%s\n"
            % (env.now, "\n".join(f"{k}: {json.dumps(v[:env.now + 1])}" for k, v in env.series.items()),
               json.dumps(env.events), "\n".join(json.dumps(json.loads(env.read_history(h["id"]))) for h in env.list_history())))

def extract_json(text):
    dec = json.JSONDecoder()
    for i, ch in enumerate(text):
        if ch == "{":
            try: return dec.raw_decode(text[i:])[0]
            except ValueError: continue
    raise ValueError("no JSON object found in reply")

def cli_call(cmd, text, cwd, log, who):
    import shlex, subprocess
    log(f"{who}: calling `{cmd}` ({len(text)} chars of prompt)")
    r = subprocess.run(shlex.split(cmd), input=text, capture_output=True, text=True, cwd=cwd, timeout=900)
    if r.returncode != 0: raise RuntimeError(f"`{cmd}` failed (exit {r.returncode}).\n  stderr: {r.stderr.strip()[:500] or '(empty)'}\n  stdout: {r.stdout.strip()[:500] or '(empty)'}\n"
                                       "  Try it by hand: echo 'say hi' | " + cmd)
    return r.stdout

def cli_producer(env, log, rid, alarm, cmd, cwd):
    base = (prompt("producer.md") + CLI_ADDENDUM.replace("{REPLY}", "The object is the complete Decision Record.")
            + data_dump(env) + f"\n\nAlarm: {alarm}\nIncident minute (now): {env.now}\nUse record id: {rid}\n")
    feedback = ""
    for attempt in range(1, 4):
        out = cli_call(cmd, base + feedback, cwd, log, "PRODUCER")
        try:
            rec = extract_json(out); errs = check_record(rec)
        except ValueError as e:
            rec, errs = None, [str(e)]
        if rec and not errs: return rec
        log(f"PRODUCER attempt {attempt} invalid: {errs[:5]}")
        feedback = "\n\nYour previous reply was rejected. Fix these errors and reply again with the full record:\n" + "\n".join(f"- {e}" for e in errs[:20])
    raise RuntimeError("Producer produced no valid record after 3 attempts")

def cli_consumer(env, log, rec, commander, cmd, cwd):
    reply = ('Reply with either {"ask_human": {"briefing": "...", "options": [{"id": "...", "rank": 1, "description": "..."}]}} '
             'to ask the commander, or {"record": <complete final Decision Record>} when done.')
    base = (prompt("consumer.md") + CLI_ADDENDUM.replace("{REPLY}", reply) + data_dump(env)
            + "\n\nDecision Record to act on:\n" + json.dumps(rec) + "\n")
    convo = ""
    for step in range(1, 9):
        out = cli_call(cmd, base + convo, cwd, log, "CONSUMER")
        try:
            msg = extract_json(out)
        except ValueError as e:
            convo += f"\n\nYour previous reply was not valid JSON ({e}). Reply again.\n"; continue
        if "ask_human" in msg:
            q = msg["ask_human"]; ans = commander(q["briefing"], q["options"])
            convo += f"\n\nYou asked the commander: {json.dumps(q)}\nThe commander answered: {json.dumps(ans)}\nContinue.\n"
            continue
        final = msg.get("record", msg); errs = check_record(final)
        if not errs: return final
        log(f"CONSUMER step {step} record invalid: {errs[:5]}")
        convo += "\n\nYour record was rejected. Fix these errors and reply again with the full record:\n" + "\n".join(f"- {e}" for e in errs[:20]) + "\n"
    raise RuntimeError("Consumer produced no valid final record")

# ----- main --------------------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", choices=["a", "b"], required=True, help="a: reco saturation (precedent exists); b: bad deploy (no precedent)")
    ap.add_argument("--mode", choices=["live", "cli", "stub"], default="live",
                    help="live: Anthropic API (needs key); cli: a command-line agent; stub: no model")
    ap.add_argument("--cli-cmd", default="claude -p", help='command that reads a prompt on stdin and prints the reply, e.g. "claude -p" or "codex exec -"')
    ap.add_argument("--commander", choices=["interactive", "approve", "reject-first", "reject-all"], default="interactive")
    args = ap.parse_args()
    scenario = f"scenario_{args.scenario}"
    env = Env(scenario)
    out = HERE / "out" / f"{scenario}-{args.mode}-{datetime.datetime.now():%H%M%S%f}"
    out.mkdir(parents=True, exist_ok=True)
    lines = []
    def log(s): lines.append(s); print(s, flush=True)
    alarm = [e for e in env.events if e["type"] == "alarm"][-1]["description"]
    log(f"# {scenario} ({args.mode}); incident at minute {env.now}; alarm: {alarm}")
    commander = Commander(args.commander, log)
    rid = f"rr-checkout-{args.scenario.upper()}-{env.now}"
    log("\n## Producer")
    rec = (stub.stub_producer(env) if args.mode == "stub" else cli_producer(env, log, rid, alarm, args.cli_cmd, out)
           if args.mode == "cli" else live_producer(env, log, rid, alarm))
    errs = check_record(rec)
    if errs: print("PRODUCER RECORD INVALID:", *errs, sep="\n  - "); return 1
    (out / "producer_record.json").write_text(json.dumps(rec, indent=2))
    log(f"Producer record {rec['record']['id']} valid. Recommended: {rec['recommendation']['recommended_option_refs']}")
    log("\n## Consumer")
    if args.mode == "stub": final, _ = stub.stub_consumer(env, rec, commander)
    elif args.mode == "cli": final = cli_consumer(env, log, rec, commander, args.cli_cmd, out)
    else: final = live_consumer(env, log, rec, commander)
    errs = check_record(final)
    if errs: print("FINAL RECORD INVALID:", *errs, sep="\n  - "); return 1
    (out / "decision_record.json").write_text(json.dumps(final, indent=2))
    d = final["decision"]
    log(f"\n## Result\ndecision: {d['status']}  selected: {d['selected_option_refs']}  decided_by: {d.get('decided_by_ref')}\n"
        f"humans asked: {commander.asked}  oversight_mode: {final['decision_authority']['oversight_mode']}\n"
        f"rationale: {d.get('rationale')}\nrecords: {out}")
    (out / "transcript.md").write_text("\n".join(lines))
    return 0

if __name__ == "__main__":
    sys.exit(main())
