-- Staff activity report per user, last 7 days (Thai time). Set the period, one user and shift hours in "p". Run with --limit 1000.
-- "data" holds login IPs and staff free text. Keep that column name: --mask-pii hides columns by name.
-- Write one report per user_name, in this order:
--   Headline   two sentences: what the person mainly did, and anything unusual.
--   1 edits    one table row per edit. HotelTime logs THAT a reservation or account item was edited, not what: price / rate code before, after
--              and % change do not exist in Gold. Never fill them in or call an edit a price change; link the owner to "url" to check.
--   2 created  number, dates, room type, rate code, source / agent. Payment method and note are not in Gold.
--   3 money    cancellations, voids, fees, early check-outs, account items: list each. Item amounts are not in Gold (fees are in data).
--   4 routine  counts only, plus one line on the pattern.
--   5 logins   times per day and IP.   6 other = operation this query does not know yet: list it.
--   Flags      every row with a flag. Then say what could not be checked: price reductions, wrong values, edits without a note.
-- room_types, stay, rate_code, agent and rate_now_thb are the reservation as it is NOW, not at the time of the event.
WITH p AS (
  SELECT date('now', '+7 hours', '-6 days') AS from_day, date('now', '+7 hours') AS to_day,
         NULL AS only_user,                              -- e.g. 'KhanomFO'; NULL = all staff
         '06:00' AS shift_from, '23:00' AS shift_to      -- assumption: adjust to the real shifts
), staff AS (
  -- the single list of who is NOT staff: Mo = report exporter, STAAH-ChawengBuri = channel manager, Claude = AI agent, Vento = interface;
  -- NULL = HotelTime's own job. Only for staff reports: a reservation's timeline needs every user.
  SELECT * FROM ht_gold_audit_trail WHERE user_name NOT IN ('Mo', 'STAAH-ChawengBuri', 'Claude', 'Vento')
), usual_ip AS (   -- each user's most used login IP over the whole history
  SELECT user_name, data AS ip FROM (
    SELECT user_name, data, row_number() OVER (PARTITION BY user_name ORDER BY count(*) DESC, data) AS rn
    FROM staff WHERE operation = 'Login successful' GROUP BY user_name, data) WHERE rn = 1
), stays AS (      -- one row per reservation, so events do not repeat
  SELECT property_id, reservation_number, group_concat(DISTINCT booked_room_type_code) AS room_types, min(arrival) AS arrival,
         max(departure) AS departure, group_concat(DISTINCT price_list_code) AS rate_code,
         min(average_room_rate_satang) AS min_rate, max(average_room_rate_satang) AS max_rate
  FROM ht_gold_stay GROUP BY property_id, reservation_number
), e AS (
  SELECT s.*, substr(s.event_at, 1, 10) AS day, substr(s.event_at, 12, 5) AS hhmm,
         CASE WHEN operation IN ('Reservation edit', 'Reservation account item edit') THEN '1 edits'
              WHEN operation = 'Reservation create' THEN '2 created'
              WHEN operation IN ('Reservation cancelled', 'Cancellation fee charged', 'Cancellation fee waived', 'Early check-out',
                                 'Reservation account item add', 'Reservation account item void') THEN '3 money'
              WHEN operation IN ('Reservation header edit', 'Reservation room add', 'Reservation room move', 'Room assignment', 'Room swap',
                                 'Room state change', 'Room status change') THEN '4 routine'
              WHEN operation LIKE 'Login%' THEN '5 logins' ELSE '6 other' END AS section,
         lag(event_at) OVER (PARTITION BY user_name, operation, reservation_number, related_id ORDER BY event_at, tie_no) AS prev_at
  FROM staff s, p
  WHERE s.event_at >= p.from_day AND s.event_at < date(p.to_day, '+1 day') AND (p.only_user IS NULL OR s.user_name = p.only_user)
), x AS (
  SELECT e.*, t.room_types, t.arrival, t.departure, t.rate_code, t.min_rate, t.max_rate, r.source_code, r.agent_code, r.cancellation_reason, u.ip,
         -- check-outs and housekeeping on the last day are normal work, so only a later day counts as past
         section IN ('1 edits', '3 money', '4 routine') AND e.day > t.departure AS past_stay,
         section IN ('1 edits', '3 money') AND operation <> 'Early check-out' AND EXISTS (
           SELECT 1 FROM ht_gold_audit_trail c WHERE c.property_id = e.property_id AND c.reservation_number = e.reservation_number AND c.event_at < e.event_at
             AND (c.operation = 'Early check-out' OR (c.operation = 'Room status change' AND c.data LIKE '%Check-out%'))) AS checked_out,
         section = '5 logins' AND (e.hhmm < p.shift_from OR e.hhmm >= p.shift_to) AS off_shift
  FROM e CROSS JOIN p
  LEFT JOIN stays t USING (property_id, reservation_number)
  LEFT JOIN ht_gold_reservation r USING (property_id, reservation_number)
  LEFT JOIN usual_ip u ON u.user_name = e.user_name
)
SELECT user_name, section, operation, min(event_at) AS first_at, max(event_at) AS last_at, count(*) AS events,
       CASE WHEN section = '4 routine' THEN count(DISTINCT reservation_number) || ' reservations' ELSE reservation_number END AS reservation,
       CASE WHEN section IN ('1 edits', '2 created', '3 money') THEN room_types END AS room_types,
       CASE WHEN section IN ('1 edits', '2 created', '3 money') THEN arrival || ' to ' || departure END AS stay,
       CASE WHEN section IN ('1 edits', '2 created', '3 money') THEN rate_code END AS rate_code,
       CASE WHEN section IN ('1 edits', '2 created', '3 money') THEN coalesce(source_code, '?') || ' / ' || coalesce(agent_code, '?') END AS source_agent,
       CASE WHEN section IN ('1 edits', '2 created', '3 money') THEN
         CASE WHEN min_rate = max_rate THEN '' || round(min_rate / 100.0, 2) ELSE round(min_rate / 100.0, 2) || ' - ' || round(max_rate / 100.0, 2) END END AS rate_now_thb,
       CASE section WHEN '5 logins' THEN x.data || ' at ' || group_concat(hhmm, ' ')
                    WHEN '4 routine' THEN NULL
                    ELSE nullif(concat_ws(' | ', description, x.data, CASE WHEN operation = 'Reservation cancelled' THEN cancellation_reason END), '') END AS data,
       nullif(concat_ws('; ',
         CASE WHEN section = '5 logins' AND x.data IS NOT ip THEN 'not the usual IP' END,
         CASE WHEN operation = 'Login failed' THEN 'failed login' END,
         CASE WHEN sum(off_shift) > 0 THEN sum(off_shift) || ' outside shift hours' END,
         CASE WHEN sum(past_stay) > 0 THEN sum(past_stay) || ' after the stay ended' END,
         CASE WHEN checked_out THEN 'after a check-out (any room of the reservation)' END,
         CASE WHEN section IN ('1 edits', '2 created') AND min_rate = 0 THEN 'rate is 0 now' END,
         CASE WHEN section = '3 money' AND (description LIKE '%compl%' OR x.data LIKE '%compl%') THEN 'complimentary' END,
         CASE WHEN operation = 'Reservation account item void' THEN 'item voided' END,
         CASE WHEN section = '1 edits' AND julianday(event_at) - julianday(prev_at) <= 10 / 1440.0 THEN 'same thing edited again within 10 min' END,
         CASE WHEN operation IN ('Reservation account item add', 'Reservation account item void', 'Cancellation fee waived')
                   AND description IS NULL AND x.data IS NULL THEN 'no note' END,
         CASE WHEN operation = 'Reservation cancelled' AND cancellation_reason IS NULL THEN 'no reason' END), '') AS flag,
       CASE WHEN section IN ('1 edits', '2 created', '3 money', '6 other') THEN coalesce(object_url, related_url) END AS url
FROM x
GROUP BY user_name, section, operation,
         CASE section WHEN '4 routine' THEN '' WHEN '5 logins' THEN day || coalesce(x.data, '') ELSE event_at || '#' || tie_no END
ORDER BY user_name, section, first_at, operation;
