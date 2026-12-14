-- Restaurant bills per hotel room (room number written on the bill), with how many were charged to the room.
-- A bill shared by several rooms counts in full for each of its rooms: do not add the rows up.
SELECT br.room_no, count(*) AS bills, sum(b.payment_type = 'Room charges') AS charged_to_room, round(sum(b.total), 2) AS total_thb,
       min(b.business_day) AS first_day, max(b.business_day) AS last_day
FROM fs_gold_bill_room br
JOIN fs_gold_bill b USING (property_id, receipt_number)
GROUP BY br.room_no
ORDER BY total_thb DESC;
