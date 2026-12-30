"""Compare the query-warehouse skill's catalog with the Gold tables in D1 (Python 3.10+, standard library only).

    python3 scripts/sync_schema.py check|update [--sqlite FILE] [--skill-dir DIR]

check   lists Gold tables that are in D1 but have no catalog page, catalog pages whose table is gone from D1,
        and per table: columns missing from the page, documented columns gone from D1, columns whose type or null changed,
        foreign keys with no '[foreign key]' line under **Relationships:**, and '[foreign key]' lines whose key is gone from D1.
        Also fails while any TODO is left in the catalog, when a page has no index line or an index line points to no page,
        or when columns.json / gold.sql differ from what update would write. Changes nothing.
update  rewrites columns.json and gold.sql (structure from D1, descriptions / joins / PII flags from the pages; same input, same bytes),
        writes a TODO page and index line for each new table, appends TODO rows for new columns, refreshes changed type / null cells,
        and appends a '[foreign key]' Relationships line for each new foreign key.
        Never rewords, reorders or deletes what people wrote: removed tables, columns and foreign keys are only reported.
Both read live D1 with the token in DATA_WAREHOUSE_D1_TOKEN (database ids are built into d1_query.py), or a local SQLite file with --sqlite.

Exit codes: 0 docs match D1 (check) / files written (update) - 1 differences found - 2 bad usage - 3 no credentials - 4 token rejected - 5 Cloudflare / network error
(2-5 mean the check could not run; same meanings as d1_query.py)
"""
import argparse, contextlib, glob, hashlib, json, os, re, sqlite3, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'skills', 'query-warehouse', 'scripts'))
import d1_query as d1  # noqa: E402

# The one scope rule: which D1 objects the skill documents. ht = HotelTime (hotel), fs = FoodStory (restaurant POS), sara = SARA (requests and repairs).
IN_SCOPE = re.compile(r'^(ht|fs|sara)_gold_(?!w_)')
# read-only; bypasses d1_query's user-facing checks on purpose. One row per column of every Gold table and view.
# The LIKE only keeps pragma_table_info off D1's internal tables (SQLITE_AUTH); IN_SCOPE is still the scope rule.
COLUMNS = ("SELECT m.name AS tbl, m.type AS kind, p.name AS col, p.type AS type, p.\"notnull\" AS nn, p.pk AS pk FROM sqlite_master m JOIN pragma_table_info(m.name) p"
           " WHERE m.type IN ('table', 'view') AND m.name LIKE '%\\_gold\\_%' ESCAPE '\\' ORDER BY m.name, p.cid")
# one row per foreign key column, and the DDL text of every Gold table, index and view (autoindexes have no sql)
FKS = ("SELECT m.name AS tbl, f.id AS id, f.\"table\" AS ref, f.\"from\" AS src, f.\"to\" AS dst FROM sqlite_master m JOIN pragma_foreign_key_list(m.name) f"
       " WHERE m.type = 'table' AND m.name LIKE '%\\_gold\\_%' ESCAPE '\\' ORDER BY m.name, f.id, f.seq")
DDL = "SELECT type, name, tbl_name, sql FROM sqlite_master WHERE sql IS NOT NULL AND tbl_name LIKE '%\\_gold\\_%' ESCAPE '\\'"
CONVENTIONS = {'money': 'ht_gold_*: integer satang (1/100 THB); fs_gold_*: REAL baht', 'dates': 'ISO text YYYY-MM-DD',
               'timestamps': 'UTC ISO text, except ht_gold_audit_trail.event_at and fs_gold_current_stock.taken_at (Thai time, +07:00) and every sara_gold_* time but sara_gold_build.built_at (Thai time)', 'ids': 'text'}
SQL_HEADER = ('-- Gold schema as published to D1 (tables, indexes, views). GENERATED from live D1 by scripts/sync_schema.py update - do not edit.\n'
              '-- Money: ht_gold_* integer satang (1/100 THB), fs_gold_* REAL baht. Dates are ISO text. Ids are text.\n')
