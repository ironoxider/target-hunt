#!/usr/bin/env bash
# Run to play (on a Mac, double-click Play.command instead). The first run sets up a private
# Python environment in .venv and installs pygame into it (needs internet once).
cd "$(dirname "$0")" || exit 1

if [ ! -f .venv/installed.txt ]; then
    PY=""
    for candidate in python3 python; do
        if command -v "$candidate" >/dev/null 2>&1 &&
           "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' 2>/dev/null; then
            PY="$candidate"; break
        fi
    done
    if [ -z "$PY" ]; then
        echo "Python 3 was not found. Install it from https://www.python.org/downloads/ and run this again."
        read -r -p "Press Enter to close." _; exit 1
    fi
    echo "First run: setting up the game. This takes a minute..."
    if [ ! -x .venv/bin/python ]; then
        if ! "$PY" -m venv .venv >/dev/null 2>&1; then
            rm -rf .venv
            # Debian, Ubuntu and Chromebook Linux leave out Python's "venv" part by default.
            if command -v apt-get >/dev/null 2>&1; then
                echo
                echo "Python needs one extra system package (python3-venv) to set up the game."
                read -r -p "Install it now? You may be asked for your password. [Y/n] " answer
                case "$answer" in
                    [Nn]*) ;;
                    *) sudo apt-get update && sudo apt-get install -y python3-venv ;;
                esac
            fi
            if ! "$PY" -m venv .venv; then
                rm -rf .venv
                echo "Could not create a Python environment."
                echo "On Debian/Ubuntu/Chromebook Linux, run:  sudo apt install python3-venv"
                read -r -p "Press Enter to close." _; exit 1
            fi
        fi
    fi
    .venv/bin/python -m pip install --upgrade pip >/dev/null
    if ! .venv/bin/python -m pip install -r requirements.txt; then
        echo "Setup failed. Check the internet connection and try again."
        read -r -p "Press Enter to close." _; exit 1
    fi
    echo done > .venv/installed.txt
fi

exec .venv/bin/python main.py "$@"
