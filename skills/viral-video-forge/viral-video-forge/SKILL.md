---
name: viral-video-forge
description: 爆款短视频拆解→仿写→数字人分身成片的端到端闭环。当用户要求模仿/仿写/复刻/二创某条爆款视频、拆解爆款结构、用数字人分身生成同款场景与视频、或提到爆款DNA、视频拆解、仿写脚本、同款视频、提示词生成场景视频时使用。覆盖八阶段：拆解→DNA→仿写脚本→分镜→场景提示词→数字人→生成编排→质检。
---

# 爆款视频仿写工坊（viral-video-forge）

一条爆款 = **结构可复用 + 内容必须换**。照搬画面会被判搬运，照搬结构+换内容才是二创。

## 八阶段流程（顺序执行，每阶段落盘再进下一阶段）

| # | 阶段 | 产出 | 参考件 |
|---|---|---|---|
| 1 | **采集** | 原视频文件 + 元数据（平台/点赞/发布时/时长） | `video-download`（yt-dlp）或用户直接给文件 |
| 2 | **拆解** | `viral_dna.json`：八维度结构化拆解 | [references/01-deconstruct.md](references/01-deconstruct.md) |
| 3 | **仿写** | `script.json`：钩子+分段口播稿+差异化角度 | [references/02-rewrite.md](references/02-rewrite.md) |
| 4 | **分镜** | `shotlist.json`：镜号/景别/时长/画面/台词/字幕 | [references/03-shotlist-prompt.md](references/03-shotlist-prompt.md) |
| 5 | **提示词** | `prompt_pack.json`：每镜多厂商提示词 | [references/03-shotlist-prompt.md](references/03-shotlist-prompt.md) + `video-prompt-craft` |
| 6 | **数字人** | `avatar/`：形象资产 + 口播音频 + 数字人片段 | [references/04-avatar-twin.md](references/04-avatar-twin.md) + `avatar-spokesperson-pipeline` |
| 7 | **生成编排** | 各镜视频片段（API 或本地） | [references/05-api-and-qc.md](references/05-api-and-qc.md) |
| 8 | **质检合成** | 成片 mp4 + 字幕 + 封面 + 发布文案 | [references/05-api-and-qc.md](references/05-api-and-qc.md) |

## 快速命令

```bash
# Python 用 DSH 自带运行时
PY="C:/Users/Administrator/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/python.exe"
FF="E:/ai 智能体工作区/_vendor/ffmpeg/bin/ffmpeg.exe"

# 阶段2：拆解（抽帧+转写+结构骨架）
$PY scripts/deconstruct_video.py 原片.mp4 -o viral_dna.json

# 阶段4→5：分镜转提示词包
$PY scripts/build_prompt_pack.py shotlist.json -p seedance,kling,veo -o prompt_pack.json

# 阶段4 校验：时间码连续性/字段/枚举
$PY scripts/validate_shotlist.py shotlist.json
```

模板：`assets/viral_dna.template.json`、`assets/shotlist.template.json`、`assets/prompt_pack.template.json`

## 铁律（违反即返工）

1. **前 3 秒定生死**：钩子必须是具体动作/反差/悬念，禁止"大家好我是..."式开场
2. **一镜一信息**：一条视频只讲一个点，塞三个卖点必死
3. **结构照抄、内容全换**：镜头时长/景别/节奏点位可 1:1 复刻；台词、场景、人物、产品必须替换
4. **数字占位**：价格、产能、时效、起订量一律 `【】`，由业务确认后填，不虚说
5. **真实感优先**：数字人必须带轻微微表情与呼吸，纯正脸僵直念稿会被判 AI 降权
6. **平台合规**：不用绝对化词（最/第一/零风险），不打第三方品牌特写，人脸须授权

## 与其它 skill 的分工

- 拆解工具：`video-understand`（本地抽帧+Whisper）、`video-download`（下载）、`visual-style`（提取原片视觉风格 → `visual-style.md` 复用）
- 提示词：`video-prompt-craft`（5 要素 + 厂商语法）
- 数字人：`avatar-spokesperson-pipeline`（8 阶段）、`avatar-video`、`kling-official`、`faceswap`
- 生成：`ai-video-gen`（多网关）、`seedance-2-0/2-5`、`kling-official`、`ltx2`、`minimax-h3`、`pika-h3-flex`
- 配音：`doubao-tts`（中文首选）、`elevenlabs`、`fish-audio-tts`、`azure-text-to-speech`
- 合成：`ffmpeg`、`video-edit`、`remotion-*`、`hyperframes-*`

## 缺 Key 时的降级路径

无任何 API Key 也能走完：拆解（本地）→ 仿写（纯文本）→ 分镜 → 提示词包（给主人自己去网页版粘贴）→ 数字人（跳过或用手拍素材）→ 合成（ffmpeg 本地）。**不要因为没 Key 就停在中途**，把能落盘的全部落盘。