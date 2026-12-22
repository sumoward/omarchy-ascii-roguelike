"""Unit tests for omarchy_rogue.  Run: python3 -m unittest discover -s tests -v"""

import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import omarchy_rogue as rogue
from omarchy_rogue import Ent, Game, HighScoreBoard


class FakeTTY(io.StringIO):
    def isatty(self):
        return True


class TestGeneration(unittest.TestCase):
    def test_player_and_stairs_placed(self):
        g = Game(42)
        self.assertIn(g.grid[g.py][g.px], ".><")
        self.assertEqual(g.grid[g.sy][g.sx], ">")
        self.assertNotEqual((g.px, g.py), (g.sx, g.sy))

    def test_monsters_and_loot_spawned_without_overlap(self):
        g = Game(42)
        self.assertGreater(len(g.monsters), 0)
        self.assertGreater(len(g.items), 0)
        positions = [(m.x, m.y) for m in g.monsters] + list(g.items)
        self.assertEqual(len(positions), len(set(positions)))
        self.assertNotIn((g.px, g.py), positions)
        self.assertNotIn((g.sx, g.sy), positions)

    def test_deterministic_seed(self):
        a, b = Game(123), Game(123)
        self.assertEqual(a.grid, b.grid)
        self.assertEqual((a.px, a.py), (b.px, b.py))
        self.assertEqual([(m.ch, m.x, m.y) for m in a.monsters],
                         [(m.ch, m.x, m.y) for m in b.monsters])

    def test_many_seeds_generate(self):
        for seed in range(50):
            g = Game(seed)
            self.assertGreaterEqual(len(g.rooms), 3)
            self.assertEqual(g.depth, 1)


class TestFogAndRender(unittest.TestCase):
    def test_unseen_is_blank_and_seen_grows(self):
        g = Game(42)
        self.assertIn(" ", g.render(colour=False))
        before = len(g.seen)
        g.seen.update((x, y) for y in range(rogue.H) for x in range(rogue.W))
        self.assertGreater(len(g.seen), before)

    def test_walls_block_line_of_sight(self):
        g = Game(42)
        g.grid = [["."] * rogue.W for _ in range(rogue.H)]
        g.px, g.py = 10, 10
        for y in range(5, 16):
            g.grid[y][12] = "#"
        g.seen = set()
        g.update_seen()
        self.assertIn((12, 10), g.visible)      # the wall itself is visible
        self.assertNotIn((14, 10), g.visible)   # behind the wall is hidden

    def test_monsters_hidden_outside_sight(self):
        g = Game(42)
        g.monsters = [Ent("D", "dragon", 40, 8, 200, 0, 0)]
        g.seen = {(x, y) for y in range(rogue.H) for x in range(rogue.W)}
        g.visible = {(g.px, g.py)}
        map_text = "\n".join(g.render(colour=False).splitlines()[:rogue.H])
        self.assertNotIn("D", map_text)

    def test_plain_render_has_no_ansi(self):
        self.assertNotIn("\033[", Game(42).render(colour=False))

    def test_colour_render_has_ansi_and_same_glyphs(self):
        g = Game(42)
        coloured = g.render(colour=True)
        self.assertIn("\033[", coloured)
        self.assertIn("@", coloured)
        self.assertIn("Depth 1", coloured)

    def test_render_shows_status_and_log(self):
        text = Game(42).render(colour=False)
        self.assertIn("HP 20/20", text)
        self.assertIn("Welcome", text)


class TestColourPolicy(unittest.TestCase):
    def test_no_colour_flag_wins(self):
        self.assertFalse(rogue.should_colour(FakeTTY(), no_colour=True,
                                             force_colour=True))

    def test_no_color_env(self):
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            self.assertFalse(rogue.should_colour(FakeTTY()))

    def test_dumb_term(self):
        env = {k: v for k, v in os.environ.items() if k.upper() != "NO_COLOR"}
        env["TERM"] = "dumb"
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertFalse(rogue.should_colour(FakeTTY()))

    def test_not_a_tty(self):
        env = {k: v for k, v in os.environ.items()
               if k.upper() not in ("NO_COLOR", "TERM")}
        env["TERM"] = "xterm-256color"
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertFalse(rogue.should_colour(io.StringIO()))
            self.assertTrue(rogue.should_colour(FakeTTY()))

    def test_force_colour(self):
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            self.assertTrue(rogue.should_colour(io.StringIO(),
                                                force_colour=True))


