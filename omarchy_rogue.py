#!/usr/bin/env python3
"""Omarchy ASCII Roguelike + MUD.

A small, dependency-free dungeon hack for the terminal, written in pure
Python 3 standard library.  Explore a procedurally generated dungeon in
fog of war, fight monsters, grab loot, drink potions, find the stairs
(``>``) and descend as deep as you can.  Death is permanent: there are
no saves and no second chances.

Two front-ends share one engine:

* Rogue mode (default) -- full-screen curses, ``hjkl``/arrow keys,
  ``yubn`` diagonals.
* MUD mode (``--mud``) -- line-based text commands (``look``, ``north``,
  ``attack`` ...), friendly to screen readers and plain terminals.

Colour is decorative only: every entity is also identified by its ASCII
glyph, so the game is fully playable with ``--no-colour``, with the
``NO_COLOR`` environment variable set, or on a monochrome terminal.
Colour is disabled automatically when output is not a TTY.

Licence: MIT.  Copyright (c) 2026 Brian Ward.
"""

from __future__ import annotations

import argparse
import os
import random
import sys

__version__ = "1.0.0"
__all__ = [
    "Game", "Ent", "MONSTERS", "LOOT", "HELP", "W", "H",
    "should_colour", "rogue", "mud", "demo", "selftest", "main",
]

W, H = 60, 22  # dungeon width / height in cells

# (glyph, name, hit points, attack, xp value)
MONSTERS = [
    ("r", "rat", 4, 1, 5),
    ("g", "goblin", 8, 2, 12),
    ("o", "orc", 14, 3, 25),
    ("T", "troll", 24, 5, 60),
    ("D", "dragon", 40, 8, 200),
]

# (glyph, name)
LOOT = [
    ("!", "healing potion"),
    ("$", "gold"),
    (")", "short sword"),
    ("[", "leather armour"),
    ("?", "scroll of mapping"),
]

HELP = (
    "Rogue: hjkl/arrows move (h left, j down, k up, l right), yubn diagonals,\n"
    "       . wait, > descend stairs, p drink potion, i inventory, ? help, q quit.\n"
    "MUD:   look, north/south/east/west (n/s/e/w), ne/nw/se/sw, attack, down,\n"
    "       drink, inventory (i), map, score, wait, help, quit.\n"
    "Glyphs: @ you, # wall, . floor, > stairs down, ! potion, $ gold,\n"
    "        ) weapon, [ armour, ? scroll, r/g/o/T/D monsters (rat to dragon)."
)

# ---------------------------------------------------------------------------
# Colour handling
# ---------------------------------------------------------------------------
# Style name -> ANSI SGR sequence.  Basic colours only, for maximum
# terminal compatibility.  Colour never carries information on its own:
# glyphs and text always say the same thing (see ACCESSIBILITY.md).
ANSI = {
    "player": "\033[1;93m",    # bold bright yellow
    "wall": "\033[34m",        # blue
    "floor": "\033[90m",       # bright black / grey
    "stairs": "\033[1;96m",    # bold bright cyan
    "monster": "\033[1;91m",   # bold bright red
    "boss": "\033[1;95m",      # bold bright magenta (troll / dragon)
    "gold": "\033[1;33m",      # bold yellow
    "potion": "\033[1;92m",    # bold bright green
    "loot": "\033[1;37m",      # bold white
    "remembered": "\033[2;90m",  # dim grey: seen before, not visible now
    "status": "\033[1;37m",
    "log": "\033[37m",
    "danger": "\033[1;91m",
}
ANSI_RESET = "\033[0m"


def should_colour(stream=None, no_colour=False, force_colour=False):
    """Decide whether to emit ANSI colour.

    Colour is off when ``--no-colour`` is given, when the ``NO_COLOR``
    environment variable is present (https://no-color.org), when
    ``TERM=dumb``, or when the output stream is not a TTY (piped,
    redirected, captured by tests/CI).  ``--colour`` forces it on,
    except that an explicit ``--no-colour`` still wins.
    """
    if no_colour:
        return False
    if force_colour:
        return True
    if "NO_COLOR" in os.environ:
        return False
    if os.environ.get("TERM", "") == "dumb":
        return False
    stream = sys.stdout if stream is None else stream
    isatty = getattr(stream, "isatty", None)
    return bool(isatty and isatty())


