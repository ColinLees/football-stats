"""Build the Tuesday football site into dist/.

Usage (from any folder):
    python tools/build_site.py [--season 2026] [--data PATH] [--out PATH]

Reads the match data and the page templates in src/, and writes:
    dist/index.html               all tabs in one page (the main file)
    dist/league-table.html        single pages, each usable alone
    dist/teammate-heatmap.html
    dist/team-combinations.html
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


def is_inferred(m):
    return m['result'].get('source') == 'inferred'

# Tab order of the combined page: (label, pane id). f0, f1 and f2 are the three single pages.
TABS = [('Player league table', 'f0'), ('Title race', 'p-race'), ('Form and streaks', 'p-form'),
        ('Head to head', 'p-h2h'), ('Match predictor', 'p-pred'), ('Team picker', 'p-pick'),
        ('Teammate heat map', 'f1'), ('Team combinations', 'f2'),
        ('Add a game day', 'add'), ('Settings', 'p-set')]
PAGES = [('Player league table', 'league-table.html'),
         ('Teammate heat map', 'teammate-heatmap.html'),
         ('Team combinations', 'team-combinations.html')]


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


def compute(d):
    """Data for the heat map, the combinations page and the league table."""
    G = collections.Counter()
    for m in d:
        for p in m['whites'] + m['colours']:
            G[p] += 1
    players = [p for p, _ in sorted(G.items(), key=lambda x: (-x[1], x[0]))]
    reg = [p for p in players if G[p] >= 15]  # "regular" = 15 or more games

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

    combos = {}
    for k in (3, 4, 5):
        S = collections.defaultdict(lambda: [0, 0, 0])
        for m in d:
            w = m['result']['winner']
            for team, side in ((m['whites'], 'Whites'), (m['colours'], 'Colours')):
                r = sorted(p for p in team if p in reg)
                for c in itertools.combinations(r, k):
                    s = S[c]
                    s[0] += 1
                    if w == 'Draw':
                        s[2] += 1
                    elif w == side:
                        s[1] += 1
        t = sorted(S.items(), key=lambda x: (-x[1][0], -x[1][1], x[0]))[:10]
        combos[k] = [{'p': list(c), 'g': v[0], 'w': v[1], 'd': v[2]} for c, v in t]

    M = [[m['match_date'], m['result']['winner'][0], m['result']['whites_score'],
          m['result']['colours_score'], 1 if is_inferred(m) else 0,
          m['whites'], m['colours']] for m in d]
    return heat, combos, M


def build_pages(d):
    heat, combos, M = compute(d)
    n = len(d)
    inferred = sum(1 for m in d if is_inferred(m))

    def counts(s):  # the match counts in the page text
        s = re.sub(r'(\d+) of the \d+', lambda m: '%d of the %d' % (inferred, n), s)
        return re.sub(r'in 2026, \d+ matches', 'in 2026, %d matches' % n, s)

    league = patch(read(ROOT / 'src/pages/league-table.html'), r'(const M=)(\[.*?\])(;\nconst t=)',
                   json.dumps(M, separators=(',', ':'), ensure_ascii=False))
    heatmap = patch(read(ROOT / 'src/pages/teammate-heatmap.html'), r'(const D=)(\{.*?\})(;const P=)',
                    json.dumps(heat, separators=(',', ':')))
    comb = patch(read(ROOT / 'src/pages/team-combinations.html'), r"(const D=)(\{.*?\})(;let k=)",
                 json.dumps(combos, separators=(',', ':')))
    return [counts(league), counts(heatmap), counts(comb)]


def read_app_template():
    """The app page: the shell in index.template.html with app.css and the js/*.js files put in."""
    app = ROOT / 'src' / 'app'
    css = read(app / 'app.css')
    js = ''.join(read(f) for f in sorted((app / 'js').glob('*.js')))
    return read(app / 'index.template.html').replace('@@CSS@@', css).replace('@@JS@@', js)


def build_index(pages, d, meta, players):
    frames = ''.join('<iframe id="f%d" title="%s" srcdoc="%s"%s></iframe>\n' % (
        i, PAGES[i][0], html.escape(pages[i], quote=True), '' if i == 0 else ' hidden')
        for i in range(3))
    buttons = ''.join('<button role="tab" aria-selected="%s" data-pane="%s">%s</button>' % (
        'true' if i == 0 else 'false', pane, label) for i, (label, pane) in enumerate(TABS))
    def js(x):
        return json.dumps(x, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')
    base, info, names = js(d), js(meta), js([p['name'] for p in players])
    page = read_app_template()
    return page.replace('@@BUTTONS@@', buttons).replace('@@FRAMES@@', frames).replace('@@BASE@@', base).replace('@@META@@', info).replace('@@PLAYERS@@', names)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--season', default='2026')
    ap.add_argument('--data', help='match data file (default: data/seasons/<season>/matches.json)')
    ap.add_argument('--out', default=str(ROOT / 'dist'), help='output folder (default: dist)')
    a = ap.parse_args()
    data = Path(a.data) if a.data else ROOT / 'data' / 'seasons' / a.season / 'matches.json'
    meta, d = validate_data.load_season(a.season, data)
    players = validate_data.load_players()
    errors, warnings = validate_data.validate(meta, d, players)
    for w in warnings:
        print('warning:', w)
    if errors:
        for e in errors:
            print('ERROR:', e)
        sys.exit('Build stopped: the match data has %d error(s). Fix them, or run tools/validate_data.py.' % len(errors))
    pages = build_pages(d)
    out = Path(a.out)
    for (label, name), text in zip(PAGES, pages):
        write(out / name, text)
    write(out / 'index.html', build_index(pages, d, meta, players))
    print('Built %d matches from %s into %s' % (len(d), data, out))


if __name__ == '__main__':
    main()
