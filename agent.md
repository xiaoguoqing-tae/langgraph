# 小红书爆款内容 Agent 需求与设计

## 1. 项目目标

构建一个基于 LangGraph 和 `xpzouying/xiaohongshu-mcp` 的小红书内容创作 Agent。

用户点击开始后，系统自动获取目标赛道近期真实笔记，分析并展示多个不同的爆款类型。用户可以选择系统推荐类型，也可以输入自定义类型。确定类型后，系统搜索并展示该类型下的 8 篇真实爆款笔记。用户可多选参考笔记，系统提取其选题与表达结构，结合账号画像和原创素材，一次生成一篇符合小红书图文格式、可直接复制发布的完整内容。

系统的目标是借鉴爆款规律，而不是复制、拼接或改写原文。

## 2. 核心原则

1. `xiaohongshu-mcp` 负责获取真实小红书数据，大模型不得虚构搜索结果、链接或互动数据。
2. LangGraph 负责状态、节点、分支、重试和两个人工选择检查点。
3. 爆款评分、时间过滤、去重、数量限制和停止条件由确定性代码实现。
4. 大模型负责搜索词扩展、内容分类、类型命名、结构分析和原创写作。
5. 第一版只开放读取类 MCP 工具，不向模型开放发布、评论、回复等有副作用的工具。
6. 所有候选笔记必须保留来源链接，用户能够查看和验证。
7. 首次登录、登录失效或平台验证允许人工处理；验证恢复后工作流应从中断位置继续。

## 3. 用户流程

### 3.1 一次性账号设置

用户首次使用时配置：

- 账号名称和赛道
- 目标人群
- 账号人设与表达语气
- 常用内容形式
- 产品、服务或知识资料
- 禁止表达、敏感词和合规约束
- 默认趋势时间范围，建议 7 天，可选 14 天或 30 天

这些信息保存为 `AccountProfile`，后续运行自动读取，不要求用户重复填写。

### 3.2 点击开始并获取爆款类型

1. 检查 MCP 服务及小红书登录状态。
2. 根据账号赛道生成一组搜索词，包括核心词、用户痛点、场景词、需求词和热点变体。
3. 调用 MCP 搜索近期笔记，并获取候选笔记详情。
4. 按发布时间过滤，清洗、去重并计算爆款分。
5. 对候选笔记进行向量聚类和结构化分类。
6. 大模型为每个聚类生成清晰的爆款类型名称和说明。
7. 展示 4 至 8 个差异明显的近期爆款类型，同时提供自定义类型入口，暂停工作流等待用户确定一个类型。

每个类型至少展示：

- 类型名称
- 类型描述
- 核心受众需求
- 常见标题钩子
- 主要内容结构
- 趋势分
- 样本数量
- 最近周期增长情况
- 1 至 3 篇代表笔记

类型选择支持两种方式：

- 系统推荐：用户单选一个有真实趋势数据支撑的爆款类型。
- 自定义类型：用户输入类型名称，并可补充目标人群、内容形式、标题风格或自然语言描述。

自定义类型首先作为搜索意图处理，不得直接标记为“近期爆款”。系统应使用大模型将输入规范化为名称、描述、关键词、受众需求、标题钩子和结构特征，再通过 MCP 搜索结果验证。搜索完成后才能计算该类型的样本数量和爆款表现。

### 3.3 搜索所选类型的 8 篇爆款

1. 根据用户选择的推荐类型或规范化后的自定义类型，生成更精确的搜索词和同义表达。
2. 调用 MCP 获取至少 30 篇候选笔记；结果不足时扩展关键词并补充搜索。
3. 获取详情并按时间、类型匹配度、爆款分和多样性排序。
4. 返回最多 8 篇合格笔记，暂停工作流等待用户多选。

每篇候选笔记展示：

- 真实标题和封面
- 作者
- 发布时间
- 点赞、收藏、评论数据
- 爆款分
- 与所选类型的匹配原因
- 小红书原始链接

