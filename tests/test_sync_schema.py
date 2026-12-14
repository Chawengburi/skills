"""End-to-end tests for scripts/sync_schema.py: build a SQLite database from test DDL, copy a test skill folder, run the real command."""
import contextlib, pathlib, glob, http.server, json, os, shutil, threading, sqlite3, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'scripts', 'sync_schema.py')
FIXTURES = os.path.join(HERE, 'fixtures')


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.tmp)
        self.skill = os.path.join(self.tmp, 'skill'); shutil.copytree(os.path.join(FIXTURES, 'skill'), self.skill)
        self.db = os.path.join(self.tmp, 'd1.sqlite')
        self.sql(open(os.path.join(FIXTURES, 'gold.sql'), encoding='utf-8').read())

    def sql(self, s):
        with contextlib.closing(sqlite3.connect(self.db)) as c: c.executescript(s)

    def run_cmd(self, cmd):
        r = subprocess.run([sys.executable, SCRIPT, cmd, '--sqlite', self.db, '--skill-dir', self.skill], capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def check(self): return self.run_cmd('check')
    def update(self): return self.run_cmd('update')

    def page(self, name): return open(os.path.join(self.skill, 'catalog', name), encoding='utf-8').read()


class Check(Base):
    def test_in_sync_passes(self):
        code, out = self.check()
        self.assertEqual(code, 0, out)

    def test_new_table_is_reported_with_fix_command(self):
        self.sql('CREATE TABLE ht_gold_guest (guest_id TEXT PRIMARY KEY);')
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('In D1 but no catalog page:\n  ht_gold_guest\n', out)
        self.assertIn('python3 scripts/sync_schema.py update', out)
        self.assertNotIn('Catalog page but not in D1', out)

    def test_removed_table_is_reported(self):
        self.sql('DROP VIEW ht_gold_room_count;')
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('Catalog page but not in D1:\n  ht_gold_room_count\n', out)
        self.assertNotIn('no catalog page', out)

    def test_new_column_is_reported(self):
        self.sql('ALTER TABLE ht_gold_room ADD COLUMN floor INTEGER;')
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('Columns in D1 but not on the page:\n  ht_gold_room.floor\n', out)
        self.assertIn('python3 scripts/sync_schema.py update', out)
        for other in ('Columns on the page but not in D1', 'type changed'): self.assertNotIn(other, out)

    def test_removed_column_is_reported(self):
        self.sql('ALTER TABLE ht_gold_build DROP COLUMN built_at;')
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('Columns on the page but not in D1:\n  ht_gold_build.built_at\n', out)
        for other in ('Columns in D1 but not on the page', 'type changed'): self.assertNotIn(other, out)

    def test_retyped_column_is_reported(self):
        self.sql('DROP TABLE ht_gold_build; CREATE TABLE ht_gold_build (id TEXT PRIMARY KEY, built_at TEXT NOT NULL);')
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('Column type changed (page -> D1):\n  ht_gold_build.id: integer -> text\n', out)
        for other in ('Columns in D1 but not on the page', 'Columns on the page but not in D1'): self.assertNotIn(other, out)

    def test_null_change_is_reported_by_check(self):
        self.sql('DROP TABLE ht_gold_build; CREATE TABLE ht_gold_build (id INTEGER PRIMARY KEY, built_at TEXT);')
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('Column null changed (page -> D1):\n  ht_gold_build.built_at: no -> yes\n', out)

    def test_current_catalog_pages_parse(self):
        """the real skill folder: check may report drift, but must not fail to read a page"""
        shutil.rmtree(self.skill); shutil.copytree(os.path.join(HERE, '..', 'skills', 'query-warehouse'), self.skill)
        code, out = self.check()
        self.assertIn(code, (0, 1), out)
        self.assertNotIn('ERROR', out)

    def test_out_of_scope_objects_are_never_reported(self):
        self.sql('CREATE TABLE ht_gold_w_guest (id TEXT); CREATE TABLE fs_gold_w_menu (id INTEGER);'
                 'CREATE TABLE ht_silver_guest (id TEXT); CREATE TABLE fs_silver_menu (id INTEGER); CREATE TABLE fs_pipeline_run (id INTEGER);')
        code, out = self.check()
        self.assertEqual(code, 0, out)
        for name in ('_gold_w_', 'silver', 'pipeline', 'sqlite_'): self.assertNotIn(name, out)

    def test_foodstory_gold_tables_are_in_scope(self):
        self.sql('CREATE TABLE fs_gold_menu (id INTEGER);')
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('In D1 but no catalog page:\n  fs_gold_menu\n', out)

    def test_check_changes_nothing(self):
        self.sql('CREATE TABLE ht_gold_guest (guest_id TEXT); DROP TABLE ht_gold_build;')
        before = snapshot(self.skill)
        self.assertEqual(self.check()[0], 1)
        self.assertEqual(snapshot(self.skill), before)


class Update(Base):
    def test_new_table_gets_todo_page_and_index_line_then_check_passes_once_filled(self):
        self.sql('CREATE TABLE ht_gold_guest (property_id TEXT NOT NULL, guest_key TEXT NOT NULL, email TEXT, PRIMARY KEY (property_id, guest_key));')
        code, out = self.update()
        self.assertEqual(code, 0, out)
        self.assertIn('catalog/guest.md', out)
        self.assertEqual(self.page('guest.md'), (
            '# ht_gold_guest\n\nTODO\n\n**One row per:** `property_id, guest_key`\n\n**Usage notes:** TODO\n\n'
            '| Column | Type | Null | PII | Description |\n|---|---|---|---|---|\n'
            '| `property_id` | text | no | TODO | TODO |\n| `guest_key` | text | no | TODO | TODO |\n| `email` | text | yes | TODO | TODO |\n'))
        self.assertIn('### New tables (sort me)\n\n- [`ht_gold_guest`](./guest.md) - TODO\n', self.page('index.md'))
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('TODO left', out)
        self.assertIn('catalog/guest.md', out)
        for name in ('guest.md', 'index.md'):
            text = self.page(name).replace('TODO', 'Guests.')
            with open(os.path.join(self.skill, 'catalog', name), 'w', encoding='utf-8') as f: f.write(text)
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('Generated file differs from what update writes:\n  columns.json\n', out)  # the new descriptions are not in it yet
        self.assertEqual(self.update()[0], 0)
        code, out = self.check()
        self.assertEqual(code, 0, out)

    def test_new_view_page_has_view_title_and_no_key(self):
        self.sql('CREATE VIEW ht_gold_room_total AS SELECT count(*) AS n FROM ht_gold_room;')
        self.assertEqual(self.update()[0], 0)
        page = self.page('room_total.md')
        self.assertTrue(page.startswith('# ht_gold_room_total (view)\n'))
        self.assertIn('**One row per:** TODO\n', page)
        self.assertIn('- [`ht_gold_room_total`](./room_total.md) (view) - TODO\n', self.page('index.md'))

    def test_new_column_appends_todo_row_and_nothing_else_changes(self):
        before = self.page('room.md')
        self.sql('ALTER TABLE ht_gold_room ADD COLUMN floor INTEGER;')
        code, out = self.update()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.page('room.md'), before + '| `floor` | integer | yes | TODO | TODO |\n')
        self.assertIn('ht_gold_room.floor', out)

    def test_changed_type_and_null_refresh_cells_only(self):
        before = self.page('build.md')
        self.sql('DROP TABLE ht_gold_build; CREATE TABLE ht_gold_build (id TEXT PRIMARY KEY, built_at TEXT);')
        self.assertEqual(self.check()[0], 1)
        code, out = self.update()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.page('build.md'), before.replace('| `id` | integer | no |', '| `id` | text | no |')
                         .replace('| `built_at` | text | no |', '| `built_at` | text | yes |'))
        self.assertEqual(self.check(), (0, 'OK: 3 Gold tables, all documented.\n'))

    def test_removed_table_and_column_are_reported_not_deleted(self):
        self.sql('DROP VIEW ht_gold_room_count; ALTER TABLE ht_gold_build DROP COLUMN built_at;')
        catalog = os.path.join(self.skill, 'catalog')
        before = snapshot(catalog)
        code, out = self.update()
        self.assertEqual(code, 0, out)
        self.assertEqual(snapshot(catalog), before)  # the generated files follow D1; the pages are left for a person
        self.assertIn('ht_gold_room_count', out)
        self.assertIn('ht_gold_build.built_at', out)
        self.assertEqual(self.check()[0], 1)

    def test_second_update_changes_nothing(self):
        self.sql('CREATE TABLE ht_gold_guest (id TEXT PRIMARY KEY); ALTER TABLE ht_gold_room ADD COLUMN floor INTEGER;')
        self.update()
        before = snapshot(self.skill)
        code, out = self.update()
        self.assertEqual(code, 0, out)
        self.assertEqual(snapshot(self.skill), before)
        self.assertIn('Nothing to change', out)

    def test_in_sync_update_changes_nothing(self):
        before = snapshot(self.skill)
        self.assertEqual(self.update()[0], 0)
        self.assertEqual(snapshot(self.skill), before)

    def test_page_without_index_line_and_dead_index_line_fail_check(self):
        idx = os.path.join(self.skill, 'catalog', 'index.md')
        text = self.page('index.md').replace('- [`ht_gold_room`](./room.md) - One row per room.\n', '- [`ht_gold_gone`](./gone.md) - Gone.\n')
        with open(idx, 'w', encoding='utf-8') as f: f.write(text)
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('Catalog page with no index line:\n  room.md\n', out)
        self.assertIn('Index line pointing to no page:\n  gone.md\n', out)


