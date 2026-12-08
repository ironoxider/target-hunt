#!/usr/bin/env bash
# Builds a standalone version in dist/ that runs without Python (needs internet once).
cd "$(dirname "$0")" || exit 1
PY=python3
command -v python3 >/dev/null 2>&1 || PY=python
"$PY" tools/build_app.py
read -r -p "Press Enter to close." _
