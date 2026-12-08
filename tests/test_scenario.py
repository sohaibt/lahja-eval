import pytest

from lahja_eval.scenario import ScenarioError, load_scenarios

ONE = """
id: gulf-refund-01
dialect: gulf
turns: ["ابي ارجع فلوسي"]
expect:
  must_contain: ["استرجاع"]
  tool_call: {name: refund, args: {amount: 200}}
  escalate: false
  max_turns: 2
"""


def write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_load_single_mapping(tmp_path):
    [s] = load_scenarios([write(tmp_path, "a.yaml", ONE)])
    assert s["id"] == "gulf-refund-01"
    assert s["dialect"] == "gulf"
    assert s["turns"] == ["ابي ارجع فلوسي"]
    assert s["expect"]["tool_call"]["name"] == "refund"


def test_load_folder_of_lists_sorted(tmp_path):
    write(tmp_path, "b.yml", "- {id: b1, dialect: msa, turns: [x]}\n- {id: b2, dialect: msa, turns: [y]}\n")
    write(tmp_path, "a.yaml", "{id: a1, dialect: egyptian, turns: [z]}\n")
    write(tmp_path, "notes.txt", "ignored")
    assert [s["id"] for s in load_scenarios([tmp_path])] == ["a1", "b1", "b2"]


def test_expect_defaults_to_empty(tmp_path):
    [s] = load_scenarios([write(tmp_path, "a.yaml", "{id: a, dialect: msa, turns: [hi]}")])
    assert s["expect"] == {}


@pytest.mark.parametrize("text, msg", [
    ("{dialect: msa, turns: [x]}", "id"),
    ("{id: a, turns: [x]}", "dialect"),
    ("{id: a, dialect: msa, turns: []}", "turns"),
    ("{id: a, dialect: msa, turns: [x], expect: {bogus: 1}}", "bogus"),
    ("{id: a, dialect: msa, turns: [x], expect: {tool_call: {args: {}}}}", "tool_call"),
    ("{id: a, dialect: msa, turns: [x], expect: {max_turns: 0}}", "max_turns"),
    ("{id: a, dialect: msa, turns: [x], expect: {must_contain: 5}}", "must_contain"),
    ("[1, 2]", "mapping"),
])
def test_validation_errors_name_problem(tmp_path, text, msg):
    with pytest.raises(ScenarioError, match=msg) as e:
        load_scenarios([write(tmp_path, "bad.yaml", text)])
    assert "bad.yaml" in str(e.value)


def test_duplicate_ids_rejected(tmp_path):
    write(tmp_path, "a.yaml", "{id: a, dialect: msa, turns: [x]}")
    write(tmp_path, "b.yaml", "{id: a, dialect: msa, turns: [y]}")
    with pytest.raises(ScenarioError, match="duplicate"):
        load_scenarios([tmp_path])


def test_missing_path(tmp_path):
    with pytest.raises(ScenarioError, match="not found"):
        load_scenarios([tmp_path / "nope.yaml"])
