-- A Pareto-style operational shortlist; baseline scenario: 30 min grace,
-- max eligible non-charge time 240 min/session, 50% recovery.
WITH station_rollup AS (
    SELECT s.station_id, st.station_name, st.address,
           COUNT(*) AS sessions,
           SUM(s.connected_seconds)/3600.0 AS connected_hours,
           SUM(s.noncharging_seconds)/3600.0 AS noncharging_hours,
           SUM(CASE WHEN s.positive_charge=1 AND s.noncharging_seconds>1800
                    THEN CASE WHEN s.noncharging_seconds-1800>14400 THEN 14400
                              ELSE s.noncharging_seconds-1800 END ELSE 0 END)/7200.0 AS scenario_hours
    FROM sessions s JOIN stations st ON s.station_id=st.station_id
    GROUP BY s.station_id,st.station_name,st.address
), ranked AS (
    SELECT *, DENSE_RANK() OVER (ORDER BY scenario_hours DESC) AS priority_rank,
              SUM(scenario_hours) OVER (ORDER BY scenario_hours DESC,station_id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cumulative_hours,
              SUM(scenario_hours) OVER () AS network_hours
    FROM station_rollup
)
SELECT station_id,station_name,address,sessions,ROUND(connected_hours,2) AS connected_hours,
       ROUND(noncharging_hours,2) AS noncharging_hours,
       ROUND(100.0*noncharging_hours/NULLIF(connected_hours,0),2) AS noncharging_pct,
       ROUND(scenario_hours,2) AS scenario_hours,priority_rank,
       ROUND(100.0*cumulative_hours/NULLIF(network_hours,0),2) AS cumulative_scenario_pct
FROM ranked ORDER BY priority_rank,station_id;
