from typing import Any

from ecommerce_assistant.domain.state import DialogueState
from ecommerce_assistant.task.action.base import Action, ActionResult


class A(Action):

    name = "action_a"

    async def run(self, state: DialogueState, action_kwargs: dict[str, Any]) -> ActionResult:

       pass
