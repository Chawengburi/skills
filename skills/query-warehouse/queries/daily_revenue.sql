-- Revenue per day and revenue centre, THB excluding VAT, most recent 14 days that have data.
-- Money columns are satang (1/100 THB).
SELECT d.data_date, c.code, c.name AS revenue_centre,
       sum(d.total_excl_vat_satang) / 100.0 AS revenue_excl_vat_thb, sum(d.vat_satang) / 100.0 AS vat_thb
FROM ht_gold_daily_revenue d
JOIN ht_gold_revenue_centre c ON c.property_id = d.property_id AND c.revenue_centre_id = d.revenue_centre_id
WHERE d.data_date IN (SELECT DISTINCT data_date FROM ht_gold_daily_revenue ORDER BY data_date DESC LIMIT 14)
GROUP BY d.data_date, c.code, c.name
ORDER BY d.data_date DESC, c.code;
