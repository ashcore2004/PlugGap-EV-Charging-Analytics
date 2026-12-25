"""Clean original records, document exclusions and build the portable SQL database."""
from pathlib import Path
import sqlite3,json
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/"data/raw/boulder_ev_charging.csv"
OUT=ROOT/"data/processed"
REPORTS=ROOT/"reports"
DB=OUT/"pluggap.sqlite"
STATION_FIELDS=["station_name","address","city","port_type"]

def clean(raw):
    """Conservative analysis: match all non-ID fields, keeping earliest API row."""
    d=raw.sort_values("ObjectId2",key=lambda x:pd.to_numeric(x)).copy()
    d["repeat"]=d.duplicated(subset=[c for c in raw.columns if c not in ("ObjectID","ObjectId2")],keep="first")
    d["start_local"]=pd.to_datetime(d["Start_Date___Time"],format="mixed",errors="coerce")
    d["end_local"]=pd.to_datetime(d["End_Date___Time"],format="mixed",errors="coerce")
    d["connected_seconds"]=pd.to_timedelta(d["Total_Duration__hh_mm_ss_"],errors="coerce").dt.total_seconds()
    d["charging_seconds"]=pd.to_timedelta(d["Charging_Time__hh_mm_ss_"],errors="coerce").dt.total_seconds()
    d["energy_kwh"]=pd.to_numeric(d["Energy__kWh_"],errors="coerce")
    d["invalid_core"]=d["start_local"].isna()|d["connected_seconds"].isna()|d["charging_seconds"].isna()|d["energy_kwh"].isna()|d["Station_Name"].isna()|d["Address"].isna()|d["City"].isna()|d["Port_Type"].isna()|(d["connected_seconds"]<=0)|(d["charging_seconds"]<0)|(d["charging_seconds"]>d["connected_seconds"])|(d["energy_kwh"]<0)
    d["extreme_duration"]=d["connected_seconds"]>48*3600
    d["reason"]=np.select([d["repeat"],d["invalid_core"],d["extreme_duration"]],["exact_attribute_repeat","invalid_core_field","over_48h_operational_scope"],default="included")
    d["noncharging_seconds"]=d["connected_seconds"]-d["charging_seconds"]
    d["positive_charge"]=((d["charging_seconds"]>0)&(d["energy_kwh"]>0)).astype(int)
    clock_elapsed=(d["end_local"]-d["start_local"]).dt.total_seconds()
    d["timestamp_review"]=(d["end_local"].isna()|((clock_elapsed-d["connected_seconds"]).abs()>300)).astype(int)
    return d

def scenario_seconds(d, grace_min=30, recovery=.5, cap_min=240):
    if not 0<=recovery<=1 or grace_min<0 or cap_min<0: raise ValueError("Invalid scenario controls")
    return np.where(d["positive_charge"].to_numpy()==1,np.minimum(np.maximum(d["noncharging_seconds"].to_numpy()-grace_min*60,0),cap_min*60)*recovery,0)

def main():
    OUT.mkdir(parents=True,exist_ok=True);REPORTS.mkdir(exist_ok=True)
    raw=pd.read_csv(RAW,dtype=str,keep_default_na=True)
    assert raw["ObjectId2"].is_unique
    d=clean(raw)
    a=d[d["reason"]=="included"].copy()
    raw_valid=d[~d["invalid_core"]&~d["extreme_duration"]].copy()
    a=a.rename(columns={"Station_Name":"station_name","Address":"address","City":"city","Port_Type":"port_type"})
    stations=a[STATION_FIELDS].drop_duplicates().sort_values(STATION_FIELDS).reset_index(drop=True)
    stations.insert(0,"station_id",np.arange(1,len(stations)+1))
    a=a.merge(stations,on=STATION_FIELDS,how="left",validate="many_to_one")
    a["session_id"]=pd.to_numeric(a["ObjectId2"]).astype(int)
    a["arrival_year"]=a["start_local"].dt.year
    a["arrival_month"]=a["start_local"].dt.strftime("%Y-%m")
    a["arrival_weekday"]=a["start_local"].dt.dayofweek
    a["arrival_hour"]=a["start_local"].dt.hour
    for c in ["connected_seconds","charging_seconds","noncharging_seconds"]: a[c]=a[c].astype(int)
    for c in ["start_local","end_local"]:a[c]=a[c].dt.strftime("%Y-%m-%d %H:%M:%S")
    columns=["session_id","station_id","start_local","end_local","arrival_year","arrival_month","arrival_weekday","arrival_hour","connected_seconds","charging_seconds","noncharging_seconds","energy_kwh","positive_charge","timestamp_review"]
    a=a[columns].sort_values("session_id")
    stations.to_csv(OUT/"stations.csv",index=False)
    a.to_csv(OUT/"sessions.csv",index=False)
    d.loc[d.reason!="included",["ObjectId2","ObjectID","reason"]].to_csv(OUT/"excluded_records.csv",index=False)
    quality={"source_records":len(raw),"source_fields":len(raw.columns),"distinct_original_objectid":int(raw.ObjectID.nunique()),
             "exact_attribute_repeat":int((d.reason=="exact_attribute_repeat").sum()),"invalid_core_field":int((d.reason=="invalid_core_field").sum()),
             "over_48h_operational_scope":int((d.reason=="over_48h_operational_scope").sum()),"included_records":len(a),"station_labels":len(stations),
             "included_timestamp_review":int(a.timestamp_review.sum()),"nonpositive_charge_sessions":int((a.positive_charge==0).sum()),
             "first_session":str(a.start_local.min()),"last_session":str(a.start_local.max()),
             "raw_with_repeats_scope_records":len(raw_valid),"raw_with_repeats_scope_noncharging_hours":float(raw_valid.noncharging_seconds.sum()/3600),
             "raw_with_repeats_scenario_hours":float(scenario_seconds(raw_valid).sum()/3600),
             "deduplicated_noncharging_hours":float(a.noncharging_seconds.sum()/3600),"deduplicated_scenario_hours":float(scenario_seconds(a).sum()/3600)}
    assert sum(quality[k] for k in ["exact_attribute_repeat","invalid_core_field","over_48h_operational_scope","included_records"])==len(raw)
    (REPORTS/"data_quality.json").write_text(json.dumps(quality,indent=2)+"\n")
    if DB.exists():DB.unlink()
    with sqlite3.connect(DB) as conn:
        conn.executescript((ROOT/"sql/sqlite_schema.sql").read_text())
        stations.to_sql("stations",conn,if_exists="append",index=False)
        a.to_sql("sessions",conn,if_exists="append",index=False)
        for path in sorted((ROOT/"sql").glob("0*.sql")):
            result=pd.read_sql_query(path.read_text(),conn)
            result.to_csv(REPORTS/(path.stem+".csv"),index=False)
        checks=pd.read_csv(REPORTS/"06_data_checks.csv")
        assert (checks.iloc[0]==0).all(),checks
        assert conn.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
    print(json.dumps(quality,indent=2))
if __name__=="__main__":main()
