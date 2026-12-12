"""Make the folder that GitHub Pages publishes: public/

Usage (after python tools/build_site.py):
    python tools/make_public_site.py

Only the league table and the teammate heat map are public. They hold no chat text and no notes.
The combined page (dist/index.html) holds the full match data, so it is never published.
"""
import html
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = [
    ('league-table.html', 'Player league table', 'Points, wins and draws for each player, match by match.'),
    ('teammate-heatmap.html', 'Teammate heat map', 'How often each pair of players shared a team.'),
]
# Same colours as the two pages, so the home page and the menu bar match them.
THEME = (':root{--bg:#fafaf8;--fg:#1d1d1b;--mut:#6b6b66;--bd:#dcdcd6;--h:15,110,86;--card:#fff}'
         '@media (prefers-color-scheme:dark){:root{--bg:#161615;--fg:#ececE8;--mut:#9a9a93;--bd:#35352f;--h:80,200,160;--card:#1f1f1d}}'
         'body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif;'
         'padding:20px 16px 40px;max-width:1100px;margin-inline:auto}'
         'h1{font-size:22px;margin:0 0 4px}p.s{color:var(--mut);margin:0 0 14px}')
HOME_STYLE = ('.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin-top:16px}'
              '.card{display:flex;flex-direction:column;gap:4px;padding:14px 16px;border:1px solid var(--bd);border-radius:10px;'
              'background:var(--card);color:var(--fg);text-decoration:none;box-shadow:inset 0 3px 0 rgb(var(--h))}'
              '.card span{color:var(--mut);font-size:14px}.card:hover,.card:focus-visible{border-color:rgb(var(--h))}')
NAV_STYLE = ('<style>.site-nav{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 14px;padding:0;'
             'font:14px system-ui,-apple-system,"Segoe UI",sans-serif}'
             '.site-nav a{color:var(--mut);text-decoration:none;border:1px solid var(--bd);border-radius:8px;padding:6px 12px;background:var(--card)}'
             '.site-nav a:hover{color:var(--fg)}.site-nav a[aria-current=page]{color:var(--fg);font-weight:600;box-shadow:inset 0 -3px 0 rgb(var(--h))}</style>')
BANNED = ('raw_text', 'team_sheet_date', 'Revised on the day')


def nav(current):
    """Menu bar: home and each public page. The bar marks the page you are on."""
    links = [('index.html', 'Home')] + [(n, t) for n, t, _ in PAGES]
    return '<nav class="site-nav" aria-label="Site">' + ''.join(
        '<a href="%s"%s>%s</a>' % (n, ' aria-current="page"' if n == current else '', html.escape(t)) for n, t in links) + '</nav>'


def main():
    dist, out = ROOT / 'dist', ROOT / 'public'
    for name, _, _ in PAGES:
        if not (dist / name).exists():
            sys.exit('Missing dist/%s. Run python tools/build_site.py first.' % name)
        text = (dist / name).read_text(encoding='utf-8')
        for word in BANNED:
            if word in text:
                sys.exit('Stopped: dist/%s contains "%s". It must not be published.' % (name, word))
    if out.exists():
        shutil.rmtree(out)
    out.mkdir()
    for name, _, _ in PAGES:
        shutil.copy(dist / name, out / name)
    for name, _, _ in PAGES:
        text = (out / name).read_text(encoding='utf-8')
        if text.count('</head><body>') != 1:
            sys.exit('Stopped: dist/%s has an unexpected layout.' % name)
        text = text.replace('</head><body>', NAV_STYLE + '</head><body>' + nav(name), 1)
        (out / name).write_text(text, encoding='utf-8')
    cards = ''.join('<a class="card" href="%s"><b>%s</b><span>%s</span></a>' % (n, html.escape(t), html.escape(d))
                    for n, t, d in PAGES)
    (out / 'index.html').write_text(
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Tuesday football</title>'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<style>' + THEME + HOME_STYLE + '</style></head><body>'
        '<h1>Tuesday football</h1><p class="s">Whites v Colours, every Tuesday. Statistics for 2026.</p>'
        '<div class="cards">' + cards + '</div></body></html>\n', encoding='utf-8')
    (out / '.nojekyll').write_text('', encoding='utf-8')
    print('Wrote', out, 'with', len(PAGES) + 1, 'pages')


if __name__ == '__main__':
    main()
