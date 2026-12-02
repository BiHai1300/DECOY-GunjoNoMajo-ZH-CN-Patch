# DECOY 群青の魔女 (Ver.3.00 / 3.02 DLC1+2) 简体中文化补丁

> 本仓库是 [owoak47/DECOY-GunjoNoMajo-ZH-TW-Patch](https://github.com/owoak47/DECOY-GunjoNoMajo-ZH-TW-Patch) 的**简体中文分支（fork）**，保留上游繁中译文（`data/translations_zh_tw.json`）以便追溯与再生成。

v1.0 以 [owoak47/DECOY-GunjoNoMajo-ZH-TW-Patch](https://github.com/owoak47/DECOY-GunjoNoMajo-ZH-TW-Patch) 的繁体中文补丁为基础，把
**9,835 条**台湾繁体译文转换为**大陆简体**（OpenCC `tw2sp`，含「網路→网络」「影片→视频」等用语转换），
并把游戏内明体字体替换为小米的开源免费字体 **MiSans**，解决原版日文字库缺少简体字的问题。

**v1.1**：进一步用官方简体中文版的本地化资源（字符串表 / 本地化 JSON / 中文化脚本资源）逐条校正译文——
**8,696 条**文本位置对上了官方中文（6,226 条不重复译文，其中 **5,944 条**与 v1.0 机翻不同）。

**v1.2 / v1.3**：适配游戏 **Ver.3.02**。3.02 把剧情做成了 Unity Localization 字符串表，并自带官方简体中文：
本体 4,249 条、DLC1 2,528 条，但 **DLC2 的中文表是空的**（日文 2,800 条全部没有中文）；
同时游戏自带字体缺简体字，官方中文会显示缺字。

**这个版本的游戏里没有切换语言的选项**（官方公告称多语言支持仍在开发中，中文表是预留数据），
游戏运行时走的是**日文表**。因此 v1.3 的做法是：

1. 按 3.02 重新抓取文本位置（963 个包、13,478 处）；
2. **把资源里已有的官方中文直接搬进日文表**（9,928 / 9,931 条），日文表里没有官方中文的部分用补丁译文/手工译文补上；
3. 同时把 3,154 条缺失条目补进中文表（为将来官方多语言功能做准备）；
4. 字体替换为 MiSans，解决简体字缺字。

安装器会自动识别 Ver.3.00 / 3.02。

> ⚠️ **免责声明**：本补丁只包含简体译文对照表、字体获取脚本与补丁安装工具，**不包含任何游戏本体文件或受版权保护的游戏资源**。请先合法购买并安装原版游戏（Ver.3.00，含 DLC1+2）。

---

## 补丁涵盖范围

- **Ver.3.00**：扫描并修补 **965 个 Unity AssetBundle**（**13,617 处**文本位置、**13,457 处**实际改写）；
  **Ver.3.02**：**963 个 AssetBundle**（**13,478 处**文本位置、**13,336 处**实际改写；对应 **9,845 句**不重复文本）：
  - 主线、支线、DLC1 与 DLC2 全部剧情对话（`ScriptAsset`）
  - 67 个互动 / 回想 JSON 剧本（`TextAsset`）
  - 对话节点（`DialogueGraphAsset`）、互动提示、存档长椅、道具、武器、鱼类图鉴、地点名称、UI 界面、按键设置
- 完整保留 Unity / TextMeshPro 富文本标签（`<color=#...>`、`<sprite name="heart">`、`<br>` 等）。
- 把游戏内动态明体字体（`Corporate-Mincho-ver2`、`Honoka_Shin_Mincho_L`）替换为 **MiSans**，
  并重置动态 SDF 图集缓存，确保全部简体中文字形清晰、无缺字方框。

---

## 安装方式

### 0. 最快方式（已装 Python 时）

- Windows：双击 **`一键安装.bat`**（缺字体时会自动先下载 MiSans）。
- Linux：`./一键安装.sh`，按提示选择游戏文件夹，或追加参数 `--cli --game "<路径>"`。

### 1. 准备环境

需要 Python 3.10 及以上，以及 UnityPy、Pillow：

```bash
pip install -r requirements.txt
```

### 2. 获取字体（仅首次）

MiSans 的许可协议不允许再分发字库文件，因此本补丁不直接附带字体，请在首次安装前执行：

```bash
python tools/fetch_font.py            # 从 hyperos.mi.com 官方地址下载并解出 MiSans-Regular.ttf
# 或者：python tools/fetch_font.py --zip ~/下载/MiSans.zip   # 用已下载的官方字体包
```

脚本会顺带保存《MiSans 字体知识产权许可协议》到 `data/`。

### 3. 安装补丁

```bash
python patcher_gui.py                                  # 交互模式：按提示选择游戏文件夹
# 或命令行模式：
python patcher_gui.py --cli --game "D:\Game\DECOY群青の魔女"
```

安装器会自动识别游戏版本（Ver.3.00 / 3.02），把被修改的原始日文文件备份到游戏目录下的 `_backup_jp_patch/`，随时可以还原。
`--no-locales` 跳过本地化表处理，`--no-ja-table` 只补中文表、不改日文表（没有语言切换时可能看不到中文）。

> 资源占用：含大量贴图的几个大资源包（约 20 MB 以上）会单独串行重新封装，单个包内存峰值可达约 10 GB，
> 建议 16 GB 内存；其余小包按 `--jobs`（默认 4）并发。965 个资源包在本机 NVMe 上约耗时 4～5 分钟。

> 补丁只改 `DECOY群青の魔女_Data/StreamingAssets/aa` 下的资源包，**不会动存档和游戏设置**；
> 安装前请确认游戏版本为 Ver.3.00（含 DLC1+2）。

### 4. 还原日文原版

交互模式选 `[2]`，或：

```bash
python patcher_gui.py --cli --game "D:\Game\DECOY群青の魔女" --restore
```

### Linux / Steam Proton / Lutris

补丁脚本本身是跨平台的，直接用 Linux 的 Python 运行即可，`--game` 指向 Wine 前缀里的游戏目录，例如：

```bash
python patcher_gui.py --cli --game "$HOME/Games/Lutris/Game/drive_c/MyGames/DECOY群青の魔女"
```

---

## 与繁体中文版的差异

| 项目 | 繁体中文版（上游） | 本简体版 |
| --- | --- | --- |
| 译文 | OpenCC `s2twp` 台湾繁体 | 官方中文优先（v1.1），其余 OpenCC `tw2sp` 大陆简体 |
| 字体 | Noto Serif CJK TC | MiSans（小米，免费商用） |
| MiSans 未收录字符 | — | `・→·`（间隔号）、`♪→～`（并合并「♪～」）、`𫚉→鳐`（鱼类图鉴用词） |
| TMP 字体字符集定义 | 被一并转换为繁体 | 保持原样（`characterSequence` 不属于台词） |

MiSans 未收录 `U+30FB`（・）与 `U+266A`（♪），所以译文里这三类字符做了最小替换，
共涉及 20 处「♪」、49 处「・」、3 处「𫚉」；除此之外译文全部为原样简体转换。

---

## 官方简体中文来源

### Ver.3.02（v1.2，当前主用）

3.02 自带 Unity Localization 字符串表，官方简体中文覆盖：

| 表 | 日文条目 | 官方中文 | 缺口 |
| --- | --- | --- | --- |
| 本体 `Text_Main` | 4,553 | 4,249 | 304 |
| DLC1 | 2,578 | 2,528 | 50 |
| DLC2 | 2,800 | **0** | 2,800（全部） |

也就是说：**3.02 的 DLC2 仍然没有官方中文**。而且本作 3.02 **没有游戏内语言切换**，运行时读取的是日文表，
所以本补丁会：

1. **汉化日文表**：日文表里凡是有官方简体中文的条目直接换成官方中文，没有的用补丁译文/手工译文补上
   （实测 9,928 / 9,931 条，剩余 3 条为符号/占位内容无需改动）；
2. **补齐中文表**：本体 +304、DLC1 +50、DLC2 +2,800，共 3,154 条（为将来官方多语言功能预留，与日文表内容一致）；
3. 替换字体为 MiSans（3.02 自带字体缺 620 多个简体字，官方中文会缺字）。

### 图片内文字（不翻译）

以下 UI 文字是**烘焙在贴图里的像素文字**，不是文本资源，修改需要改图（按使用者要求不做）：

- 设置界面：`setting` / `inventory_settei_APK` 贴图里的「テキスト / サウンド / メッセージ表示速度 / キーコンフィグ / ゲームパット 振動」等标签与分组标题；
- 按键设置页标题「キーコンフィグ」；
- 物品栏选项卡文字（所持品 / 魚 / 装備 / マップ / 住民 / 回想 / ゲーム設定）；
- H 记录页标题「エッチの記録」；
- DLC1 / DLC2 标题画面副标题图（「DLC第1弹 静穏の灯火」「DLC第2弹 悠遠の旅人」）。

其余文本（对话、UI 按钮、道具/地点/按键行、DLC 标题菜单、鱼最大尺寸前缀等）均已汉化。

### Ver.3.00（v1.1 方法，保留兼容）

3.00 的官方简体中文来自另一份官方中文资源（Addressables + Localization 构建），三条来源：
本地化字符串表（2,818）、`localization-assets-chinese` 的 `xxx_CN` JSON（2,385）、中文化 `ScriptAsset`（3,493）。
安装器检测到 3.00 游戏时会自动使用 `data/extracted_entries.json`。

---

## 开发与校验

```bash
# 1) 从仓库内保留的上游繁中译文生成简体机翻底本
python tools/convert_translations.py \
    --input  data/translations_zh_tw.json \
    --output data/translations_zh_cn.json \
    --entries data/extracted_entries.json

# 2a) Ver.3.00：用旧官方中文资源校正（需要官方中文版 aa 目录，只读）
python tools/apply_official_zh.py --official-aa /path/to/官方中文/aa
# 2b) Ver.3.02：文本位置数据由 3.02 资源重新抓取（data/extracted_entries_302.json），
#     译文由 3.02 本地化表 + 旧译文 + data/manual_zh_302.json 合并生成

# 3) 安装后校验（逐条检查 13,617 处文本 + 2 个字体 + 3 个动态 SDF 图集）
python tools/verify_patch.py --game "D:\Game\DECOY群青の魔女"
```

可选：用 PyInstaller 打包成免安装 exe（Windows）：

```bat
pip install pyinstaller
pyinstaller -F -n "DECOY群青の魔女_简中化安装器" patcher_gui.py
```

打包后把 `data/` 目录放在 exe 同目录下即可；字体文件体积较大，建议仍用 `tools/fetch_font.py` 按需获取。

`tools/convert_translations.py` 会顺带检查富文本标签是否被转换破坏、并统计残留繁体字形；
`tools/verify_patch.py` 的退出码可用于自动化：0 通过、1 有异常、2 找不到游戏目录。

### 已验证（Ver.3.02，全量）

在 3.02 完整资源（1.9 GB）的拷贝上跑完整流程：

- 版本识别：963 / 963 个文本资源包匹配；
- 文本：13,478 / 13,478 条全部替换，0 异常；
- 字体：`Corporate-Mincho-ver2`（3.02 已换 bundle hash）、`Honoka_Shin_Mincho_L` 均替换为 MiSans；
- 动态 SDF 图集：3 个 TMP 字体资产字形表清空；
- 本地化表：日文表汉化 9,928 / 9,931 条（直接搬官方中文 + 补译），中文表补齐 3,154 条、0 缺失；
- 还原：`--restore` 还原 970 个文件，与原始文件 SHA-256 **全部一致**。

译文数据检查（`data/official_alignment_stats.json`）：

- 3.02 的 9,845 条不重复文本全部有译文（官方表 6,667 + 旧译文 3,166 + 手工 12）；
- 富文本标签与日文原文 0 处不匹配，无空值；
- 字体覆盖率 100%，无残留繁体字（`opencc t2s` 校验 0 条）。

---

## 目录结构

```
DECOY-GunjoNoMajo-ZH-CN-Patch/
├── patcher_gui.py              # 安装器（交互 / 命令行，可还原）
├── requirements.txt
├── README.md
├── LICENSE
├── data/
│   ├── extracted_entries.json  # Ver.3.00：13,617 条文本在 bundle 中的位置
│   ├── extracted_entries_302.json # Ver.3.02：13,478 条文本位置
│   ├── manual_zh_302.json      # 3.02 新增内容的手工译文（官方表未覆盖部分）
│   ├── translations_zh_cn.json # 9,835 条日→简中译文
│   ├── translations_zh_tw.json # 上游繁中译文（保留用于再生成与对照）
│   ├── official_alignment_stats.json # 官方中文对齐统计
│   ├── MiSans-Regular.ttf      # 字体（自行 fetch，不随包分发）
│   └── MiSans字体知识产权许可协议.pdf
└── tools/
    ├── convert_translations.py # 繁中译文 → 简体译文（v1.0 底本）
    ├── apply_official_zh.py    # 官方简体中文资源校正（v1.1）
    ├── fetch_font.py           # 官方下载 MiSans
    └── verify_patch.py         # 安装后校验
```

---

## 授权与致谢

- 补丁工具与译文数据：MIT License（见 `LICENSE`），译文源自上游繁中补丁（MIT）。
- 字体：MiSans，版权归小米科技有限责任公司，按《MiSans 字体知识产权许可协议》免费使用；
  本补丁未对字体做任何修改，也不随包再分发字库文件，仅在使用时引用。若需分发补丁，
  请保留 `tools/fetch_font.py`，让使用者自行从官方渠道获取字体。
- 日文原文翻译：SakuraLLM `Sakura-14B-Qwen2.5-v1.0`；繁简转换：OpenCC。
- v1.1 官方中文校对的译文版权归游戏发行方所有，本仓库仅作语言补丁用途；官方资源本身不随仓库分发。

---

## 更新日志

- **v1.6**：替换 IL2CPP 代码里硬编码的 UI 文本（`最大サイズ：{0}cm` → `最大尺寸：{0}cm`，等字节长度原位替换，可还原）；按使用者要求，**烘焙在图片里的文字不再翻译**（设置界面标签、按键设置标题、选项卡文字、H 记录标题、DLC 标题字幕等，见下）。
- **v1.5**：修复 3.02 里嵌套目录（`dlc1_scenes_assets` / `dlc2_scenes_assets`）下的场景 bundle 未被扫描的问题——DLC1/DLC2 标题画面的菜单、按键配置行等 164 处文本现在也会汉化。
- **v1.4**：修正 28 处上游遗留的 UI 漏译/错译（`未解放→未解锁`、楼层 `1F→1楼`、货币统一为「元」、`を手に入れた！→已入手！`、`バックログ→对话记录`、`/文字送り→文本快进`、输入提示「长按」等），这些在 v1.0/1.1 时代就存在。
- **v1.3**：3.02 没有语言切换，改为把资源内的官方中文直接搬进日文表（9,928 条），未覆盖部分用补丁译文补齐；中文表同步补齐 3,154 条。
- **v1.2**：适配 Ver.3.02（重新抓取 13,478 处文本、官方中文表更新 6,667 条、补齐 3,154 条官方表缺口、字体 bundle 换新 hash、版本自动识别）。
- **v1.1**：用官方简体中文本地化资源校正 5,944 条译文；新增 `tools/apply_official_zh.py` 与对齐统计。
- **v1.0**：繁中补丁 → 简体（OpenCC `tw2sp`），字体换 MiSans，安装器 / 文档简体化。
