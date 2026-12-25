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
| `scripts/launch.sh` | Executable plugin launcher (opens terminal when no TTY) |
| `pyproject.toml` | Packaging; provides the `omarchy-rogue` console script |
| `.github/workflows/ci.yml` | CI: syntax, unit tests, selftest, and demo on Python 3.10–3.13 |
| `wiki/` | These pages, mirrored to the GitHub wiki |

## Architecture

- `Game` is the pure engine: procedural rooms/corridors/doors/traps/fountains,
  Bresenham raycast `has_los()` fog of war, tiered equipment, potions/scrolls,
  9-species monster AI with last-seen tracking, Amulet win condition, and
  permadeath. It does no terminal I/O so it is 100% unit-testable headlessly.
- `Game.render_cells()` returns rows of `(glyph, style)`; `Game.render()` and
  `rogue()` both draw from it for consistent visuals and accessibility.
- `HighScoreBoard` persists the top 10 runs locally as JSON under
  `$XDG_DATA_HOME/omarchy-rogue/scores.json` (default:
  `~/.local/share/omarchy-rogue/scores.json`). `--demo`, `--selftest`,
  and `--no-save` never write scores.
- `should_colour()` centralises colour policy (`--no-colour`, `--colour`,
  `NO_COLOR`, `TERM=dumb`, TTY).

## Running checks

```sh
python3 -m unittest discover -s tests -v   # full test suite
python3 omarchy_rogue.py --selftest        # built-in 12 sanity checks
python3 omarchy_rogue.py --demo --seed 42  # headless scripted playthrough
python3 -m py_compile omarchy_rogue.py     # syntax check
```

## Contributing

See `CONTRIBUTING.md`: standard library only, colour never carries information
alone, permadeath stays, engine stays I/O-free, and every change comes with
tests. Include a `--seed` in bug reports for exact reproducibility.
