-- Money received per day in 4 groups: Cash / Card / Bank transfer / OTA virtual card (THB, VAT included).
-- Rows with no payment_target are corrections / cancelled invoices.
SELECT issue_date,
       CASE WHEN ota_virtual_card = 1 THEN 'OTA virtual card'
            ELSE coalesce(payment_target, '(correction/cancelled)') END AS grp,
       round(sum(total_incl_vat), 2) AS thb
FROM ht_gold_daily_payment
GROUP BY issue_date, grp
ORDER BY issue_date, grp;