class ForeignKeys(Base):
    """foreign keys in D1 <-> '[foreign key]' lines under **Relationships:** on the pages"""
    ROOM_FK = 'CREATE TABLE ht_gold_property (property_id TEXT PRIMARY KEY);' \
              'DROP TABLE ht_gold_room; CREATE TABLE ht_gold_room (property_id TEXT NOT NULL REFERENCES ht_gold_property, room_number TEXT NOT NULL, PRIMARY KEY (property_id, room_number));' \
              'CREATE INDEX ht_gold_room_by_number ON ht_gold_room (room_number);'
    ROOM_LINE = '- `ht_gold_room` (property_id) -> `ht_gold_property` (property_id) [foreign key]\n'

    def test_missing_foreign_key_line_fails_check(self):
        self.sql(self.ROOM_FK)
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('Foreign keys in D1 but not on the page:\n  ' + self.ROOM_LINE[2:], out)

    def test_update_creates_relationships_section_and_nothing_else_changes(self):
        before = self.page('room.md')
        self.sql(self.ROOM_FK)
        code, out = self.update()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.page('room.md'), before.replace('| Column', '**Relationships:**\n' + self.ROOM_LINE + '\n| Column'))
        self.assertIn('new foreign key line ' + self.ROOM_LINE[2:], out)

    def test_existing_section_gets_line_appended_and_multi_column_order_kept(self):
        path = os.path.join(self.skill, 'catalog', 'room.md')
        hand = '**Relationships:**\n' + self.ROOM_LINE + '- `ht_gold_build` ON (id)  - hand note\n\n'
        text = self.page('room.md').replace('| Column', hand + '| Column')
        with open(path, 'w', encoding='utf-8') as f: f.write(text)
        before = self.page('room.md')
        self.sql(self.ROOM_FK.replace('room_number))', 'room_number), FOREIGN KEY (room_number, property_id) REFERENCES ht_gold_slot)')
                 + 'CREATE TABLE ht_gold_slot (room_number TEXT, property_id TEXT, PRIMARY KEY (room_number, property_id));')
        code, out = self.update()
        self.assertEqual(code, 0, out)
        slot = '- `ht_gold_room` (room_number, property_id) -> `ht_gold_slot` (room_number, property_id) [foreign key]\n'
        self.assertEqual(self.page('room.md'), before.replace('hand note\n', 'hand note\n' + slot))

    def test_hand_spaced_foreign_key_line_still_matches(self):
        path = os.path.join(self.skill, 'catalog', 'room.md')
        text = self.page('room.md').replace('| Column', '**Relationships:**\n' + self.ROOM_LINE.replace(' -> ', '  ->  ') + '\n| Column')
        with open(path, 'w', encoding='utf-8') as f: f.write(text)
        self.sql(self.ROOM_FK)
        code, out = self.check()
        self.assertNotIn('Foreign key', out)
        before = self.page('room.md'); self.update()
        self.assertEqual(self.page('room.md'), before)

    def test_dropped_foreign_key_fails_check_and_update_only_reports_it(self):
        self.sql(self.ROOM_FK); self.update()
        self.sql('DROP INDEX ht_gold_room_by_number; DROP TABLE ht_gold_room;'
                 'CREATE TABLE ht_gold_room (property_id TEXT NOT NULL, room_number TEXT NOT NULL, PRIMARY KEY (property_id, room_number));'
                 'CREATE INDEX ht_gold_room_by_number ON ht_gold_room (room_number);')
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('Foreign key lines on the page but not in D1:\n  ' + self.ROOM_LINE[2:], out)
        before = snapshot(os.path.join(self.skill, 'catalog'))
        code, out = self.update()
        self.assertEqual(code, 0, out)
        self.assertEqual(snapshot(os.path.join(self.skill, 'catalog')), before)
        self.assertIn('delete line ' + self.ROOM_LINE[2:-1] + ' from catalog/room.md (foreign key gone from D1)', out)

    def test_new_table_page_lists_its_foreign_keys_and_second_update_changes_nothing(self):
        self.sql('CREATE TABLE ht_gold_guest (property_id TEXT, room_number TEXT, guest_id TEXT PRIMARY KEY,'
                 ' FOREIGN KEY (property_id, room_number) REFERENCES ht_gold_room);')
        self.assertEqual(self.update()[0], 0)
        self.assertIn('**Usage notes:** TODO\n\n**Relationships:**\n'
                      '- `ht_gold_guest` (property_id, room_number) -> `ht_gold_room` (property_id, room_number) [foreign key]\n\n| Column', self.page('guest.md'))
        self.assertNotIn('Relationships', self.page('build.md'))
        before = snapshot(self.skill)
        code, out = self.update()
        self.assertEqual((code, snapshot(self.skill)), (0, before), out)
        self.assertIn('Nothing to change', out)


