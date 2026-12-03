"""End-to-end tests for scripts/sync_schema.py: build a SQLite database from test DDL, copy a test skill folder, run the real command."""
import contextlib, glob, http.server, json, os, shutil, threading, sqlite3, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'scripts', 'sync_schema.py')
FIXTURES = os.path.join(HERE, 'fixtures')


class Check(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.tmp)
        self.skill = os.path.join(self.tmp, 'skill'); shutil.copytree(os.path.join(FIXTURES, 'skill'), self.skill)
        self.db = os.path.join(self.tmp, 'd1.sqlite')
        self.sql(open(os.path.join(FIXTURES, 'gold.sql'), encoding='utf-8').read())

    def sql(self, s):
        with contextlib.closing(sqlite3.connect(self.db)) as c: c.executescript(s)

    def check(self, *args, env=None):
        r = subprocess.run([sys.executable, SCRIPT, 'check', '--sqlite', self.db, '--skill-dir', self.skill, *args],
                           capture_output=True, text=True, env={**os.environ, **(env or {})})
        return r.returncode, r.stdout + r.stderr

    def test_in_sync_passes(self):
        code, out = self.check()
        self.assertEqual(code, 0, out)

    def test_new_table_is_reported_with_fix_command(self):
        self.sql('CREATE TABLE ht_gold_guest (guest_id TEXT PRIMARY KEY);')
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('In D1 but no catalog page:\n  ht_gold_guest\n', out)
        self.assertIn('python3 scripts/sync_schema.py update', out)
        self.assertNotIn('Catalog page but not in D1', out)

    def test_removed_table_is_reported(self):
        self.sql('DROP VIEW ht_gold_room_count;')
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('Catalog page but not in D1:\n  ht_gold_room_count\n', out)
        self.assertNotIn('no catalog page', out)

    def test_new_column_is_reported(self):
        self.sql('ALTER TABLE ht_gold_room ADD COLUMN floor INTEGER;')
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('Columns in D1 but not on the page:\n  ht_gold_room.floor\n', out)
        self.assertIn('python3 scripts/sync_schema.py update', out)
        for other in ('Columns on the page but not in D1', 'type changed'): self.assertNotIn(other, out)

    def test_removed_column_is_reported(self):
        self.sql('ALTER TABLE ht_gold_build DROP COLUMN built_at;')
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('Columns on the page but not in D1:\n  ht_gold_build.built_at\n', out)
        for other in ('Columns in D1 but not on the page', 'type changed'): self.assertNotIn(other, out)

    def test_retyped_column_is_reported(self):
        self.sql('DROP TABLE ht_gold_build; CREATE TABLE ht_gold_build (id TEXT PRIMARY KEY, built_at TEXT NOT NULL);')
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('Column type changed (page -> D1):\n  ht_gold_build.id: integer -> text\n', out)
        for other in ('Columns in D1 but not on the page', 'Columns on the page but not in D1'): self.assertNotIn(other, out)

    def test_current_catalog_pages_parse(self):
        """the real skill folder: check may report drift, but must not fail to read a page"""
        shutil.rmtree(self.skill); shutil.copytree(os.path.join(HERE, '..', 'skills', 'query-warehouse'), self.skill)
        code, out = self.check()
        self.assertIn(code, (0, 1), out)
        self.assertNotIn('ERROR', out)

    def test_out_of_scope_objects_are_never_reported(self):
        self.sql('CREATE TABLE fs_gold_menu (id INTEGER); CREATE TABLE ht_gold_w_guest (id TEXT); CREATE TABLE fs_gold_w_menu (id INTEGER);'
                 'CREATE TABLE ht_silver_guest (id TEXT); CREATE VIEW fs_gold_sales AS SELECT 1 AS x;')
        code, out = self.check()
        self.assertEqual(code, 0, out)
        for name in ('fs_gold', '_gold_w_', 'silver', 'pipeline', 'sqlite_'): self.assertNotIn(name, out)

    def test_check_changes_nothing(self):
        self.sql('CREATE TABLE ht_gold_guest (guest_id TEXT); DROP TABLE ht_gold_build;')
        before = snapshot(self.skill)
        self.assertEqual(self.check()[0], 1)
        self.assertEqual(snapshot(self.skill), before)


class CouldNotRun(unittest.TestCase):
    """live D1 path: exit codes match d1_query.py, and the token never appears in the output"""
    TOKEN = 'sentinel-token-do-not-print-123'

    def setUp(self):
        self.home = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.home)

    def check(self, api):
        env = {**os.environ, 'DATA_WAREHOUSE_HOME': self.home, 'DATA_WAREHOUSE_D1_TOKEN': self.TOKEN, 'DATA_WAREHOUSE_API_BASE': api}
        r = subprocess.run([sys.executable, SCRIPT, 'check'], capture_output=True, text=True, env=env, timeout=60)
        self.assertNotIn(self.TOKEN, r.stdout + r.stderr)
        return r.returncode

    def login(self):
        with open(os.path.join(self.home, 'credentials.json'), 'w') as f:
            json.dump({'account_id': 'acc', 'databases': {'hoteltime': {'name': 'db', 'id': 'db-id'}}}, f)

    def test_no_credentials_exits_3(self):
        env = {k: v for k, v in os.environ.items() if k != 'DATA_WAREHOUSE_D1_TOKEN'}
        r = subprocess.run([sys.executable, SCRIPT, 'check'], capture_output=True, text=True, env={**env, 'DATA_WAREHOUSE_HOME': self.home})
        self.assertEqual(r.returncode, 3, r.stderr)

    def test_rejected_token_exits_4(self):
        self.login()
        with fake_cloudflare(401, 10000) as api: self.assertEqual(self.check(api), 4)

    def test_cloudflare_error_exits_5(self):
        self.login()
        with fake_cloudflare(400, 7500) as api: self.assertEqual(self.check(api), 5)


def snapshot(folder):
    return {p: open(p, 'rb').read() for p in glob.glob(os.path.join(folder, '**', '*'), recursive=True) if os.path.isfile(p)}


@contextlib.contextmanager
def fake_cloudflare(status, cf_code):
    """local HTTP server answering every request with a Cloudflare-style error"""
    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.dumps({'success': False, 'errors': [{'code': cf_code, 'message': 'nope'}]}).encode()
            self.send_response(status); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
        def log_message(self, *a): pass
    srv = http.server.HTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    try: yield f'http://127.0.0.1:{srv.server_port}'
    finally: srv.shutdown()


if __name__ == '__main__': unittest.main()
