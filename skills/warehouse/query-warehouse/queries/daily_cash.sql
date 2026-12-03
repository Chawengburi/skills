-- Cash received per day (THB, VAT included). total_incl_vat is already THB, not satang.
SELECT issue_date, round(sum(total_incl_vat), 2) AS cash_thb, sum(invoice_count) AS invoices
FROM ht_gold_daily_payment
WHERE payment_target = 'Cash'
GROUP BY issue_date
ORDER BY issue_date;
