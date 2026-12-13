# 1. 通过API接口将接收到的数据转换成领域模型UserMessage
from ecommerce_assistant.api.routers.chat_router import _build_user_message
from ecommerce_assistant.api.schemas import ChatRequest, ChatObject
from ecommerce_assistant.domain.messages import UserMessage


chat_request: ChatRequest = ChatRequest(
    sender_id="1",
    message_id="1",
    text="你好",
    object=ChatObject(
        type="image",
        id="11",
        title="22",
        attributes={
            "a": "aa"
        }
    )
)
user_message: UserMessage = _build_user_message(chat_request)
print(user_message)