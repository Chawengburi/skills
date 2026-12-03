-- Where do registered guests come from? Registered guests per nationality (people, not reservations).
-- Personal data is not selected - only counts.
SELECT coalesce(nationality, '(unknown)') AS nationality, count(*) AS guests
FROM ht_gold_guest
GROUP BY 1
ORDER BY guests DESC;
