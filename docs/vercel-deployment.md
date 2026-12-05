# Vercel 自动部署

正式入口：https://aws-nba-hackson-v2.vercel.app/

项目 `kir-en/aws-nba-hackson-v2` 关联 `k1renyyy/AWS_NBA_Hackson_v2`，生产分支为 `main`，项目 Root Directory 保持空（仓库根目录）。推送开发分支生成预览；PR 合并到 `main` 后，Vercel 自动构建并更新生产域名。

## 代码与媒体如何一起发布

```text
GitHub 提交（网页 + 媒体版本清单）
  → Vercel 执行 node scripts/build-site.mjs
  → 从公开 Blob 下载 7 个媒体与数据文件
  → 校验每个文件的字节数和 SHA-256
  → 输出 46 个网站运行文件到 dist
  → 原子发布完整网站
```

`deploy/media-manifest.json` 明确列出 39 个 Git 内静态文件和 7 个云端媒体文件。构建不读取本地忽略的视频，不回退到旧 `dist`；任何下载、长度或哈希检查失败都会阻止发布。只有全部通过才生成 `dist`，因此构建失败时当前生产版本仍可继续使用。

媒体存储为 Vercel Blob `courtside-v2-media`（`store_NZPTFWxk4YWPAEcn`，iad1，public）。每个文件使用 `releases/<SHA-256>/<文件名>`，不覆盖旧对象。版本清单只包含公开 URL、大小和哈希，不包含上传凭证。旧版本引用的媒体需要保留，以支持重新构建和回滚。

| 成片 | 时长 | 内容 |
| --- | --- | --- |
| `assets/highlights.mp4` | 51.69 秒 | 四处定格解说、大箭头、球员光圈和投篮曲线 |
| `assets/parallel-world/catch-explained.mp4` | 28.27 秒 | 接球后转移到底角的假设推演 |
| `assets/parallel-world/screen-explained.mp4` | 27.90 秒 | 提前交球给顺下鲍威尔的假设推演 |

解说已混入 MP4 的 AAC 音轨，不需要单独音频服务或运行时模型 API。浏览器仍从本站 `/assets/...` 和 `/data/...` 读取文件，视频进度、同源 iframe、全屏和音频行为保持一致。原始比赛录像、Python 工具、后端文件、密钥和制作材料不进入 `dist`，AWS 服务不参与发布。

## 更新网页

修改页面后照常提交开发分支、检查 Vercel 预览，再通过 PR 合并到 `main`。媒体未变时无需重新上传：构建自动读取已提交的版本清单。无需本地视频、Blob 密钥或 npm 依赖即可构建：

```bash
node scripts/build-site.mjs
```

输出位于 `dist/`。若本机通过 `HTTP_PROXY` / `HTTPS_PROXY` 联网，Node 24 可使用 `node --use-env-proxy scripts/build-site.mjs`；Vercel 构建无需该参数。

根 `vercel.json` 统一设置构建命令、`dist` 输出及 Git 自动部署。根 `.vercelignore` 也限制 CLI 的上传范围。已移除旧的前端目录发布配置，避免直接上传本机文件和 Git 构建产生不同结果。

## 更新视频、解说或配套数据

先按既有制作流程确认新成片，将三段视频、三张海报和匹配的 `highlights.json` 准备到本地前端目录；视频仍不提交到 Git。

```bash
# 以下命令从仓库根目录执行；首次操作需要 Vercel 登录及项目权限。
vercel link --yes --project aws-nba-hackson-v2 --scope kir-en
vercel env pull .env.local --scope kir-en
npm ci --ignore-scripts
npm run media:publish
npm run build
```

`media:publish` 使用本机 `.env.local` 中的 Blob 上传凭证，上传新的不可变对象，复用已有同版本对象，最后一次性更新 `deploy/media-manifest.json`。它尊重本机既有 HTTP/HTTPS 代理。先完成整批上传和构建校验，再把清单与对应的页面改动一起提交；合并 `main` 后会自动上线完整内容。新增展示素材时同步维护清单。

`.env.local`、`.vercel/`、`node_modules/`、本地媒体、构建输出和暂存目录均被 Git 忽略；自动构建只需要公开下载地址，不使用上传密钥。发布脚本的 SDK 是本地开发依赖，Vercel 的纯 Node 构建不安装依赖。

## 回滚与故障

- 下载失败、缺少文件或校验不一致：构建直接失败，修复清单或媒体后再次推送，不发布缺少视频的页面。
- 回滚页面和媒体：回退到包含旧清单的已验证 Git 提交，或在 Vercel 将先前完整部署提升为生产。不要覆盖或删除旧清单引用的 Blob。
- 手动排障发布也应从仓库根目录运行 `vercel deploy --prod`，仍执行同一构建流程；不再使用 `--cwd FrontEnd/interface`。

## 验证记录

2026-12-06 初版手动部署 `dpl_2Nm8DodVtCVp8HNo2sSuL7q3HMiZ` 已验证三段画面及非静音解说、四章节跳转、拖动、播放互斥、球员面板返回、全屏和桌面／手机单屏布局。自动部署沿用相同已确认媒体，后续构建与 Git 触发记录保存在本地 `artifacts/automatic-deployment/`。

自动发布检查：不含本地忽略媒体和密钥的干净 Git 导出成功下载全部媒体，46 个输出文件逐字节匹配确认版；错误哈希和远端缺失对象均实测阻断构建，不产生 `dist`，也不使用本地备用媒体。Git 开发分支预览构建已成功，日志确认 7 个远端媒体全部通过校验、仅输出 46 个文件；发布运行时固定为 Node 24，避免后续自动跨大版本升级。

配置依据：[Git 自动部署](https://vercel.com/docs/project-configuration/git-configuration)、[Vercel Blob](https://vercel.com/docs/vercel-blob)、[部署允许清单](https://vercel.com/docs/deployments/vercel-ignore)。
