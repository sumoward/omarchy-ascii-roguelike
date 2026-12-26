# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- Ignore invalid Hall of Fame rows, keep scores private, and replace the score
  file atomically instead of overwriting it in place.
- Pause play in undersized terminals, wrap status and messages, and use MUD
  mode when fullscreen play is unavailable.
- Close overlays when the terminal becomes too small, and let arrow keys
  dismiss overlays that don't scroll.
- Preserve healing potions at full HP, show the result of drinking a potion
  in MUD mode, and reject unknown scroll names without using an item or
  spending a turn.
- Keep dragons at endgame depths and reserve room for the unclaimed Amulet
  before spawning monsters.
- Resolve the bar launcher's script relative to the widget. Run `--scores`
  without opening a new window and pass the correct arguments to WezTerm.

### Added

- Keyboard scrolling in curses overlays; the message log opens at the
  newest entries.

## [1.1.0] - 2026-12-22

### Fixed

- Fixed `test_not_a_tty` failing when `TERM=dumb` is set in the runner environment.
- Fixed fog-of-war X-ray vision: implemented true Bresenham raycast
  line-of-sight so solid walls (`#`) and closed doors (`+`) properly block sight.
- Fixed diagonal combat exploit: monsters now attack on both orthogonal and
  diagonal adjacency, and track the player's last seen position around corners.
- Fixed infinite weapon/armour stat stacking by introducing real tiered
  equipment slots with gold salvage for weaker duplicates.
- Fixed curses flicker by using `std.erase()` instead of `std.clear()`.
- Added missing `.github/workflows/ci.yml` referenced by the README CI badge.

### Added

- Classic dungeon features: closed/open doors (`+` / `/`), hidden traps (`^`),
  healing springs (`~`), and upstairs (`<`).
- Full classic quest: claim the **Amulet of Omarchy (`"`)** on Depth 10 and
  ascend back out of Depth 1 for a Grand Victory (+2000 bonus), or keep delving.
- Expanded 9-species bestiary (`r` rat, `b` giant bat, `g` goblin, `k` kobold,
  `s` skeleton, `o` orc, `w` wraith, `T` regenerating troll, `D` fire-breathing
  dragon) plus critical hits, natural regeneration, and safe resting (`R`).
- Tiered weapons (`dagger` -> `runeblade`), armour (`leather` -> `dragon scale`),
  potions (`healing`, `greater healing`, `strength`), and readable scrolls
  (`mapping`, `teleportation`, `fireball`).
- Modal curses overlays for Help (`?`), Inventory/Equipment (`i`), Message
  History (`m`), and local offline Hall of Fame (`H` / `--scores`).
- Omarchy `BarWidget.qml` launcher tile.

## [1.0.0] - 2026-12-22

### Added

- Procedural rooms-and-corridors dungeon with fog of war, monsters, bump
  combat, XP, levels, permadeath, curses & MUD front-ends, ANSI colour policy,
  `--seed`, `--demo`, `--selftest`, and Omarchy plugin manifest.

[Unreleased]: https://github.com/sumoward/omarchy-ascii-roguelike/compare/c8683a26ed1295cb2e27aa176637485e53d09479...master
[1.1.0]: https://github.com/sumoward/omarchy-ascii-roguelike/compare/53efe75e656857589b49f9e1b80f9409bfc3e7ff...c8683a26ed1295cb2e27aa176637485e53d09479
[1.0.0]: https://github.com/sumoward/omarchy-ascii-roguelike/commit/53efe75e656857589b49f9e1b80f9409bfc3e7ff
