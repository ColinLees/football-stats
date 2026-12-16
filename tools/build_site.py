"""Build the Tuesday football site into dist/.

Usage (from any folder):
    python tools/build_site.py [--data-root PATH] [--out PATH]

Reads the match data of every season and the page templates in src/, and writes:
    dist/index.html               all tabs in one page, for the newest season (the main file)
    dist/league-table.html        single pages, each usable alone
    dist/teammate-heatmap.html
    dist/player-profile.html
    dist/<year>/...               the same files for each season (the newest season too)
The templates in src/ are never changed.
"""
import argparse
import collections
import html
import itertools
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_data  # noqa: E402


# Tab order of the combined page: (label, pane id). f0 to f3 are the four single pages.
TABS = [('Player league table', 'f0'), ('Title race', 'f3'),
        ('Match predictor', 'p-pred'), ('Team picker', 'p-pick'),
        ('Teammate heat map', 'f1'), ('Player profile', 'f2'),
        ('Add a game day', 'add'), ('Settings', 'p-set')]
PAGES = [('Player league table', 'league-table.html'),
         ('Teammate heat map', 'teammate-heatmap.html'),
         ('Player profile', 'player-profile.html'),
         ('Title race', 'title-race.html')]


def read(path):
    return Path(path).read_text(encoding='utf-8')


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def patch(page, pattern, new):
    """Replace the data constant between the two markers in the pattern."""
    out, n = re.subn(pattern, lambda m: m.group(1) + new + m.group(3), page, count=1, flags=re.S)
    if n != 1:
        sys.exit('Build stopped: data marker not found: ' + pattern[:40])
    return out


def regular_threshold(n):
    """Games needed to count as a regular: 15 of 44 matches, scaled to the season so far (at least 2)."""
    return max(2, int(n * 15 / 44 + 0.5))


def compute(d):
    """Data for the heat map and the league table."""
    G = collections.Counter()
    for m in d:
        for p in m['whites'] + m['colours']:
            G[p] += 1
    players = [p for p, _ in sorted(G.items(), key=lambda x: (-x[1], x[0]))]
    thr = regular_threshold(len(d))
    reg = [p for p in players if G[p] >= thr]  # "regular" = about a third of the season's games

    C = collections.Counter()
    for m in d:
        for team in (m['whites'], m['colours']):
            for a, b in itertools.combinations(sorted(team), 2):
                C[(a, b)] += 1
    idx = {p: i for i, p in enumerate(players)}
    mat = [[0] * len(players) for _ in players]
    for p in players:
        mat[idx[p]][idx[p]] = G[p]
    for (a, b), v in C.items():
        mat[idx[a]][idx[b]] = v
        mat[idx[b]][idx[a]] = v
    pairs = [(C[tuple(sorted((a, b)))], a, b) for a, b in itertools.combinations(reg, 2)]
    top = sorted(pairs, key=lambda x: (-x[0], x[1]))[:10]
    low = sorted(pairs, key=lambda x: (x[0], x[1]))[:10]
    heat = {'players': players, 'games': [G[p] for p in players], 'mat': mat, 'top': top, 'low': low}

    M = [[m['match_date'], m['result']['winner'][0], m['result']['whites_score'],
          m['result']['colours_score'], 0,
          m['whites'], m['colours']] for m in d]
    return heat, M


def season_text(s, season):
    return s.replace('@@YEAR@@', str(season))


def adjustments_for(adj, d):
    """What the pages need from adjustments.json: the match index it starts at and the player changes."""
    if not adj:
        return {'index': 10 ** 6, 'tt': {}, 'league_note': '', 'race_note': '', 'meta': None}
    index = next((i for i, m in enumerate(d) if m['match_date'] >= adj['from_date']), 10 ** 6)
    tt = {n: [v['wins'], v['draws']] for n, v in adj['players'].items()}
    meta = {'from_date': adj['from_date'], 'players': adj['players']}
    return {'index': index, 'tt': tt, 'league_note': adj.get('league_note', ''),
            'race_note': adj.get('race_note', ''), 'meta': meta}


