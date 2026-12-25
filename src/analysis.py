"""NumPy capacity scenarios, SQL-backed metrics and reproducible report assets."""
from pathlib import Path
import json,sqlite3
import numpy as np
import pandas as pd
from build_database import ROOT, DB, REPORTS, scenario_seconds

GRACE_OPTIONS=[0,15,30,60]
CAP_MINUTES=240

def load_sessions():
    with sqlite3.connect(DB) as db:
        return pd.read_sql_query("SELECT s.*,st.station_name,st.address,st.port_type FROM sessions s INNER JOIN stations st ON s.station_id=st.station_id",db)

def metrics(d,grace=30,recovery=.5):
    connected=float(d.connected_seconds.sum()/3600)
    noncharging=float(d.noncharging_seconds.sum()/3600)
    return dict(sessions=len(d),station_labels=int(d.station_id.nunique()),connected_hours=connected,
                charging_hours=float(d.charging_seconds.sum()/3600),noncharging_hours=noncharging,
                noncharging_pct=100*noncharging/connected if connected else 0,
                energy_kwh=float(d.energy_kwh.sum()),scenario_hours=float(scenario_seconds(d,grace,recovery,CAP_MINUTES).sum()/3600),
                zero_charge_records=int((d.positive_charge==0).sum()))

def priority(d,grace=30,recovery=.5):
    frame=d.assign(scenario_hours=scenario_seconds(d,grace,recovery,CAP_MINUTES)/3600)
    x=frame.groupby(["station_id","station_name","address"],as_index=False).agg(
        sessions=("session_id","size"),connected_seconds=("connected_seconds","sum"),
        noncharging_seconds=("noncharging_seconds","sum"),scenario_hours=("scenario_hours","sum"))
    x["noncharging_pct"]=100*x.noncharging_seconds/x.connected_seconds
    return x.sort_values(["scenario_hours","station_id"],ascending=[False,True])

def export_dashboard(d):
    # Preaggregate exact scenario candidates for four grace settings, not rounded bins.
    for grace in GRACE_OPTIONS:
        d[f"eligible_{grace}"]=scenario_seconds(d,grace,1,CAP_MINUTES)
    aggregate=d.groupby(["station_id","arrival_year"],as_index=False).agg(
        sessions=("session_id","size"),connected=("connected_seconds","sum"),
        charging=("charging_seconds","sum"),noncharging=("noncharging_seconds","sum"),
        energy=("energy_kwh","sum"),positive=("positive_charge","sum"),
        **{f"g{g}":(f"eligible_{g}","sum") for g in GRACE_OPTIONS})
    heat=d.groupby(["station_id","arrival_year","arrival_weekday","arrival_hour"],as_index=False).agg(arrivals=("session_id","size"),noncharging=("noncharging_seconds","sum"))
    months=d.groupby(["station_id","arrival_month"],as_index=False).agg(sessions=("session_id","size"),connected=("connected_seconds","sum"),noncharging=("noncharging_seconds","sum"))
    stations=d[["station_id","station_name","address"]].drop_duplicates().sort_values("station_id")
    p={"group_fields":aggregate.columns.tolist(),"groups":aggregate.round(3).values.tolist(),
       "heat_fields":heat.columns.tolist(),"heat":heat.values.tolist(),"month_fields":months.columns.tolist(),"months":months.values.tolist(),
       "stations":stations.to_dict("records"),"years":sorted(d.arrival_year.unique().tolist()),"quality":json.loads((REPORTS/"data_quality.json").read_text())}
    return p

def main():
    d=load_sessions()
    baseline=metrics(d)
    (REPORTS/"baseline_metrics.json").write_text(json.dumps(baseline,indent=2)+"\n")
    rows=[]
    for g in GRACE_OPTIONS:
        for rate in [.25,.5,.75,1.]:
            rows.append({"grace_minutes":g,"recovery_fraction":rate,"cap_minutes":CAP_MINUTES,
                         "scenario_hours":scenario_seconds(d,g,rate,CAP_MINUTES).sum()/3600})
    pd.DataFrame(rows).to_csv(REPORTS/"scenario_sensitivity.csv",index=False,float_format="%.3f")
    quant=d.groupby(["station_id","station_name","address"]).noncharging_seconds.quantile([.5,.9,.95]).unstack().reset_index()
    quant=quant.rename(columns={.5:"median_seconds",.9:"p90_seconds",.95:"p95_seconds"})
    quant.to_csv(REPORTS/"station_duration_percentiles.csv",index=False)
    p=export_dashboard(d.copy())
    # Keep JSON embedded in a standalone file so the dashboard works without a server.
    content=(ROOT/"src/dashboard_template.html").read_text()
    (ROOT/"dashboard.html").write_text(content.replace("/*__DATA_PAYLOAD__*/",json.dumps(p,separators=(",",":")).replace("</","<\\/")),encoding="utf-8")
    # SQL/Python checks: independent query paths must reconcile to saved metrics.
    sql=pd.read_csv(REPORTS/"01_network_kpis.csv").iloc[0]
    assert int(sql.sessions)==baseline["sessions"]
    assert abs(float(sql.noncharging_hours)-baseline["noncharging_hours"])<.006
    prio=pd.read_csv(REPORTS/"02_station_priority.csv")
    assert abs(prio.scenario_hours.sum()-baseline["scenario_hours"])<.3
    assert scenario_seconds(d,30,0).sum()==0
    assert scenario_seconds(d,60,.5).sum()<=scenario_seconds(d,30,.5).sum()
    assert (scenario_seconds(d,30,1)<=d.noncharging_seconds.to_numpy()).all()
    assert len(d)==int(p["quality"]["included_records"])
    print(json.dumps(baseline,indent=2))
if __name__=="__main__":main()
