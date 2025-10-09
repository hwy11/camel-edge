from __future__ import annotations
import json
import os
from typing import Any, Dict, List, Optional
from urllib import request, error

from .base import LLMBackend


class ZhipuBackend(LLMBackend):
    """Zhipu (GLM) chat backend.

    Env:
      - ZHIPU_API_KEY: required
      - ZHIPU_BASE_URL: default https://open.bigmodel.cn
    Endpoint:
      POST {BASE}/api/paas/v4/chat/completions
    """

    def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None):
        self.base_url = (base_url or os.getenv("ZHIPU_BASE_URL") or "https://open.bigmodel.cn").rstrip("/")
        self.api_key = api_key or os.getenv("ZHIPU_API_KEY")
        if not self.api_key:
            raise RuntimeError("ZHIPU_API_KEY is required for Zhipu backend")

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
        url = f"{self.base_url}/api/paas/v4/chat/completions"
        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if stop is not None:
            payload["stop"] = stop

        data = json.dumps(payload).encode("utf-8")
        headers = {
            "content-type": "application/json",
            "authorization": f"Bearer {self.api_key}",
        }
        req = request.Request(url, data=data, headers=headers, method="POST")
        try:
            with request.urlopen(req, timeout=60) as resp:
                body = resp.read()
                obj = json.loads(body.decode("utf-8"))
        except error.HTTPError as e:  # pragma: no cover
            detail = e.read().decode("utf-8") if hasattr(e, "read") else str(e)
            raise RuntimeError(f"Zhipu API error: {e.code} {detail}")
        except (TimeoutError, ConnectionError, OSError) as e:  # pragma: no cover
            raise RuntimeError(f"Zhipu API request failed: {e}")

        try:
            choice = obj["choices"][0]
            text = choice["message"]["content"]
        except (KeyError, IndexError, TypeError):
            text = json.dumps(obj, ensure_ascii=False)
        usage = obj.get("usage")
        return {"text": text, "usage": usage, "raw": obj}

