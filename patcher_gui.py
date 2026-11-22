import os
import sys
import json
import time
import shutil
import argparse
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import UnityPy
from UnityPy.helpers import TypeTreeHelper

# Fix UnityPy bugs for ManagedReferencesRegistry (null ref_type handling)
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

APP_TITLE = "DECOY 群青の魔女 (Ver.3.00 DLC1+2) 繁體中文化補丁 v1.0"
GAME_EXE_NAME = "DECOY群青の魔女.exe"
GAME_DATA_NAME = "DECOY群青の魔女_Data"
BACKUP_DIR_NAME = "_backup_jp_patch"

FONT_BUNDLES = {
    os.path.join("StandaloneWindows64", "3dab862a45103e654e038d30e913c01e.bundle"): ["Corporate-Mincho-ver2"],
    os.path.join("StandaloneWindows64", "85bf13179bb6b147134bc8a1540a9b1d.bundle"): ["Honoka_Shin_Mincho_L"],
}
TMP_ATLAS_BUNDLES = [
    os.path.join("StandaloneWindows64", "3dab862a45103e654e038d30e913c01e.bundle"),
    os.path.join("StandaloneWindows64", "7d1fbb8bac9eb574f5f021e9c38ee832.bundle"),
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


def pick_folder_windows(prompt="請選擇包含 DECOY群青の魔女.exe 的遊戲資料夾"):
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
            capture_output=True, text=True, encoding="utf-8", errors="ignore"
        )
        path = cp.stdout.strip()
        if path:
            return path
    except Exception:
        pass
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
    rel_norm = os.path.normpath(rel)
    target_path = os.path.join(aa_dir, rel_norm)
    if not os.path.exists(target_path):
        return 0, f"略過不存在的檔案: {rel_norm}"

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

    with open(target_path, "wb") as f:
        f.write(env.file.save(packer="lz4"))
    return modified, None


def patch_fonts(aa_dir, backup_aa_dir, do_backup, font_path):
    if not os.path.exists(font_path):
        print(f"[警告] 找不到字型檔 {font_path}，跳過字型替換。")
        return
    with open(font_path, "rb") as f:
        font_bytes = f.read()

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
            print(f"  已替換字型資源：{os.path.basename(rel)}")


def print_bar(cur, total):
    width = 30
    pct = cur / max(total, 1)
    filled = int(width * pct)
    bar = "#" * filled + "-" * (width - filled)
    print(f"\r  進度：[{bar}] {pct*100:5.1f}% ({cur}/{total})", end="", flush=True)


def run_install(game_dir, replace_font=True, do_backup=True):
    t0 = time.time()
    aa_dir = os.path.join(game_dir, GAME_DATA_NAME, "StreamingAssets", "aa")
    if not os.path.isdir(aa_dir):
        raise FileNotFoundError(f"找不到遊戲資源目錄：{aa_dir}")

    data_dir = get_data_dir()
    entries_path = os.path.join(data_dir, "extracted_entries.json")
    trans_path = os.path.join(data_dir, "translations_zh_tw.json")
    font_path = os.path.join(data_dir, "NotoSerifCJKtc-Regular.otf")

    for p in (entries_path, trans_path):
        if not os.path.exists(p):
            raise FileNotFoundError(f"缺少補丁資料檔：{p}")

    print("正在讀取繁體中文翻譯資料...")
    with open(entries_path, "r", encoding="utf-8") as f:
        entries = json.load(f)
    with open(trans_path, "r", encoding="utf-8") as f:
        trans_map = json.load(f)

    by_bundle = defaultdict(list)
    for e in entries:
        by_bundle[e["bundle"]].append(e)

    backup_aa_dir = os.path.join(game_dir, BACKUP_DIR_NAME, "aa")
    total_bundles = len(by_bundle)
    print(f"開始套用至 {total_bundles} 個 AssetBundle（自動備份：{'開啟' if do_backup else '關閉'}）...")

    done = 0
    total_mod = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {
            ex.submit(patch_one_bundle, aa_dir, backup_aa_dir, do_backup, rel, items, trans_map): rel
            for rel, items in by_bundle.items()
        }
        for fut in as_completed(futs):
            mod, warn = fut.result()
            total_mod += mod
            done += 1
            if warn:
                print(f"\n  [提示] {warn}")
            if done % 15 == 0 or done == total_bundles:
                print_bar(done, total_bundles)
    print()
    print(f"文本套用完成！共更新 {total_mod} 筆繁體中文條目。")

    if replace_font:
        print("正在替換繁體明體字型（Noto Serif CJK TC）...")
        patch_fonts(aa_dir, backup_aa_dir, do_backup, font_path)

    print(f"\n[完成] 繁體中文補丁安裝完成！（耗時 {time.time()-t0:.1f} 秒）")
    print(f"現在可以直接啟動 {os.path.join(game_dir, GAME_EXE_NAME)} 遊玩！")
    return total_mod


