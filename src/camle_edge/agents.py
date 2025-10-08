from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .backends.base import LLMBackend


@dataclass
class Agent:
    model: str
    system: str = ""
    backend: Optional[LLMBackend] = None
    temperature: float = 0.2
    max_tokens: Optional[int] = None

    def call(self, *, message: str | None = None, messages: Optional[List[Dict[str, str]]] = None, **kwargs: Any) -> Dict[str, Any]:
        if self.backend is None:
            raise RuntimeError("Agent.backend is not set. Provide an LLMBackend instance.")
        if messages is None:
            if message is None:
                raise ValueError("Either 'message' or 'messages' must be provided")
            messages = []
            if self.system:
                messages.append({"role": "system", "content": self.system})
            messages.append({"role": "user", "content": message})
        return self.backend.chat(
            messages=messages,
            model=self.model,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            **kwargs,
        )

