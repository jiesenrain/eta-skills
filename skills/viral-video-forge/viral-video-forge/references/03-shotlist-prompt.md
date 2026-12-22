# 03 · 分镜表与提示词落地

把 `script.json` 变成机器能执行的 `shotlist.json`，再变成 `prompt_pack.json`。

## 分镜表规范（shotlist.json）

一镜一信息。镜数 = DNA 的 `shot_count`（默认 4–7）。

字段（枚举值不可自由发挥）：

```json
{
  "title": "…",
  "duration_sec": 22,
  "aspect": "9:16",
  "resolution": "1080x1920",
  "shots": [
    {
      "no": "1",
      "start": 0,
      "end": 3,
      "size": "近",
      "visual": "这一镜拍到什么：动作/位置/光线/构图",
      "audio": "口播",
      "line": "对应台词",
      "caption": "屏幕字幕（≤14字/行）",
      "camera": "固定|推|拉|摇|移|跟|手持",
      "note": "拍摄/生成提醒"
    }
  ]
}
```

- `size` 枚举：`全景` `中` `近` `特写` `中·俯拍` `特写·慢放` `空镜`
- `audio` 枚举：`配音` `口播` `现场音` `空`
- 时间码必须首尾相接、无重叠、累计 = `duration_sec`
- 镜号从 "1" 连续

## 三种实现路径（按镜头类型选）

| 镜头类型 | 实现方式 | 工具 |
|---|---|---|
| 真人/数字人口播 | 数字人生成 | `avatar-spokesperson-pipeline` / `avatar-video` |
| 产品特写、手法演示 | 实拍最真；无实拍才用 AI | 相机 / `kling-official` 图生视频 |
| 场景空镜、氛围、转场 | AI 生成 | `seedance-2-0` / `ltx2` / `minimax-h3` |
| 图文/数据/字幕版式 | 程序化渲染 | `remotion-*` / `hyperframes-*` |

**优先级：实拍 > 数字人 > AI 生成 > 图文版式。** 纯 AI 生成的"人物+产品互动"最容易崩，尽量别用。

## 提示词落地（prompt_pack.json）

每镜产出一条记录，字段见 `assets/prompt_pack.template.json`：

```json
{
  "shot_no": "1",
  "provider": "seedance",
  "model": "seedance-2.0-pro",
  "mode": "text2video | image2video | reference2video",
  "prompt_zh": "中文提示词（给主人审）",
  "prompt_en": "英文提示词（实际喂模型）",
  "negative": "blurry, lowres, watermark, extra fingers, deformed face",
  "duration": 5,
  "aspect": "9:16",
  "refs": ["assets/first_frame_1.png"],
  "params": {"cfg_scale": 0.5, "camera_control": "static", "generate_audio": false}
}
```

### 五要素写法（详见 `video-prompt-craft`）

按 `Subject → Motion → Scene → Spatial → Camera` 顺序拼英文提示词，五要素缺一不可。示例：

```
A 30-year-old Chinese male worker in a dark green work jacket, short black hair,
standing behind a packing bench. He picks up a corrugated box and tears it open
with both hands, cardboard fibers separating in slow motion. Factory workshop,
afternoon side light from a high window, grey concrete floor, shelves blurred in
background. Medium close-up, subject centered lower third, shallow depth of field,
top 15% clean for captions. Static camera, 35mm lens, subtle handheld breathing.
```

### 厂商适配要点

| 厂商 | 关键差异 |
|---|---|
| Seedance 2.0/2.5 | 支持引号台词驱动 lip-sync；多镜头用 `Hard cut` 分段；角色一致性用 character-sheet 参考 |
| Kling | 图生视频优先给首帧图；运镜参数单独给，不要写进 prompt |
| VEO 3.1 | 14 组件结构，支持 on-screen text，适合有字幕的成品镜头 |
| Sora 2 | 结构化模板，人物表演强，中文台词弱 |
| LTX-2 | 6 要素结构，本地快，画质一般，适合 b-roll |
| Pika H3 Flex | 3–15s，原生音频，最多 9 图 3 视频 3 音频参考 |
| MiniMax H3 | 4–15s 2K，首尾帧动画 |

## 生成前必做检查

1. 每镜时长 ≤ 该模型上限（5s/10s/15s，见各 provider skill）
2. 需要连续性的镜头，统一用同一张角色参考图 + 同一段风格描述
3. 画面里不要求模型写字（除 VEO/Seedance 支持 on-screen text 外，文字一律后期贴）
4. 竖屏镜头留出顶部 15% 字幕安全区、底部 20% 平台 UI 遮挡区
5. 生成 2 个候选/镜，选一留一（返工率约 40%）

## 自检

```bash
python scripts/validate_shotlist.py shotlist.json
```