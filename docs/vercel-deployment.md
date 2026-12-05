# Vercel 展示部署

2026-12-06，将当前确认的主回放和单屏平行世界部署到独立 Vercel 项目。

- 正式入口：https://aws-nba-hackson-v2.vercel.app/
- 平行世界：https://aws-nba-hackson-v2.vercel.app/index.html#parallel-world
- 项目：`kir-en/aws-nba-hackson-v2`
- 部署 ID：`dpl_2Nm8DodVtCVp8HNo2sSuL7q3HMiZ`
- 页面版本：`b72960d`，四章节真实回合及两段平行世界；发布配置另随当前开发分支保存。

## 发布内容

部署目录为 `FrontEnd/interface`，使用静态文件托管，无需构建或服务器。`vercel.json` 固定静态配置；`.vercelignore` 显式允许网页、样式、脚本、本地头像、数据和当前成片。上传清单共 47 项（含 Vercel 配置），89,586,885 bytes。

| 成片 | 时长 | 内容 |
| --- | --- | --- |
| `assets/highlights.mp4` | 51.69 秒 | 四处定格解说、大箭头、球员光圈和投篮曲线 |
| `assets/parallel-world/catch-explained.mp4` | 28.27 秒 | 接球后转移到底角的假设推演 |
| `assets/parallel-world/screen-explained.mp4` | 27.90 秒 | 提前交球给顺下鲍威尔的假设推演 |

解说已混入每段 MP4 的 AAC 音轨，观看时不调用 MiniMax、AWS 或其他后端。视频、三张海报和 `data/highlights.json` 仍被 Git 忽略，但通过本地 CLI 发布清单上传至 Vercel；原始比赛视频和制作材料不上传。

## 重新发布

从仓库根目录执行。需要已有本地制作产物和 Vercel 登录；只有 Git 克隆的目录不含完整媒体，不能直接从 Git 自动构建替代此流程。

```bash
# 使用已验证的制作材料补齐网站媒体，不重新合成解说。
python3 FrontEnd/interface/prepare_preview.py
python3 FrontEnd/interface/prepare_parallel_preview.py

# 首次关联目录；后续部署沿用本机 .vercel 配置。
vercel link --cwd FrontEnd/interface --yes --project aws-nba-hackson-v2 --scope kir-en

# 发布前核对：必须包含三段 MP4、海报、highlights.json 和 players.json。
vercel deploy --cwd FrontEnd/interface --dry --format=json
vercel deploy --cwd FrontEnd/interface --prod --yes --scope kir-en
```

本机 `.vercel/` 与 `.env*` 由 Git 忽略且不在部署允许清单中。站点无需环境变量；CLI 关联时自动下载的 `.env.local` 不用于网站运行。

GitHub 仓库现已关联 Vercel，生产跟踪分支为 `main`。因 Git 仓库不含成片，仓库根目录和前端目录的 `vercel.json` 均设置 `git.deploymentEnabled: false`：根配置覆盖当前 Git 项目根目录，前端配置同时覆盖本地发布目录。Git 推送不自动创建预览或生产部署，继续使用上述带完整媒体的 CLI 发布流程。媒体自动获取流程完成后，才移除此设置并启用 Git 自动部署。[配置依据](https://vercel.com/docs/project-configuration/git-configuration)

配置依据：[Vercel 静态部署 CLI](https://vercel.com/docs/cli/deploy)、[部署文件允许清单](https://vercel.com/docs/deployments/vercel-ignore)。

## 发布证据

部署状态为 `READY`，生产域名已绑定。上传清单、部署响应、线上完整性和浏览器验证记录保存于本地忽略目录 `artifacts/vercel-deployment/`。

- 46 个运行文件公开访问通过。45 个文件完整下载后 SHA-256 与本地一致；主视频核对服务器 MD5 ETag、文件长度及首／中／尾片段，均与本地一致。本机网络下该 64 MB 文件的整段下载超过 120 秒，因此没有把完整下载记为通过。
- 三段视频的首／中／尾共 9 次分段请求均返回 `206`，`video/mp4`、`Content-Range` 及返回字节均正确。
- 使用本机既有网络代理、全新无登录 Chrome 上下文验证，生产域名无需 Vercel 登录。三段 1080p 视频均正常解码，解说段 WebAudio 采样均为非静音；这验证了浏览器音频输出，不等同于重新主观评价配音。
- 主片四章节跳转、40 秒定位、播放暂停、球员面板返回后保留进度和音量、主片及内嵌视频全屏、平行世界两片切换归零、重播与播放互斥通过。1440×900 和 390×844 的平行世界保持单屏，无内部溢出；未发现脚本异常或缺失资源。

浏览器记录为 `online-verification.json`；传输记录为 `delivery-verification.json`；线上截图为 `online-replay-desktop.png`、`online-parallel-desktop.png`。网页验证复用了已确认成片，未重新调用语音 API 或修改后端。
