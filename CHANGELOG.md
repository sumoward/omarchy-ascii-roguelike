# Changelog

All notable changes to this project are documented here. The format is
based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this
project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.0.0] - 2026-12-22

### Added

- Procedural rooms-and-corridors dungeon with fog of war (visible area,
  dimmed remembered terrain, blank unseen cells).
- Monsters (rat, goblin, orc, troll, dragon) that hunt the player,
  bump combat, XP, levels and permadeath with a final score.
- Loot: healing potions, gold, short swords, leather armour (max HP and
  defence), scrolls of mapping; stairs (`>`) and increasing depth with
  stronger monster packs.
- Curses front-end with `hjkl`/arrow movement, `yubn` diagonals, wait,
  potion, inventory and help keys; terminal-size guard.
- Line-based MUD mode (`--mud`) with typed commands including diagonals,
  `look`, `attack`, `down`, `drink`, `inventory`, `score` and `help`.
- ANSI colours (curses colour pairs and MUD escape codes), automatically
  disabled when not a TTY, with `--no-colour`, `NO_COLOR`, or `TERM=dumb`;
  `--colour` forces colour on. Colour is never the only signal.
- `--seed` for deterministic dungeons, headless `--demo` and `--selftest`.
- Omarchy plugin manifest (`manifest.json`, id
  `io.github.sumoward.ascii-roguelike`, category Games) and
  `scripts/launch.sh` launcher.
- Unit test suite, GitHub Actions CI (Python 3.10–3.13), issue/PR
  templates, wiki pages, and accessibility/security/contributing docs.

[Unreleased]: https://github.com/sumoward/omarchy-ascii-roguelike/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/sumoward/omarchy-ascii-roguelike/releases/tag/v1.0.0
