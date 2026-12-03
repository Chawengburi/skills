-- Gold schema as published to D1 (tables, indexes, views). GENERATED from live D1 by scripts/sync_schema.py update - do not edit.
-- Money columns are integer satang (1/100 THB). Dates are ISO text. Ids are text.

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

CREATE INDEX ht_gold_arrival_reservation ON ht_gold_arrival (property_id, reservation_number);

CREATE VIEW ht_gold_account_inference AS
SELECT a.property_id, a.account_id,
       (SELECT CAST(max(CAST(r.reservation_number AS INTEGER)) AS TEXT) FROM ht_gold_reservation r
        WHERE r.property_id = a.property_id AND r.reservation_number NOT GLOB '*[^0-9]*'
          AND CAST(r.reservation_number AS INTEGER) <= CAST(a.account_id AS INTEGER)
          AND CAST(a.account_id AS INTEGER) - CAST(r.reservation_number AS INTEGER) <= 50) AS reservation_number
FROM ht_gold_account a
WHERE a.kind IN ('hotel', 'guest') AND a.account_id NOT GLOB '*[^0-9]*';
