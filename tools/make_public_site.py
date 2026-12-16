"""Make the folder that GitHub Pages publishes: public/

Usage (after python tools/build_site.py):
    python tools/make_public_site.py

Only the league table and the teammate heat map are public. They hold no chat text and no notes.
The combined page (dist/index.html) holds the full match data, so it is never published.
Every season is published in its own folder (public/<year>/). The newest season is also in the main folder.
"""
import html
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = [
    ('league-table.html', 'Player league table', 'Points, wins and draws for each player, match by match.'),
    ('title-race.html', 'Title race', 'How each player\'s points and rank changed over the season.'),
    ('teammate-heatmap.html', 'Teammate heat map', 'How often each pair of players shared a team.'),
    ('player-profile.html', 'Player profile', 'A player\'s most regular team mates and head to head record.'),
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
             '.site-nav a:hover{color:var(--fg)}.site-nav .season{margin-left:auto;color:var(--mut);align-self:center}.site-nav select{font:inherit;color:var(--fg);background:var(--card);border:1px solid var(--bd);border-radius:6px;padding:3px 6px}.others a{margin-right:10px}.site-nav a[aria-current=page]{color:var(--fg);font-weight:600;box-shadow:inset 0 -3px 0 rgb(var(--h))}</style>')
BANNED = ('raw_text', 'team_sheet_date', 'Revised on the day')


def page_href(at_root, latest, current, year, name):
    """Link from a page of season `current` (in the main folder when at_root) to a page of season `year`."""
    if at_root:
        return name if year == latest else '%s/%s' % (year, name)
    return '../' + name if year == latest else ('../%s/%s' % (year, name) if year != current else name)


def nav(current_name, seasons, latest, current, at_root):
    """Menu bar: home, each public page, and the season menu. The bar marks the page you are on."""
    links = [('index.html', 'Home')] + [(n, t) for n, t, _ in PAGES]
    bar = ''.join('<a href="%s"%s>%s</a>' % (n, ' aria-current="page"' if n == current_name else '', html.escape(t))
                  for n, t in links)
    opts = ''.join('<option value="%s"%s>%s</option>' % (page_href(at_root, latest, current, y, current_name),
                   ' selected' if y == current else '', y) for y in sorted(seasons, reverse=True))
    return ('<nav class="site-nav" aria-label="Site">' + bar +
            '<label class="season">Season <select aria-label="Season" onchange="location.href=this.value">' + opts +
            '</select></label></nav>')


def home_page(season, seasons, latest, at_root, upcoming=()):
    if season in upcoming:
        cards = ('<div class="card" style="margin-top:16px"><b>The %s season has not started yet.</b>'
                 '<span>No match has been played. The statistics will show here after the first match.</span></div>' % season)
    else:
        cards = ''.join('<a class="card" href="%s"><b>%s</b><span>%s</span></a>' % (n, html.escape(t), html.escape(d))
                        for n, t, d in PAGES)
    older = ''
    if len(seasons) > 1:
        links = ''.join('<a href="%s">%s</a>' % (page_href(at_root, latest, season, y, 'index.html'), y)
                        for y in sorted(seasons, reverse=True) if y != season)
        older = '<p class="s" style="margin-top:20px">Other seasons: <span class="others">%s</span></p>' % links
    return ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Tuesday football %s</title>'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<style>' % season + THEME + HOME_STYLE + '</style>' + NAV_STYLE + '</head><body>' +
            nav('index.html', seasons, latest, season, at_root) +
            '<h1>Tuesday football %s</h1><p class="s">Whites v Colours, every Tuesday. Statistics for %s.</p>' % (season, season) +
            '<div class="cards">' + cards + '</div>' + older + '</body></html>\n')


def main():
    dist, out = ROOT / 'dist', ROOT / 'public'
    seasons = sorted(p.name for p in dist.iterdir() if p.is_dir() and p.name.isdigit()) if dist.is_dir() else []
    if not seasons:
        sys.exit('Missing the season folders in dist/. Run python tools/build_site.py first.')
    upcoming = {s for s in seasons if (dist / s / '.upcoming').exists()}  # seasons with no matches yet
    latest = [s for s in seasons if s not in upcoming][-1]  # the newest season with matches
    for season in seasons:
        for name, _, _ in PAGES:
            f = dist / season / name
            if not f.exists():
                sys.exit('Missing %s. Run python tools/build_site.py first.' % f)
            text = f.read_text(encoding='utf-8')
            for word in BANNED:
                if word in text:
                    sys.exit('Stopped: %s contains "%s". It must not be published.' % (f, word))
    if out.exists():
        shutil.rmtree(out)
    out.mkdir()
    count = 0
    for season in seasons:
        places = [(out / season, False)] + ([(out, True)] if season == latest else [])
        for folder, at_root in places:
            folder.mkdir(parents=True, exist_ok=True)
            for name, _, _ in PAGES:
                text = (dist / season / name).read_text(encoding='utf-8')
                if text.count('</head><body>') != 1:
                    sys.exit('Stopped: %s has an unexpected layout.' % (dist / season / name))
                text = text.replace('</head><body>', NAV_STYLE + '</head><body>' + nav(name, seasons, latest, season, at_root), 1)
                (folder / name).write_text(text, encoding='utf-8')
            (folder / 'index.html').write_text(home_page(season, seasons, latest, at_root, upcoming), encoding='utf-8')
            count += len(PAGES) + 1
    (out / '.nojekyll').write_text('', encoding='utf-8')
    print('Wrote', out, 'with', count, 'pages for seasons', ', '.join(seasons))


if __name__ == '__main__':
    main()
