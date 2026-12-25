# Development

## Layout

Everything lives in one standard-library-only Python file, plus tests, Omarchy
plugin files, and docs:

| Path | What |
| --- | --- |
| `omarchy_rogue.py` | The game: engine, raycast LOS, HighScoreBoard, curses front-end, MUD front-end, CLI |
| `tests/test_omarchy_rogue.py` | Engine, front-end, score, and launcher tests via `unittest` |
| `manifest.json` | Omarchy plugin manifest (`io.github.sumoward.ascii-roguelike`, Games) |
| `BarWidget.qml` | Omarchy bar launcher tile |
| `scripts/launch.sh` | Executable plugin launcher; starts directly with a TTY or for line-based/headless options, otherwise opens a supported terminal emulator |
| `pyproject.toml` | Packaging; provides the `omarchy-rogue` console script |
| `.github/workflows/ci.yml` | CI: syntax, unit tests, selftest, and demo on Python 3.10–3.13 |
| `wiki/` | These pages, mirrored to the GitHub wiki |

## Architecture

- `Game` is the pure engine: procedural rooms/corridors/doors/traps/fountains,
  Bresenham raycast `has_los()` fog of war, tiered equipment, potions/scrolls,
  9-species monster AI with last-seen tracking, Amulet win condition, and
  permadeath. It does no terminal or file I/O.
- `Game.render_cells()` returns rows of `(glyph, style)`; `Game.render()` and
  `rogue()` both draw from it for consistent visuals and accessibility.
- `HighScoreBoard` filters invalid rows and keeps the top 10 runs, breaking
  ties by fewer turns. It writes JSON to a private temporary file before
  atomically replacing `scores.json`. An absolute `XDG_DATA_HOME` sets the
  base directory; otherwise the path is
  `~/.local/share/omarchy-rogue/scores.json`. `--demo`, `--selftest`,
  `--scores`, and `--no-save` never write scores.
- `should_colour()` gives `--no-colour` precedence over `--colour`, then
  checks `NO_COLOR`, `TERM=dumb`, and whether output is a TTY.

## Running checks

```sh
python3 -m py_compile omarchy_rogue.py tests/test_omarchy_rogue.py
python3 -m unittest discover -s tests -v   # full test suite
python3 omarchy_rogue.py --selftest        # built-in sanity checks
python3 omarchy_rogue.py --demo --seed 42  # headless scripted playthrough
```

## Contributing

See [CONTRIBUTING.md](https://github.com/sumoward/omarchy-ascii-roguelike/blob/master/CONTRIBUTING.md):
standard library only, colour never carries information alone, permadeath
stays, and the engine stays I/O-free. Include a `--seed` and the actions
you took in bug reports so others can reproduce your run.
