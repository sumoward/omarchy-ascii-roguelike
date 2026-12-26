# Accessibility

Omarchy ASCII Roguelike is designed so that **colour is never the only way
information is conveyed**, and so the whole game can be played as plain
text.

## No colour-only information

- Every entity has a unique ASCII glyph: `@` you, `#` wall, `.` floor,
  `>` stairs, `!` potion, `$` gold, `)` sword, `[` armour, `?` scroll,
  and `r`/`g`/`o`/`T`/`D` for monsters. Colour only reinforces the glyph.
- Health, depth, gold, potions and turn are numbers in the status line,
  not just a coloured bar. Low health turns the status line red *and* the
  HP figure itself tells the story.
- Combat, pickups, level-ups and death are all described in the message
  log in words ("The goblin hits you for 1", "Picked up 17 gold").

## Turning colour off

Colour is disabled when:

- you pass `--no-colour` (or `--no-color`),
- the `NO_COLOR` environment variable is set, per
  [no-color.org](https://no-color.org),
- output is not a TTY (piped, redirected, captured), or
- `TERM=dumb`.

`--colour` overrides the environment and TTY defaults (for example, in a
pipe), but not `--no-colour`. In monochrome, unseen cells remain blank
and monsters and loot only appear when in sight. In plain-text MUD
maps, visible and remembered terrain use the same glyphs with no dimming.

## Screen readers and plain terminals

MUD mode (`python3 omarchy_rogue.py --mud`) is entirely line-based: typed
commands (`look`, `north`, `attack`, `drink`, `inventory`, `help`) and
plain-text replies, including a spoken-style description of your position,
health, nearby monsters and inventory. No cursor addressing, no colour
requirement, nothing that needs a graphical terminal.
MUD mode also starts automatically if fullscreen curses is not available,
including when input or output is redirected, `TERM` is unset, empty or
`dumb`, or terminal capabilities cannot be loaded.

## Keyboard

All input is keyboard-only, with both `hjkl` and arrow keys, `yubn`
diagonals, and single-key actions. There are no timed inputs, no mouse
requirement, and no key chords. Blocked moves cost no turn, so exploratory
key presses are forgiving.

Fullscreen play pauses below 60 columns × 30 rows and closes any open
overlay. Resize to resume, or press `q` or `Esc` to quit. Use Up/Down to
scroll an overlay when its contents don't fit and any other key to return.
If the contents fit, any key returns.

## Feedback

Accessibility problems are bugs. Please open an issue describing your
setup (terminal, screen reader, colour settings) and what got in the way.