默认允许用户选择 1 至 4 篇。若不足 8 篇合格内容，应展示实际数量和原因，不得用低质量或无关内容凑数。

### 3.4 参考所选笔记进行原创创作

系统先分别提取每篇参考笔记的内容结构：

- 目标读者
- 用户痛点或需求
- 选题角度
- 标题钩子
- 开头方式
- 正文结构
- 情绪触发点
- 案例和证据形式
- 结尾互动方式
- 封面和配图特点

系统将用户勾选笔记的完整正文、标题和图片页序传入写作节点。第一篇勾选笔记作为主要仿写对象，重点迁移标题钩子、开头方式、段落节奏、章节顺序、情绪推进和互动方式；其他勾选笔记用于补充有效模式。生成内容必须更换为账号自己的选题和表达，不得逐句复制、拼接原文或沿用参考笔记中的独特经历、数据与无依据结论。

图文稿直接复用勾选笔记详情接口返回的原图，最多按勾选顺序编排 9 张。每张图片必须保留来源笔记 ID、原文链接、原图页码、新叠字和新配文，并写入 `publish_payload.images` 与 `publish_payload.image_pages`。审核节点必须提示用户确认图片使用权和必要的来源标注。

创作前生成一份 `ContentBrief`，将参考结构与账号画像、产品资料和原创素材结合。如果缺少事实依据，禁止模型编造个人体验、用户反馈、实验结果或产品功效。

最终输出：

- 5 个标题候选
- 3 个封面文案
- 1 篇完整正文
- 直接使用勾选笔记原图的逐页图文编排
- 话题标签
- 评论区互动引导
- 可直接复制发布的完整全文
- 包含标题、正文、话题、封面文案、原图 URL、来源信息和逐页图文编排的结构化 `publish_payload`
- 使用了哪些抽象创作策略
- 原创度、事实和合规检查结果

### 3.5 审核、编辑与复盘

生成完成后自动检查：

- 与参考笔记的连续重复短语和高风险相似表达
- 是否存在简单拼接、同义词替换或明显洗稿
- 标题与正文是否一致
- 是否编造数据、经历、评价或功效
- 是否符合账号人设和目标用户
- 是否包含平台敏感表达、极限词或其他合规风险
- 正文长度、段落、标签和小红书阅读体验是否合理

审核不通过时进入定向修改，最多自动修改两轮；两轮后仍不通过则向用户展示问题，不得无限循环。

第一版支持发布稿预览、手动编辑、完整全文复制、Markdown 导出和结构化发布数据导出，不自动发布。后续接入发布功能时直接使用 `publish_payload`，并必须增加独立的用户确认步骤。

发布后可录入或自动获取曝光、点赞、收藏和评论数据，用于更新账号级策略偏好，但不得修改历史运行结果。

## 4. 系统架构

```mermaid
flowchart LR
    UI["Vue 3 + Vite"] --> API["FastAPI"]
    API --> GRAPH["LangGraph 工作流"]
    GRAPH --> MCP["小红书 MCP 适配器"]
    MCP --> XHS["xiaohongshu-mcp"]
    GRAPH --> LLM["大模型"]
    GRAPH --> DB["PostgreSQL"]
    GRAPH --> VECTOR["pgvector"]
    WORKER["定时采集任务"] --> MCP
    WORKER --> DB
```

推荐技术栈：

- Python 3.11+
- LangGraph
- FastAPI
- Pydantic
- `langchain-mcp-adapters` 或等价 MCP 客户端
- PostgreSQL + pgvector
- Redis（第二阶段用于任务队列和缓存）
- Vue 3 + Vite
- Vue Router
- Pinia

### 4.1 前端交互

前端固定使用 Vue 3 + Vite，至少包含以下视图：

