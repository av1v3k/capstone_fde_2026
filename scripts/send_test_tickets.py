"""Send tickets to the running API so the dashboard has something to show.

Usage: python -m scripts.send_test_tickets --tickets <development_tickets.json> --n 16 --gap 15
"""
import argparse
import json
import time
from pathlib import Path

import requests

ap = argparse.ArgumentParser()
ap.add_argument("--tickets", required=True)
ap.add_argument("--n", type=int, default=16)
ap.add_argument("--gap", type=float, default=15, help="seconds between tickets (keeps inside Groq's free limit)")
ap.add_argument("--url", default="http://127.0.0.1:8000/tickets")

if __name__ == "__main__":
    a = ap.parse_args()
    for t in json.loads(Path(a.tickets).read_text())[:a.n]:
        r = requests.post(a.url, json=t, timeout=180)
        r.raise_for_status()
        print(t["ticket_id"], t["channel"], r.json()["decision"]["action"], flush=True)
        time.sleep(a.gap)
