# lahja-eval

Dialect-aware release tests for Arabic voice and chat agents.

*Lahja* (لهجة) is Arabic for "dialect". lahja-eval runs a pack of dialect-tagged Arabic
scenarios against your agent before you ship, grades the answers with deterministic
checks, and fails the build when **any one dialect** drops below a pass-rate threshold.
A prompt, model, tool or ASR change can then no longer quietly break your Egyptian or
Maghrebi callers while the blended score still looks fine.

```text
lahja-eval: 26/30 scenarios passed (86.7%), threshold 80.0%

dialect             pass     rate  gate
code_switch          5/5   100.0%  ok
egyptian             3/5    60.0%  FAIL
gulf                 5/5   100.0%  ok
levantine            5/5   100.0%  ok
maghrebi             3/5    60.0%  FAIL
msa                  5/5   100.0%  ok

FAIL egyptian-handoff-01 [egyptian]
  - expected escalation to a human
...
RESULT: FAIL (below 80.0%: egyptian, maghrebi)
```

## Install

```bash
pip install lahja-eval
```

Python 3.9+. The only dependency is PyYAML.

## Quick start (no API key)

```bash
# run the 30-scenario starter pack against the bundled mock agent
lahja-eval run --agent mock

# grade recorded transcripts offline (this example simulates a regression)
lahja-eval run --replay examples/regressed-transcripts.jsonl
```

## Usage

```bash
lahja-eval run (--http URL | --replay FILE.jsonl | --agent mock)
               [-s SCENARIOS ...] [--threshold 0.8] [--dialect gulf ...]
               [--json FILE] [--markdown FILE] [--junit FILE] [--record FILE.jsonl]
lahja-eval mock-server [--host 127.0.0.1] [--port 8765]
```

* `-s/--scenarios` takes a YAML file or folder and can be repeated. Without it the bundled
  starter pack is used.
* `--threshold` is the minimum pass rate **per dialect** (0 to 1, default 0.8).
* Exit codes: `0` every dialect passed, `1` at least one dialect is below the threshold,
  `2` bad scenarios, transcripts or arguments.
* `--record` saves the transcripts of a run as JSONL, ready for `--replay`.

### Scenario format

```yaml
- id: gulf-refund-01
  dialect: gulf            # any tag; the starter pack uses msa, gulf, egyptian,
                           # levantine, maghrebi, code_switch
  tags: [refund, sar]      # optional, free-form
  turns:                   # user turns, sent in order
    - "طلبي وصل خربان وابي ارجع فلوسي، دفعت ٣٥٠ ريال"
  expect:                  # every key is optional
    must_contain: ["350"]              # text in the agent replies
    must_not_contain: ["مضمون"]
    disclosure: "أنا مساعد آلي"        # required disclosure phrase
    tool_call:                         # a call with this name and (at least) these args
      name: refund
      args: {amount: 350, currency: SAR}
    escalate: false                    # true = must hand off to a human; false = must not
    max_turns: 2                       # tool call / escalation must happen within N agent turns
```

All text checks and tool arguments are compared after Arabic normalization: alef and hamza
forms (أ إ آ ٱ ؤ ئ), taa marbuta (ة/ه) and alef maqsura (ى/ي) are folded, tashkeel and
tatweel are removed, and Arabic-Indic digits become ASCII. So `٣٥٠` matches `350` and
`أنا مساعد آليّ` matches `انا مساعد الي`. Numeric arguments compare as numbers (`200` = `200.0`).

The starter pack uses example tool names (`book_appointment`, `refund`, `check_order`, ...).
Copy `lahja_eval/data/starter/` into your repo and rename tools and arguments to match your agent.

### HTTP adapter

For each user turn lahja-eval sends a `POST` with a JSON body:

```json
{"scenario_id": "gulf-refund-01", "dialect": "gulf", "turn": 0,
 "message": "...", "history": [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]}
```

and expects:

```json
{"reply": "...", "tool_calls": [{"name": "refund", "args": {"amount": 350}}], "escalate": false}
```

Put a thin shim in front of your agent (Pipecat, LiveKit, your own stack) that speaks this
contract in text mode. `lahja-eval mock-server` serves the mock agent this way for testing.

### Replay adapter

One JSON object per line, one line per agent turn, in order:

```json
{"scenario_id": "gulf-refund-01", "reply": "...", "tool_calls": [], "escalate": false}
```

### Reports

Terminal output always; `--json`, `--markdown` and `--junit` write files. The JUnit XML has
one test suite per dialect, so CI test views group failures by dialect.

### GitHub Action

```yaml
- uses: actions/checkout@v5
- uses: sohaibt/lahja-eval@main
  with:
    http: http://localhost:8080/turn   # or: replay: transcripts.jsonl, or: agent: mock
    scenarios: evals/arabic            # optional; default is the starter pack
    threshold: '0.9'
```

The Markdown report is added to the job summary; the step fails when a dialect is below
the threshold.

## How it is different

* **Per-dialect gate.** Scores are split by dialect and the gate fails on the weakest one,
  not on a blended average.
* **Arabic-aware deterministic graders.** No LLM judge, no API key, same result every run.
  Spelling and digit variants are normalized so equivalent answers pass.
* **Agent-agnostic.** Any agent over HTTP, or recorded transcripts offline. Pipecat Evals and
  LiveKit testing only cover their own frameworks; VoiceCheck and hosted tools like Hamming
  are English-centric or closed.
* **Inspectable starter pack.** 30 synthetic text scenarios across MSA, Gulf, Egyptian,
  Levantine, Maghrebi and Arabic-English code-switching: spoken numbers, SAR/AED amounts,
  dates, Arabic-Indic digits, booking, refund and handoff.

## Development

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e '.[test]'
pytest
```

## License

MIT
