# PRD: lahja-eval

Source idea: AgentScore · <https://www.producthunt.com/products/latitude-4> · Fit score 8.6 · Pipeline ID oss-008

## 1\. One-line pitch

A pre-release test runner with Arabic dialect scenarios for teams shipping Arabic voice and chat agents, so a prompt, model or tool change cannot silently break Gulf, Egyptian, Levantine, Maghrebi or code-switched callers.

## 2\. Problem

MENA teams change prompts, models, tools and ASR providers often. Each change can quietly break task completion, required disclosures or human handoff for one dialect while blended scores look fine. Production scorers like Latitude's AgentScore need 1,000+ live sessions before they say anything, which is too late. The web check shows Arabic dialect handling is still a known gap: the best open Arabic ASR reports about 26% WER across dialects (Cohere Transcribe Arabic, July 2026), and recent Arabic speech work (Arab Voices, Habibi) covers ASR and TTS, not end-to-end agent behaviour. There is no open, dialect-segmented release gate.

## 3\. Competitors

  - Pipecat Evals: <https://docs.pipecat.ai/pipecat/evals/overview> (YAML scenarios, Pipecat only, no Arabic content)
  - LiveKit agent testing: <https://docs.livekit.io/testing/overview/> (text-mode replay and unit tests, LiveKit only)
  - VoiceCheck: <https://pypi.org/project/voicecheck/> (MIT, YAML scenarios for barge-in and silence, English-centric)
  - Hamming: <https://hamming.ai/> (hosted, enterprise voice QA)
  - arabic-agent-eval: <https://github.com/Moshe-ship/arabic-agent-eval> (small Arabic function-calling benchmark, not a CI gate)

  

Different because: an inspectable, dialect-tagged Arabic scenario pack plus deterministic graders, scored per dialect, runnable against any agent over HTTP or on recorded transcripts, with a CI pass/fail gate.

## 4\. Money model

**Open core.** A hosted dashboard with history per dialect and private scenario packs adds clear team value. Free: MIT CLI, scenario format, starter Arabic pack, local reports, GitHub Action. Paid later: hosted CI dashboard and trend history, private and maintained compliance-script packs (Saudi, UAE), team review of failures.

## 5\. MVP scope

**In v1:**

  

  - Scenario format (YAML) with dialect tag, user turns, and expectations: must-contain or must-not-contain text, expected tool call name and arguments, required disclosure phrase, escalation required, max turns.
  - Starter pack of 30 synthetic text scenarios: MSA, Gulf, Egyptian, Levantine, Maghrebi and Arabic-English code-switching; spoken numbers, SAR/AED amounts, dates, Arabic-Indic digits, booking, refund and handoff cases.
  - Deterministic graders with Arabic normalization (alef/hamza/taa marbuta folding, tashkeel and tatweel removal, digit folding), so equivalent spellings pass.
  - Two adapters: HTTP (POST each user turn to an endpoint, read reply and tool calls from JSON) and replay (grade recorded JSONL transcripts offline).
  - Report: per-dialect pass rate in terminal, JSON, Markdown and JUnit XML; non-zero exit when any dialect drops below a threshold.
  - GitHub Action wrapper plus a bundled mock agent so tests and the demo run with no API key.

  

**Not in v1:** audio input, TTS or noise perturbation, latency and barge-in tests, LLM-as-judge grading, Vapi/Retell/LiveKit native adapters, hosted dashboard, real customer recordings.

## 6\. Tech choice

Python CLI and library, stdlib plus PyYAML only, pytest for tests. Python matches the voice-agent stacks (Pipecat, LiveKit) and the owner's arabic-itn library, which can later power value-extraction checks.

## 7\. Name

lahja-eval ("lahja" is Arabic for dialect). GitHub check: not in STATE/repos.json. npm check: npm view lahja-eval returned 404 Not Found. Not used in the pipeline.

## 8\. Promotion plan

Launch on Product Hunt as "dialect-aware release tests for Arabic voice agents". GitHub topics: arabic, voice-agents, evals, llm-testing, nlp, ci. Substack angle for Mastering Product HQ: "Your Arabic agent passed the eval. Your Egyptian callers disagree", with a per-dialect failure table from the mock agent. Portfolio fit: sits next to arabic-itn and arabic-pii as the third Arabic agent-infrastructure tool, and links to agent-pm's eval-design commands and strategy-mcp for product teams.

## 9\. Build size

Small to Medium. Yes, "In v1" fits a 3-hour automated build: text-only scenarios, deterministic graders, two simple adapters and a mock agent, no audio or model calls.