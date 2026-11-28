#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用官方简体中文资源校正/替换机翻译文。

官方中文版（Unity Addressables + Localization 的构建）里有三条稳定的中文来源：

1. 本地化字符串表：`localization-string-tables-japanese(ja)` 与
   `localization-string-tables-chinese(simplified)(zh-cn)` 用相同 m_Id 对应，
   日文文本 → 官方简体文本，用于 UI、道具名等短字符串。
2. 本地化文本资源：`localization-assets-chinese(simplified)(zh-cn)` 里的
   `xxx_CN` TextAsset 与日文版同名 JSON 结构一致，用于 JSON 剧本。
3. ScriptAsset 对齐：官方中文包内含中文化的对话脚本资源，其 path_id、资源名与
   日文版一致，按「path_id + 资源名 + 命令名」定位后逐条读取中文文本。

脚本会把官方中文写回 translations_zh_cn.json：能对上官方文本的条目用官方译法，
其余保留现有译文。需要官方中文 aa 目录（不含游戏本体，脚本只读不写）。

用法：
    python tools/apply_official_zh.py --official-aa /path/to/官方中文/aa
    python tools/apply_official_zh.py --official-aa ... --dry-run   # 只统计不写文件
"""

import argparse
import collections
import json
import os
import re
import sys

import opencc
import UnityPy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRIES = os.path.join(ROOT, "data", "extracted_entries.json")
TRANS = os.path.join(ROOT, "data", "translations_zh_cn.json")

# 注意：U+30FB（・）是片假名中点，MiSans 未收录，但不算「日文残留」
KANA = re.compile(r"[\u3040-\u309f\u30a0-\u30fa\u30fd-\u30ff]")
TAG = re.compile(r"<[^<>]+>")
HEART = '<sprite name="heart">'
T2S = opencc.OpenCC("t2s")

STRING_TABLE_JA = "localization-string-tables-japanese(ja)_assets_all.bundle"
STRING_TABLE_ZH = "localization-string-tables-chinese(simplified)(zh-cn)_assets_all.bundle"
ASSETS_ZH = "localization-assets-chinese(simplified)(zh-cn)_assets_all.bundle"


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


def normalize(text: str) -> str:
    """统一官方文本里的符号：♥/❤ → 游戏 sprite 标签，♪ → 全角波浪，・ → 间隔号。"""
    if len(text) > 1000:  # TMP 字符集定义等数据不处理
        return text
    text = text.replace("\u2665", HEART).replace("\u2764", HEART)
    text = text.replace("\u266a\u301c", "\u301c").replace("\u301c\u266a", "\u301c")
    text = text.replace("\u266a", "\uff5e")
    text = text.replace("\u30fb", "\u00b7")  # MiSans 未收录 ・
    text = text.replace("\U0002b689", "\u9cca")  # 𫚉 → 鳐
    if T2S.convert(text) != text:
        text = T2S.convert(text)  # 官方个别词条仍带繁体/异体字
    return text


def load_string_table(path):
    env = UnityPy.load(path)
    for o in env.objects:
        if o.type.name == "MonoBehaviour" and o.serialized_type and o.serialized_type.nodes:
            tree = o.read_typetree()
            if "m_TableData" in tree:
                return {r["m_Id"]: r["m_Localized"] for r in tree["m_TableData"]}
    return {}


def load_localized_assets(path):
    out = {}
    env = UnityPy.load(path)
    for o in env.objects:
        if o.type.name == "TextAsset":
            d = o.read()
            raw = d.m_Script if isinstance(d.m_Script, str) else d.m_Script.decode("utf-8", "ignore")
            try:
                out[d.m_Name] = json.loads(raw)
            except Exception:
                pass
    return out


def iter_bundles(aa_dir):
    for sub in ("StandaloneWindows64", os.path.join("DLC1", "StandaloneWindows64"),
                os.path.join("DLC2", "StandaloneWindows64")):
        folder = os.path.join(aa_dir, sub)
        if not os.path.isdir(folder):
            continue
        for fn in sorted(os.listdir(folder)):
            if fn.endswith(".bundle"):
                yield os.path.join(folder, fn)


def scan_official(aa_dir, entries):
    """一趟扫描：取出所有能对上的官方文本，并按 bundle 统计语言。"""
    by_pid = collections.defaultdict(list)
    for i, e in enumerate(entries):
        by_pid[e["path_id"]].append(i)

    texts = {}  # (entry, bundle) -> (name, text, cmd_ok)
    for path in iter_bundles(aa_dir):
        try:
            env = UnityPy.load(path)
        except Exception:
            continue
        rel = os.path.relpath(path, aa_dir)
        for obj in env.objects:
            idxs = by_pid.get(obj.path_id)
            if not idxs:
                continue
            try:
                if obj.type.name == "MonoBehaviour":
                    if not (obj.serialized_type and obj.serialized_type.nodes):
                        continue
                    tree = obj.read_typetree()
                    name = tree.get("m_Name", "")
                    cmds = tree.get("m_commandDatas")
                    for i in idxs:
                        e = entries[i]
                        if e["obj_type"] != "MonoBehaviour":
                            continue
                        v = get_nested(tree, e["field_path"])
                        if not isinstance(v, str):
                            continue
                        cmd_ok = None
                        if isinstance(cmds, list) and e["field_path"][:1] == ["m_commandDatas"]:
                            ci = e["field_path"][1]
                            if isinstance(ci, int) and 0 <= ci < len(cmds):
                                toks = cmds[ci].get("tokens", [])
                                cmd_ok = bool(toks) and toks[0].get("Literal") == e.get("cmd")
                        texts[(i, rel)] = (name, v, cmd_ok)
                elif obj.type.name == "TextAsset":
                    d = obj.read()
                    name = getattr(d, "m_Name", "")
                    raw = d.m_Script if isinstance(d.m_Script, str) else d.m_Script.decode("utf-8", "ignore")
                    try:
                        data = json.loads(raw)
                    except Exception:
                        continue
                    for i in idxs:
                        e = entries[i]
                        if e["obj_type"] == "MonoBehaviour":
                            continue
                        v = get_nested(data, e["field_path"])
                        if isinstance(v, str):
                            texts[(i, rel)] = (name, v, None)
            except Exception:
                continue
        del env
    return texts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--official-aa", required=True, help="官方简体中文版的 aa 目录")
    ap.add_argument("--dry-run", action="store_true", help="只输出统计，不写回 translations_zh_cn.json")
    args = ap.parse_args()

    entries = json.load(open(ENTRIES, encoding="utf-8"))
    trans = json.load(open(TRANS, encoding="utf-8"))

    # 渠道 1：字符串表
    ja_tbl = load_string_table(os.path.join(args.official_aa, "StandaloneWindows64", STRING_TABLE_JA))
    zh_tbl = load_string_table(os.path.join(args.official_aa, "StandaloneWindows64", STRING_TABLE_ZH))
    table_map = {v: zh_tbl[k] for k, v in ja_tbl.items() if k in zh_tbl}
    del ja_tbl, zh_tbl

    # 渠道 2：本地化 JSON 资源（xxx_CN）
    zh_assets = load_localized_assets(os.path.join(args.official_aa, "StandaloneWindows64", ASSETS_ZH))
    zh_json = {n[:-3]: v for n, v in zh_assets.items() if n.endswith("_CN")}
    del zh_assets

    # 渠道 3：ScriptAsset 对齐
    print("正在扫描官方资源（只读，约需 1~3 分钟）…", flush=True)
    hits = scan_official(args.official_aa, entries)

    lang = collections.defaultdict(collections.Counter)
    for (i, b), rec in hits.items():
        t = rec[1]
        if KANA.search(normalize(t)):
            lang[b]["ja"] += 1
        elif re.search(r"[\u4e00-\u9fff]", t):
            lang[b]["zh"] += 1
        elif re.search(r"[A-Za-z]", t):
            lang[b]["en"] += 1
        else:
            lang[b]["other"] += 1
    lang = {b: max(c, key=c.get) for b, c in lang.items()}

    lookup = collections.defaultdict(dict)
    for (i, b), rec in hits.items():
        lookup[(i, b)][rec[0]] = rec
    entry_bundles = collections.defaultdict(set)
    for (i, b) in hits:
        entry_bundles[i].add(b)

    groups = collections.defaultdict(list)
    for i, e in enumerate(entries):
        if e["class_name"] == "ScriptAsset":
            groups[(e["bundle"], e["path_id"])].append(i)

    script_text = {}
    for (B, pid), idxs in groups.items():
        n = len(idxs)
        bundles = set().union(*(entry_bundles[i] for i in idxs)) if idxs else set()
        scored = []
        for b in bundles:
            if lang.get(b) != "zh":
                continue
            covered = 0
            texts = []
            for i in idxs:
                rec = lookup.get((i, b), {}).get(entries[i]["asset_name"])
                if rec is None or rec[2] is not True:
                    continue
                t = rec[1]
                if not t.strip() or t == entries[i]["text"] or KANA.search(normalize(t)):
                    continue
                covered += 1
                texts.append((i, t))
            if covered:
                scored.append((covered, b, texts))
        if not scored:
            continue
        scored.sort(key=lambda x: -x[0])
        covered, b, texts = scored[0]
        if covered < max(1, int(0.9 * n)):
            continue
        conflict = False
        for cov2, b2, texts2 in scored[1:]:
            if cov2 != covered:
                continue
            m2 = dict(texts2)
            if any(i in m2 and m2[i] != t for i, t in texts):
                conflict = True
                break
        if conflict:
            continue
        for i, t in texts:
            script_text[i] = t

    # 合并
    votes = collections.defaultdict(collections.Counter)
    channel = collections.Counter()
    by_top = collections.Counter()
    for i, e in enumerate(entries):
        t = None
        ch = None
        if e["text"] in table_map and table_map[e["text"]].strip():
            t, ch = table_map[e["text"]], "string_table"
        elif e["class_name"] == "TextAsset" and e["asset_name"] in zh_json:
            v = get_nested(zh_json[e["asset_name"]], e["field_path"])
            if isinstance(v, str) and v.strip() and v != e["text"] and not KANA.search(normalize(v)):
                t, ch = v, "textasset_cn"
        elif i in script_text:
            t, ch = script_text[i], "script_align"
        if t is None:
            continue
        t = normalize(t.replace("\r\n", "\n").strip())
        if not t or t == e["text"] or KANA.search(t):
            continue
        if sorted(TAG.findall(e["text"])) != sorted(TAG.findall(t)):
            continue
        votes[e["text"]][t] += 1
        channel[ch] += 1
        top = e["bundle"].split("\\")[0]
        by_top[(top, ch)] += 1

    changed = 0
    for ja, cnt in votes.items():
        t = cnt.most_common(1)[0][0]
        if trans.get(ja) != t:
            changed += 1
        trans[ja] = t

    print(f"官方文本覆盖条目：{sum(sum(c.values()) for c in votes.values())}（字符串表 {channel['string_table']}，"
          f"JSON 资源 {channel['textasset_cn']}，脚本对齐 {channel['script_align']}）")
    print(f"替换的译文条数：{changed} / {len(trans)}")

    if args.dry_run:
        print("--dry-run：未写入文件。")
        return 0

    stats = {
        "official_entries": sum(sum(c.values()) for c in votes.values()),
        "channels": dict(channel),
        "by_top_and_channel": {f"{k[0]}|{k[1]}": v for k, v in sorted(by_top.items())},
        "keys_with_official": len(votes),
        "keys_changed_vs_base": changed,
        "keys_total": len(trans),
    }
    with open(os.path.join(ROOT, "data", "official_alignment_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    print("统计已写入 data/official_alignment_stats.json")

    with open(TRANS, "w", encoding="utf-8") as f:
        json.dump(trans, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"已写入 {TRANS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
