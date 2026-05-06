import json
import time
from typing import Any, Callable

import anthropic

from ..config import Config
from ..pipeline.trace import Tracer


class ToolDefinition:
    def __init__(
        self,
        name: str,
        description: str,
        input_schema: dict,
        fn: Callable,
    ):
        self.name = name
        self.description = description
        self.input_schema = input_schema
        self.fn = fn

    def to_anthropic(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }


class BaseAgent:
    name: str = "BaseAgent"
    system_prompt: str = ""

    def __init__(self, config: Config, tracer: Tracer):
        self.config = config
        self.tracer = tracer
        self._client = anthropic.Anthropic(api_key=config.anthropic_api_key)
        self._tools: list[ToolDefinition] = []

    def _register_tool(self, tool: ToolDefinition) -> None:
        self._tools.append(tool)

    def _execute_tool(self, name: str, input_data: dict) -> Any:
        for tool in self._tools:
            if tool.name == name:
                t0 = time.monotonic()
                result = tool.fn(**input_data)
                self.tracer.log(
                    agent=self.name,
                    step="tool_call",
                    tool=name,
                    latency_ms=int((time.monotonic() - t0) * 1000),
                )
                return result
        raise ValueError(f"Unknown tool: {name}")

    def _run_loop(self, user_message: str) -> list:
        """Run the Claude tool-use loop until end_turn. Returns all content blocks."""
        messages: list[dict] = [{"role": "user", "content": user_message}]
        all_content: list = []

        while True:
            t0 = time.monotonic()
            response = self._client.messages.create(
                model=self.config.model,
                max_tokens=self.config.max_tokens,
                system=self.system_prompt,
                messages=messages,
                tools=[t.to_anthropic() for t in self._tools] if self._tools else anthropic.NOT_GIVEN,
            )
            self.tracer.log(
                agent=self.name,
                step="llm_call",
                stop_reason=response.stop_reason,
                input_tokens=response.usage.input_tokens,
                output_tokens=response.usage.output_tokens,
                latency_ms=int((time.monotonic() - t0) * 1000),
            )

            all_content.extend(response.content)

            if response.stop_reason != "tool_use":
                break

            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = self._execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result) if result is not None else "ok",
                    })

            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})

        return all_content
