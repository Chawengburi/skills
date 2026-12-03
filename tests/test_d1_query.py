"""--mask-pii fails closed: with columns.json missing or broken it refuses before fetching any data."""
import os, shutil, subprocess, sys, tempfile, unittest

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


if __name__ == '__main__': unittest.main()
