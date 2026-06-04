from __future__ import annotations
from typing import Any, Awaitable, Callable
from aether.llm.client import LLMClient
from aether.core.tools import ToolLibrary
from aether.core.context import build_context
from aether.memory.store import MemoryStore
from aether.config import settings


class Agent:
    def __init__(self, llm: LLMClient, tools: ToolLibrary, memory: MemoryStore):
        self.llm = llm
        self.tools = tools
        self.memory = memory
        self.messages: list[dict[str, Any]] = []
        self.cancelled = False

    def cancel(self):
        self.cancelled = True

    async def run(
        self,
        user_input: str,
        screenshot_path: str | None = None,
        on_thought: Callable[[str], None] | None = None,
        on_reasoning: Callable[[str], None] | None = None,
        on_tool_call: Callable[[str, dict], None] | None = None,
        on_approval: Callable[[str, dict], Awaitable[bool]] | None = None,
    ) -> str:
        context = await build_context()
        tool_schemas = self.tools.list_schemas()

        memories = await self.memory.search(user_input, limit=5)
        memory_block = ""
        if memories:
            lines = []
            for m in memories:
                lines.append(m.get("content", ""))
            memory_block = "\nRelevant memories from previous sessions:\n" + "\n---\n".join(lines)

        tool_names = ", ".join(self.tools.list_names())
        system_prompt = f"""You are Aether, a local-first AI desktop agent.

Available tools: {tool_names}

Current permission mode: {settings.permission_mode}
- read-only: you may only read information (screenshots, clipboard, files in sandbox)
- sandboxed: file I/O is restricted to sandboxed directories (Desktop, Documents)
- supervised: actions require user approval
- autonomous: all actions permitted

Current context: {context}
{memory_block}

You can use tools by calling them via function calling. If no tool is needed, just respond naturally to the user. Only use a tool when the user's request requires a specific action like file operations, browser control, mouse/keyboard input, screenshots, or shell commands."""

        if self.messages and self.messages[0]["role"] == "system":
            self.messages[0] = {"role": "system", "content": system_prompt}
        else:
            self.messages.insert(0, {"role": "system", "content": system_prompt})

        self.messages.append({"role": "user", "content": user_input})

        for step in range(settings.max_tool_calls):
            if self.cancelled:
                self.cancelled = False
                return "Cancelled."

            response = await self.llm.chat(self.messages, tool_schemas)

            if self.cancelled:
                self.cancelled = False
                return "Cancelled."

            msg = response.get("message", {})
            content = msg.get("content", "")

            reasoning = msg.get("reasoning_content")
            if reasoning and on_reasoning:
                on_reasoning(reasoning)

            parsed = LLMClient.parse_tool_call(response)
            if parsed:
                name, args = parsed
                if content and on_thought:
                    on_thought(content)
                if on_tool_call:
                    on_tool_call(name, args)
                tc = response["message"]["tool_calls"]
                self.messages.append({
                    "role": "assistant",
                    "content": content or "",
                    "tool_calls": tc,
                })

                spec = self.tools.get(name)
                if spec is None:
                    result = f"Error: Unknown tool '{name}'"
                else:
                    if spec.requires_approval and on_approval:
                        approved = await on_approval(name, args)
                        if not approved:
                            result = f"Tool '{name}' was rejected by user"
                            self.messages.append({
                                "role": "tool",
                                "tool_call_id": tc[0].get("id", ""),
                                "content": result,
                            })
                            continue
                    try:
                        result = await spec.handler(**args)
                    except Exception as e:
                        result = f"Error calling {name}: {e}"

                self.messages.append({
                    "role": "tool",
                    "tool_call_id": tc[0].get("id", ""),
                    "content": str(result)[:2000],
                })
            else:
                if content and on_thought:
                    on_thought(content)
                self.messages.append({"role": "assistant", "content": content})
                await self.memory.store(user_input, content, {})
                return content

        return "Maximum steps reached. Please refine your request."
