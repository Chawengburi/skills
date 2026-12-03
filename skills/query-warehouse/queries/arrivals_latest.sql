-- Arrivals from today (Thai time) on, with check-in state. One row per arrival (room moves excluded).
-- checkin_state: in_house / checked_in / not_yet / unknown (see catalog/arrival.md). Rows with source = 'stay' can be stale.
SELECT a.arrival, a.room_number, a.reservation_number, a.departure, a.nights,
       a.booked_room_type, a.agent, a.checkin_state, a.source, a.source_as_of
FROM ht_gold_arrival a
WHERE a.arrival >= date('now', '+7 hours') AND a.is_room_change = 0
ORDER BY a.arrival, a.room_number;
