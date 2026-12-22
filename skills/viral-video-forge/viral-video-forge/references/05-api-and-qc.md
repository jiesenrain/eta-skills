# 05 · 生成编排与质检

## API 路由表

按能力选 provider，不按"哪个火"选。

| 能力 | Provider 环境变量 | 调用 skill | 备注 |
|---|---|---|---|
| 多网关文/图生视频 | `FAL_KEY` / `HEYGEN_API_KEY` / `KLING_API_KEY` / `GEMINI_API_KEY` | `ai-video-gen` | 首选入口，自带 fallback |
| 可灵官方直连 | `KLING_API_KEY` | `kling-official` | 视频/图像/TTS/Avatar/LipSync 全套 |
| Seedance 2.0/2.5 | `FAL_KEY` 或 `ARK_API_KEY`(火山方舟) | `seedance-2-0` / `seedance-2-5` | 原生音画同步、多镜头 |
| HeyGen 数字人 | `HEYGEN_API_KEY` | `avatar-video` / `create-video` | 照片分身、多场景、batch |
| 换脸 | `HEYGEN_API_KEY` | `faceswap` | `/v1/workflows/executions` |
| 视频翻译配音 | `HEYGEN_API_KEY` | `video-translate` | 多语言二创 |
| 图像（场景/首帧） | `BFL_API_KEY` / `DASHSCOPE_API_KEY` / `XAI_API_KEY` | `bfl-api` / `dashscope` / `grok-media` | 首帧图质量决定图生视频质量 |
| 中文 TTS | `VOLC_ACCESSKEY` / `DASHSCOPE_API_KEY` / `AZURE_SPEECH_KEY` | `doubao-tts` / `dashscope` / `azure-text-to-speech` | 要字级时间戳 |
| 音乐/音效 | `ELEVENLABS_API_KEY` | `music` / `sound-effects` / `acestep` / `lyria` | BGM 与 SFX |
| 本地合成 | 无 | `ffmpeg` / `video-edit` / `remotion-*` | 免费、可控 |

**没有任何 Key 时**：提示词包照出（主人自己去网页版粘贴），合成用 ffmpeg 本地跑。不要停。

## 轮询模板

异步任务统一用这个骨架（以 HeyGen 为例，其它家把 URL/字段换掉）：

```python
import os, time, requests

H = {"X-Api-Key": os.environ["HEYGEN_API_KEY"]}

def heygen_wait(video_id, timeout=600, interval=15):
    t0 = time.time()
    while time.time() - t0 < timeout:
        r = requests.get(f"https://api.heygen.com/v2/videos/{video_id}", headers=H).json()
        st = r.get("data", {}).get("status")
        if st == "completed":
            return r["data"]["video_url"]
        if st == "failed":
            raise RuntimeError(r["data"].get("error"))
        time.sleep(interval)
    raise TimeoutError(f"heygen {video_id} 超时")
```

要点：
- 轮询间隔 10–15s，别 1s 猛刷（会被限流）
- 超时 10 分钟；超时后**同参数重试一次**，再失败换 provider
- 每个任务 id 落盘到 `jobs.json`，断点可续
- 并发 ≤ 3（多数平台限 1–2 并发）

## 成片合成（ffmpeg 本地）

### 1. 每镜规范化（统一 1080×1920 / 30fps / h264）

```bash
ffmpeg -i shot_1.mp4 -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30" \
  -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -an shot_1_n.mp4
```

### 2. 拼接

```bash
# list.txt 每行 file 'shot_1_n.mp4'
ffmpeg -f concat -safe 0 -i list.txt -c copy video_silent.mp4
```

### 3. 音轨对齐与混音（人声 -16LUFS，BGM 低 12–18dB）

```bash
ffmpeg -i video_silent.mp4 -i voice.wav -i bgm.wav \
 -filter_complex "[1:a]loudnorm=I=-16:TP=-1.5:LRA=11[v];[2:a]volume=0.22,afade=t=in:st=0:d=0.5[b];[v][b]amix=inputs=2:duration=first:dropout_transition=0[a]" \
 -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k final.mp4
```

### 4. 烧字幕（硬字幕最稳）

```bash
ffmpeg -i final.mp4 -vf "subtitles=subs.srt:force_style='FontName=Source Han Sans,FontSize=13,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=0,MarginV=180'" \
 -c:a copy final_subbed.mp4
```

### 5. 封面帧

```bash
ffmpeg -ss 00:00:01 -i final_subbed.mp4 -frames:v 1 -q:v 2 cover.jpg
```

## 质检门（逐条过，不过就返工）

### P0 硬性（一条不过就重做）

- [ ] 时长与 DNA 目标差 ≤ ±15%
- [ ] 前 3 秒有动作或强视觉（不是静态脸）
- [ ] 无第三方品牌 logo 特写、无未授权人脸
- [ ] 无绝对化违规词（最/第一/零风险/绝对/永不）
- [ ] 竖屏 1080×1920，顶部 15% / 底部 20% 无关键信息
- [ ] 音量：人声 -16LUFS ±2，峰值 ≤ -1dBTP

### P1 质量

- [ ] 口型逐字对齐（中文混读英文处重点看）
- [ ] 人物跨镜一致：发型/服装颜色/脸型无漂移
- [ ] 无畸形手、无多指、无面部融化
- [ ] 背景不跳变（同场景多镜之间）
- [ ] 字幕每行 ≤14 字，不与平台 UI 重叠
- [ ] 信息密度 ≥1 点/5s，无废话段
- [ ] CTA 清晰，落在最后 3–5s

### P2 加分

- [ ] BGM 进入点与钩子同步
- [ ] 转场有音效
- [ ] 首帧封面有文字钩子（大字号、高对比）

## 失败处理速查

| 症状 | 处理 |
|---|---|
| 任务卡 `processing` >10min | 同参数重试 1 次；再失败换 provider |
| 人物一致性崩 | 补侧面/全身参考图；Seedance 用 character-sheet |
| 口型糊 | 降语速到 ≤260 字/分重出音频 |
| 生成画面有文字乱码 | 提示词去掉文字要求，改后期贴字幕 |
| 多镜拼接闪烁 | 统一 LUT/白平衡后再拼，或加 2 帧转场 |
| 音频爆音 | `alimiter=limit=0.891` 限幅后重混 |
| 视频被判搬运 | 调整镜头顺序、换 BGM、换钩子前 3 秒、加自拍开场 |

## 交付清单

```
out/
├── final.mp4          成片（含字幕）
├── final_nosub.mp4    无字幕版（备用）
├── cover.jpg          封面
├── subs.srt           字幕
├── script.json        口播稿
├── shotlist.json      分镜
├── prompt_pack.json   提示词包
├── viral_dna.json     原片拆解
├── jobs.json          API 任务日志
└── publish.md         标题×3 / 话题×5 / 发布时间建议
```