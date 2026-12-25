-- Annual descriptive trends; 2023 covers January-November only.
SELECT arrival_year,COUNT(*) AS sessions,
 COUNT(DISTINCT station_id) AS station_labels,
 ROUND(SUM(connected_seconds)/3600.0,2) AS connected_hours,
 ROUND(SUM(noncharging_seconds)/3600.0,2) AS noncharging_hours,
 ROUND(100.0*SUM(noncharging_seconds)/NULLIF(SUM(connected_seconds),0),2) AS noncharging_pct,
 ROUND(SUM(energy_kwh),2) AS energy_kwh
FROM sessions GROUP BY arrival_year ORDER BY arrival_year;
