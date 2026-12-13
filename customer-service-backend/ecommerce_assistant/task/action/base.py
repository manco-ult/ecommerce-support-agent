from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel

from ecommerce_assistant.domain.messages import BotMessage
from ecommerce_assistant.domain.state import DialogueState


class ActionResult(BaseModel):
    """action的返回值"""
    messages: list[BotMessage] = []
    slot_updates: dict[str, Any] = {}

class Action(ABC):
    """action的抽象基类"""

    name: str # action的名字

    @abstractmethod
    async def run(self, state: DialogueState, action_kwargs: dict[str,Any]) -> ActionResult:
        pass
