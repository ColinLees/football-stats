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
TABLE = ROOT / 'data' / 'seasons' / '2026' / 'league-table-tony.json'


def load(path):
    meta, matches = validate_data.load_season('2026', path)
    return meta, matches


class LiveDataTests(unittest.TestCase):
    def test_live_data_is_valid(self):
        meta, matches = load(LIVE)
        errors, _ = validate_data.validate(meta, matches, validate_data.load_players())
        self.assertEqual(errors, [])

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

    def test_table_differences_are_only_the_two_known_ones(self):
        rows = json.loads(TABLE.read_text(encoding='utf-8'))['rows']
        diffs = validate_data.check_table(self.matches, rows)
        self.assertEqual(diffs, {'Colin': (0, 1, -1), 'Alex W': (0, 1, -1)})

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


class BuildTests(unittest.TestCase):
    def test_build_output(self):
        out = Path(tempfile.mkdtemp())
        try:
            subprocess.run([sys.executable, str(ROOT / 'tools' / 'build_site.py'),
                            '--data', str(FIXTURE), '--out', str(out)], check=True,
                           capture_output=True, text=True)
            for name in ('index.html', 'league-table.html', 'teammate-heatmap.html', 'team-combinations.html'):
                page = (out / name).read_text(encoding='utf-8')
                self.assertNotIn('@@', page, name)
            self.assertIn('44 matches', (out / 'index.html').read_text(encoding='utf-8'))
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def test_public_site_links(self):
        out = Path(tempfile.mkdtemp())
        try:
            # make_public_site.py reads the project dist/ folder, so build that one for this test.
            subprocess.run([sys.executable, str(ROOT / 'tools' / 'build_site.py')], check=True, capture_output=True)
            subprocess.run([sys.executable, str(ROOT / 'tools' / 'make_public_site.py')], check=True, capture_output=True)
            pub = ROOT / 'public'
            home = (pub / 'index.html').read_text(encoding='utf-8')
            for page in ('league-table.html', 'teammate-heatmap.html'):
                self.assertIn('href="%s"' % page, home)
                text = (pub / page).read_text(encoding='utf-8')
                for target in ('index.html', 'league-table.html', 'teammate-heatmap.html'):
                    self.assertIn('href="%s"' % target, text, page)
                self.assertEqual(text.count('aria-current="page"'), 1, page)
            self.assertFalse((pub / 'team-combinations.html').exists())
            self.assertFalse((pub / 'dist').exists())
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def test_build_stops_on_bad_data(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            data = json.loads(FIXTURE.read_text(encoding='utf-8'))
            data['matches'][0]['result']['source'] = 'guess'
            bad = tmp / 'matches.json'
            bad.write_text(json.dumps(data), encoding='utf-8')
            run = subprocess.run([sys.executable, str(ROOT / 'tools' / 'build_site.py'),
                                  '--data', str(bad), '--out', str(tmp / 'out')],
                                 capture_output=True, text=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertFalse((tmp / 'out' / 'index.html').exists())
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


@unittest.skipUnless(shutil.which('node'), 'Node is not installed')
class JavaScriptParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run(['node', str(ROOT / 'tests' / 'js_harness.js'),
                              str(ROOT / 'src' / 'app'), str(FIXTURE)],
                             check=True, capture_output=True, text=True)
        cls.js = json.loads(run.stdout)
        _, cls.matches = load(FIXTURE)

    def test_heat_map_and_combinations_match_python(self):
        heat, combos, _ = build_site.compute(self.matches)
        self.assertEqual(self.js['heat']['players'], heat['players'])
        self.assertEqual(self.js['heat']['mat'], heat['mat'])
        self.assertEqual(self.js['heat']['top'], [list(x) for x in heat['top']])
        self.assertEqual(self.js['heat']['low'], [list(x) for x in heat['low']])
        for k in ('3', '4', '5'):
            self.assertEqual(self.js['cb'][k], combos[int(k)])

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
