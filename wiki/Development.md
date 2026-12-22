# Development

## Layout

Everything is one standard-library-only Python file, plus tests and docs:

| Path | What |
| --- | --- |
| `omarchy_rogue.py` | The game: engine, curses front-end, MUD front-end, CLI |
| `tests/test_omarchy_rogue.py` | Unit tests (unittest) |
| `manifest.json` | Omarchy plugin manifest (id `io.github.sumoward.ascii-roguelike`, category Games) |
| `scripts/launch.sh` | Plugin launcher: runs the game in a terminal |
| `pyproject.toml` | Packaging; provides the `omarchy-rogue` console script |
| `.github/workflows/ci.yml` | CI: tests + selftest + demo, Python 3.10–3.13 |
| `wiki/` | These pages, mirrored to the GitHub wiki |

## Architecture

- `Game` is the pure engine: dungeon generation, fog of war, movement,
  bump combat, loot, potions, stairs/depth, levelling, permadeath. It
  does no I/O, which is what makes it unit-testable headless.
- `Game.render_cells()` returns the map as rows of `(glyph, style)`;
  `Game.render(colour=...)` turns that into ANSI-coloured or plain text,
  and the curses front-end maps the same styles to colour pairs. One
  source of truth for what the player sees.
- `should_colour()` centralises the colour policy: `--no-colour` wins,
  then `--colour`, then `NO_COLOR`, `TERM=dumb`, and TTY detection.
- Front-ends: `rogue()` (curses, falls back to MUD if curses is missing)
  and `mud()` (line-based commands). Both drive the same `Game`.
- Determinism: all randomness flows through `Game.rng`, seeded by
  `--seed`. Same seed, same dungeon, same combat rolls.

## Running checks

```sh
python3 -m unittest discover -s tests -v   # full test suite
python3 omarchy_rogue.py --selftest        # built-in sanity checks
python3 omarchy_rogue.py --demo --seed 42  # headless scripted playthrough
python3 -m py_compile omarchy_rogue.py     # syntax check
```

`--demo` and `--selftest` need no TTY and emit no colour when piped, so
they are safe in CI and scripts.

## Contributing

See `CONTRIBUTING.md`. In short: standard library only, colour never
carries information alone, permadeath stays, engine stays I/O-free, and
every change comes with tests. Include a `--seed` in bug reports so the
dungeon can be reproduced exactly.
