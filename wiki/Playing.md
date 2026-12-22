# Playing

## The goal

Descend. Each depth is a fresh procedurally generated dungeon of rooms and
corridors. Find the stairs `>`, stand on them, and go down (`>` key, or
`down` in MUD mode). Every depth has more monsters, and stronger species
join the pack. There is no final depth and no winning — only how deep you
get, how much gold you grab, and your final score when permadeath claims
you. There are no saves.

## Fog of war

You can only see a short radius around `@`. Terrain you have seen before
stays on the map dimmed, but monsters and loot are only shown while they
are actually in sight — a remembered corridor may not be empty any more.
A scroll of mapping `?` reveals the whole level's terrain.

## Controls

### Rogue mode

| Key | Action |
| --- | --- |
| `h` `j` `k` `l` / arrows | Move left / down / up / right |
| `y` `u` `b` `n` | Diagonals NW / NE / SW / SE |
| move into a monster | Attack it |
| `.` | Wait a turn |
| `>` | Descend stairs |
| `p` | Drink a healing potion (+10 HP, takes a turn) |
| `i` | Inventory and score |
| `?` | Help |
| `q` / `Esc` | Quit |

Blocked moves (walking into a wall) cost no turn, so bumping around is
safe. Everything else — moving, attacking, waiting, drinking — gives the
monsters a turn.

### MUD mode (`--mud`)

Typed commands: `look`, `map`, `north`/`south`/`east`/`west` (`n`/`s`/`e`/`w`),
`ne`/`nw`/`se`/`sw`, `attack`, `down`, `drink`, `inventory`, `score`,
`wait`, `help`, `quit`. `look` also prints a text description of your
position, health, nearby monsters and inventory — handy with a screen
reader.

## Monsters

| Glyph | Monster | Notes |
| --- | --- | --- |
| `r` | Rat | Weak, common on depth 1 |
| `g` | Goblin | A fair fight early on |
| `o` | Orc | Hits hard; bring a sword |
| `T` | Troll | Big bag of hit points |
| `D` | Dragon | Run, unless you are very well equipped |

Monsters wander towards you when you come within a few cells and attack
when adjacent. Killing them earns XP; levelling up fully heals you and
raises attack and max HP.

## Loot

| Glyph | Item | Effect |
| --- | --- | --- |
| `!` | Healing potion | Carried; drink with `p` for +10 HP |
| `$` | Gold | Score |
| `)` | Short sword | Attack +2, immediately |
| `[` | Leather armour | Max HP +4 and defence +1, immediately |
| `?` | Scroll of mapping | Reveals the whole level |

## Tactics

- Fight in doorways and corridors so only one monster can reach you.
- Drink potions *before* you are nearly dead — drinking takes a turn and
  monsters hit you while you do it.
- You do not have to kill everything. The stairs are the objective; a
  dragon guarding a corridor is a sign to find another corridor.
- Diagonal movement (`yubn`) is a full move — use it to break contact.

## Colour and accessibility

Colours are on by default in a terminal and off automatically when output
is piped, `TERM=dumb`, `NO_COLOR` is set, or you pass `--no-colour`.
`--colour` forces them on. Colour never carries information on its own:
glyphs, the status line and the message log say everything in text. See
`ACCESSIBILITY.md` in the repository.

## Seeds

`--seed N` makes the dungeon and combat deterministic — the same seed
always gives the same game. Share a seed to challenge a friend to the same
dungeon, and include it in bug reports.
