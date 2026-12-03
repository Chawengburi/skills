-- Reservations by status and source (resolved to names via the lookup table).
SELECT r.status_code, coalesce(l.name, r.source_code, '(none)') AS source, count(*) AS reservations
FROM ht_gold_reservation r
LEFT JOIN ht_gold_lookup l ON l.property_id = r.property_id AND l.kind = 'reservation_source' AND l.code = r.source_code
GROUP BY 1, 2
ORDER BY reservations DESC;
