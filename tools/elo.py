#!/usr/bin/env python3
"""Elo ratings for shuffled-team football. Usage: python elo.py matches.json

Expected input (a list, or {"matches": [...]}):
  {"match_date": "2026-01-06",
   "whites": ["A", ...], "colours": ["B", ...],
   "result": {"winner": "Whites" | "Colours" | "Draw"}}
"""
import json
import sys
from datetime import datetime

START, K = 1000, 32
SCORES = {"whites": 1.0, "colours": 0.0, "draw": 0.5}


def parse_date(text):
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            pass
    sys.exit(f"Unrecognised date: {text!r}")


def main(path):
    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)
    matches = data["matches"] if isinstance(data, dict) else data

    ratings, games = {}, {}
    for m in sorted(matches, key=lambda m: parse_date(m["match_date"])):
        result = str((m.get("result") or {}).get("winner")).strip().lower()
        if result not in SCORES:
            print(f"Skipped {m['match_date']}: winner {result!r}", file=sys.stderr)
            continue

        whites, colours = m["whites"], m["colours"]
        avg_w = sum(ratings.get(p, START) for p in whites) / len(whites)
        avg_c = sum(ratings.get(p, START) for p in colours) / len(colours)
        expected = 1 / (1 + 10 ** ((avg_c - avg_w) / 400))
        change = K * (SCORES[result] - expected)

        for team, delta in ((whites, change), (colours, -change)):
            for p in team:
                ratings[p] = ratings.get(p, START) + delta
                games[p] = games.get(p, 0) + 1

    print(f"{'Player':<20}{'Elo':>6}{'Games':>7}")
    for p in sorted(ratings, key=ratings.get, reverse=True):
        print(f"{p:<20}{ratings[p]:>6.0f}{games[p]:>7}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
