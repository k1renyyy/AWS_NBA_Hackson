# Realization｜模块实现参照

本文件把 [ProjectGuide](ProjectGuide.md) 的功能落到服务、函数和交付边界。**现有**指 `AgentLoop/` 已有入口，不代表真实适配器已完成；**待建**是建议的函数名与实现位置，比赛开发时可按接口契约调整。产品规则以三份 [PRD](LocalTest/同步指南/codex-project-context/product/prd.md) 为准。

## 核心模块

| 模块 | 职责 | 主要交接物 |
| --- | --- | --- |
| 1. 团队后台 | 材料、任务、人工关卡、反馈、版本、发布操作 | API 请求和审核决定 |
| 2. 观众网页 | 播放已发布的完整版本 | 公开版本数据 |
| 3. API 与持久化 | 输入校验、异步派发、状态、版本、发布指针 | `Work`、`Task`、`Version`、S3 键 |
| 4. Agent Loop | 理解、数据核查、内容计划、自检和阶段控制 | `Direction`、`DataAssessment`、`ContentPlan`、`QualityReport` |
| 5. 媒体制作 | 配音、字幕、图示、视频及时间映射 | `RenderArtifacts` |
| 6. 云部署与分发 | AWS 资源、权限、网页和成片访问 | CDK 栈、CloudFront URL |

### 1. 团队后台

**功能**：上传并选择视频和数据；查看真实阶段；确认或纠正方向、处理缺数据；审核候选、逐条保存反馈、查看历史版本并发布。

**实现设计**

- 建议用 TypeScript + React 实现表单和阶段视图，`fetch` 调用后台 API；文件先取限时 S3 PUT URL，再由浏览器直传。上传成功后须调用**待建** `inspect_material(key)` 做基础读取检查；只有选中材料均可读才开放启动。新文件默认选中，普通上传不改运行中任务。
- **待建前端函数** `loadWork()`、`selectData()`、`startTask(requestId)` 对接 [web_api.py](AgentLoop/web_api.py) 的 `/works`、`/data-selection`、`/tasks`；`pollTask()` 查询 `/tasks/{id}`，展示阶段、等待原因和错误，不估算百分比。人工动作分别调用 `confirmDirection()`、`redoDirection()`、`recheckData()`、`approveScopeReduction()`；补数据上传本身不触发继续。
- `saveFeedback()`、`updateFeedback()`、`deleteFeedback()` 对接版本反馈接口；播放器记录**成片**时间、版本 ID、深入 ID 和归一化框坐标，后台用 `mapping_json_key` 回溯原片。`listVersions()` 与 `reviewVersion()` 需补版本列表/反馈处理结果接口；现有代码只有单版读取。发布按钮调用 `publishVersion()`，成功后再打开真实 URL 检查。
- 页面不提供直接编辑成片、手工重排深入、任意暂停任务。新任务与同输入重试在操作和提示上明确区分。

依据：[后台 PRD REQ-BPE-001/002/007/009/022/010](LocalTest/同步指南/codex-project-context/product/prd-admin.md)。

### 2. 观众网页

**功能**：固定 URL 只展示一个已发布完整版本；主视频可独立讲清回合，深入按需展开。

**实现设计**

- **待建前端函数** `loadPublishedWork()` 调 [web_api.py](AgentLoop/web_api.py) 的 `GET /public/current`；页面以同一响应渲染标题、简介、主视频、字幕和有效深入。无深入时不渲染该区域；未发布时显示空状态。**待补**图文深入的公开字段，当前 `_public_version()` 主要提供媒体键。
- `playExclusive(videoId)` 暂停其他 `<video>`；`toggleDeepDive(id)` 展开时暂停主视频、收起时暂停本项，保留本次页面内进度；`scrollToMain()` 只滚动。视频手动播放、默认字幕、可控进度/音量/全屏，不自动续播或循环。
- 响应式单列手机布局；字幕、图表范围和“假设推演”标识必须在视频或图文中可读。主线图示已进成片，网页无需按播放进度同步数据卡。

依据：[前台 PRD REQ-BPE-012—014](LocalTest/同步指南/codex-project-context/product/prd-audience.md)。

### 3. API、材料与持久化

**功能**：让大文件留在 S3；让任务、人工选择和发布版本在刷新及进程退出后仍可恢复。

**实现设计**

