# lahja-eval v1 plan

Covers only the PRD "In v1" list.

1. Arabic normalization: alef/hamza/taa marbuta/alef maqsura folding, tashkeel and tatweel removal, Arabic-Indic and Persian digit folding, case and whitespace folding.
2. Scenario format (YAML): id, dialect tag, user turns, expectations (must_contain, must_not_contain, tool_call name + args, disclosure, escalate, max_turns). Loader for a file or a folder, with validation errors that name the file and scenario.
3. Deterministic graders over a transcript (agent replies, tool calls, escalation flag), using the normalizer so equivalent spellings and digits pass.
4. Adapters: replay (recorded JSONL transcripts, offline) and HTTP (POST each user turn, read reply and tool calls from JSON). Bundled rule-based mock agent, usable in-process and as a local HTTP server, so tests and the demo need no API key.
5. Report: per-dialect pass rate in the terminal, JSON, Markdown and JUnit XML; exit 1 when any dialect is below the threshold.
6. CLI: `lahja-eval run`, `lahja-eval mock-server`.
7. Starter pack: 30 synthetic text scenarios, 5 each for MSA, Gulf, Egyptian, Levantine, Maghrebi and Arabic-English code-switching (spoken numbers, SAR/AED amounts, dates, Arabic-Indic digits, booking, refund, handoff).
8. GitHub Action wrapper (`action.yml`) that runs the gate in CI.
