# DECOY 群青の魔女 (Ver.3.00 DLC1+2) 繁體中文化補丁

使用 **`SakuraLLM/Sakura-14B-Qwen2.5-v1.0-GGUF`** 進行全量日翻中，再經 **`OpenCC (s2twp)`** 轉換為台灣繁體中文，並內建開源繁體明體字型（Noto Serif CJK TC），解決原版日文字型繁中缺字問題。

> ⚠️ **免責聲明**：本專案僅包含繁體中文翻譯對照表、開源字型與補丁安裝工具，**不包含任何遊戲本體檔案或受版權保護的遊戲資源**。請先合法購買並安裝原版遊戲本體。

---

## 給好友的最快安裝方式（免裝 Python）

1. 下載打包好的補丁壓縮檔 `DECOY_GunjoNoMajo_ZH_TW_Patch_v1.0.zip` 並解壓縮。
2. 雙擊執行 **`DECOY群青の魔女_繁中化安裝器.exe`**。
3. 點選「瀏覽...」選擇遊戲資料夾（包含 `DECOY群青の魔女.exe` 的資料夾）。
4. 點選 **「一鍵安裝繁體中文補丁」**，等待約 20～30 秒完成即可啟動遊戲！
   - 預設會自動將被修改的原始日文檔備份至遊戲目錄下的 `_backup_jp_patch/`，隨時可點選 **「還原日文原版」** 一鍵復原。

---

## 補丁涵蓋範圍

- 掃描並修補 **965 個 Unity AssetBundle**（共 **13,456 筆**、**9,835 句不重複**玩家可見文本）：
  - 主線、支線、DLC1 與 DLC2 全部劇情對話（`ScriptAsset`）
  - 67 個互動 / 回想 JSON 劇本（`TextAsset`）
  - 對話節點（`DialogueGraphAsset`）、互動提示、存檔長椅、道具、武器、魚類圖鑑、地點名稱、UI 介面、按鍵設定
- 完整保留所有 Unity / TextMeshPro 富文本標籤（`<color=#...>`、`<sprite name="heart">`、`<br>` 等）。
- 替換遊戲內動態明體字型（`Corporate-Mincho-ver2`、`Honoka_Shin_Mincho_L`）為 **Noto Serif CJK TC**（SIL OFL 1.1），並重置 Dynamic SDF 快取，確保所有繁體中文字皆清晰顯示無缺字方塊。

---

## 從原始碼執行（開發者用）

```bash
pip install UnityPy Pillow
python patcher_gui.py
# 或命令列模式：
python patcher_gui.py --cli --game "G:\Game\群青の魔女\[原檔]群青の魔女dlc1+2"
```

如需自行微調翻譯詞彙，直接編輯 `data/translations_zh_tw.json` 後重新執行安裝器即可（安裝器會自動從 `_backup_jp_patch/` 讀取乾淨原檔重新封裝）。

---

## 授權

- 補丁工具與翻譯資料：MIT License
- 內附字型：Noto Serif CJK TC（SIL Open Font License 1.1）
