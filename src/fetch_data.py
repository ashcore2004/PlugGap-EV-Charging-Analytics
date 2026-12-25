"""Download the City of Boulder public EV charging transaction dataset."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
import argparse,csv,json,time,hashlib
BASE = "https://services.arcgis.com/ePKBjXrBZ2vEEgWd/arcgis/rest/services/Electric_Vehicle_Charging_Station_Data/FeatureServer/0/query"
ROOT=Path(__file__).resolve().parents[1]
FIELDS=["Station_Name","Address","City","State_Province","Zip_Postal_Code","Start_Date___Time","Start_Time_Zone","End_Date___Time","End_Time_Zone","Total_Duration__hh_mm_ss_","Charging_Time__hh_mm_ss_","Energy__kWh_","GHG_Savings__kg_","Gasoline_Savings__gallons_","Port_Type","ObjectID","ObjectId2"]
def request(params):
    for i in range(3):
        try:
            with urlopen(BASE+"?"+urlencode({"f":"json",**params}),timeout=90) as response:
                payload=json.load(response)
            if "error" in payload: raise RuntimeError(payload["error"])
            return payload
        except Exception:
            if i==2: raise
            time.sleep(2**i)
def page(offset, size):
    p=request({"where":"1=1","outFields":",".join(FIELDS),"returnGeometry":"false","orderByFields":"ObjectId2 ASC","resultOffset":offset,"resultRecordCount":size,"resultType":"standard"})
    return [v["attributes"] for v in p["features"]]
def main():
    count=request({"where":"1=1","returnCountOnly":"true"})["count"]
    first=page(0,10000);size=len(first)
    if not size: raise RuntimeError("Empty download")
    print(f"Official count: {count:,}; page size: {size:,}",flush=True)
    if size<min(count,10000):print("Service page size enforced",flush=True)
    records=first[:]
    with ThreadPoolExecutor(max_workers=5) as pool:
        for rows in pool.map(lambda o:page(o,size),range(size,count,size)):
            records.extend(rows);print(f"Downloaded {len(records):,} / {count:,}",flush=True)
    assert len(records)==count and len({r["ObjectId2"] for r in records})==count, "Incomplete or duplicate download"
    path=ROOT/"data/raw/boulder_ev_charging.csv";path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w",newline="",encoding="utf-8") as out:
        writer=csv.DictWriter(out,fieldnames=FIELDS);writer.writeheader();writer.writerows(records)
    manifest={"source":"City of Boulder Open Data","source_url":"https://open-data.bouldercolorado.gov/datasets/95992b3938be4622b07f0b05eba95d4c_0","api":BASE,"rows":count,"fields":len(FIELDS),"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"license":"CC0 (official ArcGIS metadata)","note":"Original API attributes; no geometry or transformations."}
    (ROOT/"data/raw/source_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print("Saved",path)
if __name__=="__main__":main()
