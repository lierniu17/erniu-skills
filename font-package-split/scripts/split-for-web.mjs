#!/usr/bin/env node
/**
 * split-for-web：把单个字体文件拆成多个分片 + result.css，供 Web 按 unicode-range 按需加载。
 * 只做分包，不改字体内容。默认输出 .woff2 分片；--ttf 输出 .ttf 分片。
 *
 * 依赖：Node 18+、cn-font-split（查找顺序：技能目录 node_modules → 当前项目 → 全局）。
 *       --ttf 时还需要装有 fonttools 的 Python（优先环境变量 PYTHON）。
 */

import fs from "fs";
import path from "path";
import { spawnSync, execSync } from "child_process";
import { fileURLToPath, pathToFileURL } from "url";
import { parseArgs } from "util";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SKILL_ROOT = path.resolve(__dirname, "..");
const SKILL_LOCAL_ENTRY = path.join(SKILL_ROOT, "node_modules", "cn-font-split", "dist", "auto.mjs");
const FONT_DISPLAY = ["auto", "block", "swap", "fallback", "optional"];

const USAGE = `
split-for-web — 将字体拆分为 Web 分包（多个分片 + result.css + index.html 预览页）

用法:
  node split-for-web.mjs --input <字体文件> --out-dir <输出目录> [选项]

参数:
  -i, --input <path>        必填。输入字体（.ttf | .otf | .woff2），通常是子集后的单文件
  -o, --out-dir <path>      必填。输出目录
      --family <name>       CSS 中的 font-family，默认取字体内名称
      --weight <w>          CSS 中的 font-weight，如 400 / 700
      --font-display <v>    auto | block | swap | fallback | optional，默认 swap
      --ttf                 输出 .ttf 分片（默认 .woff2，体积更小，一般无需改）
  -h, --help                显示帮助

示例:
  node split-for-web.mjs -i ./subset.woff2 -o ./public/font --family "MyFont" --weight 400
`;

function fail(msg) {
  console.error(`Error: ${msg}`);
  process.exit(1);
}

function readArgs() {
  let parsed;
  try {
    parsed = parseArgs({
      strict: true,
      options: {
        input: { type: "string", short: "i" },
        "out-dir": { type: "string", short: "o" },
        family: { type: "string" },
        weight: { type: "string" },
        "font-display": { type: "string", default: "swap" },
        ttf: { type: "boolean", default: false },
        help: { type: "boolean", short: "h", default: false },
      },
    });
  } catch (e) {
    console.error(`Error: ${e.message}`);
    console.log(USAGE);
    process.exit(1);
  }
  const v = parsed.values;
  if (v.help) {
    console.log(USAGE);
    process.exit(0);
  }
  if (!v.input || !v["out-dir"]) {
    console.error("Error: 缺少 --input 或 --out-dir");
    console.log(USAGE);
    process.exit(1);
  }
  if (!FONT_DISPLAY.includes(v["font-display"])) {
    fail(`--font-display 须为 ${FONT_DISPLAY.join(" | ")}，收到: ${v["font-display"]}`);
  }
  return {
    input: path.resolve(v.input),
    outDir: path.resolve(v["out-dir"]),
    family: v.family,
    weight: v.weight,
    fontDisplay: v["font-display"],
    ttf: v.ttf,
  };
}

async function loadCnFontSplit() {
  // 1) 技能目录内安装（原生库最完整，最可靠）
  if (fs.existsSync(SKILL_LOCAL_ENTRY)) {
    return await import(pathToFileURL(SKILL_LOCAL_ENTRY).href);
  }
  // 2) 当前项目 node_modules
  const projectEntry = path.join(process.cwd(), "node_modules", "cn-font-split", "dist", "auto.mjs");
  if (fs.existsSync(projectEntry)) {
    return await import(pathToFileURL(projectEntry).href);
  }
  // 3) 全局安装
  try {
    const globalRoot = execSync("npm root -g", { encoding: "utf8" }).trim();
    const globalEntry = path.join(globalRoot, "cn-font-split", "dist", "auto.mjs");
    if (fs.existsSync(globalEntry)) {
      return await import(pathToFileURL(globalEntry).href);
    }
  } catch {
    /* fall through */
  }
  fail(`未找到 cn-font-split。请在技能目录执行: npm install（目录: ${SKILL_ROOT}）`);
}

