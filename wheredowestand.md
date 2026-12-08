# Where we stand

## RESUME HERE

v1 is built and tested (see BUILD_REPORT.md). Next steps for the owner:

1. Review the code and the starter pack wording (dialect phrasing was written synthetically;
   a native speaker pass per dialect is worth doing before launch).
2. Turn on GitHub Actions if wanted (the runner keeps them off) and try the action with `agent: mock`.
3. Release to PyPI when ready (owner step; the package metadata is in place).

## Session log

### 2026-12-09: automated build

- Built from docs/PRD.md, plan in docs/plan.md.
- Modules: normalize, scenario (YAML loader), graders, adapters (replay, HTTP, mock),
  report (text, JSON, Markdown, JUnit, gate), cli; action.yml.
- Starter pack: 30 scenarios, 5 per dialect (msa, gulf, egyptian, levantine, maghrebi, code_switch).
- examples/regressed-transcripts.jsonl shows the gate catching two dialects while the
  blended score is 86.7%.
- The real-socket mock-server test is skipped in the build sandbox (no local port binding);
  the HTTP adapter is tested with a fake urlopen.
