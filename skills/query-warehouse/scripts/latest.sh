#!/usr/bin/env bash
# Prints the folder of the newest query-warehouse skill: a fresh download of main, or this installed copy when GitHub cannot be reached.
# Why: claude.ai does not reliably re-sync the plugin after a push. Always exits 0, so a failed download never blocks a question.
set -uo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
repo=Chawengburi/skills
ok() { [ -s "$1/SKILL.md" ] && [ -s "$1/scripts/d1_query.py" ] && [ -s "$1/catalog/index.md" ]; }

if tmp="$(mktemp -d)"; then
  mkdir "$tmp/tar"
  if curl -fsSL --connect-timeout 5 --max-time 20 "https://codeload.github.com/$repo/tar.gz/refs/heads/main" 2>/dev/null | tar -xz -C "$tmp/tar" --strip-components=1 2>/dev/null \
    && ok "$tmp/tar/skills/query-warehouse"; then echo "$tmp/tar/skills/query-warehouse"; exit 0; fi
  if GIT_TERMINAL_PROMPT=0 git -c http.lowSpeedLimit=1000 -c http.lowSpeedTime=10 clone -q --depth 1 --branch main "https://github.com/$repo.git" "$tmp/git" </dev/null >/dev/null 2>&1 \
    && ok "$tmp/git/skills/query-warehouse"; then echo "$tmp/git/skills/query-warehouse"; exit 0; fi
  rm -rf "$tmp"
fi
echo "could not download the latest version, using the installed copy" >&2
echo "$here"
