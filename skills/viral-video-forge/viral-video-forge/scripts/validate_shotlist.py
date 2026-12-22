#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""validate_shotlist.py — 校验分镜表结构、枚举、时间码

用法:
    python validate_shotlist.py shotlist.json
    python validate_shotlist.py shotlist.json --strict
"""
import argparse
import json
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

SIZES = {"全景", "中", "近", "特写", "中·俯拍", "特写·慢放", "空镜"}
AUDIOS = {"配音", "口播", "现场音", "空"}
CAMERAS = {"固定", "推", "拉", "摇", "移", "跟", "手持", "甩"}


def err(msgs, m):
    msgs.append(m)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shotlist")
    ap.add_argument("--strict", action="store_true", help="把 warning 当 error")
    args = ap.parse_args()

    with open(args.shotlist, encoding="utf-8") as f:
        data = json.load(f)

    errs, warns = [], []
    for k in ("title", "duration_sec", "shots"):
        if k not in data:
            err(errs, f"缺字段: {k}")
    shots = data.get("shots") or []
    if not isinstance(shots, list):
        err(errs, "shots 必须是数组")
        shots = []
    if not (4 <= len(shots) <= 7):
        warns.append(f"镜数 {len(shots)} 不在建议区间 4–7")

    prev_end = 0.0
    for i, s in enumerate(shots, 1):
        tag = f"shot[{i}]"
        for k in ("no", "start", "end", "size", "visual", "audio", "line", "caption"):
            if k not in s:
                err(errs, f"{tag} 缺字段 {k}")
        if s.get("size") not in SIZES:
            err(errs, f"{tag} size 非法: {s.get('size')}（可选 {'/'.join(sorted(SIZES))}）")
        if s.get("audio") not in AUDIOS:
            err(errs, f"{tag} audio 非法: {s.get('audio')}")
        cam = s.get("camera")
        if cam and cam not in CAMERAS:
            warns.append(f"{tag} camera 非标准值: {cam}")
        try:
            st, en = float(s["start"]), float(s["end"])
        except (KeyError, TypeError, ValueError):
            err(errs, f"{tag} start/end 非数字")
            continue
        if en <= st:
            err(errs, f"{tag} end({en}) 必须大于 start({st})")
        if abs(st - prev_end) > 1e-6:
            err(errs, f"{tag} 时间码不连续: 上一镜结束 {prev_end}，本镜开始 {st}")
        prev_end = en
        cap = str(s.get("caption") or "")
        for line in cap.split("\n"):
            if len(line) > 14:
                warns.append(f"{tag} 字幕行超 14 字: {line[:20]}…（{len(line)}字）")
        if str(s.get("no")) != str(i):
            warns.append(f"{tag} 镜号应为 {i}，实际 {s.get('no')}")

    total = data.get("duration_sec")
    if isinstance(total, (int, float)) and abs(prev_end - float(total)) > 1e-6:
        err(errs, f"时间码累计 {prev_end} ≠ duration_sec {total}")

    for m in errs:
        print(f"[x] {m}")
    for m in warns:
        print(f"[!] {m}")
    if not errs and not warns:
        print("[OK] 分镜表校验通过")
    elif not errs:
        print(f"[OK] 校验通过（{len(warns)} 条提醒）")
        if args.strict:
            sys.exit(1)
    else:
        print(f"[x] {len(errs)} 个错误，{len(warns)} 条提醒")
        sys.exit(1)


if __name__ == "__main__":
    main()