-- Gold schema as published to D1 (tables, indexes, views). GENERATED from live D1 by scripts/sync_schema.py update - do not edit.
-- Money: ht_gold_* integer satang (1/100 THB), fs_gold_* REAL baht. Dates are ISO text. Ids are text.

CREATE TABLE fs_gold_bill (
  property_id     TEXT NOT NULL,
  receipt_number  TEXT NOT NULL,
  business_day    TEXT NOT NULL,
  payment_time    TEXT,
  open_date       TEXT,
  open_time       TEXT,
  summary_price   REAL,
  discount_by_item REAL,
  subtotal_bill_discount REAL,
  service_charge  REAL,
  vat             REAL,
  total           REAL,
  payment_type    TEXT,
  seat_kind       TEXT NOT NULL,   -- Table · Room · Several rooms · Unknown room · Walk-in · unknown
  table_no        TEXT,            -- as written
  room_no         TEXT,            -- Room: '601' · Several rooms: '508,601' (sorted). Join hotel data through fs_gold_bill_room
  source_file_key TEXT NOT NULL,
  source_row      INTEGER NOT NULL,
  PRIMARY KEY (property_id, receipt_number)
);

CREATE TABLE fs_gold_bill_item (
  property_id      TEXT NOT NULL,
  receipt_number   TEXT NOT NULL,
  line_no          INTEGER NOT NULL,   -- position among all the Bill's salebybilldetail lines, voided ones included
  product_name     TEXT NOT NULL,      -- ADR 0001 cleaned, Options taken out
  qty              INTEGER,
  unit_price       REAL,
  item_discount    REAL,
  net_price        REAL,
  option_text_left TEXT,               -- text that wasn't Options; then product_name is the whole name (build_gold warns)
  source_file_key  TEXT NOT NULL,
  source_row       INTEGER NOT NULL,
  PRIMARY KEY (property_id, receipt_number, line_no),
  FOREIGN KEY (property_id, receipt_number) REFERENCES fs_gold_bill
);

CREATE TABLE fs_gold_bill_item_option (
  property_id     TEXT NOT NULL,
  receipt_number  TEXT NOT NULL,
  line_no         INTEGER NOT NULL,
  option_name     TEXT NOT NULL,
  option_group    TEXT,
  qty_per_unit    INTEGER NOT NULL,
  qty             INTEGER,
  source_file_key TEXT NOT NULL,
  source_row      INTEGER NOT NULL,
  PRIMARY KEY (property_id, receipt_number, line_no, option_name),
  FOREIGN KEY (property_id, receipt_number, line_no) REFERENCES fs_gold_bill_item
);

CREATE TABLE fs_gold_bill_room (
  property_id     TEXT NOT NULL,
  receipt_number  TEXT NOT NULL,
  room_no         TEXT NOT NULL,
  PRIMARY KEY (property_id, receipt_number, room_no),
  FOREIGN KEY (property_id, receipt_number) REFERENCES fs_gold_bill (property_id, receipt_number)
);

CREATE TABLE fs_gold_build (
  build_id          INTEGER PRIMARY KEY,   -- 1, 2, … in build order (built_at is per second: two builds can share it); the push diffs by it
  built_at          TEXT NOT NULL,   -- UTC
  file_count        INTEGER NOT NULL,   -- Silver files (fs_source_files holds each one)
  files_sha256      TEXT NOT NULL,      -- sha256 of the JSON list [{file, report, day, rows, sha256}]: the full list is over D1's ~100 KB per statement
  bills             INTEGER NOT NULL,
  bill_items        INTEGER NOT NULL,
  bill_item_options INTEGER NOT NULL,
  oracle_checks     INTEGER NOT NULL,
  oracle_fails      INTEGER NOT NULL
);

