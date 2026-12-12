"""Run the app on your own computer, with a Save button that updates the project.

Usage (from any folder):
    python tools/serve_local.py [--port 8765] [--season 2026] [--no-open]

It serves dist/index.html at http://127.0.0.1:<port>/. It listens on this computer only.
In the "Add a game day" tab, two buttons appear:
  - "Save to project": writes the new matches to data/seasons/<season>/matches.json,
    rebuilds the site and makes a git commit.
  - "Save and publish": does the same, then runs git push. The workflow then updates the public site.
The server only adds new matches after the last one. It never changes old matches.
It checks the data with tools/validate_data.py before it writes anything.
"""
import argparse
import http.server
import json
import mimetypes
import subprocess
import sys
import threading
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
    meta, matches = validate_data.load_season(season)
    branch = git('rev-parse', '--abbrev-ref', 'HEAD').stdout.strip()
    remote = git('remote', 'get-url', 'origin').stdout.strip()
    return {'ok': True, 'season': int(season), 'matches': len(matches), 'branch': branch,
            'can_publish': bool(remote)}


def save(season, proposed, publish):
    """Add the new matches in `proposed` to the data file. Return a result dict."""
    path = validate_data.season_dir(season) / 'matches.json'
    meta, current = validate_data.load_season(season, path)
    if not isinstance(proposed, list):
        raise SaveError('The request has no list of matches.')
    old = [clean_result(m) for m in current]
    n = len(old)
    if [clean_result(m) for m in proposed[:n]] != old:
        raise SaveError('The saved matches changed in the page. Reload the page and add the match again.', 409)
    new = [clean_result(m) for m in proposed[n:]]
    if not new:
        raise SaveError('There are no new matches to save.')
    for m in new:
        m['result']['source'] = 'manual'
    candidate = old + new
    errors, warnings = validate_data.validate(meta, candidate, validate_data.load_players())
    if errors:
        raise SaveError('The new matches did not pass the data checks. Nothing was saved.', 422, errors)

    branch = git('rev-parse', '--abbrev-ref', 'HEAD').stdout.strip()
    if branch != 'main':
        raise SaveError('The project is on branch "%s", not "main". Nothing was saved.' % branch, 409)
    dirty = git('status', '--porcelain', '--', str(path.relative_to(ROOT))).stdout.strip()
    if dirty:
        raise SaveError('matches.json has changes that are not committed. Commit or undo them first.', 409)

    before = path.read_text(encoding='utf-8')
    doc = {'schema_version': meta['schema_version'], 'season': meta['season'], 'matches': candidate}
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(doc, indent=4, ensure_ascii=False) + '\n', encoding='utf-8')
    tmp.replace(path)
    build = subprocess.run([sys.executable, str(ROOT / 'tools' / 'build_site.py'), '--season', str(season)],
                           capture_output=True, text=True)
    if build.returncode != 0:
        path.write_text(before, encoding='utf-8')
        raise SaveError('The site build failed, so the file was put back.', 500, build.stderr.splitlines()[-5:])

    dates = ', '.join(m['match_date'] for m in new)
    git('add', '--', str(path.relative_to(ROOT)))
    commit = git('commit', '-m', 'Add match: ' + dates)
    if commit.returncode != 0:
        path.write_text(before, encoding='utf-8')
        git('reset', '-q', '--', str(path.relative_to(ROOT)))
        raise SaveError('The git commit failed, so the file was put back.', 500, commit.stderr.splitlines()[-5:])
    result = {'ok': True, 'saved': len(new), 'dates': dates, 'committed': True, 'pushed': False,
              'warnings': warnings, 'message': 'Saved %d match(es) and made a commit.' % len(new)}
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
    season = '2026'
    port = 0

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
        if route == '/api/status':
            try:
                return self.send_json(200, status(self.season))
            except Exception as e:  # noqa: BLE001
                return self.send_json(500, {'ok': False, 'message': str(e)})
        dist = (ROOT / 'dist').resolve()
        target = (dist / ('index.html' if route == '/' else route.lstrip('/'))).resolve()
        if dist not in target.parents or not target.is_file():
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
                result = save(self.season, req.get('matches'), bool(req.get('publish')))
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
    ap.add_argument('--season', default='2026')
    ap.add_argument('--no-open', action='store_true', help='do not open the browser')
    a = ap.parse_args()
    build = subprocess.run([sys.executable, str(ROOT / 'tools' / 'build_site.py'), '--season', a.season])
    if build.returncode != 0:
        sys.exit('The site build failed. Fix the data first.')
    Handler.season = a.season
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', a.port), Handler)
    Handler.port = srv.server_address[1]
    url = 'http://127.0.0.1:%d/' % Handler.port
    print('Running at', url, '(press Ctrl+C to stop)')
    if not a.no_open:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print('Stopped.')


if __name__ == '__main__':
    main()
