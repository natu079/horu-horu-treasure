"""HORU HORU TREASURE — a gentle portrait dig-and-drop medal game for kids, made with Pyxel.

Drop a bouncy ball from the auto-scanning bucket: everywhere it rolls gets dug
up, and buried treasures (coins, gems, bags, chests) peek out of the blocks
covering them.  A treasure is yours only when ALL of its blocks are dug.
Press the big 「とる！」 button (only when no ball is rolling) to turn the pot
into real medals.  A ball that lands in a magma pit fails the round at once
("おしい！"), and a brand-new stage begins.  Dug blocks charge the JP gauge:
when it is full the next round is followed by the golden JP double-up
challenge (landing slots turn into magma and the pot doubles x2 -> x4 -> x8).

Everything is one file plus one tiny bitmap font.  Designed for portrait
phones (180x320, 9:16): big 12px dirt blocks, fat pegs, one big ball at a
time, a big drop bucket and huge buttons.  Mouse, touch and keyboard all work,
and a free 「おこづかい」 (allowance) arrives if medals ever run out, so little
kids can never get stuck.
"""

import json
import math
import random

import pyxel

# ---------------------------------------------------------------------------
# Tunables
# ---------------------------------------------------------------------------
WIDTH, HEIGHT = 180, 320
FPS = 30
DT = 1.0 / FPS

# Pyxel default palette names
BLACK, NAVY, PURPLE, TEAL, MAROON, BLUE = 0, 1, 2, 3, 4, 5
LGRAY, WHITE, CRIMSON, BROWN, YELLOW, MINT = 6, 7, 8, 9, 10, 11
SLATE, GRAY, PINK, CREAM = 12, 13, 14, 15

SAVE_KEY = "horu_horu_treasure_v1"
SAVE_FILE = "horu_horu_treasure_save.json"
FONT_FILE = "assets/horuhoru_j10.bdf"

# Sound slots: 0-2 are the looping BGM (lead, harmony, bass), 10+ are effects.
# The three BGM voices use channels 0-2; every effect shares channel 3.
BGM_LEAD, BGM_HARMONY, BGM_BASS = 0, 1, 2
SFX_CH = 3
SND_UI = 10
SND_DROP = 11
SND_BOUNCE_A = 12
SND_BOUNCE_B = 13
SND_COIN = 14
SND_GEM = 15
SND_BAG = 16
SND_CHEST = 17
SND_COLLECT = 18
SND_ALARM = 19
SND_BURN = 20
SND_CLEAR = 21
SND_ALLOW = 22
SND_DENY = 23
SND_PLOP = 24
SND_SAFE = 25
SND_NEXT = 26
SND_JP = 27
SND_JP_READY = 28

# ---------------------------------------------------------------------------
# Layout (180 x 320, portrait)
# ---------------------------------------------------------------------------
HUD_H = 22
FIELD_X, FIELD_Y, FIELD_W, FIELD_H = 6, 22, 168, 230
FIELD_RIGHT = FIELD_X + FIELD_W          # 174
FIELD_BOTTOM = FIELD_Y + FIELD_H         # 252
FIELD_RECT = (FIELD_X, FIELD_Y, FIELD_W, FIELD_H)

DIRT_Y0 = 44                             # top of the diggable dirt (rail/bucket strip is 22..44)
CELL = 12                                # big chunky dirt blocks
COLS, ROWS = 14, 16                      # 14*12 = 168, 16*12 = 192 (one row fewer than before)
SLOT_Y = DIRT_Y0 + ROWS * CELL           # 236: slot mouths start here
SLOT_H = FIELD_BOTTOM - SLOT_Y           # 16
SLOT_X0, SLOT_W, NSLOTS = 6, 28, 6       # 6 slots -> 6..174

# The big drop bucket scans left/right on the rail above the dirt.  A tap
# anywhere on the field drops the ball from wherever the bucket is right now.
LAUNCH_MARGIN = 18                       # keeps the 34px-wide bucket inside the field
LAUNCH_SPEED = 96.0                      # px/s

# HUD pills and buttons
HUD_BANK = (2, 3, 50, 16)
HUD_POT = (55, 3, 50, 16)
SOUND_BTN = (147, 4, 14, 14)
PAUSE_BTN = (163, 4, 14, 14)
COLLECT_BTN = (10, 285, 160, 30)
BOOST_BTN = (146, 271, 30, 15)           # icon button: opens the boost shop
HOME_BTN = (158, 256, 17, 15)            # small house button: back to title

# Title screen buttons
TITLE_START_BTN = (14, 150, 138, 40)
TITLE_HOWTO_BTN = (8, 290, 86, 22)
TITLE_CAPSULE_BTN = (98, 290, 76, 22)
TITLE_SOUND_BTN = (162, 4, 14, 14)

# Boost shop overlay (screen == "boost")
BOOST_POWER_BTN = (18, 102, 144, 44)
BOOST_GUARD_BTN = (18, 150, 144, 44)
BOOST_CLOSE_BTN = (40, 206, 100, 28)

# Capsule toy screen (screen == "capsule")
CAPSULE_DRAW_BTN = (14, 128, 152, 30)
CAPSULE_BACK_BTN = (40, 260, 100, 28)
CAPSULE_TILE_X0, CAPSULE_TILE_Y0 = 22, 164
CAPSULE_TILE_W, CAPSULE_TILE_H = 40, 40
CAPSULE_TILE_GAP_X, CAPSULE_TILE_GAP_Y = 8, 4

# Tutorial (how to play) overlay
TUTORIAL_OK_BTN = (30, 244, 120, 34)
TUTORIAL_CARD_YS = (40, 103, 166)
TUTORIAL_CARD_H = 60

# Pause overlay
PAUSE_RESUME_BTN = (24, 88, 132, 30)
PAUSE_HOWTO_BTN = (24, 126, 132, 22)
PAUSE_SOUND_BTN = (24, 154, 132, 22)
PAUSE_TITLE_BTN = (24, 182, 132, 22)

# Where flying coins should land (icon centres in the HUD)
BANK_ICON_POS = (HUD_BANK[0] + 7, HUD_BANK[1] + 8)
POT_ICON_POS = (HUD_POT[0] + 7, HUD_POT[1] + 8)

# ---------------------------------------------------------------------------
# Ball physics (big ball, tuned for the 168 x 204 field: ~3.8 s per ball)
# ---------------------------------------------------------------------------
BALL_R = 6.5
PEG_R = 3.2
BALL_START_Y = 36.0
GRAVITY = 240.0
PEG_REST = 0.50
PEG_FRICTION = 0.97
PEG_KICK = 8.0
WALL_REST = 0.55
MAX_SPEED = 200.0
SUBSTEPS = 4
MAX_BALL_AGE = 9.0
DIG_RADIUS = 18.5
MAX_BALLS = 1              # one ball at a time (no rapid-fire drops)
NORMAL_SINK = 0.30         # seconds a safely landed ball takes to sink
TITLE_GUARD_TIME = 0.60    # no taps accepted right after the title appears
TITLE_TAP_HOLD = 0.35      # a tap during the guard keeps it waiting (no tap-through)


def _make_pegs():
    # Wide ~37px spacing: the bigger ball rolls between the pegs instead of
    # ricocheting forever.  The outer pegs at x=16 and x=164 sit close to the
    # walls so a ball dropped near the left/right edge always bounces back in
    # instead of slipping straight down along the wall.
    pegs = []
    for ri, y in enumerate((62, 88, 114, 140, 166, 192, 218)):
        xs = (16, 52, 90, 128, 164) if ri % 2 == 0 else (34, 71, 109, 146)
        for x in xs:
            pegs.append((float(x), float(y)))
    return tuple(pegs)


PEGS = _make_pegs()

# ---------------------------------------------------------------------------
# Balance
# ---------------------------------------------------------------------------
START_MEDALS = 30
BALL_COST = 1
ALLOWANCE = 10             # free medals when you run out
ALLOW_DELAY = 0.8          # seconds of being broke before the allowance comes
CLEAR_TIME = 2.8           # stage-clear celebration length
SPARKLE_PERIOD = 2.6       # how often a hidden treasure twinkles under the dirt
SPARKLE_TIME = 0.46

# Medal sinks: one-ball boosts (in play) and the capsule toy (hats for the mole)
BOOST_POWER_COST = 5       # パワフルボール: the next ball digs a wider area
BOOST_GUARD_COST = 3       # まぐまガード: the next ball is safe even in magma
BOOST_DIG_RADIUS = 30.0    # dig radius while a power ball is rolling
CAPSULE_COST = 10          # medals for one capsule
HATS = (
    ("none", "なし"),
    ("red", "あかい ぼうし"),
    ("straw", "むぎわら ぼうし"),
    ("blue", "みずいろ ぼうし"),
    ("crown", "おうさま かんむり"),
    ("flower", "はなかざり"),
    ("green", "みどり ぼうし"),
)

# JP gauge & JP challenge ("JPチャレンジ": a golden double-up bonus layer)
# The gauge is charged by DUG DIRT BLOCKS (1 block = 1 point): dig JP_MAX blocks
# in normal stages and the next round is followed by the JP challenge.
JP_MAX = 2000
JP_MULT_MAX = 8            # JP double-up cap: x2 -> x4 -> x8
JP_BONUS = 30              # clear bonus of the JP bonus layer
JP_TREASURE_COUNTS = (("coin", 4), ("gem", 4), ("bag", 4), ("chest", 4))
JP_COLS = (2, 11)          # dense inner area, so a JP layer is quick to dig up
JP_ROWS = (2, 14)

TREASURE_VALUE = {"coin": 1, "gem": 3, "bag": 5, "chest": 10}
# Every treasure hides under several dirt blocks: all of its blocks must be
# dug up before the treasure comes out (just like buried treasure in the arcade).
TREASURE_SIZES = {"coin": (2, 1), "gem": (2, 2), "bag": (2, 2), "chest": (3, 2)}
# On-screen sprite scale for each treasure (8x8 art -> 12x12 / 24x24 px).
TREASURE_SCALE = {"coin": 1.5, "gem": 3.0, "bag": 3.0, "chest": 3.0}
TREASURE_COLS = (2, 11)    # inclusive cell range where treasures may hide
TREASURE_ROWS = (2, 14)    # top-left cell range (16 dirt rows: 0..15)

# Four rotating underground themes: (stage - 1) % 4
THEMES = (
    {
        "name": "つち", "dirt": BROWN, "dark": MAROON, "light": CREAM,
        "edge": YELLOW, "bg": (MAROON, PURPLE, NAVY), "bg_dot": SLATE,
        "rail": NAVY, "peg": GRAY, "peg_in": LGRAY, "crumb": (MAROON, YELLOW),
    },
    {
        "name": "すな", "dirt": YELLOW, "dark": BROWN, "light": CREAM,
        "edge": CREAM, "bg": (BROWN, MAROON, PURPLE), "bg_dot": YELLOW,
        "rail": MAROON, "peg": GRAY, "peg_in": LGRAY, "crumb": (BROWN, CREAM),
    },
    {
        "name": "うみ", "dirt": TEAL, "dark": BLUE, "light": MINT,
        "edge": MINT, "bg": (BLUE, NAVY, BLACK), "bg_dot": LGRAY,
        "rail": NAVY, "peg": LGRAY, "peg_in": WHITE, "crumb": (BLUE, MINT),
    },
    {
        "name": "ほし", "dirt": PURPLE, "dark": NAVY, "light": PINK,
        "edge": PINK, "bg": (NAVY, BLACK, BLACK), "bg_dot": WHITE,
        "rail": BLACK, "peg": LGRAY, "peg_in": WHITE, "crumb": (NAVY, PINK),
    },
    {
        # special gold theme, only used by the JP challenge
        "name": "きん", "dirt": MAROON, "dark": PURPLE, "light": YELLOW,
        "edge": YELLOW, "bg": (PURPLE, NAVY, BLACK), "bg_dot": YELLOW,
        "rail": PURPLE, "peg": YELLOW, "peg_in": CREAM, "crumb": (PURPLE, YELLOW),
    },
)
NORMAL_THEME_COUNT = 4     # the four themes cycled by stage_theme()
JP_THEME = NORMAL_THEME_COUNT  # index of the gold theme in THEMES


