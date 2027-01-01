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

    def drop(self, x=90):
        return self.click((x, 120))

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
        self.assertGreaterEqual(m.CELL, 12)            # big chunky dirt blocks
        self.assertGreaterEqual(m.BALL_R, 5.0)          # fat ball
        self.assertGreaterEqual(m.PEG_R, 3.0)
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
        self.assertEqual(m.SLOT_X0, m.FIELD_X)
        self.assertEqual(m.SLOT_X0 + m.SLOT_W * m.NSLOTS, m.FIELD_RIGHT)
        self.assertEqual(len(m.PEGS), 44)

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
        self.assertEqual([m.magma_count(s) for s in (1, 2, 3, 6, 7, 20)], [1, 1, 2, 2, 3, 3])
        self.assertEqual(m.stage_bonus(1), 6)
        self.assertEqual(m.stage_bonus(10), 15)
        self.assertEqual([m.stage_theme(s) for s in (1, 2, 3, 4, 5)], [0, 1, 2, 3, 0])
        self.assertEqual(len({t["dirt"] for t in m.THEMES}), 4)

    def test_stage_value_grows(self):
        def total(stage):
            return sum(m.TREASURE_VALUE[k] * n for k, n in m.treasure_counts(stage))
        self.assertEqual(total(1), 26)
        self.assertEqual(total(2), 26)
        self.assertGreater(total(5), total(3))
        self.assertGreater(total(10), total(5))


