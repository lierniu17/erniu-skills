#!/usr/bin/env python3
"""
字体子集：按字符裁剪 TTF/OTF，导出单个 .woff2（推荐）或 .ttf；可选直接接着做 Web 分包。

  python subset.py --input 思源黑体.otf --output out/font.woff2
  python subset.py --input font.ttf --output out/font.woff2 --scan src/ --with-default
  python subset.py --input font.ttf --output out/font.woff2 --scan src/ --split-dir public/font

依赖：fonttools、brotli（见 reference/requirements.md，推荐在 venv 中安装）。
"""

from __future__ import annotations

import argparse
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_TEXT_FILE = SCRIPT_DIR / "default-chars.txt"
SPLIT_SCRIPT = SCRIPT_DIR / "split-for-web.mjs"

OUTPUT_FORMATS = {".woff2": "woff2", ".ttf": "ttf"}
DEFAULT_SCAN_EXTS = (
    ".html,.htm,.vue,.svelte,.astro,.jsx,.tsx,.js,.ts,.mjs,.cjs,"
    ".json,.md,.mdx,.css,.scss,.less,.txt,.wxml,.yaml,.yml,.xml,.csv"
)
SCAN_SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", ".nuxt", "out", "coverage", ".venv", "venv"}
MISSING_PREVIEW = 60


def fail(msg: str) -> "NoReturn":  # type: ignore[name-defined]
    print(f"Error: {msg}", file=sys.stderr)
    sys.exit(1)


def human_size(n: int) -> str:
    for unit in ("B", "KB", "MB"):
        if n < 1024 or unit == "MB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} MB"


