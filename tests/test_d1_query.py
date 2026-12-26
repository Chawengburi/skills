"""d1_query.py: --mask-pii fails closed, and the env vars alone are enough to connect."""
import http.server, json, os, shutil, subprocess, sys, tempfile, threading, unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'query-warehouse', 'scripts', 'd1_query.py')


class MaskPiiFailsClosed(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, tmp)
        os.makedirs(os.path.join(tmp, 'skill', 'scripts'))
        self.script = shutil.copy(SCRIPT, os.path.join(tmp, 'skill', 'scripts'))  # a skill folder with no columns.json next to it
        self.columns = os.path.join(tmp, 'skill', 'columns.json')
        # a token and a dead API address: if the PII check did not stop it first, the query would try to connect
        self.env = {**os.environ, 'DATA_WAREHOUSE_HOME': tmp, 'DATA_WAREHOUSE_D1_TOKEN': 'x', 'DATA_WAREHOUSE_API_BASE': 'http://127.0.0.1:9'}

    def query(self):
        return subprocess.run([sys.executable, self.script, 'query', 'SELECT 1 AS n', '--mask-pii'], capture_output=True, text=True, env=self.env, timeout=60)

    def test_missing_columns_json_refuses(self):
        r = self.query()
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn('refusing to print unmasked data', r.stderr)
        self.assertEqual(r.stdout, '')

    def test_broken_columns_json_refuses(self):
        for text in ('{not json', '{"tables": {}}'):  # bad JSON, and JSON with no pii_columns
            with self.subTest(text):
                with open(self.columns, 'w', encoding='utf-8') as f: f.write(text)
                r = self.query()
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn('refusing to print unmasked data', r.stderr)
                self.assertEqual(r.stdout, '')


class ConnectsFromEnv(unittest.TestCase):
    """DATA_WAREHOUSE_ACCOUNT_ID + DATA_WAREHOUSE_DATABASE replace `login`; a stored login wins over them"""
    def setUp(self):
        self.home = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.home)
        self.seen = seen = []; self.reject = False
        test = self

        class H(http.server.BaseHTTPRequestHandler):
            def reply(self):
                self.rfile.read(int(self.headers.get('Content-Length') or 0)); seen.append((self.command, self.path.split('?')[0]))
                if test.reject: out = {'success': False, 'errors': [{'code': 10000, 'message': 'nope'}]}
                elif self.command == 'GET': out = {'success': True, 'result': [{'name': 'other', 'uuid': 'other-id'}, {'name': 'db', 'uuid': 'db-id'}]}
                else: out = {'success': True, 'result': [{'results': [{'n': 1}]}]}
                body = json.dumps(out).encode()
                self.send_response(401 if test.reject else 200); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
            do_GET = do_POST = reply
            def log_message(self, *a): pass
        srv = http.server.HTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close); self.addCleanup(srv.shutdown)
        self.env = {**os.environ, 'DATA_WAREHOUSE_HOME': self.home, 'DATA_WAREHOUSE_D1_TOKEN': 'x', 'DATA_WAREHOUSE_API_BASE': f'http://127.0.0.1:{srv.server_port}',
                    'DATA_WAREHOUSE_ACCOUNT_ID': 'acc', 'DATA_WAREHOUSE_DATABASE': 'db'}

    def query(self, *args):
        return subprocess.run([sys.executable, SCRIPT, 'query', 'SELECT 1 AS n', '--format', 'csv', *args], capture_output=True, text=True, env=self.env, timeout=60)

    def test_env_vars_are_enough(self):
        r = self.query()
        self.assertEqual((r.returncode, r.stdout), (0, 'n\n1\n'), r.stderr)
        self.assertEqual(self.seen, [('GET', '/accounts/acc/d1/database'), ('POST', '/accounts/acc/d1/database/db-id/query')])
        self.assertEqual(os.listdir(self.home), [])  # nothing written to disk

    def test_stored_login_wins(self):
        with open(os.path.join(self.home, 'credentials.json'), 'w') as f:
            json.dump({'account_id': 'stored', 'databases': {'hoteltime': {'name': 's', 'id': 's-id'}}}, f)
        self.assertEqual(self.query().returncode, 0)
        self.assertEqual(self.seen, [('POST', '/accounts/stored/d1/database/s-id/query')])

    def test_one_variable_missing_exits_3(self):
        for k in ('DATA_WAREHOUSE_ACCOUNT_ID', 'DATA_WAREHOUSE_DATABASE'):
            with self.subTest(k):
                keep = self.env.pop(k); r = self.query(); self.env[k] = keep
                self.assertEqual(r.returncode, 3, r.stderr)
        self.assertEqual(self.seen, [])

    def test_other_alias_does_not_use_env_database(self):
        self.assertEqual(self.query('--alias', 'elsewhere').returncode, 3)
        self.assertEqual(self.seen, [])

    def test_unknown_database_exits_2(self):
        self.env['DATA_WAREHOUSE_DATABASE'] = 'typo'
        self.assertEqual(self.query().returncode, 2)

    def test_rejected_token_exits_4(self):
        self.reject = True
        self.assertEqual(self.query().returncode, 4)


if __name__ == '__main__': unittest.main()
