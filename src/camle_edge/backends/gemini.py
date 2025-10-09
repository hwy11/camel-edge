from __future__ import annotations
import json
import os
from typing import Any, Dict, List, Optional
from urllib import request, parse, error

from .base import LLMBackend


class GeminiBackend(LLMBackend):
    """Google Gemini (Generative Language) backend.

    Env:
      - GEMINI_API_KEY: required
      - GEMINI_BASE_URL: default https://generativelanguage.googleapis.com
    Endpoint:
      POST {BASE}/v1beta/models/{model}:generateContent?key=API_KEY
    """

    def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None):
        self.base_url = (base_url or os.getenv("GEMINI_BASE_URL") or "https://generativelanguage.googleapis.com").rstrip("/")
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY is required for Gemini backend")

    @staticmethod
    def _convert_messages(messages: List[Dict[str, str]]) -> Dict[str, Any]:
        system_texts: List[str] = []
        contents: List[Dict[str, Any]] = []
        for m in messages:
            role = m.get("role", "user")
            text = m.get("content", "")
            if role == "system":
                system_texts.append(text)
                continue
            if role == "assistant":
                g_role = "model"
            else:
                g_role = "user"
            contents.append({
                "role": g_role,
                "parts": [{"text": text}],
            })
        payload: Dict[str, Any] = {
            "contents": contents or [{"role": "user", "parts": [{"text": ""}]}]
        }
        if system_texts:
            payload["systemInstruction"] = {
                "role": "system",
                "parts": [{"text": "\n\n".join(system_texts)}],
            }
        return payload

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
        q = parse.urlencode({"key": self.api_key})
        url = f"{self.base_url}/v1beta/models/{model}:generateContent?{q}"
        base_payload = self._convert_messages(messages)
        gen_cfg: Dict[str, Any] = {"temperature": temperature}
        if max_tokens is not None:
            gen_cfg["maxOutputTokens"] = max_tokens
        if stop:
            gen_cfg["stopSequences"] = stop
        base_payload["generationConfig"] = gen_cfg

        data = json.dumps(base_payload).encode("utf-8")
        headers = {"content-type": "application/json"}
        req = request.Request(url, data=data, headers=headers, method="POST")
        try:
            with request.urlopen(req, timeout=60) as resp:
                body = resp.read()
                obj = json.loads(body.decode("utf-8"))
        except error.HTTPError as e:  # pragma: no cover
            detail = e.read().decode("utf-8") if hasattr(e, "read") else str(e)
            raise RuntimeError(f"Gemini API error: {e.code} {detail}")
        except (TimeoutError, ConnectionError, OSError) as e:  # pragma: no cover
            raise RuntimeError(f"Gemini API request failed: {e}")

        text = ""
        try:
            cands = obj.get("candidates") or []
            if cands:
                parts = cands[0].get("content", {}).get("parts", [])
                if parts:
                    text = parts[0].get("text", "")
        except (KeyError, IndexError, TypeError):
            pass
        if not text:
            text = json.dumps(obj, ensure_ascii=False)
        return {"text": text, "usage": obj.get("usageMetadata"), "raw": obj}