class TestGameplay(unittest.TestCase):
    def test_blocked_move_costs_no_turn(self):
        g = Game(42)
        g.px, g.py = 1, 1
        g.grid[1][0] = "#"
        turn = g.turn
        g.move(-1, 0)
        self.assertEqual(g.turn, turn)
        self.assertEqual((g.px, g.py), (1, 1))

    def test_opening_closed_door(self):
        g = Game(42)
        g.monsters = []
        g.traps = {}
        g.grid[g.py][g.px + 1] = "+"
        g.move(1, 0)
        self.assertEqual(g.grid[g.py][g.px + 1], "/")

    def test_bump_attack_and_kill(self):
        g = Game(42)
        g.traps = {}
        rat = Ent("r", "rat", 1, 0, 5, g.px + 1, g.py)
        g.grid[g.py][g.px + 1] = "."
        g.monsters = [rat]
        xp = g.xp
        g.move(1, 0)
        self.assertNotIn(rat, g.monsters)
        self.assertEqual(g.kills, 1)
        self.assertGreater(g.xp, xp)

    def test_monster_attacks_diagonally(self):
        g = Game(42)
        g.php = 1
        g.traps = {}
        g.monsters = [Ent("D", "dragon", 40, 99, 200, g.px + 1, g.py + 1)]
        for _ in range(50):
            if g.dead:
                break
            g.wait()
        self.assertTrue(g.dead)

    def test_pickup_gold_and_potion(self):
        g = Game(42)
        g.monsters = []
        g.traps = {}
        g.grid[g.py][g.px + 1] = "."
        g.items = {(g.px + 1, g.py): ("$", "gold")}
        g.move(1, 0)
        self.assertGreater(g.gold, 0)
        g.grid[g.py][g.px + 1] = "."
        g.items = {(g.px + 1, g.py): ("!", "healing potion")}
        g.move(1, 0)
        self.assertEqual(g.potions(), 1)

    def test_sword_and_armour_upgrade_without_infinite_stacking(self):
        g = Game(42)
        atk, pmax, pdef = g.patk, g.pmax, g.pdef
        g.pickup(")", "short sword")
        g.pickup("[", "leather armour")
        self.assertEqual(g.patk, atk + 2)
        self.assertEqual(g.pmax, pmax + 4)
        self.assertEqual(g.pdef, pdef + 1)
        # Picking up another short sword salvages gold instead of stacking attack infinitely.
        gold_before = g.gold
        g.pickup(")", "short sword")
        self.assertEqual(g.patk, atk + 2)
        self.assertGreater(g.gold, gold_before)

    def test_drink_heals_and_consumes_turn(self):
        g = Game(42)
        g.monsters = []
        g.php = 5
        g.inv.append("healing potion")
        turn = g.turn
        g.drink()
        self.assertEqual(g.php, 15)
        self.assertEqual(g.potions(), 0)
        self.assertEqual(g.turn, turn + 1)

    def test_drink_without_potion_is_noop(self):
        g = Game(42)
        g.php = 5
        g.drink()
        self.assertEqual(g.php, 5)

    def test_scroll_of_fireball_and_teleport(self):
        g = Game(42)
        g.traps = {}
        g.monsters = [Ent("r", "rat", 2, 0, 5, g.px + 1, g.py)]
        g.grid[g.py][g.px + 1] = "."
        g.update_seen()
        g.inv.append("scroll of fireball")
        g.read_scroll("fireball")
        self.assertEqual(len(g.monsters), 0)
        g.inv.append("scroll of teleportation")
        g.read_scroll("teleport")
        self.assertEqual(len(g.scrolls()), 0)

    def test_descend_and_ascend_and_amulet_victory(self):
        g = Game(42)
        g.descend()
        self.assertEqual(g.depth, 1)
        g.px, g.py = g.sx, g.sy
        g.descend()
        self.assertEqual(g.depth, 2)
        self.assertEqual(g.grid[g.sy][g.sx], ">")
        self.assertEqual(g.grid[g.uy][g.ux], "<")
        g.pickup('"', "Amulet of Omarchy")
        self.assertTrue(g.has_amulet)
        g.px, g.py = g.ux, g.uy
        g.ascend()
        self.assertEqual(g.depth, 1)
        g.px, g.py = g.ux, g.uy
        g.ascend()
        self.assertTrue(g.won)
        self.assertGreaterEqual(g.score(), 2000)

    def test_level_up(self):
        g = Game(42)
        g.monsters = []
        g.xp = 29
        rat = Ent("r", "rat", 1, 0, 5, g.px + 1, g.py)
        g.monsters = [rat]
        g.attack(rat)
        self.assertEqual(g.level, 2)
        self.assertEqual(g.php, g.pmax)

    def test_permadeath(self):
        g = Game(42)
        g.php = 1
        g.monsters = [Ent("D", "dragon", 40, 99, 200, g.px + 1, g.py)]
        for _ in range(100):
            if g.dead:
                break
            g.wait()
        self.assertTrue(g.dead)
        self.assertEqual(g.php, 0)
        pos = (g.px, g.py)
        g.move(1, 0)
        self.assertEqual((g.px, g.py), pos)

    def test_wait_and_rest(self):
        g = Game(42)
        g.monsters = []
        g.wait()
        self.assertEqual(g.turn, 1)
        g.php = 10
        g.rest(max_turns=10)
        self.assertGreater(g.php, 10)

    def test_describe_and_high_scores(self):
        g = Game(42)
        text = g.describe()
        self.assertIn("Depth 1", text)
        self.assertIn("HP", text)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scores.json"
            board = HighScoreBoard.load(path)
            self.assertTrue(board.record(g, path))
            reloaded = HighScoreBoard.load(path)
            self.assertEqual(len(reloaded.entries), 1)
            self.assertIn("Hall of Fame", reloaded.format_table())


class TestHeadlessModes(unittest.TestCase):
    def test_demo_runs(self):
        with mock.patch("sys.stdout", new=io.StringIO()) as out:
            self.assertEqual(rogue.demo(42), 0)
        self.assertIn("Demo OK", out.getvalue())
        self.assertNotIn("\033[", out.getvalue())

    def test_selftest_passes(self):
        with mock.patch("sys.stdout", new=io.StringIO()):
            self.assertEqual(rogue.selftest(), 0)

    def test_main_demo_and_selftest(self):
        with mock.patch("sys.stdout", new=io.StringIO()):
            self.assertEqual(rogue.main(["--demo", "--seed", "1"]), 0)
            self.assertEqual(rogue.main(["--selftest"]), 0)


if __name__ == "__main__":
    unittest.main()
