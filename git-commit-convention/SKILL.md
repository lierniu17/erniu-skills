---
name: git-commit-convention
version: 1.0.0
display_name: Git 提交规范
display_name_en: Git Commit Convention
description_zh: 按 Conventional Commits 规范（type 英文 + 中文描述）完成 git 提交：检查改动、排查敏感文件、按主题拆分提交，生成规范的提交信息并执行 commit。
description_en: Make git commits following Conventional Commits (English type, Chinese subject) — review changes, catch sensitive files, split unrelated changes into focused commits, and write well-formed commit messages.
description: 按 Conventional Commits 规范（type 英文 + 中文描述）完成 git 提交：检查改动、按主题拆分提交、排查敏感文件、生成规范的提交信息并执行 commit。凡是用户说"提交代码 / commit 一下 / 帮我提交 / 写个提交信息 / 生成 commit message / 整理一下提交 / 这些改动怎么提交"，或完成一项改动后要落 git 提交时，都应使用此 skill，即使用户没有提到"规范"二字。
---

# Git 提交规范

目标：让每个提交都**只做一件事**、信息**一眼看懂改了什么和为什么**，并且格式统一，方便日后检索历史、生成 changelog、回滚单个改动。

## 提交信息格式

```
<type>(<scope>): <subject>

<body>

<footer>
```

只有第一行（header）必填。

### type（英文小写，必选其一）

| type | 用途 |
|------|------|
| `feat` | 新功能、新能力（对使用者可见） |
| `fix` | 修复 bug |
| `docs` | 只改文档（README、注释说明、SKILL.md 文案等） |
| `style` | 不影响逻辑的格式调整（空格、缩进、分号、格式化） |
| `refactor` | 重构：既不修 bug 也不加功能 |
| `perf` | 性能优化 |
| `test` | 新增或修改测试 |
| `build` | 构建系统或依赖变更（package.json、lock 文件、打包配置） |
| `ci` | CI 配置与脚本 |
| `chore` | 其他杂项（.gitignore、脚手架、不属于以上的维护） |
| `revert` | 回滚之前的提交 |

拿不准时按"对使用者的影响"判断：使用者能感知到新行为 → `feat`；行为错了被纠正 → `fix`；使用者完全感知不到 → `refactor` / `chore` / `style`。

### scope（可选，推荐）

改动集中的模块、目录或子项目名，小写英文，如 `auth`、`api`、`font-package-split`。在多包/多 skill 仓库中，用顶层目录名作 scope 最直观；单包项目代码都在 `src/` 下时，用 `src/` 下一级的模块名（如 `src/auth/` → `auth`），`src` 本身没有区分度。改动横跨多个模块时省略 scope，不要硬凑。

### subject（中文）

- 用中文，动词开头直接说做了什么：`添加`、`修复`、`移除`、`调整`、`重构`、`更新`、`支持`
- 不超过 50 个字符左右，结尾不加句号
- 写"做了什么"，不写"怎么做的"细节；细节放 body
- 代码标识符、文件名、命令保持原文：`修复 parseConfig 在空文件时崩溃`

### body（可选，中文）

当改动的**原因**或**影响**不能从 subject 看出时才写。与 header 空一行，每行不超过约 72 字符。重点回答：为什么改？之前有什么问题？有什么需要注意的副作用？可以用 `-` 列表列出多个要点。

### footer（可选）

- 不兼容变更：`BREAKING CHANGE: <中文说明变更内容与迁移方式>`，同时在 type 后加 `!`，如 `feat(api)!: 移除 v1 接口`
- 关联 issue：`Closes #123`、`Refs #45`
- 环境或用户要求的署名行（如 `Co-Authored-By: ...`）放在 footer 最后，原样保留

### 示例

```
feat(auth): 添加 JWT 登录与令牌刷新
```

```
fix(font-package-split): 修复子集化时丢失标点字符

默认字符表漏掉了全角标点，导致中文页面标点回退到系统字体。
补齐 default-chars.txt 中的全角标点区段。

Closes #12
```

