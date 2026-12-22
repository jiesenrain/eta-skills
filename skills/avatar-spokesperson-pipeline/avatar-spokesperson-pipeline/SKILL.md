---
name: avatar-spokesperson-pipeline
description: 数字人分身口播视频的完整生产管线（形象资产→脚本→分镜→配音→口型驱动→合成→质检）。当用户要求做数字人主播、AI 口播、真人分身、照片说话、换脸口播、虚拟人视频、克隆我的形象，或提到数字人/分身/主播/口播视频生产时使用。含四条技术路线选型与八阶段执行流程。
---

# 数字人分身口播管线（avatar-spokesperson-pipeline）

本 skill 负责**流程编排与选型**；具体 API 调用交给 `avatar-video`（HeyGen v2）、`kling-official`（可灵 Avatar/LipSync）、`ai-video-gen`（Seedance 原生 lip-sync）、`faceswap`；画面合成交给 `remotion-*` / `hyperframes-*` / `ffmpeg`。

## 先选路线，再开工

| 路线 | 适用 | 形象要求 | 成本 | 关键 skill |
|---|---|---|---|---|
| **A. HeyGen 照片分身** | 单人口播、一镜到底、背景可控 | 1 张正脸清晰照 + 可选视频 | 中 | `avatar-video` |
| **B. 可灵 Avatar + LipSync** | 需要先出场景视频再对口型 | 真人素材或生成视频 | 中高 | `kling-official` |
| **C. Seedance 2.0/2.5 原生 lip-sync** | 提示词里带引号台词，画面与声音一次出 | 角色参考图 | 高 | `seedance-2-0` / `seedance-2-5` |
| **D. 本地开源（MuseTalk / LivePortrait / LatentSync）** | 数据不出内网、批量、成本敏感 | 真人视频 + 音频 | 低（要显卡） | `talking-head-gen-usage` |

选型规则：
- 只有一句话/一段口播 → A
- 要"数字人站在自己场景里做介绍" → B 或 C
- 要 10 条以上批量同形象 → D 或 A 的批量接口（`avatar-video` 里有 batch 规格）
- 中文口播首选中文 TTS：`doubao-tts`（火山引擎）/`azure-text-to-speech`/`fish-audio-tts`；英文用 `elevenlabs`/`text-to-speech`

## 八阶段执行流程

每阶段读完对应参考件再动手，产出物落盘后再进下一阶段。

| 阶段 | 做什么 | 参考件 |
|---|---|---|
| 1 idea | 明确受众/目标/CTA，判断走 A/B/C/D 哪条路线 | [references/idea-director.md](references/idea-director.md) |
| 2 script | 口播稿：一镜一信息、前 3 秒钩子、口语化 | [references/script-director.md](references/script-director.md) |
| 3 scene_plan | 背景布局、数字人占位、字幕安全区、背景纪律 | [references/scene-director.md](references/scene-director.md) |
| 4 assets | 形象资产锁定、音频生成、参考图/参考视频准备 | [references/asset-director.md](references/asset-director.md) |
| 5 edit | 口播段与插入镜头（B-roll）编排 | [references/edit-director.md](references/edit-director.md) |
| 6 compose | 合成渲染、字幕、混音 | [references/compose-director.md](references/compose-director.md) |
| 7 publish | 标题/封面/话题/多版本 | [references/publish-director.md](references/publish-director.md) |
| 0 总控 | 阶段门禁与返工规则 | [references/executive-producer.md](references/executive-producer.md) |

数字人本地生成细节（Wav2Lip/SadTalker/MuseTalk 参数、抠像、口型质量）见 [references/talking-head-gen-usage.md](references/talking-head-gen-usage.md)。

## 形象资产规范（决定成败的四个字段）

1. **正脸照**：肩膀以上、光线均匀、表情自然、无遮挡、无美颜过重
2. **声音样本**：30–60 秒干净人声（`elevenlabs` / `fish-audio-tts` 做音色克隆，`text-to-speech` 做 TTS）
3. **服装锚点**：固定一件上衣颜色，后续所有分镜保持一致（跨镜头身份锚定）
4. **授权确认**：真人生成分身必须取得本人书面同意，登记到项目的 `assets/avatar/identity.json`

## 硬性质检门（不过就返工）

- 口型：逐字对齐，无"嘴动但无声/有声但嘴不动"；中文尤其注意 zh/en 混读口型
- 画面：全程不出现第三只手、面部不漂移、服装不变色、背景不跳变
- 字幕：每行 ≤ 14 字，不遮脸（下巴以下留白区），与语音同帧
- 音频：人声 -16 LUFS 附近，峰值 ≤ -1 dBTP，BGM 比人声低 12–18 dB
- 规格：竖屏 1080×1920，时长 15–60s，首帧 0.5s 内必须有动作或强视觉

## 失败处理

| 症状 | 处理 |
|---|---|
| 任务长期 `processing` | 轮询上限 10 分钟，超时改用同参数重试一次，别无限等 |
| 人物一致性崩坏 | 补一张全身/侧面参考图，重新生成；Seedance 用 character-sheet 方法 |
| 口型对不上 | 降速到每分钟 ≤ 260 字重生成，或换路线 D（本地 MuseTalk） |
| 背景与人物边缘穿插 | 改用绿幕/纯色背景合成，不要让模型直接出复杂背景人物 |
| 无 Key | 提示缺哪个环境变量（见 `setup-api-key`），先用本地 ffmpeg/Remotion 走完合成链路 |
