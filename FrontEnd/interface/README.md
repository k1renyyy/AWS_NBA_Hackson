# FrontEnd / Interface

参考视觉图实现的可交互前端雏形。当前版本是无构建依赖的静态页面，方便直接预览，也方便后续拆分为 React / Vue 组件。

## 本地预览

在本目录运行：

```bash
python3 preview.py
```

然后访问 `http://localhost:4174`。可用 `--port 端口号` 更换端口。预览服务仅绑定本机，支持 HTTP Range；普通 `python3 -m http.server` 不支持分段请求，部分浏览器的视频跳转会回到开头。

本地预览统一返回 `Cache-Control: no-store`，避免页面与脚本更新不同步；修改 `preview.py` 后需要重启服务。首页 CSS/JS 引用附带同一版本参数，以绕过启用此策略前已缓存的旧资源。高光 JSON 也按最新内容读取。

## 平行世界解说视频（2026-12-06）

平行世界位于主页面 **COURTSIDE REPLAY 下方**：`http://localhost:4174/index.html#parallel-world`，回放标题旁有快捷入口。按用户反馈，已从“原图箭头 + 右栏阅读”改为**解说配合预渲染关键帧视频**：单屏播放器、底部紧凑选片栏，人物光圈、大箭头、假设传球虚线及防守回应随解说依次出现，字幕直接烧录在画面中。

整个板块随可用视口高度收紧，标题、视频、播放操作、两项选择和说明在一屏内呈现。视频等比缩放，保留完整画面；短屏压缩标题和间距，手机使用文字选片按钮。

两段首版分别演示“接球后转移给底角佛拉格”和“提前交球给顺下鲍威尔”，沿用 MiniMax A「沉稳高管」；假设标识始终可见，不展示必然得分。运行 `python3 FrontEnd/interface/prepare_parallel_preview.py` 会检查本地媒体已验证且哈希匹配，再安装两段视频和原帧海报。媒体仍被 Git 忽略，新克隆仓库需补齐制作产物。主视频与平行世界视频互相暂停，返回回放保留原视频进度与音量；支持原生进度、音量和全屏控件。详见 [制作与设计说明](../../docs/parallel-world-frontend-design.md)。

## 当前确认版接入（2026-12-05）

当前本地演示使用用户确认的 V5 大箭头成片：51.685 秒、四处定格解说，包含球员地面光圈、渐进箭头、投篮轨迹和 MiniMax A「沉稳高管」配音。时间轴红色区间表示**定格解说**，点击章节卡片、编号或播报可跳到对应章节；视频中的停顿已渲染，无需再暂停播放器或修改播放速度。

视频下方现为“看懂这次进攻”解读卡片，常显章节时间、球员、具体动作及攻防意义。四张卡分别解释突破分球与补防、护球延续进攻、借掩护横移、双人干扰下的三分出手；卡片编号与进度条对应。点击卡片或编号会跳到章节起点并播放解说，当前章节同步高亮，键盘 Enter / Space 同样可用。桌面四列、手机两列，无需悬停即可阅读；8.8% 和命中结果仍随视频揭示。

本地制作材料齐全时，在仓库根目录运行：

```bash
python3 FrontEnd/interface/prepare_preview.py
python3 FrontEnd/interface/preview.py --port 4174
```

准备脚本从已验证的 `artifacts/four-freeze-preview-v5-large-arrows/` 复制成片和海报，按渲染清单生成 `data/highlights.json`；可通过 `--render-dir` 指定另一个同格式制作目录。媒体和高光数据仍为忽略文件，新克隆仓库需要先补齐本地制作材料。这一步只准备本地展示，不调用 AWS 或模型 API。

球场图使用 `analysis.md` 的人工方位记录，四处关键帧映射到新成片时点。输出时间先映射回原片时间，因而解说定格期间球场点保持静止，运动片段才在相邻记录之间插值。未知球员位置隐藏，最后缺少完整站位的片段显示提示；这只是大致站位示意，未进行精确追踪。结尾比分随成片尾声显示为火箭 44 : 43 独行侠。球员面板与悬浮播放沿用原入口。

