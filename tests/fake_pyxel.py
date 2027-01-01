"""A tiny stand-in for the `pyxel` module so HORU HORU TREASURE can be tested headless."""

import sys
import types


class _NoOp:
    def __init__(self, *a, **k):
        pass

    def __call__(self, *a, **k):
        return None


class FakeImage:
    def __init__(self, w=0, h=0):
        self.width = w
        self.height = h
        self.pixels = {}
        self.ops = []

    def _rec(self, op):
        if len(self.ops) < 5000:
            self.ops.append(op)

    def pset(self, x, y, col):
        self.pixels[(x, y)] = col
        self._rec(("pset", x, y, col))

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)

        def rec(*a, **k):
            self._rec((name,) + a)
            return None

        return rec


class FakeFont:
    def __init__(self, filename, font_size=None):
        self.filename = filename
        self.font_size = font_size

    def text_width(self, s):
        return sum(10 if ord(ch) >= 127 else 6 for ch in s)


class FakeSound:
    def __init__(self):
        self.text = ""

    def mml(self, text):
        self.text = text

    def total_sec(self):
        return 0.2


class FakeMusic:
    def __init__(self):
        self.channels = None

    def set(self, *channels):
        self.channels = channels


def install():
    mod = types.ModuleType("pyxel")
    mod._next_key = 1000

    def key(name):
        mod._next_key += 1
        setattr(mod, name, mod._next_key)

    for name in (
        "KEY_SPACE", "KEY_RETURN", "KEY_ESCAPE", "KEY_M", "KEY_P", "KEY_Q",
        "KEY_UP", "KEY_DOWN", "KEY_LEFT", "KEY_RIGHT", "KEY_NONE",
        "MOUSE_BUTTON_LEFT", "MOUSE_BUTTON_RIGHT", "MOUSE_BUTTON_MIDDLE",
        "MOUSE_POS_X", "MOUSE_POS_Y", "MOUSE_WHEEL_X", "MOUSE_WHEEL_Y",
    ):
        key(name)

    mod.images = [FakeImage() for _ in range(3)]
    mod.sounds = [FakeSound() for _ in range(64)]
    mod.musics = [FakeMusic() for _ in range(8)]
    mod.Image = FakeImage
    mod.Font = FakeFont

    state = {
        "held": set(), "pressed": set(), "log": [], "mx": 0.0, "my": 0.0,
        "quit": False, "draws": [], "fonts": [], "pos": None,
    }
    mod.btn = lambda k: k in state["held"]
    mod.btnp = lambda k: k in state["pressed"]
    mod.btnv = lambda k: (
        state["mx"] if k == mod.MOUSE_POS_X
        else (state["my"] if k == mod.MOUSE_POS_Y else 0)
    )
    mod.play = lambda ch, snd, *a, **k: state["log"].append(("play", ch, snd))
    mod.stop = lambda *a, **k: state["log"].append(("stop",) + a)
    mod.playm = lambda *a, **k: state["log"].append(("playm",) + a)
    # Simulates the SFX channel being busy when state["pos"] is set.
    mod.play_pos = lambda ch: state["pos"] if ch == 3 else None
    mod.quit = lambda: state.__setitem__("quit", True)
    mod.screenshot = lambda *a, **k: state["log"].append(("screenshot",) + a)
    mod.mouse = lambda *a, **k: None
    mod.init = lambda *a, **k: None
    mod.run = lambda *a, **k: None

    def _font(filename, font_size=None):
        state["fonts"].append(filename)
        return FakeFont(filename, font_size)

    mod.Font = _font
    mod._state = state

    # record every draw-ish call
    def _rec(name):
        def f(*a, **k):
            state["draws"].append((name,) + a)
            return None
        return f

    for name in ("cls", "pset", "rect", "rectb", "circ", "circb", "elli",
                 "line", "tri", "trib", "blt", "bltm", "text", "camera",
                 "clip", "pal", "dither", "flip", "show"):
        setattr(mod, name, _rec(name))

    def _getattr(name):
        if name.startswith("__"):
            raise AttributeError(name)
        return _NoOp()

    mod.__getattr__ = _getattr
    sys.modules["pyxel"] = mod
    return mod
