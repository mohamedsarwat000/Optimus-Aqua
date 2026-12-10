import json
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from contextvars import ContextVar
from functools import lru_cache
from typing import Any

from openai import AsyncOpenAI

from app.agents.provider import custom_provider_http_client
from app.config import settings

FARMER_STYLE = (
    "اكتب بالعربية السهلة التي يعرفها المزارع "
    "استعمل جملا قصيرة وكل فكرة في سطر "
    "لا تستعمل الرموز الخاصة أو الوجوه أو الزخارف أو الجداول أو الرسوم "
    "اكتب وحدات القياس بالكلمات"
)

ToolHandler = Callable[[dict[str, Any]], Awaitable[Any]]
_simulation_llm: ContextVar[tuple[AsyncOpenAI, str] | None] = ContextVar(
    "simulation_llm", default=None
)


@lru_cache(maxsize=1)
def get_openai_client() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url or None,
    )


@asynccontextmanager
async def simulation_llm(
    model: str | None, api_key: str | None, *, base_url: str | None = None
) -> AsyncIterator[None]:
    if not model and not api_key and not base_url:
        yield
        return

    if base_url and not api_key:
        raise ValueError("أدخل مفتاح API الخاص بمزود نموذج اللغة المحدد.")

    if api_key:
        http_client = (
            await custom_provider_http_client(base_url, configured_base_url=settings.openai_base_url)
            if base_url
            else None
        )
        client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url or settings.openai_base_url or None,
            http_client=http_client,
        )
    else:
        client = get_openai_client()
    token = _simulation_llm.set((client, model or settings.openai_model))
    try:
        yield
    finally:
        _simulation_llm.reset(token)
        if api_key:
            await client.close()


async def run_tool_agent(
    system_prompt: str,
    user_prompt: str | list[dict[str, Any]],
    tools: list[dict[str, Any]],
    tool_handlers: dict[str, ToolHandler],
    max_rounds: int = 8,
    history: list[dict[str, Any]] | None = None,
    day_context: str = "",
) -> str:
    options = _simulation_llm.get()
    client, model = options or (get_openai_client(), settings.openai_model)
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": f"{FARMER_STYLE}\n{day_context}\n{system_prompt}"},
        *(history or []),
        {"role": "user", "content": user_prompt},
    ]

    for _ in range(max_rounds):
        response = await client.chat.completions.create(
            model=model,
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
