# Omarchy ASCII Roguelike — Wiki

Welcome to the wiki for **Omarchy ASCII Roguelike**, a dependency-free
ASCII dungeon hack (with a line-based MUD mode) written in pure Python 3
standard library.

You are `@`. Somewhere below is a dragon `D`. Between you: fog of war,
rats, goblins, orcs, trolls, gold, potions, swords, armour, scrolls, and
the stairs `>` down to the next, harder depth. Death is permanent.

## Pages

- **[Playing](Playing.md)** — controls, glyphs, monsters, loot, tactics,
  colour and accessibility options.
- **[Development](Development.md)** — code layout, running tests, the
  headless demo/selftest, seeds, and how to contribute.

## Quick start

```sh
git clone https://github.com/sumoward/omarchy-ascii-roguelike.git
cd omarchy-ascii-roguelike
python3 omarchy_rogue.py            # curses roguelike
python3 omarchy_rogue.py --mud      # MUD mode
python3 omarchy_rogue.py --seed 42  # deterministic dungeon
```

Requires Python 3.10+. No dependencies, nothing to install.

## Links

- Repository: https://github.com/sumoward/omarchy-ascii-roguelike
- Licence: MIT, Copyright (c) 2026 Brian Ward
- Accessibility: see `ACCESSIBILITY.md` in the repository — colour is
  never the only signal, and `--no-colour` / `NO_COLOR` / MUD mode give a
  fully plain-text game.
