-- Trends reflect changes in recorded sessions and station coverage.
WITH monthly AS (
 SELECT arrival_month, COUNT(*) AS sessions, COUNT(DISTINCT station_id) AS active_station_labels,
        SUM(connected_seconds)/3600.0 AS connected_hours,
        SUM(noncharging_seconds)/3600.0 AS noncharging_hours,
        SUM(energy_kwh) AS energy_kwh
 FROM sessions GROUP BY arrival_month
), changes AS (
 SELECT *, LAG(sessions) OVER (ORDER BY arrival_month) AS previous_month_sessions
 FROM monthly
)
SELECT arrival_month,sessions,active_station_labels,
       ROUND(connected_hours,2) AS connected_hours,ROUND(noncharging_hours,2) AS noncharging_hours,
       ROUND(100.0*noncharging_hours/NULLIF(connected_hours,0),2) AS noncharging_pct,
       ROUND(energy_kwh,2) AS energy_kwh,previous_month_sessions,
       ROUND(100.0*(sessions-previous_month_sessions)/NULLIF(previous_month_sessions,0),2) AS change_pct
FROM changes ORDER BY arrival_month;
