"""Run scenarios, summarize per dialect, and render terminal/JSON/Markdown/JUnit reports."""

import json
import xml.etree.ElementTree as ET

from .adapters import AgentError
from .graders import grade


def run_all(scenarios, agent):
    results = []
    for s in scenarios:
        try:
            transcript = agent.run(s)
            failures = grade(s, transcript)
        except AgentError as e:
            transcript, failures = [], [f"agent error: {e}"]
        results.append(dict(id=s["id"], dialect=s["dialect"], passed=not failures,
                            failures=failures, transcript=transcript))
    return results


def summarize(results, threshold):
    dialects = {}
    for r in results:
        d = dialects.setdefault(r["dialect"], dict(total=0, passed=0))
        d["total"] += 1
        d["passed"] += r["passed"]
    for d in dialects.values():
        d["pass_rate"] = d["passed"] / d["total"]
        d["ok"] = d["pass_rate"] >= threshold
    passed = sum(r["passed"] for r in results)
    failing = sorted(k for k, d in dialects.items() if not d["ok"])
    return dict(threshold=threshold, total=len(results), passed=passed,
                pass_rate=passed / len(results) if results else 0.0,
                ok=bool(results) and not failing, failing_dialects=failing,
                dialects=dict(sorted(dialects.items())),
                scenarios=[dict(id=r["id"], dialect=r["dialect"], passed=r["passed"],
                                failures=r["failures"]) for r in results])


def _pct(x):
    return f"{x * 100:.1f}%"


def _result_line(s):
    if s["ok"]:
        return "RESULT: PASS"
    if not s["total"]:
        return "RESULT: FAIL (no scenarios)"
    return f"RESULT: FAIL (below {_pct(s['threshold'])}: " + ", ".join(s["failing_dialects"]) + ")"


def to_text(s):
    lines = [f"lahja-eval: {s['passed']}/{s['total']} scenarios passed ({_pct(s['pass_rate'])}), "
             f"threshold {_pct(s['threshold'])}", "",
             f"{'dialect':<16}{'pass':>8}{'rate':>9}  gate"]
    for name, d in s["dialects"].items():
        lines.append(f"{name:<16}{str(d['passed']) + '/' + str(d['total']):>8}{_pct(d['pass_rate']):>9}  "
                     + ("ok" if d["ok"] else "FAIL"))
    bad = [x for x in s["scenarios"] if not x["passed"]]
    if bad:
        lines.append("")
    for x in bad:
        lines.append(f"FAIL {x['id']} [{x['dialect']}]")
        lines.extend("  - " + f for f in x["failures"])
    lines += ["", _result_line(s)]
    return "\n".join(lines)


def to_json(s):
    return json.dumps(s, ensure_ascii=False, indent=2)


def to_markdown(s):
    lines = ["# lahja-eval report", "",
             f"{s['passed']}/{s['total']} scenarios passed ({_pct(s['pass_rate'])}). "
             f"Gate: every dialect at or above {_pct(s['threshold'])}.", "",
             "| Dialect | Passed | Rate | Gate |", "|---|---|---|---|"]
    for name, d in s["dialects"].items():
        lines.append(f"| {name} | {d['passed']}/{d['total']} | {_pct(d['pass_rate'])} | "
                     + ("pass" if d["ok"] else "**FAIL**") + " |")
    bad = [x for x in s["scenarios"] if not x["passed"]]
    if bad:
        lines += ["", "## Failures", ""]
    for x in bad:
        lines.append(f"- `{x['id']}` ({x['dialect']}): " + "; ".join(x["failures"]))
    lines += ["", "**" + _result_line(s) + "**"]
    return "\n".join(lines) + "\n"


def to_junit(s):
    root = ET.Element("testsuites", name="lahja-eval", tests=str(s["total"]),
                      failures=str(s["total"] - s["passed"]))
    for name, d in s["dialects"].items():
        suite = ET.SubElement(root, "testsuite", name="lahja-eval." + name, tests=str(d["total"]),
                              failures=str(d["total"] - d["passed"]))
        for x in s["scenarios"]:
            if x["dialect"] != name:
                continue
            case = ET.SubElement(suite, "testcase", classname="lahja-eval." + name, name=x["id"])
            if not x["passed"]:
                ET.SubElement(case, "failure", message=x["failures"][0]).text = "\n".join(x["failures"])
    return ET.tostring(root, encoding="unicode", xml_declaration=True)