- 开始页：展示账号画像摘要、MCP 登录状态和开始按钮
- 爆款类型页：展示 4 至 8 个推荐类型，并允许用户单选或输入自定义类型后继续
- 爆款笔记页：展示最多 8 篇真实笔记，并允许用户多选 1 至 4 篇
- 内容编辑页：展示一篇完整小红书发布稿、标题候选、封面文案、正文、分镜、标签和审核结果，支持编辑、完整复制与结构化导出

前端通过 `run_id` 获取工作流状态。页面刷新后应从后端 checkpoint 恢复到最近节点，不能丢失用户已经完成的选择。生成和采集过程应显示明确状态；MVP 可采用轮询，后续可升级为 SSE。

## 5. MCP 工具边界

目标 MCP 项目：`xpzouying/xiaohongshu-mcp`。

启动时必须通过 MCP `list_tools` 获取实际工具定义，不应只依赖硬编码工具名。适配器应映射出以下只读领域能力：

```python
class XiaohongshuSource(Protocol):
    async def check_login(self) -> LoginStatus: ...

    async def search_notes(
        self,
        keyword: str,
        limit: int,
    ) -> list[RawNote]: ...

    async def get_note_detail(
        self,
        note_id: str,
        access_token: str | None = None,
    ) -> RawNoteDetail: ...
```

适配器负责：

- MCP 工具名与领域接口之间的映射
- 参数校验
- 超时、有限重试和错误分类
- MCP 返回结果的标准化
- 缺失字段处理
- 调用日志和 trace ID

模型不能直接调用发布、评论、回复、删除 Cookie 等工具。登录状态异常时由确定性节点暂停工作流并通知用户。

## 6. 核心数据模型

```python
class AccountProfile(TypedDict):
    account_id: str
    niche: str
    target_audience: str
    persona: str
    tone: list[str]
    knowledge: list[str]
    forbidden_claims: list[str]
    trend_window_days: int


class Note(TypedDict):
    note_id: str
    url: str
    title: str
    text: str
    cover_url: str | None
    image_text: str
    author_name: str
    published_at: str | None
    likes: int | None
    collects: int | None
    comments: int | None
    tags: list[str]
    fetched_at: str


class TrendType(TypedDict):
    type_id: str
    source: str  # discovered | custom
    name: str
    description: str
    keywords: list[str]
    hook_patterns: list[str]
    structure_patterns: list[str]
    trend_score: float
    sample_count: int
    representative_note_ids: list[str]


class AgentState(TypedDict):
    run_id: str
    account_profile: AccountProfile
    login_status: dict
    search_keywords: list[str]
    recent_notes: list[Note]
    trend_types: list[TrendType]
    custom_type_input: str | None
    selected_type: TrendType | None
    candidate_notes: list[Note]
    selected_note_ids: list[str]
    content_brief: dict
    draft: dict
    review_result: dict
    retry_count: int
    errors: list[dict]
```

## 7. LangGraph 节点

```text
load_account_profile
-> check_mcp_login
-> plan_discovery_queries
-> search_recent_notes
-> hydrate_note_details
-> normalize_and_dedupe
-> score_notes
-> cluster_trend_types
-> describe_trend_types
-> interrupt_select_type
-> resolve_selected_type
-> plan_type_queries
-> search_type_notes
-> rank_diverse_candidates
-> interrupt_select_notes
-> extract_content_patterns
-> build_content_brief
-> generate_content
-> review_originality_and_compliance
-> revise_if_needed
-> finalize
```

必须存在两个 LangGraph `interrupt`：

1. 展示爆款类型后，等待用户选择推荐类型或提交自定义类型。
2. 展示最多 8 篇爆款笔记后，等待用户多选参考笔记。

所有节点输入和输出使用结构化模型。模型返回内容必须通过 Pydantic 校验，失败时最多重试一次格式修复。

## 8. 爆款识别与多样性

不能仅按点赞数排序。爆款分应优先使用同赛道、相近发布时间和相近账号量级中的相对表现。

