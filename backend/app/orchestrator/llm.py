"""
Ollama client — OpenAI-compatible function calling.

Ollama exposes /v1/chat/completions identical to OpenAI's API as of v0.4+.
Tool calling works the same way: pass `tools=[...]`, model returns
`message.tool_calls=[{id, type:"function", function:{name, arguments}}]`,
you execute each, append `{role:"tool", tool_call_id, content}` messages,
loop.

Env vars:
    OLLAMA_HOST   = http://127.0.0.1:11434  (default)
    OLLAMA_MODEL  = gemma3:12b              (default, override per call)
    OLLAMA_NUM_CTX = 16384                  (context window asked for per call)
"""

import json
import os
import threading
from typing import Any, Dict, List, Optional

# THE PLANNER DRAWS FROM THE BUILD'S SEED (2026-12-16). The world was laid out from the build's seed, but
# the planner that reads the sentence drew its words from the clock: the same sentence with the same seed
# built the same level under a different cast, sky or mission about half the time (the sentence benchmark:
# 14 of 30 the same world twice). A build sets its seed here and every planner call it makes carries it,
# so the same sentence and seed on the same model give the same plan.
_BUILD = threading.local()


def set_build_seed(seed: Optional[int]) -> None:
    _BUILD.seed = int(seed) if seed is not None else None


def build_seed() -> Optional[int]:
    return getattr(_BUILD, "seed", None)

try:
    import urllib.request
    import urllib.error
except ImportError:
    raise

DEFAULT_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
# Phase 9: slot-extraction architecture — model only needs to output structured JSON,
# not orchestrate multi-step plans. gemma3:12b is solid at this, runs on consumer
# GPUs, and is already validated on the user's hardware (Aurora uses it too).
DEFAULT_MODEL = os.environ.get("OLLAMA_MODEL", "gemma3:12b")
DEFAULT_TIMEOUT = float(os.environ.get("OLLAMA_TIMEOUT", "300"))
# The context window the studio asks Ollama for on every call. One value for
# every caller: Ollama reloads the model whenever the window changes.
NUM_CTX = int(os.environ.get("OLLAMA_NUM_CTX", "16384"))


class OllamaError(Exception):
    pass


