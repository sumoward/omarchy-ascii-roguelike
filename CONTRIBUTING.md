# Contributing

Thanks for your interest in Omarchy ASCII Roguelike. Small, focused
contributions are very welcome.

## Ground rules

- **Standard library only.** No third-party dependencies, ever — the game
  must run anywhere Python 3.10+ runs.
- **Colour is decorative.** Never convey information by colour alone; every
  entity needs a distinct glyph and text feedback (see ACCESSIBILITY.md).
- **Permadeath stays.** No saves, checkpoints or resurrection mechanics.
- Keep the engine (`Game`) free of I/O so it stays unit-testable headless;
  front-ends (curses, MUD) render and read input only.

## Getting started

```sh
git clone https://github.com/sumoward/omarchy-ascii-roguelike.git
cd omarchy-ascii-roguelike
python3 omarchy_rogue.py --demo --seed 42
python3 -m unittest discover -s tests -v
```

## Making a change

1. Open an issue first for anything larger than a bug fix, so we can agree
   on the shape of it.
2. Branch from `master`, make your change, and add or update tests in
   `tests/test_omarchy_rogue.py`.
3. Run the full suite plus `python3 omarchy_rogue.py --selftest`.
   Use `--seed` to reproduce dungeon-specific bugs deterministically and
   include the seed in your report.
4. Update `CHANGELOG.md` under "Unreleased" and the wiki if behaviour
   changes.
5. Open a pull request using the template; CI (Python 3.10–3.13) must pass.

## Style

- Follow the existing code style: clear names, docstrings on public
  functions, comments explaining *why* rather than *what*.
- Keep lines reasonably short and the single-file layout intact unless
  there is a compelling reason to split.

## Reporting bugs

Use the bug-report issue template. Include your Python version, terminal,
the exact command, and a `--seed` that reproduces the problem if you can.
