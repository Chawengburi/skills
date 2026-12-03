-- Guests currently in the hotel: one row per person in the latest in-house report.
-- taken_at is the same on every row; quote it as the freshness of the list (run freshness.sql too).
-- arrival / departure / nights all come from the in-house report itself, so they agree with each other and are as fresh as taken_at.
-- Do NOT take them from ht_gold_stay here: that table keeps the dates of the last reservation report that was exported and can be days behind (extended stays).
-- Contains guest names (PII).
SELECT taken_at, room_number, reservation_number, guest_name, reservation_owner,
       arrival, departure, CAST(julianday(departure) - julianday(arrival) AS INTEGER) AS nights,
       number_of_guests, agent, client_type, age_group, guest_key
FROM ht_gold_in_house_guest
ORDER BY room_number, guest_name;
