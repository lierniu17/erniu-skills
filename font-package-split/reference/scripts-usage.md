# 脚本参数速查

`<PY>` 为技能目录虚拟环境中的 Python（见 [requirements.md](requirements.md)），`<SKILL_DIR>` 为技能目录。

## subset.py — 子集并导出 WOFF2 / TTF

```bash
<PY> <SKILL_DIR>/scripts/subset.py -i <输入字体> -o <输出文件> [字符来源] [选项] [-- fonttools 参数]
```

### 输入输出

| 参数 | 必填 | 说明 |
|------|------|------|
| `-i, --input` | 是 | 输入字体，`.ttf` 或 `.otf`（不支持 `.ttc` 字体集合） |
| `-o, --output` | 是 | 输出文件，**扩展名决定格式**：`.woff2`（推荐）或 `.ttf`。目录不存在会自动创建；不能与输入是同一文件 |

### 字符来源（可叠加；一个都不给时使用内置常用字表）

| 参数 | 说明 | 示例 |
|------|------|------|
| `--text-file PATH` | UTF-8 文本文件，可重复 | `--text-file chars.txt` |
| `--text STR` | 直接给字符，可重复 | `--text "首页登录"` |
| `--scan DIR` | 扫描目录下源码中出现的全部字符，可重复；自动跳过 `node_modules`、`.git`、`dist`、`build` 等 | `--scan src` |
| `--scan-ext EXTS` | `--scan` 的扩展名白名单，逗号分隔；默认覆盖 html/vue/jsx/tsx/js/ts/json/md/css/wxml 等 | `--scan-ext .vue,.ts` |
| `--unicodes RANGES` | 码位范围，可重复 | `--unicodes "U+4E00-9FFF,U+3000-303F"` |
| `--with-default` | 再并入内置常用字表 [default-chars.txt](../scripts/default-chars.txt)（3500 常用汉字 + 拉丁字母 + 数字 + 中英文标点） | |

### 子集选项

| 参数 | 说明 |
|------|------|
| `--no-hinting` | 去掉 hinting 指令，带 hinting 的字体通常能再小一截（字体本身没有 hinting 时无变化）；Windows 上小字号渲染可能略糊 |
| `-- <参数...>` | `--` 之后的参数原样交给 fonttools subset，如 `-- --layout-features='*'`（保留全部 OpenType 特性）、`-- --name-IDs='*'` |

### 分包（可选）

| 参数 | 说明 |
|------|------|
| `--split-dir DIR` | 子集完成后直接调用 split-for-web 分包到该目录 |
| `--family NAME` | 分包 CSS 的 `font-family`，默认取字体内名称 |
| `--weight W` | 分包 CSS 的 `font-weight` |
| `--font-display V` | `auto` / `block` / `swap` / `fallback` / `optional`，默认 `swap` |

### 输出摘要

成功后打印：输入/输出体积与字形数、输出体积占比、字符来源与字符数，以及 **字体中缺少的字符**（前 60 个）。

---

## split-for-web.mjs — Web 分包

```bash
node <SKILL_DIR>/scripts/split-for-web.mjs -i <字体文件> -o <输出目录> [选项]
```

| 参数 | 必填 | 说明 |
|------|------|------|
| `-i, --input` | 是 | 输入字体 `.ttf` / `.otf` / `.woff2`，通常是 subset.py 的输出 |
| `-o, --out-dir` | 是 | 输出目录，生成分片、`result.css`、`index.html` 预览页 |
| `--family NAME` | 否 | CSS `font-family`，默认取字体内名称 |
| `--weight W` | 否 | CSS `font-weight` |
| `--font-display V` | 否 | 默认 `swap`：先用系统字体显示文字，字体到了再替换，不会白屏 |
| `--ttf` | 否 | 输出 `.ttf` 分片（默认 `.woff2`，一般无需改）。需要装有 fonttools 的 Python：依次尝试环境变量 `PYTHON`、`python3`、`python`、`py` |

未知参数会直接报错，避免拼错的参数被悄悄忽略。

cn-font-split 查找顺序：技能目录 `node_modules` → 当前项目 `node_modules` → 全局安装。