HEADER = '| Column | Type | Null | PII | Description |'
PREFIX = 'ht_gold_'  # page file name = table name without this; fs_gold_* / sara_gold_* pages keep the full name (build.md would clash)
NEW_GROUP = '### New tables (sort me)'
TODO = re.compile(r'\bTODO\b')
SECTIONS = {'**One row per:**': 'one_row_per', '**Usage notes:**': 'usage_notes', '**Relationships:**': 'relationships'}


def d1_read(args):
    """(columns, foreign keys, ddl) rows as tuples, from live D1 or the --sqlite file"""
    if args.sqlite:
        if not os.path.isfile(args.sqlite): raise d1.Fail(f'no such SQLite file: {args.sqlite}', 2)
        with contextlib.closing(sqlite3.connect(f'file:{args.sqlite}?mode=ro', uri=True)) as c: return [c.execute(q).fetchall() for q in (COLUMNS, FKS, DDL)]
    conn = d1.connect()
    names = [('tbl', 'kind', 'col', 'type', 'nn', 'pk'), ('tbl', 'id', 'ref', 'src', 'dst'), ('type', 'name', 'tbl_name', 'sql')]
    return [[tuple(r[k] for k in keys) for r in d1.run_sql(*conn, q)] for q, keys in zip((COLUMNS, FKS, DDL), names)]


def d1_tables(args):
    """{table: {'view': bool, 'cols': {column: {'type', 'raw_type', 'null': 'yes'|'no', 'pk'}}, 'fks': {id: (ref, [(from, to)])}, 'ddl': [(type, name, sql)]}}
    for every in-scope table and view; 'ddl' holds the table's own CREATE plus its indexes"""
    cols, fks, ddl = d1_read(args)
    out = {}
    for t, kind, col, typ, nn, pk in cols:
        if not IN_SCOPE.match(t): continue
        # a primary key column counts as not null, as the existing pages document it
        out.setdefault(t, {'view': kind == 'view', 'cols': {}, 'fks': {}, 'ddl': []})['cols'][col] = {
            'type': (typ or '').lower(), 'raw_type': typ or '', 'null': 'no' if nn or pk else 'yes', 'pk': pk}
    for t, i, ref, src, dst in fks:
        if t in out: out[t]['fks'].setdefault(i, (ref, []))[1].append((src, dst))
    for typ, name, tbl, sql in ddl:
        if tbl in out: out[tbl]['ddl'].append((typ, name, sql))
    return out


def pk(table): return [c for c, col in sorted(table['cols'].items(), key=lambda kv: kv[1]['pk']) if col['pk']]


def foreign_keys(live, t):
    """[{columns, references, referenced_columns}] for table t, sorted; multi-column keys keep D1's column order"""
    fks = []
    for ref, pairs in live[t]['fks'].values():
        # "to" is empty when the key points at the referenced table's primary key
        dst = [d for _, d in pairs] if all(d for _, d in pairs) else pk(live[ref]) if ref in live else [d or '' for _, d in pairs]
        fks.append({'columns': [s for s, _ in pairs], 'references': ref, 'referenced_columns': dst})
    return sorted(fks, key=lambda f: (f['references'], f['columns']))


def fk_lines(live, t):
    """the Relationships list items (without '- ') a page should have for table t's foreign keys"""
    return [f"`{t}` ({', '.join(f['columns'])}) -> `{f['references']}` ({', '.join(f['referenced_columns'])}) [foreign key]" for f in foreign_keys(live, t)]


def is_fk_line(item): return item.rstrip().endswith('[foreign key]')


