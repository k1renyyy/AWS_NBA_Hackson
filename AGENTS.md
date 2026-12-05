# 项目操作约束

- 开始前阅读 README.md、CONTRIBUTING.md、docs/aws-operations.md；环境历史见 docs/environment-validation.md。
- main 当前是比赛开发起点，不含正式实现。不要将归档探针恢复为产品，产品能力按已确认 PRD 实现；文档缺失时向负责人取得最新版，不自行推断。
- 用户要求讨论、评估或文档时，不自动开发产品。正式源码遵循比赛允许时间。
- 日常 AWS 操作固定使用 profile nba、区域 us-east-1、账号 316457785988。先核对 caller identity；不要使用默认凭证。
- 登录用 nba-sso；会话过期请用户在浏览器授权，不读取或提交缓存令牌。
- 禁止 cdk bootstrap；CDK 必须配置 NBAHackathonParticipantBoundary 权限边界。所有新建基础设施由 CDK 定义，引用已有资源而非重建。
- Agent 由 Bedrock AgentCore 承载，Web 与成片经 CloudFront；Claude ID 为 global.anthropic.claude-sonnet-4-6，千问为 qwen.qwen3-vl-235b-a22b。
- GPU 如需使用走 SageMaker，检查用途配额；EC2 GPU 不可用。不因为配额存在就声称模型已验证。
- 开发分支通过 PR 合并 main，不强推，不覆盖队友改动。部署共享栈前协调；不擅自删除现存云资源。
- 不将正式提交、未知评分契约或 Portal 不可更换的绑定作为普通测试操作。
- 最终输出如实区分实测通过、未验证与外部阻塞；源码和操作说明及时推送私有仓库，密钥和录像不提交。
