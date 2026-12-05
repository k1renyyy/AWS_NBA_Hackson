# AWS_NBA_Hackson

Team22 · NBA × AWS 黑客松私有开发仓库。

当前 AgentLoop：人工输入关键帧文字，AWS Claude 对照视频生成并复核结构化 JSON，通过后渲染固定格式的关键帧状态图片。

- [AgentLoop 运行说明](BackEnd/AgentLoop/程序说明.md)
- [输入与接口](BackEnd/AgentLoop/INTERFACES.md)
- [AWS 操作说明](docs/aws-operations.md)
- [历史环境验证](docs/environment-validation.md)
- [协作说明](CONTRIBUTING.md)

人工分析答案、视频和实测产物放在任务材料或忽略目录 `artifacts/`，不写入源码。当前简化流程替代旧成片/后台/发布链路，前端静态页面独立保留。代码存在不代表已部署或内容识别已验收。

历史赛前探针保留于 `precontest-environment-verified` 标签，仅供参考，不作为当前产品。
