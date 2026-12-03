-- Housekeeping status of every room in the latest snapshot, counted by status.
SELECT status, count(*) AS rooms
FROM ht_gold_room_status_snapshot
WHERE taken_at = (SELECT max(taken_at) FROM ht_gold_room_status_snapshot)
GROUP BY status
ORDER BY rooms DESC;
