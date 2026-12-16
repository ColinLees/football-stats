"""Run the app on your own computer, with a Save button that updates the project.

Usage (from any folder):
    python tools/serve_local.py [--port 8765] [--no-open] [--public]

It serves dist/index.html (the newest season) at http://127.0.0.1:<port>/. Other seasons are at /<year>/index.html. It listens on this computer only.
In the "Add a game day" tab, two buttons appear:
  - "Save to project": writes the new matches to data/seasons/<year>/matches.json (it creates the season if a match starts a new year),
    rebuilds the site and makes a git commit.
  - "Save and publish": does the same, then runs git push. The workflow then updates the public site.
With --public it builds the public site (make_public_site.py) and serves public/ at http://127.0.0.1:8766/ (read only,
no Save buttons), so you see what GitHub Pages will show.
The server only adds new matches. It never changes old matches.
It checks the data with tools/validate_data.py before it writes anything.
"""
import argparse
import http.server
import json
import mimetypes
import subprocess
import sys
import threading
import urllib.parse
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_data  # noqa: E402

ROOT = validate_data.ROOT
LOCK = threading.Lock()


class SaveError(Exception):
    def __init__(self, message, status=400, details=None):
        super().__init__(message)
        self.status = status
        self.details = details or []


def git(*args):
    return subprocess.run(['git', '-C', str(ROOT)] + list(args), capture_output=True, text=True)


def clean_result(m):
    """Match as stored in the file: no page-only flag."""
    m = json.loads(json.dumps(m))
    m['result'].pop('inferred', None)
    return m


def status(season):
    seasons = validate_data.list_seasons()
    branch = git('rev-parse', '--abbrev-ref', 'HEAD').stdout.strip()
    remote = git('remote', 'get-url', 'origin').stdout.strip()
    count = len(validate_data.load_season(season)[1]) if str(season) in seasons else 0
    locked = bool(str(season) in seasons and validate_data.load_season(season)[0].get('locked'))
    return {'ok': True, 'season': int(season), 'matches': count, 'locked': locked, 'seasons': seasons, 'branch': branch,
            'can_publish': bool(remote)}


