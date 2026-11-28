#!/usr/bin/env python3
"""把上游繁中翻译表转换为简体中文翻译表。

上游流程：日文原文 -> SakuraLLM 翻译 -> OpenCC (s2twp) 台湾繁中。
本脚本执行反向转换：OpenCC (tw2sp) 台湾繁中 -> 大陆简体（含用语转换，
如「網路→网络」「影片→视频」「預設→默认」）。

用法：
    python tools/convert_translations.py \
        --input  ../repo/data/translations_zh_tw.json \
        --output data/translations_zh_cn.json

依赖：opencc (`pip install opencc`)。
"""

import argparse
import json
import re
import sys

import opencc

# 富文本标签（Unity / TextMeshPro），必须在转换前后完全一致
TAG_RE = re.compile(r"<[^<>]+>")

# MiSans（简中字库）缺少下列字符，替换为字形、语义最接近且 MiSans 确实收录的字符：
#   U+30FB 片假名中点「・」（MiSans 未收录）-> U+00B7 间隔号「·」
#   U+266A 音符「♪」（MiSans 未收录）-> 全角波浪「～」；「♪～」合并为「～」
#   U+2B689 「𫚉」（扩展区汉字，MiSans 未收录）-> 「鳐」，该处本义即鳐鱼
FONT_SUBSTITUTIONS = {
    "・": "·",
    "♫": "～",
    "♪": "～",
    "𫚉": "鳐",
}

# 音符后面常紧跟「～」，替换后避免出现「～～」这种替身痕迹
MUSIC_NOTE_MERGE = [("♪～", "～"), ("～♪", "～")]


def substitute_unsupported(text: str, counts: dict) -> str:
    for src, dst in MUSIC_NOTE_MERGE:
        if src in text:
            text = text.replace(src, dst)
    for src, dst in FONT_SUBSTITUTIONS.items():
        if src in text:
            counts[src] = counts.get(src, 0) + text.count(src)
            text = text.replace(src, dst)
    return text


def load_font_charset_texts(entries_path: str) -> set[str]:
    """找出 TMP 字体资产里的字符集定义文本（m_CreationSettings.characterSequence）。

    这类文本不是剧情台词，而是字体图集要烘焙的 Unicode 字符序列；繁中补丁的
    s2twp 曾把它一并转了，这里保持原样，避免字符集被改写。
    """
    with open(entries_path, encoding="utf-8") as f:
        entries = json.load(f)
    return {
        e["text"]
        for e in entries
        if e.get("class_name") == "TMPro.TMP_FontAsset"
        and e.get("field_path", [])[-1:] == ["characterSequence"]
    }


def convert_map(
    src: dict, converter: opencc.OpenCC, keep_as_is: set[str], sub_counts: dict
) -> tuple[dict, list[str], list[str]]:
    out = {}
    tag_mismatch = []
    preserved = []
    for ja, zh_tw in src.items():
        if ja in keep_as_is:
            out[ja] = ja
            preserved.append(ja)
            continue
        zh_cn = substitute_unsupported(converter.convert(zh_tw), sub_counts)
        if TAG_RE.findall(zh_tw) != TAG_RE.findall(zh_cn):
            tag_mismatch.append(ja)
        out[ja] = zh_cn
    return out, tag_mismatch, preserved


def stats(src: dict, dst: dict, preserved: list[str]) -> str:
    t2s_check = opencc.OpenCC("t2s")
    skip = set(preserved)
    leftover = [ja for ja, v in dst.items() if ja not in skip and t2s_check.convert(v) != v]
    same_as_ja = [ja for ja, v in dst.items() if ja not in skip and ja == v]
    changed = sum(1 for ja in src if src[ja] != dst[ja])
    return (
        f"条目数: {len(dst)}\n"
        f"字符/用语有变化: {changed}\n"
        f"原样保留（字体字符集）: {len(preserved)}\n"
        f"仍含繁体字形: {len(leftover)}\n"
        f"译文与日文原文完全相同: {len(same_as_ja)}"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True, help="上游 translations_zh_tw.json 路径")
    ap.add_argument("--output", required=True, help="输出的 translations_zh_cn.json 路径")
    ap.add_argument(
        "--entries",
        default="",
        help="extracted_entries.json 路径；提供时会原样保留字体的字符集定义文本",
    )
    args = ap.parse_args()

    with open(args.input, encoding="utf-8") as f:
        src = json.load(f)
    print(f"已读取 {len(src)} 条繁中译文：{args.input}")

    keep_as_is = load_font_charset_texts(args.entries) if args.entries else set()
    sub_counts: dict[str, int] = {}
    dst, tag_mismatch, preserved = convert_map(src, opencc.OpenCC("tw2sp"), keep_as_is, sub_counts)
    if sub_counts:
        detail = "、".join(f"{k}→{FONT_SUBSTITUTIONS[k]} ×{v}" for k, v in sub_counts.items())
        print(f"已替换 MiSans 缺字：{detail}")
    if preserved:
        print(f"已原样保留 {len(preserved)} 条字体字符集定义（characterSequence）")
    if tag_mismatch:
        print(f"[警告] {len(tag_mismatch)} 条译文富文本标签前后不一致，请人工检查：", file=sys.stderr)
        for ja in tag_mismatch[:10]:
            print(f"  - {ja}", file=sys.stderr)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(dst, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"已输出简体译文：{args.output}")
    print(stats(src, dst, preserved))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
