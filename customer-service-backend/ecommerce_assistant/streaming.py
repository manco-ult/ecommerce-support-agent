"""Request-local events. No shared engine instance holds a user's stream."""
import asyncio
from contextvars import ContextVar

_events: ContextVar[asyncio.Queue | None] = ContextVar("chat_events", default=None)


def streaming():
    return _events.get() is not None


async def publish(event, **data):
    queue = _events.get()
    if queue is not None:
        await queue.put((event, data))


async def reply_text(chain, inputs):
    if not streaming():
        return await chain.ainvoke(inputs)
    await publish("reply_start")
    parts = []
    async for text in chain.astream(inputs):
        if text:
            parts.append(text)
            await publish("delta", text=text)
    return "".join(parts)
