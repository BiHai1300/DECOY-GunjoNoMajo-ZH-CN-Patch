#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DECOY 群青の魔女 (Ver.3.00 DLC1+2) 简体中文化补丁安装器。

把 data/translations_zh_cn.json 里的简体译文写进游戏的 Unity AssetBundle，
并替换游戏内明体字体为 MiSans（含动态 SDF 图集重置），让简体中文正常显示。

用法：
    python patcher_gui.py                       # 交互模式
    python patcher_gui.py --cli --game "D:\\Game\\DECOY群青の魔女"
    python patcher_gui.py --cli --game "..." --restore

字体授权：MiSans 由小米科技提供，按《MiSans 字体知识产权许可协议》免费使用，
本补丁仅在安装时使用其字体文件，未做任何修改；协议随包附在
data/MiSans字体知识产权许可协议.pdf。
"""

import argparse
import gc
import json
import os
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import UnityPy
from UnityPy.helpers import TypeTreeHelper

# ---- 修复 UnityPy 在 ManagedReferencesRegistry（ref_type 为空）时的崩溃 ----
_orig_get_ref_type_node = TypeTreeHelper.get_ref_type_node


def _fixed_get_ref_type_node(ref_object, assetfile):
    typ = ref_object["type"]
    cls = typ["class"] if isinstance(typ, dict) else getattr(typ, "class")
    if cls == "":
        return None
    return _orig_get_ref_type_node(ref_object, assetfile)


TypeTreeHelper.get_ref_type_node = _fixed_get_ref_type_node

_orig_write_value = TypeTreeHelper.write_value


def _fixed_write_value(value, node, writer, config):
    if node.m_Type == "ReferencedObject":
        align = TypeTreeHelper.metaflag_is_aligned(node.m_MetaFlag)
        for child in node.m_Children:
            if child.m_Type == "ReferencedObjectData":
                ref_type_nodes = TypeTreeHelper.get_ref_type_node(value, config.assetsfile)
                if ref_type_nodes is None:
                    continue
                _fixed_write_value(value[child.m_Name], ref_type_nodes, writer, config)
            else:
                _fixed_write_value(value[child.m_Name], child, writer, config)
        if align:
            writer.align_stream()
        return
    return _orig_write_value(value, node, writer, config)


TypeTreeHelper.write_value = _fixed_write_value

APP_TITLE = "DECOY 群青の魔女 (Ver.3.00 / 3.02 DLC1+2) 简体中文化补丁 v1.6"
GAME_EXE_NAME = "DECOY群青の魔女.exe"
GAME_DATA_NAME = "DECOY群青の魔女_Data"
BACKUP_DIR_NAME = "_backup_jp_patch"
FONT_FILE_NAME = "MiSans-Regular.ttf"
# 超过该体积的 bundle 串行处理：这类包含大量贴图的包重新序列化时内存峰值可达数 GB
LARGE_BUNDLE_BYTES = 16 * 1024 * 1024
DEFAULT_JOBS = 4

# 游戏内两颗明体字体所在的 bundle（相对 aa 目录；3.00 与 3.02 的 hash 不同，两版都列上）
FONT_BUNDLES = {
    os.path.join("StandaloneWindows64", "3dab862a45103e654e038d30e913c01e.bundle"): ["Corporate-Mincho-ver2"],
    os.path.join("StandaloneWindows64", "796a945dbc979d82dedd63f136f0a854.bundle"): ["Corporate-Mincho-ver2"],
    os.path.join("StandaloneWindows64", "85bf13179bb6b147134bc8a1540a9b1d.bundle"): ["Honoka_Shin_Mincho_L"],
}
# 需要重置动态 SDF 图集（清理已烘焙字形）的 bundle
TMP_ATLAS_BUNDLES = [
    os.path.join("StandaloneWindows64", "3dab862a45103e654e038d30e913c01e.bundle"),
    os.path.join("StandaloneWindows64", "796a945dbc979d82dedd63f136f0a854.bundle"),
    os.path.join("StandaloneWindows64", "7d1fbb8bac9eb574f5f021e9c38ee832.bundle"),
]

# 各版本的文本位置数据：(版本号, 数据文件, 仅该版本存在的标记 bundle)
ENTRIES_DATASETS = [
    ("3.02", "extracted_entries_302.json", os.path.join("StandaloneWindows64", "796a945dbc979d82dedd63f136f0a854.bundle")),
    ("3.00", "extracted_entries.json", os.path.join("StandaloneWindows64", "3dab862a45103e654e038d30e913c01e.bundle")),
]

# IL2CPP 代码里的硬编码 UI 字符串（等字节长度替换，U+200B 补位以免改变长度）
METADATA_MAPPINGS = {
    "最大サイズ：{0}cm": "最大尺寸：\u200b{0}cm",
}
METADATA_REL = os.path.join("il2cpp_data", "Metadata", "global-metadata.dat")

# 官方简体中文的本地化表：主文本（ja/zh 分开两个 bundle）、DLC1、DLC2（同 bundle 内含 ja/zh）
LOCALE_TABLES = [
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


def get_base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def get_data_dir():
    base = get_base_dir()
    d = os.path.join(base, "data")
    if os.path.isdir(d):
        return d
    return base


def pick_folder(prompt="请选择包含 DECOY群青の魔女.exe 的游戏文件夹"):
    """Windows 用 PowerShell 打开文件夹选择框；Linux 下尝试 zenity / kdialog。"""
    if os.name == "nt":
        ps_script = (
            "Add-Type -AssemblyName System.Windows.Forms; "
            "$f = New-Object System.Windows.Forms.FolderBrowserDialog; "
            f"$f.Description = '{prompt}'; "
            "$f.UseDescriptionForTitle = $true; "
            "if ($f.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { "
            "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; "
            "Write-Output $f.SelectedPath }"
        )
        try:
            cp = subprocess.run(
                ["powershell", "-NoProfile", "-STA", "-Command", ps_script],
                capture_output=True, text=True, encoding="utf-8", errors="ignore",
            )
            path = cp.stdout.strip()
            if path:
                return path
        except Exception:
            pass
        return ""

    for cmd in (["zenity", "--file-selection", "--directory", f"--title={prompt}"],
                ["kdialog", "--getexistingdirectory", "."]):
        if shutil.which(cmd[0]):
            try:
                cp = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
                path = cp.stdout.strip()
                if path:
                    return path
            except Exception:
                continue
    return ""


def get_nested(obj, path_keys):
    cur = obj
    for k in path_keys:
        if isinstance(cur, dict) and k in cur:
            cur = cur[k]
        elif isinstance(cur, list) and isinstance(k, int) and 0 <= k < len(cur):
            cur = cur[k]
        else:
            return None
    return cur


def set_nested(obj, path_keys, value):
    cur = obj
    for k in path_keys[:-1]:
        cur = cur[k]
    cur[path_keys[-1]] = value


def backup_file(aa_dir, backup_aa_dir, rel_path):
    src = os.path.join(aa_dir, rel_path)
    bak = os.path.join(backup_aa_dir, rel_path)
    if os.path.exists(src) and not os.path.exists(bak):
        os.makedirs(os.path.dirname(bak), exist_ok=True)
        shutil.copy2(src, bak)


def patch_one_bundle(aa_dir, backup_aa_dir, do_backup, rel, items, trans_map):
    # 补丁数据里的路径用 Windows 反斜杠，跨平台运行时先统一成本机分隔符
    rel_norm = os.path.normpath(rel.replace("\\", os.sep))
    target_path = os.path.join(aa_dir, rel_norm)
    if not os.path.exists(target_path):
        return 0, f"跳过不存在的文件: {rel_norm}"

    if do_backup:
        backup_file(aa_dir, backup_aa_dir, rel_norm)

    bak_path = os.path.join(backup_aa_dir, rel_norm)
    src_path = bak_path if os.path.exists(bak_path) else target_path

    env = UnityPy.load(src_path)
    by_pid = defaultdict(list)
    for it in items:
        by_pid[it["path_id"]].append(it)

    modified = 0
    for obj in env.objects:
        if obj.path_id not in by_pid:
            continue
        entries = by_pid[obj.path_id]
        if obj.type.name == "MonoBehaviour":
            mb_entries = [it for it in entries if it["obj_type"] == "MonoBehaviour"]
            if not mb_entries or not (obj.serialized_type and obj.serialized_type.nodes):
                continue
            tree = obj.read_typetree()
            changed = False
            for it in mb_entries:
                if get_nested(tree, it["field_path"]) != it["text"]:
                    continue
                new_txt = trans_map.get(it["text"])
                if new_txt is not None and new_txt != it["text"]:
                    set_nested(tree, it["field_path"], new_txt)
                    changed = True
                    modified += 1
            if changed:
                obj.save_typetree(tree)
        elif obj.type.name == "TextAsset":
            ta_entries = [it for it in entries if it["obj_type"] == "TextAsset_JSON"]
            if not ta_entries:
                continue
            d = obj.read()
            raw_txt = d.m_Script if isinstance(d.m_Script, str) else d.m_Script.decode("utf-8")
            jdata = json.loads(raw_txt)
            changed = False
            for it in ta_entries:
                if get_nested(jdata, it["field_path"]) != it["text"]:
                    continue
                new_txt = trans_map.get(it["text"])
                if new_txt is not None and new_txt != it["text"]:
                    set_nested(jdata, it["field_path"], new_txt)
                    changed = True
                    modified += 1
            if changed:
                d.m_Script = json.dumps(jdata, ensure_ascii=False, indent=4)
                d.save()

    if modified:
        with open(target_path, "wb") as f:
            f.write(env.file.save(packer="lz4"))
    return modified, None


def patch_fonts(aa_dir, backup_aa_dir, do_backup, font_path):
    if not os.path.exists(font_path):
        print(f"[警告] 找不到字体文件 {font_path}，跳过字体替换。")
        return 0
    with open(font_path, "rb") as f:
        font_bytes = f.read()
    if not font_bytes:
        print(f"[警告] 字体文件为空 {font_path}，跳过字体替换。")
        return 0

    replaced = 0
    all_font_bundles = sorted(set(FONT_BUNDLES.keys()) | set(TMP_ATLAS_BUNDLES))
    for rel in all_font_bundles:
        target_b = os.path.join(aa_dir, rel)
        if not os.path.exists(target_b):
            continue
        if do_backup:
            backup_file(aa_dir, backup_aa_dir, rel)
        bak_b = os.path.join(backup_aa_dir, rel)
        src_b = bak_b if os.path.exists(bak_b) else target_b
        env = UnityPy.load(src_b)
        target_font_names = set(FONT_BUNDLES.get(rel, []))
        changed = False

        for obj in env.objects:
            if obj.type.name == "Font" and target_font_names:
                d = obj.read()
                if getattr(d, "m_Name", "") in target_font_names:
                    d.m_FontData = font_bytes
                    d.save()
                    changed = True
                    replaced += 1
            elif obj.type.name == "MonoBehaviour" and rel in TMP_ATLAS_BUNDLES:
                if obj.serialized_type and obj.serialized_type.nodes:
                    tree = obj.read_typetree()
                    if "m_AtlasPopulationMode" in tree and tree.get("m_AtlasPopulationMode") == 1:
                        w = tree.get("m_AtlasWidth", 4096)
                        h = tree.get("m_AtlasHeight", 4096)
                        tree["m_GlyphTable"] = []
                        tree["m_CharacterTable"] = []
                        tree["m_UsedGlyphRects"] = []
                        tree["m_FreeGlyphRects"] = [{"m_X": 0, "m_Y": 0, "m_Width": w - 1, "m_Height": h - 1}]
                        if "m_FontFeatureTable" in tree and isinstance(tree["m_FontFeatureTable"], dict):
                            if "m_GlyphPairAdjustmentRecords" in tree["m_FontFeatureTable"]:
                                tree["m_FontFeatureTable"]["m_GlyphPairAdjustmentRecords"] = []
                        obj.save_typetree(tree)
                        changed = True
            elif obj.type.name == "Texture2D" and rel in TMP_ATLAS_BUNDLES:
                if obj.serialized_type and obj.serialized_type.nodes:
                    tree = obj.read_typetree()
                    if "Atlas" in tree.get("m_Name", "") and "image data" in tree:
                        raw_img = tree["image data"]
                        tree["image data"] = bytes(len(raw_img))
                        obj.save_typetree(tree)
                        changed = True

        if changed:
            with open(target_b, "wb") as f:
                f.write(env.file.save(packer="lz4"))
            print(f"  已替换字体资源：{os.path.basename(rel)}")
    return replaced


def print_bar(cur, total):
    width = 30
    pct = cur / max(total, 1)
    filled = int(width * pct)
    bar = "#" * filled + "-" * (width - filled)
    print(f"\r  进度：[{bar}] {pct*100:5.1f}% ({cur}/{total})", end="", flush=True)


def detect_entries(aa_dir, data_dir):
    """按「数据里记录的 bundle 有多少还在游戏目录里」自动选择对应版本的数据。"""
    best = None
    for version, fname, marker in ENTRIES_DATASETS:
        path = os.path.join(data_dir, fname)
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8") as f:
            entries = json.load(f)
        bundles = {e["bundle"] for e in entries}
        present = sum(
            1 for b in bundles
            if os.path.exists(os.path.join(aa_dir, os.path.normpath(b.replace("\\", os.sep))))
        )
        has_marker = os.path.exists(os.path.join(aa_dir, marker))
        score = (1 if has_marker else 0, present / max(len(bundles), 1))
        if best is None or score > best[0]:
            best = (score, version, path, entries, present, len(bundles))
    return best


def get_string_table(env, code):
    """从 bundle 中取出指定 locale 的 Unity Localization StringTable。"""
    for obj in env.objects:
        if obj.type.name != "MonoBehaviour" or not (obj.serialized_type and obj.serialized_type.nodes):
            continue
        tree = obj.read_typetree()
        if "m_TableData" not in tree or "m_LocaleId" not in tree:
            continue
        loc = tree["m_LocaleId"]
        loc_code = loc.get("m_Code") if isinstance(loc, dict) else loc
        if loc_code == code:
            return obj, tree
    return None, None


def translate_ja_table(ja_tree, trans_map):
    """把日文本地化表的值改成中文：游戏不带语言切换时也能直接显示中文。"""
    n = 0
    for row in ja_tree["m_TableData"]:
        jtext = row.get("m_Localized", "")
        if not jtext:
            continue
        zh_text = trans_map.get(jtext) or trans_map.get(jtext.strip())
        if zh_text and zh_text != jtext:
            row["m_Localized"] = zh_text
            n += 1
    return n


def fill_zh_table(ja_map, zh_tree, trans_map):
    """补齐官方简体中文表：日文表里有、中文表缺的条目，用我们的译文填上。"""
    rows = {r["m_Id"]: r for r in zh_tree["m_TableData"]}
    added = 0
    for mid, jtext in ja_map.items():
        row = rows.get(mid)
        if row is not None and row.get("m_Localized", "").strip():
            continue
        zh_text = trans_map.get(jtext) or trans_map.get(jtext.strip())
        if not zh_text:
            continue
        if row is None:
            row = {"m_Id": mid, "m_Localized": zh_text, "m_Metadata": {"m_Items": []}}
            zh_tree["m_TableData"].append(row)
            rows[mid] = row
        else:
            row["m_Localized"] = zh_text
        added += 1
    return added


def patch_locale_pair(aa_dir, backup_aa_dir, do_backup, ja_rel, zh_rel, trans_map, patch_ja=True):
    ja_path = os.path.join(aa_dir, ja_rel)
    zh_path = os.path.join(aa_dir, zh_rel)
    if not (os.path.exists(ja_path) and os.path.exists(zh_path)):
        return 0, 0

    same_bundle = os.path.normpath(ja_rel) == os.path.normpath(zh_rel)
    if same_bundle:
        # DLC1 / DLC2：ja 与 zh 在同一个 bundle 里
        if do_backup:
            backup_file(aa_dir, backup_aa_dir, zh_rel)
        bak = os.path.join(backup_aa_dir, zh_rel)
        src = bak if os.path.exists(bak) else zh_path
        env = UnityPy.load(src)
        ja_obj, ja_tree = get_string_table(env, "ja")
        zh_obj, zh_tree = get_string_table(env, "zh-Hans")
        if ja_obj is None:
            del env
            return 0, 0
        ja_map = {r["m_Id"]: r.get("m_Localized", "") for r in ja_tree["m_TableData"]}
        n_ja = translate_ja_table(ja_tree, trans_map) if patch_ja else 0
        n_zh = fill_zh_table(ja_map, zh_tree, trans_map) if zh_obj is not None else 0
        if n_ja:
            ja_obj.save_typetree(ja_tree)
        if n_zh:
            zh_obj.save_typetree(zh_tree)
        if n_ja or n_zh:
            with open(zh_path, "wb") as f:
                f.write(env.file.save(packer="lz4"))
        del env
        gc.collect()
        return n_ja, n_zh

    # 主文本：ja、zh 分别在两个 bundle
    # 先读原始日文表（优先备份，保证拿到的是日文），再分别改日文表 / 补中文表
    bak_ja = os.path.join(backup_aa_dir, ja_rel)
    ja_src = bak_ja if os.path.exists(bak_ja) else ja_path
    ja_env = UnityPy.load(ja_src)
    ja_obj, ja_tree = get_string_table(ja_env, "ja")
    if ja_obj is None:
        del ja_env
        return 0, 0
    ja_map = {r["m_Id"]: r.get("m_Localized", "") for r in ja_tree["m_TableData"]}

    n_ja = 0
    if patch_ja:
        if do_backup:
            backup_file(aa_dir, backup_aa_dir, ja_rel)
        n_ja = translate_ja_table(ja_tree, trans_map)
        if n_ja:
            ja_obj.save_typetree(ja_tree)
            with open(ja_path, "wb") as f:
                f.write(ja_env.file.save(packer="lz4"))
    del ja_env
    gc.collect()

    if do_backup:
        backup_file(aa_dir, backup_aa_dir, zh_rel)
    bak_zh = os.path.join(backup_aa_dir, zh_rel)
    zh_src = bak_zh if os.path.exists(bak_zh) else zh_path
    zh_env = UnityPy.load(zh_src)
    zh_obj, zh_tree = get_string_table(zh_env, "zh-Hans")
    n_zh = 0
    if zh_obj is not None:
        rows = {r["m_Id"]: r for r in zh_tree["m_TableData"]}
        for mid, jtext in ja_map.items():
            row = rows.get(mid)
            if row is not None and row.get("m_Localized", "").strip():
                continue
            zh_text = trans_map.get(jtext) or trans_map.get(jtext.strip())
            if not zh_text:
                continue
            if row is None:
                row = {"m_Id": mid, "m_Localized": zh_text, "m_Metadata": {"m_Items": []}}
                zh_tree["m_TableData"].append(row)
                rows[mid] = row
            else:
                row["m_Localized"] = zh_text
            n_zh += 1
        if n_zh:
            zh_obj.save_typetree(zh_tree)
            with open(zh_path, "wb") as f:
                f.write(zh_env.file.save(packer="lz4"))
    del zh_env
    gc.collect()
    return n_ja, n_zh


def patch_localization(aa_dir, backup_aa_dir, do_backup, trans_map, patch_ja=True):
    total_ja = total_zh = 0
    for ja_rel, zh_rel in LOCALE_TABLES:
        n_ja, n_zh = patch_locale_pair(aa_dir, backup_aa_dir, do_backup, ja_rel, zh_rel, trans_map, patch_ja=patch_ja)
        if n_ja or n_zh:
            print(f"  本地化表 {os.path.basename(zh_rel)}：日文表汉化 {n_ja} 条，中文表补齐 {n_zh} 条")
        total_ja += n_ja
        total_zh += n_zh
    return total_ja, total_zh


def run_install(game_dir, replace_font=True, do_backup=True, font_path="", jobs=DEFAULT_JOBS, locales=True, patch_ja_table=True, metadata=True):
    t0 = time.time()
    aa_dir = os.path.join(game_dir, GAME_DATA_NAME, "StreamingAssets", "aa")
    if not os.path.isdir(aa_dir):
        raise FileNotFoundError(f"找不到游戏资源目录：{aa_dir}")

    data_dir = get_data_dir()
    trans_path = os.path.join(data_dir, "translations_zh_cn.json")
    font_path = font_path or os.path.join(data_dir, FONT_FILE_NAME)

    detected = detect_entries(aa_dir, data_dir)
    if detected is None:
        raise FileNotFoundError("找不到任何版本的文本位置数据（extracted_entries*.json）。")
    _, game_version, entries_path, entries, present, total = detected
    if not os.path.exists(trans_path):
        raise FileNotFoundError(f"缺少补丁数据文件：{trans_path}")
    for p in (trans_path,):
        if not os.path.exists(p):
            raise FileNotFoundError(f"缺少补丁数据文件：{p}")
    if replace_font and not os.path.exists(font_path):
        raise FileNotFoundError(
            f"缺少字体文件：{font_path}\n"
            "请先运行  python tools/fetch_font.py  从小米官方地址获取 MiSans，\n"
            "或手动把 MiSans-Regular.ttf 放进 data/ 目录。"
        )

    print(f"检测到游戏版本：Ver.{game_version}（{present}/{total} 个文本资源包匹配）")
    print("正在读取简体中文翻译数据…")
    with open(trans_path, "r", encoding="utf-8") as f:
        trans_map = json.load(f)
    print(f"  共 {len(trans_map)} 条简体译文，{len(entries)} 条待替换文本。")

    by_bundle = defaultdict(list)
    for e in entries:
        by_bundle[e["bundle"]].append(e)

    backup_aa_dir = os.path.join(game_dir, BACKUP_DIR_NAME, "aa")
    total_bundles = len(by_bundle)
    print(f"开始套用到 {total_bundles} 个 AssetBundle（自动备份：{'开启' if do_backup else '关闭'}）…")

    def bundle_size(rel):
        try:
            return os.path.getsize(os.path.join(aa_dir, os.path.normpath(rel.replace("\\", os.sep))))
        except OSError:
            return 0

    small = {rel: items for rel, items in by_bundle.items() if bundle_size(rel) <= LARGE_BUNDLE_BYTES}
    large = {rel: items for rel, items in by_bundle.items() if bundle_size(rel) > LARGE_BUNDLE_BYTES}

    done = 0
    total_mod = 0
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        futs = {
            ex.submit(patch_one_bundle, aa_dir, backup_aa_dir, do_backup, rel, items, trans_map): rel
            for rel, items in small.items()
        }
        for fut in as_completed(futs):
            mod, warn = fut.result()
            total_mod += mod
            done += 1
            if warn:
                print(f"\n  [提示] {warn}")
            if done % 15 == 0 or done == total_bundles:
                print_bar(done, total_bundles)

    # 大包逐个处理：一次只让一个数 GB 级的包驻留内存
    for rel, items in large.items():
        mod, warn = patch_one_bundle(aa_dir, backup_aa_dir, do_backup, rel, items, trans_map)
        total_mod += mod
        done += 1
        del mod
        gc.collect()
        if warn:
            print(f"\n  [提示] {warn}")
        if done % 15 == 0 or done == total_bundles or rel == next(reversed(large)):
            print_bar(done, total_bundles)
    print()
    print(f"文本套用完成！共更新 {total_mod} 处简体中文文本。")
    if total_mod == 0:
        print("[提示] 没有替换到任何文本：请确认游戏版本（Ver.3.00 / 3.02，含 DLC1+2），或先执行一次还原。")

    if replace_font:
        print("正在替换字体为 MiSans…")
        n = patch_fonts(aa_dir, backup_aa_dir, do_backup, font_path)
        print(f"  已处理 {n} 个字体资源。")

    if locales:
        print("正在汉化游戏内置本地化表…")
        n_ja, n_zh = patch_localization(aa_dir, backup_aa_dir, do_backup, trans_map, patch_ja=patch_ja_table)
        print(f"  共汉化日文表 {n_ja} 条，补齐中文表 {n_zh} 条。")

    if metadata:
        n_md = patch_metadata_literals(game_dir, do_backup)
        if n_md:
            print(f"  已替换 IL2CPP 代码内硬编码文本 {n_md} 处。")

    print(f"\n[完成] 简体中文补丁安装完成！（耗时 {time.time()-t0:.1f} 秒）")
    print(f"现在可以直接启动 {os.path.join(game_dir, GAME_EXE_NAME)} 游玩！")
    print("字体：MiSans（小米科技，MiSans 字体知识产权许可协议）")
    return total_mod


def patch_metadata_literals(game_dir, do_backup=True):
    """替换 IL2CPP 代码中硬编码的 UI 字符串（等字节长度，原位替换）。"""
    path = os.path.join(game_dir, GAME_DATA_NAME, METADATA_REL)
    if not os.path.exists(path):
        return 0
    with open(path, "rb") as f:
        data = bytearray(f.read())
    total = 0
    changed = False
    for src, dst in METADATA_MAPPINGS.items():
        sb = src.encode("utf-8")
        db = dst.encode("utf-8")
        if len(sb) != len(db):
            print(f"  [警告] 元数据字符串长度不一致，跳过：{src!r}")
            continue
        n = data.count(sb)
        if not n:
            continue
        if do_backup:
            bak = os.path.join(game_dir, BACKUP_DIR_NAME, "il2cpp", "global-metadata.dat")
            if not os.path.exists(bak):
                os.makedirs(os.path.dirname(bak), exist_ok=True)
                shutil.copy2(path, bak)
        data = data.replace(sb, db)
        total += n
        changed = True
    if changed:
        with open(path, "wb") as f:
            f.write(data)
    return total


def run_restore(game_dir):
    aa_dir = os.path.join(game_dir, GAME_DATA_NAME, "StreamingAssets", "aa")
    backup_aa_dir = os.path.join(game_dir, BACKUP_DIR_NAME, "aa")
    md_bak = os.path.join(game_dir, BACKUP_DIR_NAME, "il2cpp", "global-metadata.dat")
    if not os.path.isdir(backup_aa_dir):
        if os.path.exists(md_bak):
            md_dst = os.path.join(game_dir, GAME_DATA_NAME, METADATA_REL)
            os.makedirs(os.path.dirname(md_dst), exist_ok=True)
            shutil.copy2(md_bak, md_dst)
            print("已还原 il2cpp 元数据（global-metadata.dat）。")
            return 0
        raise FileNotFoundError(f"找不到原始备份文件夹：{backup_aa_dir}")

    files = []
    for root, _, fnames in os.walk(backup_aa_dir):
        for fn in fnames:
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, backup_aa_dir)
            files.append((full, os.path.join(aa_dir, rel)))

    if not files:
        raise FileNotFoundError("备份文件夹为空，没有文件可还原。")

    print(f"正在从备份还原 {len(files)} 个原始日文文件…")
    for i, (src, dst) in enumerate(files, 1):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        if i % 25 == 0 or i == len(files):
            print_bar(i, len(files))
    print()
    if os.path.exists(md_bak):
        md_dst = os.path.join(game_dir, GAME_DATA_NAME, METADATA_REL)
        os.makedirs(os.path.dirname(md_dst), exist_ok=True)
        shutil.copy2(md_bak, md_dst)
        print("已还原 il2cpp 元数据（global-metadata.dat）。")
    print(f"[完成] 已完整还原 {len(files)} 个日文原版文件！")
    return len(files)


def interactive_mode():
    print("=" * 64)
    print(f"  {APP_TITLE}")
    print("  译文：官方简体中文（3.02 本地化表）+ Sakura 机翻兜底")
    print("  字体：MiSans（小米科技）")
    print("=" * 64)

    game_dir = ""
    base = get_base_dir()
    if os.path.exists(os.path.join(base, GAME_EXE_NAME)):
        game_dir = base
        print(f"\n已自动识别当前目录为游戏文件夹：\n  {game_dir}")
    else:
        print(f"\n请在弹窗中选择包含 {GAME_EXE_NAME} 的游戏文件夹…")
        game_dir = pick_folder()
        if not game_dir:
            game_dir = input(f"或直接输入/粘贴游戏文件夹路径（包含 {GAME_EXE_NAME}）：").strip().strip('"')

    if not game_dir or not os.path.exists(os.path.join(game_dir, GAME_EXE_NAME)):
        print(f"\n[错误] 找不到 {GAME_EXE_NAME}：{game_dir}")
        input("\n按 Enter 键结束…")
        sys.exit(1)

    print(f"\n目标游戏目录：{game_dir}")
    print("\n请选择操作：")
    print("  [1] 一键安装简体中文补丁（自动备份原文件 + MiSans 字体 + 补齐官方中文表）")
    print("  [2] 还原日文原版（从 _backup_jp_patch 备份复原）")
    print("  [0] 退出")
    choice = input("\n请输入选项 [1/2/0]（默认 1）：").strip() or "1"

    try:
        if choice == "1":
            run_install(game_dir, replace_font=True, do_backup=True)
        elif choice == "2":
            run_restore(game_dir)
        else:
            print("已取消。")
    except Exception as e:
        print(f"\n[错误] 执行失败：{e}")

    input("\n按 Enter 键结束…")


def main():
    ap = argparse.ArgumentParser(description=APP_TITLE)
    ap.add_argument("--cli", action="store_true", help="以非交互命令行模式运行")
    ap.add_argument("--game", default="", help="游戏文件夹路径")
    ap.add_argument("--restore", action="store_true", help="还原原始日文文件")
    ap.add_argument("--no-font", action="store_true", help="跳过字体替换")
    ap.add_argument("--no-backup", action="store_true", help="跳过备份")
    ap.add_argument("--font", default="", help="自定义字体文件路径（默认 data/MiSans-Regular.ttf）")
    ap.add_argument("--jobs", type=int, default=DEFAULT_JOBS, help=f"小包并发数（默认 {DEFAULT_JOBS}）")
    ap.add_argument("--no-locales", action="store_true", help="跳过汉化游戏内置本地化表")
    ap.add_argument("--no-ja-table", action="store_true", help="只补中文表，不改日文表（游戏内无语言切换时可能看不到中文）")
    ap.add_argument("--no-metadata", action="store_true", help="跳过 IL2CPP 代码内硬编码文本替换")
    args = ap.parse_args()

    if args.cli:
        if not args.game:
            print("ERROR: --cli 模式必须提供 --game")
            sys.exit(1)
        if args.restore:
            run_restore(args.game)
        else:
            run_install(
                args.game,
                replace_font=not args.no_font,
                do_backup=not args.no_backup,
                font_path=args.font,
                jobs=args.jobs,
                locales=not args.no_locales,
                patch_ja_table=not args.no_ja_table,
                metadata=not args.no_metadata,
            )
    else:
        interactive_mode()


if __name__ == "__main__":
    main()
