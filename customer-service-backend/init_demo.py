"""Create the dialogue table in the configured demo database."""
import asyncio

from sqlalchemy.ext.asyncio import create_async_engine

from ecommerce_assistant.conf.config import settings
from ecommerce_assistant.models.dialogue_state import DialogueStateRecord


async def main():
    engine = create_async_engine(settings.database_url)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(DialogueStateRecord.metadata.create_all)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