def build_pages(d, season, adj=None):
    heat, M = compute(d)
    n = len(d)
    nreg = sum(1 for g in heat['games'] if g >= regular_threshold(n))
    a = adjustments_for(adj, d)

    def counts(s):  # the match counts in the page text
        thr = regular_threshold(n)
        s = re.sub(r'(\d+) players with \d+\+ games', lambda m: '%d players with %d+ games' % (nreg, thr), s)
        s = re.sub(r'\(\d+\+ games\)', '(%d+ games)' % thr, s)
        s = re.sub(r'in %s, \d+ matches' % season, 'in %s, %d matches' % (season, n), s)
        return s

    league = season_text(read(ROOT / 'src/pages/league-table.html'), season)
    league = patch(league, r'(const M=)(\[.*?\])(;\nconst t=)', json.dumps(M, separators=(',', ':'), ensure_ascii=False))
    league = patch(league, r'(const ADJ=)(\d+,TT=\{.*?\})(;\nfunction stand)',
                   '%d,TT=%s' % (a['index'], json.dumps(a['tt'], separators=(',', ':'), ensure_ascii=False)))
    league = league.replace('@@ADJNOTE@@', a['league_note'])
    heatmap = patch(season_text(read(ROOT / 'src/pages/teammate-heatmap.html'), season), r'(const D=)(\{.*?\})(;const P=)',
                    json.dumps(heat, separators=(',', ':')))
    profile = patch(season_text(read(ROOT / 'src/pages/player-profile.html'), season), r'(const M=)(\[.*?\])(;\nconst ADJ=)',
                    json.dumps(M, separators=(',', ':'), ensure_ascii=False))
    profile = patch(profile, r'(const ADJ=)(\d+,TT=\{.*?\})(;\n// <profile>)',
                    '%d,TT=%s' % (a['index'], json.dumps(a['tt'], separators=(',', ':'), ensure_ascii=False)))
    race = patch(season_text(read(ROOT / 'src/pages/title-race.html'), season), r'(const M=)(\[.*?\])(;\nconst ADJ=)',
                 json.dumps(M, separators=(',', ':'), ensure_ascii=False))
    race = patch(race, r'(const ADJ=)(\d+,TT=\{.*?\})(;\n// <race>)',
                 '%d,TT=%s' % (a['index'], json.dumps(a['tt'], separators=(',', ':'), ensure_ascii=False)))
    race = race.replace('@@ADJNOTE@@', a['race_note'])
    return [counts(league), counts(heatmap), counts(profile), counts(race)]


def read_app_template(season, adj=None, d=None):
    """The app page: the shell in index.template.html with app.css and the js/*.js files put in."""
    app = ROOT / 'src' / 'app'
    css = read(app / 'app.css')
    js = ''.join(read(f) for f in sorted((app / 'js').glob('*.js')))
    page = read(app / 'index.template.html').replace('@@CSS@@', css).replace('@@JS@@', js)
    return season_text(page, season)


