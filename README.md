# erniu-skills

李二牛的个人 Skill 沉淀：把日常工作和学习中反复用到的流程整理成 Agent Skill，供 Claude Code、Cursor 等 AI 编程助手直接调用。

## Skill 列表

| Skill | 说明 |
|-------|------|
| [git-commit-convention](git-commit-convention/SKILL.md) | 按 Conventional Commits 规范（type 英文 + 中文描述）完成 git 提交：检查改动、排查敏感文件、按主题拆分提交、生成规范的提交信息 |
| [efficient-learning-workflow](efficient-learning-workflow/SKILL.md) | 中文高效学习流水线：学习契约 → 前测 → 学习地图 → 核心 20% → 问答练习 → 速查表 → 费曼检验 → 间隔重复排期 |
| [figma-image-download](figma-image-download/SKILL.md) | 通过 Figma REST API 按 node-id 批量导出图片到本地并重命名 |
| [framelink-cut-assets](cut-download/skills/framelink-cut-assets/SKILL.md) | 通过 Framelink Figma MCP 导出切图到项目，并用 pngquant 压缩 PNG（配套 Cursor 规则见 [cut-download/rules](cut-download/rules/)） |
| [font-package-split](font-package-split/SKILL.md) | 用 fonttools 对 TTF/OTF 做字符子集（默认输出 WOFF2），再用 cn-font-split 做 Web 字体分包 |

## 安装

使用 [skills](https://github.com/vercel-labs/skills) CLI 安装单个 skill（`-g` 为全局安装）：

```bash
npx skills add lierniu17/erniu-skills --skill git-commit-convention -g
```

也可以直接把对应的 skill 目录复制到 `~/.claude/skills/`（全局）或项目内的 `.claude/skills/` 下。

部分 skill 带有脚本和依赖（如 `figma-image-download`、`font-package-split`），使用前请先阅读各自的 `SKILL.md`。
