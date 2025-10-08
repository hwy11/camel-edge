from __future__ import annotations
from typing import Any, Dict, List, Optional


class LLMBackend:
    """Abstract LLM backend.

    Implementations should return a dict with at least:
    {"text": str, "usage": Optional[dict], "raw": Optional[dict]}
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
        raise NotImplementedError

