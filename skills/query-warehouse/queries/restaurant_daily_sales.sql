-- Restaurant (FoodStory) sales per business day and payment method, in baht. Void bills are already left out.
SELECT business_day, payment_type, count(*) AS bills, round(sum(total), 2) AS total_thb
FROM fs_gold_bill
GROUP BY business_day, payment_type
ORDER BY business_day DESC, total_thb DESC;
