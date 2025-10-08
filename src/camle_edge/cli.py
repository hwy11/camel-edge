from __future__ import annotations
import argparse
import json
import os
from typing import Any, Dict

from .workflow import Workflow
from .backends.null import NullBackend
from .backends.openai_compat import OpenAICompatBackend
from .backends.gemini import GeminiBackend
from .backends.zhipu import ZhipuBackend
from .backends.kimi import KimiBackend


def parse_kv_params(kvs: list[str]) -> Dict[str, Any]:
    params: Dict[str, Any] = {}
    for kv in kvs:
        if "=" not in kv:
            continue
        k, v = kv.split("=", 1)
        # try to parse json values (numbers/arrays/objects)
        try:
            params[k] = json.loads(v)
        except Exception:
            params[k] = v
    return params


def cmd_run(args: argparse.Namespace) -> int:
    if args.backend == "openai":
        backend = OpenAICompatBackend()
    elif args.backend == "gemini":
        backend = GeminiBackend()
    elif args.backend == "zhipu":
        backend = ZhipuBackend()
    elif args.backend == "kimi":
        backend = KimiBackend()
    else:
        backend = NullBackend()
    wf = Workflow.from_yaml(args.file, backend=backend)
    params = parse_kv_params(args.param or [])
    if args.input and os.path.exists(args.input):
        with open(args.input, "r", encoding="utf-8") as f:
            params.setdefault("text", f.read())
    res = wf.run(params=params, artifacts={"output.txt": "{result}"})
    print(json.dumps({"run_id": res.run_id, "artifacts": res.artifacts}, ensure_ascii=False, indent=2))
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    if args.backend == "openai":
        backend = OpenAICompatBackend()
    elif args.backend == "gemini":
        backend = GeminiBackend()
    elif args.backend == "zhipu":
        backend = ZhipuBackend()
    elif args.backend == "kimi":
        backend = KimiBackend()
    else:
        backend = NullBackend()
    wf = Workflow.from_yaml(args.file, backend=backend)
    steps = [n.name for n in wf.nodes]
    print(json.dumps({"workflow": wf.name, "steps": steps}, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="camle", description="CAMEL-friendly workflow and multi-agent orchestration")
    sp = p.add_subparsers(dest="cmd", required=True)

    p_run = sp.add_parser("run", help="Run a YAML workflow")
    p_run.add_argument("file", help="YAML workflow file")
    p_run.add_argument("--param", "-p", action="append", help="k=v, can be repeated")
    p_run.add_argument("--input", "-i", help="input text file path")
    p_run.add_argument(
        "--backend",
        choices=["null", "openai", "gemini", "zhipu", "kimi"],
        default="null",
        help="LLM backend",
    )
    p_run.set_defaults(func=cmd_run)

    p_plan = sp.add_parser("plan", help="Plan steps without execution")
    p_plan.add_argument("file", help="YAML workflow file")
    p_plan.add_argument("--backend", choices=["null", "openai", "gemini", "zhipu", "kimi"], default="null")
    p_plan.set_defaults(func=cmd_plan)

    args = p.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