def save(season, new_matches, publish):
    """Add new matches to a season's data file. A season that does not exist yet is created.
    Return a result dict."""
    try:
        season = int(season)
    except (TypeError, ValueError):
        raise SaveError('The request has no season.')
    if not isinstance(new_matches, list) or not new_matches:
        raise SaveError('There are no new matches to save.')
    path = validate_data.season_dir(season) / 'matches.json'
    existing = validate_data.list_seasons()
    if path.is_file():
        meta, current = validate_data.load_season(season, path)
        if meta.get('locked'):
            raise SaveError('Season %d is locked, so nothing was saved. Matches in a new year start a new season.' % season, 409)
        creating = False
    else:
        if existing and season < int(existing[-1]):
            raise SaveError('Season %d does not exist, and it is older than the newest season. Nothing was saved.' % season, 409)
        meta, current, creating = {'schema_version': validate_data.SCHEMA_VERSION, 'season': season}, [], True
    new = sorted((clean_result(m) for m in new_matches), key=lambda m: str(m.get('match_date')))
    for m in new:
        if not isinstance(m.get('result'), dict):
            raise SaveError('A match has no result.')
        m['result']['source'] = 'manual'
    branch = git('rev-parse', '--abbrev-ref', 'HEAD').stdout.strip()
    if branch != 'main':
        raise SaveError('The project is on branch "%s", not "main". Nothing was saved.' % branch, 409)
    rel = str(path.relative_to(ROOT))
    dirty = git('status', '--porcelain', '--', rel).stdout.strip()
    if dirty:
        raise SaveError('%s has changes that are not committed. Commit or undo them first.' % path.name, 409)

    candidate = [clean_result(m) for m in current] + new
    errors, warnings = validate_data.validate(meta, candidate, validate_data.load_players())
    if errors:
        raise SaveError('The new matches did not pass the data checks. Nothing was saved.', 422, errors)

    before = None if creating else path.read_text(encoding='utf-8')
    doc = {'schema_version': meta['schema_version'], 'season': meta['season'], 'matches': candidate}
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(doc, indent=4, ensure_ascii=False) + '\n', encoding='utf-8')
    tmp.replace(path)

    def put_back():
        if creating:
            path.unlink(missing_ok=True)
            try:
                path.parent.rmdir()
            except OSError:
                pass
        else:
            path.write_text(before, encoding='utf-8')

    build = subprocess.run([sys.executable, str(ROOT / 'tools' / 'build_site.py')], capture_output=True, text=True)
    if build.returncode != 0:
        put_back()
        raise SaveError('The site build failed, so the file was put back.', 500, build.stderr.splitlines()[-5:])

    dates = ', '.join(m['match_date'] for m in new)
    git('add', '--', rel)
    subject = ('Start season %d with match: ' % season if creating else 'Add match: ') + dates
    commit = git('commit', '-m', subject)
    if commit.returncode != 0:
        put_back()
        git('reset', '-q', '--', rel)
        raise SaveError('The git commit failed, so the file was put back.', 500, commit.stderr.splitlines()[-5:])
    result = {'ok': True, 'saved': len(new), 'dates': dates, 'committed': True, 'pushed': False, 'created_season': creating,
              'warnings': warnings,
              'message': ('Created season %d. ' % season if creating else '') + 'Saved %d match(es) and made a commit.' % len(new)}
    if publish:
        push = git('push', 'origin', 'main')
        if push.returncode == 0:
            result['pushed'] = True
            result['message'] += ' Pushed to GitHub. The public site updates in about a minute.'
        else:
            result['message'] += ' The push failed. The commit is saved on this computer. Run git push later.'
            result['details'] = push.stderr.splitlines()[-5:]
    return result


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = 'FootballLocal'
    port = 0
    public = False  # --public: serve the public/ folder as GitHub Pages does, with no save function

    def log_message(self, *a):
        pass

    def send_json(self, code, obj):
        body = json.dumps(obj).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def host_ok(self):
        return self.headers.get('Host', '') in ('127.0.0.1:%d' % self.port, 'localhost:%d' % self.port)

    def do_GET(self):
        if not self.host_ok():
            return self.send_json(403, {'ok': False, 'message': 'Wrong host.'})
        route = self.path.split('?')[0]
        if route == '/api/status' and not self.public:
            try:
                query = urllib.parse.parse_qs(self.path.partition('?')[2])
                return self.send_json(200, status((query.get('season') or [max(validate_data.list_seasons())])[0]))
            except Exception as e:  # noqa: BLE001
                return self.send_json(500, {'ok': False, 'message': str(e)})
        dist = (ROOT / ('public' if self.public else 'dist')).resolve()
        target = (dist / route.lstrip('/')).resolve()
        if target.is_dir():  # like GitHub Pages: a folder shows its index.html
            target = target / 'index.html'
        if (dist not in target.parents and target != dist) or not target.is_file():
            return self.send_json(404, {'ok': False, 'message': 'Not found.'})
        data = target.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', (mimetypes.guess_type(str(target))[0] or 'application/octet-stream') + '; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        origin = self.headers.get('Origin', '')
        if self.public:
            return self.send_json(404, {'ok': False, 'message': 'Not found.'})
        if not self.host_ok() or origin not in ('http://127.0.0.1:%d' % self.port, 'http://localhost:%d' % self.port):
            return self.send_json(403, {'ok': False, 'message': 'This request did not come from the app page.'})
        if self.path.split('?')[0] != '/api/save':
            return self.send_json(404, {'ok': False, 'message': 'Not found.'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if size <= 0 or size > 5_000_000:
                raise SaveError('The request size is not valid.')
            req = json.loads(self.rfile.read(size).decode('utf-8'))
            with LOCK:
                result = save(req.get('season'), req.get('new_matches'), bool(req.get('publish')))
            self.send_json(200, result)
        except SaveError as e:
            self.send_json(e.status, {'ok': False, 'message': str(e), 'details': e.details})
        except (ValueError, KeyError, TypeError) as e:
            self.send_json(400, {'ok': False, 'message': 'The request was not valid: %s' % e})
        except Exception as e:  # noqa: BLE001
            self.send_json(500, {'ok': False, 'message': 'Unexpected error: %s' % e})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--no-open', action='store_true', help='do not open the browser')
    ap.add_argument('--public', action='store_true',
                    help='show the public site as it will look on GitHub Pages (read only, no save function)')
    a = ap.parse_args()
    if a.public and a.port == 8765:
        a.port = 8766  # a different port, so the app and the public view can run together
    for tool in ('build_site.py',) + (('make_public_site.py',) if a.public else ()):
        build = subprocess.run([sys.executable, str(ROOT / 'tools' / tool)])
        if build.returncode != 0:
            sys.exit('The site build failed. Fix the data first.')
    Handler.public = a.public
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', a.port), Handler)
    Handler.port = srv.server_address[1]
    url = 'http://127.0.0.1:%d/' % Handler.port
    print('Running at', url, '(public site preview, read only)' if a.public else '', '(press Ctrl+C to stop)')
    if not a.no_open:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print('Stopped.')


if __name__ == '__main__':
    main()