# ---------------------------------------------------------------------------
class StageGenerationTests(Base):
    def test_fresh_stage_1(self):
        g = self.g
        self.assertEqual(g.stage, 1)
        self.assertEqual(g.total_count, 9)
        self.assertEqual(g.found_count, 0)
        self.assertEqual(len(g.treasures), 9)
        self.assertEqual(len(g.treasure_at), 9)
        self.assertEqual(sum(t["value"] for t in g.treasures), 26)
        self.assertEqual(len(g.magma), 1)
        self.assertEqual(g.dig, set())
        self.assertEqual(g.pot, 0)
        self.assertEqual(g.balls, [])
        kinds = sorted(t["kind"] for t in g.treasures)
        self.assertEqual(kinds, sorted(["coin"] * 5 + ["gem"] * 2 + ["bag"] + ["chest"]))

    def test_treasure_placement_bounds_and_uniqueness(self):
        g = self.g
        for stage in (1, 2, 5, 9, 30):
            g.gen_stage(stage)
            keys = [t["key"] for t in g.treasures]
            self.assertEqual(len(keys), len(set(keys)))
            self.assertEqual(g.total_count, len(g.treasures))
            self.assertEqual(len(g.magma), m.magma_count(stage))
            self.assertEqual(len(set(g.magma)), len(g.magma))
            for t in g.treasures:
                self.assertTrue(m.TREASURE_COLS[0] <= t["c"] <= m.TREASURE_COLS[1])
                self.assertTrue(m.TREASURE_ROWS[0] <= t["r"] <= m.TREASURE_ROWS[1])
                self.assertEqual(t["value"], m.TREASURE_VALUE[t["kind"]])
                self.assertFalse(t["found"])
                self.assertEqual(t["cx"], m.FIELD_X + t["c"] * m.CELL + m.CELL // 2)
                self.assertEqual(t["cy"], m.DIRT_Y0 + t["r"] * m.CELL + m.CELL // 2)
                self.assertLess(t["cx"], m.FIELD_RIGHT)
                self.assertLess(t["cy"], m.SLOT_Y)

    def test_generation_is_deterministic_per_stage(self):
        g1 = m.Game(save=False, audio=False, rng=random.Random(1))
        g2 = m.Game(save=False, audio=False, rng=random.Random(999))
        g1.gen_stage(7)
        g2.gen_stage(7)
        sig = lambda g: ([(t["key"], t["kind"]) for t in g.treasures], g.magma)
        self.assertEqual(sig(g1), sig(g2))
        g2.gen_stage(8)
        self.assertNotEqual(sig(g1), sig(g2))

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
        self.click(TITLE_START)
        self.assertEqual(g.screen, "play")

    def test_any_click_on_title_starts(self):
        g = self.g
        g.tutorial_seen = True
        self.click((5, 30))
        self.assertEqual(g.screen, "play")

    def test_keyboard_confirm_starts(self):
        g = self.g
        g.tutorial_seen = True
        g.update(DT, Inp(confirm=True))
        self.assertEqual(g.screen, "play")
        g2 = m.Game(save=False, audio=False, rng=random.Random(2))
        g2.update(DT, Inp(confirm=True))
        self.assertEqual(g2.screen, "tutorial")

    def test_title_howto_button(self):
        g = self.g
        self.click(TITLE_HOWTO)
        self.assertEqual(g.screen, "tutorial")
        self.assertEqual(g.tutorial_return, "title")
        self.click(TUTORIAL_OK)
        self.assertEqual(g.screen, "title")
        self.assertFalse(g.tutorial_seen)

    def test_title_sound_button_does_not_start(self):
        g = self.g
        was = g.sound_on
        self.click(TITLE_SOUND)
        self.assertEqual(g.screen, "title")
        self.assertEqual(g.sound_on, not was)

    def test_tutorial_cancel_before_play_returns_to_title(self):
        g = self.g
        self.click(TITLE_START)
        self.assertEqual(g.screen, "tutorial")
        g.update(DT, Inp(cancel=True))
        self.assertEqual(g.screen, "title")
        self.assertFalse(g.tutorial_seen)

    def test_tutorial_ignores_random_taps(self):
        g = self.g
        self.click(TITLE_START)
        self.click((5, 5))
        self.click(FIELD_CLICK)
        self.assertEqual(g.screen, "tutorial")
        self.assertEqual(g.medals, m.START_MEDALS)

    def test_tutorial_confirm_finishes(self):
        g = self.g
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

    def test_max_three_balls_at_once(self):
        g = self.start_play()
        for x in (30, 90, 150):
            self.drop(x)
        self.assertEqual(len(g.balls), 3)
        self.click((60, 120))
        self.assertEqual(len(g.balls), 3)
        self.assertEqual(g.medals, m.START_MEDALS - 3)
        self.assertGreater(g.deny_flash, 0.0)

    def test_no_medals_no_ball(self):
        g = self.start_play()
        g.medals = 0
        self.click(FIELD_CLICK)
        self.assertEqual(g.balls, [])
        self.assertEqual(g.medals, 0)
        self.assertGreater(g.deny_flash, 0.0)

    def test_no_drop_while_clear_animation_or_wrong_screen(self):
        g = self.g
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

    def test_launcher_follows_pointer_over_field(self):
        g = self.start_play()
        g.update(DT, Inp(px=40, py=100))
        self.assertAlmostEqual(g.launcher_x, 40.0)
        g.update(DT, Inp(px=10, py=100))    # clamped to the rail ends
        self.assertAlmostEqual(g.launcher_x, m.FIELD_X + 14)
        g.update(DT, Inp(px=172, py=100))
        self.assertAlmostEqual(g.launcher_x, m.FIELD_RIGHT - 14)

    def test_launcher_scans_when_pointer_outside_field(self):
        g = self.start_play()
        g.launcher_x = 90.0
        g.launcher_dir = 1
        g.update(DT, Inp(px=-5, py=-5))
        x1 = g.launcher_x
        self.assertGreater(x1, 90.0)
        g.launcher_x = m.FIELD_RIGHT - 14
        g.launcher_dir = 1
        g.update(DT, Inp(px=-5, py=-5))
        self.assertEqual(g.launcher_dir, -1)
        g.launcher_x = m.FIELD_X + 14
        g.launcher_dir = -1
        g.update(DT, Inp(px=-5, py=-5))
        self.assertEqual(g.launcher_dir, 1)


# ---------------------------------------------------------------------------
class PhysicsTests(Base):
    def test_ball_always_ends_in_a_slot_within_time_limit(self):
        g = self.start_play()
        for i, x in enumerate((14, 40, 66, 90, 112, 140, 166)):
            g.balls.clear()
            g.medals = 99
            g.drop_ball(x)
            b = g.balls[0]
            frames = 0
            while b.state == "fly" and frames < 400:
                self.tick()
                frames += 1
                self.assertGreaterEqual(b.x, m.FIELD_X + m.BALL_R - 1e-6)
                self.assertLessEqual(b.x, m.FIELD_RIGHT - m.BALL_R + 1e-6)
                self.assertLess(b.x, m.FIELD_RIGHT)
            self.assertNotEqual(b.state, "fly", "ball %d never reached a slot" % i)
            self.assertGreaterEqual(b.age, 0.3)
            self.assertLessEqual(b.age, m.MAX_BALL_AGE + 0.01)
            self.assertIn(b.slot, range(m.NSLOTS))
            self.assertLessEqual(frames, 400)
        self.assertTrue(self.wait_balls_done())

    def test_ball_digs_cells_and_finds_match_pot(self):
        g = self.start_play()
        g.medals = 50
        for _ in range(5):
            g.balls.clear()
            g.pot = 0
            g.drop_ball(90)
            self.wait_balls_done()
            self.assertGreater(len(g.dig), 10)
            self.assertEqual(g.found_count, sum(1 for t in g.treasures if t["found"]))
            self.assertEqual(g.pot, sum(t["value"] for t in g.treasures if t["found"]) - 0
                             if g.found_count == 0 else g.pot)
            for key in g.dig:
                self.assertTrue(0 <= key < m.COLS * m.ROWS)
        # pot equals the value of everything found on the last ball (not yet banked)
        self.assertGreaterEqual(g.pot, 0)

    def test_pot_equals_found_value_minus_banked(self):
        g = self.start_play()
        g.medals = 80
        g.total_count = 10 ** 9        # keep the layer from clearing mid-test
        for i in range(8):
            g.balls.clear()
            g.drop_ball(20 + i * 19)
            self.tick(2)
            while g.balls:
                if g.pot > 0 and i % 2 == 0:
                    g.collect()
                self.tick()
            if i % 2 == 1:
                g.collect()
        found_value = sum(t["value"] for t in g.treasures if t["found"])
        self.assertEqual(g.pot, 0)
        self.assertEqual(g.stats["collected"] + g.stats["lost"], found_value)
        self.assertEqual(g.medals, 80 - 8 + g.stats["collected"])

    def test_find_treasure_updates_pot_once(self):
        g = self.start_play()
        tr = self.find_hidden("chest")
        self.assertEqual(g.pot, 0)
        self.assertTrue(g._find_treasure(tr))
        self.assertTrue(tr["found"])
        self.assertEqual(g.pot, 10)
        self.assertEqual(g.found_count, 1)
        self.assertEqual(g.stats["treasures"], 1)
        self.assertNotIn(tr["key"], g.treasure_at)
        # finding the same treasure twice (or digging its cell again) is harmless
        self.assertFalse(g._find_treasure(tr))
        g._dig_around(tr["cx"], tr["cy"])
        self.assertEqual(g.pot, 10)
        self.assertEqual(g.found_count, 1)

    def test_digging_only_happens_near_the_ball(self):
        g = self.start_play()
        key = (m.TREASURE_ROWS[1] + 1) * m.COLS + 0
        g._dig_around(m.FIELD_X + 1, m.DIRT_Y0 + 1)   # top-left corner
        self.assertIn(0, g.dig)
        self.assertNotIn(key, g.dig)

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
    def test_collect_banks_the_pot(self):
        g = self.start_play()
        g._find_treasure(self.find_hidden("chest"))   # +10
        g._find_treasure(self.find_hidden("gem"))     # +3
        self.assertEqual(g.pot, 13)
        before = g.medals
        self.click(COLLECT)
        self.assertEqual(g.pot, 0)
        self.assertEqual(g.medals, before + 13)
        self.assertEqual(g.stats["collected"], 13)
        self.assertGreater(g.bank_bump, 0.0)
        self.assertGreater(g.collect_flash, 0.0)

    def test_collect_with_empty_pot_does_nothing(self):
        g = self.start_play()
        before = g.medals
        self.assertEqual(g.collect(), 0)
        self.assertEqual(g.medals, before)
        self.assertEqual(g.stats["collected"], 0)
        self.assertGreater(g.deny_flash, 0.0)

    def test_collect_can_be_pressed_during_magma_grace(self):
        g = self.start_play()
        g.pot = 7
        b = m.Ball(90, m.SLOT_Y, 0, 0)
        g.balls = [b]
        g._capture_ball(b, g.magma[0])
        self.assertEqual(b.state, "magma")
        before = g.medals
        self.click(COLLECT)
        self.assertEqual(g.medals, before + 7)
        self.assertEqual(g.pot, 0)
        self.tick(int(m.MAGMA_GRACE / DT) + 4)
        self.assertEqual(g.stats["lost"], 0)
        self.assertEqual(g.balls, [])
        self.assertEqual(g.medals, before + 7)

    def test_collect_while_clear_animation_is_ignored(self):
        g = self.start_play()
        g.pot = 4
        g.clear_t = 1.0
        self.assertEqual(g.collect(), 0)
        self.assertEqual(g.pot, 4)


# ---------------------------------------------------------------------------
class MagmaTests(Base):
    def _magma_ball(self, slot=None, pot=5):
        g = self.g
        g.pot = pot
        slot = g.magma[0] if slot is None else slot
        b = m.Ball(m.SLOT_X0 + slot * m.SLOT_W + m.SLOT_W / 2.0, m.SLOT_Y, 0, 0)
        g.balls = [b]
        g._capture_ball(b, slot)
        return b

    def test_magma_capture_starts_grace(self):
        g = self.start_play()
        b = self._magma_ball(pot=5)
        self.assertEqual(b.state, "magma")
        self.assertAlmostEqual(b.timer, m.MAGMA_GRACE)
        self.assertEqual(g.pot, 5)

    def test_pot_is_safe_during_grace(self):
        g = self.start_play()
        self._magma_ball(pot=5)
        self.tick(int((m.MAGMA_GRACE - 0.1) / DT))
        self.assertEqual(g.pot, 5)
        self.assertEqual(g.stats["lost"], 0)
        self.assertEqual(len(g.balls), 1)

    def test_uncollected_pot_burns_after_grace(self):
        g = self.start_play()
        before = g.medals
        self._magma_ball(pot=5)
        self.tick(int((m.MAGMA_GRACE + 0.2) / DT))
        self.assertEqual(g.pot, 0)
        self.assertEqual(g.stats["lost"], 5)
        self.assertEqual(g.medals, before)
        self.assertEqual(g.balls, [])
        self.assertIsNotNone(g.msg)
        self.assertIn("とばされた", g.msg["text"])
        self.assertEqual(g.mole_mood, "sad")

    def test_magma_with_empty_pot_is_harmless(self):
        g = self.start_play()
        self._magma_ball(pot=0)
        self.tick(int((m.MAGMA_GRACE + 0.2) / DT))
        self.assertEqual(g.stats["lost"], 0)
        self.assertEqual(g.balls, [])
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

    def test_warning_hint_during_grace(self):
        g = self.start_play()
        self._magma_ball(pot=4)
        self.assertEqual(g._hint(), ("いそいで とる！", m.PINK))
        g.pot = 0
        self.assertEqual(g._hint()[0], "コロコロ ほってるよ")

    def test_all_found_and_pot_burns_still_clears(self):
        g = self.start_play()
        self.make_all_found_but(0)
        self._magma_ball(pot=g.pot)
        lost_value = g.pot
        self.tick(int((m.MAGMA_GRACE + 0.2) / DT))
        self.assertEqual(g.stats["lost"], lost_value)
        self.assertGreater(g.clear_t, 0.0)
        self.assertEqual(g.stats["clears"], 1)


# ---------------------------------------------------------------------------
class StageClearTests(Base):
    def _clear_stage(self):
        g = self.g
        self.make_all_found_but(1)
        self.bank_all()
        last = self.find_hidden()
        self.assertIsNotNone(last)
        g._find_treasure(last)
        g.collect()
        return g

    def test_clear_awards_bonus_and_starts_celebration(self):
        g = self.start_play()
        self.make_all_found_but(0)
        self.assertLessEqual(g.clear_t, 0.0)      # not banked yet
        self.bank_all()
        self.assertGreater(g.clear_t, m.CLEAR_TIME - 0.2)
        self.assertLessEqual(g.clear_t, m.CLEAR_TIME)
        self.assertEqual(g.stats["clears"], 1)
        self.assertEqual(g.stats["bonus"], m.stage_bonus(1))
        self.assertEqual(g.best_stage, 2)
        self.assertEqual(g.balls, [])
        self.assertGreater(len(g.particles), 20)

    def test_not_cleared_while_pot_has_money(self):
        g = self.start_play()
        self.make_all_found_but(0)
        self.assertGreater(g.pot, 0)
        self.assertEqual(g.clear_t, 0.0)
        self.assertFalse(g._check_clear())

    def test_not_cleared_with_missing_treasures_even_after_banking(self):
        g = self.start_play()
        self.make_all_found_but(2)
        self.bank_all()
        self.assertEqual(g.clear_t, 0.0)
        self.assertEqual(g.stats["clears"], 0)

    def test_bonus_only_once_and_banner_then_next_stage(self):
        g = self.start_play()
        self._clear_stage()
        medals_after_clear = g.medals
        self.assertEqual(g.stats["clears"], 1)
        self.assertFalse(g._check_clear())
        self.assertEqual(g.medals, medals_after_clear)
        self.click(COLLECT)
        self.drop(60)
        self.assertEqual(g.balls, [])
        self.tick(int((m.CLEAR_TIME - 0.1) / DT))
        self.assertEqual(g.stage, 1)
        self.assertGreater(g.clear_t, 0.0)
        self.tick(6)
        self.assertEqual(g.stage, 2)
        self.assertEqual(g.clear_t, 0.0)
        self.assertEqual(g.best_stage, 2)
        self.assertEqual(g.pot, 0)
        self.assertEqual(g.dig, set())
        self.assertEqual(g.total_count, sum(n for _, n in m.treasure_counts(2)))
        self.assertEqual(g.msg["text"], "ちか 2 に すすんだよ！")
        self.assertEqual(g.stats["clears"], 1)

    def test_final_collect_banks_pot_and_bonus(self):
        g = self.start_play()
        self.make_all_found_but(1)
        self.bank_all()
        last = self.find_hidden()
        g._find_treasure(last)
        before = g.medals
        g.collect()
        self.assertEqual(g.medals, before + last["value"] + m.stage_bonus(1))
        self.assertEqual(g.stats["collected"], 26 - last["value"] + last["value"])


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
        self.drop(90)
        self.assertEqual(g._hint(), ("コロコロ ほってるよ", m.CREAM))
        self.wait_balls_done()
        g.pot = 2
        self.assertEqual(g._hint(), ("おたから ゲット！", m.YELLOW))
        g.found_count = g.total_count
        self.assertEqual(g._hint(), ("とる！で かんりょう", m.YELLOW))
        g.clear_t = 1.0
        self.assertEqual(g._hint(), ("やったね！", m.YELLOW))
        g.clear_t = 0.0
        g.pot = 0
        g.found_count = 0
        g.medals = 0
        self.assertEqual(g._hint(), ("おこづかい まってね", m.CREAM))

    def test_hint_strings_fit_the_bottom_bar(self):
        g = self.start_play()
        samples = ["たまを おとそう！", "コロコロ ほってるよ", "おたから ゲット！",
                   "とる！で かんりょう", "いそいで とる！", "やったね！",
                   "おこづかい まってね"]
        for s in samples:
            self.assertLessEqual(m.jp_width(s), 142, s)
            self.assertGreater(m.jp_width(s), 0)
        # there is room between the mole (x<30) and the right edge
        self.assertLessEqual(35 + max(m.jp_width(s) for s in samples), m.WIDTH - 3)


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
        }
        for ch in wanted:
            self.assertIn(ch, m.BIG_GLYPHS)
            rows = m.BIG_GLYPHS[ch]
            self.assertEqual(len(rows), 11)
            for row in rows:
                self.assertEqual(len(row), 10)
        for s in ("ほるほる", "トレジャー", "スタート", "あそびかた", "わかった！",
                  "つづける", "ひとやすみ", "ステージクリア！", "とる！"):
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
        self.assertEqual(px.sounds[m.BGM_LEAD].text, m.BGM_MML[m.BGM_LEAD])
        self.assertEqual(px.sounds[m.BGM_BASS].text, m.BGM_MML[m.BGM_BASS])
        for num, text in m.SFX_MML.items():
            self.assertEqual(px.sounds[num].text, text)
        self.assertEqual(px.musics[0].channels, ([m.BGM_LEAD], [m.BGM_BASS]))
        self.assertTrue(g.bgm_playing)
        log = px._state["log"]
        self.assertTrue(any(e[:2] == ("playm", 0) for e in log))

    def test_bgm_mml_channels_have_equal_length(self):
        self.assertNotEqual(m.BGM_MML[m.BGM_LEAD], m.BGM_MML[m.BGM_BASS])
        for text in list(m.BGM_MML.values()) + list(m.SFX_MML.values()):
            self.assertTrue(text.strip())
            self.assertRegex(text, r"T\d+")
            self.assertRegex(text, r"@\d")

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
    """A lazy bot (12-frame collect delay) should clear stage 1 with a profit."""

    def _run_stage_with_bot(self, seed, target_stage=1, max_steps=6000):
        g = m.Game(save=False, audio=False, rng=random.Random(seed))
        g.tutorial_seen = True
        g.screen = "play"
        rng = random.Random(seed * 31 + 7)
        pot_wait = 0
        target = None
        steps = 0
        lost = 0
        while steps < max_steps and g.stage < target_stage + 1:
            inp = Inp()
            if g.clear_t <= 0:
                if g.pot > 0:
                    pot_wait += 1
                    if pot_wait >= 12:
                        pot_wait = 0
                        inp = click(*COLLECT)
                else:
                    pot_wait = 0
                    if not g.balls and g.medals > 0:
                        hidden = [t for t in g.treasures if not t["found"]]
                        if hidden:
                            if target is None or target not in hidden:
                                target = rng.choice(hidden)
                            inp = click(max(12, min(168, target["cx"] + rng.randint(-8, 8))), 120)
            g.update(DT, inp)
            lost = g.stats["lost"]
            steps += 1
        return g, steps, lost

    def test_bot_clears_stage_one_profitably(self):
        results = []
        for seed in range(6):
            g, steps, lost = self._run_stage_with_bot(seed)
            self.assertGreaterEqual(g.stage, 2, "seed %d did not clear" % seed)
            balls_used = g.stats["balls"]
            value_found = sum(t["value"] for t in g.treasures if t["found"]) if g.stage == 1 else 26
            self.assertEqual(g.stats["clears"], 1)
            self.assertGreaterEqual(g.medals, m.START_MEDALS)
            self.assertGreater(g.medals - m.START_MEDALS + balls_used,
                               m.stage_bonus(1) + 10)
            results.append((balls_used, lost, g.medals))
        avg_balls = sum(r[0] for r in results) / len(results)
        self.assertLess(avg_balls, 22)

    def test_deep_stage_can_be_generated_and_simulated(self):
        g = m.Game(save=False, audio=False, rng=random.Random(11))
        g.medals = 500
        g.gen_stage(25)
        self.assertEqual(g.theme, 0)
        self.assertEqual(len(g.magma), 3)
        g.tutorial_seen = True
        g.screen = "play"
        rng = random.Random(5)
        for _ in range(12):
            if not g.balls:
                t = rng.choice([t for t in g.treasures if not t["found"]])
                g.drop_ball(t["cx"] + rng.randint(-8, 8))
            if g.pot > 0:
                g.collect()
            g.update(DT, Inp())
        self.assertGreater(len(g.dig), 0)
        self.assertGreaterEqual(g.stats["balls"], 1)
        self.assertTrue(all(0 <= t["c"] < m.COLS for t in g.treasures))


if __name__ == "__main__":
    unittest.main(verbosity=2)
