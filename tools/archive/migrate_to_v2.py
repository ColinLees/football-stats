"""ARCHIVED one-off script. It moved the 2026 data from format v1 to format v2 on 12 Dec 2026.
v1: a plain list of matches, with result.inferred true or false, and a plain list for the league table.
v2: an object {schema_version, season, matches}, with result.source of chat, inferred or manual.
Kept as a record. Do not run it again: it expects v1 files."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
S = ROOT / 'data' / 'seasons' / '2026'

def conv(matches):
    out = []
    for m in matches:
        m = dict(m)
        r = m.get('result')
        if r is not None:
            r = {k: v for k, v in r.items() if k != 'inferred'}
            r['source'] = 'inferred' if m['result'].get('inferred') else 'chat'
            m['result'] = r
        out.append(m)
    return out

def wrap(matches):
    return {'schema_version': 2, 'season': 2026, 'matches': matches}

for name in ('matches.json', 'inputs/matches-before-inference.json'):
    p = S / name
    p.write_text(json.dumps(wrap(conv(json.loads(p.read_text(encoding='utf-8')))), indent=4, ensure_ascii=False) + '\n', encoding='utf-8')
t = S / 'league-table-tony.json'
rows = json.loads(t.read_text(encoding='utf-8'))
t.write_text(json.dumps({'schema_version': 2, 'season': 2026,
    'description': "Tony Blaikie's published league table as corrected by the owner. A snapshot taken before the 15 Dec 2026 match (44 matches). Two rows (Colin and Alex W) are known to have an arithmetic error: see docs/project-notes.md, section 6.",
    'rows': rows}, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
print('migrated')