class Ent:
    """A monster (entity) on the dungeon floor."""

    __slots__ = ("ch", "name", "hp", "max_hp", "atk", "xp", "x", "y")

    def __init__(self, ch, name, hp, atk, xp, x, y):
        self.ch, self.name = ch, name
        self.hp = self.max_hp = hp
        self.atk, self.xp = atk, xp
        self.x, self.y = x, y

    def __repr__(self):  # pragma: no cover - debugging aid
        return f"<{self.name} {self.ch} hp={self.hp} at ({self.x},{self.y})>"


class Game:
    """The roguelike engine.  Pure logic; rendering is separate.

    ``seed`` makes dungeon generation and combat deterministic, which is
    what ``--seed``, ``--demo`` and the test-suite rely on.
    """

    VIEW_X, VIEW_Y = 8, 5  # fog-of-war sight radius (cells)

    def __init__(self, seed=None, colour=False):
        self.rng = random.Random(seed)
        self.seed = seed
        self.colour = colour
        self.depth = 1
        self.turn = 0
        self.gold = 0
        self.kills = 0
        self.inv = []                 # inventory: item names (potions)
        self.php = self.pmax = 20     # player hit points
        self.patk = 3                 # player attack
        self.pdef = 0                 # player defence (armour)
        self.level = 1
        self.xp = 0
        self.dead = False
        self.log = [
            "Welcome to the Omarchy depths. Find > and descend.",
            "hjkl/arrows move, ? help, q quits. Death is permanent.",
        ]
        self.new_level()

    # -- dungeon generation -------------------------------------------------
    def new_level(self):
        """Generate a fresh procedural level for the current depth."""
        for _attempt in range(50):  # retry until we get a usable layout
            self.grid = [["#"] * W for _ in range(H)]
            self.rooms = []
            for _ in range(12):
                w = self.rng.randint(6, 12)
                h = self.rng.randint(4, 6)
                x = self.rng.randint(1, W - w - 2)
                y = self.rng.randint(1, H - h - 2)
                # keep rooms from overlapping (with a 1-cell gap)
                if any(not (x + w < r[0] or r[0] + r[2] < x or
                            y + h < r[1] or r[1] + r[3] < y)
                       for r in self.rooms):
                    continue
                self.rooms.append((x, y, w, h))
                for yy in range(y, y + h):
                    for xx in range(x, x + w):
                        self.grid[yy][xx] = "."
            if len(self.rooms) >= 3:
                break
        # Connect consecutive rooms with L-shaped corridors.
        for a, b in zip(self.rooms, self.rooms[1:]):
            x1, y1 = a[0] + a[2] // 2, a[1] + a[3] // 2
            x2, y2 = b[0] + b[2] // 2, b[1] + b[3] // 2
            x, y = x1, y1
            while x != x2:
                self.grid[y][x] = "."
                x += 1 if x2 > x else -1
            while y != y2:
                self.grid[y][x] = "."
                y += 1 if y2 > y else -1
            self.grid[y][x] = "."
        # Player starts in the first room, stairs in the last.
        self.px, self.py = self.rooms[0][0] + 1, self.rooms[0][1] + 1
        r = self.rooms[-1]
        self.sx, self.sy = r[0] + r[2] - 2, r[1] + r[3] - 2
        if (self.sx, self.sy) == (self.px, self.py):  # pathological layout
            self.sx, self.sy = self.free()
        self.grid[self.sy][self.sx] = ">"
        # Monsters: stronger species unlock as you descend.
        self.monsters = []
        self.items = {}
        pool = MONSTERS[:min(2 + self.depth, len(MONSTERS))]
        for _ in range(4 + self.depth * 2):
            p = self.free()
            if p is None:
                break
            ch, name, hp, atk, xp = self.rng.choice(pool)
            self.monsters.append(
                Ent(ch, name, hp + self.depth, atk, xp, p[0], p[1]))
        for _ in range(5):
            p = self.free()
            if p is None:
                break
            self.items[p] = self.rng.choice(LOOT)
        self.seen = set()     # ever seen (remembered terrain)
        self.visible = set()  # currently in sight
        self.update_seen()

    def free(self):
        """Return a random unoccupied floor cell, or None if none exists."""
        occupied = {(self.px, self.py), (self.sx, self.sy)}
        occupied |= {(m.x, m.y) for m in self.monsters}
        occupied |= set(self.items)
        for _ in range(500):
            x = self.rng.randint(1, W - 2)
            y = self.rng.randint(1, H - 2)
            if self.grid[y][x] == "." and (x, y) not in occupied:
                return x, y
        floors = [(x, y) for y in range(H) for x in range(W)
                  if self.grid[y][x] == "." and (x, y) not in occupied]
        return self.rng.choice(floors) if floors else None

    def update_seen(self):
        """Recompute fog of war: an elliptical sight radius around @."""
        self.visible = set()
        for y in range(max(0, self.py - self.VIEW_Y),
                       min(H, self.py + self.VIEW_Y + 1)):
            for x in range(max(0, self.px - self.VIEW_X),
                           min(W, self.px + self.VIEW_X + 1)):
                dx = (x - self.px) / self.VIEW_X
                dy = (y - self.py) / self.VIEW_Y
                if dx * dx + dy * dy <= 1.0:
                    self.visible.add((x, y))
        self.seen |= self.visible

    # -- helpers ------------------------------------------------------------
    def say(self, msg):
        self.log = (self.log + [msg])[-6:]

    def monster_at(self, x, y):
        return next((m for m in self.monsters if (m.x, m.y) == (x, y)), None)

    def potions(self):
        return self.inv.count("healing potion")

    def score(self):
        return self.gold + self.xp + (self.depth - 1) * 100 + self.kills * 10

    def status_line(self):
        return (f"Depth {self.depth}  HP {self.php}/{self.pmax}  "
                f"Atk {self.patk}  Def {self.pdef}  "
                f"Lv {self.level} XP {self.xp}  Gold {self.gold}  "
                f"Potions {self.potions()}  Turn {self.turn}"
                + ("  *** DEAD ***" if self.dead else ""))

    # -- rendering ----------------------------------------------------------
    def render_cells(self):
        """Map as rows of (glyph, style) cells; the basis for all output."""
        monsters = {(m.x, m.y): m for m in self.monsters}
        rows = []
        for y in range(H):
            row = []
            for x in range(W):
                pos = (x, y)
                if pos not in self.seen:
                    row.append((" ", "floor"))
                elif pos == (self.px, self.py):
                    row.append(("@", "player"))
                elif pos in self.visible and pos in monsters:
                    m = monsters[pos]
                    row.append((m.ch, "boss" if m.ch in "TD" else "monster"))
                elif pos in self.visible and pos in self.items:
                    ch = self.items[pos][0]
                    style = {"$": "gold", "!": "potion"}.get(ch, "loot")
                    row.append((ch, style))
                elif pos not in self.visible:
                    # Remembered terrain only: monsters/loot may have moved.
                    glyph = self.grid[y][x]
                    row.append((glyph if glyph != "." else ".", "remembered"))
                else:
                    glyph = self.grid[y][x]
                    style = {"#": "wall", ">": "stairs"}.get(glyph, "floor")
                    row.append((glyph, style))
            rows.append(row)
        return rows

    def render(self, colour=None):
        """Render map + status + message log as text.

        ``colour=None`` uses the game's colour setting; pass True/False
        to force.  With colour off the output is plain ASCII.
        """
        use_colour = self.colour if colour is None else colour
        lines = []
        for row in self.render_cells():
            if not use_colour:
                lines.append("".join(ch for ch, _ in row).rstrip())
                continue
            parts, current = [], None
            for ch, style in row:
                if style != current:
                    parts.append(ANSI_RESET + ANSI.get(style, ""))
                    current = style
                parts.append(ch)
            parts.append(ANSI_RESET)
            lines.append("".join(parts).rstrip())
        # Trim wholly-unseen rows at the top/bottom (fog) for text output;
        # the curses front-end uses render_cells() and keeps fixed geometry.
        plain = [line.replace(ANSI_RESET, "") for line in lines]
        for code in ANSI.values():
            plain = [line.replace(code, "") for line in plain]
        while lines and not plain[0].strip():
            lines.pop(0)
            plain.pop(0)
        while lines and not plain[-1].strip():
            lines.pop()
            plain.pop()
        status = self.status_line()
        if use_colour:
            style = "danger" if self.php * 4 <= self.pmax else "status"
            status = ANSI[style] + status + ANSI_RESET
        lines.append(status)
        for msg in self.log:
            lines.append(ANSI["log"] + msg + ANSI_RESET if use_colour else msg)
        return "\n".join(lines)

    # -- actions ------------------------------------------------------------
    def move(self, dx, dy):
        """Move (or bump-attack) one cell.  Blocked moves cost no turn."""
        if self.dead:
            return
        x, y = self.px + dx, self.py + dy
        if not (0 <= x < W and 0 <= y < H) or self.grid[y][x] == "#":
            self.say("Blocked by stone.")
            return
        m = self.monster_at(x, y)
        if m is not None:
            self.attack(m)
        else:
            self.px, self.py = x, y
            if (x, y) in self.items:
                ch, name = self.items.pop((x, y))
                self.pickup(ch, name)
            if (x, y) == (self.sx, self.sy):
                self.say("Stairs down here. Press > or type 'down'.")
        self._end_turn()

    def wait(self):
        """Rest in place for one turn (monsters still act)."""
        if self.dead:
            return
        self.say("You wait.")
        self._end_turn()

    def _end_turn(self):
        self.turn += 1
        self.monsters_act()
        self.update_seen()

    def pickup(self, ch, name):
        if ch == "$":
            amount = self.rng.randint(5, 30)
            self.gold += amount
            self.say(f"Picked up {amount} gold.")
        elif ch == "!":
            self.inv.append(name)
            self.say("Picked up a healing potion. Press p / type 'drink'.")
        elif ch == ")":
            self.patk += 2
            self.say("Short sword! Attack +2.")
        elif ch == "[":
            self.pmax += 4
            self.php += 4
            self.pdef += 1
            self.say("Leather armour! Max HP +4, defence +1.")
        else:  # scroll of mapping
            self.seen.update((x, y) for y in range(H) for x in range(W))
            self.say("Scroll of mapping reveals the level!")

    def attack(self, m):
        dmg = self.rng.randint(1, self.patk + 2)
        m.hp -= dmg
        self.say(f"You hit the {m.name} for {dmg}.")
        if m.hp <= 0:
            self.monsters.remove(m)
            self.kills += 1
            self.xp += m.xp
            self.say(f"The {m.name} dies. +{m.xp} XP.")
            while self.xp >= self.level * 30:
                self.level += 1
                self.pmax += 5
                self.php = self.pmax
                self.patk += 1
                self.say(f"Level {self.level}! Fully healed, attack +1.")

    def monsters_act(self):
        for m in list(self.monsters):
            dist = abs(m.x - self.px) + abs(m.y - self.py)
            if dist == 1:
                dmg = max(0, self.rng.randint(0, m.atk) - self.pdef)
                self.php -= dmg
                self.say(f"The {m.name} hits you for {dmg}." if dmg
                         else f"The {m.name} misses you.")
                if self.php <= 0 and not self.dead:
                    self.php = 0
                    self.dead = True
                    self.say(
                        "*** YOU DIED. Permadeath: no saves, no reload. "
                        f"Depth {self.depth}, gold {self.gold}, "
                        f"kills {self.kills}, score {self.score()}. ***")
                    return
            elif dist < 7:
                dx = (self.px > m.x) - (self.px < m.x)
                dy = (self.py > m.y) - (self.py < m.y)
                for nx, ny in ((m.x + dx, m.y), (m.x, m.y + dy),
                               (m.x + dx, m.y + dy)):
                    if (0 <= nx < W and 0 <= ny < H
                            and self.grid[ny][nx] != "#"
                            and not self.monster_at(nx, ny)
                            and (nx, ny) != (self.px, self.py)):
                        m.x, m.y = nx, ny
                        break

    def descend(self):
        if self.dead:
            return
        if (self.px, self.py) == (self.sx, self.sy):
            self.depth += 1
            self.new_level()
            self.say(f"You descend to depth {self.depth}. "
                     "The monsters grow stronger...")
        else:
            self.say("No stairs here. Find the > first.")

    def drink(self):
        if self.dead:
            return
        if "healing potion" in self.inv:
            self.inv.remove("healing potion")
            healed = min(10, self.pmax - self.php)
            self.php += healed
            self.say(f"You drink a healing potion. Healed {healed} HP.")
            self._end_turn()  # drinking takes a turn; monsters may hit you
        else:
            self.say("No potion. Look for ! on the floor.")

    def describe(self):
        """Plain-language description, for MUD mode / screen readers."""
        near = [m.name for m in self.monsters
                if abs(m.x - self.px) + abs(m.y - self.py) <= 3]
        return (
            f"Depth {self.depth}. You are at ({self.px},{self.py}). "
            f"HP {self.php}/{self.pmax}. "
            + ("Stairs down here. " if (self.px, self.py) == (self.sx, self.sy)
               else "")
            + f"Nearby: {', '.join(near) or 'nothing'}. "
              f"Gold {self.gold}. "
              f"Inventory: {', '.join(self.inv) or 'empty'}."
        )


