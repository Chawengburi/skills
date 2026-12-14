-- How fresh is the data, and did the self-checks pass? Run this first and quote it in answers. One row per source.
SELECT 'hotel (HotelTime)' AS source, b.built_at, b.silver_latest_as_of AS newest_source_file, b.oracle_status AS self_checks
FROM ht_gold_build b
UNION ALL
SELECT 'restaurant (FoodStory)', f.built_at,
       'sales to ' || (SELECT max(business_day) FROM fs_gold_bill) || ', stock at ' || coalesce((SELECT max(taken_at) FROM fs_gold_current_stock), '-'),
       CASE WHEN f.oracle_fails = 0 THEN 'pass' ELSE f.oracle_fails || ' of ' || f.oracle_checks || ' failed' END
FROM (SELECT * FROM fs_gold_build ORDER BY build_id DESC LIMIT 1) f;
