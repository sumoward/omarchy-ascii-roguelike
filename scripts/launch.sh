#!/bin/sh
# Omarchy plugin launcher for ASCII Roguelike.
# Runs the game in the current terminal if there is one; otherwise opens
# the first available terminal emulator (Alacritty is Omarchy's default).
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
GAME="$SCRIPT_DIR/../omarchy_rogue.py"
PYTHON=${PYTHON:-python3}

if [ -t 0 ] && [ -t 1 ]; then
    exec "$PYTHON" "$GAME" "$@"
fi

# Headless / line-based modes need no terminal emulator.
for arg in "$@"; do
    case "$arg" in
        --demo|--selftest|-h|--help|--version|--mud|--scores)
            exec "$PYTHON" "$GAME" "$@" ;;
        --) break ;;
    esac
done

# No TTY (launched from a menu/plugin host): find a terminal emulator.
for term in alacritty foot kitty ghostty wezterm gnome-terminal konsole xterm; do
    if command -v "$term" >/dev/null 2>&1; then
        case "$term" in
            gnome-terminal) exec "$term" -- "$PYTHON" "$GAME" "$@" ;;
            wezterm)        exec "$term" start -- "$PYTHON" "$GAME" "$@" ;;
            *)              exec "$term" -e "$PYTHON" "$GAME" "$@" ;;
        esac
    fi
done

echo "ascii-roguelike: no terminal emulator found; run in a terminal:" >&2
echo "  $PYTHON $GAME" >&2
exit 1