class Generated(Base):
    """update writes columns.json and gold.sql from D1 (structure) + pages (meaning); check fails when they drift"""
    def gen(self, name): return open(os.path.join(self.skill, name), encoding='utf-8').read()

    def test_pii_flag_on_page_reaches_pii_columns_and_is_masked(self):
        path = os.path.join(self.skill, 'catalog', 'room.md')
        text = self.page('room.md').replace("| `room_number` | text | no |  |", "| `room_number` | text | no | **yes** |")
        with open(path, 'w', encoding='utf-8') as f: f.write(text)
        code, out = self.update()
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(self.gen('columns.json'))['pii_columns'], ['ht_gold_room.room_number'])
        sys.path.insert(0, os.path.join(HERE, '..', 'skills', 'query-warehouse', 'scripts'))
        import d1_query as d1
        old = d1.HERE; d1.HERE = os.path.join(self.skill, 'scripts'); os.makedirs(d1.HERE); self.addCleanup(setattr, d1, 'HERE', old)
        rows = [{'property_id': 'th07', 'room_number': '101'}]
        self.assertEqual(json.loads(d1.fmt(rows, 'json', d1.pii_columns('hoteltime'))), [{'property_id': 'th07', 'room_number': '***'}])

    def test_new_column_counts_as_pii_until_a_person_decides(self):
        self.sql('ALTER TABLE ht_gold_room ADD COLUMN floor INTEGER;')
        self.assertEqual(self.update()[0], 0)
        self.assertIn('ht_gold_room.floor', json.loads(self.gen('columns.json'))['pii_columns'])

    def test_hand_edit_to_either_generated_file_fails_check(self):
        for name in ('columns.json', 'gold.sql'):
            with self.subTest(name):
                path = os.path.join(self.skill, name); good = self.gen(name)
                with open(path, 'w', encoding='utf-8') as f: f.write(good.replace('ht_gold_room', 'ht_gold_rooms', 1))
                code, out = self.check()
                self.assertEqual(code, 1, out)
                self.assertIn(f'Generated file differs from what update writes:\n  {name}\n', out)
                with open(path, 'w', encoding='utf-8') as f: f.write(good)
        self.assertEqual(self.check()[0], 0)

    def test_update_twice_gives_identical_files(self):
        self.sql('CREATE TABLE ht_gold_guest (id TEXT PRIMARY KEY, room_number TEXT REFERENCES ht_gold_room (room_number));'
                 'CREATE INDEX ht_gold_guest_room ON ht_gold_guest (room_number); CREATE INDEX ht_gold_w_room_n ON ht_gold_w_room (room_number);')
        self.update()
        first = (self.gen('columns.json'), self.gen('gold.sql'))
        code, out = self.update()
        self.assertEqual((code, (self.gen('columns.json'), self.gen('gold.sql'))), (0, first), out)
        self.assertIn('Nothing to change', out)

    def test_columns_json_shape_and_values(self):
        data = json.loads(self.gen('columns.json'))
        self.assertEqual(list(data), ['schema_hash', 'conventions', 'tables', 'pii_columns'])
        self.assertEqual(list(data['tables']), ['ht_gold_build', 'ht_gold_room', 'ht_gold_room_count'])
        self.assertEqual(data['tables']['ht_gold_room'], {
            'kind': 'table', 'description': 'One row per room.', 'usage': '', 'joins': [], 'primary_key': ['property_id', 'room_number'],
            'columns': [{'name': 'property_id', 'type': 'TEXT', 'nullable': False, 'primary_key': True, 'pii': None, 'description': 'Hotel site.'},
                        {'name': 'room_number', 'type': 'TEXT', 'nullable': False, 'primary_key': True, 'pii': None, 'description': 'Room number.'}],
            'foreign_keys': []})
        self.assertEqual(data['tables']['ht_gold_room_count']['kind'], 'view')

    def test_ddl_header_names_this_script_and_round_trips(self):
        sql = self.gen('gold.sql')
        self.assertTrue(sql.startswith('-- Gold schema as published to D1 (tables, indexes, views). GENERATED from live D1 by scripts/sync_schema.py update'))
        for old in ('hoteltime-schema', 'gen_warehouse'): self.assertNotIn(old, sql)
        for out_of_scope in ('_gold_w_', 'silver', 'pipeline'): self.assertNotIn(out_of_scope, sql)
        self.assertIn('CREATE INDEX ht_gold_room_by_number', sql)
        # gold.sql alone rebuilds the same schema: load it into a fresh database and nothing changes
        os.remove(self.db); self.sql(sql)
        self.assertEqual(self.check(), (0, 'OK: 3 Gold tables, all documented.\n'))


