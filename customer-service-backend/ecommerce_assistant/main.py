import uvicorn

from ecommerce_assistant.conf.config import settings

if __name__ == '__main__':
    uvicorn.run(
        app="ecommerce_assistant.api.app:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=True
    )
