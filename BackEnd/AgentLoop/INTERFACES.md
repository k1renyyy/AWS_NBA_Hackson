# 关键帧流程接口

主入口：`KeyframeLoop(model, media).run(video, human_text, output)`。

- `model.ask(system, prompt, [(source_ms, image_path)], output, name)`：返回严格 JSON；保留原始请求和响应。默认使用 AWS Bedrock Claude。
- `media.prepare(video, notes, output)`：返回视频元信息与和输入同序的关键帧图片路径。
- `media.render(frame, image_path, target)`：生成内嵌原图的 SVG。默认 Runtime 使用本地计算（发生在 AWS 内），CLI 使用 AgentCore 云端执行。
- `parse_notes(text)`：解析 `[12.500s]` 格式，原文保留。
- `validate_analysis(candidate, notes)`：禁止修改帧时间/数量，要求每帧 A1–A5、D1–D5 完整，检查状态、位置与数据来源。
- `validate_review(review, frame_ids)`：五项核对全部为 true 且无 issues 才可批准。

量化结构与坐标约定见 `keyframe_schema.py` 的 `MODEL_CONTRACT`。图像坐标是原帧左上原点归一化坐标，和自然语言 `court_position` 分别保存；不得解释为精确球场追踪。

AgentCore 输入：`video` 与 `notes` 各含 `key`、`version_id`，对象必须位于固定 `PRIVATE_BUCKET` 的 `inputs/` 前缀。输出含 `bucket`、`prefix`、`stage`、JSON和图片文件名。不兼容旧 `task_id/advance`、后台REST与发布接口。

有核对问题返回 `needs_attention` 并保留全部 JSON，只渲染复核通过的帧；`blocked_frames`列出未通过帧，`images`列出已生成图片。坐标只需大致位置，身体可见但遮挡/腾空/接地点不明时允许null；null不画圈。事件类型由同一确定性规则映射为统一图标。执行异常写 `failed` 并抛出。详细运行方式见 [程序说明](程序说明.md)。