def js_json(x):
    return json.dumps(x, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')


def build_index(pages, d, meta, players, season, adj, seasons):
    frames = ''.join('<iframe id="f%d" title="%s" srcdoc="%s"%s></iframe>\n' % (
        i, PAGES[i][0], html.escape(pages[i], quote=True), '' if i == 0 else ' hidden')
        for i in range(len(PAGES)))
    buttons = ''.join('<button role="tab" aria-selected="%s" data-pane="%s">%s</button>' % (
        'true' if i == 0 else 'false', pane, label) for i, (label, pane) in enumerate(TABS))
    meta = {k: v for k, v in meta.items() if k != 'lock_checksum'}
    meta['adjustments'] = adjustments_for(adj, d)['meta']
    page = read_app_template(season, adj, d)
    return (page.replace('@@BUTTONS@@', buttons).replace('@@FRAMES@@', frames).replace('@@BASE@@', js_json(d))
            .replace('@@META@@', js_json(meta)).replace('@@PLAYERS@@', js_json([p['name'] for p in players]))
            .replace('@@SEASONS@@', js_json(seasons)))


def season_links(years, latest, current, at_root, upcoming=()):
    """Menu entries (year and link) for the page of season `current`. The page is in the dist root when at_root is true.
    A season in `upcoming` has no matches yet."""
    def href(y):
        if at_root:
            return 'index.html' if y == latest else '%s/index.html' % y
        return '../index.html' if y == latest else ('index.html' if y == current else '../%s/index.html' % y)
    return [dict({'year': int(y), 'href': href(y)}, **({'upcoming': True} if y in upcoming else {})) for y in sorted(years, reverse=True)]


UPCOMING_STYLE = (':root{--bg:#fafaf8;--fg:#1d1d1b;--mut:#6b6b66;--bd:#dcdcd6;--h:15,110,86;--card:#fff}'
                  '@media (prefers-color-scheme:dark){:root{--bg:#161615;--fg:#ececE8;--mut:#9a9a93;--bd:#35352f;--h:80,200,160;--card:#1f1f1d}}'
                  'body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif;'
                  'padding:20px 16px 40px;max-width:1100px;margin-inline:auto}h1{font-size:22px;margin:0 0 4px}p.s{color:var(--mut);margin:0 0 14px}'
                  '.up{border:1px solid var(--bd);border-radius:10px;background:var(--card);padding:16px;box-shadow:inset 0 3px 0 rgb(var(--h));max-width:560px}'
                  '.up b{font-size:17px}.up p{margin:8px 0 0}a{color:rgb(var(--h))}')


def upcoming_page(season, latest, title):
    """A page for a season with no matches yet. It says that the season is coming and links to the newest season."""
    return ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>%s %s</title>'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
            '<style>%s</style></head><body>'
            '<h1>%s</h1><p class="s">Tuesday football, %s season.</p>'
            '<div class="up"><b>The %s season has not started yet.</b>'
            '<p>No match has been played. This page will show the %s statistics after the first match.</p>'
            '<p><a href="../index.html">See the %s season</a></p></div></body></html>\n'
            % (html.escape(title), season, UPCOMING_STYLE, html.escape(title), season, season, season, latest))


def load_checked(season, players):
    meta, d = validate_data.load_season(season)
    adj = validate_data.load_adjustments(season)
    errors, warnings = validate_data.validate(meta, d, players)
    errors += validate_data.check_adjustments(adj, season, d, players)
    errors += validate_data.check_lock(season, meta, d, adj)
    if meta.get('season') != int(season):
        errors.append('The file says season %r but the folder is %s.' % (meta.get('season'), season))
    for w in warnings:
        print('warning (%s):' % season, w)
    if errors:
        for e in errors:
            print('ERROR (%s):' % season, e)
        sys.exit('Build stopped: the %s data has %d error(s). Fix them, or run tools/validate_data.py.' % (season, len(errors)))
    return meta, d, adj


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--data-root', help='data folder (default: data)')
    ap.add_argument('--out', default=str(ROOT / 'dist'), help='output folder (default: dist)')
    a = ap.parse_args()
    if a.data_root:
        validate_data.DATA = Path(a.data_root)
    players = validate_data.load_players()
    loaded, upcoming = {}, []
    for season in validate_data.list_seasons():
        meta, d, adj = load_checked(season, players)
        if not d:  # no matches yet: the season gets an "upcoming" page
            upcoming.append(season)
            continue
        loaded[season] = (meta, d, adj)
    if not loaded:
        sys.exit('No season with matches was found in %s.' % (validate_data.DATA / 'seasons'))
    years = sorted(loaded)
    latest = years[-1]  # the newest season that has matches; it is also the main page
    menu = sorted(years + upcoming)
    out = Path(a.out)
    for season in years:
        meta, d, adj = loaded[season]
        pages = build_pages(d, season, adj)
        (out / season / '.upcoming').unlink(missing_ok=True)  # the season has matches now
        folders = [(out / season, False)] + ([(out, True)] if season == latest else [])
        for folder, at_root in folders:
            for (label, name), text in zip(PAGES, pages):
                write(folder / name, text)
            write(folder / 'index.html', build_index(pages, d, meta, players, season, adj,
                                                    season_links(menu, latest, season, at_root, upcoming)))
        print('Built season %s: %d matches%s' % (season, len(d), ' (newest, also in the main folder)' if season == latest else ''))
    for season in upcoming:
        for label, name in PAGES:
            write(out / season / name, upcoming_page(season, latest, label))
        write(out / season / 'index.html', upcoming_page(season, latest, 'Tuesday football'))
        write(out / season / '.upcoming', '')
        print('Built season %s: upcoming (no matches yet)' % season)
    print('Output folder:', out)


if __name__ == '__main__':
    main()
