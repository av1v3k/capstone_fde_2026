#!/bin/bash
# Double-click this file (macOS) or run ./start.command to start the API and open the control page.
# Everything else (data, training, runs, monitoring, tests) is done from the page.
cd "$(dirname "$0")" || exit 1
if [ ! -x .venv/bin/python ]; then echo "No .venv found. Follow 'Setup' in README.md first."; read -r -p "Press Enter to close"; exit 1; fi
if [ ! -f .env ]; then echo "No .env found. Copy .env.example to .env and add a model key."; read -r -p "Press Enter to close"; exit 1; fi
set -a; source .env; set +a
( sleep 4; open "http://127.0.0.1:8000/ui/" ) &
exec .venv/bin/python -m src.api
