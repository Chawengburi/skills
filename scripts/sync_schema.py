"""Compare the query-warehouse skill's catalog with the Gold tables in D1 (Python 3.10+, standard library only).

    python3 scripts/sync_schema.py check|update [--alias hoteltime] [--sqlite FILE] [--skill-dir DIR]

check   lists Gold tables that are in D1 but have no catalog page, catalog pages whose table is gone from D1,
        and per table: columns missing from the page, documented columns gone from D1, and columns whose type or null changed.
        Also fails while any TODO is left in the catalog, or when a page has no index line or an index line points to no page. Changes nothing.
update  writes a TODO page and index line for each new table, appends TODO rows for new columns and refreshes changed type / null cells.
        Never rewords, reorders or deletes what people wrote: removed tables and columns are only reported.
Both read live D1 with the login stored by `d1_query.py login` (or the token env var), or a local SQLite file with --sqlite.

Exit codes: 0 docs match D1 (check) / files written (update) - 1 differences found - 2 bad usage - 3 no credentials - 4 token rejected - 5 Cloudflare / network error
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
COLUMNS = ("SELECT m.name AS tbl, m.type AS kind, p.name AS col, p.type AS type, p.\"notnull\" AS nn, p.pk AS pk FROM sqlite_master m JOIN pragma_table_info(m.name) p"
           " WHERE m.type IN ('table', 'view') AND m.name LIKE '%\\_gold\\_%' ESCAPE '\\' ORDER BY m.name, p.cid")
HEADER = '| Column | Type | Null | PII | Description |'
PREFIX = 'ht_gold_'  # page file name = table name without this
NEW_GROUP = '### New tables (sort me)'
TODO = re.compile(r'\bTODO\b')
SECTIONS = {'**One row per:**': 'one_row_per', '**Usage notes:**': 'usage_notes', '**Relationships:**': 'relationships'}


def d1_tables(args):
    """{table: {'view': bool, 'cols': {column: {'type', 'null': 'yes'|'no', 'pk'}}}} for every in-scope table and view"""
    if args.sqlite:
        if not os.path.isfile(args.sqlite): raise d1.Fail(f'no such SQLite file: {args.sqlite}', 2)
        with contextlib.closing(sqlite3.connect(f'file:{args.sqlite}?mode=ro', uri=True)) as c: rows = c.execute(COLUMNS).fetchall()
    else:
        rows = [(r['tbl'], r['kind'], r['col'], r['type'], r['nn'], r['pk']) for r in d1.run_sql(*d1.connect(args.alias), COLUMNS)]
    out = {}
    for t, kind, col, typ, nn, pk in rows:
        if not IN_SCOPE.match(t): continue
        # a primary key column counts as not null, as the existing pages document it
        out.setdefault(t, {'view': kind == 'view', 'cols': {}})['cols'][col] = {'type': (typ or '').lower(), 'null': 'no' if nn or pk else 'yes', 'pk': pk}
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
    pages = []
    for p in glob.glob(os.path.join(skill_dir, 'catalog', '*.md')):
        if os.path.basename(p) != 'index.md': pages.append({**parse_page(p), 'path': p})
    return {p['table']: p for p in pages}


def diff(live, docs):
    """what differs between D1 and the pages: new / gone tables, and per (table, column) added / removed / retyped / renulled"""
    d = {'new': sorted(live.keys() - docs.keys()), 'gone': sorted(docs.keys() - live.keys()), 'added': [], 'removed': [], 'retyped': [], 'renulled': []}
    for t in sorted(live.keys() & docs.keys()):
        cols, page = live[t]['cols'], {c['name']: c for c in docs[t]['columns']}
        d['added'] += [(t, c) for c in cols if c not in page]
        d['removed'] += [(t, c) for c in page if c not in cols]
        for c, col in cols.items():
            if c not in page: continue
            # ponytail: a view column computed by an expression has no declared type in SQLite, so it is never reported as retyped
            if col['type'] and col['type'] != page[c]['type'].lower(): d['retyped'].append((t, c, page[c]['type'], col['type']))
            if col['null'] != page[c]['null']: d['renulled'].append((t, c, page[c]['null'], col['null']))
    return d


def index_problems(skill_dir):
    """(page files with no index line, index links to missing pages)"""
    cat = os.path.join(skill_dir, 'catalog')
    pages = {os.path.basename(p) for p in glob.glob(os.path.join(cat, '*.md'))} - {'index.md'}
    linked = set(re.findall(r'\]\(\./([^)]+\.md)\)', read(os.path.join(cat, 'index.md'))))
    return sorted(pages - linked), sorted(linked - pages)


def todos(skill_dir):
    """['catalog/x.md (n)'] for every catalog file that still has a TODO"""
    out = []
    for p in sorted(glob.glob(os.path.join(skill_dir, 'catalog', '*.md'))):
        n = len(TODO.findall(read(p)))
        if n: out.append(f'catalog/{os.path.basename(p)} ({n})')
    return out


def read(path): return open(path, encoding='utf-8', newline='').read()


def write(path, text):
    with open(path, 'w', encoding='utf-8', newline='') as f: f.write(text)


def cmd_check(args):
    live, docs = d1_tables(args), documented(args.skill_dir)
    d, (unindexed, dead) = diff(live, docs), index_problems(args.skill_dir)
    problems = [('In D1 but no catalog page', d['new']), ('Catalog page but not in D1', d['gone']),
                ('Columns in D1 but not on the page', [f'{t}.{c}' for t, c in d['added']]),
                ('Columns on the page but not in D1', [f'{t}.{c}' for t, c in d['removed']]),
                ('Column type changed (page -> D1)', [f'{t}.{c}: {a} -> {b}' for t, c, a, b in d['retyped']]),
                ('Column null changed (page -> D1)', [f'{t}.{c}: {a} -> {b}' for t, c, a, b in d['renulled']]),
                ('Catalog page with no index line', unindexed), ('Index line pointing to no page', dead),
                ('TODO left (fill in by hand)', todos(args.skill_dir))]
    if not any(items for _, items in problems): print(f'OK: {len(live)} Gold tables, all documented.'); return 0
    for title, items in problems:
        if items: print(f'{title}:\n' + ''.join(f'  {x}\n' for x in items))
    print('Fix: python3 scripts/sync_schema.py update, fill in the TODOs, then run check again.')
    return 1


def row(name, col): return f"| `{name}` | {col['type']} | {col['null']} | TODO | TODO |\n"


def new_page(t, table):
    keys = ', '.join(c for c, col in sorted(table['cols'].items(), key=lambda kv: kv[1]['pk']) if col['pk'])
    return (f"# {t}{' (view)' if table['view'] else ''}\n\nTODO\n\n**One row per:** {f'`{keys}`' if keys else 'TODO'}\n\n"
            f'**Usage notes:** TODO\n\n{HEADER}\n|---|---|---|---|---|\n' + ''.join(row(c, col) for c, col in table['cols'].items()))


def edit_page(path, cols, page_cols):
    """refresh type / null cells in place and append TODO rows for new columns; every other byte stays"""
    lines = read(path).splitlines(keepends=True)
    start = next(i for i, l in enumerate(lines) if l.rstrip('\r\n') == HEADER) + 2
    end = start
    while end < len(lines) and lines[end].startswith('|'):
        parts = lines[end].split('|', 4)  # ['', name, type, null, 'pii | description |\n']
        col = cols.get(parts[1].strip()[1:-1])
        if col:
            if col['type']: parts[2] = f" {col['type']} " if col['type'] != parts[2].strip().lower() else parts[2]
            parts[3] = f" {col['null']} " if col['null'] != parts[3].strip() else parts[3]
            lines[end] = '|'.join(parts)
        end += 1
    new = [row(c, col) for c, col in cols.items() if c not in page_cols]
    if new and not lines[end - 1].endswith('\n'): lines[end - 1] += '\n'
    lines[end:end] = new
    write(path, ''.join(lines))


def add_index_lines(path, entries):
    """append entries under the 'New tables (sort me)' group at the end of '## Tables', creating the group if needed"""
    lines = read(path).splitlines(keepends=True)
    if lines and not lines[-1].endswith('\n'): lines[-1] += '\n'
    if not any(l.rstrip() == NEW_GROUP for l in lines):
        top = next((i for i, l in enumerate(lines) if l.rstrip() == '## Tables'), None)
        if top is None: raise d1.Fail(f'{path}: no "## Tables" heading to add new tables under', 2)
        end = next((i for i in range(top + 1, len(lines)) if lines[i].startswith('## ')), len(lines))
        while end > top + 1 and not lines[end - 1].strip(): end -= 1
        lines[end:end] = ['\n', NEW_GROUP + '\n', '\n']
    g = next(i for i, l in enumerate(lines) if l.rstrip() == NEW_GROUP) + 1
    if g < len(lines) and not lines[g].strip(): g += 1
    while g < len(lines) and lines[g].startswith('- '): g += 1
    tail = ['\n'] if g < len(lines) and lines[g].strip() else []
    lines[g:g] = entries + tail
    write(path, ''.join(lines))


def first_sentence(text):
    m = re.match(r'.*?[.!?](?=\s|$)', text)
    return m.group(0) if m else text


def cmd_update(args):
    live, docs = d1_tables(args), documented(args.skill_dir)
    d, cat = diff(live, docs), os.path.join(args.skill_dir, 'catalog')
    changed = []
    for t in d['new']:
        path = os.path.join(cat, (t[len(PREFIX):] if t.startswith(PREFIX) else t) + '.md')
        if os.path.exists(path): raise d1.Fail(f'{path} exists but is not the page for {t}', 2)
        write(path, new_page(t, live[t])); changed.append(f'new page catalog/{os.path.basename(path)} for {t}')
    touched = sorted({x[0] for k in ('added', 'retyped', 'renulled') for x in d[k]})
    for t in touched: edit_page(docs[t]['path'], live[t]['cols'], {c['name'] for c in docs[t]['columns']})
    changed += [f'new column {t}.{c}' for t, c in d['added']]
    changed += [f'type {t}.{c}: {a} -> {b}' for t, c, a, b in d['retyped']] + [f'null {t}.{c}: {a} -> {b}' for t, c, a, b in d['renulled']]
    unindexed, _ = index_problems(args.skill_dir)
    if unindexed:
        entries = []
        for f in unindexed:
            p = parse_page(os.path.join(cat, f))
            entries.append(f"- [`{p['table']}`](./{f}){' (view)' if p['view'] else ''} - {first_sentence(p['description']) or 'TODO'}\n")
        add_index_lines(os.path.join(cat, 'index.md'), entries)
        changed += [f'index line for catalog/{f}' for f in unindexed]
    _, dead = index_problems(args.skill_dir)
    person = ([f'delete page for {t} (gone from D1)' for t in d['gone']] + [f'delete row {t}.{c} (gone from D1)' for t, c in d['removed']]
              + [f'remove index line for {f} (no such page)' for f in dead] + [f'fill TODOs in {x}' for x in todos(args.skill_dir)])
    print('Changed:\n' + ''.join(f'  {x}\n' for x in changed) if changed else 'Nothing to change.\n')
    if person: print('Needs a person:\n' + ''.join(f'  {x}\n' for x in person) + 'Then run: python3 scripts/sync_schema.py check')
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0]); sub = p.add_subparsers(dest='cmd', required=True)
    for name in ('check', 'update'):
        s = sub.add_parser(name)
        s.add_argument('--alias', default='hoteltime')
        s.add_argument('--sqlite', help='read the schema from this SQLite file instead of live D1 (for tests)')
        s.add_argument('--skill-dir', default=os.path.join(ROOT, 'skills', 'query-warehouse'))
    a = p.parse_args(argv)
    try: return cmd_check(a) if a.cmd == 'check' else cmd_update(a)
    except d1.Fail as e: print('ERROR: ' + str(e), file=sys.stderr); return e.code


if __name__ == '__main__': sys.exit(main())
