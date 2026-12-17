"""The hosted server (`api/serve.py`, D191): pages, files and the API at one address.

Run with the project's Python, like the other web checks (tools/check.py, "web api").
"""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
sys.path.insert(0, ROOT)

from fastapi.testclient import TestClient  # noqa: E402

import serve  # noqa: E402


class TheHostedServer(unittest.TestCase):
    def setUp(self):
        self.dist = tempfile.mkdtemp(prefix='lrt-dist-')
        os.makedirs(os.path.join(self.dist, 'assets'))
        with open(os.path.join(self.dist, 'index.html'), 'w') as f:
            f.write('<!doctype html><title>app</title>')
        with open(os.path.join(self.dist, 'assets', 'main-abc.js'), 'w') as f:
            f.write('console.log(1)')
        with open(os.path.join(self.dist, 'logo.png'), 'wb') as f:
            f.write(b'png')
        with open(os.path.join(ROOT, 'api', 'serve.py')) as f:
            self.source = f.read()
        self.client = TestClient(serve.build(self.dist))

    def tearDown(self):
        shutil.rmtree(self.dist)

    def test_a_page_address_gets_the_app_not_the_servers_json(self):
        # /knowledge and /library are both app pages and server routes: the page wins.
        for path in ('/', '/knowledge', '/knowledge/method', '/library/demo-efta', '/analyze?x=1'):
            reply = self.client.get(path)
            self.assertEqual(reply.status_code, 200, path)
            self.assertIn('<title>app</title>', reply.text, path)
            self.assertEqual(reply.headers['cache-control'], 'no-cache', path)

    def test_the_api_answers_under_its_prefix(self):
        reply = self.client.get('/api/health')
        self.assertEqual(reply.status_code, 200)
        self.assertEqual(reply.headers['content-type'].split(';')[0], 'application/json')
        self.assertEqual(self.client.get('/api/library').status_code, 200)

    def test_built_files_are_served_as_themselves(self):
        self.assertEqual(self.client.get('/assets/main-abc.js').text, 'console.log(1)')
        self.assertEqual(self.client.get('/logo.png').content, b'png')

    def test_no_file_outside_the_build_is_served(self):
        reply = self.client.get('/..%2F..%2Fapi%2Fkeys.py')
        self.assertNotIn('KEYS', reply.text)
        self.assertNotIn('KEYS', self.client.get('/../api/keys.py').text)

    def test_an_unbuilt_app_says_so(self):
        empty = tempfile.mkdtemp(prefix='lrt-empty-')
        try:
            reply = TestClient(serve.build(empty)).get('/')
            self.assertEqual(reply.status_code, 503)
            self.assertIn('npm run build', reply.text)
        finally:
            shutil.rmtree(empty)


class SecurityReview(unittest.TestCase):
    """Roadmap M6 step 2, first pass (December 12, 2026)."""

    def setUp(self):
        self.dist = tempfile.mkdtemp(prefix='lrt-dist-')
        with open(os.path.join(self.dist, 'index.html'), 'w') as f:
            f.write('<!doctype html><title>app</title>')
        self.client = TestClient(serve.build(self.dist))

    def tearDown(self):
        shutil.rmtree(self.dist)

    def test_every_reply_carries_the_safety_settings(self):
        for path in ('/', '/knowledge', '/api/health', '/api/library'):
            reply = self.client.get(path)
            for name, value in serve.SECURITY_HEADERS.items():
                self.assertEqual(reply.headers.get(name), value, (path, name))

    def test_the_development_route_listing_is_not_served(self):
        for path in ('/api/docs', '/api/openapi.json', '/api/redoc'):
            reply = self.client.get(path)
            self.assertNotIn('swagger', reply.text.lower(), path)
            self.assertNotIn('"openapi"', reply.text, path)

    def test_the_visitor_address_comes_from_flys_header_only_on_fly(self):
        import web
        from starlette.requests import Request

        def request(headers):
            return Request({'type': 'http', 'client': ('10.0.0.9', 1), 'method': 'GET', 'path': '/',
                            'headers': [(k.encode(), v.encode()) for k, v in headers.items()]})
        spoof = {'x-forwarded-for': '1.2.3.4', 'fly-client-ip': '5.6.7.8'}
        saved = os.environ.pop('FLY_APP_NAME', None)
        try:
            self.assertEqual(web.client_address(request(spoof)), '10.0.0.9')
            os.environ['FLY_APP_NAME'] = 'legislative-red-team'
            self.assertEqual(web.client_address(request(spoof)), '5.6.7.8')
            self.assertEqual(web.client_address(request({'x-forwarded-for': '1.2.3.4'})), '10.0.0.9')
        finally:
            os.environ.pop('FLY_APP_NAME', None)
            if saved is not None:
                os.environ['FLY_APP_NAME'] = saved

    def test_the_hosted_start_does_not_trust_forwarded_addresses(self):
        with open(os.path.join(ROOT, 'tools', 'start_hosted.sh')) as f:
            self.assertNotIn('forwarded-allow-ips', f.read())


if __name__ == '__main__':
    unittest.main()