/** 找一个能 import fontTools 的 Python：PYTHON 环境变量 → python3 → python → py */
function findPython() {
  const candidates = [process.env.PYTHON, "python3", "python", "py"].filter(Boolean);
  for (const exe of candidates) {
    const r = spawnSync(exe, ["-c", "import fontTools"], { encoding: "utf8" });
    if (r.status === 0) return exe;
  }
  return null;
}

/**
 * cn-font-split 当前实际固定产出 .woff2；--ttf 时用 fonttools 转为 .ttf，
 * 并同步改写 result.css / index.html 中的引用。
 */
function convertWoff2ShardsToTtf(outDir) {
  const py = `
import sys
from pathlib import Path
from fontTools.ttLib import TTFont

out = Path(sys.argv[1])
n = 0
for src in sorted(out.glob("*.woff2")):
    font = TTFont(str(src))
    font.flavor = None
    font.save(str(src.with_suffix(".ttf")))
    font.close()
    src.unlink()
    n += 1

for name in ("result.css", "index.html"):
    p = out / name
    if p.is_file():
        t = p.read_text(encoding="utf-8")
        t = t.replace(".woff2", ".ttf").replace('format("woff2")', 'format("truetype")').replace("format('woff2')", "format('truetype')")
        p.write_text(t, encoding="utf-8")
print(f"已将 {n} 个分片转为 ttf")
`.trim();

  const python = findPython();
  if (!python) {
    fail("--ttf 需要装有 fonttools 的 Python。请激活 venv 后重试，或设置环境变量 PYTHON 指向该解释器");
  }
  const r = spawnSync(python, ["-c", py, outDir], { encoding: "utf8" });
  if (r.status !== 0) fail(r.stderr || r.stdout || "fonttools 转换失败");
  if (r.stdout) process.stdout.write(r.stdout);
}

function human(n) {
  return n < 1024 ? `${n} B` : n < 1024 * 1024 ? `${(n / 1024).toFixed(1)} KB` : `${(n / 1024 / 1024).toFixed(1)} MB`;
}

function summarize(outDir, inputSize, ext) {
  const shards = fs.readdirSync(outDir).filter((f) => f.endsWith(ext));
  const sizes = shards.map((f) => fs.statSync(path.join(outDir, f)).size);
  const total = sizes.reduce((a, b) => a + b, 0);
  console.log("分包完成");
  console.log(`  输出目录: ${outDir}`);
  console.log(`  分片: ${shards.length} 个 ${ext}，合计 ${human(total)}（输入 ${human(inputSize)}），单片最大 ${human(Math.max(0, ...sizes))}`);
  console.log(`  引用: <link rel="stylesheet" href=".../${path.basename(outDir)}/result.css">，预览: ${path.join(outDir, "index.html")}`);
}

async function main() {
  const opts = readArgs();
  if (!fs.existsSync(opts.input)) fail(`输入文件不存在: ${opts.input}`);

  const { fontSplit } = await loadCnFontSplit();
  const css = { fontDisplay: opts.fontDisplay };
  if (opts.family) css.fontFamily = opts.family;
  if (opts.weight) css.fontWeight = String(opts.weight);

  fs.mkdirSync(opts.outDir, { recursive: true });
  await fontSplit({
    input: new Uint8Array(fs.readFileSync(opts.input)),
    outDir: opts.outDir,
    targetType: opts.ttf ? "ttf" : "woff2",
    css,
  });

  if (opts.ttf) {
    const files = fs.readdirSync(opts.outDir);
    if (files.some((f) => f.endsWith(".woff2")) && !files.some((f) => f.endsWith(".ttf"))) {
      convertWoff2ShardsToTtf(opts.outDir);
    }
  }

  summarize(opts.outDir, fs.statSync(opts.input).size, opts.ttf ? ".ttf" : ".woff2");
}

main().catch((err) => {
  if (err?.code === "ERR_FFI" || err?.message?.includes("dlopen")) {
    console.error("Error: cn-font-split 需要原生库。请在技能目录执行 npm install 并允许 postinstall 脚本。");
  }
  console.error(err);
  process.exit(1);
});
