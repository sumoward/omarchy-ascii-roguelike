# Omarchy ASCII Roguelike — Wiki

Welcome to the wiki for **Omarchy ASCII Roguelike**, a classic,
dependency-free ASCII dungeon hack (with a line-based MUD mode) written in
pure Python 3 standard library.

You are `@`. From Depth 10 onward, you can find the **Amulet of Omarchy (`"`)**.
Between you: true line-of-sight fog of war, closed doors (`+`), hidden traps
(`^`), healing springs (`~`), nine monster species from rats to fire-breathing
dragons, tiered weapons and armour, potions, scrolls, and stairs (`>` / `<`).
Death is permanent.

## Pages

- **[Playing](https://github.com/sumoward/omarchy-ascii-roguelike/wiki/Playing)** — controls, Amulet quest, glyphs, monsters, loot,
  tactics, Hall of Fame, and accessibility options.
- **[Development](https://github.com/sumoward/omarchy-ascii-roguelike/wiki/Development)** — code layout, raycast LOS architecture,
  running tests, headless demo/selftest, seeds, and contributing.

## Quick start

```sh
git clone https://github.com/sumoward/omarchy-ascii-roguelike.git
cd omarchy-ascii-roguelike
python3 omarchy_rogue.py            # curses roguelike
python3 omarchy_rogue.py --mud      # MUD mode
python3 omarchy_rogue.py --seed 42  # deterministic dungeon
python3 omarchy_rogue.py --scores   # view local Hall of Fame
```

Requires Python 3.10+. No dependencies, nothing to install.
Curses needs at least 60 columns × 30 rows; use `--mud` for line-based play.
For pip or Omarchy plugin installation, see the
[README](https://github.com/sumoward/omarchy-ascii-roguelike#install-and-run).

## Links

- Repository: https://github.com/sumoward/omarchy-ascii-roguelike
- Licence: MIT, Copyright (c) 2026 Brian Ward
- [Accessibility](https://github.com/sumoward/omarchy-ascii-roguelike/blob/master/ACCESSIBILITY.md):
  use `--mud --no-colour` for line-based, monochrome play.
