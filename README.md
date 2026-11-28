# DECOY 群青の魔女 (Ver.3.00 DLC1+2) 简体中文化补丁

> 本仓库是 [owoak47/DECOY-GunjoNoMajo-ZH-TW-Patch](https://github.com/owoak47/DECOY-GunjoNoMajo-ZH-TW-Patch) 的**简体中文分支（fork）**，保留上游繁中译文（`data/translations_zh_tw.json`）以便追溯与再生成。

v1.0 以 [owoak47/DECOY-GunjoNoMajo-ZH-TW-Patch](https://github.com/owoak47/DECOY-GunjoNoMajo-ZH-TW-Patch) 的繁体中文补丁为基础，把
**9,835 条**台湾繁体译文转换为**大陆简体**（OpenCC `tw2sp`，含「網路→网络」「影片→视频」等用语转换），
并把游戏内明体字体替换为小米的开源免费字体 **MiSans**，解决原版日文字库缺少简体字的问题。

**v1.1**：进一步用官方简体中文版的本地化资源（字符串表 / 本地化 JSON / 中文化脚本资源）逐条校正译文——
**8,696 条**文本位置对上了官方中文（6,226 条不重复译文，其中 **5,944 条**与 v1.0 机翻不同），
其余（含 DLC2 全部剧情）保留机翻。详见下方「官方简体中文对齐」。

> ⚠️ **免责声明**：本补丁只包含简体译文对照表、字体获取脚本与补丁安装工具，**不包含任何游戏本体文件或受版权保护的游戏资源**。请先合法购买并安装原版游戏（Ver.3.00，含 DLC1+2）。

---

## 补丁涵盖范围

- 扫描并修补 **965 个 Unity AssetBundle**（**13,617 处**文本位置、**13,457 处**实际改写、**9,835 句**不重复的玩家可见文本；另 160 处译文与日文原文恰好相同，无需改写）：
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

安装器会自动把被修改的原始日文文件备份到游戏目录下的 `_backup_jp_patch/`，随时可以还原。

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

## 官方简体中文对齐（v1.1）

官方简体中文版（Unity Addressables + Localization 构建）里有三条稳定的中文来源，`tools/apply_official_zh.py` 会逐条取用并写回译文：

| 渠道 | 来源 | 覆盖条目 | 说明 |
| --- | --- | --- | --- |
| 本地化字符串表 | `localization-string-tables-*(ja/zh-cn)` 同 `m_Id` 对照 | 2,818 | UI、按键、道具名等短文本，最可靠 |
| 本地化 JSON 资源 | `localization-assets-chinese(...)/xxx_CN` 与日文版同名同结构 | 2,385 | 67 个 JSON 剧本中的 53 个有官方中文 |
| 对话脚本对齐 | 官方中文包内的中文化 `ScriptAsset`，按 `path_id + 资源名 + 命令名` 定位 | 3,493 | 主线 / DLC1 对话 |

合计 **8,696 条**文本位置命中官方中文：本体 6,767、DLC1 1,756、DLC2 173；去重后 **6,226 条**译文来自官方，
其中 **5,944 条**替换了 v1.0 的机翻。对齐时的安全措施：

- 只接受富文本标签（`<color>`、`<sprite>`、`<br>`）与日文原文完全一致的候选；
- 官方用 `♥/❤/♪/・` 表示的图标统一换回游戏自带的 `<sprite name="heart">`、`～`、`·`（MiSans 缺这些字形）；
- 脚本对齐要求命令名逐条匹配、覆盖该脚本 ≥ 90% 台词，否则整段放弃（防版本漂移错位）；
- 候选仍含日文假名、或个别官方词条残留繁体字时，跳过或转简体。

### 官方中文的 DLC2 情况（实测结论）

提供的官方中文 aa 目录里 **DLC2 只有 6 个 bundle**（`dlc2_assets_lhk_talk*` 与 `test_dlc2_dmsl`，共约 20 KB），
且内容是**日文**、没有中文。catalog 的构建时间为 **2026-06-19**，早于日文版 Ver.3.00（2026-11-19），
因此该官方中文包不含 DLC2 剧情翻译；2,655 条 DLC2 文本中只有 173 条短串（来自共享字符串表，如道具/UI 名称）能对上官方中文。
若之后拿到包含 DLC2 的官方中文版，重新执行 `tools/apply_official_zh.py --official-aa <目录>` 即可增量校正。

---

## 开发与校验

```bash
# 1) 从仓库内保留的上游繁中译文生成简体机翻底本
python tools/convert_translations.py \
    --input  data/translations_zh_tw.json \
    --output data/translations_zh_cn.json \
    --entries data/extracted_entries.json

# 2) 用官方简体中文资源校正（需要官方中文版 aa 目录，只读）
python tools/apply_official_zh.py --official-aa /path/to/官方中文/aa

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

### 已验证

安装流程（v1.0 在完整游戏资源的拷贝上全量验证，v1.1 未改动安装逻辑）：

- 文本：13,617 / 13,617 条全部替换为简体，0 异常；
- 字体：`Corporate-Mincho-ver2`、`Honoka_Shin_Mincho_L` 均替换为 MiSans（8,122,324 字节）；
- 动态 SDF 图集：3 个 TMP 字体资产的字形表已清空，图集纹理已归零；
- 还原：`--restore` 还原 968 个文件，其中 965 个文本包与原始文件的 SHA-256 完全一致。

v1.1 译文数据检查（`data/official_alignment_stats.json` 为统计结果）：

- 13,617 条文本位置全部能查到对应译文，无空值；
- 每条译文的富文本标签与日文原文完全一致（0 处不匹配）；
- 译文用到的 2,244 个字符 **100%** 被 MiSans 收录（官方 `♥/❤/♪/・` 已按其含义替换）；
- 无残留繁体字（`opencc t2s` 校验 0 条）。

---

## 目录结构

```
DECOY-GunjoNoMajo-ZH-CN-Patch/
├── patcher_gui.py              # 安装器（交互 / 命令行，可还原）
├── requirements.txt
├── README.md
├── LICENSE
├── data/
│   ├── extracted_entries.json  # 13,617 条文本在 bundle 中的位置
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

- **v1.1**：用官方简体中文本地化资源校正 5,944 条译文；新增 `tools/apply_official_zh.py` 与对齐统计。
- **v1.0**：繁中补丁 → 简体（OpenCC `tw2sp`），字体换 MiSans，安装器 / 文档简体化。
