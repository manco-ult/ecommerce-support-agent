from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI

from ecommerce_assistant.conf.config import settings

llm: BaseChatModel = ChatOpenAI(
    model=settings.llm_model,
    base_url=settings.llm_base_url,
    api_key=settings.llm_api_key,
    temperature=0
)

if __name__ == '__main__':
    print(llm.invoke("你好").content)
