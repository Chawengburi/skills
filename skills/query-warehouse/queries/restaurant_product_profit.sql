-- Restaurant profit per product: sales minus recipe cost (options included) on the day sold.
-- Leaves out breakfast paid in the room rate. cost_known = 0 means no recipe, so cost is unknown, not 0.
WITH line AS (
  SELECT i.property_id, i.receipt_number, i.line_no, i.product_name, i.qty, i.net_price, b.business_day, c.cost
  FROM fs_gold_bill_item i
  JOIN fs_gold_bill b USING (property_id, receipt_number)
  LEFT JOIN fs_gold_product_cost c ON c.property_id = i.property_id AND c.product_name = i.product_name AND c.business_day = b.business_day
), opt AS (
  SELECT l.receipt_number, l.line_no, sum(o.qty * coalesce(oc.cost, 0)) AS cost
  FROM line l
  JOIN fs_gold_bill_item_option o USING (property_id, receipt_number, line_no)
  LEFT JOIN fs_gold_option_cost oc ON oc.property_id = o.property_id AND oc.product_name = l.product_name AND oc.option_group = o.option_group
                                  AND oc.option_name = o.option_name AND oc.business_day = l.business_day
  GROUP BY 1, 2
)
SELECT l.product_name, p.category, sum(l.qty) AS units, round(sum(l.net_price), 2) AS sales_thb,
       round(sum(l.qty * l.cost + coalesce(opt.cost, 0)), 2) AS cost_thb,
       round(sum(l.net_price) - sum(l.qty * l.cost + coalesce(opt.cost, 0)), 2) AS profit_thb,
       min(l.cost IS NOT NULL) AS cost_known
FROM line l
JOIN fs_gold_product p USING (property_id, product_name)
LEFT JOIN opt USING (receipt_number, line_no)
WHERE p.in_room_rate = 0
GROUP BY l.product_name, p.category
ORDER BY sales_thb DESC;
