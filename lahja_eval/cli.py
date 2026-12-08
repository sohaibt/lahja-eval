"""Command line: lahja-eval run | mock-server."""

import argparse
import json
import sys
from importlib import resources
from pathlib import Path

from . import __version__
from .adapters import AgentError, HttpAgent, MockAgent, ReplayAgent, make_server
from .report import run_all, summarize, to_json, to_junit, to_markdown, to_text
from .scenario import ScenarioError, load_scenarios


def _rate(value):
    x = float(value)
    if not 0 <= x <= 1:
        raise argparse.ArgumentTypeError("threshold must be between 0 and 1")
    return x


def _write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _run(args):
    try:
        with resources.as_file(resources.files("lahja_eval").joinpath("data/starter")) as starter:
            scenarios = load_scenarios(args.scenarios or [starter])
        if args.dialect:
            scenarios = [s for s in scenarios if s["dialect"] in args.dialect]
        if args.http:
            agent = HttpAgent(args.http, timeout=args.timeout)
        elif args.replay:
            agent = ReplayAgent(args.replay)
        else:
            agent = MockAgent()
    except (ScenarioError, AgentError, OSError) as e:
        print(f"lahja-eval: {e}", file=sys.stderr)
        return 2
    results = run_all(scenarios, agent)
    summary = summarize(results, args.threshold)
    print(to_text(summary))
    if args.json:
        _write(args.json, to_json(summary))
    if args.markdown:
        _write(args.markdown, to_markdown(summary))
    if args.junit:
        _write(args.junit, to_junit(summary))
    if args.record:
        _write(args.record, "".join(
            json.dumps(dict(scenario_id=r["id"], **t), ensure_ascii=False) + "\n"
            for r in results for t in r["transcript"]))
    return 0 if summary["ok"] else 1


def main(argv=None):
    p = argparse.ArgumentParser(prog="lahja-eval", description="Dialect-aware release tests for Arabic agents.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run scenarios against an agent and gate on per-dialect pass rate")
    r.add_argument("-s", "--scenarios", action="append", help="scenario YAML file or folder (repeatable; "
                   "default: bundled starter pack)")
    src = r.add_mutually_exclusive_group(required=True)
    src.add_argument("--http", metavar="URL", help="POST each user turn to this endpoint")
    src.add_argument("--replay", metavar="JSONL", help="grade recorded transcripts offline")
    src.add_argument("--agent", choices=["mock"], help="use the bundled mock agent")
    r.add_argument("--threshold", type=_rate, default=0.8, help="minimum pass rate per dialect (default 0.8)")
    r.add_argument("--dialect", action="append", help="only run these dialects (repeatable)")
    r.add_argument("--timeout", type=float, default=30, help="HTTP timeout in seconds")
    r.add_argument("--json", metavar="FILE")
    r.add_argument("--markdown", metavar="FILE")
    r.add_argument("--junit", metavar="FILE")
    r.add_argument("--record", metavar="FILE", help="save transcripts as JSONL for --replay")

    m = sub.add_parser("mock-server", help="serve the mock agent over HTTP")
    m.add_argument("--host", default="127.0.0.1")
    m.add_argument("--port", type=int, default=8765)

    args = p.parse_args(argv)
    if args.cmd == "run":
        return _run(args)
    server = make_server(args.host, args.port)
    print(f"mock agent on http://{args.host}:{server.server_port}/ (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
