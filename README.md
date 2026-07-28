# 小红书爆款内容 Agent

基于 Vue 3、FastAPI、LangGraph 和
[`xpzouying/xiaohongshu-mcp`](https://github.com/xpzouying/xiaohongshu-mcp)
构建的小红书图文创作工作台。

系统会从真实小红书内容中分析近期爆款类型，允许用户选择推荐类型或输入自定义类型，随后搜索对应参考笔记，并结合账号画像生成、审核和发布一篇完整图文内容。

## 界面预览

### 发布中

发布前核对当前账号、标题、正文和图片，确认后展示真实发布进度。

![小红书发布确认与发布中状态](./docs/images/xiaohongshu-publishing.png)

### 发布完成

发布成功后记录账号、图片数量和发布时间，并阻止同一任务重复提交。

![小红书图文发布成功状态](./docs/images/xiaohongshu-published.png)

## 功能

- 读取真实小红书推荐流、搜索结果和笔记详情
- 归纳近期爆款类型，同时支持自定义类型搜索
- 展示并多选最多 8 篇参考笔记
- 参考所选笔记的结构、表达节奏和图片生成新内容
- 生成标题、正文、话题、图文顺序和发布数据
- 提供原创度、账号匹配、事实与合规风险审核
- 根据单条或全部审核建议优化文案
- 预览原图，复制发布稿，导出 Markdown 或 JSON
- 二次确认后通过 MCP 发布到小红书

## 技术栈

| 模块 | 技术 |
| --- | --- |
| 前端 | Vue 3、Vite、Pinia、Vue Router、Lucide |
| 后端 | FastAPI、Pydantic、HTTPX |
| 工作流 | LangGraph |
| 内容数据与发布 | xiaohongshu-mcp |
| 内容模型 | OpenAI 兼容接口 |

## 运行要求

- Python 3.11 或更高版本
- Node.js 20 或更高版本
- Docker Desktop 或 Docker Engine + Compose
- 一个可用的 OpenAI 兼容模型 API
- 可正常登录的小红书账号

## 快速开始

### 1. 获取项目

```bash
git clone <your-repository-url>
cd langgraph
```

### 2. 启动 xiaohongshu-mcp

```bash
cd integrations/xiaohongshu-mcp
docker compose up -d
cd ../..
```

MCP 默认地址为 `http://127.0.0.1:18060/mcp`。登录 Cookie 保存在已忽略的 `integrations/xiaohongshu-mcp/data/` 目录，发布图片会暂存到已忽略的 `integrations/xiaohongshu-mcp/images/` 目录。

检查容器状态：

```bash
docker compose -f integrations/xiaohongshu-mcp/docker-compose.yml ps
```

### 3. 配置后端

创建虚拟环境并安装依赖。

Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env
```

macOS / Linux：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
```

编辑 `backend/.env`：

```dotenv
XHS_SOURCE_MODE=mcp
XHS_MCP_URL=http://127.0.0.1:18060/mcp

LLM_MODE=api
LLM_BASE_URL=https://your-openai-compatible-endpoint/v1
LLM_MODEL=your-model-name
LLM_API_KEY=your-api-key
```

`backend/.env` 已被 Git 忽略，请勿提交 API Key、Cookie 或其他登录凭证。

### 4. 启动后端

```bash
cd backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

健康检查：[http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)

### 5. 启动前端

打开新的终端：

```bash
cd frontend
npm install
npm run dev
```

访问：[http://127.0.0.1:5173](http://127.0.0.1:5173)

如需使用其他端口：

Windows PowerShell：

```powershell
$env:VITE_DEV_PORT="5174"
$env:VITE_API_TARGET="http://127.0.0.1:8001"
npm run dev
```

macOS / Linux：

```bash
VITE_DEV_PORT=5174 VITE_API_TARGET=http://127.0.0.1:8001 npm run dev
```

## 使用流程

1. 在右侧运行配置中确认 MCP 与模型均显示为已连接。
2. MCP 未登录时获取二维码，并使用小红书 App 扫码登录。
3. 填写账号名称、内容赛道、目标人群、人设、语气和内容约束。
4. 点击“开始分析”，等待系统返回近期爆款类型。
5. 选择推荐类型，或切换到“自定义类型”输入自己的搜索方向。
6. 从真实搜索结果中选择 1 至 4 篇参考笔记。
7. 生成内容后选择标题、封面文案，检查正文和图片顺序。
8. 进入审核页，根据审核建议优化文案。
9. 复制或导出草稿，或者点击“发布到小红书”。
10. 在确认窗口核对账号、标题、正文和图片，点击“确认发布”。

发布失败时确认窗口会保留错误信息，可在修复连接或内容问题后重试。成功发布的同一个 Run 不会被重复提交。

## 发布说明

发布接口为：

```text
POST /api/runs/{run_id}/publish
```

后端仅接受带有 `confirmed: true` 的请求。发布前会再次检查 Run 状态、MCP 登录、标题、正文和图片，并将远程图片下载到 MCP 容器挂载目录，再调用 `publish_content`。

当前实现会直接使用所选参考笔记的图片。使用前请确认图片版权、作者授权和平台规则；审核结果中的图片版权提示不会自动替代人工确认。

## 测试与构建

运行后端测试：

```bash
cd backend
python -m pytest -q
```

构建前端：

```bash
cd frontend
npm run build
```

自动化测试使用 MCP 替身，不会向小红书发布真实内容。

## 常见问题

### MCP 显示未连接

确认 Docker 已启动，并检查容器：

```bash
docker compose -f integrations/xiaohongshu-mcp/docker-compose.yml ps
docker compose -f integrations/xiaohongshu-mcp/docker-compose.yml logs --tail 100
```

### MCP 已连接但未登录

在页面右侧获取登录二维码，扫码后点击“重新检测”。登录失效时重新扫码即可。

### 模型请求返回 401、403 或 502

检查 `LLM_API_KEY`、`LLM_BASE_URL` 和 `LLM_MODEL` 是否属于同一个 OpenAI 兼容服务，并在修改 `.env` 后重启后端。

### 前端无法访问后端

默认前端代理到 `http://127.0.0.1:8000`。如果后端使用其他端口，需要在启动前设置 `VITE_API_TARGET`。

### 发布失败

确认以下项目：

- 小红书 MCP 仍处于登录状态
- 标题不超过 20 个字符
- 正文和至少一张图片不为空
- `integrations/xiaohongshu-mcp/images/` 可写
- Docker Compose 中仍保留 `./images:/app/images` 挂载

### 后端重启后找不到当前任务

当前 LangGraph checkpoint 使用内存存储。后端重启会清除未持久化的 Run，需要重新开始创作流程。生产部署应替换为 SQLite、PostgreSQL 等持久化 checkpointer。

## 项目结构

```text
.
├── backend/                     # FastAPI、LangGraph、MCP 与模型适配
├── frontend/                    # Vue 3 创作工作台
├── integrations/
│   └── xiaohongshu-mcp/         # MCP Docker Compose 与挂载目录
├── agent.md                     # Agent 产品需求与工作流设计
├── design.md                    # 前端设计规范
└── design-qa.md                 # 设计验收记录
```

## 相关文档

- [Agent 需求与设计](./agent.md)
- [前端设计规范](./design.md)
- [设计验收记录](./design-qa.md)
- [xiaohongshu-mcp 集成说明](./integrations/xiaohongshu-mcp/README.md)

## 安全提醒

- 不要提交 `backend/.env`、MCP Cookie、下载图片或发布数据。
- 不要让模型绕过发布确认直接调用有副作用的工具。
- 发布前人工检查事实、隐私、广告法、图片版权和平台规范。
- 高频搜索或发布可能触发平台风控，请控制调用频率并遵守小红书规则。
