-- How fresh is the data, and did the build's self-checks pass? Run this first and quote it in answers.
SELECT b.built_at, b.silver_latest_as_of AS newest_source_file, b.oracle_status AS self_checks
FROM ht_gold_build b;
