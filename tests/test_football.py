"""Tests for the football stats project.

Run from the project folder:   python -m unittest discover -s tests
The tests that need Node are skipped when Node is not installed.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import build_site  # noqa: E402
import validate_data  # noqa: E402

FIXTURE = ROOT / 'tests' / 'fixtures' / 'matches-2026-44.json'
LIVE = ROOT / 'data' / 'seasons' / '2026' / 'matches.json'


ADJ_FIXTURE = ROOT / 'tests' / 'fixtures' / 'adjustments-2026.json'


def make_data_root(base, seasons):
    """Make a data folder for the build. `seasons` maps a year to (matches.json path, adjustments path or None)."""
    root = Path(base) / 'data'
    root.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / 'data' / 'players.json', root / 'players.json')
    for year, (matches, adj) in seasons.items():
        folder = root / 'seasons' / str(year)
        folder.mkdir(parents=True)
        shutil.copy(matches, folder / 'matches.json')
        if adj:
            shutil.copy(adj, folder / 'adjustments.json')
    return root


def earlier_season(year, count=12):
    """A sample season built from the first matches of the 2026 fixture, moved back 364 days (still Tuesdays)."""
    import datetime
    doc = json.loads(FIXTURE.read_text(encoding='utf-8'))
    doc['season'] = year
    doc['matches'] = doc['matches'][:count]
    shift = datetime.timedelta(days=364 * (2026 - year))
    for m in doc['matches']:
        for k in ('match_date', 'team_sheet_date'):
            m[k] = (datetime.date.fromisoformat(m[k]) - shift).isoformat()
    return doc


def load(path):
    meta, matches = validate_data.load_season('2026', path)
    return meta, matches


class LiveDataTests(unittest.TestCase):
    def test_live_data_is_valid(self):
        run = subprocess.run([sys.executable, str(ROOT / 'tools' / 'validate_data.py')], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout)

    def test_live_data_starts_with_the_frozen_fixture(self):
        # The fixture holds the 44 matches known on 2026-12-12. New matches may follow them.
        _, live = load(LIVE)
        _, frozen = load(FIXTURE)
        self.assertEqual(live[:len(frozen)], frozen)


class FixtureTests(unittest.TestCase):
    def setUp(self):
        self.meta, self.matches = load(FIXTURE)

    def test_counts(self):
        self.assertEqual(len(self.matches), 44)
        sources = [m['result']['source'] for m in self.matches]
        self.assertEqual((sources.count('chat'), sources.count('inferred')), (34, 10))
        winners = [m['result']['winner'] for m in self.matches]
        self.assertEqual([winners.count(w) for w in ('Colours', 'Whites', 'Draw')], [22, 15, 7])

    def test_validator_catches_faults(self):
        players = validate_data.load_players()
        bad = json.loads(json.dumps(self.matches))
        bad[0]['colours'].append(bad[0]['whites'][0])        # player on both teams
        bad[1]['result']['source'] = 'guess'                 # unknown source
        bad[2]['whites'].append('Nobody Known')              # unregistered name
        bad[4]['match_date'] = bad[3]['match_date']          # duplicate date
        errors, _ = validate_data.validate(self.meta, bad, players)
        text = '\n'.join(errors)
        for word in ('both teams', 'source', 'Nobody Known'):
            self.assertIn(word, text)
        self.assertGreaterEqual(len(errors), 4)

    def test_validator_catches_score_that_disagrees_with_winner(self):
        bad = json.loads(json.dumps(self.matches))
        r = bad[0]['result']
        r['winner'], r['source'] = 'Whites', 'chat'
        r['whites_score'], r['colours_score'] = 1, 3
        errors, _ = validate_data.validate(self.meta, bad, validate_data.load_players())
        self.assertTrue(errors)


class LockTests(unittest.TestCase):
    def test_2026_is_locked_and_unchanged(self):
        meta, matches = load(LIVE)
        self.assertTrue(meta.get('locked'))
        adj = validate_data.load_adjustments('2026')
        self.assertEqual(validate_data.check_lock('2026', meta, matches, adj), [])

    def test_a_change_to_a_locked_season_is_found(self):
        meta, matches = load(LIVE)
        adj = validate_data.load_adjustments('2026')
        changed = json.loads(json.dumps(matches))
        changed[0]['result']['winner'] = 'Draw' if changed[0]['result']['winner'] != 'Draw' else 'Whites'
        self.assertTrue(validate_data.check_lock('2026', meta, changed, adj))
        adj2 = json.loads(json.dumps(adj))
        adj2['players']['Colin']['wins'] = 2
        self.assertTrue(validate_data.check_lock('2026', meta, matches, adj2))

    def test_build_stops_when_locked_data_changes(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            root = make_data_root(tmp, {2026: (LIVE, ADJ_FIXTURE)})
            doc = json.loads((root / 'seasons/2026/matches.json').read_text(encoding='utf-8'))
            doc['matches'][3]['notes'] = 'edited by mistake'
            (root / 'seasons/2026/matches.json').write_text(json.dumps(doc), encoding='utf-8')
            run = subprocess.run([sys.executable, str(ROOT / 'tools' / 'build_site.py'),
                                  '--data-root', str(root), '--out', str(tmp / 'out')], capture_output=True, text=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn('locked', run.stdout)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class BuildTests(unittest.TestCase):
    def build(self, root, out):
        return subprocess.run([sys.executable, str(ROOT / 'tools' / 'build_site.py'),
                               '--data-root', str(root), '--out', str(out)], capture_output=True, text=True)

    def test_build_output(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            root = make_data_root(tmp, {2026: (FIXTURE, ADJ_FIXTURE)})
            run = self.build(root, tmp / 'out')
            self.assertEqual(run.returncode, 0, run.stderr)
            for name in ('index.html', 'league-table.html', 'teammate-heatmap.html', 'player-profile.html', 'title-race.html'):
                for where in (tmp / 'out', tmp / 'out' / '2026'):
                    page = (where / name).read_text(encoding='utf-8')
                    self.assertNotIn('@@', page, name)
                    if name != 'index.html':  # the page text says nothing about inferred results
                        self.assertNotIn('inferred', page.lower(), name)
            self.assertIn('44 matches', (tmp / 'out' / 'index.html').read_text(encoding='utf-8'))
            league = (tmp / 'out' / 'league-table.html').read_text(encoding='utf-8')
            self.assertIn('const ADJ=43,TT=', league)
            self.assertIn("type:'profile'", league)      # the Profile link handler
            self.assertIn('Win %', league)
            self.assertNotIn('Hover or tap a row', league)
            self.assertIn('Tony\'s published table', league)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_several_seasons(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            old = tmp / 'matches-2025.json'
            old.write_text(json.dumps(earlier_season(2025)), encoding='utf-8')
            root = make_data_root(tmp, {2025: (old, None), 2026: (FIXTURE, ADJ_FIXTURE)})
            run = self.build(root, tmp / 'out')
            self.assertEqual(run.returncode, 0, run.stderr)
            out = tmp / 'out'
            for name in ('index.html', 'league-table.html'):
                self.assertTrue((out / '2025' / name).exists())
                self.assertTrue((out / '2026' / name).exists())
            # The main folder holds the newest season.
            self.assertEqual((out / 'league-table.html').read_text(encoding='utf-8').count('"2026-01-13"'), 1)
            main = (out / 'index.html').read_text(encoding='utf-8')
            self.assertIn('"year":2025,"href":"2025/index.html"', main)
            self.assertIn('"year":2026,"href":"index.html"', main)
            past = (out / '2025' / 'index.html').read_text(encoding='utf-8')
            self.assertIn('"year":2026,"href":"../index.html"', past)
            self.assertIn('"year":2025,"href":"index.html"', past)
            self.assertIn('"season":2025', past)
            league = (out / '2025' / 'league-table.html').read_text(encoding='utf-8')
            self.assertNotIn('Tony&#x27;s published table', league)
            self.assertNotIn('@@', league)
            self.assertIn('const ADJ=1000000,TT={}', league)   # a season without corrections
            self.assertIn('2025 Tuesday football', league)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_public_site_has_every_season(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            old = tmp / 'matches-2025.json'
            old.write_text(json.dumps(earlier_season(2025)), encoding='utf-8')
            root = make_data_root(tmp, {2025: (old, None), 2026: (FIXTURE, ADJ_FIXTURE)})
            self.assertEqual(self.build(root, tmp / 'dist').returncode, 0)
            # make_public_site.py reads dist/ in the project folder, so run it on a copy of the tools.
            work = tmp / 'work'
            shutil.copytree(ROOT / 'tools', work / 'tools', ignore=shutil.ignore_patterns('__pycache__'))
            shutil.copytree(tmp / 'dist', work / 'dist')
            subprocess.run([sys.executable, str(work / 'tools' / 'make_public_site.py')], check=True, capture_output=True)
            pub = work / 'public'
            for where, season in ((pub, '2026'), (pub / '2026', '2026'), (pub / '2025', '2025')):
                for page in ('league-table.html', 'title-race.html', 'teammate-heatmap.html', 'player-profile.html', 'index.html'):
                    text = (where / page).read_text(encoding='utf-8')
                    self.assertEqual(text.count('aria-current="page"'), 1, (where, page))
                    self.assertIn('<select aria-label="Season"', text)
            root_page = (pub / 'league-table.html').read_text(encoding='utf-8')
            self.assertIn('<option value="league-table.html" selected>2026</option>', root_page)
            self.assertIn('<option value="2025/league-table.html">2025</option>', root_page)
            old_page = (pub / '2025' / 'league-table.html').read_text(encoding='utf-8')
            self.assertIn('<option value="../league-table.html">2026</option>', old_page)
            self.assertIn('<option value="league-table.html" selected>2025</option>', old_page)
            self.assertIn('Other seasons', (pub / 'index.html').read_text(encoding='utf-8'))
            self.assertFalse((pub / '2025' / 'index.html.bak').exists())
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_upcoming_season(self):
        # A season with no matches gets pages that say it is coming. The newest season with matches stays the main page.
        tmp = Path(tempfile.mkdtemp())
        try:
            empty = tmp / 'matches-2027.json'
            empty.write_text(json.dumps({'schema_version': 2, 'season': 2027, 'matches': []}), encoding='utf-8')
            root = make_data_root(tmp, {2026: (FIXTURE, ADJ_FIXTURE), 2027: (empty, None)})
            self.assertEqual(self.build(root, tmp / 'dist').returncode, 0)
            dist = tmp / 'dist'
            self.assertIn('"year":2026,"href":"index.html"', (dist / 'index.html').read_text(encoding='utf-8'))
            self.assertIn('"year":2027,"href":"2027/index.html","upcoming":true', (dist / 'index.html').read_text(encoding='utf-8'))
            for name in ('index.html', 'league-table.html', 'title-race.html', 'teammate-heatmap.html', 'player-profile.html'):
                page = (dist / '2027' / name).read_text(encoding='utf-8')
                self.assertIn('The 2027 season has not started yet.', page, name)
            work = tmp / 'work'
            shutil.copytree(ROOT / 'tools', work / 'tools', ignore=shutil.ignore_patterns('__pycache__'))
            shutil.copytree(dist, work / 'dist')
            subprocess.run([sys.executable, str(work / 'tools' / 'make_public_site.py')], check=True, capture_output=True)
            pub = work / 'public'
            self.assertIn('Tuesday football 2026', (pub / 'index.html').read_text(encoding='utf-8'))
            for name in ('index.html', 'league-table.html', 'title-race.html'):
                page = (pub / '2027' / name).read_text(encoding='utf-8')
                self.assertIn('has not started yet', page, name)
                self.assertEqual(page.count('aria-current="page"'), 1, name)
                self.assertIn('<option value="league-table.html" selected>2027</option>'.replace('league-table.html', name), page)
            root_page = (pub / 'league-table.html').read_text(encoding='utf-8')
            self.assertIn('<option value="2027/league-table.html">2027</option>', root_page)
            # When the season gets its first match the upcoming marker goes away.
            first = json.loads(FIXTURE.read_text(encoding='utf-8'))
            first['season'] = 2027
            first['matches'] = [dict(first['matches'][0], match_date='2027-01-12', team_sheet_date='2027-01-12')]
            first['matches'][0]['result']['source'] = 'manual'
            empty.write_text(json.dumps(first), encoding='utf-8')
            shutil.copy(empty, root / 'seasons' / '2027' / 'matches.json')
            self.assertEqual(self.build(root, dist).returncode, 0)
            self.assertFalse((dist / '2027' / '.upcoming').exists())
            self.assertIn('"2027-01-12"', (dist / 'league-table.html').read_text(encoding='utf-8'))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_build_stops_on_bad_data(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            data = json.loads(FIXTURE.read_text(encoding='utf-8'))
            data['matches'][0]['result']['source'] = 'guess'
            bad = tmp / 'bad.json'
            bad.write_text(json.dumps(data), encoding='utf-8')
            root = make_data_root(tmp, {2026: (bad, None)})
            run = self.build(root, tmp / 'out')
            self.assertNotEqual(run.returncode, 0)
            self.assertFalse((tmp / 'out' / 'index.html').exists())
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_bad_adjustments_stop_the_build(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            adj = json.loads(ADJ_FIXTURE.read_text(encoding='utf-8'))
            adj['players']['Nobody Known'] = {'wins': 1, 'draws': 0}
            f = tmp / 'adj.json'
            f.write_text(json.dumps(adj), encoding='utf-8')
            root = make_data_root(tmp, {2026: (FIXTURE, f)})
            run = self.build(root, tmp / 'out')
            self.assertNotEqual(run.returncode, 0)
            self.assertIn('Nobody Known', run.stdout)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


@unittest.skipUnless(shutil.which('node'), 'Node is not installed')
class JavaScriptParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run(['node', str(ROOT / 'tests' / 'js_harness.js'),
                              str(ROOT / 'src' / 'app'), str(FIXTURE), str(ADJ_FIXTURE)],
                             check=True, capture_output=True, text=True)
        cls.js = json.loads(run.stdout)
        _, cls.matches = load(FIXTURE)

    def test_heat_map_matches_python(self):
        heat, _ = build_site.compute(self.matches)
        self.assertEqual(self.js['heat']['players'], heat['players'])
        self.assertEqual(self.js['heat']['mat'], heat['mat'])
        self.assertEqual(self.js['heat']['top'], [list(x) for x in heat['top']])
        self.assertEqual(self.js['heat']['low'], [list(x) for x in heat['low']])

    def test_player_profile_matches_python(self):
        for p, got in self.js['prof'].items():
            exp = {'P': 0, 'W': 0, 'D': 0, 'L': 0, 'tog': {}, 'opp': {}}
            for m in self.matches:
                side = 'Whites' if p in m['whites'] else 'Colours' if p in m['colours'] else None
                if not side:
                    continue
                w = m['result']['winner']
                r = 'D' if w == 'Draw' else 'W' if w == side else 'L'
                exp['P'] += 1
                exp[r] += 1
                mates, others = (m['whites'], m['colours']) if side == 'Whites' else (m['colours'], m['whites'])
                for kind, group in (('tog', [x for x in mates if x != p]), ('opp', others)):
                    for x in group:
                        e = exp[kind].setdefault(x, {'g': 0, 'W': 0, 'D': 0, 'L': 0})
                        e['g'] += 1
                        e[r] += 1
            self.assertEqual(got, exp, p)
        self.assertEqual(self.js['prof']['Sam']['P'], 1)   # a player with one game
        self.assertEqual(self.js['prof']['Matt']['P'], 35)

    def test_final_standings(self):
        pts = self.js['final']['pts']
        for name, value in (('Colin', 66), ('Matt', 65), ('Carl', 62), ('Alex W', 53), ('Joe', 50)):
            self.assertEqual(pts[name], value, name)
        self.assertEqual(self.js['final']['rank']['Colin'], 1)

    def test_predictor_golden_result(self):
        # The model has little skill. This test only guards against an accidental change.
        self.assertEqual((self.js['hit'], self.js['decisive'], self.js['colours']), (14, 27, 16))


if __name__ == '__main__':
    unittest.main()
