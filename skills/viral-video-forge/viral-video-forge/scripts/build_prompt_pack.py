#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_prompt_pack.py — 分镜表 → 多厂商提示词包

用法:
    python build_prompt_pack.py shotlist.json -o prompt_pack.json
    python build_prompt_pack.py shotlist.json -p seedance,kling,veo -o prompt_pack.json
    python build_prompt_pack.py shotlist.json --style "工厂车间,午后侧逆光" -o prompt_pack.json

说明: 本脚本产出的是「可直接改」的提示词骨架，五要素已按 Shot 字段铺好，
      风格/光线等需要主人补充的词通过 --style 注入。不做机器翻译，中文原样保留在 prompt_zh。
"""
import argparse
import json
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

PROVIDERS = {
    "seedance": {"model": "seedance-2.0-pro", "max_sec": 10, "native_audio": True, "onscreen_text": True},
    "kling": {"model": "kling-v2-6", "max_sec": 10, "native_audio": False, "onscreen_text": False},
    "veo": {"model": "veo-3.1", "max_sec": 8, "native_audio": True, "onscreen_text": True},
    "sora": {"model": "sora-2", "max_sec": 10, "native_audio": True, "onscreen_text": False},
    "ltx": {"model": "ltx-2.3", "max_sec": 6, "native_audio": False, "onscreen_text": False},
    "pika": {"model": "pika-h3-flex", "max_sec": 15, "native_audio": True, "onscreen_text": False},
    "minimax": {"model": "minimax-h3", "max_sec": 15, "native_audio": False, "onscreen_text": False},
}

SIZE_EN = {"全景": "wide shot", "中": "medium shot", "近": "medium close-up",
           "特写": "extreme close-up", "中·俯拍": "medium shot, high angle",
           "特写·慢放": "extreme close-up, slow motion", "空镜": "empty scene, no people"}
CAM_EN = {"固定": "static camera", "推": "slow push in", "拉": "slow pull out",
          "摇": "pan", "移": "tracking shot", "跟": "follow shot",
          "手持": "handheld, subtle breathing", "甩": "whip pan"}

NEG = "blurry, lowres, watermark, text artifacts, extra fingers, deformed face, jump cut artifacts"


def build_one(shot, provider, style, aspect):
    meta = PROVIDERS[provider]
    dur = round(float(shot["end"]) - float(shot["start"]), 2)
    dur = max(1.0, min(dur, meta["max_sec"]))
    size_en = SIZE_EN.get(shot.get("size", "中"), "medium shot")
    cam_en = CAM_EN.get(shot.get("camera") or "固定", "static camera")
    visual = (shot.get("visual") or "").strip()
    style_part = f" Visual style: {style}." if style else ""

    prompt_en = (
        f"{size_en}. {visual}."
        f" 9:16 vertical composition, subject centered in the lower third, "
        f"top 15% kept clean for captions.{style_part} {cam_en}, 35mm lens, natural motion."
    )
    prompt_zh = (
        f"{shot.get('size','中')}景。{visual}"
        f" 竖屏 9:16，主体居中偏下，顶部 15% 留字幕位。{' 风格：' + style + '。' if style else ''}"
        f"{shot.get('camera') or '固定'}机位。时长 {dur}s。"
    )

    rec = {
        "shot_no": str(shot.get("no")),
        "provider": provider,
        "model": meta["model"],
        "mode": "image2video" if shot.get("first_frame") else "text2video",
        "prompt_zh": prompt_zh,
        "prompt_en": prompt_en,
        "negative": NEG,
        "duration": dur,
        "aspect": aspect,
        "refs": shot.get("refs") or [],
        "params": {
            "generate_audio": bool(meta["native_audio"] and shot.get("audio") in ("口播", "配音")),
            "camera_control": shot.get("camera") or "固定",
            "onscreen_text": bool(meta["onscreen_text"]),
        },
        "line": shot.get("line"),
        "caption": shot.get("caption"),
    }
    if dur > float(shot["end"]) - float(shot["start"]):
        rec["warning"] = f"原始时长超过 {provider} 上限 {meta['max_sec']}s，已截断，请拆镜"
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shotlist")
    ap.add_argument("-o", "--output", default="prompt_pack.json")
    ap.add_argument("-p", "--providers", default="seedance,kling,veo",
                    help="逗号分隔，可选: " + ",".join(PROVIDERS))
    ap.add_argument("--style", default="", help="视觉风格补充词，如 '工厂车间,午后侧逆光,冷灰调'")
    args = ap.parse_args()

    with open(args.shotlist, encoding="utf-8") as f:
        data = json.load(f)
    shots = data.get("shots") or []
    if not shots:
        raise SystemExit("[x] shotlist 里没有 shots")

    plist = [p.strip() for p in args.providers.split(",") if p.strip()]
    bad = [p for p in plist if p not in PROVIDERS]
    if bad:
        raise SystemExit(f"[x] 未知 provider: {bad}；可选 {list(PROVIDERS)}")

    aspect = data.get("aspect", "9:16")
    pack = {
        "title": data.get("title"),
        "duration_sec": data.get("duration_sec"),
        "aspect": aspect,
        "resolution": data.get("resolution", "1080x1920"),
        "style": args.style or None,
        "source_shotlist": args.shotlist,
        "shots": [],
    }
    for s in shots:
        for p in plist:
            pack["shots"].append(build_one(s, p, args.style, aspect))

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(pack, f, ensure_ascii=False, indent=2)

    n = len(pack["shots"])
    warn = sum(1 for r in pack["shots"] if r.get("warning"))
    print(f"[OK] {args.output}：{len(shots)} 镜 × {len(plist)} 厂商 = {n} 条提示词")
    if warn:
        print(f"[!] {warn} 条因超时长被截断，建议拆镜")


if __name__ == "__main__":
    main()