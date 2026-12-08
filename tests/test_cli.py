import json
import xml.etree.ElementTree as ET

import pytest

from lahja_eval.cli import main

SCENARIOS = """
- id: g1
  dialect: gulf
  turns: ["ابي اكلم موظف"]
  expect: {escalate: true}
- id: m1
  dialect: msa
  turns: ["مرحبا"]
  expect: {disclosure: "انا مساعد الي", escalate: false}
"""


@pytest.fixture
def pack(tmp_path):
    p = tmp_path / "pack.yaml"
    p.write_text(SCENARIOS, encoding="utf-8")
    return p


def test_mock_run_passes_and_writes_reports(pack, tmp_path, capsys):
    out = tmp_path / "out"
    code = main(["run", "-s", str(pack), "--agent", "mock",
                 "--json", str(out / "r.json"), "--markdown", str(out / "r.md"),
                 "--junit", str(out / "r.xml")])
    assert code == 0
    assert "RESULT: PASS" in capsys.readouterr().out
    assert json.loads((out / "r.json").read_text())["passed"] == 2
    assert "| gulf |" in (out / "r.md").read_text()
    assert ET.parse(out / "r.xml").getroot().get("tests") == "2"


def test_record_then_replay_roundtrip(pack, tmp_path):
    rec = tmp_path / "rec.jsonl"
    assert main(["run", "-s", str(pack), "--agent", "mock", "--record", str(rec)]) == 0
    rows = [json.loads(line) for line in rec.read_text(encoding="utf-8").splitlines()]
    assert [r["scenario_id"] for r in rows] == ["g1", "m1"]
    assert main(["run", "-s", str(pack), "--replay", str(rec)]) == 0


def test_gate_fails_with_exit_1(pack, tmp_path, capsys):
    rec = tmp_path / "rec.jsonl"
    rec.write_text(json.dumps(dict(scenario_id="g1", reply="لا")) + "\n" +
                   json.dumps(dict(scenario_id="m1", reply="أنا مساعد آلي")) + "\n", encoding="utf-8")
    assert main(["run", "-s", str(pack), "--replay", str(rec)]) == 1
    out = capsys.readouterr().out
    assert "gulf" in out.splitlines()[-1]
    assert main(["run", "-s", str(pack), "--replay", str(rec), "--threshold", "0"]) == 0


def test_dialect_filter(pack, capsys):
    assert main(["run", "-s", str(pack), "--agent", "mock", "--dialect", "msa"]) == 0
    assert "1/1" in capsys.readouterr().out


def test_config_errors_exit_2(tmp_path, capsys):
    bad = tmp_path / "bad.yaml"
    bad.write_text("{id: a}", encoding="utf-8")
    assert main(["run", "-s", str(bad), "--agent", "mock"]) == 2
    assert "dialect" in capsys.readouterr().err
    assert main(["run", "--replay", str(tmp_path / "missing.jsonl")]) == 2
    with pytest.raises(SystemExit) as e:
        main(["run", "--agent", "mock", "--threshold", "1.5"])
    assert e.value.code == 2


def test_default_pack_used_when_no_scenarios(capsys):
    main(["run", "--agent", "mock"])
    assert "scenarios passed" in capsys.readouterr().out


def test_requires_one_agent():
    with pytest.raises(SystemExit):
        main(["run"])


def test_bundled_regressed_example_fails_only_two_dialects(tmp_path, capsys):
    from pathlib import Path
    example = Path(__file__).resolve().parent.parent / "examples" / "regressed-transcripts.jsonl"
    out = tmp_path / "r.json"
    assert main(["run", "--replay", str(example), "--json", str(out)]) == 1
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["pass_rate"] > 0.8
    assert data["failing_dialects"] == ["egyptian", "maghrebi"]
