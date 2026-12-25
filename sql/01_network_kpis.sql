-- Network-level totals and duration-weighted non-charging share
SELECT COUNT(*) AS sessions,
       COUNT(DISTINCT station_id) AS stations,
       ROUND(SUM(connected_seconds)/3600.0,2) AS connected_hours,
       ROUND(SUM(charging_seconds)/3600.0,2) AS charging_hours,
       ROUND(SUM(noncharging_seconds)/3600.0,2) AS noncharging_hours,
       ROUND(100.0*SUM(noncharging_seconds)/NULLIF(SUM(connected_seconds),0),2) AS noncharging_pct,
       ROUND(SUM(energy_kwh),2) AS energy_kwh,
       SUM(CASE WHEN positive_charge=0 THEN 1 ELSE 0 END) AS nonpositive_charge_sessions
FROM sessions;