第一版可采用：

```text
viral_score =
    0.30 * 点赞表现分位
  + 0.30 * 收藏表现分位
  + 0.20 * 评论表现分位
  + 0.20 * 发布时间修正后的热度
```

有多次指标快照时，将“发布时间修正后的热度”升级为增长速度分。缺失粉丝量时，不计算虚假的互动率，改用同时间窗口、同关键词样本内的稳健分位。

爆款类型的差异至少从以下维度分析：

- 选题角度：教程、避坑、反常识、测评、对比、案例、清单、情绪共鸣
- 用户意图：学习、决策、避险、获得认同、寻找灵感
- 标题钩子：结果前置、损失提醒、数字承诺、身份代入、冲突反差
- 正文结构：问题-原因-方案、经历-转折-结论、清单、步骤、对比
- 内容形式：图文、口播、Vlog、截图说明、前后对比

先对文本向量聚类，再用结构标签校正类型。每个聚类选择高分代表笔记，大模型只负责命名和总结聚类。

第二阶段返回 8 篇笔记时使用多样性重排：

```text
final_rank = 0.70 * viral_score + 0.30 * diversity_score
```

避免 8 篇内容只是同一标题或同一观点的轻微变体。

## 9. 数据获取与缓存

为了减少用户点击后的等待时间和 MCP 访问压力，系统应在后台定时采集账号赛道相关内容：

- 默认每 6 小时更新一次
- 保留每次互动数据快照，用于计算增长速度
- 笔记详情按 `note_id` 缓存
- 搜索结果按关键词和时间窗口缓存
- 用户点击开始时优先读取新鲜缓存，再进行有限实时补充

缓存必须记录 `fetched_at`。超过配置的新鲜度阈值时，不得将旧数据描述为“近期趋势”。

## 10. 失败处理

- MCP 不可用：记录错误并允许重试，不调用模型伪造结果。
- 登录失效：暂停当前运行，提示用户恢复登录后继续。
- 搜索无结果：扩展关键词一次；仍无结果则返回明确的空状态。
- 合格类型不足：展示实际数量，不重复填充相同类型。
- 合格笔记不足 8 篇：展示实际数量和原因。
- 详情获取部分失败：保留成功结果，对失败项目有限重试。
- 笔记失效或删除：从候选集合中自动补位。
- 模型结构化输出失败：修复一次，仍失败则终止该节点并记录原始响应摘要。
- 审核不通过：最多修改两轮，超过上限交给用户处理。
- 用户离开页面：LangGraph checkpoint 保存状态，可恢复到最近的选择节点。

## 11. 可观测性与安全

每次运行必须记录：

- `run_id` 和用户账号 ID
- 节点开始、结束、耗时与状态
- MCP 工具名称、参数摘要、耗时和错误类型
- 模型名称、prompt 版本、token 用量和结构化输出状态
- 候选数量在清洗、过滤、评分各阶段的变化
- 用户选择的类型和参考笔记 ID
- 审核问题和修改次数

不得将小红书登录凭证、Cookie、访问令牌或其他秘密发送给大模型或写入普通日志。

应限制：

- 单次运行最大搜索词数量
- 单关键词最大候选数量
- 详情获取并发数
- MCP 重试次数
- 模型调用次数和 token 预算
- 工作流最大修改轮数

## 12. 推荐项目结构

