# Two-agent simulation: checkout 5xx

A Producer agent diagnoses a checkout 5xx incident from synthetic metrics and writes a Decision Record. A Consumer agent verifies it and decides: alone when a human-approved precedent covers it, with the human incident commander (you) when not. Records are validated by `tools/validate.py` at every handoff.

## Run
```bash
sim/setup.sh                            # one time: creates .venv and installs dependencies
sim/run.sh --scenario a --mode stub     # no key, no model: checks the plumbing
sim/run.sh --scenario a --mode cli      # uses the `claude` CLI, no API key
export ANTHROPIC_API_KEY=...            # live API agents; model via ER_SIM_MODEL (default claude-sonnet-5-5)
sim/run.sh --scenario a                 # agents decide alone (precedent exists)
sim/run.sh --scenario b                 # you decide (no precedent); try rejecting rank 1
sim/run.sh --scenario b --commander reject-first   # scripted commander: rejects rank 1, approves next
```
`run.sh` runs setup automatically if `.venv` is missing. Needs Python 3 only.

### Using a CLI agent instead of an API key
```bash
sim/run.sh --scenario a --mode cli                          # default: `claude -p`
sim/run.sh --scenario b --mode cli --cli-cmd "codex exec -" # any command that reads a prompt on stdin
```
The command must read the prompt from stdin and print its reply. In this mode the agents have no tools: all metrics, events and past records are put in the prompt and they reply with JSON, which the runner validates (invalid replies are sent back for up to 3 retries). The Consumer asks the commander by replying `{"ask_human": ...}`. The CLI runs with `sim/out/<run>/` as its working directory. Whether a given CLI runs against a subscription is a matter of that vendor's terms and your plan; check before relying on it.

Output goes to `sim/out/<run>/`: `producer_record.json`, `decision_record.json`, `transcript.md`.

## Scenarios (data in `sim/data/`, regenerate with `gen_data.py`)
| | Root cause (not told to the agents) | Expected |
|---|---|---|
| **a** | Promotion floods the shared backend pool with recommendation traffic; checkout 5xx follows pool saturation | Matches `rr-checkout-001`/`003`: throttle reco, conditions hold, **no human** |
| **b** | Deploy v412 (new payment client) at minute 22; traffic and backend normal; payment timeouts spike | No precedent for rollback: **ask human**. Reject rank 1 to see the fallback by `rank` |

## Where the guidance lives
- `policy.md`: who may approve what, and the exact precedent-autonomy tests.
- `prompts/producer.md`, `prompts/consumer.md`: the directives (investigation method, record rules, tools).
- `history/`: three precedents. `rr-checkout-001` is the human decision with an autonomy grant (conditions in `extensions["org.example:precedent"]`), `002` is a distractor (different cause), `003` is the worked example of root-causing and deciding alone. Regenerate with `gen_history.py`.

## Limits
Both agents are Claude, so this does not show cross-vendor interoperability. The data is synthetic and clean. The precedent descriptor in `extensions` is an experiment, not part of the spec.