def generated(live, docs):
    """{'columns.json': text, 'gold.sql': text}: structure from D1, meaning from the pages. Same input, same bytes."""
    order = {'table': 0, 'index': 1, 'view': 2}  # views last: they read the tables
    ddl = sorted((x for t in live.values() for x in t['ddl']), key=lambda x: (order.get(x[0], 3), x[1]))
    sql = SQL_HEADER + ''.join(f'\n{s.strip()};\n' for _, _, s in ddl)
    tables = {}
    for t in sorted(live):
        page = docs.get(t, {})
        cells = {c['name']: c for c in page.get('columns', [])}
        tables[t] = {
            'kind': 'view' if live[t]['view'] else 'table', 'description': page.get('description', ''), 'usage': page.get('usage_notes', ''),
            'joins': [r.replace('`', '') for r in page.get('relationships', []) if not is_fk_line(r)],
            'primary_key': pk(live[t]),
            'columns': [{'name': c, 'type': col['raw_type'], 'nullable': col['null'] == 'yes', 'primary_key': bool(col['pk']),
                         # fail closed: only a blank PII cell means not personal data (even "no" or TODO counts); a column with no page row counts as PII
                         'pii': (cells[c]['pii'].strip('* ') or None) if c in cells else 'TODO',
                         'description': cells.get(c, {}).get('description', '')} for c, col in live[t]['cols'].items()],
            'foreign_keys': foreign_keys(live, t)}
    pii = sorted(f'{t}.{c["name"]}' for t, v in tables.items() for c in v['columns'] if c['pii'])
    body = {'conventions': CONVENTIONS, 'tables': tables, 'pii_columns': pii}
    h = hashlib.sha256((json.dumps(body, sort_keys=True, ensure_ascii=False) + sql).encode()).hexdigest()[:16]
    return {'columns.json': json.dumps({'schema_hash': h, **body}, indent=1, ensure_ascii=False) + '\n', 'gold.sql': sql}


def stale_generated(args, live, docs):
    """generated files whose bytes differ from what update would write"""
    out = []
    for name, text in generated(live, docs).items():
        p = os.path.join(args.skill_dir, name)
        if not os.path.exists(p) or read(p) != text: out.append(name)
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
    """what differs between D1 and the pages: new / gone tables, per (table, column) added / removed / retyped / renulled,
    and per (table, '[foreign key]' line) fk_added / fk_removed (spacing ignored, so a hand-spaced line still counts)"""
    d = {'new': sorted(live.keys() - docs.keys()), 'gone': sorted(docs.keys() - live.keys()), 'added': [], 'removed': [], 'retyped': [], 'renulled': [],
         'fk_added': [], 'fk_removed': []}
    for t in sorted(live.keys() & docs.keys()):
        squeeze = lambda x: ' '.join(x.split())
        want, have = fk_lines(live, t), [r.rstrip() for r in docs[t]['relationships'] if is_fk_line(r)]
        d['fk_added'] += [(t, x) for x in want if squeeze(x) not in map(squeeze, have)]
        d['fk_removed'] += [(t, x) for x in have if squeeze(x) not in map(squeeze, want)]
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
                ('Foreign keys in D1 but not on the page', [x for _, x in d['fk_added']]),
                ('Foreign key lines on the page but not in D1', [x for _, x in d['fk_removed']]),
                ('Catalog page with no index line', unindexed), ('Index line pointing to no page', dead),
                ('TODO left (fill in by hand)', todos(args.skill_dir)),
                ('Generated file differs from what update writes', stale_generated(args, live, docs))]
    if not any(items for _, items in problems): print(f'OK: {len(live)} Gold tables, all documented.'); return 0
    for title, items in problems:
        if items: print(f'{title}:\n' + ''.join(f'  {x}\n' for x in items))
    print('Fix: python3 scripts/sync_schema.py update, fill in the TODOs, run update again, then check.')
    return 1


def row(name, col): return f"| `{name}` | {col['type']} | {col['null']} | TODO | TODO |\n"


def new_page(t, live):
    table, keys, fks = live[t], ', '.join(pk(live[t])), ''.join(f'- {x}\n' for x in fk_lines(live, t))
    rel = f'**Relationships:**\n{fks}\n' if fks else ''
    return (f"# {t}{' (view)' if table['view'] else ''}\n\nTODO\n\n**One row per:** {f'`{keys}`' if keys else 'TODO'}\n\n"
            f'**Usage notes:** TODO\n\n{rel}{HEADER}\n|---|---|---|---|---|\n' + ''.join(row(c, col) for c, col in table['cols'].items()))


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


