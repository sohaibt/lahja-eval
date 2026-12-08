import json
import xml.etree.ElementTree as ET

from lahja_eval.adapters import AgentError
from lahja_eval.report import run_all, summarize, to_json, to_junit, to_markdown, to_text

SCS = [
    dict(id="g1", dialect="gulf", turns=["a"], expect=dict(must_contain=["ok"])),
    dict(id="g2", dialect="gulf", turns=["a"], expect=dict(must_contain=["ok"])),
    dict(id="e1", dialect="egyptian", turns=["bad"], expect=dict(must_contain=["ok"])),
    dict(id="e2", dialect="egyptian", turns=["boom"], expect=dict()),
]


class Agent:
    def run(self, s):
        if s["turns"][0] == "boom":
            raise AgentError("timeout")
        return [dict(reply="ok" if s["turns"][0] == "a" else "no", tool_calls=[], escalate=False)]


def summary(threshold=0.8):
    return summarize(run_all(SCS, Agent()), threshold)


def test_run_all_records_failures_and_agent_errors():
    res = {r["id"]: r for r in run_all(SCS, Agent())}
    assert res["g1"]["passed"] and not res["e1"]["passed"]
    assert res["e2"]["failures"] == ["agent error: timeout"]
    assert res["g1"]["transcript"][0]["reply"] == "ok"


def test_summary_per_dialect_and_gate():
    s = summary()
    assert s["total"] == 4 and s["passed"] == 2
    assert s["dialects"]["gulf"] == dict(total=2, passed=2, pass_rate=1.0, ok=True)
    assert s["dialects"]["egyptian"]["pass_rate"] == 0.0
    assert s["ok"] is False and s["failing_dialects"] == ["egyptian"]
    assert summary(threshold=0.0)["ok"] is True


def test_text_report():
    out = to_text(summary())
    assert "2/4" in out and "gulf" in out and "egyptian" in out
    assert "e1" in out and "reply must contain: ok" in out
    assert "FAIL" in out.splitlines()[-1]


def test_json_report_roundtrip():
    data = json.loads(to_json(summary()))
    assert data["dialects"]["gulf"]["passed"] == 2
    assert [s["id"] for s in data["scenarios"] if not s["passed"]] == ["e1", "e2"]


def test_markdown_report():
    md = to_markdown(summary())
    assert "| gulf | 2/2 | 100.0% | pass |" in md
    assert "| egyptian | 0/2 | 0.0% | **FAIL** |" in md
    assert "`e1`" in md


def test_junit_report():
    root = ET.fromstring(to_junit(summary()))
    assert root.tag == "testsuites" and root.get("tests") == "4" and root.get("failures") == "2"
    suites = {s.get("name"): s for s in root.iter("testsuite")}
    assert suites["lahja-eval.egyptian"].get("failures") == "2"
    case = suites["lahja-eval.egyptian"].find("testcase[@name='e1']")
    assert case.find("failure") is not None
    assert suites["lahja-eval.gulf"].find("testcase[@name='g1']").find("failure") is None
