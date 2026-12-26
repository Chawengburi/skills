"""Read-only query helper for the data warehouse on Cloudflare D1 (Python 3.10+, standard library only).

    python3 d1_query.py status  [--alias hoteltime]
    python3 d1_query.py login   --alias hoteltime --database <D1 database name> [--account-id <id>]
    python3 d1_query.py query   "SELECT ..." [--alias hoteltime] [--limit 200] [--format table|json|csv] [--mask-pii]
    python3 d1_query.py logout  [--alias hoteltime]

What it does for the skill
  * finds the access token (env var DATA_WAREHOUSE_D1_TOKEN, else the credentials file), checks that it works, and says what to do if it does not
  * finds the database: what `login` stored, else the env vars DATA_WAREHOUSE_ACCOUNT_ID and DATA_WAREHOUSE_DATABASE. With all three env vars set, no `login` is needed.
  * `login` asks for the token with a hidden prompt (or one line on stdin), verifies it against Cloudflare, and stores it in a file only the current user can read:
        ~/.config/data-warehouse/credentials.json   (directory mode 700, file mode 600; override the folder with DATA_WAREHOUSE_HOME)
    The token is never printed and never passed on a command line.
  * `query` runs ONE read-only statement (SELECT / WITH) and prints a compact result. Writes are refused here and, with a D1 *Read* token, also by Cloudflare.
    The statement is wrapped in a row limit so a careless query cannot flood the conversation.

Exit codes: 0 ok - 2 bad usage / refused statement - 3 no credentials - 4 token rejected or lacks access - 5 Cloudflare / network error
"""
import argparse, csv, getpass, io, json, os, re, stat, sys, time, urllib.error, urllib.request

API = os.environ.get('DATA_WAREHOUSE_API_BASE', 'https://api.cloudflare.com/client/v4').rstrip('/')
HOME = os.environ.get('DATA_WAREHOUSE_HOME') or os.path.join(os.path.expanduser('~'), '.config', 'data-warehouse')
CRED = os.path.join(HOME, 'credentials.json')
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_ALIAS = 'hoteltime'    # the data source whose columns.json sits next to this copy of the script
FORBIDDEN = re.compile(r'\b(insert|update|delete|drop|alter|create|attach|detach|pragma|vacuum|reindex|truncate)\b|\breplace\s+into\b', re.I)
INTERNAL = re.compile(r'\b(sqlite_\w+|hoteltime_(?!stay_id\b)\w+|(?:ht|fs)_pipeline_\w+|(?:ht|fs)_gold_w_\w+)\b', re.I)   # hoteltime_stay_id is a real column of ht_gold_stay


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
    if m: raise Fail(f'"{m.group(0)}" is not part of the published schema - query ht_gold_* / fs_gold_* tables only', 2)
    return strip(sql, False).strip().rstrip(';').strip()


# ───────────── credentials ─────────────
def load():
    try: return json.load(open(CRED, encoding='utf-8'))
    except FileNotFoundError: return {}
    except (OSError, ValueError): raise Fail(f'credentials file {CRED} is unreadable or corrupt - run `logout` then `login` again', 3)


def save(cred):
    os.makedirs(HOME, mode=0o700, exist_ok=True)
    os.chmod(HOME, 0o700)
    tmp = CRED + '.tmp'
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as f: json.dump(cred, f, indent=1)
    os.chmod(tmp, 0o600); os.replace(tmp, CRED)


def token_source():
    if os.environ.get('DATA_WAREHOUSE_D1_TOKEN'): return os.environ['DATA_WAREHOUSE_D1_TOKEN'].strip(), 'environment variable DATA_WAREHOUSE_D1_TOKEN'
    t = load().get('token')
    return (t, f'file {CRED}') if t else (None, None)


