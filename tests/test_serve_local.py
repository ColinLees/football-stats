"""Tests for tools/serve_local.py. They run the server on a copy of the project, with a local git remote."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True).stdout


@unittest.skipUnless(shutil.which('git'), 'git is not installed')
class ServeLocalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.work = cls.tmp / 'work'
        cls.remote = cls.tmp / 'remote.git'
        for folder in ('data', 'tools', 'src'):
            shutil.copytree(ROOT / folder, cls.work / folder, ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copy(ROOT / '.gitignore', cls.work / '.gitignore')
        shutil.rmtree(cls.work / 'data' / 'seasons' / '2027', ignore_errors=True)  # the tests start the 2027 season themselves
        run('git', 'init', '-q', '-b', 'main', cls.work.as_posix(), cwd=cls.tmp)
        for k, v in (('user.name', 'Test'), ('user.email', 'test@example.com')):
            run('git', 'config', k, v, cwd=cls.work)
        # The real 2026 season is locked. The tests need an open season, so unlock the copy.
        run(sys.executable, str(cls.work / 'tools' / 'lock_season.py'), '2026', '--unlock', cwd=cls.tmp)
        run('git', 'add', '-A', cwd=cls.work)
        run('git', 'commit', '-q', '-m', 'start', cwd=cls.work)
        run('git', 'init', '-q', '--bare', cls.remote.as_posix(), cwd=cls.tmp)
        run('git', 'remote', 'add', 'origin', cls.remote.as_posix(), cwd=cls.work)
        run('git', 'push', '-q', 'origin', 'main', cwd=cls.work)
        cls.proc = subprocess.Popen([sys.executable, '-u', str(cls.work / 'tools' / 'serve_local.py'),
                                     '--port', '0', '--no-open'], cwd=cls.tmp,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in cls.proc.stdout:
            if line.startswith('Running at'):
                cls.url = line.split()[2].rstrip('/')
                break
        else:
            raise RuntimeError('server did not start')

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        cls.proc.wait(timeout=10)
        cls.proc.stdout.close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def call(self, path, body=None, origin=True):
        headers = {'Content-Type': 'application/json'}
        if origin:
            headers['Origin'] = self.url
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.url + path, data=data, headers=headers)
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read())
            finally:
                e.close()

    def current(self):
        return json.loads((self.work / 'data/seasons/2026/matches.json').read_text(encoding='utf-8'))['matches']

    def new_match(self, date, **kw):
        m = {'team_sheet_date': date, 'match_date': date, 'whites': ['Tony', 'Matt'], 'colours': ['Colin', 'Carl'],
             'result': {'winner': 'Whites', 'whites_score': 5, 'colours_score': 3, 'raw_text': None, 'inferred': False},
             'notes': 'Added in the app.'}
        m.update(kw)
        return m

    def test_1_status_and_page(self):
        code, st = self.call('/api/status?season=2026')
        self.assertEqual((code, st['ok'], st['matches'], st['branch'], st['seasons']), (200, True, 45, 'main', ['2026']))
        with urllib.request.urlopen(self.url + '/') as r:
            self.assertIn(b'Tuesday football stats', r.read())
        with urllib.request.urlopen(self.url + '/2026/index.html') as r:
            self.assertIn(b'"season":2026', r.read())

    def test_2_rejects_foreign_origin_and_bad_data(self):
        good = {'season': 2026, 'new_matches': [self.new_match('2026-12-22')]}
        self.assertEqual(self.call('/api/save', good, origin=False)[0], 403)
        unknown = self.new_match('2026-12-22', whites=['Tony', 'Nobody Known'])
        code, res = self.call('/api/save', {'season': 2026, 'new_matches': [unknown]})
        self.assertEqual(code, 422)
        self.assertIn('Nobody Known', ' '.join(res['details']))
        self.assertEqual(len(self.current()), 45)
        duplicate = self.new_match('2026-12-08')
        self.assertEqual(self.call('/api/save', {'season': 2026, 'new_matches': [duplicate]})[0], 422)
        wrong_year = self.new_match('2027-01-05')
        self.assertEqual(self.call('/api/save', {'season': 2026, 'new_matches': [wrong_year]})[0], 422)
        self.assertEqual(self.call('/api/save', {'season': 2026, 'new_matches': []})[0], 400)
        self.assertEqual(self.call('/api/save', {'season': 2020, 'new_matches': [self.new_match('2020-01-07')]})[0], 409)

    def test_3_save_then_publish(self):
        code, res = self.call('/api/save', {'season': 2026, 'new_matches': [self.new_match('2026-12-22')], 'publish': False})
        self.assertEqual(code, 200, res)
        self.assertTrue(res['committed'] and not res['pushed'])
        saved = self.current()
        self.assertEqual(len(saved), 46)
        self.assertEqual(saved[45]['result']['source'], 'manual')
        self.assertNotIn('inferred', saved[45]['result'])
        self.assertEqual(run('git', 'log', '-1', '--format=%s', cwd=self.work).strip(), 'Add match: 2026-12-22')
        self.assertEqual(run('git', 'status', '--porcelain', cwd=self.work).strip(), '')
        code, res = self.call('/api/save', {'season': 2026, 'new_matches': [self.new_match('2026-12-29')], 'publish': True})
        self.assertEqual(code, 200, res)
        self.assertTrue(res['pushed'])
        self.assertEqual(run('git', 'rev-parse', 'main', cwd=self.work), run('git', 'rev-parse', 'main', cwd=self.remote))
        with urllib.request.urlopen(self.url + '/league-table.html') as r:
            self.assertIn(b'2026-12-29', r.read())

    def test_4_refuses_when_file_has_uncommitted_changes(self):
        path = self.work / 'data/seasons/2026/matches.json'
        text = path.read_text(encoding='utf-8')
        path.write_text(text + '\n', encoding='utf-8')
        try:
            code, res = self.call('/api/save', {'season': 2026, 'new_matches': [self.new_match('2026-12-29')]})
            self.assertEqual(code, 409, res)
        finally:
            run('git', 'checkout', '--', 'data', cwd=self.work)

    def test_5_a_new_year_starts_a_new_season(self):
        code, res = self.call('/api/save', {'season': 2027, 'new_matches': [self.new_match('2027-01-12'), self.new_match('2027-01-05')],
                                            'publish': False})
        self.assertEqual(code, 200, res)
        self.assertTrue(res['created_season'])
        doc = json.loads((self.work / 'data/seasons/2027/matches.json').read_text(encoding='utf-8'))
        self.assertEqual((doc['season'], [m['match_date'] for m in doc['matches']]), (2027, ['2027-01-05', '2027-01-12']))
        self.assertTrue((self.work / 'dist/2027/index.html').exists())
        self.assertIn('Start season 2027', run('git', 'log', '-1', '--format=%s', cwd=self.work))
        with urllib.request.urlopen(self.url + '/index.html') as r:   # the newest season is now the main page
            self.assertIn(b'"season":2027', r.read())
        code, st = self.call('/api/status?season=2027')
        self.assertEqual((st['matches'], st['seasons']), (2, ['2026', '2027']))
        # The 2026 season is still unchanged.
        self.assertEqual(self.current()[44]['match_date'], '2026-12-15')

    def test_6_a_locked_season_takes_no_matches(self):
        run(sys.executable, str(self.work / 'tools' / 'lock_season.py'), '2026', cwd=self.work)
        try:
            code, res = self.call('/api/save', {'season': 2026, 'new_matches': [self.new_match('2026-12-29')]})
            self.assertEqual(code, 409, res)
            self.assertIn('locked', res['message'])
            self.assertTrue(self.call('/api/status?season=2026')[1]['locked'])
        finally:
            run('git', 'checkout', '--', 'data', cwd=self.work)

    def test_7_public_preview(self):
        # --public shows the public site, as GitHub Pages will. It has no save function.
        proc = subprocess.Popen([sys.executable, '-u', str(self.work / 'tools' / 'serve_local.py'),
                                 '--port', '0', '--no-open', '--public'], cwd=self.tmp,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            url = None
            for line in proc.stdout:
                if line.startswith('Running at'):
                    url = line.split()[2].rstrip('/')
                    break
            self.assertIsNotNone(url)
            def get(path):
                with urllib.request.urlopen(url + path) as r:
                    return r.read().decode('utf-8')
            self.assertIn('class="site-nav"', get('/'))
            self.assertIn('class="site-nav"', get('/2026/'))
            with self.assertRaises(urllib.error.HTTPError) as cm:
                get('/api/status')
            self.assertEqual(cm.exception.code, 404)
            cm.exception.close()
            req = urllib.request.Request(url + '/api/save', data=b'{}', headers={'Origin': url})
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(req)
            self.assertEqual(cm.exception.code, 404)
            cm.exception.close()
        finally:
            proc.terminate()
            proc.wait(timeout=10)
            proc.stdout.close()


if __name__ == '__main__':
    unittest.main()
