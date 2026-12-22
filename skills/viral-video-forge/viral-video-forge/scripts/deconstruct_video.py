#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""deconstruct_video.py — 爆款视频拆解：抽帧 + 转写 + 生成 viral_dna 骨架

用法:
    python deconstruct_video.py ref.mp4 -o viral_dna.json
    python deconstruct_video.py ref.mp4 -o viral_dna.json --no-transcribe
    python deconstruct_video.py ref.mp4 -o viral_dna.json --ffmpeg E:/path/ffmpeg.exe

依赖: ffmpeg/ffprobe（必需）；openai-whisper 或 faster-whisper（可选，用于转写）
输出: viral_dna.json —— 八维度字段齐全，无法自动获取的写 null + unknown=true
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

FIELD_ORDER = [
    "ref", "hook", "beats", "pacing", "visual", "audio",
    "copy", "density", "conversion", "replicate_params", "unknown",
]


def which_ffmpeg(user_ffmpeg=None, user_ffprobe=None):
    ff = user_ffmpeg or shutil.which("ffmpeg")
    fp = user_ffprobe or shutil.which("ffprobe")
    if ff and not fp:
        cand = os.path.join(os.path.dirname(ff), "ffprobe.exe" if os.name == "nt" else "ffprobe")
        if os.path.exists(cand):
            fp = cand
    return ff, fp


def probe(fp, video):
    cmd = [fp, "-v", "error", "-print_format", "json",
           "-show_format", "-show_streams", video]
    out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if out.returncode != 0:
        raise RuntimeError(f"ffprobe 失败: {out.stderr.strip()[:400]}")
    data = json.loads(out.stdout or "{}")
    fmt = data.get("format", {}) or {}
    vs = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {}) or {}
    dur = fmt.get("duration") or vs.get("duration") or 0
    try:
        dur = round(float(dur), 2)
    except (TypeError, ValueError):
        dur = 0.0
    w = vs.get("width")
    h = vs.get("height")
    fr = vs.get("r_frame_rate") or "0/1"
    try:
        num, den = fr.split("/")
        fps = round(float(num) / float(den), 2) if float(den) else 0.0
    except Exception:
        fps = 0.0
    return {"duration_sec": dur, "width": w, "height": h, "fps": fps,
            "has_audio": any(s.get("codec_type") == "audio" for s in data.get("streams", []))}


def extract_frames(ff, video, outdir, threshold=0.3, max_frames=24):
    """场景变化抽帧，失败回退均匀采样"""
    os.makedirs(outdir, exist_ok=True)
    pattern = os.path.join(outdir, "frame_%03d.jpg")
    cmd = [ff, "-hide_banner", "-loglevel", "error", "-i", video,
           "-vf", f"select='gt(scene,{threshold})',scale=720:-2",
           "-vsync", "vfr", "-frames:v", str(max_frames), "-q:v", "3", pattern]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    frames = sorted(f for f in os.listdir(outdir) if f.startswith("frame_"))
    if not frames:
        cmd = [ff, "-hide_banner", "-loglevel", "error", "-i", video,
               "-vf", "fps=1/2,scale=720:-2", "-frames:v", str(max_frames),
               "-q:v", "3", pattern]
        subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        frames = sorted(f for f in os.listdir(outdir) if f.startswith("frame_"))
    return [os.path.join(outdir, f) for f in frames]


def extract_audio(ff, video, outdir):
    wav = os.path.join(outdir, "audio.wav")
    cmd = [ff, "-hide_banner", "-loglevel", "error", "-i", video,
           "-vn", "-ac", "1", "-ar", "16000", "-y", wav]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return wav if r.returncode == 0 and os.path.exists(wav) else None


def transcribe(wav, model_size="base"):
    """优先 faster-whisper，其次 openai-whisper；都没装返回 None"""
    try:
        from faster_whisper import WhisperModel
        m = WhisperModel(model_size, device="cpu", compute_type="int8")
        segs, _ = m.transcribe(wav, language="zh", vad_filter=True)
        return [{"start": round(s.start, 2), "end": round(s.end, 2),
                 "text": (s.text or "").strip()} for s in segs]
    except Exception:
        pass
    try:
        import whisper
        m = whisper.load_model(model_size)
        res = m.transcribe(wav, language="zh")
        return [{"start": round(s.get("start", 0), 2), "end": round(s.get("end", 0), 2),
                 "text": (s.get("text") or "").strip()} for s in res.get("segments", [])]
    except Exception:
        return None


def guess_hook_type(text, has_action=False):
    if not text:
        return None
    t = text
    if re.search(r"都以为|其实|没想到|居然|反而", t):
        return "反差式"
    if re.search(r"别买|别急|先别|不要", t):
        return "结论前置"
    if re.search(r"\d+", t) and re.search(r"个|条|种|次|万|块", t):
        return "数字冲击"
    if re.search(r"是不是|有没有|你也", t):
        return "痛点直击"
    if re.search(r"的都懂|做.{0,6}的", t):
        return "身份认同"
    if has_action:
        return "视觉奇观"
    return "悬念式"


