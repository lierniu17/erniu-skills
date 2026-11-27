# 权限与工具边界

本技能遵循**权限最小化**：只通过两个固定脚本完成子集与分包，不执行任意 shell 或未列出的命令。

## 允许执行的命令

| 命令 | 用途 |
|------|------|
| `python -m venv <SKILL_DIR>/.venv`、`<PY> -m pip install fonttools brotli` | 首次准备 Python 环境 |
| `npm install`（在 `<SKILL_DIR>` 下） | 首次安装 cn-font-split |
| `<PY> <SKILL_DIR>/scripts/subset.py ...` | 子集（可带 `--split-dir` 一并分包） |
| `node <SKILL_DIR>/scripts/split-for-web.mjs ...` | 单独分包 |

`<PY>` 为技能目录 venv 中的 Python，见 [requirements.md](requirements.md)。

## 允许的操作

- **读**：技能目录内文件；用户指定的 `--input`、`--text-file`、`--scan` 目录。
- **写**：技能目录下的 `.venv/`、`node_modules/`；用户指定的 `--output`、`--split-dir` / `--out-dir`（应在工作区内或用户明确允许的目录）。

## 不应执行的操作

- 不安装上述以外的任何包，不改系统 Python / 全局 npm 环境。
- 不读写技能未声明的系统路径。
- 不调用未在 SKILL.md / 本页列出的脚本或二进制。
