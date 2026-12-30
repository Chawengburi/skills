-- SARA requests with no closing time, overdue first. "Open" and "overdue" are as of the newest SARA file, not this minute.
-- in_newest_file = 0: the request was not in the newest file, so its status is older (see last_seen_at): report these separately.
-- location, title are free text typed by staff (may hold names). Add owner_name only when the question is about people.
WITH newest AS (SELECT max(last_seen_at) AS taken_at FROM sara_gold_request)
SELECT r.request_id, r.department, r.location, r.title, r.status, r.created_at, r.due_at,
       coalesce(r.due_at < substr(replace(n.taken_at, 'T', ' '), 1, 16), 0) AS overdue,
       r.last_seen_at = n.taken_at AS in_newest_file, r.last_seen_at
FROM sara_gold_request r CROSS JOIN newest n
WHERE trim(coalesce(r.closed_on, '')) = ''
ORDER BY in_newest_file DESC, overdue DESC, r.due_at IS NULL, r.due_at, r.created_at;
