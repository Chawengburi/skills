-- Gold schema as published to D1 (tables, indexes, views). GENERATED from live D1 by scripts/sync_schema.py update - do not edit.
-- Money: ht_gold_* integer satang (1/100 THB), fs_gold_* REAL baht. Dates are ISO text. Ids are text.

CREATE TABLE ht_gold_build (id INTEGER PRIMARY KEY, built_at TEXT NOT NULL);

CREATE TABLE ht_gold_room (property_id TEXT NOT NULL, room_number TEXT NOT NULL, PRIMARY KEY (property_id, room_number));

CREATE INDEX ht_gold_room_by_number ON ht_gold_room (room_number);

CREATE VIEW ht_gold_room_count AS SELECT property_id, count(*) AS rooms FROM ht_gold_room GROUP BY property_id;
