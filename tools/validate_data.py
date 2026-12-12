"""Load and check the match data.

Usage (from any folder):
    python tools/validate_data.py [--season 2026]

Prints every problem found. It exits with code 1 if there is an error, and 0 if there are only
warnings or nothing. The build (tools/build_site.py) runs the same checks and stops on an error.

Data format (version 2), data/seasons/<season>/matches.json:
    {"schema_version": 2, "season": 2026, "matches": [ {match}, ... ]}
A match has: team_sheet_date, match_date, whites, colours, result. It can also have notes (text).
result has: winner (Whites, Colours or Draw), whites_score, colours_score, raw_text, source.
source is "chat" (the result was posted in the chat), "inferred" (worked out from the league table)
or "manual" (typed in by a person, for example in the Add a game day tab).
The match date is unique, so it is also the id of the match.
"""
import argparse
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_VERSION = 2
WINNERS = ('Whites', 'Colours', 'Draw')
SOURCES = ('chat', 'inferred', 'manual')


def season_dir(season):
    return ROOT / 'data' / 'seasons' / str(season)


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def load_season(season='2026', path=None):
    """Return (meta, matches). meta has schema_version and season."""
    data = load_json(path or season_dir(season) / 'matches.json')
    if not isinstance(data, dict) or 'matches' not in data:
        raise ValueError('The match file must be an object with a "matches" list (format version 2).')
    return {'schema_version': data.get('schema_version'), 'season': data.get('season')}, data['matches']


def load_players(path=None):
    return load_json(path or ROOT / 'data' / 'players.json')['players']


def parse_date(s):
    try:
        return datetime.date.fromisoformat(s)
    except (TypeError, ValueError):
        return None


def validate(meta, matches, players=None):
    """Return (errors, warnings): two lists of text lines."""
    errors, warnings = [], []
    E, W = errors.append, warnings.append

    if meta.get('schema_version') != SCHEMA_VERSION:
        E('schema_version must be %d, found %r.' % (SCHEMA_VERSION, meta.get('schema_version')))
    season = meta.get('season')
    if not isinstance(season, int):
        E('season must be a whole number such as 2026.')
    known = None
    if players is not None:
        known = {}
        for p in players:
            for n in [p['name']] + list(p.get('aliases', [])):
                key = n.casefold()
                if key in known and known[key] != p['name']:
                    E('Player list: the name "%s" belongs to both "%s" and "%s".' % (n, known[key], p['name']))
                known[key] = p['name']
        names = {p['name'] for p in players}

    prev = None
    seen = set()
    for i, m in enumerate(matches):
        tag = 'Match %d (%s)' % (i + 1, m.get('match_date', 'no date') if isinstance(m, dict) else '?')
        if not isinstance(m, dict):
            E('%s: must be an object.' % tag)
            continue
        for k in ('team_sheet_date', 'match_date', 'whites', 'colours', 'result'):
            if k not in m:
                E('%s: missing "%s".' % (tag, k))
        if 'notes' in m and not isinstance(m['notes'], str):
            E('%s: notes must be text.' % tag)
        d = parse_date(m.get('match_date'))
        s = parse_date(m.get('team_sheet_date'))
        if d is None:
            E('%s: match_date must be a date like 2026-03-31.' % tag)
        else:
            if isinstance(season, int) and d.year != season:
                E('%s: the date is not in season %d.' % (tag, season))
            if d.weekday() != 1:
                W('%s: %s is not a Tuesday.' % (tag, d.strftime('%A')))
            if m['match_date'] in seen:
                E('%s: another match has the same date.' % tag)
            seen.add(m['match_date'])
            if prev is not None and m['match_date'] <= prev:
                E('%s: matches must be in date order, oldest first.' % tag)
            prev = m['match_date']
            if s is not None and s > d:
                E('%s: team_sheet_date is after match_date.' % tag)
        if m.get('team_sheet_date') is not None and s is None:
            E('%s: team_sheet_date must be a date like 2026-03-31.' % tag)

        teams = {}
        for side in ('whites', 'colours'):
            t = m.get(side)
            if not isinstance(t, list) or not t or not all(isinstance(x, str) and x for x in t):
                E('%s: %s must be a list of at least one player name.' % (tag, side))
                continue
            if len(set(t)) != len(t):
                E('%s: a player is listed twice in %s.' % (tag, side))
            teams[side] = t
            if known is not None:
                for x in t:
                    if x not in names:
                        if x.casefold() in known:
                            E('%s: "%s" is an alias. Use the name "%s".' % (tag, x, known[x.casefold()]))
                        else:
                            E('%s: "%s" is not in data/players.json. Add the player with tools/add_player.py.' % (tag, x))
        if len(teams) == 2:
            both = set(teams['whites']) & set(teams['colours'])
            if both:
                E('%s: on both teams: %s.' % (tag, ', '.join(sorted(both))))
            for side, t in teams.items():
                if not 3 <= len(t) <= 8:
                    W('%s: %s has %d players, which is unusual.' % (tag, side, len(t)))
            if abs(len(teams['whites']) - len(teams['colours'])) > 2:
                W('%s: the teams have very different sizes (%d v %d).' % (tag, len(teams['whites']), len(teams['colours'])))

        r = m.get('result')
        if not isinstance(r, dict):
            E('%s: result must be an object.' % tag)
            continue
        w = r.get('winner')
        if w not in WINNERS:
            E('%s: winner must be Whites, Colours or Draw.' % tag)
        if r.get('source') not in SOURCES:
            E('%s: result.source must be one of %s.' % (tag, ', '.join(SOURCES)))
        ws, cs = r.get('whites_score'), r.get('colours_score')
        if (ws is None) != (cs is None):
            E('%s: give both scores or neither.' % tag)
        elif ws is not None:
            if not all(isinstance(x, int) and not isinstance(x, bool) and x >= 0 for x in (ws, cs)):
                E('%s: scores must be whole numbers, 0 or more.' % tag)
            elif (w == 'Draw') != (ws == cs) or (w == 'Whites' and ws <= cs) or (w == 'Colours' and cs <= ws):
                E('%s: the score %s-%s does not agree with the winner "%s".' % (tag, ws, cs, w))
            if r.get('source') == 'inferred':
                E('%s: an inferred result cannot have a score.' % tag)
    return errors, warnings


def games_by_player(matches):
    g = {}
    for m in matches:
        for p in m['whites'] + m['colours']:
            g[p] = g.get(p, 0) + 1
    return g


def check_table(matches, rows):
    """Compare each player's games, wins and draws with Tony's table.
    Return a dict {name: (games_diff, wins_diff, draws_diff)} for the players that differ.
    A difference is the table value minus the match-data value."""
    s = {}
    for m in matches:
        w = m['result']['winner']
        for team, side in ((m['whites'], 'Whites'), (m['colours'], 'Colours')):
            for p in team:
                x = s.setdefault(p, [0, 0, 0])
                x[0] += 1
                if w == 'Draw':
                    x[2] += 1
                elif w == side:
                    x[1] += 1
    diffs = {}
    for r in rows:
        x = s.get(r['name'], [0, 0, 0])
        d = (r['played'] - x[0], r['won'] - x[1], r['drawn'] - x[2])
        if d != (0, 0, 0):
            diffs[r['name']] = d
    return diffs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--season', default='2026')
    a = ap.parse_args(argv)
    meta, matches = load_season(a.season)
    errors, warnings = validate(meta, matches, load_players())
    for w in warnings:
        print('warning:', w)
    for e in errors:
        print('ERROR:', e)
    print('%d matches checked: %d errors, %d warnings.' % (len(matches), len(errors), len(warnings)))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
