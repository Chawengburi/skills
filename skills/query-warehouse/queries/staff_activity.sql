-- What each staff member did per day, last 7 days (Thai time). For one person add: AND a.user_name = '...'
-- The user_name list is the single place that says who is NOT staff: Mo = report exporter, STAAH-ChawengBuri = channel manager,
-- Claude = AI agent, Vento = interface; NULL = HotelTime's own job. Use it only for staff reports: a reservation's timeline needs every user.
SELECT substr(a.event_at, 1, 10) AS day, a.user_name, a.operation, count(*) AS events,
       count(DISTINCT a.reservation_number) AS reservations, count(DISTINCT a.room_number) AS rooms,
       substr(min(a.event_at), 12, 5) AS first_at, substr(max(a.event_at), 12, 5) AS last_at
FROM ht_gold_audit_trail a
WHERE a.event_at >= date('now', '+7 hours', '-6 days')
  AND a.user_name NOT IN ('Mo', 'STAAH-ChawengBuri', 'Claude', 'Vento')
GROUP BY day, a.user_name, a.operation
ORDER BY day DESC, a.user_name, events DESC;
