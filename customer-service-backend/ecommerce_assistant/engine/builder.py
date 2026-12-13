# ecommerce_assistant/engine/builder.py

from pathlib import Path

from ecommerce_assistant.chitchat.handler import ChitChatHandler
from ecommerce_assistant.chitchat.responder import ChitChatResponder
from ecommerce_assistant.clarify.responder import ClarifyResponder
from ecommerce_assistant.engine.dialogue_engine import DialogueEngine
from ecommerce_assistant.knowledge.handler import KnowledgeClient, KnowledgeHandler
from ecommerce_assistant.knowledge.intents import KNOWLEDGE_INTENTS
from ecommerce_assistant.plan.turn_planner import TurnPlanner
from ecommerce_assistant.plan.turn_validator import TurnPlanValidator
from ecommerce_assistant.task.action.builder import build_action_runner
from ecommerce_assistant.task.command.processor import CommandProcessor
from ecommerce_assistant.task.flow.executor import FlowExecutor
from ecommerce_assistant.task.flow.loader import FlowLoader
from ecommerce_assistant.task.handler import TaskHandler


def build_dialogue_engine():
    base_path = Path(__file__).parents[2]
    user_flow_path = base_path / "flow_config" / "user_flows.yml"
    system_flow_path = base_path / "flow_config" / "system_flows.yml"
    loader = FlowLoader()
    flows_list = loader.load_many([user_flow_path, system_flow_path])

    return DialogueEngine(

        turn_planner=TurnPlanner(),
        task_handler=TaskHandler(
            flows=flows_list,
            command_processor=CommandProcessor(),
            action_runner=build_action_runner(),
            flow_executor=FlowExecutor()),

        knowledge_handler=KnowledgeHandler(KNOWLEDGE_INTENTS, KnowledgeClient()),
        chitchat_handler=ChitChatHandler(ChitChatResponder()),
        clarify_responder=ClarifyResponder(),
        turn_plan_validator=TurnPlanValidator(),
    )
