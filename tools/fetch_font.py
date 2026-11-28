#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从小米官方地址获取 MiSans 字体（简体中文字体，免费商用）。

MiSans 的《MiSans 字体知识产权许可协议》不允许把字库文件本身再分发，所以
补丁包不直接附带 ttf；首次使用时运行本脚本，从 hyperos.mi.com 官方地址下载
MiSans 字体包，解出 MiSans-Regular.ttf 放进 data/。

用法：
    python tools/fetch_font.py                 # 下载并安装到 data/
    python tools/fetch_font.py --zip ~/MiSans.zip   # 使用已下载的官方 zip
    python tools/fetch_font.py --check         # 只检查 data/ 里是否已有可用字体
"""

import argparse
import hashlib
import os
import sys
import tempfile
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
FONT_NAME = "MiSans-Regular.ttf"
FONT_SHA256 = "9c120f0a849bc0aa5048daae2a3c0f6eecd828b5b33fce682a9622833f5feea6"

FONT_ZIP_URL = "https://hyperos.mi.com/font-download/MiSans.zip"
LICENSE_URL = "https://hyperos.mi.com/font-download/MiSans%E5%AD%97%E4%BD%93%E7%9F%A5%E8%AF%86%E4%BA%A7%E6%9D%83%E8%AE%B8%E5%8F%AF%E5%8D%8F%E8%AE%AE.pdf"
LICENSE_NAME = "MiSans字体知识产权许可协议.pdf"
ZIP_INNER_PATH = "MiSans/ttf/MiSans-Regular.ttf"


def sha256_of(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_existing() -> bool:
    path = os.path.join(DATA_DIR, FONT_NAME)
    if not os.path.exists(path):
        print(f"[缺少] {path}")
        return False
    digest = sha256_of(path)
    size = os.path.getsize(path)
    print(f"[已存在] {path}（{size} 字节，sha256 {digest[:16]}…）")
    if digest != FONT_SHA256:
        print("[警告] 校验值与官方版本不一致；若字体来源可靠可忽略。")
    return True


def install_from_zip(zip_path: str):
    with zipfile.ZipFile(zip_path) as zf:
        try:
            data = zf.read(ZIP_INNER_PATH)
        except KeyError:
            candidates = [n for n in zf.namelist() if os.path.basename(n).lower() == FONT_NAME.lower()]
            if not candidates:
                raise SystemExit(f"[错误] 压缩包里找不到 {FONT_NAME}")
            data = zf.read(candidates[0])
    out = os.path.join(DATA_DIR, FONT_NAME)
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    print(f"[完成] 已写入 {out}（{len(data)} 字节）")


def download_and_install():
    os.makedirs(DATA_DIR, exist_ok=True)
    print(f"正在从官方地址下载 MiSans（约 220 MB）：{FONT_ZIP_URL}")
    tmp = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
    tmp.close()
    try:
        with urllib.request.urlopen(FONT_ZIP_URL) as resp, open(tmp.name, "wb") as f:
            total = int(resp.headers.get("Content-Length") or 0)
            done = 0
            while True:
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                if total:
                    print(f"\r  下载中：[{done*100//total:3d}%] {done/1048576:.1f}/{total/1048576:.1f} MB", end="", flush=True)
        print()
        install_from_zip(tmp.name)
    finally:
        os.unlink(tmp.name)

    lic_path = os.path.join(DATA_DIR, LICENSE_NAME)
    if not os.path.exists(lic_path):
        try:
            urllib.request.urlretrieve(LICENSE_URL, lic_path)
            print(f"[完成] 已保存许可协议：{lic_path}")
        except Exception as e:
            print(f"[警告] 许可协议下载失败（{e}），请手动从 {LICENSE_URL} 获取。")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--zip", default="", help="已下载的官方 MiSans.zip 路径")
    ap.add_argument("--check", action="store_true", help="只检查现有字体")
    args = ap.parse_args()

    if args.check:
        return 0 if check_existing() else 1
    if args.zip:
        install_from_zip(args.zip)
    else:
        download_and_install()

    print("\n下一步：python patcher_gui.py --cli --game \"<游戏文件夹>\"")
    return 0


if __name__ == "__main__":
    sys.exit(main())
