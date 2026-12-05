# AWS 操作说明

> 2026-10-10：本轮用户明确确认使用当前 `nba` 实测账号 `155405193922`，覆盖旧账号配置。下方“现存测试资源”属于历史环境，不代表当前账号部署。当前 CDK 是 `Team22Keyframes`，引用现有桶；尚未部署。

## 固定配置

| 项目 | 值 |
|---|---|
| 团队 | Team22 |
| 工作账号 | 155405193922 |
| 操作 profile | nba |
| 登录 profile | nba-sso |
| 资源区域 | us-east-1 |
| 权限边界 | NBAHackathonParticipantBoundary |
| 预置数据桶 | nba-hackathon-155405193922-team22 |

每位队友在自己的电脑安装 AWS CLI v2、Node.js 和 CDK CLI。浏览器登录不等于 CLI 已登录。各自使用主办方授权的身份，不共享密码或缓存凭证。配置按本人 Portal 核对；同一团队的已验证示例如下，写入 ~/.aws/config，若已有其他 profile 则合并，不覆盖：

```ini
[profile nba-sso]
sso_start_url = https://d-92674d9b56.awsapps.com/start
sso_region = us-west-2
sso_account_id = 405496568869
sso_role_name = NBAHackathon-Team22
region = us-east-1
output = json

[profile nba]
role_arn = arn:aws:iam::155405193922:role/NBAHackathonParticipantRole
source_profile = nba-sso
region = us-east-1
output = json
```

sso_region 是登录服务所在区域；资源区域仍为 us-east-1，不要把二者混淆。

```bash
aws sso login --profile nba-sso
aws sts get-caller-identity --profile nba --region us-east-1
```

确认 Account 是 155405193922，Arn 包含 assumed-role/NBAHackathonParticipantRole。出现 AWSReservedSSO 说明用错了 profile。SSO 过期后重新登录并由用户浏览器授权。

## CDK

主办方已 bootstrap，**不要执行 cdk bootstrap**。正式项目创建 cdk.json 时，将以下 context 合并进去：

```json
{"context":{"@aws-cdk/core:permissionsBoundary":{"name":"NBAHackathonParticipantBoundary"}}}
```

在正式 CDK 项目目录执行 `cdk synth --profile nba`、`cdk diff --profile nba`，核对变更后 `cdk deploy --profile nba`。Stack env 固定为本团队账号和 us-east-1。当前 CDK 应用需要 AgentImage 参数；部署前须核对镜像、diff 与团队共享资源。

## 服务与模型

- Agent 必须运行于 Bedrock AgentCore；模型调用使用 Bedrock。
- Claude：global.anthropic.claude-sonnet-4-6，禁止沿用旧文档中的 us./eu. 前缀。
- 千问：qwen.qwen3-vl-235b-a22b。
- S3 保存素材与产物；CloudFront 提供 Web 和成片访问；CloudWatch 用于排错。
- Polly Zhiyu neural 已生成中文配音。GPU 走 SageMaker；g4dn.xlarge/g5.xlarge 的 Processing Job 配额实测为 0，不要与 Notebook/Training 配额混用。
- 正式视频耗时和异步任务机制仍需验证，不把四秒探针的同步 API 当作产品方案。

## 排错顺序

1. 检查 profile、账号、区域与 SSO 有效期。
2. 部署失败查看 CloudFormation 的 Events，定位最早失败资源。
3. 角色创建失败检查权限边界；模型失败核对完整模型 ID。
4. 运行失败查看对应 CloudWatch 日志；配额拒绝核对具体服务、机型和用途。
5. AgentCore Python 打包不要包含本机 __pycache__；安装使用 --no-compile，并匹配目标运行环境。

## 现存测试资源

Stack：Team22EnvironmentSmoke；URL：https://d3u34pg4kkgr6i.cloudfront.net

它们仍在 AWS，仓库整理不会删除云资源。正式项目采用独立栈名，不覆盖测试栈。探针代码位于 precontest-environment-verified 标签；需要时在仓库外 `git worktree add --detach ../AWS_NBA_environment_probe precontest-environment-verified`，按该标签 README 复现。

清理仅在确认测试资源不再需要后进行；S3 默认保留，destroy 不代表数据已清除。不要删除团队预置桶或 bootstrap 资源。

## 交付

私有 GitHub 保存源码、CDK、锁文件、运行说明；成片经 CloudFront 展示。正式 URL 在 Portal 截止前提交，测试 URL 不自动提交。机器评分接口字段、产物路径和云资源回收范围需以主办方最终说明为准。

来源：[快速上手](https://csdn.feishu.cn/docx/Y21TdJqrHopofmx2w21cmqHLnLb)、[参赛指南](https://csdn.feishu.cn/wiki/B3NSwj16GiSCR7kcM5vc9RjMnQb)，2026-10-07 读取；群内更新以用户确认内容为准。

## 当前网站发布与 AccessDenied 修复（2026-10-10）

网站入口：https://d2bpx2nnnx8qjy.cloudfront.net/ 。分发 E39Z9ZWSMUMK7L，OAC E3QU23RPN31PMC，源站为已有团队桶，OriginPath 为 /web。原发布缺少 highlights.mp4、highlights-poster.png、highlights.json；桶没有 Bucket Policy，导致 CloudFront 读取首页返回 AccessDenied。

通过 `infra/site_access.py` 的 CDK 模板部署独立 Team22SiteAccess 栈，仅授予 cloudfront.amazonaws.com 对 web/* 的 GetObject，并限定上述分发 SourceArn。桶保持私有，未创建新桶、角色或分发，未运行 bootstrap。后续若调整此策略，应检查桶当前策略并保留其他已存在授权。

完整同步 FrontEnd/interface 的网页静态资源到 web/，包含忽略目录中的最终视频、海报和 JSON；排除 Python、README、缓存及 .DS_Store。上传文件不使用 --delete，缓存设置 max-age=60。分发已 Deployed；缓存刷新 I6NF512EKZNJKPBPCJPLVX104H 已 Completed。

公网实测全部 47 个请求通过，包含首页、全部前端资源及视频 Range 206；首页、app.js、highlights.json SHA256 与本地一致。高光数据包含 11 个关键帧、8 个慢放区间、53.787 秒成片。证据在忽略目录 artifacts/site-deployment/verification.json。本轮未提交 Portal、未创建 Git 提交或推送；网站 URL 不代表机器评分接口已验证。
