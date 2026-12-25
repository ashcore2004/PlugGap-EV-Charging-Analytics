"""Optional MySQL 8 import; inserts into an empty database schema only."""
from pathlib import Path
import os,getpass,sys,csv
ROOT=Path(__file__).resolve().parents[1]
def main():
    try: import mysql.connector
    except ImportError: sys.exit("Install mysql-connector-python before running this script.")
    con=mysql.connector.connect(host=os.getenv("MYSQL_HOST","localhost"),port=int(os.getenv("MYSQL_PORT","3306")),user=os.getenv("MYSQL_USER","root"),password=os.getenv("MYSQL_PASSWORD") or getpass.getpass("MySQL password: "))
    cur=con.cursor()
    for query in (ROOT/"sql/mysql_schema.sql").read_text().split(";"):
        if query.strip():cur.execute(query)
    for table in ["stations","sessions"]:
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        if cur.fetchone()[0]:sys.exit("Target tables are not empty. Import cancelled to preserve existing data.")
    try:
        for table in ["stations","sessions"]:
            with (ROOT/f"data/processed/{table}.csv").open(newline="",encoding="utf8") as f:
                reader=csv.reader(f);columns=next(reader)
                query=f"INSERT INTO {table} ({','.join(columns)}) VALUES ({','.join(['%s']*len(columns))})"
                batch=[]
                for row in reader:
                    batch.append([v if v!="" else None for v in row])
                    if len(batch)==1000:cur.executemany(query,batch);batch=[]
                if batch:cur.executemany(query,batch)
        con.commit()
    except Exception:
        con.rollback();raise
    for t in ["stations","sessions"]:
        cur.execute(f"SELECT COUNT(*) FROM {t}");print(t,cur.fetchone()[0])
    cur.close();con.close()
if __name__=="__main__":main()
