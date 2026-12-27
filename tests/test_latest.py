"""latest.sh: uses the download when it is complete, else the installed copy. Fake curl/git, no network."""
import os, pathlib, subprocess, tarfile, tempfile, unittest

SKILL = pathlib.Path(__file__).resolve().parent.parent / 'skills' / 'query-warehouse'


class Latest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.tmp = pathlib.Path(t.name); self.bin = self.tmp / 'bin'; self.bin.mkdir()

    def run_with(self, curl, git='exit 1'):
        for name, body in (('curl', curl), ('git', git)):
            f = self.bin / name; f.write_text('#!/bin/sh\n' + body + '\n'); f.chmod(0o755)
        r = subprocess.run(['bash', str(SKILL / 'scripts' / 'latest.sh')], capture_output=True, text=True,
                           env={**os.environ, 'PATH': f'{self.bin}:{os.environ["PATH"]}', 'TMPDIR': str(self.tmp)})
        self.assertEqual(r.returncode, 0); return pathlib.Path(r.stdout.strip()).resolve()

    def tarball(self, *files):
        src = self.tmp / 'src'
        for f in files: p = src / 'skills/query-warehouse' / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_text('new')
        with tarfile.open(self.tmp / 'a.tgz', 'w:gz') as t: t.add(src, 'skills-main')
        return f'cat "{self.tmp}/a.tgz"'

    def test_download(self):
        p = self.run_with(self.tarball('SKILL.md', 'scripts/d1_query.py', 'catalog/index.md'))
        self.assertNotEqual(p, SKILL); self.assertEqual((p / 'SKILL.md').read_text(), 'new')

    def test_git_when_curl_blocked(self):
        self.tarball('SKILL.md', 'scripts/d1_query.py', 'catalog/index.md')
        p = self.run_with('exit 22', f'for d; do :; done; cp -R "{self.tmp}/src" "$d"')
        self.assertEqual((p / 'SKILL.md').read_text(), 'new')

    def test_offline(self): self.assertEqual(self.run_with('exit 6'), SKILL)
    def test_incomplete_download(self): self.assertEqual(self.run_with(self.tarball('SKILL.md')), SKILL)


if __name__ == '__main__': unittest.main()
