-- Expected values for all violation counters: zero.
SELECT COUNT(*) - COUNT(DISTINCT session_id) AS duplicate_session_ids,
       SUM(CASE WHEN connected_seconds<=0 OR charging_seconds<0 OR charging_seconds>connected_seconds THEN 1 ELSE 0 END) AS invalid_durations,
       SUM(CASE WHEN noncharging_seconds<>connected_seconds-charging_seconds THEN 1 ELSE 0 END) AS duration_reconciliation_failures,
       SUM(CASE WHEN st.station_id IS NULL THEN 1 ELSE 0 END) AS orphan_station_ids,
       SUM(CASE WHEN energy_kwh<0 OR arrival_hour NOT BETWEEN 0 AND 23 OR arrival_weekday NOT BETWEEN 0 AND 6 THEN 1 ELSE 0 END) AS invalid_attributes
FROM sessions s LEFT JOIN stations st ON s.station_id=st.station_id;
