"""d1_query.py: how it finds the token and explains a missing one."""
import http.server, os, subprocess, sys, threading, unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'query-warehouse', 'scripts', 'd1_query.py')


class CloudSession(unittest.TestCase):
    """in a cloud session the request goes out without a token (the Network secrets proxy adds it)"""
    def run_status(self, ok, remote):
        seen = []
        class H(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers['Content-Length'])); seen.append((self.path, self.headers.get('Authorization')))
                body = b'{"success": true, "result": [{"results": []}]}' if ok else b'{"success": false, "errors": [{"code": 10000, "message": "Authentication error"}]}'
                self.send_response(200 if ok else 403); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
            def log_message(self, *a): pass
        srv = http.server.HTTPServer(('127.0.0.1', 0), H); self.addCleanup(srv.server_close)
        threading.Thread(target=srv.serve_forever, daemon=True).start(); self.addCleanup(srv.shutdown)
        env = {k: v for k, v in os.environ.items() if k not in ('DATA_WAREHOUSE_D1_TOKEN', 'CLAUDE_CODE_REMOTE')}
        env.update({'DATA_WAREHOUSE_API_BASE': f'http://127.0.0.1:{srv.server_port}', **({'CLAUDE_CODE_REMOTE': 'true'} if remote else {})})
        return subprocess.run([sys.executable, SCRIPT, 'status'], capture_output=True, text=True, env=env, timeout=60), seen

    def test_sends_no_token(self):
        r, seen = self.run_status(ok=True, remote=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(seen), 1); self.assertIsNone(seen[0][1]); self.assertIn('/d1/database/', seen[0][0])

    def test_missing_secret_explains_the_fix(self):
        r, _ = self.run_status(ok=False, remote=True)
        self.assertEqual(r.returncode, 4); self.assertIn('Network secret', r.stdout)

    def test_computer_without_token_explains_setup(self):
        r, seen = self.run_status(ok=True, remote=False)
        self.assertEqual((r.returncode, seen), (3, [])); self.assertIn('NO TOKEN', r.stdout); self.assertIn('install-cloud.md', r.stdout)

    def test_blocked_host_points_to_the_secret(self):
        env = {**{k: v for k, v in os.environ.items() if k != 'DATA_WAREHOUSE_D1_TOKEN'},
               'DATA_WAREHOUSE_API_BASE': 'http://127.0.0.1:9', 'CLAUDE_CODE_REMOTE': 'true'}
        r = subprocess.run([sys.executable, SCRIPT, 'query', 'SELECT 1'], capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(r.returncode, 5); self.assertIn('Network secret', r.stderr)


class EnvToken(unittest.TestCase):
    """on a computer the env var token is sent, to the built-in account and database"""
    def test_only_token_needed(self):
        seen = []
        class H(http.server.BaseHTTPRequestHandler):
            def reply(self, body):
                self.send_response(200); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
            def do_GET(self):
                self.reply(b'{"success": true, "result": {}}')
            def do_POST(self):
                self.rfile.read(int(self.headers['Content-Length'])); seen.append((self.path, self.headers.get('Authorization')))
                self.reply(b'{"success": true, "result": [{"results": [{"built_at": "t", "silver_latest_as_of": "t", "oracle_status": "pass", "oracle_fails": 0, "oracle_checks": 1}]}]}')
            def log_message(self, *a): pass
        srv = http.server.HTTPServer(('127.0.0.1', 0), H); self.addCleanup(srv.server_close)
        threading.Thread(target=srv.serve_forever, daemon=True).start(); self.addCleanup(srv.shutdown)
        env = {**{k: v for k, v in os.environ.items() if k != 'CLAUDE_CODE_REMOTE'},
               'DATA_WAREHOUSE_D1_TOKEN': 'tok', 'DATA_WAREHOUSE_API_BASE': f'http://127.0.0.1:{srv.server_port}'}
        r = subprocess.run([sys.executable, SCRIPT, 'status'], capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(seen[0], ('/accounts/5ba83cd54976b98682c8e1206b8386de/d1/database/4592924b-212c-409c-bf41-812fcba95bd8/query', 'Bearer tok'))
        self.assertIn('chaweng-db', r.stdout)
        self.assertIn('Requests (SARA) Gold built t', r.stdout)


if __name__ == '__main__': unittest.main()