def treasure_counts(stage):
    """How many of each treasure hide in a layer (stage is 1-based)."""
    s = max(1, int(stage))
    return (
        ("coin", 5 + min(3, (s - 1) // 2)),
        ("gem", 2 + min(3, s // 3)),
        ("bag", 1 + min(2, s // 4)),
        ("chest", 1 + min(2, s // 6)),
    )


def magma_count(stage):
    """Magma slots are capped at 2: every round ends when you cash out or burn."""
    s = max(1, int(stage))
    return 1 if s <= 2 else 2


def stage_bonus(stage):
    return 5 + max(1, int(stage))


def stage_theme(stage):
    return (max(1, int(stage)) - 1) % NORMAL_THEME_COUNT


# ---------------------------------------------------------------------------
# MML: BGM and sound effects
# ---------------------------------------------------------------------------
BGM_MML = {
    BGM_LEAD: (
        "T132 Q64 @2 V24 "
        "O4 E8 G8 >C8 <G8 E8 G8 >C8 D8 "
        "O4 E8 >C8 <A8 G8 A8 >C8 <G4 "
        "O4 F8 A8 >C8 <A8 G8 A8 F4 "
        "O4 G8 B8 >D8 <B8 G8 A8 B4 "
        "O4 E8 G8 >C8 <G8 E8 G8 >C8 <B8 "
        "O4 A8 >C8 E8 D8 C8 <A8 G4 "
        "O4 D8 F8 A8 F8 G8 B8 >D8 <B8 "
        "O4 E8 G8 >C8 <G8 E8 D8 C4 "
        "O4 A8 F8 A8 >C8 <A8 F8 A8 >C8 "
        "O4 >C8 <G8 E8 G8 >C8 <G8 E8 G8 "
        "O4 A8 F8 A8 >C8 <A8 >D8 <A8 F8 "
        "O4 G8 B8 >D8 <B8 G8 A8 B8 >D8 "
        "O4 E8 G8 B8 >E8 <B8 G8 A8 B8 "
        "O4 A8 >C8 E8 C8 <A8 >C8 <B8 G8 "
        "O4 F8 A8 >C8 <A8 G8 B8 >D8 <B8 "
        "O4 E8 G8 >C8 <G8 E8 D8 C4"
    ),
    BGM_HARMONY: (
        "T132 Q58 @1 V13 "
        "O3 >C8 E8 G8 E8 O3 >C8 E8 G8 E8 "
        "O3 A8 >C8 E8 C8 O3 A8 >C8 E8 C8 "
        "O3 F8 A8 >C8 <A8 O3 F8 A8 >C8 <A8 "
        "O3 G8 B8 >D8 <B8 O3 G8 B8 >D8 <B8 "
        "O3 >C8 E8 G8 E8 O3 >C8 E8 G8 E8 "
        "O3 A8 >C8 E8 C8 O3 A8 >C8 E8 C8 "
        "O4 D8 F8 A8 F8 O3 G8 B8 >D8 <B8 "
        "O3 >C8 E8 G8 E8 O3 >C8 E8 G8 E8 "
        "O3 F8 A8 >C8 <A8 O3 F8 A8 >C8 <A8 "
        "O3 >C8 E8 G8 E8 O3 >C8 E8 G8 E8 "
        "O4 D8 F8 A8 F8 O4 D8 F8 A8 F8 "
        "O3 G8 B8 >D8 <B8 O3 G8 B8 >D8 <B8 "
        "O4 E8 G8 B8 G8 O4 E8 G8 B8 G8 "
        "O3 A8 >C8 E8 C8 O3 A8 >C8 E8 C8 "
        "O3 F8 A8 >C8 <A8 O3 G8 B8 >D8 <B8 "
        "O3 >C8 E8 G8 E8 O3 >C8 E8 G8 E8"
    ),
    BGM_BASS: (
        "T132 Q70 @0 V40 "
        "O2 C4 G8 >C8 <C4 G8 >C8 "
        "O2 A4 >E8 A8 <A4 >E8 A8 "
        "O2 F4 >C8 F8 <F4 >C8 F8 "
        "O2 G4 >D8 G8 <G4 >D8 G8 "
        "O2 C4 G8 >C8 <C4 G8 >C8 "
        "O2 A4 >E8 A8 <A4 >E8 A8 "
        "O2 D4 A8 >D8 <G4 >D8 G8 "
        "O2 C4 G8 >C8 <C4 G8 >C8 "
        "O2 F4 >C8 F8 <F4 >C8 F8 "
        "O2 C4 G8 >C8 <C4 G8 >C8 "
        "O2 D4 A8 >D8 <D4 A8 >D8 "
        "O2 G4 >D8 G8 <G4 >D8 G8 "
        "O2 E4 B8 >E8 <E4 B8 >E8 "
        "O2 A4 >E8 A8 <A4 >E8 A8 "
        "O2 F4 >C8 F8 <G4 >D8 G8 "
        "O2 C4 G8 >C8 <C4 G8 >C8"
    ),
}

SFX_MML = {
    SND_UI: "T360 Q60 @1 V28 O6 E16",
    SND_DROP: "T420 Q60 @1 V30 O5 C16 E16 G16",
    SND_BOUNCE_A: "T520 Q50 @1 V12 O5 C32",
    SND_BOUNCE_B: "T520 Q50 @1 V12 O5 E32",
    SND_COIN: "T360 Q65 @2 V34 O5 E16 G16",
    SND_GEM: "T340 Q65 @2 V40 O5 C16 E16 G16 >C32",
    SND_BAG: "T320 Q65 @2 V42 O4 G16 >C16 E16 G16",
    SND_CHEST: "T280 Q70 @2 V46 O4 C16 E16 G16 >C16 <G16 A16 >C16 <G16 >C8",
    SND_COLLECT: "T300 Q70 @2 V48 O5 C16 E16 G16 >C16 <G16 >C8",
    SND_ALARM: "T300 Q60 @1 V38 O5 G16 C16 G16 C16 G16 C16 G16 C16",
    SND_BURN: "T280 Q70 @1 V38 O4 G16 F16 E16 D16 C16 <B16 <A16 G16",
    SND_CLEAR: (
        "T200 Q72 @2 V50 O4 C16 E16 G16 >C8 <G8 "
        ">C16 E16 G16 >C8 <G16 A16 >C16 <A16 "
        "G16 B16 >D16 <B16 >C2"
    ),
    SND_ALLOW: "T320 Q65 @2 V42 O5 E16 G16 >C16 <G8 E8 G8 >C8",
    SND_DENY: "T300 Q60 @0 V24 O3 C16 R16 C16",
    SND_PLOP: "T400 Q60 @0 V30 O3 G16",
    SND_SAFE: "T400 Q65 @2 V32 O5 C16 E16 G16",
    SND_NEXT: "T320 Q65 @2 V38 O4 G16 >C16 E16 G16 >C16",
    SND_JP: "T210 Q72 @2 V52 O4 G16 >C16 E16 G16 >C16 <G16 >C16 E16 G16 >C16 <G16 A16 >C16 D16 G16 >C4",
    SND_JP_READY: "T300 Q70 @2 V50 O5 E16 G16 >C16 E16 >C8",
}

# Softer / more frequent effects never cut an important jingle short, and an
# already playing important jingle is not replaced by another one.
SFX_PRIORITY = {
    SND_BOUNCE_A: 1, SND_BOUNCE_B: 1, SND_DROP: 1, SND_DENY: 1,
    SND_PLOP: 1, SND_SAFE: 1,
    SND_COIN: 2, SND_UI: 2, SND_NEXT: 2,
    SND_GEM: 3, SND_BAG: 3, SND_CHEST: 3, SND_COLLECT: 3, SND_ALARM: 3,
    SND_BURN: 3, SND_CLEAR: 3, SND_ALLOW: 3, SND_JP: 3, SND_JP_READY: 3,
}

# ---------------------------------------------------------------------------
# Tiny helpers
# ---------------------------------------------------------------------------


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def _in(x, y, r):
    return r[0] <= x < r[0] + r[2] and r[1] <= y < r[1] + r[3]


def capsule_tile_rect(idx):
    """Rect of collection tile `idx` (0-based: hat ids 1..len(HATS)-1)."""
    col, row = idx % 3, idx // 3
    return (CAPSULE_TILE_X0 + col * (CAPSULE_TILE_W + CAPSULE_TILE_GAP_X),
            CAPSULE_TILE_Y0 + row * (CAPSULE_TILE_H + CAPSULE_TILE_GAP_Y),
            CAPSULE_TILE_W, CAPSULE_TILE_H)


def _hash(a, b):
    """Cheap deterministic integer hash (for dirt speckles and glints)."""
    h = (a * 374761393 + b * 668265263 + 0x9E3779B9) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h ^ (h >> 16)) & 0xFFFFFFFF


def fmt_num(n):
    """Compact medal counter: plain digits below 100000, then 万 / 億."""
    n = int(n)
    if n < 100000:
        return str(n)
    if n < 100000000:
        s = "%.1f" % (n / 10000.0)
        return (s[:-2] if s.endswith(".0") else s) + "万"
    s = "%.1f" % (n / 100000000.0)
    return (s[:-2] if s.endswith(".0") else s) + "億"


# ---------------------------------------------------------------------------
# Bitmap Japanese font (subset of M+ / umplus 10px, see assets/LICENSE-umplus.txt)
# ---------------------------------------------------------------------------
_FONT = None


def get_font():
    global _FONT
    if _FONT is None:
        try:
            _FONT = pyxel.Font(FONT_FILE)
        except Exception:
            import os
            here = os.path.dirname(os.path.abspath(__file__))
            _FONT = pyxel.Font(os.path.join(here, FONT_FILE))
    return _FONT


def jp_text(x, y, s, col, align="left", shadow=None):
    """Draw a string with the Japanese bitmap font. Returns its pixel width."""
    f = get_font()
    w = f.text_width(s)
    if align == "center":
        x = x - w / 2.0
    elif align == "right":
        x = x - w
    x = int(round(x))
    y = int(round(y))
    if shadow is not None:
        pyxel.text(x + 1, y + 1, s, shadow, f)
    pyxel.text(x, y, s, col, f)
    return w


def jp_width(s):
    return get_font().text_width(s)


# Big 2x glyphs for the logo, big buttons and banners.
# Generated from the same bitmap font with:
#   python3 scripts/subset_font.py --big "ほるトレジャースタートわかった！つづけるステージクリアあそびかたひとやすみとだいせいこうおしまりらゲッ"
BIG_GLYPHS = {
    "ほ": (
        "0000000000",
        "0101111110",
        "0100001000",
        "1000001000",
        "1001111110",
        "1000001000",
        "1000111000",
        "1001001100",
        "0101001010",
        "0100110000",
        "0000000000",
    ),
    "る": (
        "0000000000",
        "0011111000",
        "0000010000",
        "0000100000",
        "0001110000",
        "0110001000",
        "0001100100",
        "0010010100",
        "0010011000",
        "0001110000",
        "0000000000",
    ),
    "ト": (
        "0000000000",
        "0010000000",
        "0010000000",
        "0010000000",
        "0011000000",
        "0010110000",
        "0010001100",
        "0010000000",
        "0010000000",
        "0010000000",
        "0000000000",
    ),
    "レ": (
        "0000000000",
        "0010000000",
        "0010000000",
        "0010000000",
        "0010000000",
        "0010000000",
        "0010000010",
        "0010000100",
        "0010011000",
        "0011100000",
        "0000000000",
    ),
    "ジ": (
        "0000000100",
        "0110010010",
        "0001101000",
        "0000000000",
        "0110000010",
        "0001100010",
        "0000000100",
        "0000001000",
        "0000110000",
        "0111000000",
        "0000000000",
    ),
    "ャ": (
        "0000000000",
        "0000000000",
        "0000000000",
        "0001000000",
        "0001000000",
        "0001011100",
        "0011100100",
        "0000101000",
        "0000100000",
        "0000100000",
        "0000000000",
    ),
    "ー": (
        "0000000000",
        "0000000000",
        "0000000000",
        "0000000000",
        "0100000000",
        "0011111110",
        "0000000000",
        "0000000000",
        "0000000000",
        "0000000000",
        "0000000000",
    ),
    "ス": (
        "0000000000",
        "0000000000",
        "0111111000",
        "0000001000",
        "0000001000",
        "0000010000",
        "0000010000",
        "0000101000",
        "0011000100",
        "1100000100",
        "0000000000",
    ),
    "タ": (
        "0001000000",
        "0001000000",
        "0001111100",
        "0001000100",
        "0010100100",
        "0100010100",
        "0000001000",
        "0000001000",
        "0000110000",
        "0111000000",
        "0000000000",
    ),
    "わ": (
        "0010000000",
        "0010000000",
        "0010011000",
        "1110100100",
        "0011000010",
        "0010000010",
        "0110000010",
        "1010000010",
        "0010000100",
        "0010011000",
        "0000000000",
    ),
    "か": (
        "0001000000",
        "0001000000",
        "0001000100",
        "1111100100",
        "0010010010",
        "0010010010",
        "0010010010",
        "0100010000",
        "0100010000",
        "0001100000",
        "0000000000",
    ),
    "っ": (
        "0000000000",
        "0000000000",
        "0000000000",
        "0000000000",
        "0000110000",
        "0111001000",
        "0000000100",
        "0000000100",
        "0000001000",
        "0001110000",
        "0000000000",
    ),
    "た": (
        "0001000000",
        "0001000000",
        "1111111000",
        "0001000000",
        "0001011110",
        "0010000000",
        "0010001000",
        "0010010000",
        "0100010000",
        "0100001110",
        "0000000000",
    ),
    "！": (
        "0000000000",
        "0000100000",
        "0000100000",
        "0000100000",
        "0000100000",
        "0000100000",
        "0000000000",
        "0000000000",
        "0000100000",
        "0000000000",
        "0000000000",
    ),
    "つ": (
        "0000000000",
        "0000000000",
        "0001110000",
        "1110001000",
        "0000000100",
        "0000000100",
        "0000000100",
        "0000011000",
        "0011100000",
        "0000000000",
        "0000000000",
    ),
    "づ": (
        "0000100100",
        "0000010010",
        "0001110000",
        "1110001000",
        "0000000100",
        "0000000100",
        "0000000100",
        "0000011000",
        "0011100000",
        "0000000000",
        "0000000000",
    ),
    "け": (
        "0000001000",
        "0100001000",
        "0100001000",
        "1001111110",
        "1000001000",
        "1000001000",
        "1000001000",
        "1000001000",
        "0100010000",
        "0101100000",
        "0000000000",
    ),
    "テ": (
        "0000000000",
        "0111111100",
        "0000000000",
        "0000000000",
        "1111111110",
        "0000100000",
        "0000100000",
        "0000100000",
        "0001000000",
        "0110000000",
        "0000000000",
    ),
    "ク": (
        "0001000000",
        "0001000000",
        "0001111100",
        "0001000100",
        "0010000100",
        "0100000100",
        "0000001000",
        "0000001000",
        "0000110000",
        "0011000000",
        "0000000000",
    ),
    "リ": (
        "0000000000",
        "0010001000",
        "0010001000",
        "0010001000",
        "0010001000",
        "0010001000",
        "0000001000",
        "0000001000",
        "0000010000",
        "0001100000",
        "0000000000",
    ),
    "ア": (
        "0000000000",
        "0000000000",
        "0111111110",
        "0000000010",
        "0000100100",
        "0000101000",
        "0000100000",
        "0000100000",
        "0001000000",
        "0110000000",
        "0000000000",
    ),
    "あ": (
        "0001000000",
        "0001000000",
        "1111111110",
        "0001000000",
        "0011111000",
        "0110010100",
        "1010100010",
        "1010100010",
        "0111000100",
        "0000011000",
        "0000000000",
    ),
    "そ": (
        "0000000000",
        "0011111100",
        "0000001000",
        "0000010000",
        "0000100000",
        "0111111110",
        "0000100000",
        "0001000000",
        "0001000000",
        "0000111000",
        "0000000000",
    ),
    "び": (
        "0000000100",
        "0000010010",
        "1111001000",
        "0001000000",
        "0010001000",
        "0010001100",
        "0100001010",
        "0100001000",
        "0100010000",
        "0011100000",
        "0000000000",
    ),
    "ひ": (
        "0000000000",
        "0000010000",
        "1111010000",
        "0001001000",
        "0010001100",
        "0010001010",
        "0100001000",
        "0100001000",
        "0100010000",
        "0011100000",
        "0000000000",
    ),
    "と": (
        "0000000000",
        "0001000000",
        "0001000000",
        "0001000000",
        "0000101100",
        "0000110000",
        "0001000000",
        "0010000000",
        "0010000000",
        "0001111100",
        "0000000000",
    ),
    "や": (
        "0000010000",
        "0010010000",
        "0010010000",
        "0010111100",
        "1111001010",
        "0001000010",
        "0001001100",
        "0000100000",
        "0000100000",
        "0000100000",
        "0000000000",
    ),
    "す": (
        "0000010000",
        "0000010000",
        "1111111110",
        "0000010000",
        "0001110000",
        "0010010000",
        "0010010000",
        "0001110000",
        "0000100000",
        "0011000000",
        "0000000000",
    ),
    "み": (
        "0000000000",
        "0111100000",
        "0000100100",
        "0000100100",
        "0000100100",
        "0111111100",
        "1001000110",
        "1001000100",
        "0110001000",
        "0000110000",
        "0000000000",
    ),
    "だ": (
        "0010000100",
        "0010010010",
        "1111101000",
        "0010000000",
        "0010111100",
        "0100000000",
        "0100010000",
        "0100100000",
        "1000100000",
        "1000011100",
        "0000000000",
    ),
    "い": (
        "0000000000",
        "0000000000",
        "0100000000",
        "0100000100",
        "1000000100",
        "1000000010",
        "1000000010",
        "0100100010",
        "0011000000",
        "0000000000",
        "0000000000",
    ),
    "せ": (
        "0000001000",
        "0010001000",
        "0010001000",
        "0010011110",
        "1111101000",
        "0010001000",
        "0010011000",
        "0010000000",
        "0010000000",
        "0001111100",
        "0000000000",
    ),
    "こ": (
        "0000000000",
        "0000000000",
        "0011111000",
        "0000000000",
        "0000000000",
        "0000000000",
        "0010000000",
        "0100000000",
        "0100000100",
        "0011111000",
        "0000000000",
    ),
    "う": (
        "0000000000",
        "0001100000",
        "0000011000",
        "0000000000",
        "0001111000",
        "0110000100",
        "0000000100",
        "0000000100",
        "0000011000",
        "0001100000",
        "0000000000",
    ),
    "お": (
        "0001000000",
        "0001000000",
        "0111110100",
        "0001000010",
        "0001000000",
        "0011111000",
        "0101000100",
        "1001000010",
        "1001000010",
        "0110001100",
        "0000000000",
    ),
    "し": (
        "0000000000",
        "0010000000",
        "0010000000",
        "0010000000",
        "0100000000",
        "0100000000",
        "0100000100",
        "0100000100",
        "0010001000",
        "0001110000",
        "0000000000",
    ),
    "ま": (
        "0000010000",
        "0000010000",
        "1111111110",
        "0000010000",
        "0111111100",
        "0000010000",
        "0011110000",
        "0100011000",
        "0100010100",
        "0011100000",
        "0000000000",
    ),
    "り": (
        "0000000000",
        "0010001000",
        "0010001000",
        "0010001000",
        "0010001000",
        "0010101000",
        "0001001000",
        "0000001000",
        "0000010000",
        "0001100000",
        "0000000000",
    ),
    "ら": (
        "0000000000",
        "0011000000",
        "0000110000",
        "0000000000",
        "0100000000",
        "0101111000",
        "0110000100",
        "0000000100",
        "0000001000",
        "0011110000",
        "0000000000",
    ),
    "ゲ": (
        "0100000100",
        "0100010010",
        "0100001000",
        "0111111100",
        "1000100000",
        "1000100000",
        "0000100000",
        "0000100000",
        "0001000000",
        "0110000000",
        "0000000000",
    ),
    "ッ": (
        "0000000000",
        "0000000000",
        "0000000000",
        "0000000000",
        "0010100100",
        "0010100100",
        "0010100100",
        "0000000100",
        "0000001000",
        "0001110000",
        "0000000000",
    ),
    "カ": (
        "0000100000",
        "0000100000",
        "0000100000",
        "0111111110",
        "0000100010",
        "0000100010",
        "0000100010",
        "0001000010",
        "0001000010",
        "0110001100",
        "0000000000",
    ),
    "プ": (
        "0000001100",
        "0000010010",
        "1111110010",
        "0000001100",
        "0000001000",
        "0000001000",
        "0000010000",
        "0000010000",
        "0001100000",
        "0110000000",
        "0000000000",
    ),
    "セ": (
        "0001000000",
        "0001000000",
        "0001000110",
        "0001011010",
        "0011100010",
        "1101000100",
        "0001001000",
        "0001000000",
        "0001000000",
        "0000111110",
        "0000000000",
    ),
    "ル": (
        "0000000000",
        "0000100000",
        "0100100000",
        "0100100000",
        "0100100010",
        "0100100010",
        "0100100100",
        "0100100100",
        "1000101000",
        "1000110000",
        "0000000000",
    ),
    "ブ": (
        "0000100100",
        "0000010010",
        "1111111100",
        "0000000100",
        "0000000100",
        "0000000100",
        "0000001000",
        "0000001000",
        "0000110000",
        "0111000000",
        "0000000000",
    ),
}

BIG_SCALE = 2
BIG_ADVANCE = 10 * BIG_SCALE


def draw_big_text(x, y, s, col, outline=BLACK, shadow=None, align="left",
                  col_fn=None, dy_fn=None):
    """Draw text with the embedded 2x bitmap glyphs (with outline / shadow)."""
    w = len(s) * BIG_ADVANCE
    if align == "center":
        x = x - w / 2.0
    elif align == "right":
        x = x - w
    x = int(round(x))
    y = int(round(y))

    def run(pass_kind):
        for i, ch in enumerate(s):
            rows = BIG_GLYPHS.get(ch)
            if rows is None:
                continue
            dy = dy_fn(i) if dy_fn else 0
            bx = x + i * BIG_ADVANCE
            by = y + dy
            if pass_kind == 0:      # shadow
                bx += 2
                by += 3
                c = shadow
            elif pass_kind == 1:    # outline
                bx -= 1
                by -= 1
                c = outline
            else:
                c = col_fn(i) if col_fn else col
            for ry, row in enumerate(rows):
                for cx, bit in enumerate(row):
                    if bit == "1":
                        size = 4 if pass_kind == 1 else BIG_SCALE
                        pyxel.rect(bx + cx * BIG_SCALE, by + ry * BIG_SCALE,
                                   size, size, c)

    if shadow is not None:
        run(0)
    if outline is not None:
        run(1)
    run(2)
    return w


# ---------------------------------------------------------------------------
# Sprites (ASCII pixel art -> Pyxel Image, colour index 0 is transparent)
# ---------------------------------------------------------------------------
PALETTE_CHARS = {
    "n": NAVY, "m": MAROON, "y": YELLOW, "c": CREAM, "s": SLATE,
    "l": LGRAY, "w": WHITE, "r": CRIMSON, "a": GRAY, "o": BROWN,
    "i": PINK, "p": PURPLE, "t": TEAL, "b": BLUE, "g": MINT, "k": BLACK,
}

MOLE_NORMAL = (
    "..........nnnnn.........",
    ".......nnnyyyyynnn......",
    "......nyyyyyyyyyyyn.....",
    ".....nyywwyayayyyyyn....",
    "....nyywwwawwyayyyyyn...",
    "...nyyywwwayyyayyyyyyn..",
    "..nyyyyywwyayayyyyyyyyn.",
    ".nyyyyyyyyyyyyyyyyyyyyyn",
    "nmmmmmmmmmmmmmmmmmmmmmmn",
    ".nmmmmmmmmmmmmmmmmmmmmn.",
    ".noooonnooooooooonnoooon",
    ".nooooooooooooooooooooon",
    ".nooooownoooooownoooooon",
    "..noooonnoooooonnooooon.",
    "...nnooooooooooooooonn..",
    "...niiooooooooooooiion..",
    "...noooooocwiicoooooon..",
    "...noooocciiiiiccoooon..",
    "...nooocccciiiccccooon..",
    "....noocccccccccccoon...",
    "....nooccnccccncccoon...",
    ".....nooccnnnncccoon....",
    ".....nooocccccccooon....",
    "......nnooooooooonn.....",
)

MOLE_HAPPY = (
    "..........nnnnn.........",
    ".......nnnyyyyynnn......",
    "......nyyyyyyyyyyyn.....",
    ".....nyywwyayayyyyyn....",
    "....nyywwwawwyayyyyyn...",
    "...nyyywwwayyyayyyyyyn..",
    "..nyyyyywwyayayyyyyyyyn.",
    ".nyyyyyyyyyyyyyyyyyyyyyn",
    "nmmmmmmmmmmmmmmmmmmmmmmn",
    ".nmmmmmmmmmmmmmmmmmmmmn.",
    ".noooonnooooooooonnoooon",
    ".noooooonooooooonoooooon",
    ".nooooonnnooooonnnooooon",
    "..nooonooooooonooooooon.",
    "...nnooooooooooooooonn..",
    "...niiooooooooooooiion..",
    "...noooooocwiicoooooon..",
    "...noooocciiiiiccoooon..",
    "...nooocccciiiccccooon..",
    "....noocccccccccccoon...",
    "....nooccccpppccccoon...",
    ".....nooccprrrpccoon....",
    ".....nooocprrrpcooon....",
    "......nnooooooooonn.....",
)

MOLE_WORRIED = (
    "..........nnnnn.........",
    ".......nnnyyyyynnn......",
    "......nyyyyyyyyyyyn.....",
    ".....nyywwyayayyyyyn....",
    "....nyywwwawwyayyyyyn...",
    "...nyyywwwayyyayyyyyyn..",
    "..nyyyyywwyayayyyyyysyn.",
    ".nyyyyyyyyyyyyyyyyyyswyn",
    "nmmmmmmmmmmmmmmmmmmmmmmn",
    ".nmmmmmmmmmmmmmmmmmmmmn.",
    ".noooonnoooooooonnnoooon",
    ".noooooonoooooonooooooon",
    ".nooooownoooooownoooooon",
    "..noooonnoooooonnooooon.",
    "...nnooooooooooooooonn..",
    "...niiooooooooooooiion..",
    "...noooooocwiicoooooon..",
    "...noooocciiiiiccoooon..",
    "...nooocccciiiccccooon..",
    "....noocccccccccccoon...",
    "....nooccccppcccccoon...",
    ".....noocccppccccoon....",
    ".....nooocccccccooon....",
    "......nnooooooooonn.....",
)

MOLE_SAD = (
    "..........nnnnn.........",
    ".......nnnyyyyynnn......",
    "......nyyyyyyyyyyyn.....",
    ".....nyywwyayayyyyyn....",
    "....nyywwwawwyayyyyyn...",
    "...nyyywwwayyyayyyyyyn..",
    "..nyyyyywwyayayyyyyyyyn.",
    ".nyyyyyyyyyyyyyyyyyyyyyn",
    "nmmmmmmmmmmmmmmmmmmmmmmn",
    ".nmmmmmmmmmmmmmmmmmmmmn.",
    ".noooonnooooooooonnoooon",
    ".nooooooooooooooooooooon",
    ".nooooownoooooownoooooon",
    "..noooonnoooooonnooooon.",
    "...nnooooooooooooooonn..",
    "...niisoooooooooosiion..",
    "...noosooocwiicoosooon..",
    "...nossocciiiiiccssoon..",
    "...nosscccciiicccssoon..",
    "....noocccccccccccoon...",
    "....noocccppppccccoon...",
    ".....noocpccccpccoon....",
    ".....nooocccccccooon....",
    "......nnooooooooonn.....",
)

COIN = (
    "..mmmm..",
    ".myyyym.",
    "myyccyym",
    "mycyycym",
    "mycyycym",
    "myyccyym",
    ".myyyym.",
    "..mmmm..",
)

GEM = (
    "..ssss..",
    ".slllls.",
    "slwccwls",
    "sllcclls",
    ".slllls.",
    "..slls..",
    "...ss...",
    "........",
)

BAG = (
    "...mm...",
    "..m..m..",
    ".mmmmmm.",
    ".mccccm.",
    "mccyyccm",
    "mccyyccm",
    ".mccccm.",
    "..mmmm..",
)

CHEST = (
    ".nnnnnn.",
    "nyyyyyyn",
    "nyrrrrrn",
    "nnnnnnnn",
    "nmrrrrmn",
    "nmryyrmn",
    "nmrrrrmn",
    ".nnnnnn.",
)

SPK_ON = (
    "......w..",
    "....www..",
    "..wwwww.w",
    "wwwwwww.w",
    "wwwwwww.w",
    "wwwwwww.w",
    "..wwwww.w",
    "....www..",
    "......w..",
)

SPK_OFF = (
    "......a..",
    "....aaa..",
    "..aaaaa.a",
    "aaaaaaa.a",
    "aaaaaaa.a",
    "aaaaaaa.a",
    "..aaaaa.a",
    "....aaa..",
    "......a..",
)

PAUSE_ICON = (
    ".........",
    ".www.www.",
    ".www.www.",
    ".www.www.",
    ".www.www.",
    ".www.www.",
    ".www.www.",
    ".www.www.",
    ".........",
)

WARN_ICON = (
    "....r....",
    "...rrr...",
    "...ryr...",
    "..rryrr..",
    "..ryyyr..",
    ".rryyyrr.",
    ".ryyyyyr.",
    "rrrrrrrrr",
    ".........",
)

# Hats for the mole (16x7, drawn at mole top-left + (4, -1)).
HAT_ART = {
    "red": (
        "....nnnnnnnn....",
        "..nnrrrrrrrrnn..",
        ".nrrrrrrrrrrrrn.",
        "nrrrrrrrrrrrrrrn",
        "nrrrrwwwwwwrrrrn",
        "nnnnnnnnnnnnnnnn",
        "................",
    ),
    "straw": (
        "....nnnnnnnn....",
        "..nnyyyyyyyynn..",
        ".nyyyyyyyyyyyyn.",
        "nnnnnnnnnnnnnnnn",
        "nrrrrrrrrrrrrrrn",
        "nnnnnnnnnnnnnnnn",
        "................",
    ),
    "blue": (
        "....nnnnnnnn....",
        "..nnbbbbbbbbnn..",
        ".nbbbbbbbbbbbbn.",
        "nbbbbbbbbbbbbbbn",
        "nbbbbwwwwwwbbbbn",
        "nnnnnnnnnnnnnnnn",
        "................",
    ),
    "crown": (
        "..n..n..n..n..n.",
        ".nynynynynynynyn",
        ".nyyyyyyyyyyyyy.",
        ".nyryyyyyyyyryyn",
        ".nyyyyyyyyyyyyy.",
        ".nnnnnnnnnnnnnnn",
        "................",
    ),
    "flower": (
        "..........nn....",
        ".........niin...",
        "........niyyin..",
        ".........niin...",
        "..........nn....",
        "................",
        "................",
    ),
    "green": (
        "....nnnnnnnn....",
        "..nnggggggggnn..",
        ".nggggggggggggn.",
        "nggggggggggggggn",
        "ngggggwwwwwwgggn",
        "nnnnnnnnnnnnnnnn",
        "................",
    ),
}

IC_HOME = (
    ".....n.....",
    "....nrn....",
    "...nrrrn...",
    "..nrrrrrn..",
    ".nrrrrrrrn.",
    "nnnnnnnnnnn",
    ".ncccccccn.",
    ".ncccncccn.",
    ".ncccncccn.",
    ".ncccncccn.",
    ".nnnnnnnnn.",
)

IC_BOOST = (
    ".....nn....",
    "....nyn....",
    "...nyn.....",
    "..nyn......",
    ".nyyyyn....",
    "..nnnyyn...",
    ".....nyn...",
    "....nyn....",
    "...nyn.....",
    "...nn......",
    "...........",
)

IC_POWER = (
    "...nnnnn...",
    "..nyyyyyn..",
    ".nywwwwwyn.",
    "nywwwwwwwyn",
    "nywwwwwwwyn",
    "nywwwwwwwyn",
    "nywwwwwwwyn",
    ".nywwwwwyn.",
    "..nyyyyyn..",
    "...nnnnn...",
    "...........",
)

IC_GUARD = (
    ".nnnnnnnnn.",
    "ngggggggggn",
    "ngwwggggggn",
    "ngwwggggggn",
    "ngggggggggn",
    "ngggggggggn",
    ".ngggggggn.",
    "..ngggggn..",
    "...ngggn...",
    "....ngn....",
    ".....n.....",
)

SPRITE_ART = {
    "mole_normal": MOLE_NORMAL, "mole_happy": MOLE_HAPPY,
    "mole_worried": MOLE_WORRIED, "mole_sad": MOLE_SAD,
    "coin": COIN, "gem": GEM, "bag": BAG, "chest": CHEST,
    "spk_on": SPK_ON, "spk_off": SPK_OFF, "pause": PAUSE_ICON,
    "warn": WARN_ICON, "ic_home": IC_HOME,
    "ic_boost": IC_BOOST, "ic_power": IC_POWER, "ic_guard": IC_GUARD,
}
for _hname, _hrows in HAT_ART.items():
    SPRITE_ART["hat_" + _hname] = _hrows

_SPR = {}


def _ensure_sprites():
    if _SPR:
        return
    for name, rows in SPRITE_ART.items():
        h = len(rows)
        w = len(rows[0])
        img = pyxel.Image(w, h)
        for yy, row in enumerate(rows):
            for xx, ch in enumerate(row):
                col = PALETTE_CHARS.get(ch)
                if col is not None:
                    img.pset(xx, yy, col)
        _SPR[name] = (img, w, h)


def blit(name, x, y, scale=1.0):
    """Draw sprite `name` with its top-left at (x, y) (optionally scaled)."""
    img, w, h = _SPR[name]
    if scale == 1.0:
        pyxel.blt(int(round(x)), int(round(y)), img, 0, 0, w, h, colkey=0)
    else:
        dx = int(round(x + w * (scale - 1.0) / 2.0))
        dy = int(round(y + h * (scale - 1.0) / 2.0))
        pyxel.blt(dx, dy, img, 0, 0, w, h, colkey=0, scale=scale)


# ---------------------------------------------------------------------------
# Save / load
# ---------------------------------------------------------------------------
def load_save():
    try:
        import js
        raw = js.window.localStorage.getItem(SAVE_KEY)
        if raw:
            return json.loads(raw)
    except Exception:
        pass
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def write_save(data):
    raw = json.dumps(data, separators=(",", ":"))
    try:
        import js
        js.window.localStorage.setItem(SAVE_KEY, raw)
        return True
    except Exception:
        pass
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            f.write(raw)
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Input
# ---------------------------------------------------------------------------
class Inp:
    __slots__ = ("px", "py", "pressed", "held", "confirm", "cancel",
                 "key_m", "key_p")

    def __init__(self, px=0.0, py=0.0, pressed=False, held=False,
                 confirm=False, cancel=False, key_m=False, key_p=False):
        self.px = float(px)
        self.py = float(py)
        self.pressed = bool(pressed)
        self.held = bool(held)
        self.confirm = bool(confirm)
        self.cancel = bool(cancel)
        self.key_m = bool(key_m)
        self.key_p = bool(key_p)


# ---------------------------------------------------------------------------
# Particles
# ---------------------------------------------------------------------------
class Particle:
    __slots__ = ("kind", "x", "y", "vx", "vy", "life", "max_life", "col",
                 "size", "text", "grav", "sx", "sy", "tx", "ty", "delay",
                 "spin")

    def __init__(self, kind, x, y, vx=0.0, vy=0.0, life=0.6, col=YELLOW,
                 size=2, text="", grav=0.0, tx=0.0, ty=0.0, delay=0.0,
                 spin=0.0):
        self.kind = kind
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.life = self.max_life = float(life)
        self.col = col
        self.size = size
        self.text = text
        self.grav = float(grav)
        self.sx = float(x)
        self.sy = float(y)
        self.tx = float(tx)
        self.ty = float(ty)
        self.delay = float(delay)
        self.spin = float(spin)


# ---------------------------------------------------------------------------
# Ball
# ---------------------------------------------------------------------------
class Ball:
    __slots__ = ("x", "y", "vx", "vy", "age", "state", "slot", "timer",
                 "trail", "power", "guard")

    def __init__(self, x, y, vx, vy):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.age = 0.0
        self.state = "fly"      # fly -> normal | magma -> done
        self.slot = 0
        self.timer = 0.0
        self.trail = []
        self.power = False      # パワフルボール: wider dig radius
        self.guard = False      # まぐまガード: magma slots are safe


# ---------------------------------------------------------------------------
# Game
# ---------------------------------------------------------------------------
STAT_KEYS = ("balls", "treasures", "collected", "lost", "clears", "bonus",
             "allowances", "play_time", "jp_clears")


class Game:
    def __init__(self, save=True, saved=None, rng=None, audio=True):
        self.save_enabled = bool(save)
        self.rng = rng if rng is not None else random.Random()
        self.t = 0.0
        self.frame = 0
        self.particles = []
        self.bounce_cd = 0.0
        self.save_timer = 0.0

        # persisted
        self.medals = START_MEDALS
        self.stage = 1
        self.best_stage = 1
        self.jp_gauge = 0
        self.sound_on = True
        self.tutorial_seen = False
        self.hats = set()           # owned hat ids (1..len(HATS)-1)
        self.hat = 0                # equipped hat id (0 = none)
        self.stats = {k: (0.0 if k == "play_time" else 0) for k in STAT_KEYS}

        data = saved if saved is not None else (load_save() if self.save_enabled else None)
        self._load_state(data)

        # screen state
        self.screen = "title"
        self.tutorial_return = "title"
        self.mole_mood = "normal"
        self.mole_mood_t = 0.0
        self.msg = None             # {"text", "col", "t"}
        self.mode = "stage"         # "stage" | "jp"
        self.clear_title = "ステージクリア！"
        self.clear_sub = "ボーナス +0"
        self.jp_bump = 0.0
        self.sfx_prio = 0
        self.boost_power = False    # next ball is a power ball
        self.boost_guard = False    # next ball has magma guard
        self.capsule_msg = None     # {"text", "col"}
        self.title_guard = TITLE_GUARD_TIME   # ignore taps just after title opens
        self.jp_mult = 1            # JP double-up multiplier (1, 2, 4, 8)

        # stage runtime (filled by gen_stage)
        self.theme = 0
        self.dig = set()
        self.treasures = []
        self.treasure_at = {}
        self.found_count = 0
        self.total_count = 0
        self.magma = ()
        self.balls = []
        self.launcher_x = FIELD_X + FIELD_W * 0.5
        self.launcher_dir = 1
        self.pot = 0
        self.pot_bump = 0.0
        self.bank_bump = 0.0
        self.collect_flash = 0.0
        self.deny_flash = 0.0
        self.clear_t = 0.0
        self.clear_bonus = 0
        self.shake_t = 0.0
        self.allow_t = 0.0
        self.gen_stage(self.stage)

        _ensure_sprites()
        self.bgm_playing = False
        if audio:
            self._setup_audio()
            if self.sound_on:
                self._start_bgm()

    # ---- persistence -----------------------------------------------------
    def _load_state(self, data):
        if not isinstance(data, dict):
            return

        def inum(key, default, lo=0, hi=None):
            try:
                v = int(data.get(key, default))
            except Exception:
                return default
            if v < lo:
                return lo
            if hi is not None and v > hi:
                return hi
            return v

        self.medals = inum("medals", START_MEDALS, 0, 999999999)
        self.stage = inum("stage", 1, 1, 9999)
        self.best_stage = max(self.stage, inum("best_stage", 1, 1, 9999))
        self.jp_gauge = inum("jp_gauge", 0, 0, JP_MAX)
        self.sound_on = bool(data.get("sound_on", True))
        self.tutorial_seen = bool(data.get("tutorial_seen", False))
        self.hats = set()
        raw_hats = data.get("hats", ())
        if isinstance(raw_hats, (list, tuple, set)):
            for v in raw_hats:
                try:
                    iv = int(v)
                except Exception:
                    continue
                if 1 <= iv < len(HATS):
                    self.hats.add(iv)
        self.hat = inum("hat", 0, 0, len(HATS) - 1)
        if self.hat not in self.hats:
            self.hat = 0
        st = data.get("stats")
        if isinstance(st, dict):
            for k in STAT_KEYS:
                if k not in st:
                    continue
                try:
                    v = float(st[k])
                    if not math.isfinite(v) or v < 0:
                        continue
                    self.stats[k] = v if k == "play_time" else int(v)
                except Exception:
                    pass

    def save_data(self):
        return {
            "v": 1,
            "medals": int(self.medals),
            "stage": int(self.stage),
            "best_stage": int(self.best_stage),
            "jp_gauge": int(self.jp_gauge),
            "hats": sorted(int(h) for h in self.hats),
            "hat": int(self.hat),
            "sound_on": bool(self.sound_on),
            "tutorial_seen": bool(self.tutorial_seen),
            "stats": dict(self.stats),
        }

    def save_game(self):
        if not self.save_enabled:
            return False
        return write_save(self.save_data())

    # ---- audio -----------------------------------------------------------
    def _setup_audio(self):
        for num, text in BGM_MML.items():
            pyxel.sounds[num].mml(text)
        pyxel.musics[0].set([BGM_LEAD], [BGM_HARMONY], [BGM_BASS])
        for num, text in SFX_MML.items():
            pyxel.sounds[num].mml(text)

    def _start_bgm(self):
        if self.sound_on and not self.bgm_playing:
            pyxel.playm(0, loop=True)
            self.bgm_playing = True

    def _stop_bgm(self):
        pyxel.stop()
        self.bgm_playing = False

    def _poll_sfx(self):
        if self.sfx_prio > 0:
            try:
                if pyxel.play_pos(SFX_CH) is None:
                    self.sfx_prio = 0
            except Exception:
                self.sfx_prio = 0

    def sfx(self, snd, ch=None):
        """Play a sound effect on the shared SFX channel (ch is ignored)."""
        if not self.sound_on:
            return
        prio = SFX_PRIORITY.get(snd, 3)
        try:
            busy = pyxel.play_pos(SFX_CH) is not None
        except Exception:
            busy = False
        if busy and prio <= self.sfx_prio:
            return
        pyxel.play(SFX_CH, snd)
        self.sfx_prio = prio

    def toggle_sound(self):
        self.sound_on = not self.sound_on
        if self.sound_on:
            self.sfx(SND_UI, ch=2)
            if self.screen != "pause":
                self._start_bgm()
        else:
            self._stop_bgm()
        self.save_game()
        return self.sound_on

    # ---- stage generation ------------------------------------------------
    def _make_treasure(self, kind, c, r, w, h):
        cells = tuple((r + dr) * COLS + (c + dc) for dr in range(h) for dc in range(w))
        return {
            "c": c, "r": r, "w": w, "h": h, "kind": kind,
            "cells": cells, "key": cells[0], "found": False,
            "value": TREASURE_VALUE[kind],
            "cx": FIELD_X + (c + w * 0.5) * CELL,
            "cy": DIRT_Y0 + (r + h * 0.5) * CELL,
        }

    def _pack_layout(self, kinds, cols, rows, rng, sizes=None):
        """Pack multi-block treasures (largest first) into the cell rectangle."""
        sizes = TREASURE_SIZES if sizes is None else sizes
        items = list(kinds)
        rng.shuffle(items)
        items.sort(key=lambda k: -(sizes[k][0] * sizes[k][1]))
        c0, c1 = cols
        r0, r1 = rows
        occupied = set()
        placed = []
        for kind in items:
            w, h = sizes[kind]
            for _ in range(500):
                c = rng.randint(c0, c1 - w + 1)
                r = rng.randint(r0, r1 - h + 1)
                blocks = {(c + dc, r + dr) for dc in range(w) for dr in range(h)}
                if blocks & occupied:
                    continue
                occupied |= blocks
                placed.append((kind, c, r, w, h))
                break
            else:
                return None
        return placed

    def _place_all(self, kinds, cols, rows, rng, sizes=None):
        for _ in range(60):
            placed = self._pack_layout(kinds, cols, rows, rng, sizes)
            if placed is not None:
                return placed
        raise RuntimeError("could not pack treasures into the layer")

    def _fill_field(self, placed):
        """Install packed treasures and reset the diggable field state."""
        self.treasures = []
        self.treasure_at = {}
        for kind, c, r, w, h in placed:
            tr = self._make_treasure(kind, c, r, w, h)
            self.treasures.append(tr)
            for key in tr["cells"]:
                self.treasure_at[key] = tr
        self.total_count = len(self.treasures)
        self.found_count = 0
        self.dig = set()
        self.balls = []
        self.pot = 0
        self.allow_t = 0.0
        self.launcher_x = FIELD_X + FIELD_W * 0.5
        self.launcher_dir = 1

    def gen_stage(self, stage):
        """Build a fresh normal layer: buried treasures, magma slots, empty dirt."""
        self.mode = "stage"
        self.clear_t = 0.0
        self.jp_mult = 1
        self.stage = max(1, int(stage))
        self.theme = stage_theme(self.stage)
        rng = random.Random(7919 * self.stage + 12345)
        kinds = []
        for kind, n in treasure_counts(self.stage):
            kinds.extend([kind] * n)
        placed = self._place_all(kinds, TREASURE_COLS, TREASURE_ROWS, rng)
        self._fill_field(placed)
        n_magma = magma_count(self.stage)
        slots = list(range(NSLOTS))
        rng.shuffle(slots)
        self.magma = tuple(sorted(slots[:n_magma]))

    def gen_jp_stage(self):
        """Dense golden double-up layer: every landing slot becomes magma."""
        self.mode = "jp"
        self.clear_t = 0.0
        self.jp_mult = 1
        self.theme = JP_THEME
        rng = random.Random(7919 * self.stage + 555)
        kinds = []
        for kind, n in JP_TREASURE_COUNTS:
            kinds.extend([kind] * n)
        placed = self._place_all(kinds, JP_COLS, JP_ROWS, rng)
        self._fill_field(placed)
        self.magma = ()

    def ball_cost(self):
        """Medals needed for the next ball (JP challenge balls are free)."""
        return 0 if self.mode == "jp" else BALL_COST

    def jp_ready(self):
        return self.jp_gauge >= JP_MAX and self.mode != "jp"

    def _charge_jp(self, blocks=1):
        """Charge the JP gauge by dug dirt blocks (normal stages only)."""
        if self.mode != "stage" or blocks <= 0 or self.jp_gauge >= JP_MAX:
            return
        before = self.jp_gauge
        self.jp_gauge = min(JP_MAX, self.jp_gauge + int(blocks))
        self.jp_bump = 0.25
        if before < JP_MAX <= self.jp_gauge:
            self.msg = {"text": "JPチャレンジ かいほう！", "col": YELLOW, "t": 2.0}
            self.sfx(SND_JP_READY, ch=3)

    # ---- title / tutorial / pause -----------------------------------------
    def start_game(self):
        self.sfx(SND_UI, ch=2)
        if not self.tutorial_seen:
            self.screen = "tutorial"
            self.tutorial_return = "play"
            return
        self.screen = "play"

    def open_tutorial(self, return_to):
        self.tutorial_return = return_to
        self.screen = "tutorial"
        self.sfx(SND_UI, ch=2)

    def finish_tutorial(self, ok=True):
        target = self.tutorial_return
        self.sfx(SND_UI, ch=2)
        if target == "play":
            if ok:
                if not self.tutorial_seen:
                    self.tutorial_seen = True
                    self.save_game()
                self.screen = "play"
            else:
                self.screen = "title"
                self.title_guard = TITLE_GUARD_TIME
            return
        self.screen = target if target in ("title", "pause", "boost") else "title"
        if self.screen == "title":
            self.title_guard = TITLE_GUARD_TIME

    def pause(self):
        if self.screen != "play":
            return
        self.screen = "pause"
        self._stop_bgm()
        self.save_game()

    def resume(self):
        if self.screen != "pause":
            return
        self.screen = "play"
        self.sfx(SND_UI, ch=2)
        self._start_bgm()

    def to_title(self):
        self.screen = "title"
        self.balls = []
        self.shake_t = 0.0
        self.boost_power = False
        self.boost_guard = False
        self.title_guard = TITLE_GUARD_TIME
        self.save_game()
        self._start_bgm()

    # ---- medal sinks: boosts & capsule toy --------------------------------
    def open_boost(self):
        if self.screen != "play":
            return
        self.screen = "boost"
        self.sfx(SND_UI, ch=2)

    def close_boost(self):
        if self.screen != "boost":
            return
        self.screen = "play"
        self.sfx(SND_UI, ch=2)

    def buy_boost(self, kind):
        """Spend medals on a one-ball boost.  Returns True when armed."""
        if kind == "power":
            cost, armed = BOOST_POWER_COST, self.boost_power
        elif kind == "guard":
            cost, armed = BOOST_GUARD_COST, self.boost_guard
        else:
            return False
        if armed or self.medals < cost:
            self.deny_flash = 0.25
            self.sfx(SND_DENY, ch=2)
            return False
        self.medals -= cost
        if kind == "power":
            self.boost_power = True
        else:
            self.boost_guard = True
        self.sfx(SND_UI, ch=2)
        self.save_game()
        return True

    def open_capsule(self):
        if self.screen != "title":
            return
        self.screen = "capsule"
        self.capsule_msg = None
        self.sfx(SND_UI, ch=2)

    def close_capsule(self):
        if self.screen != "capsule":
            return
        self.screen = "title"
        self.title_guard = TITLE_GUARD_TIME
        self.sfx(SND_UI, ch=2)
        self.save_game()

    def capsule_left(self):
        return [i for i in range(1, len(HATS)) if i not in self.hats]

    def draw_capsule(self):
        """Spin the capsule toy: one new hat for CAPSULE_COST medals (no dupes)."""
        left = self.capsule_left()
        if not left:
            self.capsule_msg = {"text": "ぜんぶ あつめたよ！", "col": YELLOW}
            self.sfx(SND_UI, ch=2)
            return None
        if self.medals < CAPSULE_COST:
            self.capsule_msg = {"text": "メダルが たりないよ", "col": PINK}
            self.sfx(SND_DENY, ch=2)
            return None
        self.medals -= CAPSULE_COST
        prize = left[self.rng.randrange(len(left))]
        self.hats.add(prize)
        self.hat = prize
        self.capsule_msg = {"text": HATS[prize][1] + " ゲット！", "col": YELLOW}
        self.sfx(SND_CLEAR, ch=3)
        self.bank_bump = 0.0
        self.save_game()
        return prize

    def equip_hat(self, hat_id):
        """Put on an owned hat (0 = none).  Returns True when equipped."""
        if hat_id != 0 and hat_id not in self.hats:
            self.sfx(SND_DENY, ch=2)
            self.capsule_msg = {"text": "まだ もってないよ", "col": PINK}
            return False
        self.hat = int(hat_id)
        self.capsule_msg = {"text": HATS[self.hat][1] + " に したよ", "col": MINT}
        self.sfx(SND_UI, ch=2)
        self.save_game()
        return True

    # ---- play actions ------------------------------------------------------
    def _set_mole(self, mood, secs):
        self.mole_mood = mood
        self.mole_mood_t = secs

    def _spawn_ball(self, x):
        x = clamp(float(x), FIELD_X + BALL_R + 2, FIELD_RIGHT - BALL_R - 2)
        ball = Ball(x, BALL_START_Y, self.rng.uniform(-18.0, 18.0),
                    self.rng.uniform(22.0, 48.0))
        self.balls.append(ball)
        self.launcher_x = x
        self.stats["balls"] += 1
        for _ in range(3):
            self._emit(Particle("puff", x + self.rng.uniform(-4, 4),
                                BALL_START_Y + 2, self.rng.uniform(-20, 20),
                                self.rng.uniform(5, 25), 0.28, WHITE, size=2.4))
        self.sfx(SND_DROP, ch=2)
        if self.mole_mood == "normal":
            self._set_mole("happy", 0.35)
        return ball

    def drop_ball(self, x=None):
        """Drop a ball at x (or from the moving launcher). Costs BALL_COST."""
        if self.screen != "play" or self.clear_t > 0:
            return False
        cost = self.ball_cost()
        if self.medals < cost:
            self.deny_flash = 0.25
            self.sfx(SND_DENY, ch=2)
            return False
        if len(self.balls) >= MAX_BALLS:
            self.deny_flash = 0.25
            self.sfx(SND_DENY, ch=2)
            return False
        self.medals -= cost
        ball = self._spawn_ball(self.launcher_x if x is None else x)
        if self.boost_power:
            ball.power = True
            self.boost_power = False
        if self.boost_guard:
            ball.guard = True
            self.boost_guard = False
        return True

    def collect(self):
        """Bank the pot (「とる！」) and finish the round -> next stage.

        Pressing 「とる！」 always ends the current layer: the layer is never
        carried over.  Digging up *every* treasure before pressing it pays the
        completion bonus (stage / JP bonus).
        """
        if self.screen != "play" or self.clear_t > 0:
            return 0
        if self.balls:
            # 「とる！」 cannot be pressed while a ball is still rolling/sinking
            self.deny_flash = 0.25
            self.sfx(SND_DENY, ch=2)
            return 0
        if self.pot <= 0:
            self.deny_flash = 0.22
            self.sfx(SND_DENY, ch=2)
            return 0
        amt = int(self.pot)
        self.pot = 0
        self.medals += amt
        self.stats["collected"] += amt
        self.msg = None
        self.collect_flash = 0.3
        self.bank_bump = 0.4
        self.pot_bump = 0.0
        self._set_mole("happy", CLEAR_TIME)
        cx = COLLECT_BTN[0] + COLLECT_BTN[2] // 2
        cy = COLLECT_BTN[1] + COLLECT_BTN[3] // 2
        for i in range(6):
            self._emit(Particle("fly", cx, cy, life=0.34 + 0.04 * i,
                                col=YELLOW, text="coin",
                                tx=BANK_ICON_POS[0], ty=BANK_ICON_POS[1],
                                delay=0.035 * i))
        self._float(HUD_BANK[0] + HUD_BANK[2] // 2, 26,
                    "+" + fmt_num(amt), YELLOW, life=0.95)
        complete = self.total_count > 0 and self.found_count >= self.total_count
        bonus = 0
        if self.mode == "jp":
            self.jp_gauge = 0
            if complete:
                bonus = JP_BONUS
                self.stats["jp_clears"] += 1
                self.clear_title = "だいせいこう！"
                self.clear_sub = "JPボーナス +%d" % bonus
            else:
                self.clear_title = "おたからゲット！"
                self.clear_sub = "メダル +%d" % amt
        else:
            if complete:
                bonus = stage_bonus(self.stage)
                self.stats["clears"] += 1
                self.clear_title = "ステージクリア！"
                self.clear_sub = "ボーナス +%d" % bonus
            else:
                self.clear_title = "おたからゲット！"
                self.clear_sub = "メダル +%d" % amt
        if bonus > 0:
            self.medals += bonus
            self.stats["bonus"] += bonus
        self.clear_bonus = bonus
        self.clear_t = CLEAR_TIME
        self._clear_balls()
        if complete:
            self._spawn_confetti(70)
            self.sfx(SND_CLEAR, ch=3)
        else:
            self.sfx(SND_COLLECT, ch=3)
        if self.stage + 1 > self.best_stage:
            self.best_stage = self.stage + 1
        self.save_game()
        return amt

    # ---- digging / finding -------------------------------------------------
    def _dig_around(self, x, y, radius=DIG_RADIUS):
        c0 = int((x - FIELD_X) // CELL)
        r0 = int((y - DIRT_Y0) // CELL)
        theme = THEMES[self.theme]
        radius_sq = radius * radius
        span = int(radius // CELL) + 1
        for rr in range(max(0, r0 - span), min(ROWS, r0 + span + 1)):
            base = rr * COLS
            for cc in range(max(0, c0 - span), min(COLS, c0 + span + 1)):
                key = base + cc
                if key in self.dig:
                    continue
                cx = FIELD_X + cc * CELL + CELL // 2
                cy = DIRT_Y0 + rr * CELL + CELL // 2
                dx = cx - x
                dy = cy - y
                if dx * dx + dy * dy > radius_sq:
                    continue
                self.dig.add(key)
                self._charge_jp(1)
                col = theme["crumb"][(cc + rr) % 2]
                self._emit(Particle(
                    "crumb", cx + self.rng.uniform(-3, 3),
                    cy + self.rng.uniform(-3, 3),
                    self.rng.uniform(-30, 30), self.rng.uniform(-62, -14),
                    self.rng.uniform(0.28, 0.52), col, size=3, grav=300.0))
                tr = self.treasure_at.get(key)
                if tr is not None and not tr["found"]:
                    if all(k in self.dig for k in tr["cells"]):
                        self._find_treasure(tr)

    def _find_treasure(self, tr):
        if tr["found"]:
            return False
        tr["found"] = True
        for k in tr["cells"]:
            self.treasure_at.pop(k, None)
        self.found_count += 1
        val = int(tr["value"])
        self.pot += val
        self.pot_bump = 0.32
        self.stats["treasures"] += 1
        cx, cy = tr["cx"], tr["cy"]
        kind = tr["kind"]
        cols = (WHITE, YELLOW, CREAM) if kind != "chest" else (
            WHITE, YELLOW, PINK, MINT)
        n = 8 if kind != "chest" else 16
        for _ in range(n):
            ang = self.rng.uniform(0, math.tau)
            sp = self.rng.uniform(24, 76)
            self._emit(Particle("spark", cx, cy, math.cos(ang) * sp,
                                math.sin(ang) * sp - 12.0,
                                self.rng.uniform(0.3, 0.6),
                                self.rng.choice(cols), size=2, grav=90.0))
        self._emit(Particle("fly", cx, cy, life=0.5, col=YELLOW, text=kind,
                            tx=POT_ICON_POS[0], ty=POT_ICON_POS[1]))
        self._float(cx, cy - 10, "+" + fmt_num(val), YELLOW, life=0.9)
        self._set_mole("happy", 1.0)
        if kind == "coin":
            self.sfx(SND_COIN, ch=2)
        elif kind == "gem":
            self.sfx(SND_GEM, ch=3)
        elif kind == "bag":
            self.sfx(SND_BAG, ch=3)
        else:
            self.sfx(SND_CHEST, ch=3)
            self.shake_t = max(self.shake_t, 0.12)
        return True

    # ---- physics / ball states --------------------------------------------
    def _bounce_sfx(self):
        if self.bounce_cd <= 0.0:
            self.bounce_cd = 0.075
            snd = SND_BOUNCE_A if self.rng.random() < 0.5 else SND_BOUNCE_B
            self.sfx(snd, ch=2)

    def _step_ball(self, b, h):
        b.vy += GRAVITY * h
        sp = math.hypot(b.vx, b.vy)
        if sp > MAX_SPEED:
            k = MAX_SPEED / sp
            b.vx *= k
            b.vy *= k
        b.x += b.vx * h
        b.y += b.vy * h
        b.age += h

        # side walls
        if b.x < FIELD_X + BALL_R:
            b.x = FIELD_X + BALL_R
            if b.vx < 0.0:
                b.vx = -b.vx * WALL_REST
        elif b.x > FIELD_RIGHT - BALL_R:
            b.x = FIELD_RIGHT - BALL_R
            if b.vx > 0.0:
                b.vx = -b.vx * WALL_REST
        # top boundary (the rail)
        top = FIELD_Y + BALL_R
        if b.y < top:
            b.y = top
            if b.vy < 0.0:
                b.vy = -b.vy * 0.4

        # pegs
        reach = BALL_R + PEG_R
        for px, py in PEGS:
            dx = b.x - px
            dy = b.y - py
            d2 = dx * dx + dy * dy
            if 1e-9 < d2 < reach * reach:
                d = math.sqrt(d2)
                nx = dx / d
                ny = dy / d
                b.x = px + nx * reach
                b.y = py + ny * reach
                vn = b.vx * nx + b.vy * ny
                if vn < 0.0:
                    tx, ty = -ny, nx
                    vt = b.vx * tx + b.vy * ty
                    vn = -vn * PEG_REST
                    vt = vt * PEG_FRICTION + self.rng.uniform(-PEG_KICK, PEG_KICK)
                    b.vx = nx * vn + tx * vt
                    b.vy = ny * vn + ty * vt
                    self._bounce_sfx()

        self._dig_around(b.x, b.y, BOOST_DIG_RADIUS if b.power else DIG_RADIUS)
        if b.state != "fly":
            return
        if b.y >= SLOT_Y or b.age >= MAX_BALL_AGE:
            slot = int((b.x - SLOT_X0) // SLOT_W)
            slot = max(0, min(NSLOTS - 1, slot))
            if b.y < SLOT_Y:
                b.y = SLOT_Y
            self._capture_ball(b, slot)

    def _capture_ball(self, b, slot):
        b.slot = slot
        b.vx = 0.0
        b.vy = 0.0
        if slot in self.magma and not b.guard:
            # no grace: landing in magma fails the round right away
            b.y = float(SLOT_Y)
            b.state = "done"
            self._finish_magma(b)
            self.balls = [x for x in self.balls if x.state != "done"]
            return
        b.state = "normal"
        b.timer = NORMAL_SINK
        if slot in self.magma:
            # まぐまガード: the ball lands safely with a mint sparkle
            for _ in range(6):
                self._emit(Particle(
                    "spark", b.x + self.rng.uniform(-8, 8), SLOT_Y + 4,
                    self.rng.uniform(-16, 16), self.rng.uniform(-44, -20),
                    0.4, MINT if self.rng.random() < 0.5 else WHITE,
                    size=2))
            self.sfx(SND_SAFE, ch=2)
        else:
            self.sfx(SND_PLOP, ch=2)
        if self.mode == "jp":
            self._jp_safe_landing(slot)

    def _jp_safe_landing(self, slot):
        """JP double-up: the landing slot turns to magma and the pot doubles."""
        if slot not in self.magma:
            self.magma = tuple(sorted(self.magma + (slot,)))
        if self.jp_mult < JP_MULT_MAX:
            self.jp_mult = min(JP_MULT_MAX, self.jp_mult * 2)
            if self.pot > 0:
                self.pot *= 2
                self.pot_bump = 0.45
            text = "ダブルアップ！ ×%d" % self.jp_mult
        else:
            text = "ダブルアップ MAX ×%d" % self.jp_mult
        self.msg = {"text": text, "col": YELLOW, "t": 1.6}
        self.sfx(SND_JP_READY, ch=3)

    def _finish_magma(self, b):
        lx = b.x
        # lava splash
        for _ in range(8):
            self._emit(Particle(
                "spark", lx + self.rng.uniform(-10, 10), SLOT_Y + 6,
                self.rng.uniform(-30, 30), self.rng.uniform(-96, -34),
                self.rng.uniform(0.35, 0.65),
                self.rng.choice((YELLOW, PINK, CRIMSON)), size=2, grav=220.0))
        jp_fail = self.mode == "jp"
        if self.pot > 0 or jp_fail:
            lost = int(self.pot)
            self.pot = 0
            self.pot_bump = 0.0
            self.stats["lost"] += lost
            self._set_mole("sad", CLEAR_TIME)
            if lost > 0:
                self._float(lx, SLOT_Y - 26, "-" + fmt_num(lost), PINK, life=1.0)
            for _ in range(10):
                self._emit(Particle(
                    "puff", lx + self.rng.uniform(-14, 14),
                    SLOT_Y - self.rng.uniform(0, 10),
                    self.rng.uniform(-10, 10), self.rng.uniform(-38, -12),
                    self.rng.uniform(0.4, 0.8),
                    self.rng.choice((GRAY, MAROON, LGRAY)),
                    size=self.rng.uniform(3.0, 5.5)))
            self.sfx(SND_BURN, ch=3)
            self.shake_t = max(self.shake_t, 0.35)
            # A burnt pot is a failed round: never carry the layer over.
            self.clear_title = "おしい！"
            self.clear_sub = ("おたからが とばされた！" if lost > 0
                              else "また ちょうせんしてね！")
            self.clear_bonus = 0
            self.clear_t = CLEAR_TIME
            self.msg = None
            if jp_fail:
                self.jp_gauge = 0          # a failed JP is spent: no re-entry
            self._clear_balls()
            if self.stage + 1 > self.best_stage:
                self.best_stage = self.stage + 1
            self.save_game()
        else:
            self._set_mole("worried", 0.7)
            self.sfx(SND_SAFE, ch=2)

    def _update_balls(self, dt):
        step = dt / SUBSTEPS
        for b in list(self.balls):
            if b.state == "fly":
                for _ in range(SUBSTEPS):
                    self._step_ball(b, step)
                    if b.state != "fly":
                        break
                if b.state == "fly":
                    b.trail.append((b.x, b.y))
                    if len(b.trail) > 7:
                        b.trail.pop(0)
            elif b.state == "normal":
                b.timer -= dt
                b.y += 16.0 * dt
                if b.timer <= 0.0:
                    b.state = "done"
                    self._spawn_puff(b.x, SLOT_Y + 5, GRAY, 3)
        self.balls = [b for b in self.balls if b.state != "done"]

    def _clear_balls(self):
        for b in self.balls:
            self._spawn_puff(b.x, b.y, WHITE, 3)
            b.state = "done"
        self.balls = []

    # ---- round end / allowance ---------------------------------------------
    def _next_stage(self):
        """Called when a clear / result banner has finished animating."""
        self.clear_t = 0.0
        self.mode = "stage"
        self._after_bonus()

    def _after_bonus(self):
        """After a round: the JP challenge if the gauge is full, else the next layer."""
        if self.jp_ready():
            self.start_jp()
            return
        self._advance_to_next_stage()

    def _advance_to_next_stage(self):
        """Start the next normal layer (nothing is carried over)."""
        self.mode = "stage"
        self.screen = "play"
        self.stage += 1
        self.best_stage = max(self.best_stage, self.stage)
        self.gen_stage(self.stage)
        self.msg = {"text": "ちか %d に すすんだよ！" % self.stage,
                    "col": MINT, "t": 1.8}
        self.sfx(SND_NEXT, ch=2)
        self._spawn_puff(self.launcher_x, BALL_START_Y + 4, WHITE, 4)
        self.save_game()

    def start_jp(self):
        """Start the JP challenge: a dense, magma-free golden bonus layer."""
        self.clear_t = 0.0
        self.gen_jp_stage()
        self.msg = {"text": "JPチャレンジ！", "col": YELLOW, "t": 2.2}
        self._set_mole("happy", 2.2)
        self._spawn_confetti(24)
        self.sfx(SND_JP, ch=3)
        self.save_game()

    def _maybe_allowance(self, dt):
        if (self.mode == "stage" and self.medals <= 0 and self.pot <= 0
                and not self.balls and self.clear_t <= 0.0):
            self.allow_t += dt
            if self.allow_t >= ALLOW_DELAY:
                self.allow_t = 0.0
                self.medals += ALLOWANCE
                self.stats["allowances"] += 1
                self.bank_bump = 0.4
                self._set_mole("happy", 1.6)
                self.msg = {"text": "おこづかい +%d" % ALLOWANCE,
                            "col": MINT, "t": 1.8}
                for i in range(5):
                    self._emit(Particle(
                        "fly", 28, 270, life=0.4 + 0.05 * i, col=YELLOW,
                        text="coin", tx=BANK_ICON_POS[0],
                        ty=BANK_ICON_POS[1], delay=0.05 * i))
                self.sfx(SND_ALLOW, ch=3)
                self.save_game()
        else:
            self.allow_t = 0.0

    # ---- particle helpers ---------------------------------------------------
    def _emit(self, p):
        if len(self.particles) < 420:
            self.particles.append(p)

    def _float(self, x, y, text, col, life=0.9, vy=-24.0):
        self._emit(Particle("text", x, y, 0.0, vy, life, col, text=str(text)))

    def _spawn_puff(self, x, y, col, n=4):
        for _ in range(n):
            self._emit(Particle(
                "puff", x + self.rng.uniform(-4, 4), y + self.rng.uniform(-3, 3),
                self.rng.uniform(-14, 14), self.rng.uniform(-22, -4),
                self.rng.uniform(0.25, 0.5), col,
                size=self.rng.uniform(2.0, 3.5)))

    def _spawn_confetti(self, n):
        cols = (YELLOW, MINT, PINK, SLATE, CRIMSON, WHITE, CREAM)
        for _ in range(n):
            self._emit(Particle(
                "confetti", self.rng.uniform(6, WIDTH - 6),
                self.rng.uniform(-16, 90),
                self.rng.uniform(-30, 30), self.rng.uniform(24, 70),
                self.rng.uniform(1.4, 2.6),
                self.rng.choice(cols), grav=40.0, spin=self.rng.uniform(0, 9)))

    def _update_particles(self, dt):
        alive = []
        for p in self.particles:
            if p.delay > 0.0:
                p.delay -= dt
                if p.delay > 0.0:
                    alive.append(p)
                    continue
            p.life -= dt
            if p.life <= 0.0:
                continue
            if p.kind == "fly":
                k = 1.0 - p.life / p.max_life
                e = k * k * (3.0 - 2.0 * k)
                p.x = p.sx + (p.tx - p.sx) * e
                p.y = p.sy + (p.ty - p.sy) * e - math.sin(math.pi * k) * 10.0
            elif p.kind == "text":
                p.y += p.vy * dt
            else:
                p.vy += p.grav * dt
                if p.kind == "confetti":
                    p.x += p.vx * dt + math.sin(p.life * 9.0 + p.spin) * 14.0 * dt
                else:
                    p.x += p.vx * dt
                p.y += p.vy * dt
            alive.append(p)
        self.particles = alive

    def _decay(self, dt):
        self.bounce_cd = max(0.0, self.bounce_cd - dt)
        self.pot_bump = max(0.0, self.pot_bump - dt)
        self.bank_bump = max(0.0, self.bank_bump - dt)
        self.collect_flash = max(0.0, self.collect_flash - dt)
        self.deny_flash = max(0.0, self.deny_flash - dt)
        self.shake_t = max(0.0, self.shake_t - dt)
        self.jp_bump = max(0.0, self.jp_bump - dt)
        if self.mole_mood_t > 0.0:
            self.mole_mood_t -= dt
            if self.mole_mood_t <= 0.0:
                self.mole_mood_t = 0.0
                self.mole_mood = "normal"
        if self.msg is not None:
            self.msg["t"] -= dt
            if self.msg["t"] <= 0.0:
                self.msg = None

    # ---- input -------------------------------------------------------------
    def read_input(self):
        px = pyxel.btnv(pyxel.MOUSE_POS_X)
        py = pyxel.btnv(pyxel.MOUSE_POS_Y)
        pressed = bool(pyxel.btnp(pyxel.MOUSE_BUTTON_LEFT))
        held = bool(pyxel.btn(pyxel.MOUSE_BUTTON_LEFT))
        confirm = bool(pyxel.btnp(pyxel.KEY_SPACE) or pyxel.btnp(pyxel.KEY_RETURN))
        cancel = bool(pyxel.btnp(pyxel.KEY_ESCAPE))
        key_m = bool(pyxel.btnp(pyxel.KEY_M))
        key_p = bool(pyxel.btnp(pyxel.KEY_P))
        return Inp(px, py, pressed, held, confirm, cancel, key_m, key_p)

    # ---- update ------------------------------------------------------------
    def update(self, dt=None, inp=None):
        if dt is None:
            dt = DT
        if inp is None:
            inp = self.read_input()
        if self.screen != "pause":
            self.t += dt
        self.frame += 1
        self._poll_sfx()

        if inp.key_m:
            self.toggle_sound()

        if self.screen == "title":
            self._update_title(dt, inp)
        elif self.screen == "tutorial":
            self._update_tutorial(dt, inp)
        elif self.screen == "pause":
            self._update_pause(dt, inp)
        elif self.screen == "boost":
            self._update_boost(dt, inp)
        elif self.screen == "capsule":
            self._update_capsule(dt, inp)
        else:
            self._update_play(dt, inp)
        return self

    def _update_title(self, dt, inp):
        # Guard: taps right after the title appears (or a stream of rapid taps)
        # never start the game by accident.
        if self.title_guard > 0.0:
            if inp.pressed or inp.held or inp.confirm:
                self.title_guard = max(self.title_guard, TITLE_TAP_HOLD)
            else:
                self.title_guard = max(0.0, self.title_guard - dt)
            return
        if inp.pressed:
            if _in(inp.px, inp.py, TITLE_SOUND_BTN):
                self.toggle_sound()
            elif _in(inp.px, inp.py, TITLE_HOWTO_BTN):
                self.open_tutorial("title")
            elif _in(inp.px, inp.py, TITLE_CAPSULE_BTN):
                self.open_capsule()
            else:
                self.start_game()
        elif inp.confirm:
            self.start_game()

    def _update_tutorial(self, dt, inp):
        if inp.pressed:
            if _in(inp.px, inp.py, TUTORIAL_OK_BTN):
                self.finish_tutorial(True)
        elif inp.confirm:
            self.finish_tutorial(True)
        elif inp.cancel:
            self.finish_tutorial(False)

    def _update_pause(self, dt, inp):
        if inp.pressed:
            if _in(inp.px, inp.py, PAUSE_RESUME_BTN):
                self.resume()
                return
            if _in(inp.px, inp.py, PAUSE_HOWTO_BTN):
                self.open_tutorial("pause")
                return
            if _in(inp.px, inp.py, PAUSE_SOUND_BTN):
                self.toggle_sound()
                return
            if _in(inp.px, inp.py, PAUSE_TITLE_BTN):
                self.to_title()
                return
        elif inp.confirm or inp.cancel or inp.key_p:
            self.resume()

    def _update_boost(self, dt, inp):
        if inp.pressed:
            if _in(inp.px, inp.py, BOOST_POWER_BTN):
                self.buy_boost("power")
            elif _in(inp.px, inp.py, BOOST_GUARD_BTN):
                self.buy_boost("guard")
            elif _in(inp.px, inp.py, BOOST_CLOSE_BTN):
                self.close_boost()
        elif inp.cancel or inp.confirm or inp.key_p:
            self.close_boost()

    def _update_capsule(self, dt, inp):
        if inp.pressed:
            if _in(inp.px, inp.py, CAPSULE_DRAW_BTN):
                self.draw_capsule()
            elif _in(inp.px, inp.py, CAPSULE_BACK_BTN):
                self.close_capsule()
            else:
                for i in range(1, len(HATS)):
                    if _in(inp.px, inp.py, capsule_tile_rect(i - 1)):
                        self.equip_hat(0 if self.hat == i else i)
                        break
        elif inp.cancel:
            self.close_capsule()

    def _update_play(self, dt, inp):
        # buttons & pointer
        if inp.pressed:
            if _in(inp.px, inp.py, SOUND_BTN):
                self.toggle_sound()
            elif _in(inp.px, inp.py, PAUSE_BTN):
                self.pause()
            elif _in(inp.px, inp.py, HOME_BTN):
                self.to_title()
                return
            elif _in(inp.px, inp.py, COLLECT_BTN):
                self.collect()
            elif _in(inp.px, inp.py, BOOST_BTN):
                if self.clear_t <= 0.0:
                    self.open_boost()
            elif _in(inp.px, inp.py, FIELD_RECT):
                self.drop_ball(None)       # always from the bucket's position
        elif inp.confirm:
            self.drop_ball(None)
        if self.screen != "play":
            return
        if inp.key_p or inp.cancel:
            self.pause()
            return
        self._after_play_frame(dt)

    def _after_play_frame(self, dt):
        if self.screen != "play":
            return
        self._decay(dt)
        self._move_launcher(dt)
        self._update_balls(dt)
        if self.clear_t > 0.0:
            self.clear_t -= dt
            if self.clear_t <= 0.0:
                self._next_stage()
        else:
            self._maybe_allowance(dt)
        self._update_particles(dt)
        self.stats["play_time"] += dt
        if self.save_enabled:
            self.save_timer += dt
            if self.save_timer >= 4.0:
                self.save_timer = 0.0
                self.save_game()

    def _move_launcher(self, dt):
        """The bucket always scans left/right; taps drop from its position."""
        lo = FIELD_X + LAUNCH_MARGIN
        hi = FIELD_RIGHT - LAUNCH_MARGIN
        nx = self.launcher_x + self.launcher_dir * LAUNCH_SPEED * dt
        if nx >= hi:
            nx = hi
            self.launcher_dir = -1
        elif nx <= lo:
            nx = lo
            self.launcher_dir = 1
        self.launcher_x = nx

    # ---- hint text ---------------------------------------------------------
    def _boost_hint(self):
        if self.boost_power and self.boost_guard:
            return ("パワー＋ガード！", MINT)
        if self.boost_power:
            return ("パワーボール！", MINT)
        if self.boost_guard:
            return ("まぐまガード！", MINT)
        return None

    def _hint(self):
        if self.clear_t > 0.0:
            if self.clear_title == "おしい！":
                return ("つぎは がんばろう！", CREAM)
            return ("やったね！", YELLOW)
        if self.mode == "jp":
            if (self.total_count > 0 and self.found_count >= self.total_count
                    and self.pot > 0):
                return ("とる！で かんりょう", YELLOW)
            if self.pot > 0:
                return ("ぜんぶ ほって とる！", YELLOW)
            if self.balls:
                return ("コロコロ ほってるよ", CREAM)
            bh = self._boost_hint()
            if bh:
                return bh
            return ("JP！ たからを ほれ！", YELLOW)
        if self.total_count > 0 and self.found_count >= self.total_count and self.pot > 0:
            return ("とる！で かんりょう", YELLOW)
        if self.pot > 0:
            return ("おたから ゲット！", YELLOW)
        if self.balls:
            return ("コロコロ ほってるよ", CREAM)
        bh = self._boost_hint()
        if bh:
            return bh
        if self.medals <= 0:
            return ("おこづかい まってね", CREAM)
        return ("たまを おとそう！", CREAM)

    # ---- drawing -----------------------------------------------------------
    def draw(self):
        _ensure_sprites()
        if self.screen == "title":
            self._draw_title()
        elif self.screen == "capsule":
            self._draw_capsule()
        elif self.screen == "tutorial":
            self._draw_tutorial()
        else:
            sx = sy = 0
            if self.shake_t > 0.0:
                sx = int(round(math.sin(self.t * 97.0) * 2.0))
                sy = int(round(math.cos(self.t * 83.0) * 2.0))
            if sx or sy:
                pyxel.camera(-sx, -sy)
            self._draw_play()
            if sx or sy:
                pyxel.camera()
            if self.screen == "pause":
                self._draw_pause()
            elif self.screen == "boost":
                self._draw_boost()

    def _draw_mole(self, mood, x, y, hat=None):
        """Draw the mole (with the equipped hat unless `hat` is given)."""
        blit("mole_" + mood, x, y)
        h = self.hat if hat is None else hat
        if h:
            blit("hat_" + HATS[h][0], x + 4, y - 1)

    def _draw_play(self):
        pyxel.cls(BLACK)
        self._draw_field()
        self._draw_hud()
        self._draw_bottombar()
        if self.clear_t > 0.0:
            self._draw_clear_banner()
        if self.msg is not None:
            self._draw_msg()
        self._draw_particles()

    def _draw_treasure(self, tr):
        img, w, h = _SPR[tr["kind"]]
        scale = TREASURE_SCALE.get(tr["kind"], 3.0)
        dx = int(round(tr["cx"] - w / 2.0))
        dy = int(round(tr["cy"] - h / 2.0))
        pyxel.blt(dx, dy, img, 0, 0, w, h, colkey=0, scale=scale)

    # ---- field -------------------------------------------------------------
    def _draw_field(self):
        theme = THEMES[self.theme]
        FX, DY = FIELD_X, DIRT_Y0
        dig = self.dig

        # revealed background bands
        for r in range(ROWS):
            band = 0 if r < 6 else (1 if r < 12 else 2)
            pyxel.rect(FX, DY + r * CELL, FIELD_W, CELL, theme["bg"][band])
        # sparse decorations in the dug-out background
        for key in dig:
            c = key % COLS
            r = key // COLS
            h = _hash(c, r)
            if h % 5 == 0:
                x0 = FX + c * CELL
                y0 = DY + r * CELL
                pyxel.rect(x0 + 1 + (h >> 4) % 8, y0 + 1 + (h >> 8) % 8, 3, 2,
                           theme["bg_dot"])

        # solid dirt cover (only where not yet dug)
        dirt = theme["dirt"]
        dark = theme["dark"]
        light = theme["light"]
        edge = theme["edge"]
        for r in range(ROWS):
            y0 = DY + r * CELL
            base = r * COLS
            for c in range(COLS):
                key = base + c
                if key in dig:
                    continue
                x0 = FX + c * CELL
                pyxel.rect(x0, y0, CELL, CELL, dirt)
                h = _hash(c + 17, r + 31)
                if h % 3 == 0:
                    pyxel.rect(x0 + 1 + (h >> 3) % 9, y0 + 1 + (h >> 6) % 9, 2, 2, dark)
                if h % 5 == 0:
                    pyxel.rect(x0 + 1 + (h >> 2) % 8, y0 + 2 + (h >> 5) % 8, 3, 1, dark)
                if h % 11 == 0:
                    pyxel.rect(x0 + 2 + (h >> 4) % 7, y0 + 2 + (h >> 7) % 7, 2, 2, light)
                # relief where dirt meets a freshly dug tunnel
                if r == ROWS - 1 or key + COLS in dig:
                    pyxel.rect(x0, y0 + CELL - 2, CELL, 2, dark)
                if c == COLS - 1 or key + 1 in dig:
                    pyxel.rect(x0 + CELL - 2, y0, 2, CELL, dark)
                if r > 0 and key - COLS in dig:
                    pyxel.rect(x0, y0, CELL, 2, edge)
                if c > 0 and key - 1 in dig:
                    pyxel.rect(x0, y0, 2, CELL, edge)

        # Multi-block treasures: a treasure peeks through the blocks that are
        # already dug, and pops out once every one of its blocks is open.
        for tr in self.treasures:
            if tr["found"]:
                self._draw_treasure(tr)
                continue
            shown = False
            for key in tr["cells"]:
                if key not in dig:
                    continue
                px = FX + (key % COLS) * CELL
                py = DY + (key // COLS) * CELL
                pyxel.clip(px, py, CELL, CELL)
                self._draw_treasure(tr)
                shown = True
            if shown:
                pyxel.clip()

        # twinkling hints for treasures still hidden under the dirt
        for tr in self.treasures:
            if tr["found"]:
                continue
            off = ((tr["c"] * 7 + tr["r"] * 13) % 20) / 20.0
            ph = (self.t / SPARKLE_PERIOD + off) % 1.0
            q = ph * SPARKLE_PERIOD
            if q < SPARKLE_TIME:
                k = q / SPARKLE_TIME
                arm = 3 if 0.25 <= k < 0.75 else 2
                cx = int(round(tr["cx"]))
                cy = int(round(tr["cy"]))
                col = WHITE if k < 0.6 else YELLOW
                pyxel.rect(cx - arm, cy, arm * 2 + 1, 1, col)
                pyxel.rect(cx, cy - arm, 1, arm * 2 + 1, col)
                pyxel.rect(cx - 1, cy - 1, 3, 3, col)
                pyxel.pset(cx, cy, WHITE)

        # slot mouths (safe holes + bubbling magma)
        for i in range(NSLOTS):
            sx0 = SLOT_X0 + i * SLOT_W
            ox0 = sx0 + 2
            ow = SLOT_W - 4
            pyxel.rect(sx0, SLOT_Y, 2, SLOT_H, BLACK)
            pyxel.rect(sx0 + SLOT_W - 2, SLOT_Y, 2, SLOT_H, BLACK)
            if i in self.magma:
                # bubbling magma pool with a glowing surface and little flames
                pyxel.rect(ox0, SLOT_Y, ow, SLOT_H, CRIMSON)
                pyxel.rect(ox0, SLOT_Y + SLOT_H - 2, ow, 2, MAROON)
                pyxel.rect(ox0, SLOT_Y, ow, 3, YELLOW)
                shift = int(self.t * 9.0 + i * 3) % 6
                for k in range(-6, ow, 6):
                    xx = ox0 + k + shift
                    x1 = max(ox0, xx)
                    x2 = min(ox0 + ow, xx + 3)
                    if x2 > x1:
                        pyxel.rect(x1, SLOT_Y, x2 - x1, 2, BROWN)
                for k in range(5):
                    bx = ox0 + 3 + ((k * 11 + i * 7) % (ow - 8))
                    ph = (self.t * 0.9 + k * 0.27 + i * 0.13) % 1.0
                    by = SLOT_Y + SLOT_H - 5 - int(ph * (SLOT_H - 8))
                    pyxel.rect(bx, by, 3, 3, YELLOW if k % 2 == 0 else PINK)
                    if ph > 0.84:
                        pyxel.pset(bx + 1, SLOT_Y - 1, YELLOW)
                for k, off in enumerate((4, ow - 8)):
                    fl = int((self.t * 7.0 + k * 1.7 + i * 0.9) % 4)
                    fx = ox0 + off
                    pyxel.rect(fx, SLOT_Y - 1 - fl, 3, 1 + fl, YELLOW)
                    if fl > 1:
                        pyxel.pset(fx + 1, SLOT_Y - 2 - fl, PINK)
            else:
                pyxel.rect(ox0, SLOT_Y, ow, SLOT_H, BLACK)
                pyxel.rect(ox0, SLOT_Y, ow, 2, theme["bg_dot"])
                pyxel.rect(ox0, SLOT_Y + 2, ow, 2, NAVY)
                pyxel.rect(ox0 + 3, SLOT_Y + SLOT_H - 2, ow - 6, 2, NAVY)

        # fat pegs
        peg = theme["peg"]
        peg_in = theme["peg_in"]
        for px, py in PEGS:
            pyxel.circ(px, py, 3, peg)
            pyxel.circ(px, py, 2, peg_in)
            pyxel.pset(px - 2, py - 2, WHITE)
            pyxel.pset(px - 1, py - 2, WHITE)

        # warning signs above magma slots while there is something to lose
        danger = self.pot > 0
        if danger and (int(self.t * 6.0) % 2 == 0):
            for i in self.magma:
                cx = SLOT_X0 + i * SLOT_W + SLOT_W // 2
                blit("warn", cx - 7, SLOT_Y - 17, scale=1.6)

        # rail strip + big auto-scanning drop bucket
        pyxel.rect(FIELD_X, FIELD_Y, FIELD_W, DIRT_Y0 - FIELD_Y, theme["rail"])
        pyxel.rect(FIELD_X, DIRT_Y0 - 1, FIELD_W, 1, BLACK)
        rail_y = DIRT_Y0 - 3
        for x in range(FIELD_X, FIELD_RIGHT, 8):
            pyxel.rect(x, rail_y, 4, 1, theme["bg_dot"])
            pyxel.rect(x + 4, rail_y, 4, 1, theme["rail"])
        lx = int(round(self.launcher_x))
        kick = 1 if (self.deny_flash > 0 and int(self.t * 40) % 2 == 0) else 0
        # wheels / rollers riding on the rail
        pyxel.rect(lx - 11 + kick, rail_y - 1, 7, 4, NAVY)
        pyxel.rect(lx + 4 + kick, rail_y - 1, 7, 4, NAVY)
        pyxel.rect(lx - 9 + kick, rail_y, 3, 2, SLATE)
        pyxel.rect(lx + 6 + kick, rail_y, 3, 2, SLATE)
        # bucket base, body and rim
        pyxel.rect(lx - 12 + kick, FIELD_Y + 17, 24, 3, BROWN)
        pyxel.rect(lx - 12 + kick, FIELD_Y + 20, 24, 1, MAROON)
        pyxel.rect(lx - 15 + kick, FIELD_Y + 6, 30, 11, YELLOW)
        pyxel.rect(lx - 15 + kick, FIELD_Y + 6, 3, 11, MAROON)
        pyxel.rect(lx + 12 + kick, FIELD_Y + 6, 3, 11, MAROON)
        pyxel.rect(lx - 15 + kick, FIELD_Y + 6, 30, 1, CREAM)
        pyxel.rect(lx - 17 + kick, FIELD_Y + 2, 34, 4, YELLOW)
        pyxel.rectb(lx - 17 + kick, FIELD_Y + 2, 34, 4, MAROON)
        pyxel.rect(lx - 12 + kick, FIELD_Y + 9, 4, 1, CREAM)
        pyxel.rect(lx + 8 + kick, FIELD_Y + 9, 4, 1, CREAM)
        pyxel.pset(lx - 11 + kick, FIELD_Y + 15, MAROON)
        pyxel.pset(lx + 10 + kick, FIELD_Y + 15, MAROON)
        ready = (self.medals >= self.ball_cost()
                 and len(self.balls) < MAX_BALLS and self.clear_t <= 0.0)
        if ready:
            # the next ball waiting in the bucket (with a boost aura if armed)
            by0 = FIELD_Y + 11
            if self.boost_power:
                pyxel.circ(lx, by0, 7, YELLOW)
                if self.boost_guard:
                    pyxel.circ(lx, by0, 6, MINT)
            elif self.boost_guard:
                pyxel.circ(lx, by0, 7, MINT)
            pyxel.circ(lx, by0, 5, NAVY)
            pyxel.circ(lx, by0, 4, WHITE)
            pyxel.circ(lx - 1, by0 - 1, 2, CREAM)
            pyxel.pset(lx - 3, by0 - 3, WHITE)
        else:
            # empty bucket: dark opening
            pyxel.rect(lx - 13 + kick, FIELD_Y + 7, 26, 6, BLACK)
            pyxel.rect(lx - 13 + kick, FIELD_Y + 7, 26, 1, MAROON)

        # balls
        for b in self.balls:
            bx = int(round(b.x))
            by = int(round(b.y))
            for i, (tx, ty) in enumerate(b.trail):
                if (i + self.frame) % 2 == 0:
                    pyxel.rect(int(round(tx)) - 1, int(round(ty)) - 1, 3, 3,
                               WHITE if i == len(b.trail) - 1 else LGRAY)
            if b.power and b.guard:
                pyxel.circ(bx, by, 9, YELLOW)
                pyxel.circ(bx, by, 8, MINT)
            elif b.power:
                pyxel.circ(bx, by, 9, YELLOW)
            elif b.guard:
                pyxel.circ(bx, by, 9, MINT)
            pyxel.circ(bx, by, 7, NAVY)
            pyxel.circ(bx, by, 6, WHITE)
            pyxel.circ(bx - 2, by - 2, 3, CREAM)
            pyxel.pset(bx - 4, by - 4, WHITE)

    # ---- HUD ---------------------------------------------------------------
    def _draw_pill(self, rect):
        pyxel.rect(rect[0], rect[1], rect[2], rect[3], BLACK)
        pyxel.rectb(rect[0], rect[1], rect[2], rect[3], SLATE)

    def _draw_hud(self):
        pyxel.rect(0, 0, WIDTH, HUD_H, NAVY)
        pyxel.rect(0, HUD_H - 1, WIDTH, 1, BLACK)

        # bank medals
        self._draw_pill(HUD_BANK)
        if self.bank_bump > 0.0:
            pyxel.rectb(HUD_BANK[0], HUD_BANK[1], HUD_BANK[2], HUD_BANK[3], YELLOW)
        blit("coin", HUD_BANK[0] + 3, HUD_BANK[1] + 4)
        bank_col = YELLOW if self.bank_bump > 0.0 else CREAM
        jp_text(HUD_BANK[0] + HUD_BANK[2] - 4, HUD_BANK[1] + 2,
                fmt_num(self.medals), bank_col, align="right")

        # treasure pot
        self._draw_pill(HUD_POT)
        if self.pot > 0:
            pulse = int(self.t * 6.0) % 2 == 0
            pyxel.rectb(HUD_POT[0], HUD_POT[1], HUD_POT[2], HUD_POT[3],
                        WHITE if pulse else YELLOW)
        blit("bag", HUD_POT[0] + 3, HUD_POT[1] + 4)
        if self.pot > 0:
            pot_col = WHITE if self.pot_bump > 0.0 else YELLOW
        else:
            pot_col = SLATE
        jp_text(HUD_POT[0] + HUD_POT[2] - 4, HUD_POT[1] + 2,
                fmt_num(self.pot), pot_col, align="right")

        # layer number ("ちか 3"), centred between the pot pill and sound button
        if self.mode == "jp":
            col = YELLOW if int(self.t * 4.0) % 2 == 0 else WHITE
            jp_text(126, 6, "JP!", col, align="center")
        else:
            s = fmt_num(self.stage)
            group_w = jp_width("ちか ") + jp_width(s)
            lx = 126 - group_w // 2
            w1 = jp_text(lx, 6, "ちか", CREAM)
            jp_text(lx + w1 + 6, 6, s, YELLOW)

        # sound toggle
        self._draw_sound_button(SOUND_BTN)

        # pause button
        pyxel.rect(PAUSE_BTN[0], PAUSE_BTN[1], PAUSE_BTN[2], PAUSE_BTN[3], BLACK)
        pyxel.rectb(PAUSE_BTN[0], PAUSE_BTN[1], PAUSE_BTN[2], PAUSE_BTN[3], SLATE)
        blit("pause", PAUSE_BTN[0] + 3, PAUSE_BTN[1] + 3)

    def _draw_sound_button(self, rect):
        pyxel.rect(rect[0], rect[1], rect[2], rect[3], BLACK)
        pyxel.rectb(rect[0], rect[1], rect[2], rect[3], SLATE)
        blit("spk_on" if self.sound_on else "spk_off",
             rect[0] + 3, rect[1] + 3)

    # ---- bottom bar --------------------------------------------------------
    def _draw_bottombar(self):
        pyxel.rect(0, FIELD_BOTTOM, WIDTH, HEIGHT - FIELD_BOTTOM, NAVY)
        pyxel.rect(0, FIELD_BOTTOM, WIDTH, 1, BLACK)

        # mole mascot
        bob = 0
        if self.mole_mood != "normal":
            bob = -1 if int(self.t * 6.0) % 2 == 0 else 0
        self._draw_mole(self.mole_mood, 5, 254 + bob)

        # hint text
        text, col = self._hint()
        jp_text(35, 258, text, col)

        # JP gauge / bonus-round status row
        if self.mode == "jp":
            col = YELLOW if int(self.t * 4.0) % 2 == 0 else WHITE
            jp_text(35, 272, "ダブルアップ ×%d" % self.jp_mult, col)
        else:
            self._draw_jp_gauge()

        self._draw_boost_button()
        self._draw_home_button()
        self._draw_collect_button()

    def _draw_home_button(self):
        x, y, w, h = HOME_BTN
        pyxel.rect(x, y, w, h, BLACK)
        pyxel.rectb(x, y, w, h, SLATE)
        blit("ic_home", x + 3, y + 2)

    def _draw_boost_button(self):
        x, y, w, h = BOOST_BTN
        if self.boost_power or self.boost_guard:
            flash = int(self.t * 8.0) % 2 == 0
            fill, border = (MINT if flash else YELLOW), WHITE
        else:
            fill, border = SLATE, CREAM
        pyxel.rect(x, y, w, h, fill)
        pyxel.rectb(x, y, w, h, border)
        if self.boost_power and self.boost_guard:
            blit("ic_power", x + 3, y + 2)
            blit("ic_guard", x + 16, y + 2)
        elif self.boost_power:
            blit("ic_power", x + (w - 11) // 2, y + 2)
        elif self.boost_guard:
            blit("ic_guard", x + (w - 11) // 2, y + 2)
        else:
            blit("ic_boost", x + (w - 11) // 2, y + 2)

    def _draw_jp_gauge(self):
        gx, gy = 35, 272
        full = self.jp_gauge >= JP_MAX
        flash = int(self.t * 7.0) % 2 == 0
        # "JP" badge
        badge = WHITE if (full and flash) else YELLOW
        pyxel.rect(gx, gy, 20, 12, badge)
        pyxel.rectb(gx, gy, 20, 12, BROWN)
        jp_text(gx + 10, gy, "JP", NAVY, align="center")
        # gauge bar (the boost icon button sits to its right)
        bx, by, bw, bh = gx + 23, gy + 3, 84, 6
        pyxel.rect(bx, by, bw, bh, BLACK)
        if full:
            border = WHITE
            fill = WHITE if flash else YELLOW
        else:
            border = YELLOW if self.jp_bump > 0.0 else SLATE
            fill = YELLOW
        pyxel.rectb(bx, by, bw, bh, border)
        span = bw - 2
        filled = int(round(span * clamp(self.jp_gauge / float(JP_MAX), 0.0, 1.0)))
        if filled > 0:
            pyxel.rect(bx + 1, by + 1, filled, bh - 2, fill)
        for i in range(1, 4):
            xx = bx + 1 + span * i // 4
            pyxel.rect(xx, by + 1, 1, bh - 2, BLACK)

    def _draw_collect_button(self):
        x, y, w, h = COLLECT_BTN
        enabled = self.pot > 0 and self.clear_t <= 0.0 and not self.balls
        warning = False                 # no magma grace any more
        boff = 0
        if warning:
            flash = int(self.t * 10.0) % 2 == 0
            fill = CRIMSON if flash else YELLOW
            border = WHITE
            tcol = WHITE if flash else NAVY
            boff = -1 if flash else 0
        elif enabled:
            pulse = (self.t * 2.4) % 1.0
            boff = -1 if pulse < 0.5 else 0
            fill = MINT
            border = WHITE if pulse < 0.5 else CREAM
            tcol = NAVY
        elif self.collect_flash > 0.0:
            fill = YELLOW
            border = WHITE
            tcol = NAVY
        elif self.deny_flash > 0.0:
            fill = SLATE
            border = GRAY
            tcol = CREAM
        else:
            fill = NAVY
            border = SLATE
            tcol = GRAY

        pyxel.rect(x + 1, y + 2 + boff, w, h, BLACK)
        pyxel.rect(x, y + boff, w, h, fill)
        pyxel.rectb(x, y + boff, w, h, border)
        if enabled or self.collect_flash > 0.0:
            pyxel.rect(x + 3, y + 1 + boff, w - 6, 2, WHITE)
        if enabled or self.collect_flash > 0.0 or warning:
            # 16px bag icon + gap + big「とる！」 (60px) = 84px, centred
            ix = x + (w - 84) // 2
            if enabled or warning:
                blit("bag", ix, y + 7 + boff, scale=2)
                draw_big_text(ix + 84, y + 4 + boff, "とる！", tcol,
                              outline=None, align="right")
            else:
                draw_big_text(x + w // 2, y + 4 + boff, "とる！", tcol,
                              outline=None, align="center")
        else:
            draw_big_text(x + w // 2, y + 4 + boff, "とる！", tcol,
                          outline=None, align="center")

    # ---- particles ---------------------------------------------------------
    def _draw_particles(self):
        for p in self.particles:
            if p.delay > 0.0:
                continue
            k = p.life / p.max_life if p.max_life > 0 else 0.0
            x = int(round(p.x))
            y = int(round(p.y))
            if p.kind == "crumb":
                pyxel.rect(x, y, p.size, p.size, p.col)
            elif p.kind == "spark":
                if k < 0.25 and (self.frame // 2) % 2 == 0:
                    continue
                pyxel.pset(x, y, p.col)
                pyxel.rect(x - p.size, y, p.size * 2 + 1, 1, p.col)
                pyxel.rect(x, y - p.size, 1, p.size * 2 + 1, p.col)
            elif p.kind == "confetti":
                if int(p.life * 14 + p.spin) % 2 == 0:
                    pyxel.rect(x, y, 2, 4, p.col)
                else:
                    pyxel.rect(x, y, 4, 2, p.col)
            elif p.kind == "puff":
                r = p.size * (0.6 + (1.0 - k) * 1.0)
                pyxel.circ(x, y, r, p.col)
            elif p.kind == "fly":
                blit(p.text, x - 4, y - 4)
            elif p.kind == "text":
                jp_text(p.x, p.y, p.text, p.col, align="center", shadow=NAVY)

    # ---- clear banner / message -------------------------------------------
    def _draw_clear_banner(self):
        elapsed = CLEAR_TIME - self.clear_t
        pyxel.rect(0, 120, WIDTH, 64, NAVY)
        pyxel.rect(0, 120, WIDTH, 2, YELLOW)
        pyxel.rect(0, 182, WIDTH, 2, YELLOW)
        bob = int(round(math.sin(elapsed * 6.0) * 1.5))
        draw_big_text(WIDTH // 2, 128 + bob, self.clear_title, YELLOW,
                      outline=BLACK, shadow=BLACK, align="center")
        if elapsed > 0.35:
            jp_text(WIDTH // 2, 159, self.clear_sub, WHITE, align="center",
                    shadow=BLACK)

    def _draw_msg(self):
        msg = self.msg
        if msg is None:
            return
        w = jp_width(msg["text"])
        x = (WIDTH - w) // 2
        y = 40
        pyxel.rect(x - 7, y - 4, w + 14, 19, NAVY)
        pyxel.rectb(x - 7, y - 4, w + 14, 19, msg["col"])
        jp_text(x, y, msg["text"], msg["col"])

    # ---- title screen ------------------------------------------------------
    def _draw_title(self):
        t = self.t
        pyxel.cls(NAVY)
        # sky
        pyxel.rect(0, 0, WIDTH, 112, BLUE)
        # drifting clouds
        for cx, cy, cw in ((10, 10, 1.0), (120, 88, 0.8)):
            ox = int(((cx + t * 2.6 * cw) % 220) - 30)
            pyxel.circ(ox, cy, 5, WHITE)
            pyxel.circ(ox + 7, cy - 2, 6, WHITE)
            pyxel.circ(ox + 15, cy, 5, WHITE)
            pyxel.rect(ox - 4, cy, 24, 4, WHITE)
            pyxel.rect(ox - 2, cy + 4, 20, 1, LGRAY)
        # rolling hills and grass
        pyxel.circ(14, 118, 28, TEAL)
        pyxel.circ(168, 120, 30, TEAL)
        pyxel.rect(0, 104, WIDTH, 8, MINT)
        for x in range(4, WIDTH, 12):
            h = _hash(x, 3)
            pyxel.rect(x + (h % 6), 101 + (h % 2), 2, 3, MINT)

        # underground strata
        pyxel.rect(0, 112, WIDTH, 84, BROWN)
        pyxel.rect(0, 196, WIDTH, 66, MAROON)
        pyxel.rect(0, 262, WIDTH, 58, PURPLE)
        pyxel.rect(0, 112, WIDTH, 2, MAROON)
        for y in range(114, HEIGHT, 4):
            for x in range(2, WIDTH, 4):
                h = _hash(x * 3 + 1, y * 7 + 5)
                if y < 196:
                    if h % 11 == 0:
                        pyxel.pset(x + (h % 3), y + (h % 3), MAROON)
                    elif h % 37 == 0:
                        pyxel.pset(x + (h % 3), y + (h % 3), YELLOW)
                elif y < 262:
                    if h % 13 == 0:
                        pyxel.pset(x + (h % 3), y + (h % 3), PURPLE)
                    elif h % 41 == 0:
                        pyxel.pset(x + (h % 3), y + (h % 3), BROWN)
                else:
                    if h % 12 == 0:
                        pyxel.pset(x + (h % 3), y + (h % 3), NAVY)
                    elif h % 43 == 0:
                        pyxel.pset(x + (h % 3), y + (h % 3), PINK)

        # buried illustration treasures
        for name, x, y, sc in (
            ("coin", 16, 122, 1.0), ("gem", 28, 140, 1.0),
            ("coin", 140, 116, 1.0), ("bag", 160, 128, 1.0),
            ("chest", 18, 224, 1.5), ("gem", 150, 224, 1.5),
            ("coin", 60, 240, 1.0), ("gem", 40, 264, 1.0),
            ("coin", 92, 270, 1.0), ("coin", 150, 250, 1.0),
        ):
            blit(name, x, y, scale=sc)
        # twinkles
        for i, (sx, sy) in enumerate(((38, 130), (152, 116), (72, 232),
                                      (162, 244), (118, 256), (34, 278),
                                      (100, 246))):
            ph = (t * 0.8 + i * 0.29) % 1.0
            if ph < 0.3:
                k = ph / 0.3
                arm = 3 if 0.3 < k < 0.7 else 2
                col = WHITE if k < 0.6 else YELLOW
                pyxel.rect(sx - arm, sy, arm * 2 + 1, 1, col)
                pyxel.rect(sx, sy - arm, 1, arm * 2 + 1, col)

        # logo (two lines so it stays big in portrait)
        dy1 = lambda i: int(round(math.sin(t * 3.0 + i * 0.55) * 1.5))
        draw_big_text(WIDTH // 2, 14, "ほるほる", YELLOW, outline=BLACK,
                      shadow=BLACK, align="center", dy_fn=dy1)
        dy2 = lambda i: int(round(math.sin(t * 3.0 + 2.0 + i * 0.55) * 1.5))
        draw_big_text(WIDTH // 2, 42, "トレジャー", CREAM, outline=BLACK,
                      shadow=BLACK, align="center", dy_fn=dy2)
        jp_text(WIDTH // 2, 74, "たからを ほりあてよう！", WHITE,
                align="center", shadow=NAVY)

        # start button
        bx, by, bw, bh = TITLE_START_BTN
        pulse = (t * 1.8) % 1.0
        boff = -1 if pulse < 0.5 else 0
        pyxel.rect(bx + 1, by + 4 + boff, bw, bh, BLACK)
        pyxel.rect(bx, by + boff, bw, bh, YELLOW)
        pyxel.rectb(bx, by + boff, bw, bh, WHITE)
        pyxel.rect(bx, by + bh - 4 + boff, bw, 4, MAROON)
        pyxel.rect(bx + 1, by + bh - 4 + boff, bw - 2, 1, BROWN)
        # ball icon + big label (18 + 8 + 80 = 106px, centred in 138)
        ix = bx + (bw - 106) // 2
        bcx = ix + 9
        bcy = by + bh // 2 + boff
        pyxel.circ(bcx, bcy, 10, NAVY)
        pyxel.circ(bcx, bcy, 8, WHITE)
        pyxel.circ(bcx - 2, bcy - 2, 3, CREAM)
        pyxel.pset(bcx - 5, bcy - 5, WHITE)
        draw_big_text(ix + 106, by + 9 + boff, "スタート", NAVY,
                      outline=None, align="right")

        # mole mascot
        mbob = int(round(math.sin(t * 3.2) * 1.5))
        self._draw_mole("happy", 154, 148 + mbob)

        # status under the button
        status = "ちか %s  メダル %s" % (fmt_num(self.stage), fmt_num(self.medals))
        jp_text(WIDTH // 2, 197, status, CREAM, align="center", shadow=BLACK)

        # bottom-left: how-to button
        hx, hy, hw, hh = TITLE_HOWTO_BTN
        pyxel.rect(hx, hy, hw, hh, BLACK)
        pyxel.rectb(hx, hy, hw, hh, CREAM)
        jp_text(hx + hw // 2, hy + 5, "? あそびかた", CREAM, align="center")

        # best record (above the bottom row, so the capsule button fits)
        jp_text(WIDTH - 6, 274, "ベスト ちか %s" % fmt_num(self.best_stage),
                CREAM, align="right", shadow=NAVY)

        # capsule toy button (bottom-right) with a tiny capsule icon
        cx, cy, cw, ch = TITLE_CAPSULE_BTN
        pyxel.rect(cx, cy, cw, ch, BLACK)
        pyxel.rectb(cx, cy, cw, ch, CREAM)
        pyxel.circ(cx + 13, cy + 11, 5, YELLOW)
        pyxel.circ(cx + 15, cy + 11, 4, PINK)
        jp_text(cx + 45, cy + 5, "カプセル", CREAM, align="center")

        # sound toggle
        self._draw_sound_button(TITLE_SOUND_BTN)

    # ---- tutorial ----------------------------------------------------------
    def _draw_tutorial(self):
        pyxel.cls(NAVY)
        for x in range(0, WIDTH, 16):
            pyxel.rect(x, 0, 8, 1, SLATE)
            pyxel.rect(x + 8, HEIGHT - 1, 8, 1, SLATE)
        draw_big_text(WIDTH // 2, 10, "あそびかた", YELLOW, outline=BLACK,
                      shadow=BLACK, align="center")

        lines = (
            ("がめんを タップ！", "バケツの いちから", "たまが おちて ほるよ！"),
            ("「とる！」を おすと", "おたからが", "メダルに なって つぎへ！"),
            ("あかい あなは キケン！", "おちたら すぐに", "「おしい！」だよ"),
        )
        for i, cy in enumerate(TUTORIAL_CARD_YS):
            self._draw_tutorial_card(i, cy, lines[i])

        jp_text(WIDTH // 2, 230, "ブロックを ほると JPゲージ！", YELLOW,
                align="center", shadow=BLACK)

        bx, by, bw, bh = TUTORIAL_OK_BTN
        pyxel.rect(bx + 1, by + 3, bw, bh, BLACK)
        pyxel.rect(bx, by, bw, bh, MINT)
        pyxel.rectb(bx, by, bw, bh, WHITE)
        pyxel.rect(bx + 3, by + 1, bw - 6, 2, WHITE)
        draw_big_text(WIDTH // 2, by + 5, "わかった！", NAVY, outline=None,
                      align="center")

        # friendly footer
        self._draw_mole("happy", 24, 288)
        jp_text(52, 295, "たのしく あそぼうね！", CREAM)

    def _draw_tutorial_card(self, i, cy, texts):
        pyxel.rect(6, cy, 168, TUTORIAL_CARD_H, NAVY)
        pyxel.rectb(6, cy, 168, TUTORIAL_CARD_H, SLATE)
        pyxel.rect(9, cy + 5, 40, TUTORIAL_CARD_H - 10, BLACK)
        pyxel.rectb(9, cy + 5, 40, TUTORIAL_CARD_H - 10, GRAY)
        jp_text(12, cy + 6, str(i + 1), YELLOW)
        if i == 0:
            # tiny dirt field with a dropped ball and its sparkling path
            pyxel.rect(17, cy + 15, 26, 32, BROWN)
            for k in range(6):
                pyxel.rect(19 + (k * 7) % 20, cy + 20 + k * 4, 3, 2, MAROON)
            pyxel.rect(17, cy + 47, 26, 2, MAROON)
            for k in range(5):
                pyxel.rect(29, cy + 27 + k * 4, 2, 2, WHITE if k % 2 else YELLOW)
            pyxel.circ(30, cy + 22, 5, NAVY)
            pyxel.circ(30, cy + 22, 4, WHITE)
            pyxel.circ(29, cy + 21, 1, CREAM)
        elif i == 1:
            blit("bag", 21, cy + 9, scale=2)
            pyxel.tri(26, cy + 28, 36, cy + 28, 31, cy + 34, WHITE)
            blit("coin", 25, cy + 38, scale=1.5)
        else:
            # mini magma pit with a warning sign
            pyxel.rect(14, cy + 36, 32, 14, CRIMSON)
            pyxel.rect(14, cy + 36, 32, 2, YELLOW)
            for k in range(4):
                pyxel.rect(17 + k * 7, cy + 41 + (k % 2) * 3, 3, 3,
                           YELLOW if k % 2 == 0 else PINK)
            blit("warn", 23, cy + 12, scale=1.8)
        jp_text(54, cy + 6, texts[0], WHITE)
        jp_text(54, cy + 21, texts[1], CREAM)
        jp_text(54, cy + 36, texts[2], CREAM)

    # ---- pause -------------------------------------------------------------
    def _draw_pause(self):
        pyxel.rect(12, 44, 156, 220, NAVY)
        pyxel.rectb(12, 44, 156, 220, CREAM)
        pyxel.rectb(15, 47, 150, 214, SLATE)
        draw_big_text(WIDTH // 2, 54, "ひとやすみ", YELLOW, outline=BLACK,
                      shadow=BLACK, align="center")

        x, y, w, h = PAUSE_RESUME_BTN
        pyxel.rect(x + 1, y + 3, w, h, BLACK)
        pyxel.rect(x, y, w, h, MINT)
        pyxel.rectb(x, y, w, h, WHITE)
        pyxel.rect(x + 3, y + 1, w - 6, 2, WHITE)
        draw_big_text(WIDTH // 2, y + 4, "つづける", NAVY, outline=None,
                      align="center")

        self._draw_small_button(PAUSE_HOWTO_BTN, "あそびかた", SLATE, CREAM)
        self._draw_small_button(
            PAUSE_SOUND_BTN, "おと：" + ("オン" if self.sound_on else "オフ"),
            SLATE, CREAM)
        self._draw_small_button(PAUSE_TITLE_BTN, "タイトルへ", MAROON, CREAM)
        self._draw_mole("normal", 78, 212)
        jp_text(WIDTH // 2, 242, "ちか %s  ベスト %s" % (
            fmt_num(self.stage), fmt_num(self.best_stage)),
            CREAM, align="center")

    def _draw_small_button(self, rect, label, fill, tcol):
        x, y, w, h = rect
        pyxel.rect(x, y, w, h, fill)
        pyxel.rectb(x, y, w, h, CREAM)
        jp_text(x + w // 2, y + (h - 11) // 2, label, tcol, align="center")


    # ---- boost shop overlay ------------------------------------------------
    def _draw_boost(self):
        pyxel.rect(8, 38, 164, 232, NAVY)
        pyxel.rectb(8, 38, 164, 232, CREAM)
        pyxel.rectb(11, 41, 158, 226, SLATE)
        draw_big_text(WIDTH // 2, 48, "ブースト", YELLOW, outline=BLACK,
                      shadow=BLACK, align="center")
        jp_text(WIDTH // 2, 72, "つぎの 1だまに つかえる", CREAM,
                align="center")
        jp_text(WIDTH // 2, 86, "メダル %sまい" % fmt_num(self.medals),
                YELLOW, align="center")

        self._draw_boost_card(BOOST_POWER_BTN, "パワフルボール",
                              BOOST_POWER_COST, self.boost_power,
                              "ほる はんい アップ！", YELLOW, "ic_power")
        self._draw_boost_card(BOOST_GUARD_BTN, "まぐまガード",
                              BOOST_GUARD_COST, self.boost_guard,
                              "まぐまでも セーフ！", MINT, "ic_guard")

        x, y, w, h = BOOST_CLOSE_BTN
        pyxel.rect(x + 1, y + 2, w, h, BLACK)
        pyxel.rect(x, y, w, h, MINT)
        pyxel.rectb(x, y, w, h, WHITE)
        jp_text(x + w // 2, y + 8, "とじる", NAVY, align="center")

        jp_text(WIDTH // 2, 243, "ブーストは つぎの 1だまだけ", CREAM,
                align="center")

    def _draw_boost_card(self, rect, name, cost, armed, effect, accent, icon):
        x, y, w, h = rect
        pyxel.rect(x + 1, y + 2, w, h, BLACK)
        if armed:
            fill, border, tcol, scol = accent, WHITE, NAVY, NAVY
            line1, line2 = name, "セットずみ！"
        elif self.medals >= cost:
            fill, border, tcol, scol = NAVY, accent, CREAM, CREAM
            line1, line2 = "%s %dまい" % (name, cost), effect
        else:
            fill, border, tcol, scol = SLATE, GRAY, LGRAY, LGRAY
            line1, line2 = "%s %dまい" % (name, cost), effect
        pyxel.rect(x, y, w, h, fill)
        pyxel.rectb(x, y, w, h, border)
        blit(icon, x + 9, y + (h - 11) // 2)
        tx = x + 26 + (w - 30) // 2
        jp_text(tx, y + 8, line1, tcol, align="center")
        jp_text(tx, y + 23, line2, scol, align="center")

    # ---- capsule toy screen ------------------------------------------------
    def _draw_capsule(self):
        pyxel.cls(NAVY)
        for i in range(18):
            h = _hash(i, 7)
            pyxel.pset((i * 37 + h) % WIDTH, (i * 53 + h * 3) % HEIGHT,
                       SLATE if h % 2 else GRAY)
        draw_big_text(WIDTH // 2, 6, "カプセル", YELLOW, outline=BLACK,
                      shadow=BLACK, align="center")
        jp_text(WIDTH // 2, 33, "1かい %dまい" % CAPSULE_COST, CREAM,
                align="center")

        # capsule machine
        mx, my = 44, 74
        pyxel.circ(mx, my, 25, SLATE)
        pyxel.circ(mx, my, 22, BLACK)
        for dx, dy, col in ((-10, -10, YELLOW), (4, -13, PINK), (11, -4, MINT),
                            (-6, 0, WHITE), (2, 5, CREAM), (-14, 5, TEAL)):
            pyxel.circ(mx + dx, my + dy, 5, col)
            pyxel.circ(mx + dx - 1, my + dy - 1, 1, WHITE)
        pyxel.rect(18, 88, 52, 20, CRIMSON)
        pyxel.rect(18, 88, 52, 2, YELLOW)
        pyxel.rectb(18, 88, 52, 20, BLACK)
        pyxel.rect(28, 96, 14, 7, BLACK)
        pyxel.rect(30, 98, 10, 3, YELLOW)
        pyxel.circ(58, 98, 5, YELLOW)
        pyxel.circ(58, 98, 3, CREAM)
        pyxel.rect(40, 108, 8, 2, SLATE)

        # collection summary on the right
        owned = len(self.hats)
        total = len(HATS) - 1
        jp_text(126, 48, "あつめた かず", CREAM, align="center")
        jp_text(126, 61, "%d / %d" % (owned, total), YELLOW, align="center")
        jp_text(126, 78, "いまの ぼうし", CREAM, align="center")
        jp_text(126, 91, HATS[self.hat][1], YELLOW, align="center")

        # message line
        msg = self.capsule_msg or {"text": "カプセルを まわしてね！",
                                   "col": CREAM}
        jp_text(WIDTH // 2, 113, msg["text"], msg["col"], align="center")

        # draw button
        x, y, w, h = CAPSULE_DRAW_BTN
        left = bool(self.capsule_left())
        if not left:
            fill, border, tcol, label = SLATE, GRAY, LGRAY, "コンプリート！"
        elif self.medals >= CAPSULE_COST:
            fill, border, tcol = MINT, WHITE, NAVY
            label = "まわす  %dまい" % CAPSULE_COST
        else:
            fill, border, tcol = SLATE, GRAY, LGRAY
            label = "まわす  %dまい" % CAPSULE_COST
        pyxel.rect(x + 1, y + 2, w, h, BLACK)
        pyxel.rect(x, y, w, h, fill)
        pyxel.rectb(x, y, w, h, border)
        jp_text(x + w // 2, y + 10, label, tcol, align="center")

        # owned hats grid (tap a hat to wear it; tap the worn one to take it off)
        for i in range(1, len(HATS)):
            tx, ty, tw, th = capsule_tile_rect(i - 1)
            if i in self.hats:
                pyxel.rect(tx, ty, tw, th, NAVY)
                pyxel.rectb(tx, ty, tw, th,
                            YELLOW if self.hat == i else CREAM)
                if self.hat == i:
                    pyxel.rectb(tx + 1, ty + 1, tw - 2, th - 2, YELLOW)
                self._draw_mole("happy", tx + 8, ty + 10, hat=i)
            else:
                pyxel.rect(tx, ty, tw, th, BLACK)
                pyxel.rectb(tx, ty, tw, th, SLATE)
                jp_text(tx + tw // 2, ty + 15, "?", GRAY, align="center")

        # back button
        x, y, w, h = CAPSULE_BACK_BTN
        pyxel.rect(x + 1, y + 2, w, h, BLACK)
        pyxel.rect(x, y, w, h, CREAM)
        pyxel.rectb(x, y, w, h, WHITE)
        jp_text(x + w // 2, y + 9, "もどる", NAVY, align="center")

        jp_text(WIDTH // 2, 300, "ぼうしを あつめて きせかえ！", CREAM,
                align="center")


def main():
    pyxel.init(WIDTH, HEIGHT, title="HORU HORU TREASURE", fps=FPS)
    pyxel.mouse(True)
    game = Game()
    pyxel.run(lambda: game.update(), game.draw)


if __name__ == "__main__":
    main()
