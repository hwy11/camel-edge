from __future__ import annotations
import hashlib
from typing import Any, Dict, List, Optional

from .base import LLMBackend


class NullBackend(LLMBackend):
    """Deterministic mock backend for offline/dev usage.

    It echoes a short transformation of the last user message so pipeline
    wiring can be tested without network or credentials.
    """

    def chat(
        self,
        *,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        stop: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        last_user = next((m["content"] for m in reversed(messages) if m.get("role") == "user"), "")
        sys = next((m["content"] for m in messages if m.get("role") == "system"), "")
        # Build a short, deterministic hash for predictability
        h = hashlib.sha1(last_user.encode("utf-8")).hexdigest()[:8]
        text = f"[MOCK:{model}:{h}] {last_user[:160]}"
        if sys:
            text += f"\n(system: {sys[:60]})"
        return {"text": text, "usage": {"mock": True}, "raw": {"messages": messages}}

