"""Headless logic tests for HORU HORU TREASURE (uses tests/fake_pyxel.py)."""

import ast
import importlib.util
import os
import random
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_pyxel  # noqa: E402

px = fake_pyxel.install()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN_PY = os.path.join(ROOT, "main.py")
spec = importlib.util.spec_from_file_location("horu_horu_main", MAIN_PY)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
DT = m.DT
Inp = m.Inp

# handy click targets (centres of the buttons)
TITLE_START = (m.TITLE_START_BTN[0] + m.TITLE_START_BTN[2] // 2,
               m.TITLE_START_BTN[1] + m.TITLE_START_BTN[3] // 2)
TITLE_HOWTO = (m.TITLE_HOWTO_BTN[0] + m.TITLE_HOWTO_BTN[2] // 2,
               m.TITLE_HOWTO_BTN[1] + m.TITLE_HOWTO_BTN[3] // 2)
TUTORIAL_OK = (m.TUTORIAL_OK_BTN[0] + m.TUTORIAL_OK_BTN[2] // 2,
               m.TUTORIAL_OK_BTN[1] + m.TUTORIAL_OK_BTN[3] // 2)
COLLECT = (m.COLLECT_BTN[0] + m.COLLECT_BTN[2] // 2,
           m.COLLECT_BTN[1] + m.COLLECT_BTN[3] // 2)
PAUSE_RESUME = (m.PAUSE_RESUME_BTN[0] + 10, m.PAUSE_RESUME_BTN[1] + 10)
PAUSE_HOWTO = (m.PAUSE_HOWTO_BTN[0] + 10, m.PAUSE_HOWTO_BTN[1] + 10)
PAUSE_SOUND = (m.PAUSE_SOUND_BTN[0] + 10, m.PAUSE_SOUND_BTN[1] + 10)
PAUSE_TITLE = (m.PAUSE_TITLE_BTN[0] + 10, m.PAUSE_TITLE_BTN[1] + 10)
SOUND_BTN = (m.SOUND_BTN[0] + 7, m.SOUND_BTN[1] + 7)
PAUSE_BTN = (m.PAUSE_BTN[0] + 7, m.PAUSE_BTN[1] + 7)
TITLE_SOUND = (m.TITLE_SOUND_BTN[0] + 7, m.TITLE_SOUND_BTN[1] + 7)
TITLE_CAPSULE = (m.TITLE_CAPSULE_BTN[0] + 10, m.TITLE_CAPSULE_BTN[1] + 10)
BOOST_OPEN = (m.BOOST_BTN[0] + 10, m.BOOST_BTN[1] + 7)
BOOST_POWER = (m.BOOST_POWER_BTN[0] + 10, m.BOOST_POWER_BTN[1] + 10)
BOOST_GUARD = (m.BOOST_GUARD_BTN[0] + 10, m.BOOST_GUARD_BTN[1] + 10)
BOOST_CLOSE = (m.BOOST_CLOSE_BTN[0] + 10, m.BOOST_CLOSE_BTN[1] + 10)
HOME = (m.HOME_BTN[0] + 8, m.HOME_BTN[1] + 7)
CAPSULE_DRAW = (m.CAPSULE_DRAW_BTN[0] + 10, m.CAPSULE_DRAW_BTN[1] + 10)
CAPSULE_BACK = (m.CAPSULE_BACK_BTN[0] + 10, m.CAPSULE_BACK_BTN[1] + 10)
CAPSULE_TILES = []
for _i in range(len(m.HATS) - 1):
    _r = m.capsule_tile_rect(_i)
    CAPSULE_TILES.append((_r[0] + _r[2] // 2, _r[1] + _r[3] // 2))
FIELD_CLICK = (90, 120)


def click(x, y):
    return Inp(px=x, py=y, pressed=True, held=True)


class Base(unittest.TestCase):
    def setUp(self):
        st = px._state
        for key in ("held", "pressed", "log", "draws", "fonts"):
            st[key].clear()
        st["mx"] = 0.0
        st["my"] = 0.0
        st["quit"] = False
        self.g = m.Game(save=False, audio=False, rng=random.Random(1234))

    # helpers -------------------------------------------------------------
    def tick(self, n=1, inp=None):
        for _ in range(n):
            self.g.update(DT, inp if inp is not None else Inp())

    def click(self, pos):
        self.g.update(DT, click(*pos))

    def start_play(self, tutorial_seen=True):
        g = self.g
        g.tutorial_seen = tutorial_seen
        g.screen = "play"
        return g

    def ready_title(self, g=None):
        """Let the title's input guard expire (the title ignores early taps)."""
        g = self.g if g is None else g
        for _ in range(int(m.TITLE_GUARD_TIME / DT) + 3):
            g.update(DT, Inp())

    def drop(self, x=90):
        """Put the bucket at x, then tap the field (drops from the bucket)."""
        self.g.launcher_x = float(x)
        return self.click((90, 120))

    def wait_balls_done(self, limit=1400):
        g = self.g
        for _ in range(limit):
            self.tick()
            if not g.balls:
                return True
        return False

    def find_hidden(self, kind=None):
        for tr in self.g.treasures:
            if not tr["found"] and (kind is None or tr["kind"] == kind):
                return tr
        return None

    def make_all_found_but(self, n_keep=1):
        """Mark every treasure found except n_keep (via the real find path)."""
        g = self.g
        hidden = [t for t in g.treasures if not t["found"]]
        for tr in hidden[:len(hidden) - n_keep]:
            g._find_treasure(tr)

    def bank_all(self):
        g = self.g
        while g.pot > 0:
            g.collect()
            self.tick()


# ---------------------------------------------------------------------------

class GeometryAndBalanceTests(unittest.TestCase):
    def test_portrait_resolution_and_big_blocks(self):
        self.assertEqual((m.WIDTH, m.HEIGHT), (180, 320))
        self.assertLess(m.WIDTH, m.HEIGHT)
        self.assertGreaterEqual(m.CELL, 12)
        self.assertGreaterEqual(m.BALL_R, 6.5)          # bigger ball
        self.assertGreaterEqual(m.PEG_R, 3.0)
        self.assertGreaterEqual(m.DIG_RADIUS, 18.0)     # wider dig for multi-block treasures
        self.assertEqual(m.COLS * m.CELL, m.FIELD_W)
        self.assertEqual(m.DIRT_Y0 + m.ROWS * m.CELL, m.SLOT_Y)
        self.assertEqual(m.SLOT_Y + m.SLOT_H, m.FIELD_BOTTOM)
        self.assertEqual(m.FIELD_BOTTOM - m.FIELD_Y, m.FIELD_H)
        self.assertLessEqual(m.FIELD_RIGHT, m.WIDTH)
        self.assertGreaterEqual(m.COLLECT_BTN[1] + m.COLLECT_BTN[3], m.HEIGHT - 8)

    def test_pegs_and_slots_are_inside_the_field(self):
        for px_, py in m.PEGS:
            self.assertGreater(px_, m.FIELD_X + m.PEG_R)
            self.assertLess(px_, m.FIELD_RIGHT - m.PEG_R)
            self.assertGreater(py, m.DIRT_Y0)
            self.assertLess(py, m.SLOT_Y - m.PEG_R)
        self.assertEqual(len(m.PEGS), 32)
        self.assertEqual(m.SLOT_X0, m.FIELD_X)
        self.assertEqual(m.SLOT_X0 + m.SLOT_W * m.NSLOTS, m.FIELD_RIGHT)

    def test_wall_guard_pegs_block_edge_slips(self):
        left = [p for p in m.PEGS if p[0] <= m.FIELD_X + m.BALL_R + 6]
        right = [p for p in m.PEGS if p[0] >= m.FIELD_RIGHT - m.BALL_R - 6]
        self.assertGreaterEqual(len(left), 4)
        self.assertGreaterEqual(len(right), 4)

    def test_big_ball_fits_through_slots_and_pegs(self):
        # the ball must fit through a slot mouth and between neighbouring pegs
        self.assertGreater(m.SLOT_W - 4, m.BALL_R * 2)
        xs = sorted(set(px for px, _ in m.PEGS))
        gaps = [b - a for a, b in zip(xs, xs[1:])]
        self.assertTrue(all(g > m.BALL_R * 2 for g in gaps))

    def test_no_minigames_remain(self):
        for name in ("CATCH_TIME", "CATCH_RADIUS", "CATCH_RATE_START", "CHEST_BONUS",
                     "CHEST_CONSOLATION", "CHEST_BALLS", "CHEST_MINI_SIZE",
                     "MINI_EVERY", "MINI_RESULT_TIME", "SND_MINI", "SND_MINI_END"):
            self.assertFalse(hasattr(m, name), name)
        g = m.Game(save=False, audio=False, rng=random.Random(1))
        for name in ("start_minigame", "gen_chest_stage", "_catch_item",
                     "_finish_chest", "_update_minigame", "_draw_minigame",
                     "minigame_kind"):
            self.assertFalse(hasattr(g, name), name)
        self.assertNotIn("mini_clears", m.STAT_KEYS)
        self.assertEqual(g.mode, "stage")

    def test_treasures_are_multi_block(self):
        self.assertEqual(m.TREASURE_SIZES["coin"], (2, 1))
        self.assertEqual(m.TREASURE_SIZES["gem"], (2, 2))
        self.assertEqual(m.TREASURE_SIZES["bag"], (2, 2))
        self.assertEqual(m.TREASURE_SIZES["chest"], (3, 2))
        for kind, (w, h) in m.TREASURE_SIZES.items():
            self.assertGreaterEqual(w * h, 2, kind)      # every treasure is multi-block
            self.assertIn(kind, m.TREASURE_SCALE)
            size = 8 * m.TREASURE_SCALE[kind]
            self.assertLessEqual(size, w * m.CELL + 0.01, kind)
            self.assertLessEqual(size, h * m.CELL + 0.01, kind)

    def test_fmt_num(self):
        self.assertEqual(m.fmt_num(0), "0")
        self.assertEqual(m.fmt_num(999), "999")
        self.assertEqual(m.fmt_num(99999), "99999")
        self.assertEqual(m.fmt_num(100000), "10万")
        self.assertEqual(m.fmt_num(123456), "12.3万")
        self.assertEqual(m.fmt_num(1000000), "100万")
        self.assertEqual(m.fmt_num(100000000), "1億")
        self.assertEqual(m.fmt_num(123000000), "1.2億")

    def test_helpers(self):
        self.assertEqual(m.clamp(5, 0, 3), 3)
        self.assertEqual(m.clamp(-1, 0, 3), 0)
        self.assertTrue(m._in(5, 5, (0, 0, 10, 10)))
        self.assertFalse(m._in(10, 5, (0, 0, 10, 10)))
        self.assertEqual(m._hash(1, 2), m._hash(1, 2))
        self.assertNotEqual(m._hash(1, 2), m._hash(2, 1))
        self.assertEqual(m.jp_width("ちか"), 20)
        self.assertEqual(m.jp_width("123"), 18)

    def test_treasure_counts_and_curve(self):
        self.assertEqual(m.treasure_counts(1), (("coin", 5), ("gem", 2), ("bag", 1), ("chest", 1)))
        self.assertEqual(m.treasure_counts(3), (("coin", 6), ("gem", 3), ("bag", 1), ("chest", 1)))
        self.assertEqual(m.treasure_counts(10), (("coin", 8), ("gem", 5), ("bag", 3), ("chest", 2)))
        prev = 0
        for s in range(1, 40):
            total = sum(n for _, n in m.treasure_counts(s))
            self.assertGreaterEqual(total, prev)
            self.assertLessEqual(total, 19)
            prev = total
        self.assertEqual(m.treasure_counts(0), m.treasure_counts(1))

    def test_magma_and_bonus_and_theme(self):
        self.assertEqual([m.magma_count(s) for s in (1, 2, 3, 6, 7, 20)], [1, 1, 2, 2, 2, 2])
        self.assertEqual(m.stage_bonus(1), 6)
        self.assertEqual(m.stage_bonus(10), 15)
        self.assertEqual([m.stage_theme(s) for s in (1, 2, 3, 4, 5, 8)], [0, 1, 2, 3, 0, 3])
        self.assertEqual(len(m.THEMES), 5)                 # 4 normal themes + gold
        self.assertEqual(m.NORMAL_THEME_COUNT, 4)
        self.assertEqual(m.JP_THEME, 4)
        self.assertEqual(m.THEMES[m.JP_THEME]["name"], "きん")
        self.assertEqual(len({t["dirt"] for t in m.THEMES[:4]}), 4)
        self.assertEqual(m.JP_MAX, 2000)
        self.assertEqual(m.JP_MULT_MAX, 8)

    def test_stage_value_grows(self):
        def total(stage):
            return sum(m.TREASURE_VALUE[k] * n for k, n in m.treasure_counts(stage))
        # keep in sync with the balance table in README.md
        self.assertEqual([total(s) for s in (1, 2, 3, 4, 5, 6, 8, 10)],
                         [26, 26, 30, 35, 36, 49, 55, 58])
        self.assertEqual([m.stage_bonus(s) for s in (1, 2, 3, 4, 5, 6, 8, 10)],
                         [6, 7, 8, 9, 10, 11, 13, 15])
        self.assertGreater(total(5), total(3))
        self.assertGreater(total(10), total(5))
        self.assertEqual(sum(m.TREASURE_VALUE[k] * n for k, n in m.JP_TREASURE_COUNTS), 76)
# ---------------------------------------------------------------------------

class StageGenerationTests(Base):
    def test_fresh_stage_1(self):
        g = self.g
        self.assertEqual(g.stage, 1)
        self.assertEqual(g.total_count, 9)
        self.assertEqual(g.found_count, 0)
        self.assertEqual(len(g.treasures), 9)
        self.assertEqual(len(g.treasure_at), 28)          # 5*2 + 2*4 + 1*4 + 1*6 blocks
        self.assertEqual(sum(t["w"] * t["h"] for t in g.treasures), 28)
        self.assertEqual(sum(t["value"] for t in g.treasures), 26)
        self.assertEqual(len(g.magma), 1)
        self.assertEqual(g.dig, set())
        self.assertEqual(g.pot, 0)
        self.assertEqual(g.balls, [])
        kinds = sorted(t["kind"] for t in g.treasures)
        self.assertEqual(kinds, sorted(["coin"] * 5 + ["gem"] * 2 + ["bag"] + ["chest"]))
        for tr in g.treasures:
            for k in tr["cells"]:
                self.assertIs(g.treasure_at[k], tr)

    def test_treasure_placement_bounds_sizes_and_uniqueness(self):
        g = self.g
        for stage in (1, 2, 5, 9, 12, 30, 60):
            g.gen_stage(stage)
            covered = set()
            keys = [t["key"] for t in g.treasures]
            self.assertEqual(len(keys), len(set(keys)))
            self.assertEqual(g.total_count, len(g.treasures))
            self.assertEqual(len(g.magma), m.magma_count(stage))
            self.assertEqual(len(set(g.magma)), len(g.magma))
            for t in g.treasures:
                w, h = m.TREASURE_SIZES[t["kind"]]
                self.assertEqual((t["w"], t["h"]), (w, h))
                self.assertEqual(len(t["cells"]), w * h)
                self.assertFalse(t["found"])
                self.assertEqual(t["value"], m.TREASURE_VALUE[t["kind"]])
                self.assertEqual(t["cx"], m.FIELD_X + (t["c"] + w * 0.5) * m.CELL)
                self.assertEqual(t["cy"], m.DIRT_Y0 + (t["r"] + h * 0.5) * m.CELL)
                for k in t["cells"]:
                    cc, rr = k % m.COLS, k // m.COLS
                    self.assertIn(cc, range(t["c"], t["c"] + w))
                    self.assertIn(rr, range(t["r"], t["r"] + h))
                    self.assertTrue(m.TREASURE_COLS[0] <= cc <= m.TREASURE_COLS[1])
                    self.assertTrue(m.TREASURE_ROWS[0] <= rr <= m.TREASURE_ROWS[1])
                    self.assertNotIn(k, covered)          # no shared blocks
                    covered.add(k)
                    self.assertIs(g.treasure_at[k], t)
            self.assertEqual(len(covered), sum(t["w"] * t["h"] for t in g.treasures))
            self.assertEqual(len(g.treasure_at), len(covered))

    def test_generation_is_deterministic_per_stage(self):
        g1 = m.Game(save=False, audio=False, rng=random.Random(1))
        g2 = m.Game(save=False, audio=False, rng=random.Random(999))
        g1.gen_stage(7)
        g2.gen_stage(7)
        sig = lambda g: ([(t["kind"], t["c"], t["r"], t["w"], t["h"]) for t in g.treasures], g.magma)
        self.assertEqual(sig(g1), sig(g2))
        g2.gen_stage(8)
        self.assertNotEqual(sig(g1), sig(g2))

    def test_jp_stage_layout(self):
        g = self.start_play()
        g.stage = 4
        g.gen_jp_stage()
        self.assertEqual(g.mode, "jp")
        self.assertEqual(g.theme, m.JP_THEME)
        self.assertEqual(g.total_count, sum(n for _, n in m.JP_TREASURE_COUNTS))
        self.assertEqual(sum(t["value"] for t in g.treasures), 76)
        self.assertEqual(len(g.treasure_at), 64)          # 4*(2 + 4 + 4 + 6) blocks
        self.assertEqual(g.magma, ())
        for t in g.treasures:
            self.assertTrue(m.JP_COLS[0] <= t["c"] and t["c"] + t["w"] - 1 <= m.JP_COLS[1])
            self.assertTrue(m.JP_ROWS[0] <= t["r"] and t["r"] + t["h"] - 1 <= m.JP_ROWS[1])
        g2 = self.start_play()
        g2.stage = 4
        g2.gen_jp_stage()
        self.assertEqual([(t["kind"], t["c"], t["r"]) for t in g.treasures],
                         [(t["kind"], t["c"], t["r"]) for t in g2.treasures])

    def test_gen_stage_resets_runtime_state(self):
        g = self.start_play()
        self.drop(60)
        self.tick(20)
        g.pot = 7
        g.msg = {"text": "x", "col": m.WHITE, "t": 1.0}
        self.assertGreater(len(g.dig), 0)
        g.gen_stage(4)
        self.assertEqual(g.stage, 4)
        self.assertEqual(g.theme, 3)
        self.assertEqual(g.pot, 0)
        self.assertEqual(g.dig, set())
        self.assertEqual(g.balls, [])
        self.assertEqual(g.found_count, 0)
        self.assertEqual(g.allow_t, 0.0)
        self.assertEqual(g.total_count, sum(n for _, n in m.treasure_counts(4)))
# ---------------------------------------------------------------------------
class SaveLoadTests(unittest.TestCase):
    def test_defaults_for_new_player(self):
        g = m.Game(save=False, audio=False, rng=random.Random(3))
        self.assertEqual(g.medals, m.START_MEDALS)
        self.assertEqual((g.stage, g.best_stage), (1, 1))
        self.assertTrue(g.sound_on)
        self.assertFalse(g.tutorial_seen)
        for k in m.STAT_KEYS:
            self.assertEqual(g.stats[k], 0)
        self.assertEqual(g.screen, "title")

    def test_round_trip(self):
        g = m.Game(save=False, audio=False, rng=random.Random(3))
        g.medals = 123
        g.stage = 4
        g.best_stage = 6
        g.sound_on = False
        g.tutorial_seen = True
        g.stats.update({"balls": 11, "treasures": 7, "collected": 30, "lost": 2,
                        "clears": 3, "bonus": 21, "allowances": 1, "play_time": 12.5})
        data = g.save_data()
        h = m.Game(save=False, saved=data, audio=False, rng=random.Random(4))
        self.assertEqual(h.medals, 123)
        self.assertEqual(h.stage, 4)
        self.assertEqual(h.best_stage, 6)
        self.assertFalse(h.sound_on)
        self.assertTrue(h.tutorial_seen)
        self.assertEqual(h.stats, g.stats)
        self.assertEqual(h.theme, m.stage_theme(4))
        self.assertEqual(h.total_count, sum(n for _, n in m.treasure_counts(4)))

    def test_bad_save_values_are_sanitised(self):
        data = {"medals": -50, "stage": 0, "best_stage": -3, "sound_on": 0,
                "tutorial_seen": 1, "stats": {"balls": "oops", "treasures": -4,
                                               "play_time": float("nan"), "clears": 2.9}}
        h = m.Game(save=False, saved=data, audio=False, rng=random.Random(4))
        self.assertEqual(h.medals, 0)
        self.assertEqual(h.stage, 1)
        self.assertEqual(h.best_stage, 1)
        self.assertFalse(h.sound_on)
        self.assertTrue(h.tutorial_seen)
        self.assertEqual(h.stats["balls"], 0)
        self.assertEqual(h.stats["treasures"], 0)
        self.assertEqual(h.stats["play_time"], 0.0)
        self.assertEqual(h.stats["clears"], 2)

    def test_best_stage_is_at_least_stage(self):
        h = m.Game(save=False, saved={"stage": 9, "best_stage": 2, "medals": 5},
                   audio=False, rng=random.Random(4))
        self.assertEqual(h.stage, 9)
        self.assertEqual(h.best_stage, 9)
        self.assertEqual(h.theme, m.stage_theme(9))

    def test_save_disabled_never_writes(self):
        g = m.Game(save=False, audio=False, rng=random.Random(3))
        self.assertFalse(g.save_game())


# ---------------------------------------------------------------------------
class TitleAndTutorialTests(Base):
    def test_title_starts_tutorial_first_time(self):
        g = self.g
        self.ready_title()
        self.click(TITLE_START)
        self.assertEqual(g.screen, "tutorial")
        self.assertEqual(g.tutorial_return, "play")
        self.assertFalse(g.tutorial_seen)
        self.tick(10)
        self.assertEqual(g.medals, m.START_MEDALS)   # nothing spent yet
        self.click(TUTORIAL_OK)
        self.assertEqual(g.screen, "play")
        self.assertTrue(g.tutorial_seen)

    def test_tutorial_seen_skips_tutorial(self):
        g = self.g
        g.tutorial_seen = True
        self.ready_title()
        self.click(TITLE_START)
        self.assertEqual(g.screen, "play")

    def test_any_click_on_title_starts(self):
        g = self.g
        g.tutorial_seen = True
        self.ready_title()
        self.click((5, 30))
        self.assertEqual(g.screen, "play")

    def test_keyboard_confirm_starts(self):
        g = self.g
        g.tutorial_seen = True
        self.ready_title()
        g.update(DT, Inp(confirm=True))
        self.assertEqual(g.screen, "play")
        g2 = m.Game(save=False, audio=False, rng=random.Random(2))
        self.ready_title(g2)
        g2.update(DT, Inp(confirm=True))
        self.assertEqual(g2.screen, "tutorial")

    def test_title_guard_blocks_immediate_and_rapid_taps(self):
        g = self.g
        g.tutorial_seen = True
        self.assertGreater(g.title_guard, 0.0)
        self.click(TITLE_START)
        self.assertEqual(g.screen, "title")
        for _ in range(12):
            self.click((90, 170))
            self.tick(3)
        self.assertEqual(g.screen, "title")
        self.ready_title()
        self.click(TITLE_START)
        self.assertEqual(g.screen, "play")

    def test_title_guard_after_returning_to_title(self):
        g = self.start_play()
        self.drop(90)
        self.tick(5)
        self.click(HOME)
        self.assertEqual(g.screen, "title")
        self.assertGreater(g.title_guard, 0.0)
        self.click(TITLE_START)
        self.assertEqual(g.screen, "title")
        self.assertEqual(g.balls, [])
        self.ready_title()
        self.click(TITLE_START)
        self.assertEqual(g.screen, "play")

    def test_title_howto_button(self):
        g = self.g
        self.ready_title()
        self.click(TITLE_HOWTO)
        self.assertEqual(g.screen, "tutorial")
        self.assertEqual(g.tutorial_return, "title")
        self.click(TUTORIAL_OK)
        self.assertEqual(g.screen, "title")
        self.assertFalse(g.tutorial_seen)

    def test_title_sound_button_does_not_start(self):
        g = self.g
        was = g.sound_on
        self.ready_title()
        self.click(TITLE_SOUND)
        self.assertEqual(g.screen, "title")
        self.assertEqual(g.sound_on, not was)

    def test_tutorial_cancel_before_play_returns_to_title(self):
        g = self.g
        self.ready_title()
        self.click(TITLE_START)
        self.assertEqual(g.screen, "tutorial")
        g.update(DT, Inp(cancel=True))
        self.assertEqual(g.screen, "title")
        self.assertGreater(g.title_guard, 0.0)
        self.assertFalse(g.tutorial_seen)

    def test_tutorial_ignores_random_taps(self):
        g = self.g
        self.ready_title()
        self.click(TITLE_START)
        self.click((5, 5))
        self.click(FIELD_CLICK)
        self.assertEqual(g.screen, "tutorial")
        self.assertEqual(g.medals, m.START_MEDALS)

    def test_tutorial_confirm_finishes(self):
        g = self.g
        self.ready_title()
        self.click(TITLE_START)
        g.update(DT, Inp(confirm=True))
        self.assertEqual(g.screen, "play")
        self.assertTrue(g.tutorial_seen)


# ---------------------------------------------------------------------------
class PauseTests(Base):
    def test_pause_and_resume_buttons(self):
        g = self.start_play()
        self.click(PAUSE_BTN)
        self.assertEqual(g.screen, "pause")
        t0 = g.t
        self.click(FIELD_CLICK)          # tapping the field does nothing
        self.assertEqual(len(g.balls), 0)
        self.assertEqual(g.t, t0)        # time is frozen while paused
        self.click(PAUSE_RESUME)
        self.assertEqual(g.screen, "play")
        self.assertEqual(g.t, t0)
        self.tick(1)
        self.assertGreater(g.t, t0)

    def test_keyboard_pause_toggle(self):
        g = self.start_play()
        g.update(DT, Inp(cancel=True))
        self.assertEqual(g.screen, "pause")
        g.update(DT, Inp(key_p=True))
        self.assertEqual(g.screen, "play")
        g.update(DT, Inp(key_p=True))
        self.assertEqual(g.screen, "pause")
        g.update(DT, Inp(confirm=True))
        self.assertEqual(g.screen, "play")

    def test_pause_howto_round_trip(self):
        g = self.start_play()
        g.pot = 3
        self.click(PAUSE_BTN)
        self.click(PAUSE_HOWTO)
        self.assertEqual(g.screen, "tutorial")
        self.assertEqual(g.tutorial_return, "pause")
        self.click(TUTORIAL_OK)
        self.assertEqual(g.screen, "pause")
        self.assertEqual(g.pot, 3)
        g.update(DT, Inp(cancel=True))
        self.assertEqual(g.screen, "play")

    def test_pause_sound_toggle(self):
        g = self.start_play()
        self.click(PAUSE_BTN)
        was = g.sound_on
        self.click(PAUSE_SOUND)
        self.assertEqual(g.screen, "pause")
        self.assertEqual(g.sound_on, not was)

    def test_pause_title(self):
        g = self.start_play()
        self.drop(60)
        self.tick(5)
        self.assertTrue(g.balls)
        self.click(PAUSE_BTN)
        self.click(PAUSE_TITLE)
        self.assertEqual(g.screen, "title")
        self.assertEqual(g.balls, [])
        self.assertGreater(g.title_guard, 0.0)

    def test_ball_physics_frozen_while_paused(self):
        g = self.start_play()
        self.drop(60)
        self.tick(15)
        self.click(PAUSE_BTN)
        pos = (g.balls[0].x, g.balls[0].y, g.balls[0].age)
        self.tick(20)
        self.assertEqual((g.balls[0].x, g.balls[0].y, g.balls[0].age), pos)
        self.click(PAUSE_RESUME)
        self.tick(3)
        self.assertNotEqual((g.balls[0].x, g.balls[0].y, g.balls[0].age), pos)


# ---------------------------------------------------------------------------
class DropTests(Base):
    def test_click_field_drops_ball_and_costs_one_medal(self):
        g = self.start_play()
        before = g.medals
        self.drop(60)
        self.assertEqual(len(g.balls), 1)
        self.assertEqual(g.medals, before - m.BALL_COST)
        self.assertEqual(g.stats["balls"], 1)
        self.assertAlmostEqual(g.balls[0].x, 60.0, delta=2.0)
        self.assertGreater(g.balls[0].y, m.BALL_START_Y - 2.0)
        self.assertLess(g.balls[0].y, m.BALL_START_Y + 20.0)
        self.assertEqual(g.balls[0].state, "fly")

    def test_drop_x_is_clamped_to_the_field(self):
        g = self.start_play()
        g.drop_ball(-50)
        self.assertAlmostEqual(g.balls[-1].x, m.FIELD_X + m.BALL_R + 2)
        g.balls.clear()
        g.drop_ball(9999)
        self.assertAlmostEqual(g.balls[-1].x, m.FIELD_RIGHT - m.BALL_R - 2)

    def test_keyboard_spaces_drops_from_launcher(self):
        g = self.start_play()
        g.launcher_x = 77.0
        g.update(DT, Inp(confirm=True))
        self.assertEqual(len(g.balls), 1)
        self.assertAlmostEqual(g.balls[0].x, 77.0, delta=2.0)
        self.assertEqual(g.medals, m.START_MEDALS - 1)

    def test_only_one_ball_at_a_time(self):
        g = self.start_play()
        g.magma = ()                       # deterministic: ball settles in a safe slot
        before = g.medals
        self.drop(60)
        self.assertEqual(len(g.balls), 1)
        # taps / Space while a ball is rolling are ignored (no rapid-fire drops)
        self.click((90, 120))
        self.click((140, 120))
        g.update(DT, Inp(confirm=True))
        self.assertEqual(len(g.balls), 1)
        self.assertEqual(g.medals, before - 1)
        self.assertEqual(g.stats["balls"], 1)
        self.assertGreater(g.deny_flash, 0.0)
        # once the ball has settled, the next one can drop
        self.assertTrue(self.wait_balls_done())
        self.assertEqual(g.balls, [])
        self.drop(100)
        self.assertEqual(len(g.balls), 1)
        self.assertEqual(g.medals, before - 2)
        self.assertEqual(g.stats["balls"], 2)

    def test_no_medals_no_ball(self):
        g = self.start_play()
        g.medals = 0
        self.click(FIELD_CLICK)
        self.assertEqual(g.balls, [])
        self.assertEqual(g.medals, 0)
        self.assertGreater(g.deny_flash, 0.0)

    def test_no_drop_while_clear_animation_or_wrong_screen(self):
        g = self.g
        self.ready_title()
        self.drop(60)                      # title: starts game, no ball
        self.assertEqual(g.screen, "tutorial")
        self.assertEqual(len(g.balls), 0)
        self.click(TUTORIAL_OK)
        g.clear_t = 1.0
        self.click(FIELD_CLICK)
        self.assertEqual(g.balls, [])
        self.assertEqual(g.drop_ball(60), False)

    def test_clicks_on_hud_do_not_drop(self):
        g = self.start_play()
        self.click(SOUND_BTN)
        self.click(PAUSE_BTN)
        self.assertEqual(g.screen, "pause")
        self.assertEqual(g.balls, [])
        self.assertEqual(g.medals, m.START_MEDALS)
        self.click(PAUSE_RESUME)
        self.click(HOME)
        self.assertEqual(g.screen, "title")
        self.assertEqual(g.balls, [])

    def test_home_button_returns_to_title_from_play(self):
        g = self.start_play()
        g.medals = 20
        self.drop(90)
        self.tick(5)
        self.assertTrue(g.balls)
        g.boost_power = True
        self.click(HOME)
        self.assertEqual(g.screen, "title")
        self.assertEqual(g.balls, [])
        self.assertFalse(g.boost_power)
        self.assertFalse(g.boost_guard)
        self.assertGreater(g.title_guard, 0.0)
        self.click(TITLE_START)
        self.assertEqual(g.screen, "title")

    def test_home_button_is_clickable_in_jp_without_dropping(self):
        g = self.start_play()
        g.medals = 99
        g.gen_jp_stage()
        before = g.stats["balls"]
        self.click(HOME)
        self.assertEqual(g.screen, "title")
        self.assertEqual(g.stats["balls"], before)
        self.assertEqual(g.balls, [])

    def test_launcher_auto_scans_and_ignores_pointer(self):
        g = self.start_play()
        g.launcher_x = 90.0
        g.launcher_dir = 1
        step = m.LAUNCH_SPEED * DT
        g.update(DT, Inp(px=40, py=100))
        self.assertAlmostEqual(g.launcher_x, 90.0 + step)
        g.update(DT, Inp(px=150, py=100))
        self.assertAlmostEqual(g.launcher_x, 90.0 + 2 * step)
        self.assertEqual(g.launcher_dir, 1)
        # the pointer position never teleports the bucket
        self.assertNotAlmostEqual(g.launcher_x, 150.0, delta=10.0)

    def test_tap_drops_from_the_bucket_not_the_tap_position(self):
        g = self.start_play()
        g.launcher_x = 48.0
        self.click((150, 120))                     # tap far right of the bucket
        self.assertEqual(len(g.balls), 1)
        self.assertAlmostEqual(g.balls[0].x, 48.0, delta=2.0)
        # keyboard Space also drops from the bucket (once no ball is rolling)
        g.balls.clear()
        g.medals = 30
        g.launcher_x = 132.0
        self.tick(3)
        x_before = g.launcher_x
        g.update(DT, Inp(confirm=True))
        self.assertEqual(len(g.balls), 1)
        self.assertAlmostEqual(g.balls[0].x, x_before, delta=2.0)

    def test_launcher_bounces_at_its_ends(self):
        g = self.start_play()
        lo = m.FIELD_X + m.LAUNCH_MARGIN
        hi = m.FIELD_RIGHT - m.LAUNCH_MARGIN
        g.launcher_x = hi
        g.launcher_dir = 1
        g.update(DT, Inp())
        self.assertEqual(g.launcher_dir, -1)
        self.assertLessEqual(g.launcher_x, hi)
        self.assertAlmostEqual(g.launcher_x, hi, delta=m.LAUNCH_SPEED * DT + 1e-6)
        g.launcher_x = lo
        g.launcher_dir = -1
        g.update(DT, Inp())
        self.assertEqual(g.launcher_dir, 1)
        self.assertGreaterEqual(g.launcher_x, lo)
        # the bucket never leaves its rail range while scanning for a long time
        for _ in range(300):
            self.tick()
            self.assertGreaterEqual(g.launcher_x, lo - 1e-6)
            self.assertLessEqual(g.launcher_x, hi + 1e-6)

# ---------------------------------------------------------------------------

class PhysicsTests(Base):
    def test_ball_always_ends_in_a_slot_within_time_limit(self):
        g = self.start_play()
        for i, x in enumerate((14, 38, 62, 90, 112, 140, 166)):
            g.balls.clear()
            g.medals = 99
            g.clear_t = 0.0                # magma fail ends the round at once
            g.pot = 0
            self.assertTrue(g.drop_ball(x))
            b = g.balls[0]
            frames = 0
            while b.state == "fly" and frames < 400:
                self.tick()
                frames += 1
                self.assertGreaterEqual(b.x, m.FIELD_X + m.BALL_R - 1e-6)
                self.assertLessEqual(b.x, m.FIELD_RIGHT - m.BALL_R + 1e-6)
            self.assertNotEqual(b.state, "fly", "ball %d never reached a slot" % i)
            self.assertGreaterEqual(b.age, 0.3)
            self.assertLessEqual(b.age, m.MAX_BALL_AGE + 0.01)
            self.assertIn(b.slot, range(m.NSLOTS))
            self.assertLessEqual(frames, 400)
        self.assertTrue(self.wait_balls_done())

    def test_edge_drops_bounce_in_and_dig_plenty(self):
        for x0 in (18, 162):               # bucket at its leftmost / rightmost
            g = m.Game(save=False, audio=False, rng=random.Random(7))
            g.tutorial_seen = True
            g.screen = "play"
            g.magma = ()
            g.medals = 50
            self.assertTrue(g.drop_ball(x0))
            xs = []
            for _ in range(900):
                g.update(DT, Inp())
                if not g.balls:
                    break
                xs.append(g.balls[0].x)
            self.assertEqual(g.balls, [])
            self.assertGreater(len(g.dig), 40)      # rolls across, not a straight column
            # bounced back in from the wall instead of sliding down along it
            if x0 == 18:
                self.assertGreater(max(xs), 48)
            else:
                self.assertLess(min(xs), 132)

    def test_ball_digs_and_only_fully_dug_treasures_are_found(self):
        g = self.start_play()
        g.magma = ()                       # no burn in this test
        g.medals = 50
        for i in range(5):
            g.balls.clear()
            g.drop_ball(20 + i * 32)
            self.wait_balls_done()
            self.assertGreater(len(g.dig), 30)
            found = [t for t in g.treasures if t["found"]]
            self.assertEqual(g.found_count, len(found))
            self.assertEqual(g.pot, sum(t["value"] for t in found))
            for t in found:
                self.assertTrue(all(k in g.dig for k in t["cells"]))
                for k in t["cells"]:
                    self.assertNotIn(k, g.treasure_at)
            for t in g.treasures:
                if not t["found"]:
                    self.assertFalse(all(k in g.dig for k in t["cells"]))

    def test_partial_treasure_is_not_awarded(self):
        g = self.start_play()
        tr = next(t for t in g.treasures if t["kind"] == "chest")   # 3x2 = 6 blocks
        self.assertEqual(len(tr["cells"]), 6)
        for k in tr["cells"][:-1]:
            g.dig.add(k)
        self.assertFalse(tr["found"])
        self.assertEqual(g.pot, 0)
        self.assertEqual(g.found_count, 0)
        last = tr["cells"][-1]
        self.assertIs(g.treasure_at[last], tr)
        # open the very last block with the normal digging code
        cx = m.FIELD_X + (last % m.COLS) * m.CELL + m.CELL // 2
        cy = m.DIRT_Y0 + (last // m.COLS) * m.CELL + m.CELL // 2
        g._dig_around(cx, cy)
        self.assertTrue(tr["found"])
        self.assertEqual(g.pot, m.TREASURE_VALUE["chest"])
        self.assertEqual(g.found_count, 1)
        for k in tr["cells"]:
            self.assertNotIn(k, g.treasure_at)
        # digging more around the same spot never pays twice
        g._dig_around(cx, cy)
        self.assertEqual(g.pot, m.TREASURE_VALUE["chest"])
        self.assertEqual(g.found_count, 1)

    def test_every_treasure_kind_needs_all_of_its_blocks(self):
        for kind in ("coin", "gem", "bag", "chest"):
            g = self.start_play()
            g.gen_stage(1)
            tr = next(t for t in g.treasures if t["kind"] == kind)
            g.treasures = [tr]
            g.treasure_at = {k: tr for k in tr["cells"]}
            g.total_count = 1
            cells = tr["cells"]
            g.dig.update(cells[:-1])
            self.assertFalse(tr["found"], kind)
            last = cells[-1]
            px = m.FIELD_X + (last % m.COLS) * m.CELL + m.CELL // 2
            py = m.DIRT_Y0 + (last // m.COLS) * m.CELL + m.CELL // 2
            g._dig_around(px, py)
            self.assertTrue(tr["found"], kind)
            self.assertEqual(g.pot, m.TREASURE_VALUE[kind], kind)
            self.assertEqual(g.found_count, 1, kind)

    def test_find_treasure_updates_pot_once(self):
        g = self.start_play()
        tr = self.find_hidden("chest")
        self.assertEqual(g.pot, 0)
        self.assertTrue(g._find_treasure(tr))
        self.assertTrue(tr["found"])
        self.assertEqual(g.pot, 10)
        self.assertEqual(g.found_count, 1)
        self.assertEqual(g.stats["treasures"], 1)
        for k in tr["cells"]:
            self.assertNotIn(k, g.treasure_at)
        # finding the same treasure twice (or digging its blocks again) is harmless
        self.assertFalse(g._find_treasure(tr))
        g._dig_around(tr["cx"], tr["cy"])
        self.assertEqual(g.pot, 10)
        self.assertEqual(g.found_count, 1)

    def test_digging_only_happens_near_the_ball(self):
        g = self.start_play()
        far_key = 15 * m.COLS + 13
        g._dig_around(m.FIELD_X + 1, m.DIRT_Y0 + 1)   # top-left corner
        self.assertIn(0, g.dig)
        self.assertNotIn(far_key, g.dig)
        self.assertLessEqual(len(g.dig), 9)            # radius 18.5 -> at most 3x3 blocks

    def test_slot_capture_maps_x_to_slot(self):
        g = self.start_play()
        for i in range(m.NSLOTS):
            b = m.Ball(m.SLOT_X0 + i * m.SLOT_W + m.SLOT_W / 2.0, m.SLOT_Y + 1, 0, 200)
            g.balls = [b]
            g._step_ball(b, 0.0)
            self.assertNotEqual(b.state, "fly")
            self.assertEqual(b.slot, i)
# ---------------------------------------------------------------------------

class CollectTests(Base):
    def test_collect_banks_pot_and_ends_the_round(self):
        g = self.start_play()
        g._find_treasure(self.find_hidden("chest"))   # +10
        g._find_treasure(self.find_hidden("gem"))     # +3
        self.assertEqual(g.pot, 13)
        before = g.medals
        self.click(COLLECT)
        self.assertEqual(g.pot, 0)
        self.assertEqual(g.medals, before + 13)
        self.assertEqual(g.stats["collected"], 13)
        self.assertEqual(g.stats["clears"], 0)        # not all treasures were found
        self.assertEqual(g.stats["bonus"], 0)
        self.assertEqual(g.clear_title, "おたからゲット！")
        self.assertEqual(g.clear_sub, "メダル +13")
        self.assertEqual(g.clear_bonus, 0)
        self.assertGreater(g.clear_t, 0.0)
        self.assertEqual(g.jp_gauge, 0)               # banked medals no longer charge JP
        self.assertGreater(g.bank_bump, 0.0)
        self.assertGreater(g.collect_flash, 0.0)
        # during the banner nothing else can be paid out
        self.assertEqual(g.collect(), 0)
        # the layer is not carried over: a brand-new stage begins after the banner
        self.tick(int(m.CLEAR_TIME / DT) + 3)
        self.assertEqual(g.mode, "stage")
        self.assertEqual(g.stage, 2)
        self.assertEqual(g.dig, set())
        self.assertEqual(g.pot, 0)
        self.assertEqual(g.total_count, sum(n for _, n in m.treasure_counts(2)))
        self.assertEqual(g.msg["text"], "ちか 2 に すすんだよ！")

    def test_collect_with_empty_pot_does_nothing(self):
        g = self.start_play()
        before = g.medals
        self.assertEqual(g.collect(), 0)
        self.assertEqual(g.medals, before)
        self.assertEqual(g.stats["collected"], 0)
        self.assertEqual(g.clear_t, 0.0)
        self.assertEqual(g.stage, 1)
        self.assertGreater(g.deny_flash, 0.0)

    def test_collect_all_found_pays_the_stage_bonus(self):
        g = self.start_play()
        for tr in list(g.treasures):
            g._find_treasure(tr)
        all_value = sum(t["value"] for t in g.treasures)
        before = g.medals
        g.collect()
        self.assertEqual(g.medals, before + all_value + m.stage_bonus(1))
        self.assertEqual(g.stats["clears"], 1)
        self.assertEqual(g.stats["bonus"], m.stage_bonus(1))
        self.assertEqual(g.stats["collected"], all_value)
        self.assertEqual(g.clear_title, "ステージクリア！")
        self.assertEqual(g.clear_sub, "ボーナス +6")
        self.assertEqual(g.clear_bonus, m.stage_bonus(1))
        self.assertGreater(g.clear_t, 0.0)
        self.assertGreater(len(g.particles), 20)

    def test_collect_blocked_while_ball_is_in_flight(self):
        g = self.start_play()
        g.magma = ()
        g.medals = 20
        self.assertTrue(g.drop_ball(90))
        g.pot = 7
        self.assertEqual(g.collect(), 0)              # rolling ball: refused
        self.assertEqual(g.pot, 7)
        self.assertEqual(g.stats["collected"], 0)
        self.assertEqual(g.clear_t, 0.0)
        self.assertGreater(g.deny_flash, 0.0)
        self.click(COLLECT)                           # the button does nothing too
        self.assertEqual(g.pot, 7)
        self.assertEqual(g.medals, 19)
        self.assertTrue(g.balls)
        self.assertTrue(self.wait_balls_done())
        self.assertEqual(g.collect(), 7)              # allowed once the ball settled
        self.assertEqual(g.medals, 19 + 7)
        self.assertGreater(g.clear_t, 0.0)

    def test_collect_while_clear_animation_is_ignored(self):
        g = self.start_play()
        g.pot = 4
        g.clear_t = 1.0
        self.assertEqual(g.collect(), 0)
        self.assertEqual(g.pot, 4)

    def test_collect_waits_for_the_ball_then_banks(self):
        g = self.start_play()
        g.medals = 20
        g.magma = ()
        self.assertTrue(g.drop_ball(50))
        self.tick(5)
        self.assertEqual(len(g.balls), 1)
        g._find_treasure(self.find_hidden("coin"))
        amt = g.pot
        self.assertGreater(amt, 0)
        self.assertEqual(g.collect(), 0)              # refused during the roll
        self.assertEqual(g.pot, amt)
        self.assertTrue(self.wait_balls_done())
        amt = g.pot
        self.assertEqual(g.collect(), amt)
        self.assertEqual(g.balls, [])
        self.assertGreater(g.clear_t, 0.0)
        self.assertEqual(g.stats["lost"], 0)
# ---------------------------------------------------------------------------

class MagmaTests(Base):
    def _magma_ball(self, slot=None, pot=5, guard=False):
        g = self.g
        g.pot = pot
        slot = g.magma[0] if slot is None else slot
        b = m.Ball(m.SLOT_X0 + slot * m.SLOT_W + m.SLOT_W / 2.0, m.SLOT_Y, 0, 0)
        b.guard = guard
        g.balls = [b]
        g._capture_ball(b, slot)
        return b

    def test_magma_capture_fails_immediately_without_grace(self):
        g = self.start_play()
        before = g.medals
        b = self._magma_ball(pot=5)
        self.assertEqual(b.state, "done")
        self.assertEqual(g.pot, 0)
        self.assertEqual(g.stats["lost"], 5)
        self.assertEqual(g.stats["collected"], 0)
        self.assertEqual(g.medals, before)
        self.assertEqual(g.balls, [])
        self.assertEqual(g.stats["clears"], 0)
        self.assertEqual(g.stats["bonus"], 0)
        self.assertEqual(g.clear_title, "おしい！")
        self.assertEqual(g.clear_sub, "おたからが とばされた！")
        self.assertEqual(g.clear_bonus, 0)
        self.assertAlmostEqual(g.clear_t, m.CLEAR_TIME)
        self.assertEqual(g.mole_mood, "sad")
        self.assertFalse(hasattr(m, "MAGMA_GRACE"))   # no grace any more
        self.assertEqual(g.collect(), 0)
        self.tick(int(m.CLEAR_TIME / DT) + 3)
        self.assertEqual(g.mode, "stage")
        self.assertEqual(g.stage, 2)
        self.assertEqual(g.best_stage, 2)
        self.assertEqual(g.dig, set())
        self.assertEqual(g.total_count, sum(n for _, n in m.treasure_counts(2)))
        self.assertEqual(g.theme, m.stage_theme(2))
        self.assertEqual(g.medals, before)

    def test_burned_round_does_not_charge_jp_gauge(self):
        g = self.start_play()
        self._magma_ball(pot=6)
        self.assertEqual(g.stats["lost"], 6)
        self.assertEqual(g.jp_gauge, 0)

    def test_magma_with_empty_pot_is_harmless(self):
        g = self.start_play()
        b = self._magma_ball(pot=0)
        self.assertEqual(b.state, "done")
        self.assertEqual(g.balls, [])
        self.assertEqual(g.stats["lost"], 0)
        self.assertEqual(g.clear_t, 0.0)
        self.assertEqual(g.stage, 1)
        self.assertIsNone(g.msg)

    def test_normal_slot_keeps_the_pot_and_removes_ball(self):
        g = self.start_play()
        g.pot = 6
        slot = next(i for i in range(m.NSLOTS) if i not in g.magma)
        b = m.Ball(20, m.SLOT_Y, 0, 0)
        g.balls = [b]
        g._capture_ball(b, slot)
        self.assertEqual(b.state, "normal")
        self.tick(int((m.NORMAL_SINK + 0.1) / DT))
        self.assertEqual(g.pot, 6)
        self.assertEqual(g.balls, [])
        self.assertEqual(g.stats["lost"], 0)
        self.assertEqual(g.clear_t, 0.0)

    def test_no_grace_hint_after_magma(self):
        g = self.start_play()
        self._magma_ball(pot=4)
        self.assertEqual(g._hint(), ("つぎは がんばろう！", m.CREAM))
        self.assertNotIn("いそいで", g._hint()[0])

    def test_all_found_then_burn_ends_without_bonus(self):
        g = self.start_play()
        for tr in list(g.treasures):
            g._find_treasure(tr)
        self.assertGreater(g.pot, 0)
        self.assertEqual(g.found_count, g.total_count)
        self.assertEqual(g.clear_t, 0.0)
        lost_value = g.pot
        self._magma_ball(pot=g.pot)
        self.assertEqual(g.stats["lost"], lost_value)
        self.assertEqual(g.stats["clears"], 0)
        self.assertEqual(g.clear_title, "おしい！")
        self.assertEqual(g.clear_bonus, 0)
        self.tick(int(m.CLEAR_TIME / DT) + 3)
        self.assertEqual(g.stage, 2)


# ---------------------------------------------------------------------------
class StageClearTests(Base):
    def _complete_round(self):
        g = self.g
        for tr in list(g.treasures):
            if not tr["found"]:
                g._find_treasure(tr)
        g.collect()
        return g

    def test_complete_round_awards_bonus_and_starts_banner(self):
        g = self.start_play()
        before = g.medals
        self._complete_round()
        self.assertEqual(g.medals, before + 26 + m.stage_bonus(1))
        self.assertEqual(g.stats["clears"], 1)
        self.assertEqual(g.stats["bonus"], m.stage_bonus(1))
        self.assertEqual(g.stats["collected"], 26)
        self.assertEqual(g.clear_title, "ステージクリア！")
        self.assertEqual(g.clear_sub, "ボーナス +6")
        self.assertEqual(g.clear_bonus, m.stage_bonus(1))
        self.assertEqual(g.clear_t, m.CLEAR_TIME)
        self.assertEqual(g.best_stage, 2)
        self.assertEqual(g.balls, [])
        self.assertEqual(g.jp_gauge, 0)               # gauge is charged by dug blocks only
        self.assertGreater(len(g.particles), 20)
        # the banner then leads to a fresh next layer
        self.tick(int(m.CLEAR_TIME / DT) + 3)
        self.assertEqual(g.mode, "stage")
        self.assertEqual(g.stage, 2)
        self.assertEqual(g.best_stage, 2)
        self.assertEqual(g.pot, 0)
        self.assertEqual(g.dig, set())
        self.assertEqual(g.total_count, sum(n for _, n in m.treasure_counts(2)))
        self.assertEqual(g.msg["text"], "ちか 2 に すすんだよ！")

    def test_banner_blocks_drops_and_collect(self):
        g = self.start_play()
        self._complete_round()
        self.tick(5)
        medals = g.medals
        self.click(FIELD_CLICK)
        self.click(COLLECT)
        self.assertEqual(g.balls, [])
        self.assertEqual(g.medals, medals)
        self.assertEqual(g.stage, 1)
        self.assertGreater(g.clear_t, 0.0)
        self.tick(int(m.CLEAR_TIME / DT) + 3)
        self.assertEqual(g.stage, 2)
        self.assertEqual(g.medals, medals)

    def test_new_round_is_never_carried_over(self):
        g = self.start_play()
        # dig a few blocks and take a partial payout on stage 1
        g._dig_around(90, 80)
        self.assertTrue(g.dig)
        g._find_treasure(self.find_hidden("coin"))
        g.collect()
        self.assertGreater(g.clear_t, 0.0)
        self.tick(int(m.CLEAR_TIME / DT) + 3)
        self.assertEqual(g.stage, 2)
        self.assertEqual(g.dig, set())                 # dug blocks are gone
        self.assertEqual(g.found_count, 0)
        self.assertEqual(g.pot, 0)
        self.assertEqual(g.balls, [])
        self.assertEqual(g.clear_t, 0.0)
        self.assertEqual(g.mode, "stage")
        self.assertEqual(len(g.treasure_at), sum(t["w"] * t["h"] for t in g.treasures))

    def test_partial_payout_is_not_counted_as_clear_and_pays_no_bonus(self):
        g = self.start_play()
        g._find_treasure(self.find_hidden("chest"))   # +10
        g.collect()
        self.assertEqual(g.stats["clears"], 0)
        self.assertEqual(g.stats["bonus"], 0)
        self.assertEqual(g.clear_bonus, 0)
        self.assertEqual(g.clear_title, "おたからゲット！")
        self.assertEqual(g.clear_sub, "メダル +10")

    def test_complete_round_never_pays_twice(self):
        g = self.start_play()
        self._complete_round()
        medals = g.medals
        self.assertEqual(g.collect(), 0)
        self.assertEqual(g.medals, medals)
        self.assertEqual(g.stats["clears"], 1)
        self.tick(int(m.CLEAR_TIME / DT) + 3)
        self.assertEqual(g.medals, medals)

    def test_full_jp_gauge_after_round_starts_jp(self):
        g = self.start_play()
        g.jp_gauge = m.JP_MAX - 1
        g._charge_jp(1)                               # last dug block fills the gauge
        g._find_treasure(self.find_hidden("gem"))
        g.collect()
        self.assertEqual(g.jp_gauge, m.JP_MAX)        # full gauge stays for the JP round
        self.assertEqual(g.clear_title, "おたからゲット！")
        self.tick(int(m.CLEAR_TIME / DT) + 3)
        self.assertEqual(g.mode, "jp")
        self.assertEqual(g.stage, 1)
        self.assertEqual(g.theme, m.JP_THEME)
        self.assertEqual(g.jp_gauge, m.JP_MAX)
# ---------------------------------------------------------------------------
class AllowanceTests(Base):
    def _broke(self):
        g = self.start_play()
        g.medals = 0
        g.pot = 0
        g.balls = []
        return g

    def test_allowance_arrives_after_delay(self):
        g = self._broke()
        self.tick(int(m.ALLOW_DELAY / DT) - 3)
        self.assertEqual(g.medals, 0)
        self.tick(6)
        self.assertEqual(g.medals, m.ALLOWANCE)
        self.assertEqual(g.stats["allowances"], 1)
        self.assertIsNotNone(g.msg)
        self.assertIn("おこづかい", g.msg["text"])

    def test_no_allowance_when_pot_has_money(self):
        g = self._broke()
        g.pot = 3
        self.tick(60)
        self.assertEqual(g.medals, 0)
        self.assertEqual(g.pot, 3)
        self.assertEqual(g.stats["allowances"], 0)

    def test_no_allowance_while_ball_in_flight(self):
        g = self.start_play()
        g.treasures = []
        g.treasure_at = {}
        g.total_count = 0
        g.found_count = 0
        g.medals = 1
        self.drop(60)
        self.assertEqual(g.medals, 0)
        frames_ball_alive = 0
        for _ in range(400):
            self.tick()
            if g.balls:
                frames_ball_alive += 1
                # not granted while the ball is still on the field
                self.assertEqual(g.medals, 0)
            else:
                break
        self.assertGreater(frames_ball_alive, 30)
        self.tick(int(m.ALLOW_DELAY / DT) + 3)
        self.assertEqual(g.medals, m.ALLOWANCE)

    def test_no_allowance_while_paused_or_clearing(self):
        g = self._broke()
        self.click(PAUSE_BTN)
        self.tick(80)
        self.assertEqual(g.medals, 0)
        self.assertEqual(g.stats["allowances"], 0)
        g.screen = "play"
        g.clear_t = 1.0
        self.tick(10)
        self.assertEqual(g.medals, 0)
        self.assertEqual(g.stats["allowances"], 0)
        # once the next layer starts the allowance is allowed to arrive
        self.tick(int(m.CLEAR_TIME / DT) + 6)
        self.assertEqual(g.stage, 2)
        self.tick(int(m.ALLOW_DELAY / DT) + 6)
        self.assertEqual(g.medals, m.ALLOWANCE)

    def test_allowance_can_repeat_after_spending(self):
        g = self._broke()
        self.tick(int(m.ALLOW_DELAY / DT) + 3)
        self.assertEqual(g.medals, m.ALLOWANCE)
        self.assertEqual(g.stats["allowances"], 1)
        self.tick(30)
        self.assertEqual(g.medals, m.ALLOWANCE)   # no second helping yet
        g.medals = 0
        self.tick(int(m.ALLOW_DELAY / DT) + 3)
        self.assertEqual(g.medals, m.ALLOWANCE)
        self.assertEqual(g.stats["allowances"], 2)


# ---------------------------------------------------------------------------

class HintTests(Base):
    def test_hint_texts_for_each_state(self):
        g = self.start_play()
        self.assertEqual(g._hint(), ("たまを おとそう！", m.CREAM))
        g.magma = ()
        self.drop(90)
        self.assertEqual(g._hint(), ("コロコロ ほってるよ", m.CREAM))
        self.wait_balls_done()
        g.pot = 2
        g.found_count = 0
        self.assertEqual(g._hint(), ("おたから ゲット！", m.YELLOW))
        g.found_count = g.total_count
        self.assertEqual(g._hint(), ("とる！で かんりょう", m.YELLOW))
        g.clear_title = "ステージクリア！"
        g.clear_t = 1.0
        self.assertEqual(g._hint(), ("やったね！", m.YELLOW))
        g.clear_title = "おしい！"
        self.assertEqual(g._hint(), ("つぎは がんばろう！", m.CREAM))
        self.assertLessEqual(m.jp_width("つぎは がんばろう！"), 141)
        g.clear_t = 0.0
        g.pot = 0
        g.found_count = 0
        g.medals = 0
        self.assertEqual(g._hint(), ("おこづかい まってね", m.CREAM))

    def test_hint_strings_fit_the_bottom_bar(self):
        samples = ["たまを おとそう！", "コロコロ ほってるよ", "おたから ゲット！",
                   "とる！で かんりょう", "やったね！", "つぎは がんばろう！",
                   "おこづかい まってね", "JP！ たからを ほれ！",
                   "ぜんぶ ほって とる！", "パワーボール！", "まぐまガード！",
                   "パワー＋ガード！"]
        for s in samples:
            self.assertLessEqual(35 + m.jp_width(s), m.HOME_BTN[0] - 2, s)
            self.assertGreater(m.jp_width(s), 0)

    def test_banner_and_jp_texts_fit(self):
        for s in ("JP！ たからを ほれ！", "ぜんぶ ほって とる！",
                  "JPチャレンジ かいほう！"):
            self.assertLessEqual(35 + m.jp_width(s), m.HOME_BTN[0] - 2, s)
        for s in ("ダブルアップ ×2", "ダブルアップ ×4", "ダブルアップ ×8"):
            self.assertLessEqual(35 + m.jp_width(s), m.BOOST_BTN[0] - 2, s)
        for s in ("ブロックを ほると JPゲージ！", "おたからが とばされた！",
                  "また ちょうせんしてね！", "ダブルアップ！ ×2",
                  "ダブルアップ MAX ×8", "ゲット +123 まい"):
            self.assertLessEqual(m.jp_width(s), m.WIDTH - 4, s)
        self.assertEqual(len("だいせいこう！") * m.BIG_ADVANCE, 140)
        self.assertEqual(len("おたからゲット！") * m.BIG_ADVANCE, 160)
        self.assertLessEqual(len("ステージクリア！") * m.BIG_ADVANCE, m.WIDTH - 10)
# ---------------------------------------------------------------------------
class DrawingSmokeTests(Base):
    def assert_drew(self):
        self.assertGreater(len(px._state["draws"]), 10)

    def test_draw_every_screen(self):
        g = self.g
        g.draw()                                  # title
        self.assert_drew()
        g.tutorial_seen = False
        g.start_game()
        g.draw()                                  # tutorial
        g.tutorial_seen = True
        g.screen = "play"
        g.draw()                                  # empty play field
        g.medals = 50
        g.drop_ball(50)
        g.drop_ball(120)
        self.tick(20)
        g._find_treasure(self.find_hidden("chest"))
        g.msg = {"text": "テスト", "col": m.MINT, "t": 1.0}
        g.draw()                                  # busy play field
        b = m.Ball(90, m.SLOT_Y, 0, 0)
        g.balls.append(b)
        g._capture_ball(b, g.magma[0])
        self.tick(2)
        g.draw()                                  # magma warning
        g.pause()
        g.draw()                                  # pause overlay
        g.screen = "play"
        g.clear_t = 1.5
        g.draw()                                  # clear banner
        g.clear_t = 0.0
        self.assert_drew()

    def test_draw_all_themes(self):
        g = self.start_play()
        for stage in (1, 2, 3, 4):
            g.gen_stage(stage)
            for _ in range(3):
                g.medals = 20
                g.drop_ball(90)
                self.tick(12)
            g.draw()
        self.assert_drew()

    def test_draw_jp_field(self):
        g = self.start_play()
        g.gen_jp_stage()
        g.medals = 0
        g.drop_ball(90)
        self.tick(15)
        g.draw()
        self.assert_drew()
        self.assertGreater(len(px._state["draws"]), 50)

    def test_draw_with_sound_button_off(self):
        g = self.g
        g.sound_on = False
        g.draw()
        g.tutorial_seen = True
        g.start_game()
        g.draw()
        self.assert_drew()

    def test_draw_big_text_returns_width_and_tolerates_unknown_glyph(self):
        w = m.draw_big_text(90, 40, "ほるほる", m.YELLOW, outline=m.BLACK,
                            shadow=m.BLACK, align="center")
        self.assertEqual(w, 4 * m.BIG_ADVANCE)
        w2 = m.draw_big_text(0, 0, "A★ほ", m.WHITE, align="right")
        self.assertEqual(w2, 3 * m.BIG_ADVANCE)

    def test_jp_text_alignments(self):
        w = m.jp_text(10, 10, "ほるほる", m.WHITE, shadow=m.BLACK)
        self.assertEqual(w, 40)
        self.assertEqual(m.jp_text(90, 10, "ほるほる", m.WHITE, align="center"), 40)
        self.assertEqual(m.jp_text(170, 10, "ほるほる", m.WHITE, align="right"), 40)
        texts = [d for d in px._state["draws"] if d[0] == "text"]
        self.assertGreaterEqual(len(texts), 4)


# ---------------------------------------------------------------------------
class FontAndAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bdf_path = os.path.join(ROOT, "assets", "horuhoru_j10.bdf")
        text = open(cls.bdf_path, encoding="latin-1").read()
        cls.enc = set(int(x) for x in re.findall(r"ENCODING (\d+)", text))
        cls.tree = ast.parse(open(MAIN_PY, encoding="utf-8").read())

    def _string_literals(self):
        docstrings = set()
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
                first = node.body[0]
                if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                    docstrings.add(id(first.value))
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
                yield node.value

    def test_every_japanese_character_used_is_in_the_font(self):
        used = set()
        for s in self._string_literals():
            used |= {ch for ch in s if ord(ch) >= 127}
        missing = sorted(ch for ch in used if ord(ch) not in self.enc)
        self.assertEqual(missing, [])

    def test_ascii_ui_characters_are_in_the_font(self):
        needed = set("0123456789 +-.:%!?")
        missing = sorted(ch for ch in needed if ord(ch) not in self.enc)
        self.assertEqual(missing, [])

    def test_big_glyphs_cover_all_big_text(self):
        wanted = {
            "ほ": m.BIG_GLYPHS, "る": None, "ト": None, "レ": None, "ジ": None,
            "ャ": None, "ー": None, "ス": None, "タ": None, "わ": None,
            "か": None, "っ": None, "た": None, "！": None, "つ": None,
            "づ": None, "け": None, "テ": None, "ク": None, "リ": None,
            "ア": None, "あ": None, "そ": None, "び": None, "ひ": None,
            "と": None, "や": None, "す": None, "み": None,
            "だ": None, "い": None, "せ": None, "こ": None, "う": None,
            "お": None, "し": None, "り": None, "ま": None,
            "ら": None, "ゲ": None, "ッ": None,
        }
        for ch in wanted:
            self.assertIn(ch, m.BIG_GLYPHS)
            rows = m.BIG_GLYPHS[ch]
            self.assertEqual(len(rows), 11)
            for row in rows:
                self.assertEqual(len(row), 10)
        for s in ("ほるほる", "トレジャー", "スタート", "あそびかた", "わかった！",
                  "つづける", "ひとやすみ", "ステージクリア！", "とる！",
                  "だいせいこう！", "あたり！", "おしい！", "おしまい！",
                  "おたからゲット！", "カプセル", "ブースト"):
            for ch in s:
                self.assertIn(ch, m.BIG_GLYPHS, ch)

    def test_sprite_art_is_rectangular_and_uses_known_colours(self):
        for name, rows in m.SPRITE_ART.items():
            self.assertGreater(len(rows), 0, name)
            w = len(rows[0])
            for row in rows:
                self.assertEqual(len(row), w, name)
                for ch in row:
                    self.assertTrue(ch == "." or ch in m.PALETTE_CHARS, (name, ch))
        self.assertEqual(len(m.MOLE_NORMAL), 24)
        self.assertTrue(all(len(r) == 24 for r in m.MOLE_NORMAL))

    def test_font_file_is_small(self):
        self.assertLess(os.path.getsize(self.bdf_path), 60000)


# ---------------------------------------------------------------------------

class AudioTests(Base):
    def test_audio_setup_and_bgm(self):
        g = m.Game(save=False, audio=True, rng=random.Random(1))
        for num in (m.BGM_LEAD, m.BGM_HARMONY, m.BGM_BASS):
            self.assertEqual(px.sounds[num].text, m.BGM_MML[num])
        for num, text in m.SFX_MML.items():
            self.assertEqual(px.sounds[num].text, text)
        self.assertEqual(px.musics[0].channels,
                         ([m.BGM_LEAD], [m.BGM_HARMONY], [m.BGM_BASS]))
        self.assertTrue(g.bgm_playing)
        self.assertTrue(any(e[:2] == ("playm", 0) for e in px._state["log"]))

    def test_bgm_mml_channels_have_equal_length(self):
        def eighths(text):
            total = 0.0
            for mt in re.finditer(r"(?<![A-Z@])([A-GR][#]?)(\d+)(\.?)", text):
                units = 8.0 / int(mt.group(2))
                if mt.group(3):
                    units *= 1.5
                total += units
            return total
        self.assertEqual(set(m.BGM_MML), {m.BGM_LEAD, m.BGM_HARMONY, m.BGM_BASS})
        lens = [eighths(m.BGM_MML[num]) for num in (m.BGM_LEAD, m.BGM_HARMONY, m.BGM_BASS)]
        self.assertEqual(lens, [128.0, 128.0, 128.0])     # 16 bars of 8 eighths
        for text in list(m.BGM_MML.values()) + list(m.SFX_MML.values()):
            self.assertTrue(text.strip())
            self.assertRegex(text, r"T\d+")
            self.assertRegex(text, r"@\d")

    def test_sfx_priority_and_single_channel(self):
        g = m.Game(save=False, audio=True, rng=random.Random(1))
        px._state["log"].clear()
        px._state["pos"] = None
        g.sfx_prio = 0
        g.sfx(m.SND_BOUNCE_A)                               # plays on channel 3
        self.assertEqual(px._state["log"][-1], ("play", 3, m.SND_BOUNCE_A))
        self.assertEqual(g.sfx_prio, 1)
        # channel busy with a low-priority sound: soft effects are skipped,
        # important ones take over
        px._state["pos"] = (0, 0.01)
        n = len(px._state["log"])
        g.sfx(m.SND_DROP)
        self.assertEqual(len(px._state["log"]), n)          # skipped
        g.sfx(m.SND_GEM)
        self.assertEqual(px._state["log"][-1], ("play", 3, m.SND_GEM))
        self.assertEqual(g.sfx_prio, 3)
        # busy with an important sound: another important one waits its turn
        n = len(px._state["log"])
        g.sfx(m.SND_BAG)
        self.assertEqual(len(px._state["log"]), n)
        # when the channel frees up the priority resets (checked every update)
        px._state["pos"] = None
        g.update(DT, Inp())
        self.assertEqual(g.sfx_prio, 0)
        g.sfx(m.SND_COIN)
        self.assertEqual(px._state["log"][-1], ("play", 3, m.SND_COIN))

    def test_toggle_sound_stops_and_restarts_bgm(self):
        g = m.Game(save=False, audio=True, rng=random.Random(1))
        px._state["log"].clear()
        g.toggle_sound()
        self.assertFalse(g.sound_on)
        self.assertFalse(g.bgm_playing)
        self.assertIn(("stop",), px._state["log"])
        px._state["log"].clear()
        g.toggle_sound()
        self.assertTrue(g.sound_on)
        self.assertTrue(g.bgm_playing)
        self.assertTrue(any(e[0] == "playm" for e in px._state["log"]))

    def test_sfx_silent_when_sound_off(self):
        g = self.start_play()
        g.sound_on = False
        px._state["log"].clear()
        px._state["pos"] = None
        g.sfx_prio = 0
        g.drop_ball(90)
        g._find_treasure(self.find_hidden())
        g.collect()
        self.assertFalse(any(e[0] == "play" for e in px._state["log"]))

    def test_pause_stops_music_and_resume_restarts_it(self):
        g = m.Game(save=False, audio=True, rng=random.Random(1))
        g.tutorial_seen = True
        g.start_game()
        px._state["log"].clear()
        g.pause()
        self.assertFalse(g.bgm_playing)
        self.assertIn(("stop",), px._state["log"])
        px._state["log"].clear()
        g.resume()
        self.assertTrue(g.bgm_playing)
        self.assertTrue(any(e[0] == "playm" for e in px._state["log"]))
# ---------------------------------------------------------------------------

class BotBalanceTests(Base):
    """A simple bot plays real rounds: cash out at a threshold, else drop again."""

    def _play_round(self, seed, threshold=5, max_steps=3000):
        g = m.Game(save=False, audio=False, rng=random.Random(seed))
        g.tutorial_seen = True
        g.screen = "play"
        rng = random.Random(seed * 31 + 7)
        steps = 0
        outcome = None
        while steps < max_steps:
            inp = Inp()
            if g.screen == "play" and g.clear_t <= 0:
                if (g.pot > 0 and not g.balls
                        and (g.pot >= threshold
                             or g.found_count >= g.total_count)):
                    inp = click(*COLLECT)
                elif not g.balls and g.medals > 0:
                    hidden = [t for t in g.treasures if not t["found"]]
                    if hidden:
                        tr = max(hidden, key=lambda t: (
                            sum(1 for k in t["cells"] if k in g.dig) + rng.random()))
                        rem = [k for k in tr["cells"] if k not in g.dig]
                        k = rng.choice(rem) if rem else tr["cells"][0]
                        x = m.FIELD_X + (k % m.COLS + 0.5) * m.CELL + rng.randint(-10, 10)
                        inp = click(max(16, min(164, x)), 120)
            g.update(DT, inp)
            steps += 1
            if g.clear_t > 0 and outcome is None:
                outcome = g.clear_title
            if g.stage >= 2 or g.mode == "jp":
                break
        return g, steps, outcome

    def test_bot_cashes_out_profitably_and_ends_the_stage(self):
        # The bot waits for each ball to settle, then cashes out at pot >= 5.
        # Magma now fails a round at once (no grace), so a bold bot sometimes
        # burns its pot; either way the round ends cleanly and a new stage begins.
        profits = []
        cashed = 0
        burned = 0
        for seed in range(12):
            g, steps, outcome = self._play_round(seed)
            self.assertIn(outcome, ("おたからゲット！", "ステージクリア！", "おしい！"))
            if outcome == "おしい！":
                burned += 1
                self.assertGreater(g.stats["lost"], 0)
                self.assertEqual(g.clear_bonus, 0)
            else:
                cashed += 1
                self.assertEqual(g.stats["lost"], 0)              # cashing out saved the pot
            self.assertGreaterEqual(g.medals, m.START_MEDALS - 3) # at most a few ball fees
            self.assertGreaterEqual(g.jp_gauge, 1)                # digging charged the gauge
            self.assertEqual(g.dig, set())                        # no carry-over
            self.assertEqual(g.balls, [])
            self.assertEqual(g.pot, 0)
            self.assertEqual(g.stage, 2)
            self.assertEqual(g.mode, "stage")
            self.assertEqual(g.screen, "play")
            self.assertEqual(g.total_count, sum(n for _, n in m.treasure_counts(2)))
            profits.append(g.medals - m.START_MEDALS)
        self.assertGreaterEqual(cashed, 4)
        self.assertGreaterEqual(burned, 1)                        # the magma risk is real
        self.assertGreater(sum(profits) / len(profits), 3.5)

    def test_greedy_bot_burns_pot_and_still_gets_a_new_stage(self):
        # A bot that never cashes out until everything is dug burns its pot on
        # magma most of the time; either way the round ends and a new stage begins.
        burns = 0
        for seed in range(12):
            g = m.Game(save=False, audio=False, rng=random.Random(seed))
            g.tutorial_seen = True
            g.screen = "play"
            rng = random.Random(seed * 17 + 3)
            steps = 0
            while steps < 4000 and g.clear_t <= 0:
                inp = Inp()
                if g.pot > 0 and g.found_count >= g.total_count:
                    inp = click(*COLLECT)          # cash out only after a perfect dig
                elif not g.balls and g.medals > 0 and g.found_count < g.total_count:
                    hidden = [t for t in g.treasures if not t["found"]]
                    if hidden:
                        tr = max(hidden, key=lambda t: (
                            sum(1 for k in t["cells"] if k in g.dig) + rng.random()))
                        rem = [k for k in tr["cells"] if k not in g.dig]
                        k = rng.choice(rem) if rem else tr["cells"][0]
                        x = m.FIELD_X + (k % m.COLS + 0.5) * m.CELL + rng.randint(-10, 10)
                        inp = click(max(16, min(164, x)), 120)
                g.update(DT, inp)
                steps += 1
            self.assertGreater(g.clear_t, 0.0)
            self.assertIn(g.clear_title, ("おしい！", "ステージクリア！"))
            if g.clear_title == "おしい！":
                burns += 1
                self.assertGreater(g.stats["lost"], 0)
                self.assertEqual(g.clear_bonus, 0)
            self.assertEqual(g.stage, 1)               # banner still showing
            for _ in range(int(m.CLEAR_TIME / DT) + 3):
                g.update(DT, Inp())
            if g.mode == "jp":                        # a long dig can fill the JP gauge
                self.assertEqual(g.stage, 1)
                self.assertEqual(g.theme, m.JP_THEME)
            else:
                self.assertGreaterEqual(g.stage, 2)    # new stage, no carry-over
                self.assertEqual(g.mode, "stage")
        self.assertGreaterEqual(burns, 1)              # the risk is real

    def test_deep_stage_can_be_generated_and_simulated(self):
        g = m.Game(save=False, audio=False, rng=random.Random(11))
        g.medals = 500
        g.gen_stage(25)
        self.assertEqual(g.theme, 0)
        self.assertEqual(len(g.magma), 2)
        g.tutorial_seen = True
        g.screen = "play"
        rng = random.Random(5)
        for _ in range(40):
            if not g.balls and g.clear_t <= 0:
                hidden = [t for t in g.treasures if not t["found"]]
                if hidden:
                    tr = rng.choice(hidden)
                    k = rng.choice(tr["cells"])
                    g.drop_ball(m.FIELD_X + (k % m.COLS + 0.5) * m.CELL)
            if g.pot > 0 and g.found_count >= g.total_count:
                g.collect()
            g.update(DT, Inp())
        self.assertGreater(len(g.dig), 0)
        self.assertGreaterEqual(g.stats["balls"], 1)
# ---------------------------------------------------------------------------
class BoostTests(Base):
    def test_buy_power_boost_and_consume_on_next_ball(self):
        g = self.start_play()
        g.magma = ()
        g.medals = 20
        self.click(BOOST_OPEN)
        self.assertEqual(g.screen, "boost")
        self.click(BOOST_POWER)
        self.assertEqual(g.medals, 20 - m.BOOST_POWER_COST)
        self.assertTrue(g.boost_power)
        self.assertEqual(g._hint(), ("パワーボール！", m.MINT))
        # cannot arm the same boost twice
        self.click(BOOST_POWER)
        self.assertEqual(g.medals, 20 - m.BOOST_POWER_COST)
        # the field is frozen while the boost shop is open
        self.click((90, 120))
        self.assertEqual(g.balls, [])
        self.assertEqual(g.stats["balls"], 0)
        self.click(BOOST_CLOSE)
        self.assertEqual(g.screen, "play")
        self.assertTrue(g.drop_ball(90))
        self.assertEqual(g.medals, 20 - m.BOOST_POWER_COST - 1)
        self.assertTrue(g.balls[0].power)
        self.assertFalse(g.boost_power)
        self.assertIsNone(g._boost_hint())
        self.assertTrue(self.wait_balls_done())
        self.assertTrue(g.drop_ball(90))
        self.assertFalse(g.balls[0].power)             # only that one ball

    def test_guard_boost_saves_pot_in_magma(self):
        g = self.start_play()
        g.medals = 20
        self.assertTrue(g.buy_boost("guard"))
        self.assertEqual(g.medals, 20 - m.BOOST_GUARD_COST)
        g.pot = 7
        self.assertTrue(g.drop_ball(90))
        b = g.balls[0]
        self.assertTrue(b.guard)
        self.assertFalse(g.boost_guard)
        g._capture_ball(b, g.magma[0])
        self.assertEqual(b.state, "normal")            # safe landing, no grace
        self.assertTrue(self.wait_balls_done())
        self.assertEqual(g.pot, 7)
        self.assertEqual(g.stats["lost"], 0)
        self.assertEqual(g.clear_t, 0.0)
        self.assertEqual(g.balls, [])
        g.magma = ()
        self.assertTrue(g.drop_ball(90))
        self.assertFalse(g.balls[0].guard)

    def test_both_boosts_insufficient_medals_and_hints(self):
        g = self.start_play()
        g.medals = m.BOOST_POWER_COST + m.BOOST_GUARD_COST
        self.click(BOOST_OPEN)
        self.click(BOOST_GUARD)
        self.click(BOOST_POWER)
        self.assertEqual(g.medals, 0)
        self.assertTrue(g.boost_power and g.boost_guard)
        self.assertEqual(g._hint(), ("パワー＋ガード！", m.MINT))
        self.assertFalse(g.buy_boost("guard"))         # already armed
        self.assertEqual(g.medals, 0)
        g.boost_power = g.boost_guard = False
        g.medals = m.BOOST_POWER_COST - 1
        self.assertFalse(g.buy_boost("power"))
        self.assertFalse(g.boost_power)
        self.assertEqual(g.medals, m.BOOST_POWER_COST - 1)
        self.assertGreater(g.deny_flash, 0.0)
        g.medals = 0
        self.assertEqual(g._hint(), ("おこづかい まってね", m.CREAM))

    def test_power_ball_digs_more_than_normal(self):
        def dug(power):
            g = m.Game(save=False, audio=False, rng=random.Random(5))
            g.tutorial_seen = True
            g.screen = "play"
            g.magma = ()
            g.medals = 20
            if power:
                g.boost_power = True
            g.drop_ball(90)
            for _ in range(900):
                g.update(DT, Inp())
                if not g.balls:
                    break
            return len(g.dig)
        normal, power = dug(False), dug(True)
        self.assertGreater(power, normal * 1.25)

    def test_boost_waits_for_its_ball_even_across_a_stage_change(self):
        g = self.start_play()
        g.medals = 20
        self.assertTrue(g.buy_boost("power"))
        g.pot = 3
        g.collect()
        self.tick(int(m.CLEAR_TIME / DT) + 3)
        self.assertEqual(g.stage, 2)
        self.assertTrue(g.boost_power)                 # not wasted by cashing out
        g.magma = ()
        self.assertTrue(g.drop_ball(90))
        self.assertTrue(g.balls[0].power)
        self.assertFalse(g.boost_power)

    def test_boost_panel_opens_and_closes(self):
        g = self.start_play()
        self.click(BOOST_OPEN)
        self.assertEqual(g.screen, "boost")
        g.update(DT, Inp(confirm=True))
        self.assertEqual(g.screen, "play")             # confirm only closes the shop
        self.assertEqual(g.balls, [])
        self.click(BOOST_OPEN)
        g.update(DT, Inp(cancel=True))
        self.assertEqual(g.screen, "play")
        g.clear_t = 1.0
        self.click(BOOST_OPEN)
        self.assertEqual(g.screen, "play")             # banner blocks the shop
        g.clear_t = 0.0
        g.to_title()
        self.assertFalse(g.boost_power or g.boost_guard)

    def test_boost_drawing_smoke(self):
        g = self.start_play()
        g.medals = 20
        self.assertTrue(g.buy_boost("power"))
        self.assertTrue(g.buy_boost("guard"))
        self.click(BOOST_OPEN)
        px._state["draws"].clear()
        g.draw()
        self.assertGreater(len(px._state["draws"]), 40)
        self.click(BOOST_CLOSE)
        g.magma = ()
        g.drop_ball(90)
        self.tick(5)
        px._state["draws"].clear()
        g.draw()
        self.assertGreater(len(px._state["draws"]), 40)

    def test_boost_constants(self):
        self.assertEqual(m.BOOST_POWER_COST, 5)
        self.assertEqual(m.BOOST_GUARD_COST, 3)
        self.assertGreater(m.BOOST_DIG_RADIUS, m.DIG_RADIUS)
        self.assertLess(m.BOOST_BTN[0] + m.BOOST_BTN[2], m.WIDTH)
        for r in (m.BOOST_POWER_BTN, m.BOOST_GUARD_BTN, m.BOOST_CLOSE_BTN):
            self.assertGreaterEqual(r[0], 0)
            self.assertLessEqual(r[0] + r[2], m.WIDTH)
            self.assertLessEqual(r[1] + r[3], m.HEIGHT)

    def test_new_ui_texts_fit_and_boost_icons_exist(self):
        # boost shop: header / subtitle / note inside the 164px panel
        for s in ("つぎの 1だまに つかえる", "メダル 999まい",
                  "ブーストは つぎの 1だまだけ"):
            self.assertLessEqual(m.jp_width(s), 164 - 8, s)
        for s in ("ブースト", "カプセル"):
            self.assertLessEqual(len(s) * m.BIG_ADVANCE, m.WIDTH - 8, s)
        # boost cards: text column right of the 11px icon
        card_text_w = 144 - 30
        for s in ("パワフルボール 5まい", "ほる はんい アップ！",
                  "まぐまガード 3まい", "まぐまでも セーフ！",
                  "パワフルボール", "まぐまガード", "セットずみ！"):
            self.assertLessEqual(m.jp_width(s), card_text_w, s)
        # bottom-bar hints stay inside the hint area (35..176)
        for s in ("パワーボール！", "まぐまガード！", "パワー＋ガード！"):
            self.assertLessEqual(35 + m.jp_width(s), m.HOME_BTN[0] - 2, s)
        for s in ("ダブルアップ ×2", "ダブルアップ ×8"):
            self.assertLessEqual(35 + m.jp_width(s), m.BOOST_BTN[0] - 2, s)
        # capsule screen texts stay inside the screen (and the footer has margin)
        for s in ("1かい 10まい", "あつめた かず", "いまの ぼうし",
                  "カプセルを まわしてね！", "まわす  10まい", "コンプリート！",
                  "メダルが たりないよ", "ぜんぶ あつめたよ！", "まだ もってないよ"):
            self.assertLessEqual(m.jp_width(s), 176, s)
        self.assertLessEqual(m.jp_width("ぼうしを あつめて きせかえ！"), 172)
        for name, text in m.HATS:
            self.assertLessEqual(m.jp_width(text), 90, text)
            if name != "none":
                self.assertLessEqual(m.jp_width(text + " ゲット！"), 176, text)
                self.assertLessEqual(m.jp_width(text + " に したよ"), 176, text)
        # boost icons are 11x11 sprites that fit in the bottom-bar button
        for icon in ("ic_boost", "ic_power", "ic_guard", "ic_home"):
            self.assertIn(icon, m.SPRITE_ART)
            rows = m.SPRITE_ART[icon]
            self.assertEqual((len(rows[0]), len(rows)), (11, 11), icon)
        self.assertGreaterEqual(m.BOOST_BTN[2], 11)
        self.assertGreaterEqual(m.BOOST_BTN[3], 11 + 2)
        self.assertGreaterEqual(m.BOOST_BTN[2], 11 * 2 + 6)   # both icons fit


class CapsuleTests(Base):
    def test_title_capsule_button_opens_and_back_returns(self):
        g = self.g
        self.assertEqual(g.screen, "title")
        self.ready_title()
        self.click(TITLE_CAPSULE)
        self.assertEqual(g.screen, "capsule")
        self.assertEqual(g.stage, 1)                   # did not start the game
        self.assertEqual(g.medals, m.START_MEDALS)
        self.click(CAPSULE_BACK)
        self.assertEqual(g.screen, "title")
        self.assertGreater(g.title_guard, 0.0)         # guard re-arms on return
        self.ready_title()
        self.click(TITLE_CAPSULE)
        g.update(DT, Inp(cancel=True))
        self.assertEqual(g.screen, "title")

    def test_draw_capsule_costs_medals_and_gives_new_hat(self):
        g = self.g
        g.medals = 25
        g.open_capsule()
        self.click(CAPSULE_DRAW)
        prize = g.hat
        self.assertIn(prize, range(1, len(m.HATS)))
        self.assertEqual(g.medals, 15)
        self.assertEqual(g.hats, {prize})
        self.assertEqual(g.capsule_msg["text"], m.HATS[prize][1] + " ゲット！")
        p2 = g.draw_capsule()
        self.assertNotEqual(prize, p2)
        self.assertEqual(g.medals, 5)
        self.assertIsNone(g.draw_capsule())
        self.assertEqual(g.medals, 5)
        self.assertIn("たりない", g.capsule_msg["text"])
        self.assertEqual(len(g.hats), 2)

    def test_collect_all_hats_then_complete_no_charge(self):
        g = self.g
        g.medals = m.CAPSULE_COST * (len(m.HATS) - 1) + 5
        g.open_capsule()
        got = [g.draw_capsule() for _ in range(len(m.HATS) - 1)]
        self.assertEqual(sorted(got), list(range(1, len(m.HATS))))
        self.assertEqual(g.hats, set(range(1, len(m.HATS))))
        self.assertEqual(g.medals, 5)
        self.assertIsNone(g.draw_capsule())
        self.assertEqual(g.medals, 5)                  # complete: never charges
        self.assertIn("ぜんぶ", g.capsule_msg["text"])
        self.assertEqual(g.capsule_left(), [])

    def test_equip_owned_hat_and_toggle_off(self):
        g = self.g
        g.medals = 100
        g.open_capsule()
        h1 = g.draw_capsule()
        h2 = g.draw_capsule()
        self.assertEqual(g.hat, h2)
        self.click(CAPSULE_TILES[h1 - 1])
        self.assertEqual(g.hat, h1)
        self.click(CAPSULE_TILES[h1 - 1])              # tap again -> take it off
        self.assertEqual(g.hat, 0)
        unowned = next(i for i in range(1, len(m.HATS)) if i not in g.hats)
        self.click(CAPSULE_TILES[unowned - 1])
        self.assertEqual(g.hat, 0)
        self.assertIn("もってない", g.capsule_msg["text"])
        self.click(CAPSULE_TILES[h2 - 1])
        self.assertEqual(g.hat, h2)

    def test_hats_and_equipped_hat_save_roundtrip(self):
        g = self.g
        g.hats = {1, 3, 5}
        g.hat = 3
        g.medals = 42
        data = g.save_data()
        self.assertEqual(data["hats"], [1, 3, 5])
        self.assertEqual(data["hat"], 3)
        h = m.Game(save=False, saved=data, audio=False, rng=random.Random(2))
        self.assertEqual(h.hats, {1, 3, 5})
        self.assertEqual(h.hat, 3)
        self.assertEqual(h.medals, 42)

    def test_old_and_bad_saves_sanitise_hats(self):
        old = {"v": 1, "medals": 55, "stage": 2}
        g = m.Game(save=False, saved=old, audio=False, rng=random.Random(1))
        self.assertEqual(g.hats, set())
        self.assertEqual(g.hat, 0)
        g = m.Game(save=False, saved={"hats": [1, 1, 99, -2, "x", 3], "hat": 5},
                   audio=False, rng=random.Random(1))
        self.assertEqual(g.hats, {1, 3})
        self.assertEqual(g.hat, 0)                     # 5 is not owned -> no hat
        g = m.Game(save=False, saved={"hats": [2], "hat": 2},
                   audio=False, rng=random.Random(1))
        self.assertEqual(g.hat, 2)
        g = m.Game(save=False, saved={"hats": "bad", "hat": "x"},
                   audio=False, rng=random.Random(1))
        self.assertEqual(g.hats, set())
        self.assertEqual(g.hat, 0)

    def test_capsule_drawing_smoke_with_and_without_hats(self):
        g = self.g
        g.open_capsule()
        px._state["draws"].clear()
        g.draw()
        self.assertGreater(len(px._state["draws"]), 60)
        g.medals = 100
        for _ in range(2):
            g.draw_capsule()
        px._state["draws"].clear()
        g.draw()
        self.assertGreater(len(px._state["draws"]), 60)
        # the equipped hat shows on the title, play and pause screens
        g.close_capsule()
        g.draw()
        g.tutorial_seen = True
        g.start_game()
        g.magma = ()
        g.drop_ball(90)
        self.tick(5)
        g.draw()
        g.pause()
        g.draw()

    def test_capsule_tiles_are_inside_the_screen(self):
        self.assertEqual(len(m.HATS), 7)               # none + 6 hats
        rects = [m.capsule_tile_rect(i) for i in range(len(m.HATS) - 1)]
        for r in rects:
            self.assertGreaterEqual(r[0], 0)
            self.assertLessEqual(r[0] + r[2], m.WIDTH)
            self.assertLessEqual(r[1] + r[3], m.HEIGHT)
        # no overlaps
        for i, a in enumerate(rects):
            for b in rects[i + 1:]:
                self.assertFalse(a[0] < b[0] + b[2] and b[0] < a[0] + a[2]
                                 and a[1] < b[1] + b[3] and b[1] < a[1] + a[3])


def clear_layer(g):
    """Dig up every treasure of the current layer (does not bank the pot)."""
    for tr in list(g.treasures):
        if not tr["found"]:
            g._find_treasure(tr)


def finish_layer(g):
    """Play a full round: dig up every treasure, then press 「とる！」."""
    clear_layer(g)
    if g.pot > 0:
        g.collect()


class JPGaugeTests(Base):
    def test_digging_blocks_fills_jp_gauge(self):
        g = self.start_play()
        self.assertEqual(g.jp_gauge, 0)
        self.assertFalse(g.jp_ready())
        g._dig_around(m.FIELD_X + 5 * m.CELL + 6, m.DIRT_Y0 + 5 * m.CELL + 6)
        dug = len(g.dig)
        self.assertGreater(dug, 0)
        self.assertEqual(g.jp_gauge, dug)             # 1 dug block = 1 gauge point
        self.assertGreater(g.jp_bump, 0.0)
        self.assertLess(g.jp_gauge, m.JP_MAX)
        self.assertFalse(g.jp_ready())
        # banked medals do not change the gauge any more
        g._find_treasure(self.find_hidden("chest"))
        g.collect()
        self.assertEqual(g.jp_gauge, dug)

    def test_gauge_caps_and_reports_ready(self):
        g = self.start_play()
        g.jp_gauge = m.JP_MAX - 4
        g._charge_jp(10)
        self.assertEqual(g.jp_gauge, m.JP_MAX)
        self.assertTrue(g.jp_ready())
        self.assertIsNotNone(g.msg)
        self.assertIn("JPチャレンジ", g.msg["text"])
        # more digging never goes over the cap
        g._charge_jp(10)
        self.assertEqual(g.jp_gauge, m.JP_MAX)
        g._dig_around(90, 100)
        self.assertEqual(g.jp_gauge, m.JP_MAX)

    def test_ready_message_appears_when_last_block_is_dug(self):
        g = self.start_play()
        g.jp_gauge = m.JP_MAX - 1
        self.assertIsNone(g.msg)
        g._charge_jp(1)
        self.assertEqual(g.jp_gauge, m.JP_MAX)
        self.assertIn("JPチャレンジ かいほう！", g.msg["text"])

    def test_lost_pot_does_not_charge_gauge(self):
        g = self.start_play()
        g.pot = 9
        g.jp_gauge = 0
        b = m.Ball(90, m.SLOT_Y, 0, 0)
        g.balls = [b]
        g._capture_ball(b, g.magma[0])
        self.assertEqual(g.stats["lost"], 9)
        self.assertEqual(g.jp_gauge, 0)

    def test_gauge_not_charged_in_jp_mode(self):
        g = self.start_play()
        g.gen_jp_stage()
        g._dig_around(90, 100)
        self.assertGreater(len(g.dig), 0)
        self.assertEqual(g.jp_gauge, 0)
        g._charge_jp(5)
        self.assertEqual(g.jp_gauge, 0)

    def test_jp_gauge_save_roundtrip_and_clamp(self):
        g = m.Game(save=False, audio=False, rng=random.Random(1))
        g.jp_gauge = 20
        data = g.save_data()
        self.assertEqual(data["jp_gauge"], 20)
        h = m.Game(save=False, saved=data, audio=False, rng=random.Random(2))
        self.assertEqual(h.jp_gauge, 20)
        for bad, want in ((-5, 0), (999, 999), (99999, m.JP_MAX), ("x", 0), (None, 0)):
            hh = m.Game(save=False, saved={"jp_gauge": bad, "medals": 10},
                        audio=False, rng=random.Random(2))
            self.assertEqual(hh.jp_gauge, want)

    def test_ready_gauge_carries_over_until_next_round_end(self):
        g = self.start_play()
        g.jp_gauge = m.JP_MAX
        self.assertTrue(g.jp_ready())
        self.tick(30)
        self.assertEqual(g.mode, "stage")       # does not interrupt the current layer
        self.assertEqual(g.jp_gauge, m.JP_MAX)

    def test_old_save_without_gauge_loads(self):
        old = {"v": 1, "medals": 55, "stage": 2, "best_stage": 2,
               "sound_on": True, "tutorial_seen": True, "stats": {"balls": 4}}
        g = m.Game(save=False, saved=old, audio=False, rng=random.Random(1))
        self.assertEqual(g.jp_gauge, 0)
        self.assertEqual(g.stats["jp_clears"], 0)
        self.assertNotIn("mini_clears", g.stats)     # retired stat is dropped
        self.assertEqual(g.stats["balls"], 4)


class JPChallengeTests(Base):
    def _enter_jp(self, stage=1, gauge=None):
        """Finish a normal round with a full gauge and run into the JP layer."""
        g = self.start_play()
        g.stage = stage
        g.gen_stage(stage)
        g.jp_gauge = m.JP_MAX if gauge is None else gauge
        finish_layer(g)
        self.assertGreater(g.clear_t, 0.0)
        self.tick(int(m.CLEAR_TIME / DT) + 3)
        return g

    def test_jp_triggers_after_round_when_gauge_is_full(self):
        g = self._enter_jp(stage=1)
        self.assertEqual(g.mode, "jp")
        self.assertEqual(g.screen, "play")
        self.assertEqual(g.theme, m.JP_THEME)
        self.assertEqual(g.stage, 1)                       # stage waits until JP is done
        self.assertEqual(g.magma, ())
        self.assertEqual(g.dig, set())
        self.assertEqual(g.pot, 0)
        self.assertEqual(g.balls, [])
        self.assertEqual(g.total_count, sum(n for _, n in m.JP_TREASURE_COUNTS))
        self.assertEqual(sum(t["value"] for t in g.treasures), 76)
        self.assertEqual(g.jp_gauge, m.JP_MAX)             # stays full until JP is done
        self.assertFalse(g.jp_ready())                     # never re-triggers itself
        self.assertEqual(g.msg["text"], "JPチャレンジ！")
        for t in g.treasures:
            self.assertGreaterEqual(t["c"], m.JP_COLS[0])
            self.assertLessEqual(t["c"] + t["w"] - 1, m.JP_COLS[1])
            self.assertGreaterEqual(t["r"], m.JP_ROWS[0])
            self.assertLessEqual(t["r"] + t["h"] - 1, m.JP_ROWS[1])

    def test_jp_treasure_kinds_and_blocks(self):
        g = self._enter_jp(stage=1)
        kinds = sorted(t["kind"] for t in g.treasures)
        want = []
        for k, n in m.JP_TREASURE_COUNTS:
            want += [k] * n
        self.assertEqual(kinds, sorted(want))
        self.assertEqual(len(g.treasures), 16)
        self.assertEqual(len(g.treasure_at), 64)
        self.assertEqual(len(set(k for t in g.treasures for k in t["cells"])), 64)

    def test_jp_balls_are_free_one_at_a_time_with_zero_medals(self):
        g = self._enter_jp(stage=1)
        g.medals = 0
        self.assertEqual(g.ball_cost(), 0)
        self.assertTrue(g.drop_ball(90))
        self.assertEqual(g.medals, 0)
        self.assertEqual(len(g.balls), 1)
        # one ball at a time, even though JP balls are free
        self.assertFalse(g.drop_ball(40))
        self.assertFalse(g.drop_ball(140))
        self.assertEqual(len(g.balls), 1)
        self.assertEqual(g.stats["allowances"], 0)
        self.assertTrue(self.wait_balls_done())
        self.assertEqual(g.balls, [])
        self.assertTrue(g.drop_ball(140))                  # next ball after it settled
        self.assertEqual(len(g.balls), 1)

    def test_jp_no_allowance_and_safe_landing_makes_magma(self):
        g = self._enter_jp(stage=1)
        g.medals = 0
        self.tick(int(m.ALLOW_DELAY / DT) + 10)
        self.assertEqual(g.medals, 0)
        self.assertEqual(g.stats["allowances"], 0)
        self.assertEqual(g.magma, ())                  # JP starts with no magma
        self.assertEqual(g.jp_mult, 1)
        slot = 2
        b = m.Ball(m.SLOT_X0 + slot * m.SLOT_W + m.SLOT_W / 2.0, m.SLOT_Y, 0, 0)
        g.balls = [b]
        g._capture_ball(b, slot)
        self.assertEqual(b.state, "normal")            # landed safely
        self.assertEqual(g.magma, (slot,))             # ...and the slot is now magma
        self.assertEqual(g.jp_mult, 2)
        self.assertEqual(g.stats["lost"], 0)
        self.assertEqual(g.medals, 0)
        self.assertEqual(g.msg["text"], "ダブルアップ！ ×2")

    def test_jp_needs_collect_to_finish(self):
        g = self._enter_jp(stage=1)
        clear_layer(g)
        self.assertEqual(g.pot, 76)
        self.assertEqual(g.clear_t, 0.0)                   # finding everything is not enough
        self.assertEqual(g.stats["jp_clears"], 0)
        g.collect()
        self.assertGreater(g.clear_t, 0.0)
        self.assertEqual(g.stats["jp_clears"], 1)

    def test_jp_complete_pays_jp_bonus_and_resets_gauge(self):
        g = self._enter_jp(stage=1)
        before = g.medals
        clears_before = g.stats["clears"]
        finish_layer(g)
        self.assertEqual(g.medals, before + 76 + m.JP_BONUS)
        self.assertEqual(g.stats["jp_clears"], 1)
        self.assertEqual(g.stats["clears"], clears_before)  # JP is not a normal clear
        self.assertEqual(g.clear_bonus, m.JP_BONUS)
        self.assertEqual(g.clear_title, "だいせいこう！")
        self.assertEqual(g.clear_sub, "JPボーナス +30")
        self.assertEqual(g.jp_gauge, 0)
        self.assertGreater(g.clear_t, 0.0)
        self.assertEqual(g.best_stage, 2)
        saved = g.save_data()
        self.assertEqual(saved["jp_gauge"], 0)
        self.assertEqual(saved["stats"]["jp_clears"], 1)

    def test_jp_partial_collect_ends_bonus_without_jp_bonus(self):
        g = self._enter_jp(stage=1)
        before = g.medals
        g._find_treasure(g.treasures[0])
        amt = g.pot
        self.assertLess(amt, 76)
        g.collect()
        self.assertEqual(g.medals, before + amt)
        self.assertEqual(g.stats["jp_clears"], 0)
        self.assertEqual(g.clear_bonus, 0)
        self.assertEqual(g.clear_title, "おたからゲット！")
        self.assertEqual(g.clear_sub, "メダル +%d" % amt)
        self.assertEqual(g.jp_gauge, 0)                    # the gauge is spent either way
        self.assertGreater(g.clear_t, 0.0)
        self.tick(int(m.CLEAR_TIME / DT) + 3)
        self.assertEqual(g.mode, "stage")
        self.assertEqual(g.stage, 2)
        self.assertEqual(g.screen, "play")

    def test_after_jp_banner_next_normal_stage_starts(self):
        g = self._enter_jp(stage=1)
        finish_layer(g)
        self.tick(int(m.CLEAR_TIME / DT) + 3)
        self.assertEqual(g.mode, "stage")
        self.assertEqual(g.stage, 2)
        self.assertEqual(g.best_stage, 2)
        self.assertEqual(g.jp_gauge, 0)
        self.assertEqual(g.theme, m.stage_theme(2))
        self.assertEqual(g.total_count, sum(n for _, n in m.treasure_counts(2)))
        self.assertEqual(len(g.magma), m.magma_count(2))
        self.assertEqual(g.msg["text"], "ちか 2 に すすんだよ！")
        self.assertEqual(g.screen, "play")

    def test_jp_hints(self):
        g = self._enter_jp(stage=1)
        self.assertEqual(g._hint(), ("JP！ たからを ほれ！", m.YELLOW))
        self.assertLessEqual(35 + m.jp_width(g._hint()[0]), m.HOME_BTN[0] - 2)
        g.drop_ball(90)
        self.assertEqual(g._hint(), ("コロコロ ほってるよ", m.CREAM))
        g.balls = []
        g._find_treasure(g.treasures[0])
        self.assertEqual(g._hint(), ("ぜんぶ ほって とる！", m.YELLOW))
        self.assertLessEqual(35 + m.jp_width(g._hint()[0]), m.HOME_BTN[0] - 2)
        for tr in list(g.treasures):
            if not tr["found"]:
                g._find_treasure(tr)
        self.assertEqual(g._hint(), ("とる！で かんりょう", m.YELLOW))

    def _safe_land(self, g, slot, guard=False):
        b = m.Ball(m.SLOT_X0 + slot * m.SLOT_W + m.SLOT_W / 2.0, m.SLOT_Y, 0, 0)
        b.guard = guard
        g.balls = [b]
        g._capture_ball(b, slot)
        return b

    def test_jp_pot_doubles_after_each_safe_landing(self):
        g = self._enter_jp(stage=1)
        coin = next(t for t in g.treasures if t["kind"] == "coin")
        gem = next(t for t in g.treasures if t["kind"] == "gem")
        chest = next(t for t in g.treasures if t["kind"] == "chest")
        self.assertEqual(g.jp_mult, 1)
        g._find_treasure(coin)                         # +1
        self.assertEqual(g.pot, 1)
        self._safe_land(g, 0)                          # x2
        self.assertEqual(g.jp_mult, 2)
        self.assertEqual(g.pot, 2)
        self.assertEqual(g.magma, (0,))
        self.assertEqual(g.msg["text"], "ダブルアップ！ ×2")
        g._find_treasure(gem)                          # +3
        self.assertEqual(g.pot, 5)
        self._safe_land(g, 1)                          # x4
        self.assertEqual(g.jp_mult, 4)
        self.assertEqual(g.pot, 10)
        self.assertEqual(g.magma, (0, 1))
        g._find_treasure(chest)                        # +10
        self.assertEqual(g.pot, 20)
        self._safe_land(g, 2)                          # x8 (cap)
        self.assertEqual(g.jp_mult, 8)
        self.assertEqual(g.pot, 40)
        self._safe_land(g, 3)                          # already max: pot stays
        self.assertEqual(g.jp_mult, m.JP_MULT_MAX)
        self.assertEqual(g.jp_mult, 8)
        self.assertEqual(g.pot, 40)
        self.assertEqual(g.msg["text"], "ダブルアップ MAX ×8")

    def test_jp_magma_ends_double_up_immediately_and_spends_gauge(self):
        g = self._enter_jp(stage=1)
        chest = next(t for t in g.treasures if t["kind"] == "chest")
        g._find_treasure(chest)                        # +10
        self.assertEqual(g.pot, 10)
        self._safe_land(g, 0)                          # slot 0 becomes magma, pot x2
        self.assertEqual(g.pot, 20)
        before = g.medals
        b = m.Ball(m.SLOT_X0 + 0 * m.SLOT_W + m.SLOT_W / 2.0, m.SLOT_Y, 0, 0)
        g.balls = [b]
        g._capture_ball(b, 0)                          # into magma: instant fail
        self.assertEqual(b.state, "done")
        self.assertEqual(g.pot, 0)
        self.assertEqual(g.stats["lost"], 20)
        self.assertEqual(g.medals, before)
        self.assertEqual(g.clear_title, "おしい！")
        self.assertEqual(g.clear_sub, "おたからが とばされた！")
        self.assertGreater(g.clear_t, 0.0)
        self.assertEqual(g.jp_gauge, 0)
        self.assertEqual(g.stats["jp_clears"], 0)
        self.tick(int(m.CLEAR_TIME / DT) + 3)
        self.assertEqual(g.mode, "stage")
        self.assertEqual(g.stage, 2)
        self.assertEqual(g.jp_gauge, 0)

    def test_jp_magma_with_empty_pot_also_ends_jp(self):
        g = self._enter_jp(stage=1)
        self._safe_land(g, 0)
        self.assertEqual(g.pot, 0)
        b = m.Ball(m.SLOT_X0 + m.SLOT_W / 2.0, m.SLOT_Y, 0, 0)
        g.balls = [b]
        g._capture_ball(b, 0)
        self.assertEqual(g.clear_title, "おしい！")
        self.assertEqual(g.clear_sub, "また ちょうせんしてね！")
        self.assertEqual(g.stats["lost"], 0)
        self.assertEqual(g.jp_gauge, 0)
        self.tick(int(m.CLEAR_TIME / DT) + 3)
        self.assertEqual(g.mode, "stage")
        self.assertEqual(g.stage, 2)

    def test_jp_guard_ball_survives_magma_and_still_doubles(self):
        g = self._enter_jp(stage=1)
        self._safe_land(g, 0)                          # x2, slot 0 magma (pot 0)
        g.pot = 15
        b = self._safe_land(g, 0, guard=True)          # guard: safe in magma
        self.assertEqual(b.state, "normal")
        self.assertEqual(g.pot, 30)                    # doubled, not lost
        self.assertEqual(g.stats["lost"], 0)
        self.assertEqual(g.jp_mult, 4)
        self.assertEqual(g.clear_t, 0.0)
        self.assertEqual(g.jp_gauge, m.JP_MAX)

    def test_jp_double_up_hud_and_drawing_smoke(self):
        g = self._enter_jp(stage=1)
        self._safe_land(g, 0)
        self._safe_land(g, 1)
        self.assertEqual(g.jp_mult, 4)
        self.assertEqual(len(g.magma), 2)
        px._state["draws"].clear()
        g.draw()
        self.assertGreater(len(px._state["draws"]), 50)
        texts = [d for d in px._state["draws"] if d[0] == "text"]
        self.assertGreater(len(texts), 3)

    def test_jp_is_not_saved_midway_but_gauge_is_kept(self):
        g = self._enter_jp(stage=1)
        data = g.save_data()
        self.assertEqual(data["stage"], 1)
        self.assertEqual(data["jp_gauge"], m.JP_MAX)
        h = m.Game(save=False, saved=data, audio=False, rng=random.Random(5))
        self.assertEqual(h.mode, "stage")
        self.assertTrue(h.jp_ready())

    def test_third_layer_round_ends_straight_into_jp_without_minigame(self):
        g = self.start_play()
        g.stage = 3
        g.gen_stage(3)
        g.jp_gauge = m.JP_MAX
        finish_layer(g)
        self.assertGreater(g.clear_t, 0.0)
        self.tick(int(m.CLEAR_TIME / DT) + 3)
        self.assertEqual(g.screen, "play")
        self.assertEqual(g.mode, "jp")
        self.assertEqual(g.stage, 3)
        self.assertEqual(g.theme, m.JP_THEME)
        self.assertEqual(g.screen, "play")
        finish_layer(g)
        self.assertGreater(g.clear_t, 0.0)
        self.tick(int(m.CLEAR_TIME / DT) + 3)
        self.assertEqual(g.mode, "stage")
        self.assertEqual(g.stage, 4)
        self.assertEqual(g.screen, "play")
        self.assertEqual(g.stats["jp_clears"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
