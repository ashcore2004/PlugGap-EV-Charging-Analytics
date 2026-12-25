"""Generate a high-resolution static analytics report using Matplotlib."""
from pathlib import Path
import numpy as np,pandas as pd,matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import gridspec
from matplotlib.colors import LinearSegmentedColormap
from analysis import load_sessions,metrics,priority,ROOT,REPORTS

def main():
    d=load_sessions(); m=metrics(d); p=priority(d).head(7).sort_values("scenario_hours")
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#d6e1e2","axes.labelcolor":"#34535e","xtick.color":"#49616b","ytick.color":"#49616b"})
    fig=plt.figure(figsize=(15,10),facecolor="#f2f5f5")
    fig.text(.045,.94,"PLUGGAP",fontsize=31,fontweight="bold",color="#183743")
    fig.text(.046,.907,"EV charging analytics",fontsize=14,color="#4c6973")
    for i,(label,value,sub) in enumerate([
        ("CHARGING SESSIONS",f"{m['sessions']:,}","53 station locations"),
        ("CONNECTED HOURS",f"{m['connected_hours']:,.0f}","Recorded occupied time"),
        ("NON-CHARGING HOURS",f"{m['noncharging_hours']:,.0f}",f"{m['noncharging_pct']:.1f}% of connected time"),
        ("ESTIMATED RECOVERY",f"{m['scenario_hours']:,.0f} h","Scenario, not measured savings")
    ]):
        x=.045+i*.23
        ax=fig.add_axes([x,.775,.215,.112]);ax.set_facecolor("#183743" if i==3 else "#ffffff");ax.set_xticks([]);ax.set_yticks([])
        for spine in ax.spines.values():spine.set_visible(False)
        ax.text(.06,.75,label,fontsize=10,fontweight="bold",color="#b6cdd0" if i==3 else "#526e79",transform=ax.transAxes)
        ax.text(.06,.27,value,fontsize=23,fontweight="bold",color="#ffce7a" if i==3 else "#183743",transform=ax.transAxes)
        ax.text(.06,.08,sub,fontsize=9,color="#b6cdd0" if i==3 else "#667f86",transform=ax.transAxes)
    gs=gridspec.GridSpec(2,2,figure=fig,left=.07,right=.955,top=.71,bottom=.085,wspace=.34,hspace=.46)
    ax=fig.add_subplot(gs[0,0]);ax.set_facecolor("white")
    labels=p.station_name.str.replace("BOULDER / ","",regex=False).str.replace("COMM VITALITY / ","",regex=False)
    vals=p.scenario_hours.to_numpy();ax.barh(labels,vals,color=["#397d80"]*6+["#df9e47"])
    ax.set_xlim(0,max(vals)*1.22);ax.set_xlabel("Potential charger-hours")
    ax.set_title("Where to improve",loc="left",fontweight="bold",color="#183743",pad=10)
    for i,v in enumerate(vals):ax.text(v+15,i,f"{v:,.0f}",va="center",color="#183743",fontsize=9)
    ax.grid(axis="x",color="#e9eeee",linewidth=.7);ax.set_axisbelow(True)
    ax=fig.add_subplot(gs[0,1]);heat=d.groupby(["arrival_weekday","arrival_hour"]).size().unstack(fill_value=0).reindex(index=range(7),columns=range(24),fill_value=0)
    im=ax.imshow(heat,aspect="auto",cmap=LinearSegmentedColormap.from_list("teal",["#e9f1f1","#397d80","#113c46"]))
    ax.set_xticks(range(0,24,2));ax.set_yticks(range(7),["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]);ax.set_xlabel("Local arrival hour")
    ax.set_title("Busiest arrival times",loc="left",fontweight="bold",color="#183743",pad=10)
    fig.colorbar(im,ax=ax,pad=.02,shrink=.85,label="Arrivals")
    ax=fig.add_subplot(gs[1,0]);month=d.groupby("arrival_month").size();x=np.arange(len(month))
    ax.bar(x,month,color="#397d80",width=.83);ax.set_xticks(x[::12],month.index[::12].str[:4]);ax.set_ylabel("Sessions")
    ax.set_title("Monthly charging sessions",loc="left",fontweight="bold",color="#183743",pad=10)
    ax.grid(axis="y",color="#e9eeee",linewidth=.7);ax.set_axisbelow(True)
    ax=fig.add_subplot(gs[1,1]);sc=pd.read_csv(REPORTS/"scenario_sensitivity.csv");colors=["#c58336","#80aaa7","#397d80","#183743"]
    for (g,grp),color in zip(sc.groupby("grace_minutes"),colors):ax.plot(grp.recovery_fraction*100,grp.scenario_hours,marker="o",label=f"{g} min grace",color=color,linewidth=2)
    ax.set_xlabel("Recovery rate (%)");ax.set_ylabel("Potential charger-hours");ax.set_title("Time recovery estimates",loc="left",fontweight="bold",color="#183743",pad=10)
    ax.grid(axis="y",color="#e9eeee",linewidth=.7);ax.legend(frameon=False,fontsize=8,loc="upper left");ax.set_axisbelow(True)
    fig.savefig(REPORTS/"analysis_summary.png",dpi=150,facecolor=fig.get_facecolor(),bbox_inches="tight",pad_inches=.25)
    plt.close(fig)
if __name__=="__main__":main()
