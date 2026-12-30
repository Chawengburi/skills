"""Read-only query helper for the data warehouse on Cloudflare D1 (Python 3.10+, standard library only).

    python3 d1_query.py status
    python3 d1_query.py query   "SELECT ..." [--limit 200] [--format table|json|csv]

What it does for the skill
  * one database holds all sources (ht_gold_* hotel, fs_gold_* restaurant, sara_gold_* requests and repairs), so one query can join them; its ids are built in below
  * the token is never stored or printed by this script. It comes from:
      - a Claude Code cloud session: the environment's Network secret for api.cloudflare.com adds it to each request on the way out (the normal way)
      - else the env var DATA_WAREHOUSE_D1_TOKEN (CI, maintainers on their own computer)
  * `query` runs ONE read-only statement (SELECT / WITH) and prints a compact result. Writes are refused here and, with a D1 *Read* token, also by Cloudflare.
    The statement is wrapped in a row limit so a careless query cannot flood the conversation.

Exit codes: 0 ok - 2 bad usage / refused statement - 3 no token - 4 token rejected or lacks access - 5 Cloudflare / network error
"""
import argparse, csv, io, json, os, re, sys, time, urllib.error, urllib.request

API = os.environ.get('DATA_WAREHOUSE_API_BASE', 'https://api.cloudflare.com/client/v4').rstrip('/')
# where the data is (identifiers, not secrets: reading needs a token)
ACCOUNT_ID, DATABASE, DATABASE_ID = '5ba83cd54976b98682c8e1206b8386de', 'chaweng-db', '4592924b-212c-409c-bf41-812fcba95bd8'
CLOUD = os.environ.get('CLAUDE_CODE_REMOTE') == 'true'    # Claude Code cloud session
CLOUD_HELP = ('In the cloud environment settings (environment selector > gear icon), add a Network secret: host api.cloudflare.com, header Authorization, prefix Bearer, '
              'token = a Cloudflare API token with D1 Read. Then start a new session. Already added it to another environment? Start a new session with that environment selected - the secret only works in its own environment.')
FORBIDDEN = re.compile(r'\b(insert|update|delete|drop|alter|create|attach|detach|pragma|vacuum|reindex|truncate)\b|\breplace\s+into\b', re.I)
INTERNAL = re.compile(r'\b(sqlite_\w+|hoteltime_(?!stay_id\b)\w+|(?:ht|fs|sara)_pipeline_\w+|(?:ht|fs|sara)_gold_w_\w+)\b', re.I)   # hoteltime_stay_id is a real column of ht_gold_stay


class Fail(Exception):
    def __init__(self, msg, code=5): super().__init__(msg); self.code = code


# ───────────── statement check ─────────────
def strip(sql, blank_strings):
    """remove /* */ and -- comments that are outside string literals; optionally blank out string contents (so keyword checks cannot be fooled by text inside strings)"""
    out, i, n, q = [], 0, len(sql), False
    while i < n:
        c = sql[i]
        if q:
            if c == "'":
                if sql[i + 1:i + 2] == "'": out.append('' if blank_strings else "''"); i += 2; continue
                q = False; out.append("'"); i += 1; continue
            out.append('' if blank_strings else c); i += 1; continue
        if c == "'": q = True; out.append("'"); i += 1; continue
        if sql.startswith('--', i): j = sql.find('\n', i); i = n if j < 0 else j; continue
        if sql.startswith('/*', i): j = sql.find('*/', i + 2); i = n if j < 0 else j + 2; out.append(' '); continue
        out.append(c); i += 1
    return ''.join(out)


def check_sql(sql):
    """returns the statement (comments removed, no trailing semicolon) or raises Fail(code 2)"""
    s = strip(sql, True).strip().rstrip(';').strip()
    if not s: raise Fail('empty statement', 2)
    if ';' in s: raise Fail('only one statement is allowed (found ";" in the middle)', 2)
    if s.split(None, 1)[0].lower() not in ('select', 'with'): raise Fail('only SELECT / WITH ... SELECT statements are allowed', 2)
    m = FORBIDDEN.search(s)
    if m: raise Fail(f'read-only: "{m.group(0)}" is not allowed', 2)
    m = INTERNAL.search(s)
    if m: raise Fail(f'"{m.group(0)}" is not part of the published schema - query ht_gold_* / fs_gold_* / sara_gold_* tables only', 2)
    return strip(sql, False).strip().rstrip(';').strip()