# ---------------------------------------------------------------------------
# Front-ends
# ---------------------------------------------------------------------------
def rogue(game):
    """Full-screen curses front-end (falls back to MUD without curses)."""
    try:
        import curses
    except ImportError:
        print("curses unavailable; falling back to MUD mode.")
        return mud(game)

    # curses colour pairs, mirroring the ANSI palette above.
    pair_defs = {
        "player": (curses.COLOR_YELLOW, True),
        "wall": (curses.COLOR_BLUE, False),
        "floor": (curses.COLOR_WHITE, False),
        "stairs": (curses.COLOR_CYAN, True),
        "monster": (curses.COLOR_RED, True),
        "boss": (curses.COLOR_MAGENTA, True),
        "gold": (curses.COLOR_YELLOW, True),
        "potion": (curses.COLOR_GREEN, True),
        "loot": (curses.COLOR_WHITE, True),
        "remembered": (curses.COLOR_WHITE, False),
        "status": (curses.COLOR_WHITE, True),
        "log": (curses.COLOR_WHITE, False),
        "danger": (curses.COLOR_RED, True),
    }

    def main(std):
        curses.curs_set(0)
        std.keypad(True)
        pairs = {}
        if game.colour and curses.has_colors():
            curses.start_color()
            try:
                curses.use_default_colors()
                bg = -1
            except curses.error:
                bg = curses.COLOR_BLACK
            for i, (style, (fg, _bold)) in enumerate(pair_defs.items(), 1):
                curses.init_pair(i, fg, bg)
                pairs[style] = i
        keys = {
            ord("h"): (-1, 0), ord("l"): (1, 0),
            ord("k"): (0, -1), ord("j"): (0, 1),
            ord("y"): (-1, -1), ord("u"): (1, -1),
            ord("b"): (-1, 1), ord("n"): (1, 1),
            curses.KEY_LEFT: (-1, 0), curses.KEY_RIGHT: (1, 0),
            curses.KEY_UP: (0, -1), curses.KEY_DOWN: (0, 1),
        }
        while True:
            height, width = std.getmaxyx()
            std.clear()
            if height < H + 8 or width < W:
                std.addstr(0, 0, f"Terminal too small: need {W}x{H + 8}, "
                                 f"have {width}x{height}. Resize or q to quit.")
            else:
                for y, row in enumerate(game.render_cells()):
                    for x, (ch, style) in enumerate(row):
                        attr = 0
                        if style in pairs:
                            attr |= curses.color_pair(pairs[style])
                            if pair_defs[style][1]:
                                attr |= curses.A_BOLD
                        if style == "remembered":
                            attr |= curses.A_DIM
                        try:
                            std.addch(y, x, ch, attr)
                        except curses.error:
                            pass
                status_style = ("danger" if game.php * 4 <= game.pmax
                                else "status")
                attr = curses.A_BOLD
                if status_style in pairs:
                    attr |= curses.color_pair(pairs[status_style])
                std.addstr(H, 0, game.status_line()[:width - 1], attr)
                for i, msg in enumerate(game.log):
                    std.addstr(H + 1 + i, 0, msg[:width - 1])
                if game.dead:
                    std.addstr(H + 7, 0, "Press any key to exit.")
            std.refresh()
            c = std.getch()
            if game.dead or c in (ord("q"), 27):
                break
            if c in keys:
                game.move(*keys[c])
            elif c == ord("."):
                game.wait()
            elif c == ord(">"):
                game.descend()
            elif c == ord("p"):
                game.drink()
            elif c == ord("i"):
                game.say("Inventory: "
                         + (", ".join(game.inv) or "empty")
                         + f". Gold {game.gold}. Score {game.score()}.")
            elif c == ord("?"):
                for line in HELP.splitlines()[:3]:
                    game.say(line.strip())

    curses.wrapper(main)