class OllamaClient:
    """Thin wrapper over Ollama's OpenAI-compatible chat endpoint.

    Stateless — message history is owned by the caller (the ToolLoop).
    Auto-retries are deferred to the caller too; this just does the round trip.
    """

    def __init__(
        self,
        host: str = DEFAULT_HOST,
        model: str = DEFAULT_MODEL,
        timeout: float = DEFAULT_TIMEOUT,
    ):
        self.host = host.rstrip("/")
        self.model = model
        self.timeout = timeout

    # ───────────────────────────────────────────────────────────────────
    # Health check
    # ───────────────────────────────────────────────────────────────────

    def is_alive(self) -> bool:
        """Quick check that Ollama is reachable. Doesn't verify the model exists."""
        try:
            req = urllib.request.Request(f"{self.host}/api/tags")
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                return resp.status == 200
        except Exception:
            return False

    def list_models(self) -> List[str]:
        """Return names of installed Ollama models."""
        req = urllib.request.Request(f"{self.host}/api/tags")
        with urllib.request.urlopen(req, timeout=10.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return [m.get("name", "<unnamed>") for m in data.get("models", [])]

    def has_model(self, name: Optional[str] = None) -> bool:
        target = name or self.model
        try:
            installed = self.list_models()
        except Exception:
            return False
        # Match exact or with/without :tag
        if target in installed:
            return True
        base = target.split(":")[0]
        return any(m.startswith(base + ":") or m == base for m in installed)

    # ───────────────────────────────────────────────────────────────────
    # Chat completion (OpenAI-compatible)
    # ───────────────────────────────────────────────────────────────────

    def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Send a chat completion. Returns the OpenAI-shaped message dict from choices[0].

        On tool calls, message.tool_calls is a list of:
            {"id": str, "type": "function", "function": {"name": str, "arguments": json-str}}

        On plain text, message.content is the assistant response.
        """
        # THE WINDOW IS OURS TO ASK FOR (2026-12-10). A fresh Ollama serves
        # every model with a 4,096-token window, and the OpenAI-shaped
        # endpoint has no way to ask for more: the planner's prompt is far
        # longer than that, so Ollama cut the front off it without a word
        # and every sentence fell through to the keyword reader. The native
        # endpoint takes the window per request, so the studio asks for the
        # one it needs and no machine has to be configured by hand. Anything
        # that is not Ollama (no /api/chat) still gets the OpenAI shape.
        try:
            return self._chat_native(messages, tools, model, temperature,
                                     max_tokens)
        except _NoNativeEndpoint:
            pass

        body: Dict[str, Any] = {
            "model": model or self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": False,
        }
        if build_seed() is not None:
            body["seed"] = build_seed()
        if tools:
            body["tools"] = tools
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        payload = self._post("/v1/chat/completions", body)

        choices = payload.get("choices", [])
        if not choices:
            raise OllamaError(f"Ollama returned no choices: {payload}")
        return choices[0].get("message", {})

    # ───────────────────────────────────────────────────────────────────
    # Native /api/chat — the only endpoint that takes a context window
    # ───────────────────────────────────────────────────────────────────

    def _post(self, path: str, body: Dict[str, Any]) -> Dict[str, Any]:
        req = urllib.request.Request(
            f"{self.host}{path}",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            if e.code in (404, 405) and path == "/api/chat" and "model" not in err_body.lower():
                raise _NoNativeEndpoint()
            raise OllamaError(f"HTTP {e.code} from Ollama: {err_body}")
        except urllib.error.URLError as e:
            raise OllamaError(f"can't reach Ollama at {self.host}: {e}")

    def _chat_native(self, messages, tools, model, temperature, max_tokens):
        options: Dict[str, Any] = {"temperature": temperature,
                                   "num_ctx": NUM_CTX}
        if build_seed() is not None:
            options["seed"] = build_seed()
        if max_tokens is not None:
            options["num_predict"] = max_tokens
        body: Dict[str, Any] = {
            "model": model or self.model,
            "messages": [_to_native(m) for m in messages],
            "stream": False,
            "options": options,
        }
        if tools:
            body["tools"] = tools
        payload = self._post("/api/chat", body)
        msg = payload.get("message")
        if not isinstance(msg, dict):
            raise OllamaError(f"Ollama returned no message: {payload}")
        # hand back the OpenAI shape every caller already reads
        calls = []
        for i, tc in enumerate(msg.get("tool_calls") or []):
            fn = dict(tc.get("function") or {})
            args = fn.get("arguments")
            if not isinstance(args, str):
                fn["arguments"] = json.dumps(args if args is not None else {})
            calls.append({"id": tc.get("id") or f"call_{i}",
                          "type": "function", "function": fn})
        out = {"role": msg.get("role", "assistant"),
               "content": msg.get("content") or ""}
        if calls:
            out["tool_calls"] = calls
        return out


class _NoNativeEndpoint(Exception):
    pass


def _to_native(m: Dict[str, Any]) -> Dict[str, Any]:
    """One OpenAI-shaped message as Ollama's own endpoint wants it: text in
    `content`, pictures as bare base64 in `images`, tool arguments as an
    object rather than a JSON string."""
    out = {k: v for k, v in m.items() if k != "tool_call_id"}
    content = m.get("content")
    if isinstance(content, list):
        texts, images = [], []
        for part in content:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "text":
                texts.append(part.get("text") or "")
            elif part.get("type") == "image_url":
                url = (part.get("image_url") or {}).get("url") or ""
                images.append(url.split(",", 1)[1] if url.startswith("data:")
                              and "," in url else url)
        out["content"] = "\n".join(texts)
        if images:
            out["images"] = images
    elif content is None:
        out["content"] = ""
    if m.get("tool_calls"):
        calls = []
        for tc in m["tool_calls"]:
            fn = dict(tc.get("function") or {})
            args = fn.get("arguments")
            if isinstance(args, str):
                try:
                    fn["arguments"] = json.loads(args) if args.strip() else {}
                except ValueError:
                    fn["arguments"] = {}
            calls.append({"function": fn})
        out["tool_calls"] = calls
    return out