# ───────────── Cloudflare ─────────────
def call(method, path, token, body=None):
    for attempt in range(4):
        req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                     headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json', 'User-Agent': 'data-warehouse-skill/1'})
        try: return json.load(urllib.request.urlopen(req, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 3: time.sleep(2 ** attempt); continue
            try: return json.load(e)
            except Exception: return {'success': False, 'errors': [{'message': f'HTTP {e.code}'}], '_http': e.code}
        except (OSError, ValueError) as e:  # network errors, dropped connections, and non-JSON pages (Cloudflare's HTML error page)
            if attempt < 3: time.sleep(2 ** attempt); continue
            raise Fail(f'cannot reach Cloudflare: {e}', 5)


def errmsg(r): return '; '.join(e.get('message', '?') for e in r.get('errors', []))[:300] or 'unknown error'
def denied(r): return r.get('_http') in (401, 403) or any(e.get('code') in (9109, 10000, 6003, 6111) for e in r.get('errors', []))


def find_database(token, account_id, name):
    """{'name', 'id'} of the D1 database with this name"""
    r = call('GET', f'/accounts/{account_id}/d1/database?per_page=100', token)
    if not r.get('success'): raise Fail(('token rejected: ' if denied(r) else 'cannot list databases: ') + errmsg(r), 4 if denied(r) else 5)
    hit = [d for d in r['result'] if d['name'] == name]
    if len(hit) != 1: raise Fail(f'database "{name}" not found in this account (found: {[d["name"] for d in r["result"]]})', 2)
    return {'name': name, 'id': hit[0]['uuid']}


def resolve_database(cred, alias, token):
    """(account_id, database) for an alias: what `login` stored, else the env vars (this skill's own alias only)"""
    db = (cred.get('databases') or {}).get(alias)
    if cred.get('account_id') and db: return cred['account_id'], db
    account_id, name = (os.environ.get(k, '').strip() for k in ('DATA_WAREHOUSE_ACCOUNT_ID', 'DATA_WAREHOUSE_DATABASE'))
    if alias == SKILL_ALIAS and account_id and name: return account_id, find_database(token, account_id, name)
    hint = ', or set DATA_WAREHOUSE_ACCOUNT_ID and DATA_WAREHOUSE_DATABASE' if alias == SKILL_ALIAS else ''
    raise Fail(f'alias "{alias}" is not set up - run: python3 d1_query.py login --alias {alias} --database <name>{hint}', 3)


def connect(alias):
    """(token, account_id, database id) for an alias, from the env vars / credentials file; raises Fail(3) when not set up"""
    token, _ = token_source()
    if not token: raise Fail('NO CREDENTIALS - run `python3 d1_query.py status` for instructions', 3)
    account_id, db = resolve_database(load(), alias, token)
    return token, account_id, db['id']


def run_sql(token, account_id, db_id, sql):
    r = call('POST', f'/accounts/{account_id}/d1/database/{db_id}/query', token, {'sql': sql})
    if not r.get('success'):
        if denied(r): raise Fail(f'Cloudflare refused the token ({errmsg(r)}). It may be expired, revoked, or without "D1 Read" permission for this account. Run `login` with a valid token.', 4)
        raise Fail(f'query failed: {errmsg(r)}', 5)
    return (r['result'][0].get('results') or []) if r.get('result') else []


# ───────────── commands ─────────────
def cmd_login(a):
    token = os.environ.get('DATA_WAREHOUSE_D1_TOKEN', '').strip()
    if not token:
        token = (getpass.getpass('Cloudflare API token (D1 Read, input hidden): ') if sys.stdin.isatty() else sys.stdin.readline()).strip()
    if not token: raise Fail('no token provided', 2)
    account_id = a.account_id or os.environ.get('DATA_WAREHOUSE_ACCOUNT_ID')
    if not account_id:
        r = call('GET', '/accounts', token)
        if denied(r) or not r.get('success'):
            raise Fail('the token cannot list accounts (normal for a D1-only token) - pass --account-id <id> (Cloudflare dashboard > the account > right sidebar), or the token is invalid: ' + errmsg(r), 4)
        if len(r['result']) != 1: raise Fail(f'token sees {len(r["result"])} accounts - pass --account-id to choose', 2)
        account_id = r['result'][0]['id']
    db = find_database(token, account_id, a.database)
    probe = run_sql(token, account_id, db['id'], 'SELECT built_at, silver_latest_as_of, oracle_status FROM ht_gold_build')
    cred = load(); cred.update({'token': token, 'account_id': account_id}); cred.setdefault('databases', {})[a.alias] = db
    save(cred)
    print(f'OK: token verified. Stored in {CRED} (readable only by you). Alias "{a.alias}" -> database "{a.database}".')
    print('Data freshness: ' + (f'built {probe[0]["built_at"]}, newest source {probe[0]["silver_latest_as_of"]}, checks {probe[0]["oracle_status"]}' if probe else 'ht_gold_build is empty (the pipeline has not published yet)'))


def cmd_status(a):
    token, src = token_source()
    if not token: print(f'NO CREDENTIALS. Ask the user to run (in their terminal, so the token never enters the chat):\n  python3 {os.path.abspath(__file__)} login --alias {a.alias} --database <database name>'); return 3
    print(f'token found in {src}')
    if src.startswith('file'):
        mode = stat.S_IMODE(os.stat(CRED).st_mode)
        print(('permissions OK (600)' if mode & 0o077 == 0 else f'WARNING: credentials file is readable by others (mode {oct(mode)}) - run: chmod 600 {CRED}'))
    cred = load(); account_id, db = resolve_database(cred, a.alias, token)
    try: rows = run_sql(token, account_id, db['id'], 'SELECT built_at, silver_latest_as_of, oracle_status FROM ht_gold_build')
    except Fail as e: print('TOKEN CHECK FAILED: ' + str(e)); return e.code
    if not rows: print('Connected, but ht_gold_build is empty - the pipeline has not published data yet.'); return 0
    r = rows[0]
    print(f'Connected to "{db["name"]}". Gold built {r["built_at"]} - newest source file {r["silver_latest_as_of"]} - self-checks: {r["oracle_status"]}')
    try: f = run_sql(token, account_id, db['id'], 'SELECT built_at, oracle_fails, oracle_checks FROM fs_gold_build ORDER BY build_id DESC LIMIT 1')
    except Fail as e: f = None; print(f'Restaurant (FoodStory): cannot read fs_gold_build ({e}) - hotel data still works')
    if f is not None: print(f'Restaurant (FoodStory) Gold built {f[0]["built_at"]} - self-checks: ' + ('pass' if f[0]['oracle_fails'] == 0 else f'{f[0]["oracle_fails"]} of {f[0]["oracle_checks"]} failed') if f else 'Restaurant (FoodStory): fs_gold_build is empty - not published yet')
    v = call('GET', f'/accounts/{account_id}/tokens/verify', token)
    if not v.get('success'): v = call('GET', '/user/tokens/verify', token)
    if v.get('success') and v.get('result', {}).get('expires_on'): print(f'token expires: {v["result"]["expires_on"]}  (ask the user for a new token before then)')
    return 0


def pii_columns(alias):
    if alias != SKILL_ALIAS: raise Fail(f'--mask-pii with --alias {alias}: this script only knows the personal-data columns of "{SKILL_ALIAS}" - use the script inside the {alias} skill', 2)
    p = os.path.join(HERE, '..', 'columns.json')    # scripts/ sits inside the skill folder next to columns.json
    try: return {c.split('.', 1)[1] for c in json.load(open(p, encoding='utf-8'))['pii_columns']}
    except Exception as e: raise Fail(f'--mask-pii needs {os.path.abspath(p)} ({e}); refusing to print unmasked data', 2)   # fail closed, never silently unmasked


def fmt(rows, how, pii=None):
    if pii is not None:
        rows = [{k: ('***' if k in pii and v not in (None, '') else v) for k, v in r.items()} for r in rows]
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
    pii = pii_columns(a.alias) if a.mask_pii else None    # checked before any data is fetched
    token, account_id, db_id = connect(a.alias)
    n = max(1, min(a.limit, 5000))
    rows = run_sql(token, account_id, db_id, f'SELECT * FROM (\n{stmt}\n) LIMIT {n}')
    print(fmt(rows, a.format, pii))
    if a.format == 'table': print(f'\n({len(rows)} row{"s" if len(rows) != 1 else ""}' + (f'; limit {n} reached - narrow the query or raise --limit' if len(rows) >= n else '') + ')')
    return 0


def cmd_logout(a):
    cred = load()
    if a.alias and cred.get('databases', {}).pop(a.alias, None) and cred['databases']: save(cred); print(f'removed alias "{a.alias}" (other aliases and the token are kept)'); return 0
    if os.path.exists(CRED): os.remove(CRED)
    print(f'removed {CRED}. If this token should no longer work anywhere, revoke it in the Cloudflare dashboard.'); return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0]); sub = p.add_subparsers(dest='cmd', required=True)
    for name in ('status', 'login', 'query', 'logout'):
        s = sub.add_parser(name); s.add_argument('--alias', default='hoteltime')
        if name == 'login': s.add_argument('--database', required=True); s.add_argument('--account-id')
        if name == 'query': s.add_argument('sql'); s.add_argument('--limit', type=int, default=200); s.add_argument('--format', choices=('table', 'json', 'csv'), default='table'); s.add_argument('--mask-pii', action='store_true', help='replace values of PII columns (matched by column name) with ***')
    a = p.parse_args(argv)
    try: return {'status': cmd_status, 'login': lambda a: cmd_login(a) or 0, 'query': cmd_query, 'logout': cmd_logout}[a.cmd](a)
    except Fail as e: print('ERROR: ' + str(e), file=sys.stderr); return e.code


if __name__ == '__main__': sys.exit(main())
