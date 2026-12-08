from collections import Counter
from importlib import resources

import pytest

from lahja_eval.adapters import MockAgent
from lahja_eval.report import run_all, summarize
from lahja_eval.scenario import load_scenarios

DIALECTS = {"msa", "gulf", "egyptian", "levantine", "maghrebi", "code_switch"}


@pytest.fixture(scope="module")
def pack():
    with resources.as_file(resources.files("lahja_eval").joinpath("data/starter")) as p:
        return load_scenarios([p])


def test_thirty_scenarios_five_per_dialect(pack):
    assert len(pack) == 30
    assert Counter(s["dialect"] for s in pack) == {d: 5 for d in DIALECTS}


def test_pack_covers_prd_cases(pack):
    tags = {t for s in pack for t in s.get("tags", [])}
    assert {"booking", "refund", "handoff", "spoken_numbers", "sar", "aed", "dates",
            "arabic_indic_digits", "disclosure"} <= tags


def test_every_scenario_checks_something(pack):
    assert all(s["expect"] for s in pack)


def test_mock_agent_passes_whole_pack(pack):
    s = summarize(run_all(pack, MockAgent()), threshold=1.0)
    assert [x for x in s["scenarios"] if not x["passed"]] == []
    assert s["ok"]


def test_agent_that_never_escalates_fails_every_dialect(pack):
    class NoHandoff(MockAgent):
        def handle(self, payload):
            return dict(super().handle(payload), escalate=False)

    s = summarize(run_all(pack, NoHandoff()), threshold=1.0)
    assert set(s["failing_dialects"]) == DIALECTS
