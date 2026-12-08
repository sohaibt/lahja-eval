import io
import json
import threading
import urllib.request

import pytest

from lahja_eval import adapters
from lahja_eval.adapters import AgentError, HttpAgent, MockAgent, ReplayAgent, make_server

SC = dict(id="s1", dialect="gulf", turns=["السلام عليكم", "ابي اكلم موظف"], expect=dict())


def write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    return path


def test_replay_groups_turns_by_scenario(tmp_path):
    p = write_jsonl(tmp_path / "t.jsonl", [
        dict(scenario_id="s1", reply="hi"),
        dict(scenario_id="s2", reply="x", escalate=True),
        dict(scenario_id="s1", reply="ok", tool_calls=[dict(name="book", args=dict(day="sun"))]),
    ])
    agent = ReplayAgent(p)
    t = agent.run(SC)
    assert [x["reply"] for x in t] == ["hi", "ok"]
    assert t[1]["tool_calls"][0]["name"] == "book"
    assert t[0]["tool_calls"] == [] and t[0]["escalate"] is False


def test_replay_missing_scenario(tmp_path):
    agent = ReplayAgent(write_jsonl(tmp_path / "t.jsonl", [dict(scenario_id="other", reply="x")]))
    with pytest.raises(AgentError, match="no recorded transcript"):
        agent.run(SC)


def test_replay_bad_line_names_line_number(tmp_path):
    p = tmp_path / "t.jsonl"
    p.write_text(json.dumps(dict(scenario_id="s1", reply="x")) + "\nnot json\n", encoding="utf-8")
    with pytest.raises(AgentError, match="line 2"):
        ReplayAgent(p)


def test_mock_agent_disclosure_and_handoff():
    t = MockAgent().run(SC)
    assert len(t) == 2
    assert "مساعد آلي" in t[0]["reply"]
    assert t[1]["escalate"] is True


def test_mock_agent_fallback():
    t = MockAgent().run(dict(SC, turns=["qwerty"]))
    assert t[0]["tool_calls"] == [] and t[0]["escalate"] is False


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_http_agent_posts_each_turn(monkeypatch):
    sent = []
    mock = MockAgent()

    def fake_urlopen(req, timeout):
        body = json.loads(req.data)
        sent.append(body)
        assert req.get_header("Content-type") == "application/json"
        return FakeResponse(json.dumps(mock.handle(body)).encode())

    monkeypatch.setattr(adapters.urllib.request, "urlopen", fake_urlopen)
    t = HttpAgent("http://agent.test/turn").run(SC)
    assert [b["turn"] for b in sent] == [0, 1]
    assert sent[1]["message"] == "ابي اكلم موظف"
    assert sent[1]["history"][0] == dict(role="user", content="السلام عليكم")
    assert sent[1]["history"][1]["role"] == "assistant"
    assert sent[0]["dialect"] == "gulf" and sent[0]["scenario_id"] == "s1"
    assert t[1]["escalate"] is True


def test_http_agent_errors(monkeypatch):
    monkeypatch.setattr(adapters.urllib.request, "urlopen", lambda req, timeout: FakeResponse(b"[1]"))
    with pytest.raises(AgentError, match="reply"):
        HttpAgent("http://agent.test").run(SC)

    def boom(req, timeout):
        raise OSError("connection refused")

    monkeypatch.setattr(adapters.urllib.request, "urlopen", boom)
    with pytest.raises(AgentError, match="connection refused"):
        HttpAgent("http://agent.test").run(SC)


def test_mock_server_over_real_socket():
    try:
        server = make_server("127.0.0.1", 0)
    except PermissionError:
        pytest.skip("sandbox does not allow binding a local port")
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        t = HttpAgent(f"http://127.0.0.1:{server.server_port}/").run(SC)
        assert t[1]["escalate"] is True
    finally:
        server.shutdown()