```text
backend/
  src/
    api/
      app.py
      routes.py
    agent/
      graph.py
      state.py
      nodes.py
      routing.py
    mcp/
      client.py
      xiaohongshu_adapter.py
      schemas.py
    analysis/
      viral_score.py
      clustering.py
      diversity.py
      originality.py
    prompts/
      query_planner.md
      trend_namer.md
      pattern_extractor.md
      content_writer.md
      reviewer.md
    storage/
      notes.py
      runs.py
      checkpoints.py
    workers/
      trend_collector.py
    observability/
      tracing.py
  tests/
    test_mcp_adapter.py
    test_viral_score.py
    test_diversity.py
    test_graph_routes.py
    test_agent_contracts.py
  evals/
    cases.yaml
    run_evals.py
frontend/
  index.html
  package.json
  vite.config.js
  src/
    main.js
    App.vue
    router/
      index.js
    stores/
      workflow.js
    services/
      api.js
    views/
      StartView.vue
      TrendTypesView.vue
      NoteSelectionView.vue
      ContentEditorView.vue
    components/
```

## 13. MVP 范围

第一版包含：

- 单个小红书登录会话
- 单个账号画像
- 7 天和 14 天趋势窗口
- 自动搜索、详情获取、缓存和去重
- 4 至 8 个爆款类型
- 用户单选推荐类型或输入自定义类型
- 最多 8 篇真实爆款候选
- 用户多选 1 至 4 篇
- 标题、封面文案、完整正文、分镜、标签、互动语和结构化发布包生成
- 两个人工选择检查点
- 原创、事实和合规审核
- LangGraph checkpoint 和失败恢复
- Vue 3 + Vite 前端
- 开始、类型选择、笔记多选、内容编辑四个核心视图
- 发布稿预览、编辑、完整复制、Markdown 和发布 JSON 导出

第一版不包含：

- 自动发布
- 自动评论或回复
- 多账号矩阵管理
- 绕过验证码或平台风控
- 无限制抓取或长期保存无关内容
- 多 Agent 辩论

## 14. MVP 验收标准

1. 登录有效时，用户点击开始能够获得基于真实笔记的爆款类型列表。
2. 每个推荐爆款类型都有样本依据、趋势分和可访问的代表笔记链接。
3. 用户选择推荐类型或提交自定义类型后，系统返回最多 8 篇真实、近期且匹配该类型的笔记。
4. 8 篇候选中不存在明显重复笔记，重复 URL 数量为 0。
5. 用户选择 1 至 4 篇后，系统能够完成结构拆解和原创内容生成。
6. 最终内容不得包含参考笔记的大段连续重复表达。
7. MCP、登录或模型失败时，不生成虚假数据，并能给出可恢复状态。
8. 两个用户选择点均可暂停、刷新页面并恢复。
9. 每次运行具备完整 trace，可定位 MCP、模型或业务节点错误。
10. 至少准备 5 个固定赛道案例用于回归评估。
11. 生成结果包含一篇可直接复制的小红书格式全文，以及可供后续发布工具直接消费的 `publish_payload`。

## 15. 最小评估集

初期至少覆盖以下场景：

1. 正常赛道：近期样本充足，能够返回多个不同类型。
2. 小众赛道：不足 8 篇时正确返回实际数量。
3. 高重复搜索结果：去重和多样性重排有效。
4. 登录失效：工作流暂停且不丢失状态。
5. 部分笔记详情失败：成功结果仍可继续使用。
6. 多篇参考内容冲突：生成结果仍保持单一清晰主题。
7. 参考文章包含夸大功效：审核节点能够识别并删除风险表达。
8. 缺少原创事实材料：系统不编造使用经历或效果数据。
9. 自定义类型：系统能够规范化自然语言输入，并用真实搜索结果验证；无匹配结果时返回空状态而不是虚构笔记。

## 16. 实施顺序

1. 接通 `xiaohongshu-mcp`，完成登录检查、搜索和详情获取适配器。
2. 定义数据模型、缓存和 MCP 契约测试。
3. 实现爆款评分、去重和多样性排序。
4. 建立 LangGraph 主流程和两个 interrupt。
5. 实现爆款类型分析与用户选择页面。
6. 实现 8 篇候选展示和多选页面。
7. 实现结构拆解、原创生成和审核循环。
8. 加入 checkpoint、追踪、预算和失败恢复。
9. 建立最小评估集并完成 MVP 验收。
