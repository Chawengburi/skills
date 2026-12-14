-- Test schema: two documented Gold tables, one documented Gold view, plus objects the check must ignore.
CREATE TABLE ht_gold_build (id INTEGER PRIMARY KEY, built_at TEXT NOT NULL);
CREATE TABLE ht_gold_room (property_id TEXT NOT NULL, room_number TEXT NOT NULL, PRIMARY KEY (property_id, room_number));
CREATE VIEW ht_gold_room_count AS SELECT property_id, count(*) AS rooms FROM ht_gold_room GROUP BY property_id;
CREATE TABLE fs_silver_order (id INTEGER PRIMARY KEY);
CREATE TABLE ht_gold_w_room (room_number TEXT);
CREATE TABLE fs_gold_w_order (id INTEGER);
CREATE TABLE ht_silver_room (room_number TEXT);
CREATE TABLE ht_pipeline_run (id INTEGER);
CREATE INDEX ht_gold_room_by_number ON ht_gold_room (room_number);
