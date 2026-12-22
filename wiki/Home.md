# Omarchy ASCII Roguelike — Wiki

Welcome to the wiki for **Omarchy ASCII Roguelike**, a classic,
dependency-free ASCII dungeon hack (with a line-based MUD mode) written in
pure Python 3 standard library.

You are `@`. Somewhere below on Depth 10 lies the **Amulet of Omarchy (`"`)**.
Between you: true line-of-sight fog of war, closed doors (`+`), hidden traps
(`^`), healing springs (`~`), nine monster species from rats to fire-breathing
dragons, tiered weapons and armour, potions, scrolls, and stairs (`>` / `<`).
Death is permanent.

## Pages

- **[Playing](Playing.md)** — controls, Amulet quest, glyphs, monsters, loot,
  tactics, Hall of Fame, and accessibility options.
- **[Development](Development.md)** — code layout, raycast LOS architecture,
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

## Links

- Repository: https://github.com/sumoward/omarchy-ascii-roguelike
- Licence: MIT, Copyright (c) 2026 Brian Ward
- Accessibility: see `ACCESSIBILITY.md` in the repository — colour is
  never the only signal, and `--no-colour` / `NO_COLOR` / MUD mode give a
  fully plain-text game.
