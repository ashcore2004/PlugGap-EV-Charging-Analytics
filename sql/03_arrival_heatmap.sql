-- Arrival workload and non-charging time PER ARRIVING SESSION.
-- This does not locate non-charging time within the session or measure queues.
SELECT arrival_weekday, arrival_hour, COUNT(*) AS arrivals,
       ROUND(AVG(noncharging_seconds)/60.0,2) AS avg_noncharging_min,
       ROUND(SUM(noncharging_seconds)/3600.0,2) AS noncharging_hours
FROM sessions
GROUP BY arrival_weekday,arrival_hour
ORDER BY arrival_weekday,arrival_hour;
