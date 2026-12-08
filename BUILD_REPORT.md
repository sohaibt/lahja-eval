# Build report: lahja-eval

## Summary

- lahja-eval v0.1.0: a Python CLI that runs dialect-tagged Arabic scenarios against an agent and fails CI when any dialect drops below a pass-rate threshold.
- Everything in the PRD's "In v1" list is built: YAML scenario format, 30-scenario starter pack, Arabic-normalizing deterministic graders, HTTP and replay adapters, mock agent, text/JSON/Markdown/JUnit reports with a gate, GitHub Action.
- Tests: 60 pass, 1 skipped (real-socket mock-server test; the build sandbox blocks local port binding).
- Wheel and sdist build; the installed wheel runs `lahja-eval run --agent mock` (30/30 pass).

## What was built

| Part | File |
|---|---|
| Arabic normalization (alef/hamza/taa marbuta/alef maqsura folding, tashkeel and tatweel removal, digit folding) | `lahja_eval/normalize.py` |
| Scenario format and loader with validation | `lahja_eval/scenario.py` |
| Graders: must_contain, must_not_contain, disclosure, tool_call (name + arg subset, numeric-aware), escalate, max_turns | `lahja_eval/graders.py` |
| Adapters: replay (JSONL), HTTP (POST per turn), rule-based mock agent and `mock-server` | `lahja_eval/adapters.py`, `lahja_eval/data/mock_agent.yaml` |
| Per-dialect summary, terminal/JSON/Markdown/JUnit output, threshold gate (exit 1) | `lahja_eval/report.py` |
| CLI: `lahja-eval run`, `lahja-eval mock-server`, `--record` for replay files | `lahja_eval/cli.py` |
| Starter pack: 30 synthetic scenarios, 5 each for MSA, Gulf, Egyptian, Levantine, Maghrebi, code-switching | `lahja_eval/data/starter/` |
| GitHub Action (composite; inputs passed through env) | `action.yml` |
| Demo of a regression the blended score hides (86.7% overall, Egyptian and Maghrebi at 60%) | `examples/regressed-transcripts.jsonl` |

## Tests

Command:

```bash
python -m venv .venv && . .venv/bin/activate && pip install -e '.[test]' && pytest -q
```

Result: `60 passed, 1 skipped`. The skipped test starts the mock server on a real local
socket; it runs wherever local port binding is allowed.

Install check: `python -m build`, installed the wheel in a fresh venv, ran
`lahja-eval --version` and `lahja-eval run --agent mock` (RESULT: PASS). The sdist contains
the starter pack, mock rules, tests, `action.yml` and the example transcript.

## Left out (Not in v1)

Audio input, TTS/noise perturbation, latency and barge-in tests, LLM-as-judge grading,
Vapi/Retell/LiveKit native adapters, hosted dashboard, real customer recordings. See `backlog.md`.

## Known gaps

- Not published to PyPI and no GitHub release (hard rule; owner step). The README install
  line works once the owner publishes.
- No `.github/workflows` CI file was added (Actions stay off on the new repo until the owner reviews).
  The action itself was checked only by tests on its YAML and a shell syntax check, not run on GitHub.
- The HTTP adapter was tested with a faked `urlopen`; the real-socket test was skipped in the sandbox.
- Starter-pack phrasing is synthetic and was not reviewed by native speakers of each dialect.
- Tool names and argument values in the pack (`book_appointment`, `date: tomorrow`) are examples;
  teams need to adapt them to their agent's tool schema.
- The mock agent is keyword rules written for the starter pack; it is a demo stand-in, not a model.