def mud(game):
    """Line-based MUD front-end: typed commands, plain text out."""
    print("OMARCHY MUD -- type 'help'. Permadeath applies.\n" + game.describe())
    dirs = {
        "n": (0, -1), "north": (0, -1), "s": (0, 1), "south": (0, 1),
        "e": (1, 0), "east": (1, 0), "w": (-1, 0), "west": (-1, 0),
        "ne": (1, -1), "northeast": (1, -1), "nw": (-1, -1),
        "northwest": (-1, -1), "se": (1, 1), "southeast": (1, 1),
        "sw": (-1, 1), "southwest": (-1, 1),
    }
    while not game.dead:
        try:
            cmd = input("\n> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if cmd in ("quit", "q", "exit"):
            break
        elif cmd in dirs:
            game.move(*dirs[cmd])
            print(game.render())
        elif cmd in ("look", "l"):
            print(game.render() + "\n" + game.describe())
        elif cmd in ("attack", "a", "kill"):
            adj = [m for m in game.monsters
                   if abs(m.x - game.px) + abs(m.y - game.py) == 1]
            if adj:
                game.move(adj[0].x - game.px, adj[0].y - game.py)
            else:
                print("Nothing adjacent to attack. Move towards a monster.")
            print(game.render())
        elif cmd in ("down", "descend", ">"):
            game.descend()
            print(game.render())
        elif cmd in ("drink", "potion", "p"):
            game.drink()
            print(game.describe())
        elif cmd in ("inventory", "i", "inv"):
            print(game.describe())
        elif cmd in ("wait", ".", "rest"):
            game.wait()
            print(game.render())
        elif cmd == "score":
            print(f"Score {game.score()} (depth {game.depth}, "
                  f"gold {game.gold}, kills {game.kills}, XP {game.xp}).")
        elif cmd in ("help", "?"):
            print(HELP)
        elif cmd == "map":
            print(game.render())
        elif cmd == "":
            continue
        else:
            print("Unknown command. Type 'help'.")
    if game.dead:
        print(game.render())


# ---------------------------------------------------------------------------
# Headless modes (CI / smoke tests)
# ---------------------------------------------------------------------------
def demo(seed=42, colour=False):
    """Deterministic scripted playthrough; needs no TTY.  Returns 0."""
    game = Game(seed if seed is not None else 42, colour=colour)
    print(f"Omarchy ASCII Roguelike demo (seed {game.seed}, headless)")
    print(game.render())
    script = [(1, 0), (1, 0), (0, 1), (1, 1), (0, 1), (-1, 0),
              (0, -1), (1, 0), (0, 1), (1, 0)]
    for dx, dy in script:
        if game.dead:
            break
        game.move(dx, dy)
    game.inv.append("healing potion")
    game.php = max(1, game.pmax - 5)
    game.drink()
    print("\nAfter scripted moves and a potion:")
    print(game.render())
    print(f"\nDemo OK: {game.describe()} Score {game.score()}.")
    return 0


def selftest():
    """Built-in sanity checks; prints PASS lines, returns 0/1."""
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    g = Game(42)
    check("player placed on floor", g.grid[g.py][g.px] in ".>")
    check("stairs placed", g.grid[g.sy][g.sx] == ">")
    check("monsters spawned", len(g.monsters) > 0)
    check("loot spawned", len(g.items) > 0)
    check("fog: unseen cells blank", " " in g.render(colour=False))
    check("plain render has no ANSI", "\033[" not in g.render(colour=False))
    check("colour render has ANSI", "\033[" in g.render(colour=True))
    check("same seed, same dungeon",
          Game(42).grid == Game(42).grid)
    g2 = Game(7)
    g2.px, g2.py = g2.sx, g2.sy
    g2.descend()
    check("descend increases depth", g2.depth == 2)
    g3 = Game(7)
    g3.php = 1
    g3.inv.append("healing potion")
    g3.monsters = []
    g3.drink()
    check("potion heals", g3.php == 11 and g3.potions() == 0)
    g4 = Game(7)
    g4.php = 1
    g4.monsters = [Ent("D", "dragon", 40, 99, 200, g4.px + 1, g4.py)]
    for _ in range(50):
        if g4.dead:
            break
        g4.wait()
    check("permadeath reachable", g4.dead and g4.php == 0)
    failed = [name for name, ok in checks if not ok]
    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'}: {name}")
    print(f"selftest: {len(checks) - len(failed)}/{len(checks)} passed")
    return 1 if failed else 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="omarchy-rogue",
        description="Omarchy ASCII Roguelike + MUD: procedural dungeon, "
                    "fog of war, monsters, loot, permadeath. "
                    "Python 3 standard library only.")
    parser.add_argument("--mud", action="store_true",
                        help="line-based MUD mode instead of curses")
    parser.add_argument("--seed", type=int, default=None,
                        help="deterministic dungeon seed, e.g. --seed 42")
    parser.add_argument("--no-colour", "--no-color", action="store_true",
                        help="disable ANSI colour (also honoured: NO_COLOR)")
    parser.add_argument("--colour", "--color", action="store_true",
                        help="force ANSI colour even when not a TTY")
    parser.add_argument("--demo", action="store_true",
                        help="headless scripted demo, then exit")
    parser.add_argument("--selftest", action="store_true",
                        help="run built-in sanity checks, then exit")
    parser.add_argument("--version", action="version",
                        version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)
    colour = should_colour(no_colour=args.no_colour,
                           force_colour=args.colour)
    if args.selftest:
        return selftest()
    if args.demo:
        return demo(args.seed, colour=colour)
    game = Game(args.seed, colour=colour)
    if args.mud or not sys.stdin.isatty():
        if not args.mud:
            print("(stdin is not a TTY; using MUD mode. "
                  "Run in a terminal for the curses game.)")
        mud(game)
    else:
        rogue(game)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:  # e.g. piped into `head`
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        sys.exit(0)