| 功能 | 函数与位置 | 实现要点 |
| --- | --- | --- |
| API 入口 | 现有 `lambda_handler()`、`handle_request()`，[web_api.py](AgentLoop/web_api.py) | API Gateway → Lambda；上线前接入真实依赖、后台访问边界、字段校验与异常日志。当前接口尚未派发后续阶段。 |
| 文件上传与检查 | 现有 `S3UploadSigner.create_upload()`，[aws_io.py](AgentLoop/aws_io.py)；待建 `inspect_material(key)` | `boto3` 生成短期限时 PUT URL；配置 S3 CORS，上传后 `HeadObject`/读取实际文件，视频用 `ffprobe`，数据按真实格式解析。文件类型与大小限制待正式样本确定。 |
| 作品、任务、反馈、版本 | 现有 `AgentLoop.create_work/select_data/start_task/save_feedback/publish()`，[loop.py](AgentLoop/loop.py)；待实现 `DynamoRepository`，[persistence.py](AgentLoop/persistence.py) | `boto3` DynamoDB 条件写/事务保证同作品单任务、请求幂等、阶段修订号防旧回调覆盖；版本追加保存，反馈逐条保存且本轮集合冻结。 |
| 阶段证据 | 现有 `S3JsonArtifacts.write_json/read_json()`，[aws_io.py](AgentLoop/aws_io.py) | S3 存方向、计算、计划、自检 JSON 和媒体；DynamoDB 只存元数据与键。失败保留原因和已完成阶段产物。 |
| 异步继续 | 待建 `enqueue_advance(task_id)`、`dispatch_advance(task_id)` | 建议 SQS + Lambda 派发一步 AgentCore `invoke_agent_runtime()`；返回可运行阶段时再入队，人工等待时停止。消费者按 task ID/阶段版本做幂等，配置可见性超时与失败队列；渲染完成回调后才进入自检。服务选型和时限仍需联验。 |

现有共享对象定义在 [contracts.py](AgentLoop/contracts.py)，接口签名在 [ports.py](AgentLoop/ports.py)。`InMemoryRepository` 只供本地验证，正式状态必须落持久库。SQS/Lambda 设计依据：[AWS 队列事件源说明](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html)。

### 4. Agent Loop

**功能**：程序控制阶段与人工关卡；模型提出观察和文案，计算与证据校验由代码执行。已有状态骨架，真实分析适配器尚未完成。

| 阶段 | 对应函数 | 具体实现 |
| --- | --- | --- |
| 视频理解 | 现有 `AgentLoop.advance()` → `BedrockVisionAnalyzer.understand()`，[loop.py](AgentLoop/loop.py)、[pipeline_adapters.py](AgentLoop/pipeline_adapters.py) | 从 S3 取视频，`ffprobe` 查时长，`extract_frame()` 按原片时间抽帧；`BedrockJsonClient.converse_json()` 调 `qwen.qwen3-vl-235b-a22b` 取得 JSON 观察，再由 `global.anthropic.claude-sonnet-4-6` 整理过程、角色、疑点和待解释问题。待建 `validate_direction_json()` 校验时间与字段，身份不明用角色称呼；每次重理解增加 revision 并再次等待人工确认。当前 `understand()` 是占位。 |
| 数据充分性与计算 | `FileDataCalculator.assess()`，[pipeline_adapters.py](AgentLoop/pipeline_adapters.py) | 待建 `parse_data_file()`、`validate_data_scope()`、`compute_metric()`；按实际格式用 Python `csv`/`json`，若有 XLSX 再用 `openpyxl`。先核字段、单位、样本、球员身份和视频对应，再由确定性函数计算比例、差值等，保存公式、输入行、结果与来源。证据不足返回 `DataGap`；不自动抓取官网数据、不猜数。当前为占位。 |
| 内容与反馈 | `BedrockContentMaker.create()/revise()`，[pipeline_adapters.py](AgentLoop/pipeline_adapters.py) | Claude 只接收已确认方向和可追溯事实，输出结构化 `ContentPlan`：标题、简介、主线、深入、证据 ID 和原片片段。待建 `validate_content_plan()` 核数字、因果、身份及假设标识，`resolve_feedback_to_source()` 核反馈影响；事实或方向变化回理解，纯表达变化复用仍有效内容。当前为占位。 |
| 自检 | `SixDimensionChecker.check()` 与 `AgentLoop.advance()`，[pipeline_adapters.py](AgentLoop/pipeline_adapters.py)、[loop.py](AgentLoop/loop.py) | 检解释、依据、呈现、连贯、深入价值和媒体技术；`ffprobe` 核媒体文件。最多自动修正两轮，仍有实质问题进待处理；主线合格且深入无有效项可形成仅主线候选。当前检查器为占位，轮次控制已有。 |
| 人工等待与版本 | `confirm_direction()`、`request_reunderstanding()`、`recheck_data()`、`approve_scope_reduction()`、`_make_candidate()`、`publish()`，[loop.py](AgentLoop/loop.py) | 每次 `advance(task_id)` 只走一个自动阶段；人工等待不轮询。输入/反馈按任务冻结，新候选不自动替换公开版；已知实质错误使旧版不可发布。 |

AgentCore 入口现有 `advance_payload()` 和 `@app.entrypoint invoke()`，[agentcore_entry.py](AgentLoop/agentcore_entry.py)。部署时注入正式 `Repository`、模型、渲染等适配器；不能直接使用当前未配置的入口。Bedrock 调用封装在 [aws_io.py](AgentLoop/aws_io.py)，模型 ID 以 [AWS 操作说明](docs/aws-operations.md) 为准。[AgentCore 长任务机制](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-long-run.html)需与实际派发方案一起验证。