# ───────────── credentials ─────────────
def token_source():
    if os.environ.get('DATA_WAREHOUSE_D1_TOKEN'): return os.environ['DATA_WAREHOUSE_D1_TOKEN'].strip(), 'environment variable DATA_WAREHOUSE_D1_TOKEN'
    return ('', 'Network secret of this cloud environment') if CLOUD else (None, None)    # '' = send no Authorization header, the proxy adds it


# ───────────── Cloudflare ─────────────
def call(method, path, token, body=None):
    for attempt in range(4):
        req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                     headers={**({'Authorization': 'Bearer ' + token} if token else {}), 'Content-Type': 'application/json', 'User-Agent': 'data-warehouse-skill/1'})
        try: return json.load(urllib.request.urlopen(req, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 3: time.sleep(2 ** attempt); continue
            try: return {**json.load(e), '_http': e.code}
            except Exception: return {'success': False, 'errors': [{'message': f'HTTP {e.code}'}], '_http': e.code}
        except (OSError, ValueError) as e:  # network errors, dropped connections, and non-JSON pages (Cloudflare's HTML error page)
            if attempt < 3: time.sleep(2 ** attempt); continue
            raise Fail(f'cannot reach Cloudflare: {e}' + (f'. In a cloud session this usually means api.cloudflare.com is blocked because this environment has no Network secret for it. {CLOUD_HELP}' if CLOUD and not token else ''), 5)


def errmsg(r): return '; '.join(e.get('message', '?') for e in r.get('errors', []))[:300] or 'unknown error'
def denied(r): return r.get('_http') in (401, 403) or any(e.get('code') in (9109, 10000, 6003, 6111) for e in r.get('errors', []))


def connect():
    """(token, account_id, database id); raises Fail(3) when there is no token"""
    token, _ = token_source()
    if token is None: raise Fail('NO TOKEN - run `python3 d1_query.py status` for instructions', 3)
    return token, ACCOUNT_ID, DATABASE_ID


def run_sql(token, account_id, db_id, sql):
    r = call('POST', f'/accounts/{account_id}/d1/database/{db_id}/query', token, {'sql': sql})
    if not r.get('success'):
        if denied(r) and not token: raise Fail(f'Cloudflare refused the request ({errmsg(r)}). The Network secret is missing, or its token is expired, revoked or without "D1 Read". {CLOUD_HELP}', 4)
        if denied(r): raise Fail(f'Cloudflare refused the token ({errmsg(r)}). It may be expired, revoked, or without "D1 Read" permission for this account. Set DATA_WAREHOUSE_D1_TOKEN to a valid token.', 4)
        raise Fail(f'query failed: {errmsg(r)}', 5)
    return (r['result'][0].get('results') or []) if r.get('result') else []


# ───────────── commands ─────────────
def cmd_status(a):
    token, src = token_source()
    if token is None:
        print('NO TOKEN. This skill reads the data from a Claude Code cloud session (claude.ai/code or the Claude app) whose environment has a Network secret for api.cloudflare.com.\n'
              'Setup: https://github.com/Chawengburi/skills/blob/main/docs/install-cloud.md\n'
              'Maintainers on their own computer: export DATA_WAREHOUSE_D1_TOKEN in their own terminal (never in the chat).'); return 3
    print(f'token found in {src}' if token else f'token expected from the {src}')
    account_id, db_id = ACCOUNT_ID, DATABASE_ID
    try: rows = run_sql(token, account_id, db_id, 'SELECT built_at, silver_latest_as_of, oracle_status FROM ht_gold_build')
    except Fail as e: print('TOKEN CHECK FAILED: ' + str(e)); return e.code
    if not rows: print('Connected, but ht_gold_build is empty - the pipeline has not published data yet.'); return 0
    r = rows[0]
    print(f'Connected to "{DATABASE}". Gold built {r["built_at"]} - newest source file {r["silver_latest_as_of"]} - self-checks: {r["oracle_status"]}')
    try: f = run_sql(token, account_id, db_id, 'SELECT built_at, oracle_fails, oracle_checks FROM fs_gold_build ORDER BY build_id DESC LIMIT 1')
    except Fail as e: f = None; print(f'Restaurant (FoodStory): cannot read fs_gold_build ({e}) - hotel data still works')
    if f is not None: print(f'Restaurant (FoodStory) Gold built {f[0]["built_at"]} - self-checks: ' + ('pass' if f[0]['oracle_fails'] == 0 else f'{f[0]["oracle_fails"]} of {f[0]["oracle_checks"]} failed') if f else 'Restaurant (FoodStory): fs_gold_build is empty - not published yet')
    try: s = run_sql(token, account_id, db_id, "SELECT (SELECT built_at FROM sara_gold_build ORDER BY build_id DESC LIMIT 1) AS built_at, (SELECT max(last_seen_at) FROM sara_gold_request) AS newest, "
                                               "(SELECT group_concat(DISTINCT result) FROM sara_gold_oracle_result) AS checks")
    except Fail as e: s = None; print(f'Requests (SARA): cannot read sara_gold_* ({e}) - the other data still works')
    if s is not None: print(f'Requests (SARA) Gold built {s[0]["built_at"]} - newest source file {s[0].get("newest")} - self-checks: {s[0].get("checks")}' if s and s[0].get('built_at') else 'Requests (SARA): sara_gold_build is empty - not published yet')
    v = call('GET', f'/accounts/{account_id}/tokens/verify', token)
    if not v.get('success'): v = call('GET', '/user/tokens/verify', token)
    if v.get('success') and v.get('result', {}).get('expires_on'): print(f'token expires: {v["result"]["expires_on"]}  (ask the user for a new token before then)')
    return 0


def fmt(rows, how):
    if how == 'json': return json.dumps(rows, ensure_ascii=False, indent=1)
    cols = list(rows[0].keys()) if rows else []
    if how == 'csv':
        b = io.StringIO(); w = csv.writer(b); w.writerow(cols); [w.writerow([r[c] for c in cols]) for r in rows]; return b.getvalue().rstrip('\n')
    cell = lambda v: ('NULL' if v is None else str(v)).replace('\n', ' ')
    cell = (lambda f: lambda v: (lambda s: s if len(s) <= 60 else s[:59] + '…')(f(v)))(cell)
    if not cols: return '(no rows)'
    w = [max(len(c), *(len(cell(r[c])) for r in rows)) for c in cols]
    line = lambda vals: ' | '.join(v.ljust(n) for v, n in zip(vals, w)).rstrip()
    return '\n'.join([line(cols), '-+-'.join('-' * n for n in w)] + [line([cell(r[c]) for c in cols]) for r in rows])


def cmd_query(a):
    stmt = check_sql(a.sql)
    token, account_id, db_id = connect()
    n = max(1, min(a.limit, 5000))
    rows = run_sql(token, account_id, db_id, f'SELECT * FROM (\n{stmt}\n) LIMIT {n}')
    print(fmt(rows, a.format))
    if a.format == 'table': print(f'\n({len(rows)} row{"s" if len(rows) != 1 else ""}' + (f'; limit {n} reached - narrow the query or raise --limit' if len(rows) >= n else '') + ')')
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0]); sub = p.add_subparsers(dest='cmd', required=True)
    for name in ('status', 'query'):
        s = sub.add_parser(name)
        if name == 'query': s.add_argument('sql'); s.add_argument('--limit', type=int, default=200); s.add_argument('--format', choices=('table', 'json', 'csv'), default='table')
    a = p.parse_args(argv)
    try: return {'status': cmd_status, 'query': cmd_query}[a.cmd](a)
    except Fail as e: print('ERROR: ' + str(e), file=sys.stderr); return e.code


if __name__ == '__main__': sys.exit(main())
