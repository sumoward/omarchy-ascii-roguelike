# Omarchy ASCII Roguelike

[![CI](https://github.com/sumoward/omarchy-ascii-roguelike/actions/workflows/ci.yml/badge.svg)](https://github.com/sumoward/omarchy-ascii-roguelike/actions/workflows/ci.yml)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen.svg)](#install-and-run)

A classic ASCII dungeon hack for [Omarchy](https://omarchy.org/) — and any
other terminal. One Python 3 file, standard library only, no dependencies.
Explore a procedurally generated dungeon in fog of war, fight rats, goblins,
orcs, trolls and dragons, grab gold, swords, armour, potions and scrolls,
find the stairs (`>`) and descend as deep as you dare. **Death is
permanent**: no saves, no reloads, just a score and a story.

It also has a line-based **MUD mode** (`--mud`) with typed commands
(`look`, `north`, `attack`, `drink` …) for plain terminals and screen
readers.

<pre style="background:#111;color:#ddd;padding:1em;overflow-x:auto;line-height:1.15">
<span style="color:#5f87ff;">############################################################</span>
<span style="color:#5f87ff;">############################################################</span>
<span style="color:#5f87ff;">###################################</span><span style="color:#6c6c6c;">...........</span><span style="color:#5f87ff;">##############</span>
<span style="color:#5f87ff;">###################################</span><span style="color:#6c6c6c;">....</span><span style="color:#ffffff;font-weight:bold;">[</span><span style="color:#6c6c6c;">.....</span><span style="color:#ff5f5f;font-weight:bold;">o</span><span style="color:#5f87ff;">##############</span>
<span style="color:#5f87ff;">#########</span><span style="color:#6c6c6c;">.......</span><span style="color:#5f87ff;">###################</span><span style="color:#6c6c6c;">.........</span><span style="color:#ffffff;font-weight:bold;">?</span><span style="color:#6c6c6c;">.</span><span style="color:#5f87ff;">##############</span>
<span style="color:#5f87ff;">#########</span><span style="color:#6c6c6c;">......</span><span style="color:#ffffff;font-weight:bold;">?</span><span style="color:#5f87ff;">###################</span><span style="color:#6c6c6c;">.................</span><span style="color:#5f87ff;">########</span>
<span style="color:#5f87ff;">#########</span><span style="color:#6c6c6c;">.</span><span style="color:#ffffff;font-weight:bold;">[</span><span style="color:#6c6c6c;">..............................</span><span style="color:#ff5f5f;font-weight:bold;">o</span><span style="color:#6c6c6c;">....</span><span style="color:#5f87ff;">#####</span><span style="color:#6c6c6c;">.</span><span style="color:#5f87ff;">########</span>
<span style="color:#5f87ff;">#########</span><span style="color:#6c6c6c;">.......</span><span style="color:#5f87ff;">###################</span><span style="color:#6c6c6c;">..</span><span style="color:#ff5f5f;font-weight:bold;">o</span><span style="color:#6c6c6c;">........</span><span style="color:#5f87ff;">#####</span><span style="color:#6c6c6c;">.</span><span style="color:#5f87ff;">########</span>
<span style="color:#5f87ff;">############</span><span style="color:#6c6c6c;">.</span><span style="color:#5f87ff;">######################################</span><span style="color:#6c6c6c;">.</span><span style="color:#5f87ff;">########</span>
<span style="color:#5f87ff;">##</span><span style="color:#6c6c6c;">........</span><span style="color:#ffd700;font-weight:bold;">$</span><span style="color:#6c6c6c;">..</span><span style="color:#5f87ff;">######################################</span><span style="color:#6c6c6c;">.</span><span style="color:#5f87ff;">########</span>
<span style="color:#5f87ff;">##</span><span style="color:#6c6c6c;">.</span><span style="color:#ffd75f;font-weight:bold;">@</span><span style="color:#6c6c6c;">.........</span><span style="color:#5f87ff;">######################################</span><span style="color:#6c6c6c;">.</span><span style="color:#5f87ff;">########</span>
<span style="color:#5f87ff;">##</span><span style="color:#6c6c6c;">...........</span><span style="color:#5f87ff;">######################################</span><span style="color:#6c6c6c;">.</span><span style="color:#5f87ff;">########</span>
<span style="color:#5f87ff;">##</span><span style="color:#6c6c6c;">.........</span><span style="color:#ff5f5f;font-weight:bold;">g</span><span style="color:#6c6c6c;">.</span><span style="color:#5f87ff;">######################################</span><span style="color:#6c6c6c;">.</span><span style="color:#5f87ff;">########</span>
<span style="color:#5f87ff;">###################################################</span><span style="color:#6c6c6c;">.</span><span style="color:#5f87ff;">########</span>
<span style="color:#5f87ff;">###########</span><span style="color:#6c6c6c;">............</span><span style="color:#5f87ff;">#######################</span><span style="color:#6c6c6c;">..........</span><span style="color:#5f87ff;">####</span>
<span style="color:#5f87ff;">###########</span><span style="color:#ff5f5f;font-weight:bold;">g</span><span style="color:#6c6c6c;">...........</span><span style="color:#5f87ff;">#######################</span><span style="color:#6c6c6c;">..........</span><span style="color:#5f87ff;">####</span>
<span style="color:#5f87ff;">###########</span><span style="color:#6c6c6c;">...</span><span style="color:#ff5f5f;font-weight:bold;">g</span><span style="color:#6c6c6c;">......</span><span style="color:#5fffff;font-weight:bold;">&gt;</span><span style="color:#6c6c6c;">..................................</span><span style="color:#5f87ff;">####</span>
<span style="color:#5f87ff;">###########</span><span style="color:#6c6c6c;">............</span><span style="color:#5f87ff;">#######################</span><span style="color:#6c6c6c;">..........</span><span style="color:#5f87ff;">####</span>
<span style="color:#5f87ff;">############################################################</span>
<span style="color:#5f87ff;">############################################################</span>
<span style="color:#5f87ff;">############################################################</span>
<span style="color:#5f87ff;">############################################################</span>
Depth 1  HP 20/20  Atk 3  Def 0  Lv 1 XP 0  Gold 0  Potions 0  Turn 0
</pre>

*Above: seed 42 with a scroll of mapping revealing the level. In play, fog
of war hides everything beyond your sight radius; remembered terrain is
shown dimmed. Colour is decorative only — every entity is identified by its
glyph, so nothing is conveyed by colour alone (see
[ACCESSIBILITY.md](ACCESSIBILITY.md)).*

## Features

- Procedural rooms-and-corridors dungeon with doors (`+`/`/`), hidden traps (`^`),
  healing springs (`~`), upstairs (`<`), and downstairs (`>`)
- True raycast line-of-sight fog of war: walls and closed doors block sight;
  visible area bright, remembered terrain dim, unseen blank
- Nine classic monsters (`r` rat, `b` giant bat, `g` goblin, `k` kobold,
  `s` skeleton, `o` orc, `w` wraith, `T` regenerating troll, `D` fire-breathing
  dragon) that track you around corners and fight orthogonally or diagonally
- Bump combat with critical hits, XP and levels, natural regen, safe rest (`R`),
  permadeath, and a **classic quest**: claim the Amulet of Omarchy (`"`) on
  Depth 10 and escape back up to Depth 1!
- Tiered weapons (`)` dagger to runeblade), armour (`[` leather to dragon scale),
  potions (`!` healing, greater healing, strength), and scrolls (`?` mapping,
  teleportation, fireball)
- Modal curses overlays for Help (`?`), Inventory (`i`), Message Log (`m`), and
  an offline Hall of Fame (`H` / `--scores`)
- Nice ANSI colours in curses and MUD mode, auto-disabled when output is
  not a TTY, with `--no-colour`, or when `NO_COLOR` is set
- Deterministic `--seed` for repeatable dungeons and bug reports
- Headless `--demo` and `--selftest` for CI and smoke tests
- Omarchy plugin manifest (`manifest.json`, category **Games**) with
  `BarWidget.qml` and `scripts/launch.sh`

## Install and run

Requires Python 3.10 or newer. Nothing to install — clone and play:

```sh
git clone https://github.com/sumoward/omarchy-ascii-roguelike.git
cd omarchy-ascii-roguelike
python3 omarchy_rogue.py            # curses roguelike
python3 omarchy_rogue.py --mud      # line-based MUD mode
python3 omarchy_rogue.py --seed 42  # deterministic dungeon
```

Or install the `omarchy-rogue` command with pip:

```sh
pip install .
omarchy-rogue --help
```

### Options

| Option | Effect |
| --- | --- |
| `--mud` | Line-based MUD mode instead of curses |
| `--seed N` | Deterministic dungeon and combat from seed `N` |
| `--scores` | Show the local Hall of Fame and exit |
| `--no-save` | Do not record this run in the Hall of Fame |
| `--no-colour` / `--no-color` | Disable ANSI colour |
| `--colour` / `--color` | Force ANSI colour even when not a TTY |
| `--demo` | Headless scripted playthrough, then exit |
| `--selftest` | Run built-in sanity checks, then exit |
| `--version` | Print version |

Colour is also disabled automatically when the `NO_COLOR` environment
variable is set (see [no-color.org](https://no-color.org)), when
`TERM=dumb`, or when output is piped or redirected. The game switches to
MUD mode if curses is unavailable or either input or output is not a TTY.
Fullscreen play needs at least **60 columns × 30 rows**; play pauses when
the window is smaller.

Scores are stored offline at `$XDG_DATA_HOME/omarchy-rogue/scores.json` if
`XDG_DATA_HOME` is absolute, or at
`~/.local/share/omarchy-rogue/scores.json` otherwise. There are no saved games.

## Controls

### Rogue mode (curses)

| Key | Action |
| --- | --- |
| `h` `j` `k` `l` / arrow keys | Move left / down / up / right |
| `y` `u` `b` `n` | Move diagonally (NW / NE / SW / SE) |
| *(move into a monster)* | Attack it |
| `.` | Wait a turn |
| `R` | Rest up to 10 turns (stops when healed or a monster enters sight) |
| `>` / `<` | Descend / ascend stairs |
| `p` | Drink a potion |
| `r` | Read a scroll |
| `i` | Inventory & equipment overlay |
| `m` | Recent message log overlay |
| `H` | Hall of Fame (top 10 local runs) |
| `?` | Help overlay |
| `q` / `Esc` | Quit |

In overlays, use Up/Down to scroll and any other key to return. Mapping
scrolls activate on pickup; `r` reads the first scroll in your pack.
At full HP, `p` saves your healing potions and uses a strength potion if available.

### MUD mode (`--mud`)

| Command | Action |
| --- | --- |
| `look` / `l`, `map` | Show the map (`look` also includes a text description) |
| `north` `south` `east` `west` (`n`/`s`/`e`/`w`) | Move |
| `ne` `nw` `se` `sw` | Move diagonally |
| `attack` / `a` | Attack an adjacent monster |
| `down` / `descend`, `up` / `ascend` | Descend / ascend the stairs |
| `drink` / `potion` | Drink a potion |
| `read [scroll]` / `r [scroll]` | Read the first scroll or select by name, e.g. `read teleport` |
| `inventory` / `i`, `score` | Inventory / score |
| `scores` | View the local Hall of Fame |
| `wait`, `rest` | Wait one turn / rest up to 10 turns |
| `help` / `?`, `quit` / `q` | Help / quit |

## Glyphs

| Glyph | Meaning | Glyph | Meaning |
| --- | --- | --- | --- |
| `@` | You | `!` | Potions (healing / strength) |
| `#` | Wall | `$` | Gold |
| `.` | Floor | `)` | Weapons (dagger to runeblade) |
| `+` / `/` | Closed / open door | `[` | Armour (leather to dragon scale) |
| `>` / `<` | Stairs down / up | `?` | Scrolls (mapping / teleport / fireball) |
| `^` / `~` | Trap / healing spring | `"` | Amulet of Omarchy (Depth 10) |
| `r b g k s o w T D` | Monsters (rat to dragon) | | |

## Accessibility

Colour is never the only signal: glyphs, the status line and the message
log carry all the information in plain text. `--no-colour`, `NO_COLOR`,
non-TTY output and `TERM=dumb` all give a clean monochrome game, and MUD
mode is fully line-based for screen readers. Details in
[ACCESSIBILITY.md](ACCESSIBILITY.md).

## Development

```sh
python3 -m unittest discover -s tests -v   # test suite
python3 omarchy_rogue.py --selftest        # built-in sanity checks
python3 omarchy_rogue.py --demo --seed 42  # headless demo
```

See [CONTRIBUTING.md](CONTRIBUTING.md) and the
[wiki](wiki/Home.md) ([Playing](wiki/Playing.md),
[Development](wiki/Development.md)).

## Licence

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Brian Ward.


## Install and remove on Omarchy

For Omarchy setups with the plugin CLI and Quickshell bar:

```sh
omarchy plugin add https://github.com/sumoward/omarchy-ascii-roguelike.git --enable
omarchy plugin remove io.github.sumoward.ascii-roguelike
```
