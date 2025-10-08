from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .agents import Agent


class Node:
    name: str

    def __init__(self, name: str):
        self.name = name

    def run(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError


class SplitTextNode(Node):
    def __init__(self, name: str, *, input_key: str = "text", chunk_size: int = 1200, overlap: int = 100):
        super().__init__(name)
        self.input_key = input_key
        self.chunk_size = chunk_size
        self.overlap = overlap

    def run(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        text = ctx.get(self.input_key, "")
        if not isinstance(text, str) or not text:
            raise ValueError(f"SplitTextNode requires non-empty string in ctx['{self.input_key}']")
        chunks: List[str] = []
        i = 0
        n = len(text)
        while i < n:
            end = min(i + self.chunk_size, n)
            chunk = text[i:end]
            chunks.append(chunk)
            if end == n:
                break
            i = end - self.overlap if self.overlap > 0 else end
            if i < 0:
                i = 0
        out = {"chunks": chunks, "count": len(chunks)}
        ctx[self.name] = out
        return out


class AgentNode(Node):
    def __init__(self, name: str, *, agent: Agent, input_key: str = "text", template: Optional[str] = None):
        super().__init__(name)
        self.agent = agent
        self.input_key = input_key
        self.template = template

    def render(self, ctx: Dict[str, Any]) -> str:
        value = ctx.get(self.input_key, "")
        text = str(value)
        if self.template:
            # Minimal templating using Python format-map
            try:
                text = self.template.format_map({"input": value, **ctx})
            except Exception:
                text = self.template.replace("{input}", str(value))
        return text

    def run(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        message = self.render(ctx)
        res = self.agent.call(message=message)
        out = {"text": res.get("text", ""), "usage": res.get("usage", {}), "raw": res.get("raw")}
        ctx[self.name] = out
        return out


class MapAgentNode(Node):
    def __init__(self, name: str, *, agent: Agent, list_key: str = "chunks", item_template: Optional[str] = None):
        super().__init__(name)
        self.agent = agent
        self.list_key = list_key
        self.item_template = item_template

    def run(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        items = ctx.get(self.list_key)
        if isinstance(items, dict):
            if "chunks" in items:
                items = items["chunks"]
            elif "items" in items:
                items = items["items"]
        if not isinstance(items, list):
            raise ValueError(f"MapAgentNode requires list in ctx['{self.list_key}'] or a dict with 'chunks'/'items'")
        outputs: List[str] = []
        for idx, item in enumerate(items):
            if self.item_template:
                try:
                    msg = self.item_template.format_map({"item": item, "index": idx, **ctx})
                except Exception:
                    msg = self.item_template.replace("{item}", str(item))
            else:
                msg = str(item)
            res = self.agent.call(message=msg)
            outputs.append(res.get("text", ""))
        out = {"items": outputs, "count": len(outputs)}
        ctx[self.name] = out
        return out


class JoinNode(Node):
    def __init__(self, name: str, *, list_key: str = "items", sep: str = "\n\n"):
        super().__init__(name)
        self.list_key = list_key
        self.sep = sep

    def run(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        items = ctx.get(self.list_key)
        if isinstance(items, dict) and "items" in items:
            items = items["items"]
        if not isinstance(items, list):
            raise ValueError(f"JoinNode requires list at ctx['{self.list_key}'] or ctx['{self.list_key}']['items']")
        text = self.sep.join(str(x) for x in items)
        out = {"text": text}
        ctx[self.name] = out
        return out
