"""scripts/notify_discord.py posts the daily check result to a local HTTP server standing in for the Discord webhook."""
import contextlib, http.server, json, os, shutil, subprocess, sys, tempfile, threading, unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts', 'notify_discord.py')
RUN = 'https://github.com/Chawengburi/skills/actions/runs/42'


@contextlib.contextmanager
def fake_discord():
    """local HTTP server that records every posted JSON body"""
    posted = []
    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            posted.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
            self.send_response(204); self.end_headers()
        def log_message(self, *a): pass
    srv = http.server.HTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    try: yield f'http://127.0.0.1:{srv.server_port}/api/webhooks/1/secret-part', posted
    finally: srv.shutdown(); srv.server_close()


class Notify(unittest.TestCase):
    def notify(self, code, output, url):
        tmp = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, tmp)
        path = os.path.join(tmp, 'check.txt')
        with open(path, 'w', encoding='utf-8') as f: f.write(output)
        r = subprocess.run([sys.executable, SCRIPT, str(code), path], capture_output=True, text=True, timeout=60,
                           env={**os.environ, 'DISCORD_WEBHOOK_URL': url, 'RUN_URL': RUN})
        self.assertNotIn('secret-part', r.stdout + r.stderr)
        return r

    def test_success_posts_nothing(self):
        with fake_discord() as (url, posted):
            r = self.notify(0, 'OK: 3 Gold tables, all documented.\n', url)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(posted, [])

    def test_differences_are_posted_with_fix_command_and_run_link(self):
        out = ('In D1 but no catalog page:\n  ht_gold_guest\n\n'
               'Fix: python3 scripts/sync_schema.py update, fill in the TODOs, run update again, then check.\n')
        with fake_discord() as (url, posted):
            r = self.notify(1, out, url)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(posted), 1)
        msg = posted[0]['content']
        self.assertIn('check failed', msg)
        self.assertIn('In D1 but no catalog page:\n  ht_gold_guest', msg)
        self.assertIn('python3 scripts/sync_schema.py update', msg)
        self.assertIn(RUN, msg)
        self.assertNotIn('could not run', msg)

    def test_could_not_run_is_a_different_message(self):
        for code, why in ((2, 'bad usage'), (3, 'no credentials'), (4, 'token rejected'), (5, 'Cloudflare')):
            with self.subTest(code), fake_discord() as (url, posted):
                r = self.notify(code, 'ERROR: something broke\n', url)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(len(posted), 1)
                msg = posted[0]['content']
                self.assertIn('could not run', msg)
                self.assertIn(why, msg)
                self.assertIn('ERROR: something broke', msg)
                self.assertIn(RUN, msg)
                self.assertNotIn('check failed', msg)

    def test_long_differences_are_trimmed_to_discord_limit(self):
        out = 'Columns in D1 but not on the page:\n' + ''.join(f'  ht_gold_room.col_{i}\n' for i in range(500))
        with fake_discord() as (url, posted):
            r = self.notify(1, out, url)
        self.assertEqual(r.returncode, 0, r.stderr)
        msg = posted[0]['content']
        self.assertLessEqual(len(msg), 2000)
        self.assertIn('ht_gold_room.col_0\n', msg)
        self.assertIn('trimmed', msg)
        self.assertIn('python3 scripts/sync_schema.py update', msg)
        self.assertIn(RUN, msg)
        self.assertEqual(msg.count('```') % 2, 0)  # code block still closed

    def test_failed_post_exits_nonzero_without_printing_the_url(self):
        r = self.notify(1, 'x\n', 'http://127.0.0.1:9/api/webhooks/1/secret-part')
        self.assertNotEqual(r.returncode, 0)

    def test_missing_webhook_exits_nonzero(self):
        r = self.notify(1, 'x\n', '')
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('DISCORD_WEBHOOK_URL', r.stderr)


if __name__ == '__main__': unittest.main()
