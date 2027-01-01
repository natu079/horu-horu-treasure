#!/usr/bin/env python3
"""Build the tiny Japanese bitmap font used by HORU HORU TREASURE.

The game only needs a few dozen kana / punctuation glyphs.  This script
subsets the M+ bitmap font that ships with Pyxel's examples
(`umplus_j10r.bdf`, 1 MB, 7000+ glyphs) down to the characters that
actually appear in `main.py` (plus printable ASCII), producing a ~15 KB
`assets/horuhoru_j10.bdf` that is embedded in the web export.

Usage:
    python3 scripts/subset_font.py            # rewrite assets/horuhoru_j10.bdf
    python3 scripts/subset_font.py --big "ほるほるトレジャー"   # print BIG_GLYPHS literal

The source BDF is looked up in $UMPLUS_BDF first, then in the installed
`pyxel` package's examples/assets directory.
"""

import argparse
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_MAIN = os.path.join(ROOT, "main.py")
OUT_BDF = os.path.join(ROOT, "assets", "horuhoru_j10.bdf")
GLYPH_W, GLYPH_H = 10, 11


def find_source_bdf():
    env = os.environ.get("UMPLUS_BDF")
    if env:
        return env
    try:
        import pyxel
    except ImportError:
        sys.exit("error: pyxel is not installed and $UMPLUS_BDF is not set")
    base = os.path.dirname(os.path.abspath(pyxel.__file__))
    path = os.path.join(base, "examples", "assets", "umplus_j10r.bdf")
    if not os.path.exists(path):
        sys.exit("error: %s not found; set $UMPLUS_BDF to umplus_j10r.bdf" % path)
    return path


def parse_bdf(path):
    text = open(path, encoding="latin-1").read()
    header, rest = text.split("CHARS ", 1)
    body = rest.split("\n", 1)[1]
    glyphs = {}
    for block in re.findall(r"STARTCHAR.*?ENDCHAR\n", body, flags=re.S):
        m = re.search(r"ENCODING (-?\d+)", block)
        if m and int(m.group(1)) >= 0:
            glyphs[int(m.group(1))] = block
    return header, glyphs


def chars_in_main(path):
    """Printable ASCII plus every non-ASCII character inside string literals."""
    chars = set(chr(c) for c in range(32, 127))
    if os.path.exists(path):
        import ast
        tree = ast.parse(open(path, encoding="utf-8").read())
        docstrings = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                                 ast.AsyncFunctionDef)) and node.body:
                first = node.body[0]
                if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                        and isinstance(first.value.value, str)):
                    docstrings.add(id(first.value))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Constant) and isinstance(node.value, str)
                    and id(node) not in docstrings):
                chars |= set(ch for ch in node.value if ord(ch) >= 127 and not ch.isspace())
    return chars


def write_subset(src_path, dst_path, chars):
    header, glyphs = parse_bdf(src_path)
    missing = [ch for ch in sorted(chars) if ord(ch) >= 127 and ord(ch) not in glyphs]
    if missing:
        sys.exit("error: source font has no glyph for: %s" % "".join(missing))
    # ASCII punctuation is optional: keep whatever the source font has.
    codes = sorted(ch for ch in chars if ord(ch) in glyphs)
    out = [header, "CHARS %d\n" % len(codes)]
    for ch in codes:
        out.append(glyphs[ord(ch)])
    out.append("ENDFONT\n")
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    with open(dst_path, "w", encoding="latin-1", newline="\n") as f:
        f.write("".join(out))
    return len(codes)


def glyph_rows(block):
    m = re.search(r"BITMAP\n(.*?)ENDCHAR", block, flags=re.S)
    rows = []
    for line in m.group(1).strip().splitlines():
        bits = int(line.strip(), 16) >> (len(line.strip()) * 4 - GLYPH_W)
        rows.append("".join("1" if (bits >> (GLYPH_W - 1 - i)) & 1 else "0" for i in range(GLYPH_W)))
    return rows


def big_literal(src_path, text):
    _, glyphs = parse_bdf(src_path)
    print("BIG_GLYPHS = {")
    for ch in dict.fromkeys(text):
        if ord(ch) not in glyphs:
            sys.exit("error: source font has no glyph for %r" % ch)
        rows = glyph_rows(glyphs[ord(ch)])
        print('    "%s": (' % ch)
        for row in rows:
            print('        "%s",' % row)
        print("    ),")
    print("}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC_MAIN, help="source file whose characters are kept")
    ap.add_argument("--out", default=OUT_BDF)
    ap.add_argument("--big", metavar="TEXT", help="print BIG_GLYPHS literal for TEXT and exit")
    args = ap.parse_args()
    source = find_source_bdf()
    if args.big:
        big_literal(source, args.big)
        return
    chars = chars_in_main(args.src)
    n = write_subset(source, args.out, chars)
    print("wrote %s (%d glyphs, %d bytes)" % (args.out, n, os.path.getsize(args.out)))


if __name__ == "__main__":
    main()
