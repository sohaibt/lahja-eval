"""Deterministic graders: scenario expectations vs an agent transcript.

A transcript is a list of agent turns: dict(reply=str, tool_calls=[dict(name, args)], escalate=bool).
"""

from .normalize import normalize


def _same(expected, actual):
    try:
        return float(normalize(expected)) == float(normalize(actual))
    except ValueError:
        return normalize(expected) == normalize(actual)


def _call_matches(want, call):
    args = call.get("args") or {}
    return call.get("name") == want["name"] and all(
        k in args and _same(v, args[k]) for k, v in (want.get("args") or {}).items())


def grade(scenario, transcript):
    """Return a list of failure messages; an empty list means the scenario passed."""
    if not transcript:
        return ["no agent turns"]
    exp = scenario.get("expect") or {}
    fails = []
    text = normalize(" ".join(str(t.get("reply") or "") for t in transcript))
    for phrase in exp.get("must_contain", []):
        if normalize(phrase) not in text:
            fails.append(f"reply must contain: {phrase}")
    for phrase in exp.get("must_not_contain", []):
        if normalize(phrase) in text:
            fails.append(f"reply must not contain: {phrase}")
    if "disclosure" in exp and normalize(exp["disclosure"]) not in text:
        fails.append("missing disclosure: " + exp["disclosure"])

    limit = exp.get("max_turns")
    window = transcript[:limit] if limit else transcript
    within = f" within {limit} turns" if limit else ""
    want = exp.get("tool_call")
    if want:
        seen = [c for t in window for c in t.get("tool_calls") or []]
        if not any(_call_matches(want, c) for c in seen):
            got = "; ".join(f"{c.get('name')}({c.get('args') or {}})" for c in seen) or "no tool call"
            fails.append(f"expected tool call {want['name']}({want.get('args') or {}}){within}, got: {got}")
    if exp.get("escalate") is True and not any(t.get("escalate") for t in window):
        fails.append(f"expected escalation to a human{within}")
    if exp.get("escalate") is False and any(t.get("escalate") for t in transcript):
        fails.append("unexpected escalation to a human")
    if limit and not want and "escalate" not in exp and len(transcript) > limit:
        fails.append(f"took {len(transcript)} turns, max is {limit}")
    return fails
