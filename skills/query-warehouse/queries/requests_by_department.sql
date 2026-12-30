-- SARA requests per month created and department: how many, how many closed, and the average hours from created to closed.
-- avg_hours_to_close is computed from the two times; it is not SARA's own Resolution Time (resolution_time, text).
SELECT substr(created_at, 1, 7) AS month, department, count(*) AS requests,
       sum(trim(coalesce(closed_on, '')) <> '') AS closed,
       sum(trim(coalesce(closed_on, '')) = '') AS not_closed,
       round(avg((julianday(closed_at) - julianday(created_at)) * 24), 1) AS avg_hours_to_close
FROM sara_gold_request
GROUP BY 1, 2
ORDER BY month DESC, requests DESC;
