"""Локальные проверки файлов без сетевых обращений."""
from html.parser import HTMLParser
import re
import unittest
from unittest.mock import Mock
from server import Handler, SITE, resolve_asset


class HTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = []
        self.controls = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if 'id' in values:
            self.ids.append(values['id'])
        for key in ('href', 'src'):
            if values.get(key):
                self.links.append(values[key])
        for key in ('aria-controls', 'aria-labelledby', 'aria-describedby', 'data-open'):
            self.controls.extend(values.get(key, '').split())


class SiteTests(unittest.TestCase):
    def test_assets_and_targets(self):
        html = HTML()
        html.feed((SITE / 'index.html').read_text(encoding='utf-8'))
        self.assertEqual(len(html.ids), len(set(html.ids)))
        for key in html.controls:
            self.assertIn(key, html.ids)
        for link in html.links:
            if link.startswith('#'):
                self.assertIn(link[1:], html.ids)
            elif not link.startswith(('https://', 'tel:', 'mailto:')):
                self.assertTrue(resolve_asset('/' + link), link)
        css = (SITE / 'style.css').read_text(encoding='utf-8')
        for link in re.findall(r'url\("(assets/[^"]+)"\)', css):
            self.assertTrue(resolve_asset('/' + link), link)

    def test_local_routes(self):
        for path in ('/', '/check.html', '/dist/index.html', '/assets/themis.webp', '/dist/style.css?v=1'):
            self.assertTrue(resolve_asset(path).is_file())
        for path in ('/.env', '/server.py', '/api/request', '/dist/../server.py', '/%2E%2E/server.py', '/.git/config'):
            self.assertIsNone(resolve_asset(path))

    def test_no_outgoing_form(self):
        handler = Mock()
        Handler.do_POST(handler)
        self.assertEqual(handler.send_error.call_args[0][0], 405)
        for path in SITE.glob('*.js'):
            self.assertNotRegex(path.read_text(encoding='utf-8'), r'fetch\s*\(|XMLHttpRequest|sendBeacon|/api/request')
        self.assertIn("form-action 'none'", (SITE / 'index.html').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
