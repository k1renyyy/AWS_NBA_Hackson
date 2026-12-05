# 协作与 PR

两位成员共用此私有仓库，不需要 fork。每次任务使用独立分支；队友具备 Write 权限即可推送分支和提交 PR。

```bash
git clone https://github.com/k1renyyy/AWS_NBA_Hackson.git
cd AWS_NBA_Hackson
git switch main
git pull --ff-only
git switch -c feat/your-task
# 完成修改并运行与改动相称的检查
git add <明确要提交的文件>
git commit -m "说明解决的问题"
git push -u origin HEAD
```

在 GitHub 创建 PR：base 选择 main，compare 选择任务分支，邀请另一位成员 review。PR 写明变更、验证结果及部署影响。修正后合并，再同步 main 开始下一项。

- 不向 main 强制推送，不重写队友的提交。
- 不同时修改相同的核心文件；开始任务前约定负责范围。
- 两人共享同一 AWS 账号；部署共享栈前同步进度，不同时执行 deploy/destroy。
- 未合并分支如需云端实验，用明确独立栈名；不得覆盖正式栈或测试已验证栈。
- 不提交 .aws、令牌、密钥、.env、node_modules、cdk.out、原始比赛视频或本地缓存。需要配置时提供不含真实密钥的 .env.example。
- 当前未启用强制分支保护或 CI；上述为团队工作约定，不能把它当成已配置的 GitHub 门禁。

探针归档标签仅供参考，勿合并整个标签回 main。需要复现实验时使用独立 checkout，并遵循 AWS 操作说明。