CREATE TABLE fs_gold_current_stock (
  property_id     TEXT NOT NULL,
  item_code       TEXT,               -- NULL when blank
  item_name       TEXT,               -- as in the export
  item_key        TEXT NOT NULL,      -- code, else name (as fs_gold_inventory_movement)
  tag             TEXT,
  unit            TEXT,
  stock_on_hand   REAL,               -- negative kept as FoodStory shows it
  maximum_stock   REAL,
  price_per_unit  REAL,
  stock_value     REAL,               -- FoodStory's value, not recomputed: the file rounds quantity, values the full quantity
  taken_at        TEXT NOT NULL,
  source_file_key TEXT NOT NULL,
  source_row      INTEGER NOT NULL,
  PRIMARY KEY (property_id, item_key)
);

CREATE TABLE fs_gold_inventory_movement (
  property_id     TEXT NOT NULL,
  movement_id     TEXT NOT NULL,
  business_day    TEXT NOT NULL,      -- the movement's Date
  time            TEXT,
  item_code       TEXT,               -- NULL when blank
  item_name       TEXT,               -- as on this row (old exports show the item's current name)
  item_key        TEXT NOT NULL,      -- code, else name
  unit            TEXT,
  event           TEXT,
  qty_before      REAL,
  qty_change      REAL,
  qty_after       REAL,
  old_price       REAL,               -- unit prices
  adjust_price    REAL,
  new_price       REAL,
  value           REAL,               -- qty_change × adjust_price
  updated_by      TEXT,
  remarks         TEXT,
  source_file_key TEXT NOT NULL,
  source_row      INTEGER NOT NULL,
  PRIMARY KEY (property_id, movement_id)
);

CREATE TABLE fs_gold_option_cost (
  property_id     TEXT NOT NULL,
  product_name    TEXT NOT NULL,
  option_group    TEXT NOT NULL,
  option_name     TEXT NOT NULL,      -- joins fs_gold_bill_item_option on product + group + name
  business_day    TEXT NOT NULL,
  cost            REAL NOT NULL,      -- cost of one unit of the Option
  snapshot_day    TEXT NOT NULL,
  source_file_key TEXT NOT NULL,
  source_rows     INTEGER NOT NULL,   -- ingredientaddon rows added up
  PRIMARY KEY (property_id, product_name, option_group, option_name, business_day)
);

CREATE TABLE fs_gold_oracle_result (
  business_day   TEXT NOT NULL,
  report         TEXT NOT NULL,      -- salebydate · salebysumdate · pay · salebychannel · salebyproductdaily · summary_stock_movement · used_stock · current_stock
  payment_method TEXT NOT NULL,      -- pay only, else ''
  measure        TEXT NOT NULL,      -- the report's column name (current_stock: item_key)
  gold_value     REAL NOT NULL,
  report_value   REAL NOT NULL,
  difference     REAL NOT NULL,      -- Gold − report
  result         TEXT NOT NULL,      -- pass · fail · known (a fail listed in catalog/known_failures.csv, D26)
  reason         TEXT,               -- known only: why, from the list
  PRIMARY KEY (business_day, report, payment_method, measure)
);

CREATE TABLE fs_gold_product (
  property_id     TEXT NOT NULL,
  product_name    TEXT NOT NULL,
  category        TEXT NOT NULL,      -- latest snapshot, else the latest sold line; '(typed in)' when FoodStory has none
  product_group   TEXT,
  price           REAL,               -- menu price, latest snapshot; NULL when not in costbyproduct
  has_recipe      INTEGER NOT NULL,   -- in costbyproduct, so it has a cost (fs_gold_product_cost); else cost unknown
  typed_in        INTEGER NOT NULL,   -- typed in at the till: not on the menu, no category (decision 7)
  in_room_rate    INTEGER NOT NULL,   -- hotel breakfast at price 0: included in the room price/package, not menu profit (decision 5)
  first_sold      TEXT,               -- business day
  last_sold       TEXT,
  source_file_key TEXT NOT NULL,      -- latest costbyproduct row, else the latest sold salebybilldetail line
  source_row      INTEGER NOT NULL,
  PRIMARY KEY (property_id, product_name)
);

CREATE TABLE fs_gold_product_cost (
  property_id     TEXT NOT NULL,
  product_name    TEXT NOT NULL,
  business_day    TEXT NOT NULL,
  price           REAL,
  cost            REAL,               -- recipe cost of one unit, Options not included
  snapshot_day    TEXT NOT NULL,      -- = business_day, or the earlier day it was carried from
  source_file_key TEXT NOT NULL,
  source_row      INTEGER NOT NULL,
  PRIMARY KEY (property_id, product_name, business_day),
  FOREIGN KEY (property_id, product_name) REFERENCES fs_gold_product
);

CREATE TABLE ht_gold_account (
  property_id         TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  account_id          TEXT NOT NULL,
  kind                TEXT NOT NULL CHECK (kind IN ('hotel', 'guest', 'post_master', 'unknown')),
  reservation_number  TEXT,
  link_source         TEXT CHECK (link_source IN ('observed', 'inferred')),
  customer_name       TEXT,  -- pii: name
  currency            TEXT,
  first_seen_at       TEXT NOT NULL,
  last_seen_at        TEXT NOT NULL,
  last_source_file_key TEXT NOT NULL,
  PRIMARY KEY (property_id, account_id),
  CHECK (kind <> 'post_master' OR reservation_number IS NULL),
  CHECK ((reservation_number IS NULL) = (link_source IS NULL))
);

CREATE TABLE ht_gold_account_kind_conflict (
  property_id TEXT NOT NULL,
  account_id  TEXT NOT NULL,
  kind        TEXT NOT NULL,
  PRIMARY KEY (property_id, account_id, kind)
);

CREATE TABLE ht_gold_account_link_conflict (
  property_id        TEXT NOT NULL,
  account_id         TEXT NOT NULL,
  reservation_number TEXT NOT NULL,
  PRIMARY KEY (property_id, account_id, reservation_number)
);

CREATE TABLE ht_gold_arrival (
  property_id            TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  arrival                TEXT NOT NULL,
  reservation_number     TEXT NOT NULL,
  room_slot              TEXT NOT NULL,   -- = room_number หรือ '?1', '?2' … เมื่อยังไม่กำหนดห้อง
  room_number            TEXT,
  departure              TEXT,
  nights                 INTEGER,
  reservation_arrival    TEXT,
  reservation_departure  TEXT,
  booked_room_type       TEXT,            -- ตามที่รายงานต้นทางพิมพ์ (arrival_period/arrivals เป็นชื่อเต็ม · Stay เป็นรหัส)
  assigned_room_type     TEXT,
  agent                  TEXT,
  is_day_use             INTEGER NOT NULL,
  is_room_change         INTEGER NOT NULL,
  reservation_owner      TEXT,            -- pii: name
  booked_guest_name      TEXT,            -- pii: name
  source                 TEXT NOT NULL CHECK (source IN ('in_house_guests', 'arrivals', 'reservations_by_arrival_date', 'arrival_period', 'arrival_ahead', 'stay')),
  source_as_of           TEXT NOT NULL,
  checkin_state          TEXT NOT NULL CHECK (checkin_state IN ('in_house', 'checked_in', 'not_yet', 'unknown')),
  checkin_evidence       TEXT,
  checkin_seen_at        TEXT,
  checkin_as_of          TEXT,
  PRIMARY KEY (property_id, arrival, reservation_number, room_slot)
);

CREATE TABLE ht_gold_arrival_guest (
  property_id         TEXT NOT NULL,
  arrival             TEXT NOT NULL,
  reservation_number  TEXT NOT NULL,
  room_slot           TEXT NOT NULL,
  guest_name          TEXT NOT NULL,   -- pii: name
  guest_key           TEXT,
  seen_at             TEXT NOT NULL,
  PRIMARY KEY (property_id, arrival, reservation_number, room_slot, guest_name),
  FOREIGN KEY (property_id, arrival, reservation_number, room_slot) REFERENCES ht_gold_arrival (property_id, arrival, reservation_number, room_slot),
  FOREIGN KEY (property_id, guest_key) REFERENCES ht_gold_guest (property_id, guest_key)
);

CREATE TABLE ht_gold_arrival_room_conflict (
  property_id         TEXT NOT NULL,
  arrival             TEXT NOT NULL,
  reservation_number  TEXT NOT NULL,
  room_number         TEXT NOT NULL,   -- ห้องที่แหล่งนี้ให้ แต่แพ้ผู้ชนะ
  source              TEXT NOT NULL,
  source_as_of        TEXT NOT NULL,
  winner_source       TEXT NOT NULL,
  PRIMARY KEY (property_id, arrival, reservation_number, source, room_number)
);

CREATE TABLE ht_gold_audit_trail (
  property_id         TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  event_at            TEXT NOT NULL,      -- เวลาไทย YYYY-MM-DDTHH:MM:SS (ไม่ใช่ UTC)
  tie_no              INTEGER NOT NULL,   -- 1, 2… ในวินาทีเดียวกัน
  user_name           TEXT,               -- NULL = งานอัตโนมัติของ HotelTime
  operation           TEXT NOT NULL,
  object_type         TEXT,
  object_id           TEXT,
  object_url          TEXT,               -- หน้าเว็บ HotelTime ที่ลิงก์ในหน้า audit ชี้ไป
  related_type        TEXT,
  related_id          TEXT,
  related_url         TEXT,               -- NULL สำหรับ Room of reservation: ลิงก์จริงใช้ ID ที่ไฟล์ CSV ไม่มี
  reservation_number  TEXT,               -- จากฝั่งใดก็ได้ที่เป็น Reservation
  room_number         TEXT,               -- จาก Room of reservation · เมื่อ object เป็น Room (ไฟล์ให้แค่ ID ภายใน) อนุมานจากห้องของการจองตอนนั้น ไม่แน่ใจ = NULL
  description         TEXT,               -- pii: free text
  data                TEXT,               -- pii: IP address, free text
  source_file_key     TEXT NOT NULL,
  PRIMARY KEY (property_id, event_at, tie_no)
);

CREATE TABLE ht_gold_build (
  id                  INTEGER PRIMARY KEY CHECK (id = 1),   -- แถวเดียว = รอบ build ล่าสุด
  built_at            TEXT NOT NULL,                        -- UTC เวลาที่ build (ISO)
  silver_files        INTEGER NOT NULL,                     -- จำนวนไฟล์ silver ที่ gold ใช้ (status ok/superseded)
  silver_latest_as_of TEXT,                                 -- as_of ล่าสุดของไฟล์เหล่านั้น = ข้อมูลในไฟล์ล่าสุดที่ gold เห็น
  oracle_status       TEXT NOT NULL CHECK (oracle_status IN ('pending', 'pass', 'fail', 'no-data')),
  oracle_checked_at   TEXT
);

CREATE TABLE ht_gold_daily_payment (
  property_id       TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  issue_date        TEXT NOT NULL CHECK (issue_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
  payment_type      TEXT NOT NULL,   -- HotelTime "Payment type"; '' = ใบแก้ไข/ยกเลิกที่ไม่ระบุ
  payment_target    TEXT,            -- HotelTime "Payment target": Cash / Card / Bank transfer / Custom
  ota_virtual_card  INTEGER NOT NULL CHECK (ota_virtual_card IN (0, 1)),
  total_incl_vat    REAL NOT NULL,   -- HotelTime "Total incl. VAT" รวมต่อวัน, ROUND(SUM, 2)
  currency          TEXT NOT NULL,   -- 'THB' (Accounting report ไม่มีคอลัมน์สกุลเงิน)
  invoice_count     INTEGER NOT NULL,
  source_rows       INTEGER NOT NULL,
  first_seen_at     TEXT NOT NULL,
  last_seen_at      TEXT NOT NULL,
  source_file_key   TEXT NOT NULL,
  PRIMARY KEY (property_id, issue_date, payment_type, ota_virtual_card)
);

CREATE TABLE ht_gold_daily_revenue (
  property_id            TEXT NOT NULL,
  data_date              TEXT NOT NULL CHECK (data_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
  revenue_centre_id      TEXT NOT NULL,
  item                   TEXT NOT NULL,
  quantity               INTEGER NOT NULL,
  total_excl_vat_satang  INTEGER NOT NULL,
  vat_satang             INTEGER NOT NULL,
  currency               TEXT NOT NULL,
  source_rows            INTEGER NOT NULL,
  first_seen_at          TEXT NOT NULL,
  last_seen_at           TEXT NOT NULL,
  source_file_key         TEXT NOT NULL,
  PRIMARY KEY (property_id, data_date, revenue_centre_id, item),
  FOREIGN KEY (property_id, revenue_centre_id) REFERENCES ht_gold_revenue_centre (property_id, revenue_centre_id)
);

CREATE TABLE ht_gold_data_gaps (
  property_id TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  day     TEXT NOT NULL,                 -- วันที่ (เวลาไทย) ของภาพสิ้นวันที่ไม่มี
  round   TEXT NOT NULL,                 -- รอบที่ใช้ตัดสิน: '23'
  report  TEXT NOT NULL,                 -- '*' = ทุกรายงานสแนปช็อตของวันนั้น · หรือชื่อรายงานเดียว (เช่น 'departures')
  kind    TEXT NOT NULL CHECK (kind IN ('snapshot-missing', 'fetch-failed')),   -- ไม่มีร่องรอยว่ารอบทำงาน / รอบทำงานแต่ดึงล้ม
  reason  TEXT NOT NULL,                 -- 'not-run' หรือ errorKind ของ exporter: dns|network|login|form|other|unknown
  PRIMARY KEY (property_id, day, round, report)
);

CREATE TABLE ht_gold_guest (
  property_id          TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  guest_key            TEXT NOT NULL,
  key_kind             TEXT NOT NULL CHECK (key_kind IN ('document', 'reservation_name')),
  given_name           TEXT,   -- pii: name
  family_name          TEXT,   -- pii: name
  birth_date           TEXT,   -- pii: birthday
  document_number      TEXT,   -- pii: document
  nationality          TEXT,
  state                TEXT,   -- ช่อง "State" ของรายงาน (ค่าที่พบเป็นชื่อประเทศ ไม่ใช่จังหวัด) ไม่แปลความเพิ่ม
  email                TEXT,   -- pii: email
  telephone            TEXT,   -- pii: phone
  first_seen_at        TEXT NOT NULL,
  last_seen_at         TEXT NOT NULL,
  last_source_file_key TEXT NOT NULL,
  PRIMARY KEY (property_id, guest_key)
);

CREATE TABLE ht_gold_in_house_guest (
  property_id              TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  taken_at                 TEXT NOT NULL,
  reservation_number       TEXT NOT NULL,
  room_number              TEXT NOT NULL,
  guest_name               TEXT NOT NULL,   -- pii: name
  reservation_owner        TEXT,            -- pii: name
  guest_key                TEXT,
  arrival                  TEXT,
  departure                TEXT,
  number_of_guests         INTEGER,
  assigned_room_type_code  TEXT,
  agent                    TEXT,
  client_type              TEXT,
  age_group                TEXT,
  price_night              REAL,
  is_day_use               INTEGER NOT NULL,
  PRIMARY KEY (property_id, reservation_number, room_number, guest_name)
);

CREATE TABLE ht_gold_invoice (
  property_id          TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  invoice_number       TEXT NOT NULL,
  kind                 TEXT NOT NULL CHECK (kind IN ('deposit', 'closed_account', 'correction')),
  status               TEXT NOT NULL CHECK (status IN ('issued', 'cancelled')),
  issue_date           TEXT,
  tax_effective_date   TEXT,
  customer_name        TEXT,  -- pii: name
  tax_id               TEXT,  -- pii: tax id
  identity_document_no TEXT,  -- pii: identity document
  currency             TEXT,
  vat_base_satang      INTEGER,
  vat_satang           INTEGER,
  total_satang         INTEGER,
  reservation_number   TEXT,
  post_master_id       TEXT,
  link_evidence        TEXT CHECK (link_evidence IN ('deposit_journal', 'unpaid_invoices', 'both')),
  first_seen_at        TEXT NOT NULL,
  last_seen_at         TEXT NOT NULL,
  last_source_file_key TEXT NOT NULL,
  PRIMARY KEY (property_id, invoice_number),
  CHECK (reservation_number IS NULL OR post_master_id IS NULL),
  CHECK ((reservation_number IS NULL AND post_master_id IS NULL) = (link_evidence IS NULL))
);

CREATE TABLE ht_gold_invoice_link (
  property_id           TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  invoice_number        TEXT NOT NULL,
  linked_invoice_number TEXT NOT NULL,
  PRIMARY KEY (property_id, invoice_number, linked_invoice_number)
);

CREATE TABLE ht_gold_invoice_link_conflict (
  property_id    TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  invoice_number TEXT NOT NULL,
  source         TEXT NOT NULL,   -- deposit_journal | unpaid_invoices
  target         TEXT NOT NULL,   -- 'reservation N' / 'post master PM#' / 'reservation N + post master PM#'
  PRIMARY KEY (property_id, invoice_number, source, target)
);

CREATE TABLE ht_gold_lookup (
  property_id    TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  kind           TEXT NOT NULL,
  code           TEXT NOT NULL,
  name           TEXT NOT NULL,
  first_seen_at  TEXT NOT NULL,
  last_seen_at   TEXT NOT NULL,
  source_file_key TEXT NOT NULL,
  PRIMARY KEY (property_id, kind, code)
);

CREATE TABLE ht_gold_occupancy_room_conflict (
  property_id        TEXT NOT NULL,
  taken_at           TEXT NOT NULL,
  reservation_number TEXT NOT NULL,
  room_number        TEXT NOT NULL,
  PRIMARY KEY (property_id, taken_at, reservation_number, room_number)
);

CREATE TABLE ht_gold_occupancy_snapshot (
  property_id         TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  taken_at            TEXT NOT NULL,
  reservation_number  TEXT NOT NULL,
  room_number         TEXT,
  seen_in             TEXT NOT NULL,
  eta                 TEXT,
  etd                 TEXT,
  due_balance_satang  INTEGER,
  reservation_owner   TEXT,               -- pii: name
  guest_names         TEXT NOT NULL,      -- pii: name
  guest_names_source  TEXT,
  guest_names_lossy   INTEGER NOT NULL,
  room_slot           TEXT NOT NULL,   -- = coalesce(room_number, '') · มีไว้ให้ "ยังไม่กำหนดห้อง" อยู่ใน PK ได้ (NULL ใน PK ไม่กันซ้ำ)
  PRIMARY KEY (property_id, taken_at, reservation_number, room_slot)
);

CREATE TABLE ht_gold_oracle_result (
  oracle_id       TEXT PRIMARY KEY,
  status          TEXT NOT NULL CHECK (status IN ('pass', 'fail', 'no-data')),
  compared_days   INTEGER NOT NULL,
  differences     INTEGER NOT NULL,
  checked_at      TEXT NOT NULL
);

CREATE TABLE ht_gold_property (
  property_id TEXT PRIMARY KEY,
  site        TEXT NOT NULL
);

CREATE TABLE ht_gold_reservation (
  property_id           TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  reservation_number    TEXT NOT NULL,
  status_code           TEXT,
  reserved_date         TEXT,
  created_date          TEXT,
  owner_name            TEXT,  -- pii: name
  owner_name_lossy      INTEGER NOT NULL,
  channel_manager_id    TEXT,
  origin_reservation_id TEXT,
  created_by            TEXT,
  segment_code          TEXT,
  source_code           TEXT,
  agent_code            TEXT,
  client_type_code      TEXT,
  first_seen_at         TEXT NOT NULL,
  last_seen_at          TEXT NOT NULL,
  last_source_file_key   TEXT NOT NULL,
  cancelled_at          TEXT,  -- เวลายกเลิกจากรายการ "Search cancelled reservations" (การยกเลิกล่าสุด) · มีค่าแม้กู้คืนแล้ว (ดู reinstated_seen_at)
  cancellation_reason   TEXT,
  reinstated_seen_at    TEXT,  -- ไฟล์ search/ratecode ที่ใหม่กว่ารายการยกเลิกเห็นการจองนี้อีก = กู้คืนแล้ว (รู้แค่เวลาที่ไฟล์เห็น ไม่ใช่เวลากู้คืนจริง)
  PRIMARY KEY (property_id, reservation_number),
  UNIQUE (property_id, channel_manager_id)
);

CREATE TABLE ht_gold_reservation_guest (
  property_id          TEXT NOT NULL,
  reservation_number   TEXT NOT NULL,
  guest_key            TEXT NOT NULL,
  room                 TEXT,
  reason_of_stay       TEXT,
  reservation_from     TEXT,
  reservation_to       TEXT,
  first_seen_at        TEXT NOT NULL,
  last_seen_at         TEXT NOT NULL,
  PRIMARY KEY (property_id, reservation_number, guest_key),
  FOREIGN KEY (property_id, guest_key) REFERENCES ht_gold_guest (property_id, guest_key)
);

CREATE TABLE ht_gold_revenue_centre (
  property_id       TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  revenue_centre_id TEXT NOT NULL,
  code              TEXT NOT NULL,
  name              TEXT NOT NULL,
  first_seen_at     TEXT NOT NULL,
  last_seen_at      TEXT NOT NULL,
  source_file_key    TEXT NOT NULL,
  PRIMARY KEY (property_id, revenue_centre_id)
);

CREATE TABLE ht_gold_room (
  property_id TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  room_number TEXT NOT NULL,
  room_type   TEXT,
  room_group  TEXT,
  PRIMARY KEY (property_id, room_number)
);

CREATE TABLE ht_gold_room_closure (
  property_id   TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  room_number   TEXT NOT NULL,
  closed_from   TEXT NOT NULL,
  closed_to     TEXT NOT NULL,
  closure_type  TEXT NOT NULL,
  notes         TEXT,
  first_seen_at TEXT NOT NULL,
  last_seen_at  TEXT NOT NULL,
  PRIMARY KEY (property_id, room_number, closed_from, closed_to, closure_type)
);

CREATE TABLE ht_gold_room_status_conflict (
  property_id TEXT NOT NULL,
  taken_at    TEXT NOT NULL,
  room_number TEXT NOT NULL,
  status      TEXT NOT NULL,
  PRIMARY KEY (property_id, taken_at, room_number, status)
);

CREATE TABLE ht_gold_room_status_snapshot (
  property_id TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  taken_at    TEXT NOT NULL,
  room_number TEXT NOT NULL,
  status      TEXT,
  operation   TEXT,
  linen       INTEGER,
  seen_in     TEXT NOT NULL,
  PRIMARY KEY (property_id, taken_at, room_number)
);

CREATE TABLE ht_gold_room_type (
  property_id    TEXT NOT NULL REFERENCES ht_gold_property (property_id),
  code           TEXT NOT NULL,
  full_name      TEXT,
  first_seen_at  TEXT NOT NULL,
  last_seen_at   TEXT NOT NULL,
  source_file_key TEXT NOT NULL,
  PRIMARY KEY (property_id, code)
);

CREATE TABLE ht_gold_source_freshness (
  document_type   TEXT PRIMARY KEY,
  files           INTEGER NOT NULL,
  latest_as_of    TEXT NOT NULL,
  latest_range_to TEXT
);

CREATE TABLE ht_gold_stay (
  property_id               TEXT NOT NULL,
  reservation_number        TEXT NOT NULL,
  stay_no                   INTEGER NOT NULL,
  hoteltime_stay_id         TEXT,
  room                      TEXT,
  booked_room_type_code     TEXT,
  assigned_room_type_code   TEXT,
  arrival                   TEXT NOT NULL,
  departure                 TEXT NOT NULL,
  nights                    INTEGER,
  price_list_code           TEXT,
  persons                   INTEGER,
  booked_guest_count        INTEGER,
  booked_guest_names        TEXT NOT NULL,  -- pii: name
  booked_guest_names_lossy  INTEGER NOT NULL,
  average_room_rate_satang  INTEGER,
  total_for_accommodation_satang INTEGER,
  total_incl_vat_satang     INTEGER,
  unpaid_satang             INTEGER,
  currency                  TEXT,
  seen_in                   TEXT NOT NULL,
  first_seen_at             TEXT NOT NULL,
  last_seen_at              TEXT NOT NULL,
  last_source_file_key       TEXT NOT NULL,
  PRIMARY KEY (property_id, reservation_number, stay_no),
  FOREIGN KEY (property_id, reservation_number) REFERENCES ht_gold_reservation (property_id, reservation_number)
);

CREATE TABLE sara_gold_build (
  build_id     INTEGER PRIMARY KEY,   -- 1, 2, … in build order
  built_at     TEXT NOT NULL,         -- UTC
  file_count   INTEGER NOT NULL,      -- Silver files (sara_source_files holds each one)
  files_sha256 TEXT NOT NULL,         -- sha256 of the JSON list [{file, taken_at, rows, sha256}]
  requests     INTEGER NOT NULL
);

CREATE TABLE sara_gold_oracle_result (
  report                TEXT PRIMARY KEY,
  result                TEXT NOT NULL,      -- pass, fail, no-data (not checked)
  checked_rows          INTEGER NOT NULL,
  different_rows        INTEGER NOT NULL,
  different_row_numbers TEXT,               -- the first ten, as rows of the summary table
  table_file            TEXT,               -- the summary table compared
  run_folder            TEXT,               -- the latest take that has a table to compare
  taken_at              TEXT                -- takenAt of its List of Requests
);

CREATE TABLE sara_gold_request (
  property_id     TEXT NOT NULL,
  request_id      TEXT NOT NULL,
  request_family  TEXT,
  department      TEXT,
  created_on      TEXT,   -- 2026-11-05 08:44 (Thai time), so it sorts by date; the text SARA wrote when unreadable
  location        TEXT,   -- pii: free text
  title           TEXT,   -- pii: free text
  description     TEXT,   -- pii: free text
  closed_on       TEXT,   -- one space while open
  resolution_time TEXT,   -- as SARA shows it, '-' while open
  due_time        TEXT,
  requestor       TEXT,   -- pii: staff name
  owner_name      TEXT,   -- pii: staff name
  status          TEXT,
  comment         TEXT,   -- pii: free text (Closing/Onhold Comment)
  created_at      TEXT,   -- same as created_on, but NULL when empty or unreadable
  closed_at       TEXT,   -- closed_on, same form
  due_at          TEXT,   -- due_time, same form
  first_seen_at   TEXT NOT NULL,   -- takenAt of the first and the last file that holds the Request
  last_seen_at    TEXT NOT NULL,
  source_file     TEXT NOT NULL,   -- the file the values are from
  PRIMARY KEY (property_id, request_id)
);

CREATE INDEX ht_gold_arrival_reservation ON ht_gold_arrival (property_id, reservation_number);

CREATE VIEW ht_gold_account_inference AS
SELECT a.property_id, a.account_id,
       (SELECT CAST(max(CAST(r.reservation_number AS INTEGER)) AS TEXT) FROM ht_gold_reservation r
        WHERE r.property_id = a.property_id AND r.reservation_number NOT GLOB '*[^0-9]*'
          AND CAST(r.reservation_number AS INTEGER) <= CAST(a.account_id AS INTEGER)
          AND CAST(a.account_id AS INTEGER) - CAST(r.reservation_number AS INTEGER) <= 50) AS reservation_number
FROM ht_gold_account a
WHERE a.kind IN ('hotel', 'guest') AND a.account_id NOT GLOB '*[^0-9]*';
