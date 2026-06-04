import base64
import json
import uuid
from abc import ABC, abstractmethod
from typing import Any
import httpx
from aether.config import settings


class LLMClient(ABC):
    @abstractmethod
    async def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict[str, Any]:
        ...

    @abstractmethod
    async def vision(self, messages: list[dict], image_path: str) -> str:
        ...

    @abstractmethod
    async def is_available(self) -> bool:
        ...

    @staticmethod
    def parse_tool_call(response: dict[str, Any]) -> tuple[str | None, dict[str, Any]] | None:
        msg = response.get("message", {})
        if "tool_calls" in msg and msg["tool_calls"]:
            tc = msg["tool_calls"][0]
            return tc["function"]["name"], tc["function"]["arguments"]
        return None


class OllamaClient(LLMClient):
    def __init__(self):
        self.host = settings.ollama_host
        self.text_model = settings.text_model
        self.vision_model = settings.vision_model
        self.client = httpx.AsyncClient(timeout=120.0)
        self._model_probed = False

    async def _probe_model(self):
        if self._model_probed:
            return
        self._model_probed = True
        try:
            resp = await self.client.get(f"{self.host}/api/tags", timeout=5.0)
            if resp.status_code == 200:
                models = resp.json().get("models", [])
                vision_families = {"clip", "mmproj"}
                text_models = []
                for m in models:
                    fams = set(m.get("details", {}).get("families", [m["name"]]))
                    if "embed" in m["name"].lower():
                        continue
                    if vision_families & fams:
                        continue
                    text_models.append(m["name"])
                if not text_models:
                    return
                if not self.text_model or self.text_model not in text_models:
                    self.text_model = text_models[0]
                    print(f"[Aether] Ollama: using '{self.text_model}'")
        except Exception:
            pass

    async def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict[str, Any]:
        await self._probe_model()
        ollama_messages = []
        for msg in messages:
            m = dict(msg)
            if m.get("role") == "tool":
                m.pop("tool_call_id", None)
            ollama_messages.append(m)

        body = {
            "model": self.text_model,
            "messages": ollama_messages,
            "stream": False,
            "options": {"num_ctx": settings.context_window},
        }
        if tools:
            body["tools"] = tools

        resp = await self.client.post(f"{self.host}/api/chat", json=body)
        if resp.status_code != 200:
            raise httpx.HTTPStatusError(
                f"Ollama API error {resp.status_code}: {resp.text[:1000]}",
                request=resp.request, response=resp,
            )
        data = resp.json()
        msg = data.get("message", {})
        if "tool_calls" in msg and msg["tool_calls"]:
            for tc in msg["tool_calls"]:
                tc.setdefault("id", str(uuid.uuid4()))
        return data

    async def vision(self, messages: list[dict], image_path: str) -> str:
        with open(image_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        msgs = []
        for i, msg in enumerate(messages):
            entry = {"role": msg["role"], "content": msg["content"]}
            if i == len(messages) - 1:
                entry["images"] = [b64]
            msgs.append(entry)
        body = {
            "model": self.vision_model,
            "messages": msgs,
            "stream": False,
        }
        resp = await self.client.post(f"{self.host}/api/chat", json=body)
        if resp.status_code == 404:
            return f"Vision model '{self.vision_model}' not available. Pull it with: ollama pull {self.vision_model}"
        if resp.status_code == 500:
            return f"Vision model '{self.vision_model}' failed to load (out of memory or model error). Try: ollama stop {self.text_model} && ollama run {self.vision_model}"
        resp.raise_for_status()
        return resp.json()["message"]["content"]

    async def is_available(self) -> bool:
        try:
            resp = await self.client.get(f"{self.host}/api/tags", timeout=5.0)
            if resp.status_code != 200:
                return False
            models = resp.json().get("models", [])
            return any("embed" not in m["name"].lower() for m in models)
        except Exception:
            return False


class LmStudioClient(LLMClient):
    def __init__(self):
        self.host = settings.lm_studio_host
        self.text_model = settings.text_model
        self.vision_model = settings.vision_model
        self.client = httpx.AsyncClient(timeout=120.0)
        self._model_probed = False

    async def _probe_model(self):
        if self._model_probed:
            return
        self._model_probed = True
        try:
            resp = await self.client.get(f"{self.host}/v1/models", timeout=5.0)
            if resp.status_code == 200:
                models = resp.json().get("data", [])
                chat_models = [m["id"] for m in models if "embedding" not in m["id"].lower()]
                if not chat_models:
                    return
                if not self.text_model or self.text_model not in chat_models:
                    old = self.text_model or "(none)"
                    self.text_model = chat_models[0]
                    print(f"[Aether] LM Studio: using '{self.text_model}'")
        except Exception:
            pass

    async def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict[str, Any]:
        await self._probe_model()
        lm_messages = []
        for msg in messages:
            m = dict(msg)
            if "tool_calls" in m and m["tool_calls"]:
                for tc in m["tool_calls"]:
                    fn = tc.get("function", {})
                    if isinstance(fn.get("arguments"), dict):
                        fn["arguments"] = json.dumps(fn["arguments"])
                    tc["type"] = tc.get("type", "function")
            lm_messages.append(m)
        body = {
            "model": self.text_model,
            "messages": lm_messages,
            "stream": False,
            "max_tokens": settings.max_tokens,
        }
        if tools:
            body["tools"] = tools

        resp = await self.client.post(f"{self.host}/v1/chat/completions", json=body)
        if resp.status_code != 200:
            raise httpx.HTTPStatusError(
                f"LM Studio API error {resp.status_code}: {resp.text[:1000]}",
                request=resp.request, response=resp,
            )
        data = resp.json()
        choice = data["choices"][0]
        msg = choice["message"]
        normalized = {"message": {"role": msg["role"], "content": msg.get("content") or ""}}
        if msg.get("reasoning_content"):
            normalized["message"]["reasoning_content"] = msg["reasoning_content"]
        if "tool_calls" in msg and msg["tool_calls"]:
            tool_calls = []
            for tc in msg["tool_calls"]:
                if tc.get("type") == "function":
                    tool_calls.append({
                        "id": tc["id"],
                        "function": {
                            "name": tc["function"]["name"],
                            "arguments": json.loads(tc["function"]["arguments"]),
                        }
                    })
            normalized["message"]["tool_calls"] = tool_calls
        return normalized

    async def vision(self, messages: list[dict], image_path: str) -> str:
        with open(image_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        openai_messages = []
        for i, msg in enumerate(messages):
            if i == len(messages) - 1:
                content = []
                if msg.get("content"):
                    content.append({"type": "text", "text": msg["content"]})
                content.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{b64}"}
                })
                openai_messages.append({"role": msg["role"], "content": content})
            else:
                openai_messages.append({"role": msg["role"], "content": msg.get("content", "")})
        body = {
            "model": self.vision_model,
            "messages": openai_messages,
            "stream": False,
        }
        resp = await self.client.post(f"{self.host}/v1/chat/completions", json=body)
        if resp.status_code == 404:
            return f"Vision model '{self.vision_model}' not available in LM Studio"
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    async def is_available(self) -> bool:
        try:
            resp = await self.client.get(f"{self.host}/v1/models", timeout=5.0)
            if resp.status_code != 200:
                return False
            models = resp.json().get("data", [])
            chat_models = [m["id"] for m in models if "embedding" not in m["id"].lower()]
            return len(chat_models) > 0
        except Exception:
            return False


def create_llm_client() -> LLMClient:
    if settings.llm_backend == "lm_studio":
        return LmStudioClient()
    return OllamaClient()
