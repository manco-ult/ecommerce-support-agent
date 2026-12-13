# 客服 Agent 后端

运行前端、Agent、中台和演示数据库的完整步骤见 [仓库根目录 README](../README.md)。本服务监听 `18082`，聊天和历史接口经 Vite 代理。模型与数据库连接从当前目录的 `.env` 加载。

`init_demo.py` 建立会话状态表。程序入口为 `ecommerce_assistant.api.app:app`。业务任务定义在 `flow_config/`，会话、意图路由和任务执行代码在 `ecommerce_assistant/`。
