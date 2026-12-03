"""Post a failed query-warehouse check to Discord (Python 3.10+, standard library only).

    DISCORD_WEBHOOK_URL=... RUN_URL=... python3 scripts/notify_discord.py <check exit code> <file with check output>

Exit code 0 posts nothing. 1 posts the differences (trimmed to Discord's 2000-character limit), the fix command and the run link.
2-5 post a separate "could not run" message. The webhook URL is never printed.
"""
import json, os, sys, urllib.error, urllib.request

LIMIT = 2000  # Discord's limit for one message
FIX = 'Fix: `python3 scripts/sync_schema.py update`, fill in the TODOs, run `update` again, then `check`, and open a PR.'
WHY = {2: 'bad usage', 3: 'no credentials (missing secret?)', 4: 'token rejected (expired or revoked?)', 5: 'Cloudflare / network error'}


def message(code, output, run_url):
    if code == 1:
        head = '**query-warehouse check failed**: the catalog differs from live D1.'
        body = ''.join(l for l in output.splitlines(keepends=True) if not l.startswith('Fix:')).strip()
        tail = f'{FIX}\nRun: {run_url}'
    else:
        head = (f'**query-warehouse check could not run** (exit {code}: {WHY.get(code, "unknown error")}). '
                'Usually an expired token, Cloudflare being down, or a missing secret.')
        body, tail = output.strip(), f'Run: {run_url}'
    room = LIMIT - len(f'{head}\n```\n\n```\n{tail}')
    if len(body) > room:
        cut = '\n... (trimmed, full list in the run)'
        body = body[:room - len(cut)].rsplit('\n', 1)[0] + cut
    return f'{head}\n```\n{body}\n```\n{tail}'


def main(argv):
    if len(argv) != 3 or not argv[1].isdigit(): print('usage: notify_discord.py <check exit code> <output file>', file=sys.stderr); return 2
    code, output = int(argv[1]), open(argv[2], encoding='utf-8').read()
    if code == 0: return 0
    url = os.environ.get('DISCORD_WEBHOOK_URL', '').strip()
    if not url: print('ERROR: DISCORD_WEBHOOK_URL is not set', file=sys.stderr); return 3
    req = urllib.request.Request(url, data=json.dumps({'content': message(code, output, os.environ.get('RUN_URL', ''))}).encode(),
                                 headers={'Content-Type': 'application/json', 'User-Agent': 'chawengburi-skills-check/1'})  # Discord refuses urllib's default agent
    try: urllib.request.urlopen(req, timeout=30)
    except (urllib.error.URLError, TimeoutError) as e:
        # HTTPError and URLError text holds no URL, so the webhook secret stays out of the log
        print(f'ERROR: could not post to Discord: {getattr(e, "code", None) or getattr(e, "reason", e)}', file=sys.stderr); return 5
    print('posted to Discord'); return 0


if __name__ == '__main__': sys.exit(main(sys.argv))
