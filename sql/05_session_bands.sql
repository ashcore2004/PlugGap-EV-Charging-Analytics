-- Source-observed non-charging duration bands (minutes)
WITH bands AS (
 SELECT CASE WHEN noncharging_seconds<300 THEN '00-04 min'
             WHEN noncharging_seconds<1800 THEN '05-29 min'
             WHEN noncharging_seconds<3600 THEN '30-59 min'
             WHEN noncharging_seconds<7200 THEN '60-119 min'
             ELSE '120+ min' END AS duration_band,
        noncharging_seconds
 FROM sessions
)
SELECT duration_band, COUNT(*) AS sessions,
       ROUND(SUM(noncharging_seconds)/3600.0,2) AS noncharging_hours
FROM bands GROUP BY duration_band ORDER BY duration_band;
