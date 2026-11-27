# 分包输出结构

执行分包（`subset.py --split-dir` 或 `split-for-web.mjs`）后，输出目录内包含：

| 文件/模式 | 说明 |
|-----------|------|
| `*.woff2`（`--ttf` 时为 `*.ttf`） | 字体分片，按 Unicode 区块拆分，浏览器按需加载 |
| `result.css` | `@font-face` + `unicode-range`，`font-family` / `font-weight` / `font-display` 由参数决定（默认 `font-display: swap`） |
| `index.html` | 本地预览页，用于检查字体显示 |
| `index.proto` / `reporter.bin` | cn-font-split 元数据，一般无需使用，可不部署 |

## 前端引用

```html
<link rel="stylesheet" href="/fonts/myfont/result.css" />
```

```css
body {
  font-family: "MyFont", system-ui, sans-serif; /* 与 --family 一致 */
}
```

也可以把 `result.css` 中的 `@font-face` 复制进项目样式，注意分片的相对路径要随之调整。

## 与子集输出的关系

- `subset.py` 输出**单个** `.woff2` / `.ttf` 文件；字符量少时可直接用 `@font-face` 引用它，无需分包。
- 分包读取该单文件，在输出目录生成上述多文件结构。
