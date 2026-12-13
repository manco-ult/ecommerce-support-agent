import asyncio
from collections import deque

import httpx
from pydantic import ValidationError

from ecommerce_assistant.conf.config import settings
from ecommerce_assistant.domain.messages import BotMessage
from ecommerce_assistant.domain.state import DialogueState
from ecommerce_assistant.infrastructure import http_client
from ecommerce_assistant.knowledge.contracts import KnowledgeAnswer, KnowledgeRequest
from ecommerce_assistant.knowledge.intents import KnowledgeIntent


class KnowledgeClient:
    async def query(self, request: KnowledgeRequest) -> KnowledgeAnswer:
        url = settings.knowledge_api_base_url.rstrip("/") + "/v1/knowledge/query"
        async with asyncio.timeout(settings.knowledge_timeout):
            response = await http_client.http_client.post(
                url, json=request.model_dump(),
                headers={"Authorization": f"Bearer {settings.knowledge_service_token}"},
                timeout=settings.knowledge_timeout,
            )
        response.raise_for_status()
        answer = KnowledgeAnswer.model_validate_json(response.content)
        if answer.message_id != request.message_id:
            raise ValueError("知识响应关联号不匹配")
        return answer


class KnowledgeHandler:
    def __init__(self, knowledge_intents: dict[str, KnowledgeIntent], client: KnowledgeClient):
        self.knowledge_intents = knowledge_intents
        self.client = client

    async def handle(self, intents: list[str], state: DialogueState) -> list[BotMessage]:
        session = state.current_session()
        message = state.pending_turn.user_message
        history = deque(maxlen=12)
        for turn in session.turns[-12:]:
            for role, entry in [("user", turn.user_message), *(("bot", b) for b in turn.bot_messages)]:
                content = (entry.text or "").strip()
                if not content and entry.object:
                    content = f"{entry.object.type} · {entry.object.title}"
                if content:
                    history.append({"role": role, "text": content[:2048]})
        focus = state.focused_object
        try:
            request = KnowledgeRequest(
                message_id=message.message_id, session_id=session.session_id, sender_id=state.sender_id,
                query=message.text, intents=list(dict.fromkeys(intents)),
                focused_object={"id": focus.id, "type": focus.type, "title": focus.title.strip()[:256] or None}
                if focus else None, recent_messages=list(history),
            )
        except ValidationError:
            return [BotMessage(text="问题或业务对象不符合查询要求，请缩短问题或重新选择卡片。")]
        try:
            answer = await self.client.query(request)
            return [BotMessage(text=answer.answer)]
        except (TimeoutError, httpx.HTTPError, ValueError):
            return [BotMessage(text="知识服务暂时无法完成查询，请稍后再试。")]
