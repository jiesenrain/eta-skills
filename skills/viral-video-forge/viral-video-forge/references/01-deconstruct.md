# 01 · 爆款拆解方法（八维度）

拆解的目标不是"看懂这条视频"，而是**把它的成功结构变成可复用的参数**。

## 采集

```bash
# 有链接：先下原片（本地留档，后续抽帧/重看都要它）
yt-dlp -f "bv*+ba/b" --merge-output-format mp4 -o "ref/%(id)s.%(ext)s" "URL"
# 只取音频做转写
yt-dlp -x --audio-format wav -o "ref/%(id)s.%(ext)s" "URL"
```

元数据必须一起记：平台、账号、发布日、点赞/评/藏/转、时长、是否投流（看评论密度与点赞比）、封面文字。

## 八维度

### 1. 钩子（0–3s）
- 逐字抄下前 3 秒的口播/字幕原文
- 判定钩子类型：**悬念式 / 反差式 / 结论前置 / 数字冲击 / 痛点直击 / 身份认同 / 视觉奇观**
- 记下画面动作：是"人说话"还是"手在做动作"（后者完播率更高）
- 有无 pop-up 文字、音效卡点

### 2. 结构骨架
把全片切成 3–6 个功能段，标每段起止秒与功能：
`钩子 → 铺垫/问题 → 转折/反转 → 核心信息 → 证明/演示 → 行动号召`
记每段占比（例如钩子 3s/22s = 13.6%）。**占比是复刻的关键参数，不是内容。**

### 3. 节奏
- 平均镜头时长（总时长 ÷ 镜头数）—— 爆款通常 1.2–2.5s
- 剪辑点位置：是否踩 BGM 鼓点
- 变速/闪白/推拉频率
- 语速：字/分钟（口播稿字数 ÷ 秒数 × 60）

### 4. 视觉
- 景别序列（全→中→近→特的顺序）
- 光线（顺光/侧逆光/顶光/自然光）、色温
- 背景复杂度（爆款常常极简或极真实，中间态最差）
- 是否有字幕条、贴纸、进度条、产品特写
- 视觉风格 → 交给 `visual-style` skill 提取成 `visual-style.md` 复用

### 5. 音频
- 有无 BGM、曲风、BPM、进入点
- 音效点位（转场 whoosh、强调 impact、字幕出现 ding）
- 人声处理（是否加混响/压缩/变声）
- 参考 `vendor-sound-design.md`

### 6. 文案
- 逐句转写（Whisper）
- 句式特征：短句/疑问句/祈使句比例
- 高频词与口癖
- 字幕断行长度（每行字数）

### 7. 信息密度
- 每 5 秒传递几个信息点（爆款普遍 ≥1 个/5s）
- 有无"废话段"（可删段）—— 这些是复刻时必须压缩的地方

### 8. 转化设计
- CTA 位置与形式（口播/字幕/评论区/主页）
- 评论区置顶话术
- 是否有系列钩子（"下期讲…"）

## 产出：viral_dna.json

严格按 `assets/viral_dna.template.json` 填写。关键字段：

| 字段 | 说明 |
|---|---|
| `ref.video` | 原片路径 |
| `ref.platform/likes/duration_sec` | 元数据 |
| `hook.text` | 前 3 秒原话（逐字） |
| `hook.type` | 七类之一（枚举） |
| `hook.visual` | 画面在做什么 |
| `beats[]` | 段落数组：`{name, start, end, function}` |
| `pacing.avg_shot_sec` | 平均镜头时长 |
| `pacing.speech_rate_cpm` | 字/分钟 |
| `pacing.cut_on_beat` | 是否踩点（bool） |
| `visual.shot_sizes[]` | 景别序列 |
| `visual.style_notes` | 光线/色彩/背景 |
| `audio.bgm/bpm/sfx_points[]` | BGM 与音效点位 |
| `copy.lines[]` | 逐句文案 |
| `copy.line_len_avg` | 字幕平均字长 |
| `density.points_per_5s` | 信息密度 |
| `conversion.cta` | CTA 形式 |
| `replicate_params` | **可复刻参数**：`{hook_sec, total_sec, shot_count, beats_ratio[]}` |

## 手工拆解也可以

没装 ffmpeg/Whisper 时：用平台自带的逐帧、慢放、字幕识别，把上面八维度手填进 `viral_dna.json`。**字段必须齐**，缺的写 `null` 并标 `"unknown": true`，不要臆造。

## 自检

- 钩子是否逐字（不是概括）
- beats 时间码是否首尾相接、总和等于 duration
- 复刻参数是否可直接交给下一个阶段（`hook_sec`、`total_sec`、`shot_count`）