def run_restore(game_dir):
    aa_dir = os.path.join(game_dir, GAME_DATA_NAME, "StreamingAssets", "aa")
    backup_aa_dir = os.path.join(game_dir, BACKUP_DIR_NAME, "aa")
    if not os.path.isdir(backup_aa_dir):
        raise FileNotFoundError(f"找不到原始備份資料夾：{backup_aa_dir}")

    files = []
    for root, _, fnames in os.walk(backup_aa_dir):
        for fn in fnames:
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, backup_aa_dir)
            files.append((full, os.path.join(aa_dir, rel)))

    if not files:
        raise FileNotFoundError("備份資料夾為空，無檔案可還原。")

    print(f"正在從備份還原 {len(files)} 個原始日文檔案...")
    for i, (src, dst) in enumerate(files, 1):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        if i % 25 == 0 or i == len(files):
            print_bar(i, len(files))
    print()
    print(f"[完成] 已完整還原 {len(files)} 個日文原版檔案！")
    return len(files)


def interactive_mode():
    print("=" * 64)
    print(f"  {APP_TITLE}")
    print("  翻譯：Sakura-14B-Qwen2.5-v1.0 + OpenCC (s2twp) 台灣繁中化")
    print("=" * 64)

    game_dir = ""
    base = get_base_dir()
    if os.path.exists(os.path.join(base, GAME_EXE_NAME)):
        game_dir = base
        print(f"\n已自動偵測到目前目錄為遊戲資料夾：\n  {game_dir}")
    else:
        print(f"\n請在跳出的視窗中選擇包含 {GAME_EXE_NAME} 的遊戲資料夾...")
        game_dir = pick_folder_windows()
        if not game_dir:
            game_dir = input(f"或請直接輸入/貼上遊戲資料夾路徑（包含 {GAME_EXE_NAME}）：").strip().strip('"')

    if not game_dir or not os.path.exists(os.path.join(game_dir, GAME_EXE_NAME)):
        print(f"\n[錯誤] 找不到 {GAME_EXE_NAME}：{game_dir}")
        input("\n按 Enter 鍵結束...")
        sys.exit(1)

    print(f"\n目標遊戲目錄：{game_dir}")
    print("\n請選擇操作：")
    print("  [1] 一鍵安裝繁體中文補丁（自動備份原檔 + 替換繁體明體字型）")
    print("  [2] 還原日文原版（從 _backup_jp_patch 備份復原）")
    print("  [0] 離開")
    choice = input("\n請輸入選項 [1/2/0]（預設 1）：").strip() or "1"

    try:
        if choice == "1":
            run_install(game_dir, replace_font=True, do_backup=True)
        elif choice == "2":
            run_restore(game_dir)
        else:
            print("已取消。")
    except Exception as e:
        print(f"\n[錯誤] 執行失敗：{e}")

    input("\n按 Enter 鍵結束...")


def main():
    ap = argparse.ArgumentParser(description=APP_TITLE)
    ap.add_argument("--cli", action="store_true", help="Run in non-interactive CLI mode")
    ap.add_argument("--game", default="", help="Game directory path")
    ap.add_argument("--restore", action="store_true", help="Restore original Japanese files")
    ap.add_argument("--no-font", action="store_true", help="Skip font replacement")
    ap.add_argument("--no-backup", action="store_true", help="Skip backup")
    args = ap.parse_args()

    if args.cli:
        if not args.game:
            print("ERROR: --game is required in --cli mode")
            sys.exit(1)
        if args.restore:
            run_restore(args.game)
        else:
            run_install(args.game, replace_font=not args.no_font, do_backup=not args.no_backup)
    else:
        interactive_mode()


if __name__ == "__main__":
    main()