def main():
    ap = argparse.ArgumentParser(description="爆款视频拆解 → viral_dna.json")
    ap.add_argument("video", help="原片路径")
    ap.add_argument("-o", "--output", default="viral_dna.json", help="输出 json 路径")
    ap.add_argument("--ffmpeg", default=None, help="ffmpeg 可执行文件路径")
    ap.add_argument("--ffprobe", default=None, help="ffprobe 可执行文件路径")
    ap.add_argument("--no-transcribe", action="store_true", help="跳过语音转写")
    ap.add_argument("--whisper-model", default="base", help="whisper 模型（tiny/base/small/medium）")
    ap.add_argument("--frames-dir", default=None, help="抽帧输出目录（默认临时目录）")
    ap.add_argument("--scene-threshold", type=float, default=0.3, help="场景切分阈值")
    ap.add_argument("--max-frames", type=int, default=24, help="最大抽帧数")
    args = ap.parse_args()

    if not os.path.exists(args.video):
        sys.exit(f"[x] 找不到视频: {args.video}")

    ff, fp = which_ffmpeg(args.ffmpeg, args.ffprobe)
    unknown = []
    meta = {}
    if not (ff and fp):
        unknown.append("ffmpeg/ffprobe 不可用，未做抽帧与转写")
        print("[!] ffmpeg/ffprobe 未找到，仅生成空骨架。可用 --ffmpeg 指定路径。")
        info = {"duration_sec": None, "width": None, "height": None, "fps": None, "has_audio": None}
    else:
        info = probe(fp, args.video)
        print(f"[+] 元数据: {info['duration_sec']}s {info['width']}x{info['height']} {info['fps']}fps")

    workdir = args.frames_dir or tempfile.mkdtemp(prefix="viral_dna_")
    frames, segs = [], None
    if ff and fp:
        frames = extract_frames(ff, args.video, workdir, args.scene_threshold, args.max_frames)
        print(f"[+] 抽帧 {len(frames)} 张 -> {workdir}")
        if info.get("has_audio") and not args.no_transcribe:
            wav = extract_audio(ff, args.video, workdir)
            if wav:
                segs = transcribe(wav, args.whisper_model)
                if segs is None:
                    unknown.append("未安装 whisper，语音未转写")
                    print("[!] 未安装 whisper（pip install faster-whisper），跳过转写")
                else:
                    print(f"[+] 转写 {len(segs)} 段")
            else:
                unknown.append("音频抽取失败")
        elif not info.get("has_audio"):
            unknown.append("原片无音轨")

    dur = info.get("duration_sec") or 0
    lines = [s["text"] for s in (segs or []) if s.get("text")]
    full_text = " ".join(lines)
    hook_text = None
    if segs:
        first = [s for s in segs if s["start"] < 3.0]
        hook_text = " ".join(s["text"] for s in first).strip() or (segs[0]["text"] if segs else None)
    if not hook_text:
        unknown.append("钩子文案（需人工逐字填写 0-3s 原话）")

    chars = len(re.sub(r"\s", "", full_text)) if full_text else None
    cpm = round(chars / dur * 60, 1) if (chars and dur) else None
    line_len_avg = round(sum(len(l) for l in lines) / len(lines), 1) if lines else None

    dna = {
        "ref": {
            "video": os.path.abspath(args.video),
            "platform": None,
            "account": None,
            "publish_date": None,
            "likes": None,
            "duration_sec": dur or None,
            "resolution": f"{info['width']}x{info['height']}" if info.get("width") else None,
            "fps": info.get("fps"),
            "frames_dir": workdir if frames else None,
            "frame_count": len(frames) or None,
        },
        "hook": {
            "text": hook_text,
            "type": guess_hook_type(hook_text, has_action=bool(frames)),
            "type_confidence": "auto-guess",
            "visual": None,
            "popup_text": None,
            "sfx": None,
        },
        "beats": [],
        "pacing": {
            "avg_shot_sec": round(dur / len(frames), 2) if (dur and frames) else None,
            "speech_rate_cpm": cpm,
            "cut_on_beat": None,
            "speed_ramp": None,
        },
        "visual": {
            "shot_sizes": [],
            "lighting": None,
            "color_temp": None,
            "background": None,
            "overlays": [],
            "style_notes": None,
        },
        "audio": {
            "bgm": None,
            "bpm": None,
            "sfx_points": [],
            "voice_processing": None,
        },
        "copy": {
            "lines": lines or [],
            "segments": segs or [],
            "full_text": full_text or None,
            "line_len_avg": line_len_avg,
            "sentence_style": None,
        },
        "density": {
            "points_per_5s": None,
            "removable_sections": [],
        },
        "conversion": {
            "cta": None,
            "cta_position": None,
            "pinned_comment": None,
            "series_hook": None,
        },
        "replicate_params": {
            "hook_sec": 3,
            "total_sec": dur or None,
            "shot_count": len(frames) or None,
            "beats_ratio": [],
        },
        "unknown": unknown,
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(dna, f, ensure_ascii=False, indent=2)

    print(f"[OK] 已写出 {args.output}")
    print(f"    待人工补齐: {', '.join(unknown) if unknown else '无'}")
    print(f"    抽帧目录: {workdir}")
    print("    下一步: 打开抽帧逐张看，把 beats / visual / audio / conversion 补全（见 references/01-deconstruct.md）")


if __name__ == "__main__":
    main()