2026-12-06，当前主回放与单屏平行世界已一并部署至 [Vercel 在线作品](https://aws-nba-hackson-v2.vercel.app/)。`main` 更新后，Vercel 从仓库根目录构建，按 `deploy/media-manifest.json` 自动下载并校验 Blob 中的视频、海报和数据，再发布完整 `dist`。本地预览仍可使用上述制作脚本；更新成片时先运行媒体上传脚本，再提交对应清单，详见 [部署说明](../../docs/vercel-deployment.md)。

本次本机 Chrome 验证通过：成片及海报/数据加载、HTTP Range 206、播放/静音/拖动、四个事件和头像跳转、定格期间站位静止、未知站位隐藏、结尾比分及回看、球员面板悬浮播放与返回保留进度；1366px 桌面和 390px 手机布局均已检查，手机四节点无横向滚动或标签重叠。证据在本地 `artifacts/frontend-v5-preview/`。

缓存升级回归：在同一浏览器上下文缓存旧版 CSS/JS 后，复现“旧头像节点跑到标题上方”的问题；加载版本化资源后确认四卡片位于播放器下方、旧节点消失、回看正常。另验证了过期条件请求返回最新文件、视频 Range 206 和手机无页面横向溢出。完整页面截图与记录见本地 `artifacts/frontend-cache-fix/`。

## 已实现

- 桌面与手机响应式首屏
- 占满一个视口的首屏 Banner
- 三张真实 NBA 比赛对抗近景轮播，聚焦阅读防守、突破与身体对抗，支持拖动、触控、按钮、圆点、键盘和自动切换
- 首屏左侧错峰漂移进场；英文口号 ALL HEART. ALL HUSTLE.
- START 悬停变红、箭头移动，点击平滑滚动至比赛视频
- 独行侠深蓝 / 火箭红色转播框及官方队徽
- 自定义视频播放、暂停、拖动进度、静音和全屏
- 四个球员头像别针节点：悬停或键盘聚焦显示事件，点击跳转
- 球场十人模拟站位、篮球与事件播报随视频进度联动，播报条目可点击回看
- 桌面两栏、平板与手机重排
- VS 区域使用低饱和蓝红斜向渐变、柔和斜切光带和立体银白字样
- 桌面右侧播报自动填充，与视频时间轴底部对齐；八条示例事件独立滚动，标题和当前事件固定显示
- 键盘焦点样式及减少动态效果适配

## 目录

```text
Interface/
├── index.html   # 页面结构和内容
├── styles.css   # 视觉、布局和响应式样式
├── app.js       # 播放器与事件联动
└── assets/      # 演示媒体与人物素材
```

最初的占位视频是从测试素材截取的 18 秒片段，仅用于界面验证；当前已替换为上方确认版成片。
`assets/highlights.mp4`、海报与 `data/highlights.json` 已被 Git 忽略，部署展示站点时需要同时提供这三个文件。

轮播使用其他比赛中的真实对抗照片，并进行紧裁与轻度色彩调整；海报排版及英文文案由本项目制作，不代表 NBA 官方发布物。

## 图片来源与授权

- `matchup-read.jpg`：Joshua S. Kelly，Paul George / Anthony Tolliver，[Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Anthony_Tolliver_defending_Paul_George.jpg)，CC BY-SA 2.0。
- `matchup-drive.jpg`：Jim Hartney，Tracy McGrady / Courtney Lee，[Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Courtney_Lee_defending_Tracy_McGrady.jpg)，CC BY 2.0。
- `matchup-contact.jpg`：TonyTheTiger，Nikola Peković / Anthony Davis，[Wikimedia Commons](https://commons.wikimedia.org/wiki/File:20140101_Nikola_Pekovi%C4%87_guarded_by_Anthony_Davis_(1).JPG)，CC BY-SA 3.0。

上述本地版本均裁切为方形并做轻度对比度、饱和度调整，沿用各自原始授权。

## 新增 NBA 素材

- [队徽来源](https://www.nba.com/teams)：[独行侠](https://cdn.nba.com/logos/nba/1610612742/primary/L/logo.svg)、[火箭](https://cdn.nba.com/logos/nba/1610612745/primary/L/logo.svg)。
- NBA 官方球员头像：[Kyrie Irving](https://cdn.nba.com/headshots/nba/latest/260x190/202681.png)、[Alperen Şengün](https://cdn.nba.com/headshots/nba/latest/260x190/1630578.png)。
- 上述素材下载于 2026-10-10，保留各自权利归属，不属于上述 Commons 照片的 CC 授权。
- 英文口号参考篮球语境中的 heart / hustle 表达，排版文案不是球队官方口号。

## 示例数据与验证

早期版本使用四段占位事件。当前 `app.js` 从 `data/highlights.json` 加载真实回合的事件与人工方位记录，按成片时间跳转；不再按视频比例套用占位事件。

验证入口：`node --check app.js`。浏览器检查 START、播放/暂停、进度拖动与键盘调整、头像节点/播报跳转、焦点提示、静音、全屏及 390px/1280px 布局。操作系统开启减少动态效果时禁用进场动画、轮播自动切换与平滑滚动。

## Player Details 球员面板

主页的 `Player Details` 入口打开 `players.html`。沿用蓝红 VS 配色，展示胜率影响力 CSV 中独行侠 12 人、火箭 8 人；悬停或聚焦展开，点击锁定 / 取消，Escape 收起。手机点击操作，每队同时展示一张详情。首页左侧白色模块和文案在重新进入视野时重播向右滑入动画；减少动态效果设置仍有效。

数据文件的实际目录是 `Data/statistics`。前端快照为 `data/players.json`，更新 CSV 后运行：

```bash
python3 FrontEnd/interface/build_player_data.py
```

雷达图契约：比较单个球员的六项表现轮廓，使用 SVG 六轴雷达、统一 0–100 百分位刻度；轴为 PTS、REB、AST、SHOT_LVG、CREATION_LVG、DEF_LVG。每轴以胜率影响力 CSV 的有效球员为样本（当前均 261 人），同值采用中位百分位 `(较低值人数 + 同值人数 / 2) / 样本数 × 100`。百分位不等于综合能力分。精确原始值与单位在雷达旁列出；引力、投篮命中率和高于预期命中率按 PLAYERID 从另外两表关联，缺失不补零。数据保留来源列名、赛季、样本数；球队来自 CSV 队徽字段，位置为 `build_player_data.py` 中的名单展示元数据。

球员头像使用 `assets/players/<PLAYERID>.png` 本地资源，加载失败回退本地占位图；统计和头像均不依赖外部 API。球员页没有引入图表依赖或构建工具。

验证：`node --check app.js`、`node --check players.js`；核对 JSON 与 CSV 原值及百分位，浏览器检查主页入口、20 张卡片、展开/收起、返回入口和 390px / 1280px 布局。


## 悬浮回放与紧凑播放器

点击 Player Details 后，通过 `player-panel.js` 在同页 iframe 展示球员面板，原视频元素固定为右下角小窗，保留播放进度、暂停、音量及静音状态。小窗与球员页左上角的视频图标均可返回；浏览器前进 / 后退同步切换。直接访问 `players.html` 会进入 `index.html#players` 的统一播放器容器，初次访问仍需手动播放。

桌面主视频高度随窗口高度调整，采用 `object-fit: contain` 保留完整画面；时间轴与图针压缩，投篮节点仍最长。已实测 1366×768、1280×720 的竞赛边框及 390×844 小窗边界；播放中切换保持连续，小窗暂停后返回保持同一时间点，前进 / 后退正常。


## 球员图片部署检查

球员头像是 PNG；雷达图由 `players.js` 在页面中生成 SVG，不需要单独的 SVG 文件。2026-10-10 检查时，球员页、样式、脚本、数据 JSON 和占位 SVG 均已纳入 Git。原 `res.nba.cn` 头像链接实测出现 TLS 连接失败；官方 `cdn.nba.com` 备用头像链接返回 HTTP 200。此项只能证明图片外链依赖不稳定，不能替代具体部署环境的故障诊断。

现已将 20 名球员头像保存为 `assets/players/*.png`，来源为 `https://cdn.nba.com/headshots/nba/latest/260x190/<PLAYERID>.png`，权利归 NBA / 相关权利人所有。JSON 的 `avatar` 指向本地相对路径，`avatarSource` 保留 CSV 原始外链以便追溯。可运行 `python3 FrontEnd/interface/fetch_player_avatars.py` 重新下载（需要网络和 curl；下载时验证 PNG 格式及尺寸）。

发布应包含整个 `FrontEnd/interface` 的静态页面资源，尤其是 `data/players.json`、`assets/players/`、`players.js` 和 `players.css`；只复制 HTML 无法渲染球员数据。源代码推送不等于静态站点已更新。本次修改未部署远端。页面底部“数据来源与雷达图读法”已移除，数据口径仍保留在本文档。


## 历史真实回合接入（2026-10-10）

首页视频改为本地 `assets/highlights.mp4`（1920×1080，约 53.79 秒），海报为 `assets/highlights-poster.png`；`data/highlights.json` 是根目录 results/results.json 的交付快照。以上本地交付媒体和分析 JSON 已忽略，不自动提交。更新成片时将这三个文件同步替换；静态发布需要同时提供视频、海报与 JSON，不能只部署源码。

app.js 从 JSON 读取 10 名球员和 11 个关键帧，时间轴头像节点与右下角精彩播报使用 `output_time_ms` 对齐慢放后的成片，可点击跳转；原片 `source_ms` 仅用于提示。8 个 `slow_motion` 区间按输出起止时间显示为红色段落，视频已经慢放，不再修改 playbackRate。右上角平面图按 `court_position` 语义生成大致站位并在关键帧之间插值移动；未知位置沿用上一位置，不声称精确投影。人物身份按 A/D ID 关联，重复球衣号码不会混淆球队；关键人物高亮、投篮及防守效果沿用页面样式。播报结论直接使用交付 JSON，未确认判罚保持未知。

本地运行：`python3 FrontEnd/interface/preview.py --port 4174`。浏览器快速核查视频播放、时间轴/播报跳转、红色慢放范围、平面图位移与桌面/手机布局。保留 Player Details 原有功能，本轮不新增云端部署。
