"""Unit tests for omarchy_rogue.  Run: python3 -m unittest discover -s tests -v"""

import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import curses
except ImportError:
    curses = None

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

    def test_endless_depth_keeps_dragons_and_room_for_the_amulet(self):
        g = Game(42)
        g.depth = 200
        g.new_level()
        self.assertEqual({m.ch for m in g.monsters}, {"D"})
        self.assertIn(('"', "Amulet of Omarchy"), g.items.values())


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

    def test_drink_at_full_health_preserves_healing_potions(self):
        g = Game(42)
        g.monsters = []
        g.inv.append("healing potion")
        g.drink()
        self.assertEqual(g.turn, 0)
        self.assertEqual(g.inv, ["healing potion"])
        g.inv.append("potion of strength")
        g.drink()
        self.assertEqual(g.turn, 1)
        self.assertEqual(g.patk, 4)
        self.assertEqual(g.inv, ["healing potion"])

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

    def test_unknown_scroll_does_not_spend_an_item_or_turn(self):
        g = Game(42)
        g.inv.append("scroll of fireball")
        g.read_scroll("teleport")
        self.assertEqual(g.turn, 0)
        self.assertEqual(g.inv, ["scroll of fireball"])
        self.assertIn("No matching scroll", g.log[-1])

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


class TestHighScores(unittest.TestCase):
    def test_invalid_rows_are_skipped_and_valid_runs_are_ranked(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scores.json"
            board = HighScoreBoard()
            g = Game(42)
            self.assertTrue(board.record(g, path))
            entry = board.entries[0]
            path.write_text(json.dumps([
                None, {**entry, "score": "oops"}, {**entry, "cause": "bad\nrow"},
                *[{**entry, "score": 1, "turns": turns} for turns in range(11, 0, -1)],
            ]), encoding="utf-8")
            board = HighScoreBoard.load(path)
            self.assertEqual([row["turns"] for row in board.entries], list(range(1, 11)))
            self.assertIn("Retired", board.format_table())
            self.assertNotIn("bad", board.format_table())
            self.assertTrue(board.record(g, path))

    def test_failed_replacement_keeps_the_previous_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scores.json"
            existing = b"[]\n"
            path.write_bytes(existing)
            board = HighScoreBoard.load(path)
            with mock.patch.object(Path, "replace", side_effect=OSError):
                self.assertFalse(board.record(Game(42), path))
            self.assertEqual(path.read_bytes(), existing)
            self.assertEqual(list(Path(tmp).iterdir()), [path])

    @unittest.skipUnless(os.name == "posix", "POSIX permissions")
    def test_new_scores_file_is_private(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scores.json"
            self.assertTrue(HighScoreBoard().record(Game(42), path))
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_relative_xdg_data_home_is_ignored(self):
        with mock.patch.dict(os.environ, {"XDG_DATA_HOME": "relative"}):
            self.assertEqual(
                rogue.default_scores_path(),
                Path.home() / ".local/share/omarchy-rogue/scores.json",
            )


class TestTerminalModes(unittest.TestCase):
    def test_redirected_output_and_dumb_terminal_use_mud(self):
        for term, output in (("xterm", io.StringIO()), ("dumb", FakeTTY())):
            with (
                self.subTest(term=term),
                mock.patch.dict(os.environ, {"TERM": term}),
                mock.patch("sys.stdin", FakeTTY("quit\n")),
                mock.patch("sys.stdout", output),
                mock.patch.object(rogue, "rogue") as fullscreen,
            ):
                self.assertEqual(rogue.main(["--no-save"]), 0)
                fullscreen.assert_not_called()
                self.assertIn("OMARCHY MUD", output.getvalue())

    @unittest.skipIf(curses is None, "curses not installed")
    def test_unknown_terminfo_uses_mud(self):
        with (
            mock.patch("curses.setupterm", side_effect=curses.error),
            mock.patch.object(rogue, "mud") as text_mode,
            mock.patch("sys.stdout", new=io.StringIO()),
        ):
            g = Game(42)
            rogue.rogue(g, save_scores=False)
        text_mode.assert_called_once_with(g, save_scores=False)

    @unittest.skipIf(curses is None, "curses not installed")
    def test_small_terminal_clips_output_and_pauses_game_until_resize(self):
        screen = mock.Mock()
        screen.getmaxyx.side_effect = [(2, 8), (2, 8), (30, 60), (30, 60)]
        screen.getch.side_effect = [ord("."), curses.KEY_RESIZE, ord("."), ord("q")]
        g = Game(42)
        g.monsters = []
        with (
            mock.patch("curses.setupterm"),
            mock.patch("curses.curs_set", side_effect=curses.error),
            mock.patch("curses.wrapper", side_effect=lambda run: run(screen)),
        ):
            rogue.rogue(g, save_scores=False)
        first, second = screen.addstr.call_args_list[:2]
        self.assertLess(len(first.args[2]), 8)
        self.assertLess(len(second.args[2]), 8)
        self.assertEqual(g.turn, 1)
        self.assertTrue(any("Turn 1" in call.args[2] for call in screen.addstr.call_args_list))

    @unittest.skipIf(curses is None, "curses not installed")
    def test_overlay_scrolls_to_lines_below_the_initial_screen(self):
        screen = mock.Mock()
        screen.getmaxyx.return_value = 30, 60
        screen.getch.side_effect = [curses.KEY_DOWN, curses.KEY_RESIZE, ord("q")]
        lines = [f"Line {number}" for number in range(1, 29)]
        rogue._show_overlay(screen, "Inventory", lines, curses)
        self.assertIn(mock.call(28, 0, "Line 28"), screen.addstr.call_args_list)

    @unittest.skipIf(curses is None, "curses not installed")
    def test_resize_during_overlay_returns_to_pause_screen(self):
        full = (30, 60)
        for small, keys, sizes, turns in (
            ((30, 59), [ord("q")], [], 0),
            ((29, 60), [27], [], 0),
            ((24, 50), [ord("."), curses.KEY_RESIZE, ord("."), ord("q")],
             [(24, 50), full, full], 1),
        ):
            with self.subTest(size=small, keys=keys):
                screen = mock.Mock()
                screen.getmaxyx.side_effect = [full, full, small, small, *sizes]
                screen.getch.side_effect = [ord("m"), curses.KEY_RESIZE, *keys]
                g = Game(42)
                g.monsters = []
                with (
                    mock.patch("curses.setupterm"),
                    mock.patch("curses.curs_set"),
                    mock.patch("curses.wrapper", side_effect=lambda run: run(screen)),
                ):
                    rogue.rogue(g, save_scores=False)
                calls = screen.addstr.call_args_list
                self.assertEqual(calls.count(mock.call(0, 0, "Recent Message Log")), 1)
                self.assertTrue(any("Need 60x30" in call.args[2] for call in calls))
                self.assertEqual(g.turn, turns)

    @unittest.skipIf(curses is None, "curses not installed")
    def test_arrows_dismiss_non_scrollable_overlays(self):
        for opening, title in (
            ("?", "Omarchy ASCII Roguelike — Help"),
            ("i", "Inventory & Equipment"),
            ("H", "Hall of Fame"),
        ):
            for arrow in (curses.KEY_UP, curses.KEY_DOWN):
                with self.subTest(overlay=opening, arrow=arrow):
                    screen = mock.Mock()
                    screen.getmaxyx.return_value = 30, 60
                    screen.getch.side_effect = [ord(opening), arrow, ord("q")]
                    with (
                        mock.patch("curses.setupterm"),
                        mock.patch("curses.curs_set"),
                        mock.patch("curses.wrapper", side_effect=lambda run: run(screen)),
                        mock.patch.object(HighScoreBoard, "load", return_value=HighScoreBoard()),
                    ):
                        rogue.rogue(Game(42), save_scores=False)
                    calls = screen.addstr.call_args_list
                    self.assertEqual(calls.count(mock.call(0, 0, title)), 1)
                    self.assertIn(mock.call(29, 0, "Press any key to return."), calls)

    @unittest.skipIf(curses is None, "curses not installed")
    def test_message_log_opens_on_the_newest_entries(self):
        screen = mock.Mock()
        screen.getmaxyx.return_value = 30, 60
        screen.getch.side_effect = [ord("m"), curses.KEY_UP, 27, ord("q")]
        g = Game(42)
        g.history = [f"History entry {number}" for number in range(60)]
        with (
            mock.patch("curses.setupterm"),
            mock.patch("curses.curs_set"),
            mock.patch("curses.wrapper", side_effect=lambda run: run(screen)),
        ):
            rogue.rogue(g, save_scores=False)
        calls = screen.addstr.call_args_list
        self.assertIn(mock.call(28, 0, "History entry 59"), calls)
        self.assertIn(mock.call(2, 0, "History entry 32"), calls)
        self.assertNotIn(mock.call(2, 0, "History entry 0"), calls)

    def test_mud_prints_drink_feedback_and_accepts_named_scroll_alias(self):
        g = Game(42)
        g.monsters = []
        g.php = 5
        g.inv = ["healing potion", "scroll of fireball", "scroll of teleportation"]
        with (
            mock.patch("sys.stdin", new=io.StringIO("drink\nr teleport\nquit\n")),
            mock.patch("sys.stdout", new=io.StringIO()) as out,
        ):
            rogue.mud(g, save_scores=False)
        self.assertIn("Healed 10 HP", out.getvalue())
        self.assertIn("blink across the dungeon", out.getvalue())
        self.assertEqual(g.inv, ["scroll of fireball"])


@unittest.skipUnless(os.name == "posix", "POSIX launcher")
class TestLauncher(unittest.TestCase):
    launcher = Path(__file__).resolve().parents[1] / "scripts" / "launch.sh"

    def test_headless_scores_does_not_need_an_emulator(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [self.launcher, "--scores"], capture_output=True, text=True, check=True,
                env=dict(os.environ, PATH="/usr/bin:/bin", PYTHON=sys.executable,
                         XDG_DATA_HOME=tmp),
            )
        self.assertIn("No runs recorded yet", result.stdout)

    def test_wezterm_receives_its_start_subcommand_and_game_arguments(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dirname").symlink_to(shutil.which("dirname"))
            term = root / "wezterm"
            term.write_text("#!/bin/sh\nprintf '%s\\n' \"$@\"\n", encoding="utf-8")
            term.chmod(0o700)
            result = subprocess.run(
                [self.launcher, "--seed", "42"], capture_output=True, text=True, check=True,
                env=dict(os.environ, PATH=tmp, PYTHON=sys.executable),
            )
        start, separator, python, game, *args = result.stdout.splitlines()
        self.assertEqual([start, separator, python], ["start", "--", sys.executable])
        self.assertEqual(Path(game).resolve(), self.launcher.parents[1] / "omarchy_rogue.py")
        self.assertEqual(args, ["--seed", "42"])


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
