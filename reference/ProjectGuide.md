# ProjectGuide｜比赛现场参考

**基线**：以[同步包状态](LocalTest/同步指南/codex-project-context/STATUS.md)、[PRD 索引](LocalTest/同步指南/codex-project-context/product/prd.md)和三份 PRD 为功能依据；下文技术组合是**建议实现路线，尚未选定或完成全链路验收**。早期窄版最小标准、`LocalTest/AgentWorkflow` 的跨回合挑片及省略人工关卡，与现行 PRD 不一致，不据此缩减范围。

**赛时核对**：同步包记载 2026-10-10 赛事当地时间 08:00—18:00 开发、18:00 后考试素材调优、20:00 提交，但未明确时区。排班与提交前向主办方核对，不能自行换算。[依据](LocalTest/同步指南/codex-project-context/NEXT-STEPS.md)

## 1. 输入、输出、用户

- **输入**：一段给定篮球回合视频，及团队上传、选择的相关数据文件；新视频建新作品。
- **输出**：固定 URL 上的完整发布版本：能独立讲清回合的中文解说成片，以及有额外解释价值的按需深入内容。只有主线达标而深入无有效内容时，才形成仅主线保底候选。
- **用户**：看得懂基本比赛，却难以理解关键变化、球员作用与机会形成的普通观众；两人参赛团队负责后台确认、纠错、审核和发布。

[依据：产品定义、BRD](LocalTest/同步指南/codex-project-context/product/product-definition.md) · [业务范围](LocalTest/同步指南/codex-project-context/product/brd.md)

## 2. 顶层架构

```mermaid
flowchart LR
  T[团队后台] --> W[CloudFront Web]
  V[观众页面] --> W
  W --> A[API 层：任务、反馈、版本、发布]
  T -->|授权后直传素材| S
  A <--> D[(状态与版本元数据)]
  A --> C[AgentCore：理解、分析、内容计划、自检]
  C <--> S[(S3：素材、依据、产物)]
  C --> B[Bedrock：Qwen / Claude]
  C --> R[异步渲染：Polly / FFmpeg]
  R --> S
  S --> W
```

- **前端**：后台提供上传、人工等待点、候选审核与发布；观众页只显示成功发布的完整版本并负责播放交互。两端不新增登录，未发布内容不得由观众接口返回。
- **后端**：接收与校验操作，保存材料选择、任务状态、逐条反馈、版本和发布指针；一次只运行同作品的一个任务。长任务异步执行，刷新页面仍可查询状态。
- **AgentCore**：承担真实分析与内容生产逻辑；渲染器按已校验的结构化计划生成媒体。S3 保存大文件，API 传对象标识，不传整段视频。

[依据：前台](LocalTest/同步指南/codex-project-context/product/prd-audience.md) · [后台](LocalTest/同步指南/codex-project-context/product/prd-admin.md) · [Agent](LocalTest/同步指南/codex-project-context/product/prd-agent.md)；图中 API、元数据存储和渲染服务是建议分工。

## 3. 模块功能

| 模块 | 必须提供的功能 |
| --- | --- |
| 团队后台 | 新建作品；上传并选择材料、检查可读性；查看真实任务阶段；确认视频过程与方向；处理缺数据；查看候选及依据；逐条保存反馈和关键帧框选；查看历史版本、同输入重试或发起新任务；审核发布并给出固定 URL。 |
| 观众网页 | 标题简介、主视频、按需深入；无深入时省略空区。手动播放、默认字幕、进度/音量/全屏；展开深入暂停主视频，所有媒体互斥；电脑和手机可读可用。 |
| 材料与版本 | 基础读取检查与语义充分性分开；本轮输入固定，补数据后手动重新检查；历史版本保留当时材料、依据和反馈。新生成不自动替换公开版本。 |
| 媒体制作 | 主视频有中文解说和同步字幕；图示、定格、可用的动态标注与画面对应；深入回答新问题。已知错误不得进入候选；仅主线保底不自动发布。 |

**Agent Loop**（原片时间用于理解；成片时间用于反馈，二者须映射）：

```mermaid
flowchart TD
  A[读取所选视频与数据] --> B[理解完整回合，记录过程与方向]
  B --> C{团队确认？}
  C -->|纠错| B
  C -->|确认| D[核查数据、计算与依据]
  D --> E{必要数据足够？}
  E -->|否| F[待补数据；或团队同意缩小范围]
  F --> D
  E -->|是| G[制作主线与有价值的深入]
  G --> H[六方面自检；最多自动修正两轮]
  H -->|不达标| I[待处理：保留问题与产物]
  H -->|达标| J[团队审核候选]
  J -->|反馈| K{核查影响范围}
  K -->|事实或方向变化| B
  K -->|仅表达变化| G
  J -->|通过| L[整版发布、检查真实 URL、赛事提交]
```