def add_relationships(path, items):
    """append '- item' lines to the end of the Relationships list, creating the section above the column table if needed; every other byte stays"""
    lines = read(path).splitlines(keepends=True)
    new = [f'- {x}\n' for x in items]
    h = next((i for i, l in enumerate(lines) if l.startswith('**Relationships:**')), None)
    if h is None:
        i = next(i for i, l in enumerate(lines) if l.rstrip('\r\n') == HEADER)
        lines[i:i] = ['**Relationships:**\n', *new, '\n']
    else:
        i = h + 1
        while i < len(lines) and lines[i].startswith('- '): i += 1
        if not lines[i - 1].endswith('\n'): lines[i - 1] += '\n'
        lines[i:i] = new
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
        write(path, new_page(t, live)); changed.append(f'new page catalog/{os.path.basename(path)} for {t}')
    touched = sorted({x[0] for k in ('added', 'retyped', 'renulled') for x in d[k]})
    for t in touched: edit_page(docs[t]['path'], live[t]['cols'], {c['name'] for c in docs[t]['columns']})
    changed += [f'new column {t}.{c}' for t, c in d['added']]
    for t in sorted({t for t, _ in d['fk_added']}): add_relationships(docs[t]['path'], [x for u, x in d['fk_added'] if u == t])
    changed += [f'new foreign key line {x}' for _, x in d['fk_added']]
    changed += [f'type {t}.{c}: {a} -> {b}' for t, c, a, b in d['retyped']] + [f'null {t}.{c}: {a} -> {b}' for t, c, a, b in d['renulled']]
    unindexed, _ = index_problems(args.skill_dir)
    if unindexed:
        entries = []
        for f in unindexed:
            p = parse_page(os.path.join(cat, f))
            entries.append(f"- [`{p['table']}`](./{f}){' (view)' if p['view'] else ''} - {first_sentence(p['description']) or 'TODO'}\n")
        add_index_lines(os.path.join(cat, 'index.md'), entries)
        changed += [f'index line for catalog/{f}' for f in unindexed]
    docs = documented(args.skill_dir)  # again: the pages written above feed the generated files
    for name, text in generated(live, docs).items():
        p = os.path.join(args.skill_dir, name)
        if not os.path.exists(p) or read(p) != text: write(p, text); changed.append(f'regenerated {name}')
    _, dead = index_problems(args.skill_dir)
    person = ([f'delete page for {t} (gone from D1)' for t in d['gone']] + [f'delete row {t}.{c} (gone from D1)' for t, c in d['removed']]
              + [f"delete line {x} from catalog/{os.path.basename(docs[t]['path'])} (foreign key gone from D1)" for t, x in d['fk_removed']]
              + [f'remove index line for {f} (no such page)' for f in dead] + [f'fill TODOs in {x}' for x in todos(args.skill_dir)])
    print('Changed:\n' + ''.join(f'  {x}\n' for x in changed) if changed else 'Nothing to change.\n')
    if person: print('Needs a person:\n' + ''.join(f'  {x}\n' for x in person) + 'Then run: python3 scripts/sync_schema.py update, then check')
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0]); sub = p.add_subparsers(dest='cmd', required=True)
    for name in ('check', 'update'):
        s = sub.add_parser(name)
        s.add_argument('--sqlite', help='read the schema from this SQLite file instead of live D1 (for tests)')
        s.add_argument('--skill-dir', default=os.path.join(ROOT, 'skills', 'query-warehouse'))
    a = p.parse_args(argv)
    try: return cmd_check(a) if a.cmd == 'check' else cmd_update(a)
    except d1.Fail as e: print('ERROR: ' + str(e), file=sys.stderr); return e.code


if __name__ == '__main__': sys.exit(main())
