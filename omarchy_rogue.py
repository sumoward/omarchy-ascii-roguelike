#!/usr/bin/env python3
"""Omarchy ASCII Roguelike + MUD.

A classic, dependency-free dungeon hack for the terminal, written in pure
Python 3 standard library.  Explore a procedurally generated dungeon with
true line-of-sight fog of war, doors, traps, fountains, tiered weapons and
armour, potions and scrolls, fight classic monsters from rats to fire-breathing
dragons, descend to Depth 10 to claim the Amulet of Omarchy (") and escape
back up the stairs (<) — or descend forever.  Death is permanent.

Two front-ends share one engine:

* Rogue mode (default) -- flicker-free full-screen curses, ``hjkl``/arrow keys,
  ``yubn`` diagonals, modal help/inventory/scores overlays.
* MUD mode (``--mud``) -- line-based text commands (``look``, ``north``,
  ``attack``, ``read``, ``up``, ``down`` ...), friendly to screen readers.

Colour is decorative only: every entity is also identified by its ASCII
glyph, so the game is fully playable with ``--no-colour``, with the
``NO_COLOR`` environment variable set, or on a monochrome terminal.

Licence: MIT.  Copyright (c) 2026 Brian Ward.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import tempfile
import textwrap
from pathlib import Path

__version__ = "1.1.0"
__all__ = [
    "Game", "Ent", "MONSTERS", "LOOT", "WEAPONS", "ARMOURS", "HELP",
    "W", "H", "AMULET_DEPTH", "HighScoreBoard",
    "should_colour", "rogue", "mud", "demo", "selftest", "main",
]

W, H = 60, 22  # dungeon width / height in cells
MIN_TERMINAL_HEIGHT = H + 8
AMULET_DEPTH = 10

# (glyph, name, hit points, attack, xp value)
MONSTERS = [
    ("r", "rat", 4, 1, 5),
    ("b", "giant bat", 5, 2, 8),
    ("g", "goblin", 8, 2, 12),
    ("k", "kobold", 10, 3, 16),
    ("s", "skeleton", 13, 3, 22),
    ("o", "orc", 16, 4, 30),
    ("w", "wraith", 20, 5, 45),
    ("T", "troll", 28, 6, 75),
    ("D", "dragon", 44, 9, 200),
]

# Weapon tiers: name -> atk bonus
WEAPONS = {
    "fists": 0,
    "dagger": 1,
    "short sword": 2,
    "long sword": 4,
    "battle axe": 6,
    "runeblade": 8,
}

# Armour tiers: name -> (def bonus, max HP bonus)
ARMOURS = {
    "tunic": (0, 0),
    "leather armour": (1, 4),
    "chain mail": (2, 7),
    "plate mail": (4, 11),
    "dragon scale": (6, 16),
}

# Classic base loot pool (glyph, name)
LOOT = [
    ("!", "healing potion"),
    ("$", "gold"),
    (")", "short sword"),
    ("[", "leather armour"),
    ("?", "scroll of mapping"),
]

# Depth-scaled consumables & scrolls
SCROLLS = [
    ("?", "scroll of mapping"),
    ("?", "scroll of teleportation"),
    ("?", "scroll of fireball"),
]

POTIONS = [
    ("!", "healing potion"),
    ("!", "greater healing potion"),
    ("!", "potion of strength"),
]

HELP = (
    "Rogue: hjkl/arrows move (h left, j down, k up, l right), yubn diagonals,\n"
    "       . wait, R rest, > descend, < ascend, p drink potion, r read scroll,\n"
    "       i inventory, m message log, H hall of fame, ? help, q quit.\n"
    "MUD:   look (l), n/s/e/w/ne/nw/se/sw, attack (a), down (>), up (<),\n"
    "       drink (p), read <scroll>, rest, inventory (i), map, score, scores,\n"
    "       wait, help, quit.\n"
    "Glyphs: @ you, # wall, . floor, + closed door, / open door, ^ trap,\n"
    "        ~ fountain, > stairs down, < stairs up, \" Amulet of Omarchy,\n"
    "        ! potion, $ gold, ) weapon, [ armour, ? scroll,\n"
    "        r/b/g/k/s/o/w/T/D monsters (rat to dragon)."
)

# ---------------------------------------------------------------------------
# Colour handling
# ---------------------------------------------------------------------------
ANSI = {
    "player": "\033[1;93m",      # bold bright yellow
    "wall": "\033[34m",          # blue
    "floor": "\033[90m",         # grey
    "door": "\033[1;33m",        # warm wood yellow
    "trap": "\033[1;31m",        # red
    "fountain": "\033[1;36m",    # bright cyan
    "stairs": "\033[1;96m",      # bold bright cyan
    "amulet": "\033[1;95m",      # bold bright magenta
    "monster": "\033[1;91m",     # bold bright red
    "boss": "\033[1;95m",        # bold bright magenta (wraith / troll / dragon)
    "gold": "\033[1;33m",        # bold yellow
    "potion": "\033[1;92m",      # bold bright green
    "scroll": "\033[1;94m",      # bold bright blue
    "loot": "\033[1;37m",        # bold white
    "remembered": "\033[2;90m",  # dim grey: seen before, not visible now
    "status": "\033[1;37m",
    "log": "\033[37m",
    "danger": "\033[1;91m",
    "good": "\033[1;92m",
}
ANSI_RESET = "\033[0m"


def should_colour(stream=None, no_colour=False, force_colour=False):
    """Decide whether to emit ANSI colour.

    Colour is off when ``--no-colour`` is given, when the ``NO_COLOR``
    environment variable is present (https://no-color.org), when
    ``TERM=dumb``, or when the output stream is not a TTY.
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


def _bresenham(x0: int, y0: int, x1: int, y1: int):
    """Yield integer grid cells along the line from (x0, y0) to (x1, y1)."""
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    x, y = x0, y0
    while True:
        yield x, y
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x += sx
        if e2 <= dx:
            err += dx
            y += sy


class Ent:
    """A monster (entity) on the dungeon floor."""

    __slots__ = ("ch", "name", "hp", "max_hp", "atk", "xp", "x", "y",
                 "last_seen", "alert_turns")

    def __init__(self, ch, name, hp, atk, xp, x, y):
        self.ch, self.name = ch, name
        self.hp = self.max_hp = hp
        self.atk, self.xp = atk, xp
        self.x, self.y = x, y
        self.last_seen = None
        self.alert_turns = 0

    def __repr__(self):  # pragma: no cover - debugging aid
        return f"<{self.name} {self.ch} hp={self.hp} at ({self.x},{self.y})>"


def default_scores_path() -> Path:
    xdg = Path(os.environ.get("XDG_DATA_HOME", ""))
    base = xdg if xdg.is_absolute() else Path.home() / ".local" / "share"
    return base / "omarchy-rogue" / "scores.json"


class HighScoreBoard:
    """Offline local hall of fame (top 10 runs)."""

    _COUNTS = ("score", "depth", "level", "kills", "gold", "turns")
    _FIELDS = (*_COUNTS, "outcome", "cause", "seed")

    def __init__(self, entries=None):
        self.entries = sorted(
            ({key: entry.get(key) for key in self._FIELDS}
             for entry in entries or () if self._valid_entry(entry)),
            key=self._rank,
        )[:10]

    @classmethod
    def _valid_entry(cls, entry):
        return (
            isinstance(entry, dict)
            and all(type(entry.get(key)) is int and entry[key] >= 0
                    for key in cls._COUNTS)
            and entry.get("outcome") in ("VICTORY", "DEAD", "QUIT")
            and isinstance(entry.get("cause"), str)
            and entry["cause"].isprintable()
            and (entry.get("seed") is None or type(entry["seed"]) is int)
        )

    @staticmethod
    def _rank(entry):
        return -entry["score"], entry["turns"]

    @classmethod
    def load(cls, path: Path | None = None) -> "HighScoreBoard":
        target = path or default_scores_path()
        try:
            data = json.loads(target.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return cls(data)
        except (OSError, ValueError, RecursionError):
            pass
        return cls()

    def record(self, game: "Game", path: Path | None = None) -> bool:
        entry = {
            "score": game.score(),
            "depth": game.depth,
            "level": game.level,
            "kills": game.kills,
            "gold": game.gold,
            "turns": game.turn,
            "outcome": "VICTORY" if game.won else ("DEAD" if game.dead else "QUIT"),
            "cause": game.death_cause or ("Escaped with Amulet" if game.won else "Retired"),
            "seed": game.seed,
        }
        self.entries.append(entry)
        self.entries.sort(key=self._rank)
        self.entries = self.entries[:10]
        target = path or default_scores_path()
        temporary = None
        try:
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=target.parent, delete=False
            ) as handle:
                temporary = Path(handle.name)
                json.dump(self.entries, handle, indent=2)
                handle.write("\n")
            temporary.replace(target)
            return True
        except OSError:
            return False
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass

    def format_table(self) -> str:
        lines = ["Omarchy ASCII Roguelike — Hall of Fame", "=" * 46]
        if not self.entries:
            lines.append("No runs recorded yet. Descend and make history!")
            return "\n".join(lines)
        lines.append(f"{'#':>2}  {'Score':>6}  {'Depth':>5}  {'Lv':>2}  {'Kills':>5}  {'Status':<8}  Notes")
        for idx, e in enumerate(self.entries, 1):
            lines.append(
                f"{idx:>2}  {e['score']:>6}  {e['depth']:>5}  "
                f"{e['level']:>2}  {e['kills']:>5}  "
                f"{e['outcome']:<8}  {e['cause']}"
            )
        return "\n".join(lines)


class Game:
    """The roguelike engine.  Pure logic; rendering is separate.

    ``seed`` makes dungeon generation and combat deterministic, which is
    what ``--seed``, ``--demo`` and the test-suite rely on.
    """

    VIEW_X, VIEW_Y = 9, 6  # fog-of-war sight radius (cells)

    def __init__(self, seed=None, colour=False):
        self.rng = random.Random(seed)
        self.seed = seed
        self.colour = colour
        self.depth = 1
        self.max_depth = 1
        self.turn = 0
        self.gold = 0
        self.kills = 0
        self.inv = []                 # consumable item names (potions, scrolls)
        self.base_max_hp = 20
        self.base_atk = 3
        self.weapon = "fists"
        self.weapon_bonus = 0
        self.armour = "tunic"
        self.armour_def = 0
        self.armour_hp = 0
        self.php = self.pmax = 20     # player hit points
        self.patk = 3                 # player attack
        self.pdef = 0                 # player defence (armour)
        self.level = 1
        self.xp = 0
        self.has_amulet = False
        self.dead = False
        self.won = False
        self.death_cause = ""
        self.turns_since_hit = 0
        self.traps = {}               # (x, y) -> (kind, revealed: bool)
        self.ux, self.uy = None, None
        self.history = []
        self.log = [
            f"Welcome to the Omarchy depths. Claim the Amulet (\") on depth {AMULET_DEPTH}!",
            "hjkl/arrows move, ? help, i inventory, R rest, q quits. Permadeath.",
        ]
        self.history.extend(self.log)
        self.new_level()

    # -- dungeon generation -------------------------------------------------
    def new_level(self, arriving_from_below=False):
        """Generate a fresh procedural level for the current depth."""
        for _attempt in range(50):
            self.grid = [["#"] * W for _ in range(H)]
            self.rooms = []
            for _ in range(14):
                w = self.rng.randint(6, 12)
                h = self.rng.randint(4, 6)
                x = self.rng.randint(1, W - w - 2)
                y = self.rng.randint(1, H - h - 2)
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

        # Connect consecutive rooms with L-shaped corridors, plus an optional loop.
        edges = list(zip(self.rooms, self.rooms[1:]))
        if len(self.rooms) >= 4:
            edges.append((self.rooms[0], self.rooms[-1]))
        corridor_cells = set()
        for a, b in edges:
            x1, y1 = a[0] + a[2] // 2, a[1] + a[3] // 2
            x2, y2 = b[0] + b[2] // 2, b[1] + b[3] // 2
            x, y = x1, y1
            horiz_first = self.rng.random() < 0.5
            if horiz_first:
                while x != x2:
                    if self.grid[y][x] == "#":
                        self.grid[y][x] = "."
                        corridor_cells.add((x, y))
                    x += 1 if x2 > x else -1
                while y != y2:
                    if self.grid[y][x] == "#":
                        self.grid[y][x] = "."
                        corridor_cells.add((x, y))
                    y += 1 if y2 > y else -1
            else:
                while y != y2:
                    if self.grid[y][x] == "#":
                        self.grid[y][x] = "."
                        corridor_cells.add((x, y))
                    y += 1 if y2 > y else -1
                while x != x2:
                    if self.grid[y][x] == "#":
                        self.grid[y][x] = "."
                        corridor_cells.add((x, y))
                    x += 1 if x2 > x else -1
            if self.grid[y][x] == "#":
                self.grid[y][x] = "."
                corridor_cells.add((x, y))

        # Place classic closed doors (+) at select corridor entrances.
        self._place_doors(corridor_cells)

        # Player & stairs placement.
        start_x, start_y = self.rooms[0][0] + 1, self.rooms[0][1] + 1
        r = self.rooms[-1]
        self.sx, self.sy = r[0] + r[2] - 2, r[1] + r[3] - 2
        if (self.sx, self.sy) == (start_x, start_y):
            self.sx, self.sy = self.free() or (start_x + 1, start_y)
        self.grid[self.sy][self.sx] = ">"

        # Upstairs (<) appears on depth > 1 (and on depth 1 if carrying the Amulet!).
        self.ux, self.uy = None, None
        if self.depth > 1 or self.has_amulet:
            self.ux, self.uy = start_x, start_y
            self.grid[self.uy][self.ux] = "<"

        if arriving_from_below:
            self.px, self.py = self.sx, self.sy
        else:
            self.px, self.py = start_x, start_y

        # Monsters: stronger species unlock as you descend.
        self.monsters = []
        self.items = {}
        self.traps = {}
        if self.depth >= AMULET_DEPTH and not self.has_amulet:
            p = self.free()
            if p is not None:
                self.items[p] = ('"', "Amulet of Omarchy")

        max_species = min(2 + self.depth, len(MONSTERS))
        min_species = min(max_species - 1, max(0, self.depth - 4))
        pool = MONSTERS[min_species:max_species]
        for _ in range(4 + self.depth * 2):
            p = self.free()
            if p is None:
                break
            ch, name, hp, atk, xp = self.rng.choice(pool)
            self.monsters.append(
                Ent(ch, name, hp + self.depth, atk + (self.depth // 4), xp, p[0], p[1]))

        # Loot: guaranteed useful drops + depth-appropriate weapons/armour/scrolls.
        for _ in range(6):
            p = self.free()
            if p is None:
                break
            self.items[p] = self._roll_loot()

        # Occasional healing fountain (~) in a room.
        if self.rng.random() < 0.65:
            fp = self.free()
            if fp is not None:
                self.grid[fp[1]][fp[0]] = "~"

        # Hidden traps (^) starting from depth 2 (or 1 on depth 1 occasionally).
        trap_count = 1 if self.depth == 1 else min(5, self.depth)
        for _ in range(trap_count):
            tp = self.free()
            if tp is not None and tp not in self.traps:
                kind = self.rng.choice(("dart", "spike", "teleport"))
                self.traps[tp] = (kind, False)

        self.seen = set()     # ever seen (remembered terrain)
        self.visible = set()  # currently in sight
        self.update_seen()

    def _place_doors(self, corridor_cells):
        """Place classic doors (+) where corridors open into rooms."""
        for cx, cy in sorted(corridor_cells):
            if not (1 < cx < W - 2 and 1 < cy < H - 2):
                continue
            # Horizontal doorway: walls north & south, open east & west.
            horiz = (self.grid[cy - 1][cx] == "#" and self.grid[cy + 1][cx] == "#"
                     and self.grid[cy][cx - 1] == "." and self.grid[cy][cx + 1] == ".")
            vert = (self.grid[cy][cx - 1] == "#" and self.grid[cy][cx + 1] == "#"
                    and self.grid[cy - 1][cx] == "." and self.grid[cy + 1][cx] == ".")
            if (horiz or vert) and self.rng.random() < 0.22:
                # Avoid adjacent doors.
                if not any(self.grid[cy + dy][cx + dx] == "+"
                           for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                    self.grid[cy][cx] = "+"

    def _roll_loot(self):
        roll = self.rng.random()
        if roll < 0.30:
            return ("$", "gold")
        if roll < 0.56:
            if self.depth >= 4 and self.rng.random() < 0.35:
                return ("!", "greater healing potion")
            if self.depth >= 3 and self.rng.random() < 0.20:
                return ("!", "potion of strength")
            return ("!", "healing potion")
        if roll < 0.72:
            if self.depth >= 7:
                return (")", self.rng.choice(("battle axe", "runeblade")))
            if self.depth >= 4:
                return (")", self.rng.choice(("long sword", "battle axe")))
            if self.depth >= 2:
                return (")", self.rng.choice(("short sword", "long sword")))
            return (")", self.rng.choice(("dagger", "short sword")))
        if roll < 0.86:
            if self.depth >= 7:
                return ("[", self.rng.choice(("plate mail", "dragon scale")))
            if self.depth >= 4:
                return ("[", self.rng.choice(("chain mail", "plate mail")))
            if self.depth >= 2:
                return ("[", self.rng.choice(("leather armour", "chain mail")))
            return ("[", "leather armour")
        return self.rng.choice(SCROLLS)

    def free(self):
        """Return a random unoccupied floor cell, or None if none exists."""
        occupied = {(self.px, self.py), (self.sx, self.sy)}
        if self.ux is not None:
            occupied.add((self.ux, self.uy))
        occupied |= {(m.x, m.y) for m in self.monsters}
        occupied |= set(self.items)
        occupied |= set(self.traps)
        for _ in range(500):
            x = self.rng.randint(1, W - 2)
            y = self.rng.randint(1, H - 2)
            if self.grid[y][x] == "." and (x, y) not in occupied:
                return x, y
        floors = [(x, y) for y in range(H) for x in range(W)
                  if self.grid[y][x] == "." and (x, y) not in occupied]
        return self.rng.choice(floors) if floors else None

    def has_los(self, x0: int, y0: int, x1: int, y1: int) -> bool:
        """True if (x1, y1) is visible from (x0, y0) without walls/closed doors blocking."""
        for x, y in _bresenham(x0, y0, x1, y1):
            if (x, y) == (x1, y1):
                return True
            if (x, y) == (x0, y0):
                continue
            if self.grid[y][x] in ("#", "+"):
                return False
        return True

    def update_seen(self):
        """Recompute line-of-sight fog of war around @."""
        self.visible = {(self.px, self.py)}
        for y in range(max(0, self.py - self.VIEW_Y),
                       min(H, self.py + self.VIEW_Y + 1)):
            for x in range(max(0, self.px - self.VIEW_X),
                           min(W, self.px + self.VIEW_X + 1)):
                dx = (x - self.px) / self.VIEW_X
                dy = (y - self.py) / self.VIEW_Y
                if dx * dx + dy * dy <= 1.0 and self.has_los(self.px, self.py, x, y):
                    self.visible.add((x, y))
        self.seen |= self.visible

    # -- helpers ------------------------------------------------------------
    def say(self, msg):
        self.log = (self.log + [msg])[-6:]
        self.history = (self.history + [msg])[-60:]

    def monster_at(self, x, y):
        return next((m for m in self.monsters if (m.x, m.y) == (x, y)), None)

    def potions(self):
        return sum(1 for item in self.inv if "potion" in item)

    def scrolls(self):
        return [item for item in self.inv if item.startswith("scroll of")]

    def score(self):
        amulet_bonus = 2000 if self.won else (500 if self.has_amulet else 0)
        return self.gold + self.xp + (self.max_depth - 1) * 100 + self.kills * 10 + amulet_bonus

    def hp_bar(self, width=10):
        ratio = max(0.0, min(1.0, self.php / max(1, self.pmax)))
        filled = round(ratio * width)
        return "[" + "#" * filled + "-" * (width - filled) + "]"

    def status_line(self):
        amulet_tag = '  [AMULET]' if self.has_amulet else ''
        end_tag = "  *** VICTORY! ***" if self.won else ("  *** DEAD ***" if self.dead else "")
        return (f"Depth {self.depth}  HP {self.php}/{self.pmax} {self.hp_bar(8)}  "
                f"Atk {self.patk}  Def {self.pdef}  "
                f"Lv {self.level} XP {self.xp}  Gold {self.gold}  "
                f"Potions {self.potions()}  Turn {self.turn}"
                f"{amulet_tag}{end_tag}")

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
                    row.append((m.ch, "boss" if m.ch in "wTD" else "monster"))
                elif pos in self.visible and pos in self.items:
                    ch = self.items[pos][0]
                    style = {"$": "gold", "!": "potion", "?": "scroll", '"': "amulet"}.get(ch, "loot")
                    row.append((ch, style))
                elif pos in self.traps and self.traps[pos][1]:
                    row.append(("^", "trap" if pos in self.visible else "remembered"))
                elif pos not in self.visible:
                    glyph = self.grid[y][x]
                    row.append((glyph, "remembered"))
                else:
                    glyph = self.grid[y][x]
                    style = {
                        "#": "wall",
                        ">": "stairs",
                        "<": "stairs",
                        "+": "door",
                        "/": "door",
                        "~": "fountain",
                    }.get(glyph, "floor")
                    row.append((glyph, style))
            rows.append(row)
        return rows

    def render(self, colour=None):
        """Render map + status + message log as text."""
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
            style = "good" if self.won else ("danger" if self.php * 4 <= self.pmax or self.dead else "status")
            status = ANSI[style] + status + ANSI_RESET
        lines.append(status)
        for msg in self.log:
            lines.append(ANSI["log"] + msg + ANSI_RESET if use_colour else msg)
        return "\n".join(lines)

    # -- actions ------------------------------------------------------------
    def move(self, dx, dy):
        """Move (or open door / bump-attack) one cell. Blocked moves cost no turn."""
        if self.dead or self.won:
            return
        x, y = self.px + dx, self.py + dy
        if not (0 <= x < W and 0 <= y < H) or self.grid[y][x] == "#":
            self.say("Blocked by stone.")
            return
        if self.grid[y][x] == "+":
            self.grid[y][x] = "/"
            self.say("You push open the heavy door.")
            self._end_turn()
            return
        m = self.monster_at(x, y)
        if m is not None:
            self.attack(m)
        else:
            self.px, self.py = x, y
            if (x, y) in self.items:
                ch, name = self.items.pop((x, y))
                self.pickup(ch, name)
            if self.grid[y][x] == "~":
                healed = min(6, self.pmax - self.php)
                self.php += healed
                self.grid[y][x] = "."
                self.say(
                    f"You drink from a cool spring! Healed {healed} HP."
                    if healed > 0 else "You sip from a cool spring. Refreshing!"
                )
            if (x, y) in self.traps:
                self._trigger_trap(x, y)
            if (x, y) == (self.sx, self.sy):
                self.say("Stairs down here (>). Press > or type 'down'.")
            elif self.ux is not None and (x, y) == (self.ux, self.uy):
                if self.depth == 1 and self.has_amulet:
                    self.say("Daylight shines above (<)! Press < or type 'up' to escape!")
                else:
                    self.say("Stairs up here (<). Press < or type 'up'.")
        self._end_turn()

    def _trigger_trap(self, x, y):
        kind, _revealed = self.traps[(x, y)]
        self.traps[(x, y)] = (kind, True)
        if kind == "teleport":
            dest = self.free()
            if dest is not None:
                self.px, self.py = dest
                self.say("A rune trap flashes! You are teleported across the level.")
            else:
                self.say("A rune trap sputters harmlessly.")
        else:
            dmg = max(1, self.rng.randint(1, 2 + self.depth) - self.pdef)
            self.php -= dmg
            self.turns_since_hit = 0
            self.say(f"Click! A hidden {kind} trap hits you for {dmg} damage.")
            if self.php <= 0:
                self._die(f"Killed by a {kind} trap on depth {self.depth}")

    def wait(self):
        """Rest in place for one turn (monsters still act)."""
        if self.dead or self.won:
            return
        self.say("You wait.")
        self._end_turn()

    def rest(self, max_turns=10):
        """Rest up to max_turns until full HP or a monster enters sight."""
        if self.dead or self.won:
            return
        if self.php >= self.pmax:
            self.say("Already at full health.")
            return
        rested = 0
        for _ in range(max_turns):
            if self.dead or self.won or self.php >= self.pmax:
                break
            if any((m.x, m.y) in self.visible for m in self.monsters):
                self.say("Rest interrupted — monster in sight!")
                return
            self._end_turn()
            rested += 1
        if not self.dead and rested > 0:
            self.say(f"You rest for {rested} turns. HP {self.php}/{self.pmax}.")

    def _end_turn(self):
        if self.dead or self.won:
            return
        self.turn += 1
        self.turns_since_hit += 1
        # Gentle natural regeneration when unhurt for a while.
        if self.turns_since_hit >= 8 and self.turn % 8 == 0 and self.php < self.pmax:
            self.php = min(self.pmax, self.php + 1)
        self.monsters_act()
        self.update_seen()

    def _die(self, cause):
        if self.dead:
            return
        self.php = 0
        self.dead = True
        self.death_cause = cause
        self.say(
            f"*** YOU DIED ({cause}). Permadeath: no saves, no reload. "
            f"Depth {self.depth}, gold {self.gold}, kills {self.kills}, "
            f"score {self.score()}. ***"
        )

    def pickup(self, ch, name):
        if ch == "$":
            amount = self.rng.randint(5 + self.depth * 2, 25 + self.depth * 5)
            self.gold += amount
            self.say(f"Picked up {amount} gold.")
        elif ch == "!":
            self.inv.append(name)
            self.say(f"Picked up a {name}. Press p / type 'drink'.")
        elif ch == ")":
            bonus = WEAPONS.get(name, 2)
            if bonus > self.weapon_bonus:
                delta = bonus - self.weapon_bonus
                self.weapon = name
                self.weapon_bonus = bonus
                self.patk += delta
                self.say(f"Equipped {name}! Attack +{delta} (now {self.patk}).")
            else:
                # Selling/salvaging duplicate weapon for gold keeps exploring rewarding.
                value = max(5, bonus * 6)
                self.gold += value
                self.say(f"Found {name} (not better than {self.weapon}); salvaged +{value} gold.")
        elif ch == "[":
            new_def, new_hp = ARMOURS.get(name, (1, 4))
            if (new_def, new_hp) > (self.armour_def, self.armour_hp):
                def_delta = new_def - self.armour_def
                hp_delta = new_hp - self.armour_hp
                self.armour = name
                self.armour_def = new_def
                self.armour_hp = new_hp
                self.pdef += def_delta
                self.pmax += hp_delta
                self.php += hp_delta
                self.say(f"Equipped {name}! Max HP +{hp_delta}, defence +{def_delta}.")
            else:
                value = max(5, new_def * 8)
                self.gold += value
                self.say(f"Found {name} (kept {self.armour}); salvaged +{value} gold.")
        elif ch == '"':
            self.has_amulet = True
            self.say("You claim the Amulet of Omarchy! Ascend (<) to Depth 1 to escape!")
        elif name == "scroll of mapping":
            self.seen.update((x, y) for y in range(H) for x in range(W))
            for pos, (kind, _) in list(self.traps.items()):
                self.traps[pos] = (kind, True)
            self.say("Scroll of mapping reveals the entire level and traps!")
        else:
            self.inv.append(name)
            self.say(f"Picked up a {name}. Press r / type 'read'.")

    def attack(self, m):
        crit = self.rng.random() < 0.12
        dmg = self.rng.randint(1, self.patk + 2)
        if crit:
            dmg = max(dmg + 1, int(dmg * 1.5))
        m.hp -= dmg
        if crit:
            self.say(f"Critical hit! You strike the {m.name} for {dmg}.")
        else:
            self.say(f"You hit the {m.name} for {dmg} (HP {max(0, m.hp)}/{m.max_hp}).")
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
            if self.dead:
                return
            # Trolls slowly regenerate.
            if m.ch == "T" and self.turn % 3 == 0 and m.hp < m.max_hp:
                m.hp += 1

            cheb = max(abs(m.x - self.px), abs(m.y - self.py))
            can_see = cheb <= 8 and self.has_los(m.x, m.y, self.px, self.py)
            if can_see:
                m.last_seen = (self.px, self.py)
                m.alert_turns = 5

            # Melee attack on orthogonal OR diagonal adjacency (fixes diagonal cheese!).
            if cheb == 1:
                dmg = max(0, self.rng.randint(0, m.atk) - self.pdef)
                self.php -= dmg
                if dmg > 0:
                    self.turns_since_hit = 0
                self.say(f"The {m.name} hits you for {dmg}." if dmg
                         else f"The {m.name} misses you.")
                if self.php <= 0:
                    self._die(f"Slain by a {m.name} on depth {self.depth}")
                    return
                continue

            # Dragons breathe fire at short line-of-sight range.
            if m.ch == "D" and can_see and 2 <= cheb <= 3 and self.rng.random() < 0.30:
                dmg = max(1, self.rng.randint(2, m.atk) - self.pdef)
                self.php -= dmg
                self.turns_since_hit = 0
                self.say(f"The dragon breathes fire! You take {dmg} damage.")
                if self.php <= 0:
                    self._die(f"Roasted by a dragon on depth {self.depth}")
                    return
                continue

            # Giant bats flutter erratically when alerted.
            if m.ch == "b" and m.alert_turns > 0 and self.rng.random() < 0.35:
                dx, dy = self.rng.choice(((-1, 0), (1, 0), (0, -1), (0, 1)))
                nx, ny = m.x + dx, m.y + dy
                if (0 <= nx < W and 0 <= ny < H
                        and self.grid[ny][nx] not in ("#", "+")
                        and not self.monster_at(nx, ny)
                        and (nx, ny) != (self.px, self.py)):
                    m.x, m.y = nx, ny
                m.alert_turns -= 1
                continue

            if m.alert_turns > 0 and m.last_seen is not None:
                tx, ty = m.last_seen
                dx = (tx > m.x) - (tx < m.x)
                dy = (ty > m.y) - (ty < m.y)
                candidates = []
                if dx and dy:
                    candidates.append((m.x + dx, m.y + dy))
                if dx:
                    candidates.append((m.x + dx, m.y))
                if dy:
                    candidates.append((m.x, m.y + dy))
                for nx, ny in candidates:
                    if (0 <= nx < W and 0 <= ny < H
                            and self.grid[ny][nx] not in ("#", "+")
                            and not self.monster_at(nx, ny)
                            and (nx, ny) != (self.px, self.py)):
                        m.x, m.y = nx, ny
                        break
                if (m.x, m.y) == m.last_seen:
                    m.last_seen = None
                m.alert_turns -= 1

    def descend(self):
        if self.dead or self.won:
            return
        if (self.px, self.py) == (self.sx, self.sy):
            self.depth += 1
            self.max_depth = max(self.max_depth, self.depth)
            self.new_level(arriving_from_below=False)
            self.say(f"You descend to depth {self.depth}. "
                     "The monsters grow stronger...")
        else:
            self.say("No stairs down here. Find the > first.")

    def ascend(self):
        if self.dead or self.won:
            return
        if self.ux is None or (self.px, self.py) != (self.ux, self.uy):
            self.say("No stairs up here. Find the < first.")
            return
        if self.depth == 1 and self.has_amulet:
            self.won = True
            self.say(
                "*** VICTORY! You escape into sunlight with the Amulet of Omarchy! "
                f"Final score: {self.score()}. ***"
            )
            return
        if self.depth > 1:
            self.depth -= 1
            self.new_level(arriving_from_below=True)
            self.say(f"You climb up to depth {self.depth}.")

    def drink(self):
        if self.dead or self.won:
            return
        if self.php == self.pmax and self.potions():
            if "potion of strength" not in self.inv:
                self.say("Already at full health; you save your healing potions.")
                return
            preferred_potions = ("potion of strength",)
        else:
            preferred_potions = ("greater healing potion", "healing potion", "potion of strength")
        for preferred in preferred_potions:
            if preferred in self.inv:
                self.inv.remove(preferred)
                if preferred == "potion of strength":
                    self.patk += 1
                    self.say(f"You drink a potion of strength! Attack permanently +1 (now {self.patk}).")
                else:
                    amount = 22 if preferred == "greater healing potion" else 10
                    healed = min(amount, self.pmax - self.php)
                    self.php += healed
                    self.say(f"You drink a {preferred}. Healed {healed} HP.")
                self._end_turn()
                return
        self.say("No potion. Look for ! on the floor.")

    def read_scroll(self, name=None):
        """Read a scroll from inventory (teleportation or fireball)."""
        if self.dead or self.won:
            return
        scrolls = self.scrolls()
        if not scrolls:
            self.say("No scrolls in your pack. Look for ? on the floor.")
            return
        chosen = scrolls[0]
        if name:
            low = name.strip().lower()
            chosen = next((s for s in scrolls if low in s), None)
            if chosen is None:
                self.say("No matching scroll. Available: " + ", ".join(dict.fromkeys(scrolls)) + ".")
                return
        self.inv.remove(chosen)
        if chosen == "scroll of teleportation":
            dest = self.free()
            if dest is not None:
                self.px, self.py = dest
                self.say("You read the scroll of teleportation and blink across the dungeon!")
            else:
                self.say("The scroll of teleportation fizzles.")
        elif chosen == "scroll of fireball":
            targets = [m for m in list(self.monsters) if (m.x, m.y) in self.visible]
            if not targets:
                self.say("The scroll of fireball illuminates empty stone.")
            else:
                hits = 0
                for m in targets:
                    dmg = self.rng.randint(8, 14) + self.level
                    m.hp -= dmg
                    hits += 1
                    if m.hp <= 0:
                        self.monsters.remove(m)
                        self.kills += 1
                        self.xp += m.xp
                self.say(f"WHOOSH! Fireball blasts {hits} visible monster(s)!")
                while self.xp >= self.level * 30:
                    self.level += 1
                    self.pmax += 5
                    self.php = self.pmax
                    self.patk += 1
                    self.say(f"Level {self.level}! Fully healed, attack +1.")
        else:
            self.seen.update((x, y) for y in range(H) for x in range(W))
            self.say("Scroll of mapping reveals the level!")
        self._end_turn()

    def describe(self):
        """Plain-language description, for MUD mode / screen readers."""
        near = [f"{m.name} ({m.hp}/{m.max_hp} HP)" for m in self.monsters
                if max(abs(m.x - self.px), abs(m.y - self.py)) <= 4
                and (m.x, m.y) in self.visible]
        stairs = ""
        if (self.px, self.py) == (self.sx, self.sy):
            stairs = "Stairs down (>) here. "
        elif self.ux is not None and (self.px, self.py) == (self.ux, self.uy):
            stairs = "Stairs up (<) here. "
        return (
            f"Depth {self.depth}. You are at ({self.px},{self.py}). "
            f"HP {self.php}/{self.pmax}. Weapon: {self.weapon} (+{self.weapon_bonus}), "
            f"Armour: {self.armour} (+{self.armour_def} def). "
            + stairs
            + f"Nearby: {', '.join(near) or 'nothing'}. "
              f"Gold {self.gold}. "
              f"Inventory: {', '.join(self.inv) or 'empty'}."
        )


# ---------------------------------------------------------------------------
# Front-ends
# ---------------------------------------------------------------------------
def _show_overlay(std, title, lines, curses, *, start_at_end=False):
    """Display a modal text overlay with keyboard scrolling."""
    start = None if start_at_end else 0
    while True:
        height, width = std.getmaxyx()
        if height < MIN_TERMINAL_HEIGHT or width < W:
            return
        std.erase()
        rows = [row for line in lines
                for row in (textwrap.wrap(line, width - 1) or [""])]
        page = height - 3
        last = max(0, len(rows) - page)
        start = last if start is None else min(start, last)
        std.addstr(0, 0, title[:width - 1])
        std.addstr(1, 0, "-" * min(len(title), width - 1))
        for idx, line in enumerate(rows[start:start + page], start=2):
            std.addstr(idx, 0, line)
        hint = ("Up/Down to scroll; any other key to return."
                if last else "Press any key to return.")
        std.addstr(height - 1, 0, hint[:width - 1])
        std.refresh()
        key = std.getch()
        if key == curses.KEY_RESIZE:
            continue
        if last and key == curses.KEY_DOWN:
            start = min(start + 1, last)
        elif last and key == curses.KEY_UP:
            start = max(start - 1, 0)
        else:
            return


def _record_run(game, save_scores):
    if save_scores and (game.turn > 0 or game.dead or game.won):
        if not HighScoreBoard.load().record(game):
            print("Could not save this run to the Hall of Fame.", file=sys.stderr)


def rogue(game, save_scores=True):
    """Full-screen curses front-end (falls back to MUD without curses)."""
    try:
        import curses
    except ImportError:
        print("curses unavailable; falling back to MUD mode.")
        return mud(game, save_scores=save_scores)
    try:
        curses.setupterm()
    except curses.error:
        print("Terminal capabilities unavailable; falling back to MUD mode.")
        return mud(game, save_scores=save_scores)

    pair_defs = {
        "player": (curses.COLOR_YELLOW, True),
        "wall": (curses.COLOR_BLUE, False),
        "floor": (curses.COLOR_WHITE, False),
        "door": (curses.COLOR_YELLOW, False),
        "trap": (curses.COLOR_RED, True),
        "fountain": (curses.COLOR_CYAN, True),
        "stairs": (curses.COLOR_CYAN, True),
        "amulet": (curses.COLOR_MAGENTA, True),
        "monster": (curses.COLOR_RED, True),
        "boss": (curses.COLOR_MAGENTA, True),
        "gold": (curses.COLOR_YELLOW, True),
        "potion": (curses.COLOR_GREEN, True),
        "scroll": (curses.COLOR_BLUE, True),
        "loot": (curses.COLOR_WHITE, True),
        "remembered": (curses.COLOR_WHITE, False),
        "status": (curses.COLOR_WHITE, True),
        "log": (curses.COLOR_WHITE, False),
        "danger": (curses.COLOR_RED, True),
        "good": (curses.COLOR_GREEN, True),
    }

    def main_curses(std):
        try:
            curses.curs_set(0)
        except curses.error:
            pass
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
                if i >= curses.COLOR_PAIRS:
                    break
                if fg >= curses.COLORS:
                    continue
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
            std.erase()
            too_small = height < MIN_TERMINAL_HEIGHT or width < W
            finished = game.dead or game.won
            if too_small:
                notice = f"Need {W}x{MIN_TERMINAL_HEIGHT} ({width}x{height} now). Resize or q to quit."
                if width > 1:
                    for i, line in enumerate(textwrap.wrap(notice, width - 1)[:height]):
                        std.addstr(i, 0, line)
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
                status_style = ("good" if game.won
                                else "danger" if (game.php * 4 <= game.pmax or game.dead)
                                else "status")
                attr = curses.A_BOLD
                if status_style in pairs:
                    attr |= curses.color_pair(pairs[status_style])
                status = textwrap.wrap(game.status_line(), width - 1)
                output = [(line, attr) for line in status]
                log_rows = height - H - len(output) - finished
                if log_rows > 0:
                    log = [line for msg in game.log for line in textwrap.wrap(msg, width - 1)]
                    output.extend((line, 0) for line in log[-log_rows:])
                if finished:
                    output.append(("Press any key to exit.", 0))
                for i, (line, style) in enumerate(output[:height - H], start=H):
                    std.addstr(i, 0, line[:width - 1], style)
            std.refresh()
            c = std.getch()
            if c in (ord("q"), 27):
                break
            if c == curses.KEY_RESIZE or too_small:
                continue
            if finished:
                break
            if c in keys:
                game.move(*keys[c])
            elif c == ord("."):
                game.wait()
            elif c == ord("R"):
                game.rest()
            elif c == ord(">"):
                game.descend()
            elif c == ord("<"):
                game.ascend()
            elif c == ord("p"):
                game.drink()
            elif c == ord("r"):
                game.read_scroll()
            elif c == ord("i"):
                lines = [
                    f"Weapon: {game.weapon} (+{game.weapon_bonus} atk)",
                    f"Armour: {game.armour} (+{game.armour_def} def, +{game.armour_hp} max HP)",
                    f"Amulet: {'YES — climb to Depth 1 and ascend!' if game.has_amulet else 'Not yet found (Depth ' + str(AMULET_DEPTH) + ')'}",
                    f"Gold:   {game.gold}   Score: {game.score()}",
                    "",
                    "Pack (p = drink potion, r = read scroll):",
                ] + ([f"  - {item}" for item in game.inv] or ["  (empty)"])
                _show_overlay(std, "Inventory & Equipment", lines, curses)
            elif c == ord("m"):
                _show_overlay(std, "Recent Message Log", game.history, curses, start_at_end=True)
            elif c == ord("H"):
                board = HighScoreBoard.load()
                _show_overlay(std, "Hall of Fame", board.format_table().splitlines(), curses)
            elif c == ord("?"):
                _show_overlay(std, "Omarchy ASCII Roguelike — Help", HELP.splitlines(), curses)

    try:
        curses.wrapper(main_curses)
    except KeyboardInterrupt:
        print()
    _record_run(game, save_scores)


def mud(game, save_scores=True):
    """Line-based MUD front-end: typed commands, plain text out."""
    print("OMARCHY MUD -- type 'help'. Permadeath applies.\n" + game.describe())
    dirs = {
        "n": (0, -1), "north": (0, -1), "s": (0, 1), "south": (0, 1),
        "e": (1, 0), "east": (1, 0), "w": (-1, 0), "west": (-1, 0),
        "ne": (1, -1), "northeast": (1, -1), "nw": (-1, -1),
        "northwest": (-1, -1), "se": (1, 1), "southeast": (1, 1),
        "sw": (-1, 1), "southwest": (-1, 1),
    }
    while not game.dead and not game.won:
        try:
            cmd = input("\n> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not cmd:
            continue
        verb, *arguments = cmd.split(maxsplit=1)
        if cmd in ("quit", "q", "exit"):
            break
        elif cmd in dirs:
            game.move(*dirs[cmd])
            print(game.render())
        elif cmd in ("look", "l"):
            print(game.render() + "\n" + game.describe())
        elif cmd in ("attack", "a", "kill"):
            adj = [m for m in game.monsters
                   if max(abs(m.x - game.px), abs(m.y - game.py)) == 1]
            if adj:
                game.move(adj[0].x - game.px, adj[0].y - game.py)
            else:
                print("Nothing adjacent to attack. Move towards a monster.")
            print(game.render())
        elif cmd in ("down", "descend", ">"):
            game.descend()
            print(game.render())
        elif cmd in ("up", "ascend", "<"):
            game.ascend()
            print(game.render())
        elif cmd in ("drink", "potion", "p"):
            game.drink()
            print(game.render())
        elif verb in ("read", "r"):
            game.read_scroll(*arguments)
            print(game.render())
        elif cmd in ("inventory", "i", "inv"):
            print(game.describe())
        elif cmd in ("wait", "."):
            game.wait()
            print(game.render())
        elif cmd == "rest":
            game.rest()
            print(game.render())
        elif cmd == "score":
            print(f"Score {game.score()} (depth {game.depth}, "
                  f"gold {game.gold}, kills {game.kills}, XP {game.xp}).")
        elif cmd == "scores":
            print(HighScoreBoard.load().format_table())
        elif cmd in ("help", "?"):
            print(HELP)
        elif cmd == "map":
            print(game.render())
        else:
            print("Unknown command. Type 'help'.")
    _record_run(game, save_scores)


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
        if game.dead or game.won:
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
    check("player placed on floor", g.grid[g.py][g.px] in ".><")
    check("stairs placed", g.grid[g.sy][g.sx] == ">")
    check("monsters spawned", len(g.monsters) > 0)
    check("loot spawned", len(g.items) > 0)
    check("fog: unseen cells blank", " " in g.render(colour=False))
    check("plain render has no ANSI", "\033[" not in g.render(colour=False))
    check("colour render has ANSI", "\033[" in g.render(colour=True))
    check("same seed, same dungeon", Game(42).grid == Game(42).grid)

    g2 = Game(7)
    g2.px, g2.py = g2.sx, g2.sy
    g2.descend()
    check("descend increases depth", g2.depth == 2 and g2.ux is not None)
    g2.ascend()
    check("ascend returns to depth 1", g2.depth == 1)

    g3 = Game(7)
    g3.php = 1
    g3.inv.append("healing potion")
    g3.monsters = []
    g3.drink()
    check("potion heals", g3.php == 11 and g3.potions() == 0)

    g4 = Game(7)
    g4.php = 1
    g4.monsters = [Ent("D", "dragon", 40, 99, 200, g4.px + 1, g4.py + 1)]
    for _ in range(50):
        if g4.dead:
            break
        g4.wait()
    check("permadeath & diagonal monster attack", g4.dead and g4.php == 0)

    failed = [name for name, ok in checks if not ok]
    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'}: {name}")
    print(f"selftest: {len(checks) - len(failed)}/{len(checks)} passed")
    return 1 if failed else 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="omarchy-rogue",
        description="Omarchy ASCII Roguelike + MUD: procedural dungeon, "
                    "line-of-sight fog of war, doors, traps, loot, Amulet quest, permadeath. "
                    "Python 3 standard library only.")
    parser.add_argument("--mud", action="store_true",
                        help="line-based MUD mode instead of curses")
    parser.add_argument("--seed", type=int, default=None,
                        help="deterministic dungeon seed, e.g. --seed 42")
    parser.add_argument("--scores", action="store_true",
                        help="show the local Hall of Fame and exit")
    parser.add_argument("--no-save", action="store_true",
                        help="do not record this run in the local Hall of Fame")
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
    if args.scores:
        print(HighScoreBoard.load().format_table())
        return 0
    colour = should_colour(no_colour=args.no_colour,
                           force_colour=args.colour)
    if args.selftest:
        return selftest()
    if args.demo:
        return demo(args.seed, colour=colour)
    game = Game(args.seed, colour=colour)
    save = not args.no_save
    curses_terminal = (
        sys.stdin.isatty() and sys.stdout.isatty()
        and os.environ.get("TERM") not in (None, "", "dumb")
    )
    if args.mud or not curses_terminal:
        if not args.mud:
            print("(No compatible interactive terminal; using MUD mode.)")
        mud(game, save_scores=save)
    else:
        rogue(game, save_scores=save)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:  # e.g. piped into `head`
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        sys.exit(0)
