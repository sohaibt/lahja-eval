from pathlib import Path

import yaml

ACTION = Path(__file__).resolve().parent.parent / "action.yml"


def test_action_inputs_and_steps():
    a = yaml.safe_load(ACTION.read_text(encoding="utf-8"))
    assert a["runs"]["using"] == "composite"
    assert {"http", "replay", "agent", "scenarios", "threshold", "junit", "markdown"} <= set(a["inputs"])
    assert a["inputs"]["threshold"]["default"] == "0.8"
    run = a["runs"]["steps"][-1]
    assert "lahja-eval" in run["run"] and "GITHUB_STEP_SUMMARY" in run["run"]


def test_inputs_reach_shell_only_through_env():
    # Inputs interpolated straight into run: scripts allow shell injection.
    a = yaml.safe_load(ACTION.read_text(encoding="utf-8"))
    for step in a["runs"]["steps"]:
        assert "${{" not in step.get("run", "")
