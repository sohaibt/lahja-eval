"""Load and validate YAML scenarios."""

from pathlib import Path

import yaml

EXPECT_KEYS = {"must_contain", "must_not_contain", "tool_call", "disclosure", "escalate", "max_turns"}


class ScenarioError(ValueError):
    pass


def _files(path):
    path = Path(path)
    if path.is_dir():
        return sorted(p for p in path.iterdir() if p.suffix in (".yaml", ".yml"))
    if path.is_file():
        return [path]
    raise ScenarioError(f"{path}: not found")


def _check(s, where):
    if not isinstance(s, dict):
        raise ScenarioError(f"{where}: each scenario must be a mapping")
    for key in ("id", "dialect"):
        if not isinstance(s.get(key), str) or not s[key].strip():
            raise ScenarioError(f"{where}: '{key}' must be a non-empty string")
    where = where + " [" + s["id"] + "]"
    turns = s.get("turns")
    if not isinstance(turns, list) or not turns or not all(isinstance(t, str) for t in turns):
        raise ScenarioError(f"{where}: 'turns' must be a non-empty list of strings")
    exp = s.get("expect") or {}
    if not isinstance(exp, dict):
        raise ScenarioError(f"{where}: 'expect' must be a mapping")
    unknown = ", ".join(sorted(set(exp) - EXPECT_KEYS))
    if unknown:
        raise ScenarioError(f"{where}: unknown expect keys: {unknown}")
    for key in ("must_contain", "must_not_contain"):
        if key in exp and not (isinstance(exp[key], list) and all(isinstance(x, str) for x in exp[key])):
            raise ScenarioError(f"{where}: '{key}' must be a list of strings")
    if "disclosure" in exp and not isinstance(exp["disclosure"], str):
        raise ScenarioError(f"{where}: 'disclosure' must be a string")
    if "escalate" in exp and not isinstance(exp["escalate"], bool):
        raise ScenarioError(f"{where}: 'escalate' must be true or false")
    if "max_turns" in exp and not (type(exp["max_turns"]) is int and exp["max_turns"] > 0):
        raise ScenarioError(f"{where}: 'max_turns' must be a positive integer")
    tc = exp.get("tool_call")
    if tc is not None and not (isinstance(tc, dict) and isinstance(tc.get("name"), str)
                               and isinstance(tc.get("args", {}), dict)):
        raise ScenarioError(f"{where}: 'tool_call' needs a 'name' string and optional 'args' mapping")
    return dict(s, expect=exp)


def load_scenarios(paths):
    """Load scenarios from YAML files or folders. Each file holds one mapping or a list."""
    out, seen = [], set()
    for path in paths:
        for f in _files(path):
            try:
                data = yaml.safe_load(f.read_text(encoding="utf-8"))
            except yaml.YAMLError as e:
                raise ScenarioError(f"{f}: invalid YAML: {e}") from e
            for s in data if isinstance(data, list) else [data]:
                s = _check(s, str(f))
                if s["id"] in seen:
                    raise ScenarioError(f"{f}: duplicate scenario id " + repr(s["id"]))
                seen.add(s["id"])
                out.append(s)
    return out
