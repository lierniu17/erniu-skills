---
name: font-package-split
version: 1.0.0
display_name: 字体子集与分包
display_name_en: Font Subset & Split
description_zh: Web 字体瘦身：用 fonttools 按字符裁剪 TTF/OTF 并输出 WOFF2，可扫描项目源码只保留用到的字，再用 cn-font-split 拆成按需加载的分包与 result.css。
description_en: Slim down web fonts — subset TTF/OTF by character with fonttools into WOFF2, optionally keeping only characters found in your source code, then split into on-demand shards plus result.css with cn-font-split.
description: 中文字体 / Web 字体瘦身：用 fonttools 按字符裁剪 TTF/OTF 字体，输出 WOFF2（或 TTF），可直接扫描项目源码只保留用到的字，并可用 cn-font-split 拆分成按需加载的分包 + result.css。凡是用户提到字体子集、字体压缩、字体太大、中文字体加载慢、woff2、字体分包、按需加载字体、思源黑体/阿里巴巴普惠体等字体上网页，或要把设计稿字体用到前端项目时，都应使用此 skill，即使用户没说"子集"二字。
---

# 字体瘦身：子集 + WOFF2 + Web 分包

一套完整中文字体动辄 5–20 MB，直接上网页会拖慢首屏。思路是两步：

1. **子集**：只保留页面真正用到的字符（几千字甚至几十字），体积通常降到原来的 1%–5%。
2. **分包（可选）**：把子集结果再拆成多个小分片 + `result.css`，浏览器按 `unicode-range` 只下载当前页面用到的分片。字符量大（几千字）时值得做，只有几十个字时子集一步就够。

## 路径约定

下文 `<SKILL_DIR>` 指本 SKILL.md 所在目录。脚本都要用 `<SKILL_DIR>/scripts/...` 的完整路径调用——执行时的工作目录通常是用户项目，而不是技能目录。用户给的输入/输出路径按其项目目录解析。

## 1. 环境准备（首次）

**Python（子集，必需）**：在技能目录建一个虚拟环境，装一次、之后所有项目共用，不污染系统 Python：

```bash
cd <SKILL_DIR>
python -m venv .venv                 # macOS/Linux 可用 python3
.venv/Scripts/python -m pip install fonttools brotli   # Windows
.venv/bin/python -m pip install fonttools brotli       # macOS/Linux
```

之后直接用 venv 里的解释器运行脚本，无需激活：下文的 `<PY>` 即 `<SKILL_DIR>/.venv/Scripts/python`（Windows）或 `<SKILL_DIR>/.venv/bin/python`（macOS/Linux）。先检查 `.venv` 是否已存在，存在就直接用。细节见 [reference/requirements.md](reference/requirements.md)。

**Node（分包，可选）**：Node 18+，在技能目录执行一次 `npm install` 安装 cn-font-split。

安装依赖时等命令执行完再进行下一步——cn-font-split 的 postinstall 会下载原生库，中途打断会留下不完整的安装。除上述依赖外不要安装其他包：这两个工具已覆盖全部需求，额外依赖只会增加环境出问题的机会。

## 2. 常用命令

```bash
# 只保留项目源码里出现的字，再并入内置常用字表兜底（最常用）
<PY> <SKILL_DIR>/scripts/subset.py -i fonts/思源黑体.otf -o public/fonts/heiti.woff2 --scan src --with-default

# 一步到位：子集后直接分包
<PY> <SKILL_DIR>/scripts/subset.py -i fonts/font.ttf -o build/font.woff2 \
  --scan src --with-default --split-dir public/fonts/font --family "MyFont" --weight 400

# 只给少量文字（如标题、Logo 字）
<PY> <SKILL_DIR>/scripts/subset.py -i font.ttf -o out/title.woff2 --text "二牛的小站"

# 不给任何字符来源 → 使用内置常用字表（3500 常用汉字 + 拉丁字母 + 数字 + 标点）
<PY> <SKILL_DIR>/scripts/subset.py -i font.ttf -o out/font.woff2
```

输出格式由 `--output` 扩展名决定：`.woff2`（推荐）或 `.ttf`。不输出 OTF：浏览器场景下 WOFF2 压缩率最高、兼容性最好，OTF 没有优势。

完整参数见 [reference/scripts-usage.md](reference/scripts-usage.md)，或 `--help`。

## 3. 选择字符来源

| 场景 | 推荐 |
|------|------|
| 前端项目，文字写在代码里 | `--scan src --with-default`：扫描结果保证页面现有文字都在，常用字表兜住后续新增或接口返回的文字 |
| 固定的少量文字（标题、Logo、海报） | `--text "..."` |
| 用户给了字符清单文件 | `--text-file chars.txt` |
| 需要整段 Unicode 区间 | `--unicodes "U+4E00-9FFF"` |

多个来源可以叠加。内容来自接口/数据库（用户输入、文章正文）时，扫描源码覆盖不到，要提醒用户加 `--with-default` 或改用完整常用字表，否则新文字会回退到系统字体。

## 4. 读结果

脚本结束会打印摘要：前后体积、字形数、字符来源。特别留意 **"⚠ 字体中缺少 N 个字符"**——这些字在原字体里本来就没有，裁剪也找不回来，页面上会显示为系统字体。把这一行转告用户，由用户决定是否换字体或接受。

分包完成后会给出 `result.css` 的引用方式，产物结构见 [templates/output-structure.md](templates/output-structure.md)。

## 5. 权限边界

只执行 `<PY> <SKILL_DIR>/scripts/subset.py` 和 `node <SKILL_DIR>/scripts/split-for-web.mjs`（以及首次的依赖安装）；只读写用户指定的输入/输出路径。详见 [reference/tools-and-permissions.md](reference/tools-and-permissions.md)。

## 6. 检查清单

- [ ] `<SKILL_DIR>/.venv` 已装好 fonttools、brotli；要分包时技能目录已 `npm install`
- [ ] 输出扩展名为 `.woff2` 或 `.ttf`，且不是输入文件本身
- [ ] 字符来源覆盖了页面实际会出现的文字（动态内容是否需要 `--with-default`）
- [ ] 已把"缺少字符"提示（如有）告知用户
