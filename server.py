"""Локальный просмотр сайта и тестов. Только чтение, без обработки обращений."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from mimetypes import guess_type
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
SITE = ROOT / 'dist'
MIME = {'.js': 'application/javascript', '.woff': 'font/woff', '.webp': 'image/webp',
        '.svg': 'image/svg+xml', '.css': 'text/css', '.html': 'text/html'}


def resolve_asset(url):
    path = unquote(urlsplit(url).path)
    if path == '/check.html':
        return ROOT / 'check.html'
    if path.startswith('/dist/'):
        path = path[5:]
    if path == '/':
        path = '/index.html'
    parts = path.split('/')[1:]
    if any(not part or part.startswith('.') or '\\' in part or ':' in part for part in parts):
        return None
    target = SITE.joinpath(*parts).resolve()
    if SITE not in target.parents or not target.is_file():
        return None
    return target


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        target = resolve_asset(self.path)
        if target is None:
            self.send_error(404)
            return
        data = target.read_bytes()
        mime = MIME.get(target.suffix.lower()) or guess_type(target.name)[0] or 'application/octet-stream'
        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(data)

    do_HEAD = do_GET

    def do_POST(self):
        self.send_error(405, 'Form delivery is disabled')


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1', 8000), Handler) as server:
        print('Сайт  http://127.0.0.1:8000/')
        print('Проверки  http://127.0.0.1:8000/check.html')
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
