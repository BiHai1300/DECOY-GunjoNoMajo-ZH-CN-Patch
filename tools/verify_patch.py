#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验简体中文补丁是否已正确写入游戏 AssetBundle。

功能：
  * 按当前游戏目录自动判断版本（Ver.3.00 / 3.02），读取对应的文本位置数据；
  * 逐条检查 13,000+ 处文本是否已替换为译文；
  * 检查两颗字体是否替换为 MiSans、动态 SDF 图集是否清空；
  * 检查游戏内置官方简体中文表是否已补齐（3.02）。

用法：
    python tools/verify_patch.py --game "D:\\Game\\DECOY群青の魔女"
    python tools/verify_patch.py --game . --allow-missing-bundles   # 只校验部分拷贝

退出码：0 全部通过；1 存在异常；2 找不到游戏目录。
"""

import argparse
import json
import os

import opencc
import UnityPy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
GAME_DATA_NAME = "DECOY群青の魔女_Data"
FONT_FILE_NAME = "MiSans-Regular.ttf"

DATASETS = [
    ("3.02", "extracted_entries_302.json", os.path.join("StandaloneWindows64", "796a945dbc979d82dedd63f136f0a854.bundle")),
    ("3.00", "extracted_entries.json", os.path.join("StandaloneWindows64", "3dab862a45103e654e038d30e913c01e.bundle")),
]
FONT_BUNDLES = {
    os.path.join("StandaloneWindows64", "3dab862a45103e654e038d30e913c01e.bundle"): ["Corporate-Mincho-ver2"],
    os.path.join("StandaloneWindows64", "796a945dbc979d82dedd63f136f0a854.bundle"): ["Corporate-Mincho-ver2"],
    os.path.join("StandaloneWindows64", "85bf13179bb6b147134bc8a1540a9b1d.bundle"): ["Honoka_Shin_Mincho_L"],
}
ATLAS_BUNDLES = {
    os.path.join("StandaloneWindows64", "3dab862a45103e654e038d30e913c01e.bundle"),
    os.path.join("StandaloneWindows64", "796a945dbc979d82dedd63f136f0a854.bundle"),
    os.path.join("StandaloneWindows64", "7d1fbb8bac9eb574f5f021e9c38ee832.bundle"),
}
LOCALE_BUNDLES = [
    (
        os.path.join("StandaloneWindows64", "localization-string-tables-japanese(ja)_assets_all.bundle"),
        os.path.join("StandaloneWindows64", "localization-string-tables-chinese(simplified)(zh-hans)_assets_all.bundle"),
    ),
    (
        os.path.join("DLC1", "StandaloneWindows64", "localization-dlc1_assets_all.bundle"),
        os.path.join("DLC1", "StandaloneWindows64", "localization-dlc1_assets_all.bundle"),
    ),
    (
        os.path.join("DLC2", "StandaloneWindows64", "localization-dlc2_assets_all.bundle"),
        os.path.join("DLC2", "StandaloneWindows64", "localization-dlc2_assets_all.bundle"),
    ),
]


def get_nested(obj, keys):
    cur = obj
    for k in keys:
        if isinstance(cur, dict) and k in cur:
            cur = cur[k]
        elif isinstance(cur, list) and isinstance(k, int) and 0 <= k < len(cur):
            cur = cur[k]
        else:
            return None
    return cur


def detect_entries(aa_dir):
    best = None
    for version, fname, marker in DATASETS:
        path = os.path.join(DATA, fname)
        if not os.path.exists(path):
            continue
        entries = json.load(open(path, encoding="utf-8"))
        bundles = {e["bundle"] for e in entries}
        present = sum(1 for b in bundles if os.path.exists(os.path.join(aa_dir, os.path.normpath(b.replace("\\", os.sep)))))
        score = (1 if os.path.exists(os.path.join(aa_dir, marker)) else 0, present / max(len(bundles), 1))
        if best is None or score > best[0]:
            best = (score, version, entries, present, len(bundles))
    return best


def verify_text(aa_dir, entries, problems):
    ok = mismatch = missing = 0
    by_bundle = {}
    for e in entries:
        by_bundle.setdefault(e["bundle"], []).append(e)
    trans = json.load(open(os.path.join(DATA, "translations_zh_cn.json"), encoding="utf-8"))

    for rel in sorted(by_bundle):
        path = os.path.join(aa_dir, os.path.normpath(rel.replace("\\", os.sep)))
        if not os.path.exists(path):
            missing += 1
            continue
        items = by_bundle[rel]
        want = {i: trans.get(it["text"], it["text"]) for i, it in enumerate(items)}
        done = set()
        by_pid = {}
        for i, it in enumerate(items):
            by_pid.setdefault(it["path_id"], []).append(i)

        env = UnityPy.load(path)
        for obj in env.objects:
            idxs = by_pid.get(obj.path_id)
            if not idxs or obj.type.name not in ("MonoBehaviour", "TextAsset"):
                continue
            if obj.type.name == "MonoBehaviour":
                if not (obj.serialized_type and obj.serialized_type.nodes):
                    continue
                tree = obj.read_typetree()
                for i in idxs:
                    if i not in done and items[i]["obj_type"] == "MonoBehaviour":
                        if get_nested(tree, items[i]["field_path"]) == want[i]:
                            done.add(i)
            else:
                if not any(items[i]["obj_type"] == "TextAsset_JSON" for i in idxs):
                    continue
                d = obj.read()
                raw = d.m_Script if isinstance(d.m_Script, str) else d.m_Script.decode("utf-8", "ignore")
                data = json.loads(raw)
                for i in idxs:
                    if i not in done and items[i]["obj_type"] == "TextAsset_JSON":
                        if get_nested(data, items[i]["field_path"]) == want[i]:
                            done.add(i)
        ok += len(done)
        mismatch += len(items) - len(done)
        for i, it in enumerate(items):
            if i not in done and len(problems) < 20:
                problems.append(f"{rel}: 未替换 {it['text'][:30]!r}")
    return ok, mismatch, missing


def verify_fonts(aa_dir, problems):
    font_size = os.path.getsize(os.path.join(DATA, FONT_FILE_NAME))
    font_ok = font_bad = 0
    for rel, names in FONT_BUNDLES.items():
        path = os.path.join(aa_dir, rel)
        if not os.path.exists(path):
            continue
        env = UnityPy.load(path)
        for obj in env.objects:
            if obj.type.name != "Font":
                continue
            d = obj.read()
            if getattr(d, "m_Name", "") not in names:
                continue
            if len(bytes(d.m_FontData)) == font_size:
                font_ok += 1
            else:
                font_bad += 1
                problems.append(f"{rel}: 字体 {d.m_Name} 未替换")

    atlas_ok = atlas_bad = 0
    for rel in ATLAS_BUNDLES:
        path = os.path.join(aa_dir, rel)
        if not os.path.exists(path):
            continue
        env = UnityPy.load(path)
        for obj in env.objects:
            if obj.type.name != "MonoBehaviour" or not (obj.serialized_type and obj.serialized_type.nodes):
                continue
            tree = obj.read_typetree()
            if tree.get("m_AtlasPopulationMode") != 1:
                continue
            if tree.get("m_GlyphTable") or tree.get("m_CharacterTable"):
                atlas_bad += 1
                problems.append(f"{rel}: TMP 字体图集未清空")
            else:
                atlas_ok += 1
    return font_ok, font_bad, atlas_ok, atlas_bad


def get_table(env, code):
    for obj in env.objects:
        if obj.type.name != "MonoBehaviour" or not (obj.serialized_type and obj.serialized_type.nodes):
            continue
        tree = obj.read_typetree()
        if "m_TableData" not in tree or "m_LocaleId" not in tree:
            continue
        loc = tree["m_LocaleId"]
        if (loc.get("m_Code") if isinstance(loc, dict) else loc) == code:
            return {r["m_Id"]: r["m_Localized"] for r in tree["m_TableData"]}
    return None


T2S = opencc.OpenCC("t2s")
HEART = '<sprite name="heart">'


def _norm(text):
    """把官方表里的 ♪/♥/・/繁体 统一成补丁使用写法，便于比较。"""
    if len(text) > 1000:
        return text
    text = text.replace("\u2665", HEART).replace("\u2764", HEART)
    text = text.replace("\u266a", "\uff5e")
    text = text.replace("\u30fb", "\u00b7")
    if T2S.convert(text) != text:
        text = T2S.convert(text)
    return text.strip()


def verify_locales(aa_dir, problems):
    """检查本地化表：中文表是否补齐、日文表是否已换成中文。"""
    ja_total = ja_same = zh_missing = 0
    for ja_rel, zh_rel in LOCALE_BUNDLES:
        ja_path = os.path.join(aa_dir, ja_rel)
        zh_path = os.path.join(aa_dir, zh_rel)
        if not (os.path.exists(ja_path) and os.path.exists(zh_path)):
            continue
        ja = get_table(UnityPy.load(ja_path), "ja") or {}
        zh = get_table(UnityPy.load(zh_path), "zh-Hans") or {}
        missing = [i for i in ja if i not in zh or not zh[i].strip()]
        zh_missing += len(missing)
        if missing and len(problems) < 20:
            problems.append(f"{zh_rel}: 仍有 {len(missing)} 条官方中文表缺失")
        for mid, jtext in ja.items():
            if not jtext:
                continue
            ja_total += 1
            zv = zh.get(mid, "")
            if zv and _norm(jtext) == _norm(zv):
                ja_same += 1
    return ja_total, ja_same, zh_missing


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", required=True)
    ap.add_argument("--allow-missing-bundles", action="store_true")
    args = ap.parse_args()

    aa_dir = os.path.join(args.game, GAME_DATA_NAME, "StreamingAssets", "aa")
    if not os.path.isdir(aa_dir):
        print(f"[错误] 找不到 {aa_dir}")
        return 2

    detected = detect_entries(aa_dir)
    if detected is None:
        print("[错误] 找不到任何版本的文本位置数据")
        return 2
    _, version, entries, present, total = detected
    print(f"游戏版本：Ver.{version}（数据匹配 {present}/{total} 个包）")

    problems = []
    ok, mismatch, missing = verify_text(aa_dir, entries, problems)
    font_ok, font_bad, atlas_ok, atlas_bad = verify_fonts(aa_dir, problems)
    ja_total, ja_same, locale_missing = verify_locales(aa_dir, problems)

    print(f"检查 bundle：存在 {total - missing} / {total}（缺失 {missing}）")
    print(f"文本条目：{ok + mismatch}，已替换 {ok}，异常 {mismatch}")
    print(f"字体资源：已替换 {font_ok}，仍为原版 {font_bad}")
    print(f"动态 SDF 图集：已清空 {atlas_ok}，未清空 {atlas_bad}")
    print(f"本地化表：日文表已汉化 {ja_same} / {ja_total} 条，中文表仍缺失 {locale_missing} 条")
    for p in problems:
        print("  !", p)

    failed = mismatch > 0 or font_bad > 0 or atlas_bad > 0 or locale_missing > 0 or (missing > 0 and not args.allow_missing_bundles)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
