from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    yaml = None  # Sentinel; CLI will error with a helpful message if used.

from .agents import Agent
from .backends.null import NullBackend
from .nodes import SplitTextNode, AgentNode, MapAgentNode, JoinNode, Node
from .runtime import RunStore


@dataclass
class WorkflowResult:
    run_id: str
    outputs: Dict[str, Any]
    artifacts: Dict[str, str]


class Workflow:
    def __init__(self, name: str, *, backend: Optional[Any] = None):
        self.name = name
        self.backend = backend or NullBackend()
        self.nodes: List[Node] = []

    def add(self, node: Node) -> "Workflow":
        self.nodes.append(node)
        return self

    def run(self, *, params: Optional[Dict[str, Any]] = None, artifacts: Optional[Dict[str, str]] = None) -> WorkflowResult:
        ctx: Dict[str, Any] = {}
        if params:
            ctx.update(params)
        # Execute sequentially
        for node in self.nodes:
            node.run(ctx)
        # Collect outputs (last node's output as summary)
        outputs = {n.name: ctx.get(n.name) for n in self.nodes}
        last = self.nodes[-1].name if self.nodes else None
        if last and isinstance(outputs.get(last), dict) and "text" in outputs[last]:
            outputs["result"] = outputs[last]["text"]
        # Persist artifacts if asked
        run_store = RunStore()
        run = run_store.create(meta={"workflow": self.name})
        art_paths: Dict[str, str] = {}
        if artifacts:
            for name, expr in artifacts.items():
                # Very simple context interpolation
                content = str(expr)
                try:
                    content = expr.format_map({**outputs, **ctx})
                except (KeyError, ValueError, TypeError):
                    pass
                path = run_store.write_artifact(run, name, content)
                art_paths[name] = path
        return WorkflowResult(run_id=run["id"], outputs=outputs, artifacts=art_paths)

    # ---------- YAML DSL (MVP: pipeline-sequential) ----------
    @staticmethod
    def from_yaml(path: str, *, backend: Optional[Any] = None) -> "Workflow":
        if yaml is None:
            raise RuntimeError("PyYAML is required. Install optional extras: pip install -e .[yaml]")
        with open(path, "r", encoding="utf-8") as f:
            spec = yaml.safe_load(f)
        name = spec.get("name") or "workflow"
        wf = Workflow(name, backend=backend)

        # Resolve agent defaults
        default_model = spec.get("default_model", "gpt-4o")
        system_default = spec.get("system", "")

        nodes_spec: Dict[str, Any] = spec.get("nodes", {})
        pipeline: List[str] = spec.get("pipeline") or list(nodes_spec.keys())

        # Build nodes in pipeline order
        agent_cache: Dict[str, Agent] = {}
        for node_id in pipeline:
            ns = nodes_spec[node_id]
            ntype = ns.get("type")
            if ntype == "split":
                node = SplitTextNode(
                    node_id,
                    input_key=ns.get("input_key", "text"),
                    chunk_size=int(ns.get("chunk_size", 1200)),
                    overlap=int(ns.get("overlap", 100)),
                )
            elif ntype == "agent":
                model = ns.get("model", default_model)
                system = ns.get("system", system_default)
                agent_key = f"{model}\n{system}"
                agent = agent_cache.get(agent_key)
                if agent is None:
                    agent = Agent(model=model, system=system, backend=backend or NullBackend())
                    agent_cache[agent_key] = agent
                node = AgentNode(
                    node_id,
                    agent=agent,
                    input_key=ns.get("input_key", "text"),
                    template=ns.get("template"),
                )
            elif ntype == "map_agent":
                model = ns.get("model", default_model)
                system = ns.get("system", system_default)
                agent_key = f"{model}\n{system}"
                agent = agent_cache.get(agent_key)
                if agent is None:
                    agent = Agent(model=model, system=system, backend=backend or NullBackend())
                    agent_cache[agent_key] = agent
                node = MapAgentNode(
                    node_id,
                    agent=agent,
                    list_key=ns.get("list_key", "chunks"),
                    item_template=ns.get("item_template"),
                )
            elif ntype == "join":
                node = JoinNode(
                    node_id,
                    list_key=ns.get("list_key", "items"),
                    sep=ns.get("sep", "\n\n"),
                )
            else:
                raise ValueError(f"Unsupported node type: {ntype}")
            wf.add(node)
        return wf

