#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验简体中文补丁是否已正确写入游戏 AssetBundle。

逐条比对 data/extracted_entries.json 记录的文本位置，判断当前 bundle 里的文本
是否已经等于简体译文；同时检查两颗字体资源是否已替换为 data/MiSans-Regular.ttf、
动态 SDF 图集是否已清空。

注意：同一个 bundle 里可能存在 path_id 相同的不同对象，因此判定标准是
「该 path_id 下至少有一个对象在对应字段上等于译文」，而不是逐个对象计数。

用法：
    python tools/verify_patch.py --game "D:\\Game\\DECOY群青の魔女"
    python tools/verify_patch.py --game .            # 就地校验

退出码：0 全部通过；1 存在异常；2 找不到游戏目录。
"""

import argparse
import json
import os
from collections import defaultdict

import UnityPy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME_DATA_NAME = "DECOY群青の魔女_Data"
FONT_FILE_NAME = "MiSans-Regular.ttf"
# 会被补丁替换的字体资源（bundle -> 字体资源名）
FONT_BUNDLES = {
    os.path.join("StandaloneWindows64", "3dab862a45103e654e038d30e913c01e.bundle"): ["Corporate-Mincho-ver2"],
    os.path.join("StandaloneWindows64", "85bf13179bb6b147134bc8a1540a9b1d.bundle"): ["Honoka_Shin_Mincho_L"],
}
# 需要清空动态 SDF 图集的 bundle
ATLAS_BUNDLES = {
    os.path.join("StandaloneWindows64", "3dab862a45103e654e038d30e913c01e.bundle"),
    os.path.join("StandaloneWindows64", "7d1fbb8bac9eb574f5f021e9c38ee832.bundle"),
}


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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", required=True, help="游戏文件夹路径")
    ap.add_argument(
        "--allow-missing-bundles",
        action="store_true",
        help="只校验存在的 bundle（用于部分文件拷贝出来的测试目录）",
    )
    args = ap.parse_args()

    data_dir = os.path.join(ROOT, "data")
    with open(os.path.join(data_dir, "extracted_entries.json"), encoding="utf-8") as f:
        entries = json.load(f)
    with open(os.path.join(data_dir, "translations_zh_cn.json"), encoding="utf-8") as f:
        trans = json.load(f)
    with open(os.path.join(data_dir, FONT_FILE_NAME), "rb") as f:
        font_size = len(f.read())

    aa_dir = os.path.join(args.game, GAME_DATA_NAME, "StreamingAssets", "aa")
    if not os.path.isdir(aa_dir):
        print(f"[错误] 找不到 {aa_dir}")
        return 2

    by_bundle = defaultdict(list)
    for e in entries:
        by_bundle[e["bundle"]].append(e)

    matched = 0
    problems = []
    missing = 0

    for rel in sorted(by_bundle):
        norm = os.path.normpath(rel.replace("\\", os.sep))
        path = os.path.join(aa_dir, norm)
        if not os.path.exists(path):
            missing += 1
            continue

        items = by_bundle[rel]
        want_by_item = {i: trans.get(it["text"], it["text"]) for i, it in enumerate(items)}
        done = set()
        by_pid = defaultdict(list)
        for i, it in enumerate(items):
            by_pid[it["path_id"]].append(i)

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
                    if i in done or items[i]["obj_type"] != "MonoBehaviour":
                        continue
                    if get_nested(tree, items[i]["field_path"]) == want_by_item[i]:
                        done.add(i)
            else:
                if not any(items[i]["obj_type"] == "TextAsset_JSON" for i in idxs):
                    continue
                d = obj.read()
                raw = d.m_Script if isinstance(d.m_Script, str) else d.m_Script.decode("utf-8")
                jdata = json.loads(raw)
                for i in idxs:
                    if i in done or items[i]["obj_type"] != "TextAsset_JSON":
                        continue
                    if get_nested(jdata, items[i]["field_path"]) == want_by_item[i]:
                        done.add(i)

        matched += len(done)
        for i, it in enumerate(items):
            if i not in done:
                problems.append(f"{rel}: 未替换 {it['text'][:40]!r}")

    total = len(entries)
    bad = total - matched

    # 字体 bundle 不一定出现在文本清单里，单独检查
    font_ok = font_bad = 0
    for rel, names in sorted(FONT_BUNDLES.items()):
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
    for rel in sorted(ATLAS_BUNDLES):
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

    print(f"检查 bundle：存在 {len(by_bundle) - missing} / 记录 {len(by_bundle)}（缺失 {missing}）")
    print(f"文本条目：{total}，已替换 {matched}，异常 {bad}")
    print(f"字体资源：已替换 {font_ok}，仍为原版 {font_bad}")
    print(f"动态 SDF 图集：已清空 {atlas_ok}，未清空 {atlas_bad}")
    for p in problems[:20]:
        print("  !", p)
    if len(problems) > 20:
        print(f"  …… 另有 {len(problems)-20} 条异常")

    failed = bad > 0 or font_bad > 0 or atlas_bad > 0 or (missing > 0 and not args.allow_missing_bundles)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
