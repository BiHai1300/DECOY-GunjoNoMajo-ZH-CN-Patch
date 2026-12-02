#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""打包发布用的补丁压缩包（不含 MiSans 字体，符合字体许可协议）。

用法：
    python tools/build_release.py                # 输出到 ../dist/
    python tools/build_release.py --out ~/dist

包内包含安装器、简体译文、补丁数据、工具脚本、许可协议 PDF；
字体需使用者运行 tools/fetch_font.py 自行获取。
"""

import argparse
import hashlib
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = "v1.5"
ZIP_BASENAME = f"DECOY_GunjoNoMajo_ZH_CN_Patch_{VERSION}.zip"

INCLUDE = [
    "patcher_gui.py",
    "README.md",
    "LICENSE",
    "requirements.txt",
    ".gitignore",
    "一键安装.bat",
    "一键安装.sh",
    "data/extracted_entries.json",
    "data/extracted_entries_302.json",
    "data/manual_zh_302.json",
    "data/translations_zh_cn.json",
    "data/translations_zh_tw.json",
    "data/official_alignment_stats.json",
    "data/MiSans字体知识产权许可协议.pdf",
    "tools/convert_translations.py",
    "tools/fetch_font.py",
    "tools/verify_patch.py",
    "tools/apply_official_zh.py",
    "tools/build_release.py",
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(ROOT), "dist"))
    args = ap.parse_args()

    missing = [p for p in INCLUDE if not os.path.exists(os.path.join(ROOT, p))]
    if missing:
        print("[错误] 缺少以下文件，无法打包：", file=sys.stderr)
        for p in missing:
            print("  -", p, file=sys.stderr)
        return 1

    os.makedirs(args.out, exist_ok=True)
    out_path = os.path.join(args.out, ZIP_BASENAME)
    folder = os.path.splitext(ZIP_BASENAME)[0]
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in INCLUDE:
            src = os.path.join(ROOT, rel)
            arc = f"{folder}/{rel}".replace(os.sep, "/")
            info = zipfile.ZipInfo.from_file(src, arc)
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(src, "rb") as f:
                zf.writestr(info, f.read())

    digest = hashlib.sha256()
    with open(out_path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    print(f"[完成] {out_path}")
    print(f"  大小：{os.path.getsize(out_path) / 1048576:.1f} MB")
    print(f"  SHA-256：{digest.hexdigest()}")
    print("  提示：压缩包不含 MiSans 字体，使用者需先运行 tools/fetch_font.py。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
