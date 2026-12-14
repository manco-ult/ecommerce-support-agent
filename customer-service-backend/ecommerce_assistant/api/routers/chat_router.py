import asyncio
import json
import logging
import uuid

from anyio import CancelScope
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import ValidationError

from ecommerce_assistant.streaming import _events, publish

from ecommerce_assistant.api.routers.dependencies import get_dialogue_service
from ecommerce_assistant.api.schemas import ChatRequest, ChatResponse, ChatBotMessage, ChatObject, HistoryResponse, HistoryMessage
from ecommerce_assistant.domain.messages import ProcessResult, UserMessage, MessageType, FocusedObject
from ecommerce_assistant.service.dialogue_service import DialogueService

router = APIRouter()


@router.post("/api/chat")
async def chat(
        chat_request: ChatRequest,
        dialogue_service: DialogueService = Depends(get_dialogue_service)
) -> ChatResponse:

    # 1. 通过API接口将接收到的数据转换成领域模型UserMessage
    user_message: UserMessage = _build_user_message(chat_request)
    # 2. 调用业务层处理: 传入领域模型UserMessage，获得领域模型ProcessResult
    process_result: ProcessResult = await dialogue_service.process_message(user_message)
    # 3. 通过API接口将领域模型ProcessResult转换成响应数据ChatResponse
    chat_response: ChatResponse = _build_chat_response(process_result)
    return chat_response


def _frame(event, data):
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/api/chat/stream", response_class=StreamingResponse,
             responses={200: {"content": {"text/event-stream": {}}}})
async def stream_chat(chat_request: ChatRequest, dialogue_service: DialogueService = Depends(get_dialogue_service)):
    has_text = bool((chat_request.text or "").strip())
    if not chat_request.sender_id.strip() or has_text == (chat_request.object is not None):
        raise HTTPException(422, "请提供用户标识，并选择发送文字或一张卡片。")
    try:
        message = _build_user_message(chat_request if has_text else chat_request.model_copy(update={"text": None}))
    except ValidationError:
        raise HTTPException(422, "请检查卡片信息。") from None

    async def events():
        queue = asyncio.Queue(maxsize=64)

        async def process():
            token = _events.set(queue)
            try:
                result = await dialogue_service.process_message(message)
                await publish("done", **_build_chat_response(result).model_dump(mode="json"))
            except Exception:
                logging.getLogger(__name__).exception("chat stream failed, id=%s", message.message_id)
                await publish("error", message="本轮处理失败，请刷新历史确认处理结果。")
            finally:
                _events.reset(token)

        yield _frame("start", {"message_id": message.message_id})
        task = asyncio.create_task(process())
        try:
            while True:
                try:
                    event, data = await asyncio.wait_for(queue.get(), timeout=10)
                except TimeoutError:
                    yield ": keep-alive\n\n"
                    continue
                yield _frame(event, {"message_id": message.message_id, **data})
                if event in ("done", "error"):
                    return
        finally:
            task.cancel()
            with CancelScope(shield=True):
                await asyncio.gather(task, return_exceptions=True)

    return StreamingResponse(events(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"})


def _build_user_message(chat_request: ChatRequest) -> UserMessage:
    """
    将请求数据模型转换为领域数据模型 供业务使用
    :param chat_request:
    :return:
    """
    return UserMessage(
        sender_id=chat_request.sender_id,
        message_id=str(uuid.uuid4()),
        type=MessageType.TEXT if chat_request.text else MessageType.OBJECT,
        text=chat_request.text,
        # 解构时目标对象必须是mapping（例如dict），使用model_dump()将对象转成字典
        object=FocusedObject(**chat_request.object.model_dump(mode="json")) if chat_request.object else None
    )


def _build_chat_response(process_result: ProcessResult) -> ChatResponse:

    return ChatResponse(

        sender_id=process_result.sender_id,
        message_id=process_result.message_id,

        messages=[
            ChatBotMessage(
                text=bot_msg.text,
                # 解构时目标对象必须是mapping（例如dict），使用model_dump()将对象转成字典
                object=ChatObject(**bot_msg.object.model_dump(mode="json")) if bot_msg.object else None
            )
            for bot_msg in process_result.messages
        ]
    )

@router.get("/api/chat/history")
# request: Request 当uvicorn启动时 Request 对象会被自动注入
async def get_history(
        sender_id: str,
        dialogue_service: DialogueService = Depends(get_dialogue_service)) -> HistoryResponse:

    chat_message_response: list[HistoryMessage] = await dialogue_service.load_chat_history(sender_id)
    return HistoryResponse(sender_id=sender_id, messages=chat_message_response)
