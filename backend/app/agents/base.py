import json
from collections.abc import Awaitable, Callable
from functools import lru_cache
from typing import Any

from openai import AsyncOpenAI

from app.config import settings

ToolHandler = Callable[[dict[str, Any]], Awaitable[Any]]


@lru_cache(maxsize=1)
def get_openai_client() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url or None,
    )


async def run_tool_agent(
    system_prompt: str,
    user_prompt: str,
    tools: list[dict[str, Any]],
    tool_handlers: dict[str, ToolHandler],
    max_rounds: int = 8,
) -> str:
    client = get_openai_client()
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    for _ in range(max_rounds):
        response = await client.chat.completions.create(
            model=settings.openai_model,
            messages=messages,
            tools=tools if tools else None,
        )
        msg = response.choices[0].message

        if not msg.tool_calls:
            return msg.content or ""

        messages.append(msg.model_dump(exclude_none=True))

        for call in msg.tool_calls:
            name = call.function.name
            args = json.loads(call.function.arguments or "{}")
            handler = tool_handlers.get(name)
            result = await handler(args) if handler else {"error": f"Unknown tool: {name}"}
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )

    return "وصل الوكيل إلى الحد الأقصى من الخطوات دون رد نهائي."