class CouldNotRun(unittest.TestCase):
    """live D1 path: exit codes match d1_query.py, and the token never appears in the output"""
    TOKEN = 'sentinel-token-do-not-print-123'

    def setUp(self):
        self.home = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.home)

    def check(self, api):
        env = {**os.environ, 'DATA_WAREHOUSE_HOME': self.home, 'DATA_WAREHOUSE_D1_TOKEN': self.TOKEN, 'DATA_WAREHOUSE_API_BASE': api}
        r = subprocess.run([sys.executable, SCRIPT, 'check'], capture_output=True, text=True, env=env, timeout=60)
        self.assertNotIn(self.TOKEN, r.stdout + r.stderr)
        return r.returncode

    def login(self):
        with open(os.path.join(self.home, 'credentials.json'), 'w') as f:
            json.dump({'account_id': 'acc', 'databases': {'hoteltime': {'name': 'db', 'id': 'db-id'}}}, f)

    def test_no_credentials_exits_3(self):
        env = {k: v for k, v in os.environ.items() if k != 'DATA_WAREHOUSE_D1_TOKEN'}
        r = subprocess.run([sys.executable, SCRIPT, 'check'], capture_output=True, text=True, env={**env, 'DATA_WAREHOUSE_HOME': self.home})
        self.assertEqual(r.returncode, 3, r.stderr)

    def test_rejected_token_exits_4(self):
        self.login()
        with fake_cloudflare(401, 10000) as api: self.assertEqual(self.check(api), 4)

    def test_cloudflare_error_exits_5(self):
        self.login()
        with fake_cloudflare(400, 7500) as api: self.assertEqual(self.check(api), 5)

    def test_html_error_page_exits_5_not_1(self):
        """Cloudflare's edge can answer 200 with an HTML page; that is 'could not run', never 'differences'"""
        self.login()
        with fake_cloudflare(200, 0, b'<html>Cloudflare is down</html>') as api: self.assertEqual(self.check(api), 5)


def snapshot(folder):
    return {p: pathlib.Path(p).read_bytes() for p in glob.glob(os.path.join(folder, '**', '*'), recursive=True) if os.path.isfile(p)}


@contextlib.contextmanager
def fake_cloudflare(status, cf_code, raw=None):
    """local HTTP server answering every request with a Cloudflare-style error (or the raw bytes given)"""
    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = raw or json.dumps({'success': False, 'errors': [{'code': cf_code, 'message': 'nope'}]}).encode()
            self.send_response(status); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
        def log_message(self, *a): pass
    srv = http.server.HTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    try: yield f'http://127.0.0.1:{srv.server_port}'
    finally: srv.shutdown()


if __name__ == '__main__': unittest.main()
