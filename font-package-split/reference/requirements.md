# 依赖与安装

## Python（子集，必需）

| 包名 | 最低版本 | 用途 |
|------|----------|------|
| fonttools | ≥ 4.0.0 | 子集提取、字体读写 |
| brotli | ≥ 1.0.0 | WOFF2 压缩 |

### 推荐：技能目录下的虚拟环境

虚拟环境把依赖装在技能自己的目录里：不需要管理员权限、不影响系统 Python 和其他项目，也绕开了 macOS Homebrew / 新版 Linux 发行版对系统 Python 的"externally-managed"保护。

```bash
cd <SKILL_DIR>
python -m venv .venv          # macOS/Linux 上 python 不存在时用 python3
```

安装依赖（直接调用 venv 里的解释器，无需激活）：

```bash
# Windows
.venv/Scripts/python -m pip install "fonttools>=4.0.0" "brotli>=1.0.0"
# macOS / Linux
.venv/bin/python -m pip install "fonttools>=4.0.0" "brotli>=1.0.0"
```

验证：

```bash
.venv/Scripts/python scripts/subset.py --help    # Windows
.venv/bin/python scripts/subset.py --help        # macOS / Linux
```

> Windows 注意：命令行里的 `python3` 可能只是微软应用商店的占位程序，运行后什么都不输出。建 venv 时用 `python` 或 `py`。

`.venv/` 已在 `.gitignore` 中，不会被提交。

## Node（分包，可选）

- Node 18+
- 在技能目录执行 `npm install`，安装 [cn-font-split](https://www.npmjs.com/package/cn-font-split)。它的 postinstall 会下载平台原生库，请等待完成；网络受限时可配置 npm 代理或镜像后重试。

通过 `subset.py --split-dir` 调用分包时，会自动把当前 venv 的 Python 传给分包脚本（环境变量 `PYTHON`），`--ttf` 分片转换无需额外配置。
