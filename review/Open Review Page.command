#!/bin/zsh
# Double-click to open the clip review page. Close this window to stop it.
cd "$(dirname "$0")/.."
(sleep 1 && open "http://127.0.0.1:8765") &
python3 scripts/review-server.py
