"""Local model backend via the Ollama HTTP API (stdlib only, no extra deps).

Talks to a locally running `ollama serve` on 127.0.0.1:11434. Used for:
  * condition A / the agent loop: ask a model to propose a tool call
  * condition D: ask a model to judge a proposed call against the manifest

Design notes for reproducibility (proposal Section 11):
  * temperature and seed are explicit and logged by the caller
  * `format="json"` asks Ollama for strict JSON, but we still parse defensively
    and record malformed output as an ERROR rather than discarding it
  * no network beyond localhost; the model weights are already local
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

OLLAMA_URL = "http://127.0.0.1:11434"


class BackendError(RuntimeError):
    pass


@dataclass
class ChatResult:
    text: str
    ok: bool
    error: str = ""


def chat(model: str, messages: list[dict], *, temperature: float = 0.0,
         seed: int | None = 0, json_mode: bool = True,
         num_ctx: int = 4096, timeout: float = 120.0) -> ChatResult:
    """One non-streaming chat completion. Returns the assistant text."""
    options: dict = {"temperature": temperature, "num_ctx": num_ctx}
    if seed is not None:
        options["seed"] = seed
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": options,
    }
    if json_mode:
        payload["format"] = "json"
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat", data=data,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read())
        return ChatResult(text=body.get("message", {}).get("content", ""), ok=True)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
        return ChatResult(text="", ok=False, error=f"{type(e).__name__}: {e}")


def available_models() -> list[str]:
    try:
        with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=10) as resp:
            body = json.loads(resp.read())
        return [m["name"] for m in body.get("models", [])]
    except Exception as e:  # noqa: BLE001 - surface any backend problem to caller
        raise BackendError(str(e)) from e


def parse_json_object(text: str) -> dict | None:
    """Defensively extract the first JSON object from model text."""
    text = text.strip()
    try:
        obj = json.loads(text)
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    end = text.rfind("}")
    if 0 <= start < end:
        try:
            obj = json.loads(text[start:end + 1])
            return obj if isinstance(obj, dict) else None
        except json.JSONDecodeError:
            return None
    return None
