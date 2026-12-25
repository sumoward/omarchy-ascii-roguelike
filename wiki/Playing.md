# Playing

## The quest

Descend through procedurally generated dungeons of rooms, corridors, closed
doors (`+`), hidden traps (`^`), and healing springs (`~`). On **Depth 10**,
claim the **Amulet of Omarchy (`"`)**, then climb back up the stairs (`<`) to
Depth 1 and ascend into daylight for a **Grand Victory** (+2,000 bonus score) —
or keep descending deeper for endless glory. Death is permanent: no saves, no
reloads, just your entry in the local Hall of Fame.

## Line-of-sight fog of war

True Bresenham raycast line-of-sight hides everything behind solid walls (`#`)
and closed doors (`+`). Walk into a closed door to push it open (`/`). Terrain
you have seen stays dimmed on the map, while monsters and loot are shown only
when currently in sight. A **scroll of mapping (`?`)** reveals the entire level
and every hidden trap on it.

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
attacking, waiting, drinking, and reading all give monsters a turn. You also
regenerate +1 HP naturally every 8 turns if you have not recently been hit.
At full HP, `p` uses a strength potion if available and otherwise saves your
healing potions. Mapping scrolls activate on pickup.

Fullscreen play pauses if the terminal is smaller than 60 columns × 30 rows.
Use Up/Down to scroll in overlays and any other key to return.

### MUD mode (`--mud`)

Typed commands: `look` (`l`), `map`, `north`/`south`/`east`/`west`
(`n`/`s`/`e`/`w`), `ne`/`nw`/`se`/`sw`, `attack` (`a`), `down` (`>`),
`up` (`<`), `drink` (`p`), `read [scroll]` (`r [scroll]`), `rest`, `wait` (`.`),
`inventory` (`i`), `score`, `scores`, `help` (`?`), `quit` (`q`).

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
| `)` | Weapons (`dagger` → `short sword` → `long sword` → `battle axe` → `runeblade`) | Auto-equips upgrades (+1 to +8 Atk); weaker finds salvage for gold |
| `[` | Armour (`leather` → `chain mail` → `plate mail` → `dragon scale`) | Auto-equips upgrades (+1 to +6 Def, +4 to +16 Max HP) |
| `!` | Potions | `healing` (+10 HP), `greater healing` (+22 HP), `strength` (+1 permanent Atk) |
| `?` | Scrolls | `mapping` (reveals floor & traps), `teleportation`, `fireball` (blasts visible foes) |
| `$` | Gold | Adds to score |
| `~` | Healing spring | Walk onto it to heal +6 HP once |
| `"` | Amulet of Omarchy | Found on Depth 10; carry back up to Depth 1 to win |

## Tactics

- Fight in doorways (`/`), where only one or two enemies can press you at once.
- Drink potions *before* dropping low — drinking takes a turn.
- Keep a **scroll of teleportation** for emergency escapes from dragons or trolls.
- Use `R` in cleared rooms to heal safely between fights.

## Colour, accessibility & Hall of Fame

Colours are on by default in a terminal and off automatically when output is
piped, `TERM=dumb`, `NO_COLOR` is set, or `--no-colour` is passed. Completed
runs are saved locally to `$XDG_DATA_HOME/omarchy-rogue/scores.json` (default:
`~/.local/share/omarchy-rogue/scores.json`). View them via `H` or `--scores`;
disable recording with `--no-save`.
