---
name: video-prompt-craft
description: 编写与适配 AI 视频生成提示词（文生视频/图生视频/参考生视频），覆盖 Seedance(即梦)/Sora/VEO/Kling(可灵)/LTX/Grok/Hunyuan 各家语法差异。当用户要求写视频提示词、把分镜/场景描述变成 AI 视频、做图生视频、首尾帧、多镜头连续生成，或提到上述任一模型的提示词规范时使用。
---

# 视频提示词工艺（video-prompt-craft）

先读对应参考件，再动笔写提示词。不要凭空编参数。

## 五要素主结构（所有厂商通用底座）

权威规范：[references/vendor-video-gen-prompting.md](references/vendor-video-gen-prompting.md)
（Subject / Motion / Scene / Spatial / Camera，约 200 个电影化原语词库在此文件内）

写每条提示词时按顺序过一遍五要素，缺一项就补一项：

1. **Subject**：谁/什么，外观锚定（发型、服装、材质、年龄感）——供跨镜头身份一致
2. **Motion**：动作与节奏（一个镜头只给一个主动作，副动作≤2）
3. **Scene**：环境、时间、天气、光线方向与色温
4. **Spatial**：构图与透视（前景/中景/背景层次、留白、景深）
5. **Camera**：机位、焦段、运镜（推拉摇移跟甩固定）、快门感

## 厂商路由表

| 意图 | 模板 | 参考件 |
|---|---|---|
| 中文口播/产品/带货，原生音画同步、多镜头一刀成片 | Seedance 2.0/2.5 | [references/vendor-seedance-prompting.md](references/vendor-seedance-prompting.md) |
| 影视质感叙事、运镜专业 | VEO 3.1 | [references/vendor-veo-prompting.md](references/vendor-veo-prompting.md) |
| 超现实/创意短片、角色表演 | Sora 2 | [references/vendor-sora-prompting.md](references/vendor-sora-prompting.md) |
| 动漫感、水墨、国风 | Kling 可灵 | 装 于 `~/.dsh/skills/kling-official/`（直接 API 参数） |
| 本地/低成本批量 | LTX-2 | [references/vendor-ltx-prompting.md](references/vendor-ltx-prompting.md) |
| 图像编辑式改视频、参考图驱动 | Grok | [references/vendor-grok-prompting.md](references/vendor-grok-prompting.md) |
| 开源自部署 | HunyuanVideo | [references/vendor-hunyuan-prompting.md](references/vendor-hunyuan-prompting.md) |
| 对已有片段做对话式修改（增删物体、改光线） | Gemini Omni | 装 于 `~/.dsh/skills/gemini-omni/` |

调用哪家 API 由 `ai-video-gen`（多网关）与 `kling-official`（可灵直连）负责；本 skill 只产提示词文本与参数建议。

## 竖屏口播场景附加规则（抖音/快手/视频号 9:16）

- 提示词内写明 `9:16 vertical, 1080x1920`（HeyGen/Seedance 走 dimensions 参数的用参数，不要重复写进提示词）
- 主体放在画面中央偏下 1/3，顶部留字幕安全区（上方 15% 不放关键信息）
- 单人出镜用中近景起手，产品特写单独成镜；不要在一镜里塞"人+全景+特写"
- 中文口型/字幕：Seedance 2.0 引号台词驱动 lip-sync；其他模型口播一律走 TTS+数字人合成（见 `avatar-spokesperson-pipeline`），提示词只管画面

## 负面词与硬约束

- 负面词默认组：`blurry, lowres, watermark, text artifacts, extra fingers, deformed face, jump cut artifacts`
- 写数字（价格、型号、品牌字）进画面的模型有限（Seedance 2.0/VEO 3.1 支持 on-screen text），其余模型文字一律后期贴字，不在提示词里要求文字
- 时长 5s/10s 是多数模型上限；更长内容按分镜切镜，禁止让模型"连续 30 秒"

## 交付格式

给用户的提示词统一输出为 JSON 提示词包（结构见 `viral-video-forge` 的 `assets/prompt_pack.template.json`），字段：`provider, model, prompt_en, prompt_zh, negative, params{}, duration, aspect, refs[]`。中英双语都要：英文喂模型，中文给主人审。
