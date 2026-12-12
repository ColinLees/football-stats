"""Add a new player to data/players.json.

Usage (from any folder):
    python tools/add_player.py "Name" [--alias "Other spelling"] [--note "Text"] [--inactive]

Use it before you save a match that has a new player, or the build stops with
"is not in data/players.json".
"""
import argparse
import json
import sys
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / 'data' / 'players.json'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('name')
    ap.add_argument('--alias', action='append', default=[], help='another spelling of the name (can be repeated)')
    ap.add_argument('--note', default='')
    ap.add_argument('--inactive', action='store_true', help='mark the player as not active')
    a = ap.parse_args(argv)
    data = json.loads(PATH.read_text(encoding='utf-8'))
    used = {}
    for p in data['players']:
        for n in [p['name']] + p.get('aliases', []):
            used[n.casefold()] = p['name']
    name = ' '.join(a.name.split())
    for n in [name] + a.alias:
        if n.casefold() in used:
            sys.exit('Stopped: "%s" is already used by the player "%s".' % (n, used[n.casefold()]))
    entry = {'name': name, 'aliases': a.alias, 'active': not a.inactive}
    if a.note:
        entry['note'] = a.note
    data['players'].append(entry)
    PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('Added "%s". The list now has %d players.' % (name, len(data['players'])))


if __name__ == '__main__':
    main()
