# DECOY 群青の魔女 (Ver.3.00 DLC1+2) 简体中文化补丁

> 本仓库是 [owoak47/DECOY-GunjoNoMajo-ZH-TW-Patch](https://github.com/owoak47/DECOY-GunjoNoMajo-ZH-TW-Patch) 的**简体中文分支（fork）**，保留上游繁中译文（`data/translations_zh_tw.json`）以便追溯与再生成。

本补丁以 [owoak47/DECOY-GunjoNoMajo-ZH-TW-Patch](https://github.com/owoak47/DECOY-GunjoNoMajo-ZH-TW-Patch) 的繁体中文补丁为基础，把
**9,835 条**台湾繁体译文转换为**大陆简体**（OpenCC `tw2sp`，含「網路→网络」「影片→视频」等用语转换），
并把游戏内明体字体替换为小米的开源免费字体 **MiSans**，解决原版日文字库缺少简体字的问题。

> ⚠️ **免责声明**：本补丁只包含简体译文对照表、字体获取脚本与补丁安装工具，**不包含任何游戏本体文件或受版权保护的游戏资源**。请先合法购买并安装原版游戏（Ver.3.00，含 DLC1+2）。

---

## 补丁涵盖范围

- 扫描并修补 **965 个 Unity AssetBundle**（**13,617 处**文本位置、**13,441 处**实际改写、**9,835 句**不重复的玩家可见文本；另 176 处译文与日文原文恰好相同，无需改写）：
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
| 译文 | OpenCC `s2twp` 台湾繁体 | OpenCC `tw2sp` 大陆简体（含台湾用语转大陆用语） |
| 字体 | Noto Serif CJK TC | MiSans（小米，免费商用） |
| MiSans 未收录字符 | — | `・→·`（间隔号）、`♪→～`（并合并「♪～」）、`𫚉→鳐`（鱼类图鉴用词） |
| TMP 字体字符集定义 | 被一并转换为繁体 | 保持原样（`characterSequence` 不属于台词） |

MiSans 未收录 `U+30FB`（・）与 `U+266A`（♪），所以译文里这三类字符做了最小替换，
共涉及 20 处「♪」、49 处「・」、3 处「𫚉」；除此之外译文全部为原样简体转换。

---

## 开发与校验

```bash
# 从仓库内保留的上游繁中译文重新生成简体译文
python tools/convert_translations.py \
    --input  data/translations_zh_tw.json \
    --output data/translations_zh_cn.json \
    --entries data/extracted_entries.json

# 安装后校验（逐条检查 13,617 处文本 + 2 个字体 + 3 个动态 SDF 图集）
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

### 已验证（全量）

在完整游戏资源（965 个含文本的 bundle）的拷贝上跑完整流程：

- 文本：13,617 / 13,617 条全部替换为简体，0 异常（其中 13,441 条实际改写，176 条译文与日文原文相同）；
- 字体：`Corporate-Mincho-ver2`、`Honoka_Shin_Mincho_L` 均替换为 MiSans（8,122,324 字节）；
- 动态 SDF 图集：3 个 TMP 字体资产的字形表已清空，图集纹理已归零；
- 还原：`--restore` 还原 968 个文件，其中 965 个文本包与原始文件的 SHA-256 完全一致；
- 字体覆盖：译文用到的 2,173 个字符 **100%** 被 MiSans 收录。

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
│   ├── MiSans-Regular.ttf      # 字体（自行 fetch，不随包分发）
│   └── MiSans字体知识产权许可协议.pdf
└── tools/
    ├── convert_translations.py # 繁中译文 → 简体译文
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
