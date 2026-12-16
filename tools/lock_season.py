"""Lock a season so that its data cannot change by accident, or unlock it.

Usage (from any folder):
    python tools/lock_season.py 2026            lock the season
    python tools/lock_season.py 2026 --unlock   unlock it (to fix a mistake on purpose)

A locked season has "locked": true and a "lock_checksum" in its matches.json. The checksum covers the
matches and adjustments.json. The data checks (and so the build and the tests) fail if either file changes.
The local server refuses to add matches to a locked season, and the Add tab asks for a date in a later year.
Lock a season only after you have checked its data. The command checks the data first.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_data  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('season')
    ap.add_argument('--unlock', action='store_true')
    a = ap.parse_args()
    path = validate_data.season_dir(a.season) / 'matches.json'
    if not path.is_file():
        sys.exit('No data found for season %s.' % a.season)
    doc = json.loads(path.read_text(encoding='utf-8'))
    if a.unlock:
        if not doc.pop('locked', None):
            sys.exit('Season %s is not locked.' % a.season)
        doc.pop('lock_checksum', None)
        print('Season %s is unlocked. Lock it again when you finish.' % a.season)
    else:
        meta, matches = validate_data.load_season(a.season, path)
        adj = validate_data.load_adjustments(a.season)
        players = validate_data.load_players()
        errors, _ = validate_data.validate(meta, matches, players)
        errors += validate_data.check_adjustments(adj, a.season, matches, players)
        if errors:
            sys.exit('The data has errors, so it was not locked:\n' + '\n'.join(errors))
        doc = {'schema_version': doc['schema_version'], 'season': doc['season'], 'locked': True,
               'lock_checksum': validate_data.lock_checksum(matches, adj), 'matches': matches}
        print('Season %s is locked (%d matches).' % (a.season, len(matches)))
    path.write_text(json.dumps(doc, indent=4, ensure_ascii=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
