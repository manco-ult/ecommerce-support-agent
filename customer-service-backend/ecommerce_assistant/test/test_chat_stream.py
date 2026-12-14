import asyncio
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from ecommerce_assistant.api.routers.chat_router import router, stream_chat
from ecommerce_assistant.api.routers.dependencies import get_dialogue_service
from ecommerce_assistant.api.schemas import ChatRequest
from ecommerce_assistant.domain.messages import BotMessage, ProcessResult
from ecommerce_assistant.streaming import publish, reply_text, streaming


class Echo:
    async def astream(self, inputs):
        for text in ["你好", "\n", inputs["text"]]:
            yield text


async def process(message):
    await publish("progress", stage="chitchat", label="组织回复")
    text = await reply_text(Echo(), {"text": message.text})
    return ProcessResult(message_id=message.message_id, sender_id=message.sender_id,
                         messages=[BotMessage(text=text)])


class ChatStreamTest(unittest.IsolatedAsyncioTestCase):
    async def test_concurrent_calls(self):
        async def run(text):
            response = await stream_chat(ChatRequest(sender_id=text, text=text), SimpleNamespace(process_message=process))
            frames = [s async for s in response.body_iterator]
            data = [json.loads(f.split("data: ")[1]) for f in frames]
            self.assertEqual(len({x["message_id"] for x in data}), 1)
            self.assertTrue(frames[-1].startswith("event: done"))
            self.assertEqual("".join(x.get("text", "") for x in data), "你好\n" + text)
            self.assertEqual(data[-1]["messages"], [{"text": "你好\n" + text, "object": None}])
        await asyncio.gather(run("甲"), run("乙"))
        self.assertFalse(streaming())

    async def test_disconnect_cancels_producer(self):
        stopped = asyncio.Event()

        async def wait(message):
            try:
                await publish("progress", stage="planning")
                await asyncio.Event().wait()
            finally:
                stopped.set()

        response = await stream_chat(ChatRequest(sender_id="a", text="问"), SimpleNamespace(process_message=wait))
        iterator = response.body_iterator
        await anext(iterator)
        await anext(iterator)
        await iterator.aclose()
        self.assertTrue(stopped.is_set())

    def test_failure_does_not_retry_or_leak(self):
        app = FastAPI()
        app.include_router(router)
        service = SimpleNamespace(process_message=AsyncMock(side_effect=RuntimeError("private detail")))
        app.dependency_overrides[get_dialogue_service] = lambda: service
        with TestClient(app) as client:
            self.assertEqual(client.post("/api/chat/stream", json={"sender_id": "a"}).status_code, 422)
            with self.assertLogs("ecommerce_assistant.api.routers.chat_router", "ERROR"):
                response = client.post("/api/chat/stream", json={"sender_id": "a", "text": "问"})
            self.assertIn("event: error", response.text)
            self.assertNotIn("private detail", response.text)
            self.assertNotIn("event: done", response.text)
            service.process_message.assert_awaited_once()
