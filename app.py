"""PlugGap interactive decision-support dashboard."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import streamlit as st
import altair as alt
sys.path.insert(0,str(Path(__file__).resolve().parent/"src"))
from analysis import load_sessions,metrics,priority,GRACE_OPTIONS,CAP_MINUTES
from build_database import ROOT

st.set_page_config(page_title="PlugGap — EV charging analytics",page_icon="⚡",layout="wide")
st.markdown("""
<style>
.block-container {padding-top:2rem;max-width:1500px;}
div[data-testid="stMetric"] {background:#f1f5f5;border:1px solid #dbe6e6;border-radius:10px;padding:14px;}
div[data-testid="stMetricLabel"] {color:#31545b;}
[data-testid="stSidebar"] {background:#edf3f2;}
</style>
""",unsafe_allow_html=True)
@st.cache_data
def data(): return load_sessions()
all_data=data()
st.title("PlugGap — EV charging capacity")
with st.sidebar:
    st.header("Filters")
    years=sorted(all_data.arrival_year.unique().tolist())
    year=st.selectbox("Year",["All years"]+years)
    choices=all_data[["station_id","station_name","address"]].drop_duplicates().sort_values("station_name")
    lookup={row.station_id:f"{row.station_name} · {row.address}" for row in choices.itertuples()}
    station=st.selectbox("Station",[0]+list(lookup),format_func=lambda x:"All stations" if x==0 else lookup[x])
    st.header("Time recovery calculator")
    grace=st.selectbox("Time allowance (minutes)",GRACE_OPTIONS,index=2)
    percent=st.slider("Recovery rate (%)",0,100,50,5)
    st.caption("Estimated recovery, not measured savings.")
d=all_data
if year!="All years":d=d[d.arrival_year==year]
if station:d=d[d.station_id==station]
m=metrics(d,grace,percent/100)
for col,(name,value,sub) in zip(st.columns(4),[
    ("Sessions",f"{m['sessions']:,}",f"{m['station_labels']} station locations"),
    ("Connected hours",f"{m['connected_hours']:,.0f}",None),
    ("Non-charging hours",f"{m['noncharging_hours']:,.0f}",f"{m['noncharging_pct']:.1f}% of connected time"),
    ("Estimated hours recoverable",f"{m['scenario_hours']:,.0f} h",None),
]):
    col.metric(name,value,help=sub)
if d.empty:
    st.info("No sessions match this selection.")
    st.stop()
p=priority(d,grace,percent/100)
p["label"]=p.station_name.str.replace("BOULDER / ","",regex=False).str.replace("COMM VITALITY / ","",regex=False)+" · "+p.address
left,right=st.columns([1.2,1])
with left:
    st.subheader("Where to improve")
    chart=alt.Chart(p.head(10)).mark_bar(color="#397d80").encode(
        x=alt.X("scenario_hours:Q",title="Potential charger-hours"),
        y=alt.Y("label:N",sort="-x",title=None),
        tooltip=[alt.Tooltip("station_name:N"),alt.Tooltip("address:N"),alt.Tooltip("scenario_hours:Q",format=",.1f")]).properties(height=350)
    st.altair_chart(chart,use_container_width=True)
with right:
    st.subheader("Busiest arrival times")
    counts=d.groupby(["arrival_weekday","arrival_hour"]).size().reset_index(name="arrivals")
    complete=pd.MultiIndex.from_product([range(7),range(24)],names=["arrival_weekday","arrival_hour"]).to_frame(index=False)
    counts=complete.merge(counts,how="left").fillna({"arrivals":0})
    counts["day"]=counts.arrival_weekday.map(dict(enumerate(["Mon","Tue","Wed","Thu","Fri","Sat","Sun"])))
    heat=alt.Chart(counts).mark_rect().encode(
        x=alt.X("arrival_hour:O",title="Local hour"),
        y=alt.Y("day:N",sort=["Mon","Tue","Wed","Thu","Fri","Sat","Sun"],title=None),
        color=alt.Color("arrivals:Q",scale=alt.Scale(scheme="teals"),title="Arrivals"),
        tooltip=["day","arrival_hour","arrivals"]).properties(height=270)
    st.altair_chart(heat,use_container_width=True)
st.subheader("Monthly charging sessions")
month=d.groupby("arrival_month").size().reset_index(name="sessions")
st.altair_chart(alt.Chart(month).mark_bar(color="#397d80").encode(
    x=alt.X("arrival_month:T",title="Arrival month"),y=alt.Y("sessions:Q",title="Sessions"),
    tooltip=["arrival_month","sessions"]).properties(height=220),use_container_width=True)
st.subheader("Station breakdown")
display=p[["station_name","address","sessions","noncharging_pct","scenario_hours"]].copy()
st.dataframe(display.round({"noncharging_pct":1,"scenario_hours":1}),hide_index=True,use_container_width=True)
st.download_button("Export CSV",display.to_csv(index=False),"pluggap_shortlist.csv","text/csv")
