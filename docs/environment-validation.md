# 环境验证记录

2026-10-07，独立赛前探针已验证：团队 SSO、CDK 部署与更新、Claude 文本、千问文本及篮球图片输入、预置 S3 读写、Polly 中文音频、AgentCore 执行、AgentCore 调 Claude 和 Lambda、云端 FFmpeg 叠字、S3 成片、CloudFront API/Range 206、Chrome 按钮和四秒视频完整播放、CloudWatch 日志、私有 GitHub 推送。

源码与原始证据保留在 [precontest-environment-verified](https://github.com/k1renyyy/AWS_NBA_Hackson/tree/precontest-environment-verified)，提交 75b5655047b0174a1268056a722eabb2064b7d50。main 不含测试代码和媒体，不改写历史。

边界：没有验证篮球推理准确性、持续跟踪、长视频性能、GPU 实际启动或视频直传模型。Polly 未主观试听。首次 AgentCore 调用完成模型和渲染，后续网页调用使用缓存结果。正式评分接口尚待主办方提供。

已修复问题：AgentCore 不接受本机不兼容的 Python 缓存；去掉缓存并使用 --no-compile 后成功。

仓库整理不变更云端资源，不代表正式产品已开发或已提交比赛。