def parse_args() -> tuple[argparse.Namespace, list[str]]:
    argv = sys.argv[1:]
    passthrough: list[str] = []
    if "--" in argv:
        i = argv.index("--")
        argv, passthrough = argv[:i], argv[i + 1 :]

    ap = argparse.ArgumentParser(
        description="按字符子集化字体，输出 .woff2 或 .ttf（由 --output 扩展名决定）；可选 --split-dir 直接分包。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
字符来源（可叠加；一个都不给时使用内置常用字表）:
  --text-file / --text / --scan / --unicodes，加 --with-default 可再并入内置常用字表

示例:
  %(prog)s --input font.ttf --output out/font.woff2
  %(prog)s --input font.ttf --output out/font.woff2 --scan src/ --with-default
  %(prog)s --input font.otf --output out/font.ttf --text "首页登录注册"
  %(prog)s --input font.ttf --output out/font.woff2 --split-dir public/font --family "MyFont" --font-display swap
  %(prog)s --input font.ttf --output out/font.woff2 --no-hinting -- --layout-features='*'
        """.strip(),
    )
    ap.add_argument("--input", "-i", type=Path, required=True, metavar="PATH", help="输入字体（.ttf / .otf）")
    ap.add_argument(
        "--output", "-o", type=Path, required=True, metavar="PATH",
        help="输出文件，扩展名决定格式：.woff2（推荐，体积最小）或 .ttf",
    )

    src = ap.add_argument_group("字符来源")
    src.add_argument("--text-file", type=Path, action="append", default=[], metavar="PATH", help="UTF-8 文本文件，可重复")
    src.add_argument("--text", action="append", default=[], metavar="STR", help="直接给出要保留的字符，可重复")
    src.add_argument("--scan", type=Path, action="append", default=[], metavar="DIR", help="扫描目录下源码中出现的字符，可重复")
    src.add_argument("--scan-ext", default=DEFAULT_SCAN_EXTS, metavar="EXTS", help="--scan 扫描的扩展名，逗号分隔（默认覆盖常见前端/文档类型）")
    src.add_argument("--unicodes", action="append", default=[], metavar="RANGES", help='码位范围，如 "U+4E00-9FFF,U+3000-303F"，可重复')
    src.add_argument("--with-default", action="store_true", help="在上述来源之外并入内置常用字表（3500 常用汉字 + 拉丁字母 + 标点）")

    opt = ap.add_argument_group("子集选项")
    opt.add_argument("--no-hinting", action="store_true", help="去掉 hinting 指令，可明显减小体积（Windows 小字号渲染可能略差）")

    split = ap.add_argument_group("分包（可选，需要 Node 18+ 与 cn-font-split）")
    split.add_argument("--split-dir", type=Path, metavar="DIR", help="子集完成后直接分包到该目录")
    split.add_argument("--family", metavar="NAME", help="分包 CSS 中的 font-family，默认取字体内名称")
    split.add_argument("--weight", metavar="W", help="分包 CSS 中的 font-weight，如 400 / 700")
    split.add_argument("--font-display", default="swap", choices=["auto", "block", "swap", "fallback", "optional"], help="分包 CSS 的 font-display（默认 swap）")

    args = ap.parse_args(argv)
    return args, passthrough


def collect_text(args: argparse.Namespace) -> tuple[str, list[str]]:
    """返回 (字符集合文本, 来源说明列表)。"""
    parts: list[str] = []
    notes: list[str] = []

    for f in args.text_file:
        if not f.is_file():
            fail(f"字符文件不存在: {f}")
        parts.append(f.read_text(encoding="utf-8"))
        notes.append(f"文件 {f}")

    for t in args.text:
        parts.append(t)
    if args.text:
        notes.append(f"--text ×{len(args.text)}")

    exts = {e.strip().lower() if e.strip().startswith(".") else "." + e.strip().lower() for e in args.scan_ext.split(",") if e.strip()}
    for d in args.scan:
        if not d.is_dir():
            fail(f"--scan 目录不存在: {d}")
        n_files = 0
        for root, dirs, files in os.walk(d):
            dirs[:] = [x for x in dirs if x not in SCAN_SKIP_DIRS]
            for name in files:
                if Path(name).suffix.lower() in exts:
                    try:
                        parts.append((Path(root) / name).read_text(encoding="utf-8", errors="ignore"))
                        n_files += 1
                    except OSError:
                        pass
        notes.append(f"扫描 {d}（{n_files} 个文件）")

    if args.unicodes:
        notes.append(f"码位 {', '.join(args.unicodes)}")

    has_source = bool(args.text_file or args.text or args.scan or args.unicodes)
    if args.with_default or not has_source:
        parts.append(DEFAULT_TEXT_FILE.read_text(encoding="utf-8"))
        notes.append("内置常用字表")

    return "".join(parts), notes


def visible_chars(text: str) -> list[str]:
    """去重、排序，去掉控制字符/换行等不需要字形的字符。"""
    out = set()
    for ch in text:
        cat = unicodedata.category(ch)
        if cat.startswith("C") or ch in "\r\n\t":
            continue
        out.add(ch)
    return sorted(out)


def find_node() -> str | None:
    return shutil.which("node")


def main() -> int:
    args, passthrough = parse_args()

    try:
        from fontTools import subset as ft_subset
        from fontTools.ttLib import TTFont
    except ImportError:
        fail("未安装 fonttools。请按 reference/requirements.md 在 venv 中安装：pip install fonttools brotli")

    # fonttools 会对不认识的表（如 meta）打 WARNING，对使用者没有意义
    logging.getLogger("fontTools").setLevel(logging.ERROR)

    inp: Path = args.input
    if not inp.is_file():
        fail(f"输入字体不存在: {inp}")
    if inp.suffix.lower() not in (".ttf", ".otf"):
        fail(f"输入须为 .ttf 或 .otf，收到: {inp.suffix or '(无扩展名)'}")

    out: Path = args.output
    fmt = OUTPUT_FORMATS.get(out.suffix.lower())
    if fmt is None:
        fail(f"--output 扩展名须为 .woff2 或 .ttf（不支持 {out.suffix or '无扩展名'}）。浏览器场景推荐 .woff2")
    if out.resolve() == inp.resolve():
        fail("--output 与 --input 是同一个文件，会覆盖原字体，请换一个输出路径")

    if fmt == "woff2":
        try:
            import brotli  # noqa: F401
        except ImportError:
            fail("输出 WOFF2 需要 brotli：pip install brotli")

    text, notes = collect_text(args)
    chars = visible_chars(text)

    options = ft_subset.Options()
    if args.no_hinting:
        options.hinting = False
    if passthrough:
        options.parse_opts(passthrough)
    options.flavor = "woff2" if fmt == "woff2" else None

    font = TTFont(str(inp), lazy=False)
    cmap = font.getBestCmap() or {}
    glyphs_before = len(font.getGlyphOrder())
    is_cff = "CFF " in font or "CFF2" in font

    unicodes: list[int] = []
    for r in args.unicodes:
        unicodes.extend(ft_subset.parse_unicodes(r))
    missing = [c for c in chars if ord(c) not in cmap and not c.isspace()]

    subsetter = ft_subset.Subsetter(options=options)
    subsetter.populate(text="".join(chars), unicodes=unicodes)
    subsetter.subset(font)
    glyphs_after = len(font.getGlyphOrder())

    out.parent.mkdir(parents=True, exist_ok=True)
    # 先写同目录临时文件再替换，避免中途失败留下半个文件，也绝不触碰输入文件
    fd, tmp_name = tempfile.mkstemp(prefix=".subset-", suffix=out.suffix, dir=out.parent)
    os.close(fd)
    try:
        ft_subset.save_font(font, tmp_name, options)
        os.replace(tmp_name, out)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
    font.close()

    size_in, size_out = inp.stat().st_size, out.stat().st_size
    print("子集完成")
    print(f"  输入: {inp}  ({human_size(size_in)}, {glyphs_before} 字形)")
    print(f"  输出: {out}  ({human_size(size_out)}, {glyphs_after} 字形, {fmt}, 为原体积的 {size_out * 100 / size_in:.2f}%)")
    print(f"  字符来源: {'；'.join(notes)}，共 {len(chars)} 个字符")
    if is_cff and fmt == "ttf":
        print("  提示: 输入为 CFF 轮廓（OTF），.ttf 输出内部仍是 CFF 轮廓；浏览器场景建议输出 .woff2")
    if missing:
        preview = "".join(missing[:MISSING_PREVIEW]) + (" …" if len(missing) > MISSING_PREVIEW else "")
        print(f"  ⚠ 字体中缺少 {len(missing)} 个字符（页面上会回退到系统字体）: {preview}")

    if args.split_dir:
        node = find_node()
        if not node:
            fail("未找到 node，无法分包。请安装 Node 18+，或去掉 --split-dir 只做子集")
        cmd = [node, str(SPLIT_SCRIPT), "--input", str(out), "--out-dir", str(args.split_dir), "--font-display", args.font_display]
        if args.family:
            cmd += ["--family", args.family]
        if args.weight:
            cmd += ["--weight", args.weight]
        env = dict(os.environ, PYTHON=sys.executable)
        print(flush=True)
        return subprocess.run(cmd, env=env).returncode

    return 0


if __name__ == "__main__":
    sys.exit(main())
