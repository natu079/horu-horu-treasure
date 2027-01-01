#!/usr/bin/env python3
"""Generate home-screen icons, favicons and manifest.json (stdlib only).

Usage: python3 scripts/make_icons.py <output_dir>
The icons are drawn as 32x32 pixel art and scaled up with nearest neighbour,
so they stay crisp at every size and need no image library.
"""
import json
import os
import struct
import sys
import zlib

# Pyxel default palette
BLACK = (0, 0, 0); NAVY = (29, 43, 83); PURPLE = (126, 37, 83); TEAL = (0, 135, 80)
MAROON = (171, 82, 54); BLUE = (95, 87, 79); LGRAY = (194, 195, 199); WHITE = (255, 241, 232)
CRIMSON = (255, 0, 77); BROWN = (255, 163, 0); YELLOW = (255, 236, 39); MINT = (0, 228, 54)
SLATE = (41, 173, 255); GRAY = (131, 118, 156); PINK = (255, 119, 168); CREAM = (255, 204, 170)


class Pixel:
    def __init__(self, bg):
        self.bg = bg
        self.n = 32
        self.g = [[bg] * self.n for _ in range(self.n)]

    def px(self, x, y, col):
        if 0 <= x < self.n and 0 <= y < self.n:
            self.g[y][x] = col

    def rect(self, x, y, w, h, col):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.px(xx, yy, col)

    def circ(self, cx, cy, r, col):
        for yy in range(self.n):
            for xx in range(self.n):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.px(xx, yy, col)


ICON_BG = NAVY
APP_NAME = "ほるほるトレジャー / HORU HORU TREASURE"
SHORT_NAME = "ほるほる"
DESCRIPTION = "たまを おとして たからを ほる、こども向けメダルゲーム。"
THEME_COLOR = "#1d2b53"


def DRAW_ICON(p):
    # deep underground backdrop with a few glints
    p.rect(0, 0, 32, 32, NAVY)
    for x, y in ((3, 5), (29, 4), (4, 14), (17, 2), (2, 19)):
        p.px(x, y, SLATE)
    # dirt blocks: two chunky rows, with one block already dug out
    for by in (20, 27):
        for bx in (1, 11, 21):
            if (bx, by) == (11, 20):
                continue
            p.rect(bx, by, 9, 5, BROWN)
            p.rect(bx, by + 4, 9, 1, MAROON)
            p.rect(bx + 2, by + 1, 2, 2, MAROON)
            p.px(bx + 6, by + 1, YELLOW)
    # the dug-out gap shows a little blue gem
    p.rect(11, 20, 9, 5, NAVY)
    p.rect(15, 20, 1, 1, SLATE)
    p.circ(15, 22, 2, SLATE)
    p.px(14, 21, WHITE)
    p.px(15, 24, SLATE)
    # bouncing ball with sparkle trail
    p.rect(17, 4, 2, 2, WHITE)
    p.px(20, 2, CREAM)
    p.circ(13, 11, 6, NAVY)
    p.circ(13, 11, 5, WHITE)
    p.circ(12, 10, 2, CREAM)
    p.px(10, 9, WHITE)
    # gold coin
    p.circ(26, 12, 4, MAROON)
    p.circ(26, 12, 3, YELLOW)
    p.rect(25, 10, 2, 5, CREAM)
    # sparkle
    p.rect(4, 11, 3, 1, YELLOW)
    p.rect(5, 10, 1, 3, YELLOW)


def render(size, zoom):
    """Draw the 32x32 art centered and zoomed; returns RGB bytes."""
    p = Pixel(ICON_BG)
    DRAW_ICON(p)
    out = bytearray(size * size * 3)
    for y in range(size):
        for x in range(size):
            # map output pixel back into the scaled 32x32 artwork
            nx = int((x / size * 32 - 16) / zoom + 16)
            ny = int((y / size * 32 - 16) / zoom + 16)
            col = p.g[ny][nx] if 0 <= nx < 32 and 0 <= ny < 32 else ICON_BG
            i = (y * size + x) * 3
            out[i], out[i + 1], out[i + 2] = col
    return bytes(out)


def write_png(path, size, rgb):
    raw = bytearray()
    stride = size * 3
    for y in range(size):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "dist"
    os.makedirs(out, exist_ok=True)
    for name, size, zoom in (
        ("icon-512.png", 512, 1.0),
        ("icon-192.png", 192, 1.0),
        ("apple-touch-icon.png", 180, 1.0),
        ("icon-maskable-512.png", 512, 0.8),
        ("favicon-32.png", 32, 1.0),
        ("favicon-16.png", 16, 1.0),
    ):
        write_png(os.path.join(out, name), size, render(size, zoom))
    manifest = {
        "name": APP_NAME, "short_name": SHORT_NAME, "description": DESCRIPTION,
        "lang": "ja", "start_url": "./", "scope": "./", "display": "standalone",
        "orientation": "portrait", "background_color": THEME_COLOR,
        "theme_color": THEME_COLOR,
        "icons": [
            {"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("Wrote icons + manifest.json to %s" % out)


if __name__ == "__main__":
    main()
