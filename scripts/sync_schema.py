"""Compare the query-warehouse skill's catalog with the Gold tables in D1 (Python 3.10+, standard library only).

    python3 scripts/sync_schema.py check [--alias hoteltime] [--sqlite FILE] [--skill-dir DIR]

check   lists Gold tables that are in D1 but have no catalog page, catalog pages whose table is gone from D1,
        and per table: columns missing from the page, documented columns gone from D1, and columns whose type changed. Changes nothing.
        Reads live D1 with the login stored by `d1_query.py login` (or the token env var), or a local SQLite file with --sqlite.

Exit codes: 0 docs match D1 - 1 differences found - 2 bad usage - 3 no credentials - 4 token rejected - 5 Cloudflare / network error
(2-5 mean the check could not run; same meanings as d1_query.py)
"""
import argparse, contextlib, glob, os, re, sqlite3, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'skills', 'query-warehouse', 'scripts'))
import d1_query as d1  # noqa: E402

# The one scope rule: which D1 objects the skill documents. Add FoodStory later as (ht|fs).
IN_SCOPE = re.compile(r'^(ht)_gold_(?!w_)')
# read-only; bypasses d1_query's user-facing checks on purpose. One row per column of every Gold table and view.
# The LIKE only keeps pragma_table_info off D1's internal tables (SQLITE_AUTH); IN_SCOPE is still the scope rule.
COLUMNS = ("SELECT m.name AS tbl, p.name AS col, p.type AS type FROM sqlite_master m JOIN pragma_table_info(m.name) p"
           " WHERE m.type IN ('table', 'view') AND m.name LIKE '%\\_gold\\_%' ESCAPE '\\' ORDER BY m.name, p.cid")
HEADER = '| Column | Type | Null | PII | Description |'
SECTIONS = {'**One row per:**': 'one_row_per', '**Usage notes:**': 'usage_notes', '**Relationships:**': 'relationships'}


def d1_tables(args):
    """{table: {column: declared type}} for every in-scope table and view"""
    if args.sqlite:
        if not os.path.isfile(args.sqlite): raise d1.Fail(f'no such SQLite file: {args.sqlite}', 2)
        with contextlib.closing(sqlite3.connect(f'file:{args.sqlite}?mode=ro', uri=True)) as c: rows = c.execute(COLUMNS).fetchall()
    else:
        rows = [(r['tbl'], r['col'], r['type']) for r in d1.run_sql(*d1.connect(args.alias), COLUMNS)]
    out = {}
    for t, col, typ in rows:
        if IN_SCOPE.match(t): out.setdefault(t, {})[col] = typ
    return out


def parse_page(path):
    """a catalog page -> {table, view, description, one_row_per, usage_notes, relationships, columns: [{name, type, null, pii, description}]}"""
    lines = open(path, encoding='utf-8').read().splitlines()
    bad = lambda msg: d1.Fail(f'{path}: {msg}', 2)
    if not lines or not lines[0].startswith('# ') or not lines[0][2:].strip(): raise bad('first line must be "# <table name>"')
    title = lines[0][2:].split()
    page = {'table': title[0], 'view': title[1:] == ['(view)'], 'description': '', 'one_row_per': '', 'usage_notes': '', 'relationships': [], 'columns': []}
    i, n = 1, len(lines)
    while i < n:
        line = lines[i]; i += 1
        if not line.strip(): continue
        if line == HEADER:
            if i >= n or not lines[i].startswith('|---'): raise bad('column table header must be followed by |---|')
            i += 1
            while i < n and lines[i].startswith('|'):
                cells = [c.strip() for c in lines[i].strip().strip('|').split('|', 4)]
                if len(cells) != 5 or not re.fullmatch(r'`[^`]+`', cells[0]) or cells[2] not in ('yes', 'no'): raise bad(f'bad column row: {lines[i]}')
                page['columns'].append(dict(zip(('name', 'type', 'null', 'pii', 'description'), [cells[0][1:-1], *cells[1:]])))
                i += 1
            continue
        key = next((k for k in SECTIONS if line.startswith(k)), None)
        if key == '**Relationships:**':
            while i < n and lines[i].startswith('- '): page['relationships'].append(lines[i][2:]); i += 1
        elif key: page[SECTIONS[key]] = line[len(key):].strip()
        elif not page['description'] and not line.startswith(('|', '**', '#')): page['description'] = line
        else: raise bad(f'unexpected line: {line}')
    if not page['columns']: raise bad(f'no column table (expected header "{HEADER}")')
    return page


def documented(skill_dir):
    """{table: parsed page} for every catalog page except the index"""
    pages = [parse_page(p) for p in glob.glob(os.path.join(skill_dir, 'catalog', '*.md')) if os.path.basename(p) != 'index.md']
    return {p['table']: p for p in pages}


def cmd_check(args):
    live, docs = d1_tables(args), documented(args.skill_dir)
    new, gone = sorted(live.keys() - docs.keys()), sorted(docs.keys() - live.keys())
    added, removed, retyped = [], [], []
    for t in sorted(live.keys() & docs.keys()):
        page = {c['name']: c['type'] for c in docs[t]['columns']}
        added += [f'{t}.{c}' for c in live[t] if c not in page]
        removed += [f'{t}.{c}' for c in page if c not in live[t]]
        # ponytail: a view column computed by an expression has no declared type in SQLite, so it is never reported as retyped
        retyped += [f'{t}.{c}: {page[c]} -> {typ.lower()}' for c, typ in live[t].items() if c in page and typ and typ.lower() != page[c].lower()]
    problems = [('In D1 but no catalog page', new), ('Catalog page but not in D1', gone), ('Columns in D1 but not on the page', added),
                ('Columns on the page but not in D1', removed), ('Column type changed (page -> D1)', retyped)]
    if not any(items for _, items in problems): print(f'OK: {len(live)} Gold tables, all documented.'); return 0
    for title, items in problems:
        if items: print(f'{title}:\n' + ''.join(f'  {x}\n' for x in items))
    print('Fix: python3 scripts/sync_schema.py update, fill in the TODOs, then run check again.')
    return 1


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0]); sub = p.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('check')
    s.add_argument('--alias', default='hoteltime')
    s.add_argument('--sqlite', help='read the schema from this SQLite file instead of live D1 (for tests)')
    s.add_argument('--skill-dir', default=os.path.join(ROOT, 'skills', 'query-warehouse'))
    a = p.parse_args(argv)
    try: return cmd_check(a)
    except d1.Fail as e: print('ERROR: ' + str(e), file=sys.stderr); return e.code


if __name__ == '__main__': sys.exit(main())