反馈仅影响表达时，可从制作阶段继续；若改变回合事实或方向，必须重新理解并再次确认。缺数据不能静默删减判断；两轮后仍有实质问题不得发布。已知关键错误使相关旧内容失效；表达优化失败可保留原正确版本。[依据：Agent REQ-BPE-015/016/006/008](LocalTest/同步指南/codex-project-context/product/prd-agent.md) · [后台 REQ-BPE-009/022](LocalTest/同步指南/codex-project-context/product/prd-admin.md)

## 4. 具体实现参照线路

| 模块 | 建议实现路线与边界 |
| --- | --- |
| 云资源 | CDK 在账号 `316457785988`、`us-east-1` 定义新资源并为新角色配置 `NBAHackathonParticipantBoundary`；引用预置 S3 桶，不运行 `cdk bootstrap`，不覆盖现有探针栈。CLI 用 `nba`；`nba-sso` 只用于登录；部署前核对 caller identity、与队友协调。 |
| Web 与 API | 静态前后台页面经 CloudFront 发布；API Gateway + Lambda 接收操作、查询任务，返回真实阶段而非虚假百分比。API 签发限时 S3 PUT URL，浏览器直传到独立对象键，不持有 AWS 凭证；公开读取只返回已发布完整版本。 |
| 状态与版本 | 以 DynamoDB **作为候选**保存作品、任务、反馈和版本元数据；S3 保存原视频、数据、结构化依据、成片。任务以作品 ID 防重复；反馈确认即写入，本轮反馈集冻结；发布指针只在审核发布成功后切换。 |
| 视频理解 | AgentCore Runtime 读取 S3 对象；FFmpeg 抽带原片时间戳的关键帧，Bedrock 调 `qwen.qwen3-vl-235b-a22b` 做有界画面观察，`global.anthropic.claude-sonnet-4-6` 整理过程与方向。人工确认前不生成结论性成片；身份不明用角色称呼。探针只验证抽帧输入，未验证 MP4 直传或篮球理解准确。 |
| 数据与解说 | Python 解析实际文件并确定字段、单位、样本范围及视频对应；数值由计算代码复算，不由语言模型猜。Claude 根据已确认过程和可追溯数据组织主线、深入、标题和简介；输出带来源及原片位置的结构化计划。缺必要依据时进入等待状态。 |
| 标注与假设 | 按计划用 FFmpeg 绘制定格框、箭头和图表；正确性未经核对不发布。动态跟踪仅在可验证时使用；确需 GPU 走 SageMaker 并核对具体作业配额，不能把历史 YOLO11m/ByteTrack/BoT-SORT 探针当成身份连续已解决。假设仅用原片定格和明确标识，不合成未发生动作。 |
| 音视频渲染 | Polly `Zhiyu` neural 分别生成中文语音与 speech marks；FFmpeg 按**成片时间轴**合成原片、配音、字幕、图示和深入视频，输出 H.264/AAC MP4 到 S3。建议 ECS Fargate 运行异步 CPU 渲染任务，部署前验证配额、时长和费用；不能用四秒探针推断正式耗时。 |
| 分发与验收 | CloudFront 从 S3 分发 Web 和成片，可用 OAC 限制源站读取。实际 URL 检查桌面/手机、字幕、播放、Range 请求、深入展开和单媒体互斥；两人共同判断内容，已知关键错误不得发布。CloudWatch 按作品/任务/版本 ID 排错。 |

AWS 组件具体用法参考：[AgentCore 长任务](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-long-run.html)、[S3 限时上传](https://docs.aws.amazon.com/AmazonS3/latest/userguide/PresignedUrlUploadObject.html)、[ECS 单次任务](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/standalone-tasks.html)、[Polly speech marks](https://docs.aws.amazon.com/polly/latest/dg/using-speechmarks.html)、[CloudFront S3 OAC](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html)。模型 ID、账号、权限边界和部署规则以[仓库 AWS 操作说明](docs/aws-operations.md)为准。

**比赛交付顺序**：先确认正式素材与评分契约及 AWS 身份；落实材料→人工确认→数据→成片的可用链路；补齐反馈、版本和深入；真实 URL 联验；团队共同选版并按赛会要求提交。接口字段、文件限制、超时、预算及人员分工尚未定案，不能当成已验证承诺。[依据：后续计划](LocalTest/同步指南/codex-project-context/NEXT-STEPS.md) · [联合复核 P2-01—03](LocalTest/同步指南/codex-project-context/evidence/prd-joint-review.md)
