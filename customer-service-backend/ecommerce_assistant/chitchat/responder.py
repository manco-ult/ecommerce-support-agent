from ecommerce_assistant.streaming import reply_text
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

from ecommerce_assistant.domain.messages import UserMessage, BotMessage
from ecommerce_assistant.domain.state import Turn
from ecommerce_assistant.infrastructure.llm import llm
from ecommerce_assistant.prompts.history_builder import HistoryBuilder
from ecommerce_assistant.prompts.loader import load_prompt


class ChitChatResponder:
    async def respond(self, user_message: UserMessage, recent_turns: list[Turn]):

        # 1. 将用户消息转成字符串
        user_message = HistoryBuilder.render_user_message(user_message)
        # 2. 组装聊天历史记录
        history = HistoryBuilder.build(recent_turns)
        # 3. 加载提示词模板
        prompt_text = load_prompt("chitchat_respond")
        prompt = PromptTemplate.from_template(template=prompt_text, template_format="jinja2")

        chain = prompt | llm | StrOutputParser()
        response = await reply_text(chain, {
            "history": history,
            "user_message": user_message
        })

        return [BotMessage(text = response)]
