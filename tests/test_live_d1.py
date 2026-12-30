"""Live D1: the connection works and the scope rule holds on real data. Skipped unless the CI secrets are set as env vars.
Does not assert on the exact schema; `sync_schema.py check` does that.
Runs in-process, unlike the other tests: it needs the raw D1 names next to what d1_tables keeps, and the database named by the env var, not the built-in one."""
import os, sys, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import sync_schema  # noqa: E402
d1 = sync_schema.d1

ENV = ('DATA_WAREHOUSE_D1_TOKEN', 'DATA_WAREHOUSE_ACCOUNT_ID', 'DATA_WAREHOUSE_DATABASE')


@unittest.skipUnless(all(os.environ.get(k) for k in ENV), 'live D1 secrets not set: ' + ', '.join(ENV))
class LiveD1(unittest.TestCase):
    def test_connects_and_scope_rule_holds(self):
        token, account = os.environ['DATA_WAREHOUSE_D1_TOKEN'].strip(), os.environ['DATA_WAREHOUSE_ACCOUNT_ID'].strip()
        # ponytail: first 100 databases only
        r = d1.call('GET', f'/accounts/{account}/d1/database?per_page=100', token)
        self.assertTrue(r.get('success'), d1.errmsg(r))
        ids = [x['uuid'] for x in r['result'] if x['name'] == os.environ['DATA_WAREHOUSE_DATABASE'].strip()]
        self.assertEqual(len(ids), 1, 'database name not found in this account')
        # hand d1_tables the connection directly, so it reads the database named by the env var
        with mock.patch.object(d1, 'connect', return_value=(token, account, ids[0])):
            live = sync_schema.d1_tables(mock.Mock(sqlite=None))
        raw = [x['name'] for x in d1.run_sql(token, account, ids[0], "SELECT name FROM sqlite_master WHERE type IN ('table', 'view') AND name LIKE '%gold%'")]
        self.assertIn('ht_gold_build', live)
        self.assertTrue(any(t != 'ht_gold_build' for t in live), 'no in-scope table besides ht_gold_build')
        self.assertIn('fs_gold_bill', live)
        self.assertIn('sara_gold_request', live)
        self.assertEqual([t for t in live if '_gold_w_' in t], [])
        # every raw Gold name the scope rule accepts comes back, and nothing else
        self.assertEqual(sorted(live), sorted(n for n in raw if sync_schema.IN_SCOPE.match(n)))


if __name__ == '__main__': unittest.main()
