"""Agent adapters. Each agent has run(scenario) -> transcript (see graders.py)."""

import json
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources

import yaml

from .normalize import normalize


class AgentError(RuntimeError):
    pass


def _turn(data):
    if not isinstance(data, dict) or not isinstance(data.get("reply", ""), str):
        raise AgentError("agent response must be a JSON object with a string 'reply'")
    calls = data.get("tool_calls") or []
    if not isinstance(calls, list) or not all(isinstance(c, dict) for c in calls):
        raise AgentError("'tool_calls' must be a list of objects")
    return dict(reply=data.get("reply") or "", tool_calls=calls, escalate=bool(data.get("escalate")))


class ReplayAgent:
    """Grade recorded transcripts: JSONL, one agent turn per line, keyed by scenario_id."""

    def __init__(self, path):
        self.transcripts = {}
        with open(path, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                    self.transcripts.setdefault(str(row["scenario_id"]), []).append(_turn(row))
                except (ValueError, KeyError, TypeError, AgentError) as e:
                    raise AgentError(f"{path} line {n}: {e}") from e

    def run(self, scenario):
        if scenario["id"] not in self.transcripts:
            raise AgentError("no recorded transcript for " + scenario["id"])
        return self.transcripts[scenario["id"]]


class HttpAgent:
    """POST each user turn as JSON; read dict(reply, tool_calls, escalate) back."""

    def __init__(self, url, timeout=30):
        self.url, self.timeout = url, timeout

    def run(self, scenario):
        history, transcript = [], []
        for i, message in enumerate(scenario["turns"]):
            body = dict(scenario_id=scenario["id"], dialect=scenario["dialect"], turn=i,
                        message=message, history=history)
            req = urllib.request.Request(self.url, data=json.dumps(body, ensure_ascii=False).encode(),
                                         headers={"Content-Type": "application/json"}, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    data = json.loads(resp.read())
            except (OSError, ValueError) as e:
                raise AgentError(f"HTTP agent failed on turn {i}: {e}") from e
            turn = _turn(data)
            transcript.append(turn)
            history = history + [dict(role="user", content=message),
                                 dict(role="assistant", content=turn["reply"])]
        return transcript


class MockAgent:
    """Rule-based demo agent from data/mock_agent.yaml. No model, no API key."""

    def __init__(self):
        text = resources.files("lahja_eval").joinpath("data/mock_agent.yaml").read_text(encoding="utf-8")
        self.cfg = yaml.safe_load(text)

    def handle(self, payload):
        msg = normalize(payload.get("message", ""))
        out = dict(reply=self.cfg["fallback"], tool_calls=[], escalate=False)
        for rule in self.cfg["rules"]:
            if all(normalize(k) in msg for k in rule.get("all", [])) and (
                    not rule.get("any") or any(normalize(k) in msg for k in rule["any"])):
                out = dict(reply=rule["reply"], tool_calls=rule.get("tool_calls", []),
                           escalate=rule.get("escalate", False))
                break
        if payload.get("turn", 0) == 0:
            out["reply"] = self.cfg["disclosure"] + " " + out["reply"]
        return out

    def run(self, scenario):
        return [_turn(self.handle(dict(message=m, turn=i))) for i, m in enumerate(scenario["turns"])]


def make_server(host="127.0.0.1", port=8765):
    """Serve the mock agent over HTTP with the same contract HttpAgent uses."""
    mock = MockAgent()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            try:
                payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                status, body = 200, mock.handle(payload)
            except (ValueError, AttributeError) as e:
                status, body = 400, dict(error=str(e))
            data = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer((host, port), Handler)