### 5. 媒体制作

**功能**：把结构化计划变成中文解说主视频、同步字幕、必要图示及有价值的深入内容，并保存成片与原片的映射。

| 工序 | 函数与位置 | 实现要点 |
| --- | --- | --- |
| 计划校验 | 现有 `validate_render_plan()`，[media.py](AgentLoop/media.py) | 扩展为版本化 JSON schema 校验，检查片段区间、证据 ID、字幕/图形时序和深入 ID；不接受不完整计划进入渲染。 |
| 配音字幕 | 现有 `PollyVoice.synthesize_zhiyu()`，[aws_io.py](AgentLoop/aws_io.py)；待建 `build_subtitles(marks, timeline)` | `boto3` Polly 两次 `SynthesizeSpeech`：`Zhiyu` neural 音频及 sentence speech marks；以最终成片时间排 SRT/VTT，必要时按句分段避免错位。原声低音量或静音，无背景音乐。 |
| 标注、跟踪与图表 | 待建 `prepare_overlays(plan)`；现有 `SageMakerTracker.submit_tracking()` 占位，[aws_io.py](AgentLoop/aws_io.py) | FFmpeg 滤镜绘制正确定格框、箭头、数值卡和对比图；动态跟踪仅在验证目标身份连续后采用，失败改正确定格并记录原因。GPU 只考虑 SageMaker，先核具体用途配额。假设只用原片定格加明确标识。 |
| 时间映射与合成 | 现有 `build_source_output_map()`、`FFmpegRenderer.render()` 占位，[media.py](AgentLoop/media.py) | 保存每段成片区间到原片区间的剪辑、停帧、慢放、缩放关系及坐标变换；FFmpeg 产 H.264/AAC MP4、字幕和深入媒体，`ffprobe` 验流与时长后写 S3。建议独立 ECS Fargate CPU 任务异步渲染；真实时长、内存和费用须实测。 |

`RenderArtifacts` 必须返回 `main_video_key`、`subtitles_key`、`mapping_json_key` 和有效深入媒体键，定义见 [contracts.py](AgentLoop/contracts.py)。Polly speech marks 的返回是元数据而非音频，故必须分两次请求；[AWS 参考](https://docs.aws.amazon.com/polly/latest/APIReference/API_SynthesizeSpeech.html)。

### 6. 云部署、分发与发布

**功能**：用可复现的基础设施承载 Web、API、Agent 和媒体；只有审核成功的完整版本进入固定观众 URL。

- **CDK（待建）**：建议 TypeScript `aws-cdk-lib` 定义新栈：CloudFront、静态站点 S3、API Gateway/Lambda、任务派发与持久化、AgentCore 和渲染资源；引用现有数据桶，不重建预置资源。账号 `316457785988`、区域 `us-east-1`；新角色使用 `NBAHackathonParticipantBoundary`，禁止 `cdk bootstrap`。本地操作先 `aws sts get-caller-identity --profile nba --region us-east-1`，`nba-sso` 仅用于登录。[操作细则](docs/aws-operations.md)
- **发布**：现有 `AgentLoop.publish()` 调占位 `CloudFrontPublisher.publish()`，[loop.py](AgentLoop/loop.py)、[pipeline_adapters.py](AgentLoop/pipeline_adapters.py)。待实现：再次检查版本有效性和实质反馈；上传完整版本 manifest/媒体；确认可读后以条件写切换唯一 `PublicSelection`。失败保留原指针，允许同内容重试；API `GET /public/current` 只投影已发布内容。S3 媒体源建议 CloudFront OAC；公开路径须只指向已发布键，不能因知道 S3 键访问候选。[OAC 说明](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html)
- **验收**：CloudWatch 日志带 `work_id/task_id/version_id`；真实 URL 检查桌面、手机、字幕、Range 播放、深入及播放互斥。四秒探针只证明基础连通，不代表整片性能或篮球判断准确。[验证边界](docs/environment-validation.md)

## 实施前须定的接口与限制

1. 正式素材格式、大小、时长和数据列名；据实确定 `inspect_material()`、解析器和上传限制。
2. 后台访问边界、公开媒体路径、异步派发与渲染完成回调的幂等契约；现有 API 仅为路由骨架。
3. 反馈逐条处理结果、新版位置映射、版本列表及图文深入的 API 字段；目前代码未覆盖完整 PRD。
4. AgentCore、ECS/SageMaker 的实际配额、耗时和费用，以及赛事最终评分/提交契约。未经联验不得写成已通过。

核对依据：[ProjectGuide](ProjectGuide.md)、[AgentLoop 接口参考](AgentLoop/INTERFACES.md)、[架构交接](reference/agent-loop-architecture-handoff.md)、[联合复核 P2-01—03](LocalTest/同步指南/codex-project-context/evidence/prd-joint-review.md)。
