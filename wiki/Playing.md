# Playing

## The quest

Descend through procedurally generated dungeons of rooms, corridors, closed
doors (`+`), hidden traps (`^`), and healing springs (`~`). On **Depth 10 or
deeper**, claim the **Amulet of Omarchy (`"`)**, then climb back up the
stairs (`<`) to Depth 1 and ascend into daylight for a **Grand Victory**.
The Amulet is worth 2,000 bonus points if you escape and 500 if you carry
it without escaping. You can also keep descending. Each stair trip
generates a fresh floor, so the way back up won't retrace your route.
Death is permanent: no saves or reloads.

## Line-of-sight fog of war

True Bresenham raycast line-of-sight hides everything behind solid walls (`#`)
and closed doors (`+`). Bump a closed door to push it open (`/`), then move
again to step through. Terrain you have seen stays on the map, while
monsters and loot are shown only when currently in sight. A **scroll of
mapping (`?`)** reveals the entire level and every hidden trap on it.

## Controls

### Rogue mode (curses)

| Key | Action |
| --- | --- |
| `h` `j` `k` `l` / arrows | Move left / down / up / right |
| `y` `u` `b` `n` | Diagonals NW / NE / SW / SE |
| move into `+` or monster | Open door / attack monster |
| `.` | Wait a turn |
| `R` | Rest up to 10 turns until healed (stops immediately if a monster appears) |
| `>` / `<` | Descend / ascend stairs |
| `p` | Drink a potion (healing, greater healing, or strength) |
| `r` | Read a scroll (teleportation or fireball) |
| `i` | Inventory & equipment overlay |
| `m` | Recent message log overlay |
| `H` | Hall of Fame overlay (top 10 local runs) |
| `?` | Help overlay |
| `q` / `Esc` | Quit |

Blocked moves (walking into stone) cost no turn. Moving, opening doors,
attacking, waiting, and using a potion or scroll give monsters a turn.
You regain 1 HP on every eighth turn if you have gone at least eight turns
without taking damage. When injured, `p` prefers greater healing, then
healing, then strength. At full HP it uses strength if available; otherwise
it saves your healing potions without spending a turn. Mapping scrolls
activate on pickup.

Fullscreen play pauses below 60 columns × 30 rows and closes any open
overlay. Resize to resume, or press `q` / `Esc` to quit. Use Up/Down to
scroll an overlay when its contents don't fit and any other key to return.
If the contents fit, any key returns. The message log opens at its newest
entries.

### MUD mode (`--mud`)

Typed commands: `look` (`l`, map plus a description), `map`,
`north`/`south`/`east`/`west` (`n`/`s`/`e`/`w`), `ne`/`nw`/`se`/`sw`,
`attack` (`a`), `down` (`>`),
`up` (`<`), `drink` (`p`), `read [scroll]` (`r [scroll]`), `rest`, `wait` (`.`),
`inventory` (`i`), `score`, `scores`, `help` (`?`), `quit` (`q`).

Use `read` to use the first scroll in your pack, or `read teleport` to
match part of a name. An unmatched name uses no scroll and spends no turn.

## Monsters

| Glyph | Monster | Notes |
| --- | --- | --- |
| `r` | Rat | Weak, common on early depths |
| `b` | Giant bat | Flutters erratically when alerted |
| `g` | Goblin | Scrappy early-depth fighter |
| `k` | Kobold | Tougher corridor hunter |
| `s` | Skeleton | Sturdy mid-depth undead |
| `o` | Orc | Hits hard; bring upgraded weapons |
| `w` | Wraith | Dangerous deep-dungeon spirit |
| `T` | Troll | Regenerates +1 HP every 3 turns |
| `D` | Dragon | Boss monster that breathes fire at short range |

Monsters attack both orthogonally and diagonally, and remember your last seen
position briefly to pursue you around corners.

## Equipment & Loot

| Glyph | Item | Effect |
| --- | --- | --- |
| `)` | Weapons (`dagger` → `short sword` → `long sword` → `battle axe` → `runeblade`) | Auto-equips upgrades (+1 to +8 Atk); weaker or equal finds salvage for gold |
| `[` | Armour (`leather` → `chain mail` → `plate mail` → `dragon scale`) | Auto-equips upgrades (+1 to +6 Def, +4 to +16 Max HP); weaker or equal finds salvage for gold |
| `!` | Potions | `healing` (+10 HP), `greater healing` (+22 HP), `strength` (+1 permanent Atk) |
| `?` | Scrolls | `mapping` (reveals floor & traps), `teleportation`, `fireball` (blasts visible foes) |
| `$` | Gold | Adds to score |
| `~` | Healing spring | Walk onto it to heal +6 HP once |
| `"` | Amulet of Omarchy | Found on Depth 10 or deeper; ascend out of Depth 1 with it to win |

## Tactics

- Fight in doorways (`/`), where only one or two enemies can press you at once.
- Drink potions *before* dropping low — drinking takes a turn.
- Keep a **scroll of teleportation** for emergency escapes from dragons or trolls.
- Use `R` in cleared rooms to heal safely between fights.

## Colour, accessibility & Hall of Fame

Use `--mud --no-colour` for line-based, monochrome play. By default colour
is off when output is not a TTY, `TERM=dumb`, or `NO_COLOR` is set.
`--colour` overrides those defaults, but `--no-colour` takes precedence.

The Hall of Fame keeps the top 10 local runs, including runs you quit
after at least one turn. Higher scores rank first; ties favour fewer
turns. Scores go to `$XDG_DATA_HOME/omarchy-rogue/scores.json` if
`XDG_DATA_HOME` is absolute, or `~/.local/share/omarchy-rogue/scores.json`
otherwise. View them with `H` in curses, `scores` in MUD, or the
`--scores` CLI flag. Use `--no-save` to skip recording a run.
