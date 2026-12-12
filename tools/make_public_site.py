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
BANNED = ('raw_text', 'team_sheet_date', 'Revised on the day')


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
    items = ''.join('<li><a href="%s">%s</a><br><span>%s</span></li>' % (n, html.escape(t), html.escape(d))
                    for n, t, d in PAGES)
    (out / 'index.html').write_text(
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Tuesday football</title>'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<style>body{font:16px system-ui,sans-serif;max-width:560px;margin:40px auto;padding:0 16px}'
        'li{margin:14px 0}span{color:#555;font-size:14px}</style></head><body>'
        '<h1>Tuesday football</h1><ul>' + items + '</ul></body></html>\n', encoding='utf-8')
    (out / '.nojekyll').write_text('', encoding='utf-8')
    print('Wrote', out, 'with', len(PAGES) + 1, 'pages')


if __name__ == '__main__':
    main()
