"""Compare the query-warehouse skill's catalog with the Gold tables in D1 (Python 3.10+, standard library only).

    python3 scripts/sync_schema.py check [--alias hoteltime] [--sqlite FILE] [--skill-dir DIR]

check   lists Gold tables that are in D1 but have no catalog page, and catalog pages whose table is gone from D1. Changes nothing.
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
OBJECTS = "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"   # read-only; bypasses d1_query's user-facing checks on purpose


def d1_objects(args):
    if args.sqlite:
        if not os.path.isfile(args.sqlite): raise d1.Fail(f'no such SQLite file: {args.sqlite}', 2)
        with contextlib.closing(sqlite3.connect(f'file:{args.sqlite}?mode=ro', uri=True)) as c: names = [r[0] for r in c.execute(OBJECTS)]
    else:
        names = [r['name'] for r in d1.run_sql(*d1.connect(args.alias), OBJECTS)]
    return {n for n in names if IN_SCOPE.match(n)}


def documented(skill_dir):
    """table name (from each page's `# title`) for every catalog page except the index"""
    out = set()
    for p in glob.glob(os.path.join(skill_dir, 'catalog', '*.md')):
        if os.path.basename(p) == 'index.md': continue
        first = open(p, encoding='utf-8').readline()
        if not first.startswith('# ') or not first[2:].strip(): raise d1.Fail(f'{p}: first line must be "# <table name>"', 2)
        out.add(first[2:].split()[0])
    return out


def cmd_check(args):
    live, docs = d1_objects(args), documented(args.skill_dir)
    new, gone = sorted(live - docs), sorted(docs - live)
    if not new and not gone: print(f'OK: {len(live)} Gold tables, all documented.'); return 0
    if new: print('In D1 but no catalog page:\n' + ''.join(f'  {n}\n' for n in new))
    if gone: print('Catalog page but not in D1:\n' + ''.join(f'  {n}\n' for n in gone))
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
