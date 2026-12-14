# 电商多轮对话客服 Agent

基于 FastAPI、MySQL 和 Vue 的本地演示。对话引擎从文字和商品、订单卡片生成结构化计划，经校验后分派到任务办理、知识问答或闲聊。业务流程通过 YAML 定义。发生任务切换时，当前步骤和已填字段随任务入栈，之后可以恢复最近任务或指定流程。

- `customer-service-frontend/` 是交互页面。
- `customer-service-backend/` 保存会话状态，执行对话计划并调用知识查询 API。
- `ecommerce-service-backend/` 提供演示商品、订单、物流和售后接口。
- 知识查询服务在配套仓库 `ecommerce-knowledge-rag`。参见 [RAG 启动说明](https://github.com/manco-ult/ecommerce-knowledge-rag#本地启动)。

## 客服界面

![电商客服首页，左侧为对话和快捷入口，右侧为可发送的空气炸锅商品卡片](docs/images/agent.png)

在右侧选择商品并发送卡片，再问“这个怎么清洗？”。客服会结合当前商品和会话记录查询手册。图中使用本地演示数据，账号和商品列表可能与下方初始化脚本不同。

前端通过 `POST /api/chat/stream` 接收 SSE 事件。闲聊会逐段显示回复，业务办理和知识查询会显示当前阶段。会话保存完成后，页面用 `done` 中的完整消息替换临时内容。需要一次性获取 JSON 的客户端仍可使用 `POST /api/chat`。

## 本地启动

准备 Docker Compose、uv、Python 3.12、Node.js（满足前端 `package.json` 中 Vite 版本要求，建议 Node.js 22.12+）和一个 OpenAI 兼容模型的 API 凭据。以下命令使用 PowerShell。

先在仓库根目录启动专用演示 MySQL，宿主机端口为 `13306`。

```powershell
docker compose up -d --wait
```

已有本地 MySQL 时，可以在该实例运行 [建库 SQL](demo/init.sql)，再将两个后端配置中的数据库连接改为本机实例。用于首次演示时请选用空的演示库。

电商中台终端，从仓库根目录执行。

```powershell
cd ecommerce-service-backend
Copy-Item .env.example .env
uv sync --locked --python 3.12
uv run --no-sync python init_demo.py
uv run --no-sync uvicorn app.app:app --host 127.0.0.1 --port 18081
```

客服 Agent 终端，从仓库根目录执行。复制配置后，在 `.env` 填写 `LLM_BASE_URL`、`LLM_MODEL` 和 `LLM_API_KEY`，再执行安装及启动命令。需要文档问答时，把 `KNOWLEDGE_SERVICE_TOKEN` 设为与知识服务相同的值。中台的 `COMMERCE_SERVICE_TOKEN` 对应知识服务同名配置。

```powershell
cd customer-service-backend
Copy-Item .env.example .env
# 编辑 .env 后继续
uv sync --locked --python 3.12
uv run --no-sync python init_demo.py
uv run --no-sync uvicorn ecommerce_assistant.api.app:app --host 127.0.0.1 --port 18082
```

前端终端，从仓库根目录执行。

```powershell
cd customer-service-frontend
npm ci
npm run dev -- --strictPort
```

打开 [客服页面](http://127.0.0.1:5173/)。前端将 `/api` 代理到 Agent，将 `/commerce` 代理到中台。可以先检查 [演示用户订单](http://127.0.0.1:18081/users/u1001/orders) 和 [会话历史](http://127.0.0.1:5173/api/chat/history?sender_id=u1001)。

## 演示

1. 使用页面默认用户 `u1001`。演示订单号是 `DEMO-ORDER-001`。
2. 输入“我想申请退款”，在流程等待补充信息时插入“我先查一下物流”，按页面提示选择订单或补充订单号。
3. 说“继续刚才的退款”，观察挂起任务继续收集原来等待的信息。刷新页面可查看已保存的聊天记录。模型输出会影响具体分支，可结合 [任务状态逻辑](customer-service-backend/ecommerce_assistant/domain/state.py) 查看。
4. 启动配套 RAG 服务后，发送空气炸锅商品卡片，再问“说明书里炸篮怎么清洗？”。

初始化脚本会建立表并补入模拟订单。中台的售后接口会修改演示数据库记录。项目使用本地演示身份，公开部署前需要补齐用户认证和订单归属校验。

结束时在各终端按 Ctrl+C，从仓库根目录执行 `docker compose stop`。MySQL 的演示数据会保留。