```
refactor(api)!: 统一错误响应结构

BREAKING CHANGE: 错误响应由 { msg } 改为 { code, message }，
调用方需改为读取 message 字段。
```

```
build: 升级 fonttools 到 4.53 并更新 lock 文件
```

反例与原因：

| 反例 | 问题 |
|------|------|
| `update` | 没有 type，看不出改了什么 |
| `feat: 修改了一些东西。` | subject 含糊、结尾有句号 |
| `Fix: Login bug` | type 要小写，描述应为中文 |
| `feat(auth): 添加登录并修复列表分页并升级依赖` | 一个提交混了三件事，应拆分 |

## 提交流程

### 1. 看清改动

并行执行：

```bash
git status
git diff            # 未暂存
git diff --staged   # 已暂存
git log --oneline -10
```

`git log` 用来参考仓库已有的 scope 命名习惯；如果历史风格与本规范不同，以本规范为准，但 scope 名尽量沿用历史已有的叫法。

如果用户已经自己 `git add` 了一部分文件，默认只提交已暂存的内容，不要擅自把其他改动加进来——用户可能是有意分开的。

### 2. 排查不该提交的文件

逐一扫一眼将要提交的文件（包括准备 `git add` 的未跟踪文件），遇到以下情况**先停下问用户**，不要直接提交：

- 密钥与凭据：`.env`、`*.pem`、`*.key`、`credentials*.json`、含 token/password/secret 的配置，或 diff 里出现疑似密钥字符串
- 体积大或生成产物：`node_modules/`、`dist/`、`build/`、大体积二进制、日志文件
- 本机专属文件：IDE 配置、`.DS_Store`、临时调试文件

这些一旦进入历史就很难彻底清除（尤其是密钥，推送后即视为泄露），所以宁可多问一句。用户确认不提交后，在汇报里建议把它们加入 `.gitignore`；只建议，用户同意后再改，`.gitignore` 的改动单独作为一个 `chore` 提交。

### 3. 按主题拆分

一个提交只表达一个意图。如果改动里混了几件不相关的事（比如新功能 + 顺手修的 bug + 依赖升级），按主题分成多个提交，被依赖的先提交（例如先 `build` 加依赖，再 `feat` 使用它）；互不依赖时顺序随意。拆分时用 `git add <具体路径>` 精确暂存，不要用 `git add -A` / `git add .` 一把梭，以免带入无关文件。

同一个文件里混了两件事时，可以告诉用户这一情况并建议合并为一个提交或由用户手动拆分（交互式 `git add -p` 在非交互环境中不可用）。

改动很小且主题单一时，直接一个提交即可，不必为拆而拆。

### 4. 生成提交信息并提交

按上面的格式写信息。多行信息用 HEREDOC 传入，保证换行与格式不被 shell 破坏：

```bash
git commit -m "$(cat <<'EOF'
fix(auth): 修复令牌过期后未跳转登录页

刷新令牌失败时只清了本地缓存，没有触发路由跳转，
用户会停留在空白页。

Closes #34
EOF
)"
```

注意：

- 不要使用 `--no-verify` 跳过 hook。如果 pre-commit / commit-msg hook 失败，读报错、修正问题后重新提交（重新 `git add` 后创建**新的**提交，而不是 `--amend` 上一个已存在的提交）
- 不要 `--amend` 修改已推送的提交，除非用户明确要求
- 只提交，不推送；需要 push 时等用户明确要求
- 遵循环境或项目对分支的约定。若要求不在默认分支直接提交，先建分支，命名为 `<type>/<简短英文描述>`（如 `feat/logout`、`fix/page-offset`），并在汇报中说明；没有此类约定时就在当前分支提交

### 5. 汇报

提交完成后执行 `git log --oneline -n <本次提交数>` 确认，然后向用户简要列出本次生成的提交（哈希 + header），以及被排除、未提交的文件和原因。

## 只要提交信息、不执行提交时

用户只说"帮我写个 commit message"时，按第 1、3 步分析改动后直接给出建议的提交信息（需拆分时给出多条并注明各自包含哪些文件），不执行 `git commit`。
