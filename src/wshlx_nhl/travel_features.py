"""Lagged arena-to-arena schedule proxies, not actual team itineraries.
A leg is assigned to its destination game's scheduled start. Windows include
the incoming leg and prior legs ending within the stated elapsed hours.
No outcomes used. Season boundaries and incomplete windows are flagged.
"""
import numpy as np
import pandas as pd

WINDOWS=(3,7,14)
KEYS=["season","team","game_id"]
def build(rows):
    d=rows.copy()
    d["start_utc"]=pd.to_datetime(d.start_utc,utc=True,errors="raise")
    d["prior_start_utc"]=pd.to_datetime(d.prior_start_utc,utc=True,errors="raise")
    if d[KEYS].duplicated().any() or d.start_utc.isna().any():raise ValueError("Invalid team schedule identity")
    d=d.sort_values(["season","team","start_utc","game_id"]).reset_index(drop=True)
    output=[]
    for (_,team),x in d.groupby(["season","team"],sort=False):
        x=x.copy().reset_index(drop=True)
        ts=x.start_utc.to_numpy(dtype="datetime64[ns]").astype("int64")
        if (np.diff(ts)<=0).any():raise ValueError("Non-increasing team schedule")
        expected=x.game_id.shift()
        if not (expected.eq(x.prior_game_id)|(expected.isna()&x.prior_game_id.isna())).all():raise ValueError("Broken lag identity")
        if not x.start_utc.shift().equals(x.prior_start_utc):raise ValueError("Broken lag timestamp")
        km=x.distance_proxy_km.to_numpy(float);tz=x.timezone_delta_hours.to_numpy(float)
        if (km[np.isfinite(km)]<0).any() or np.isfinite(km[0]) or np.isfinite(tz[0]):raise ValueError("Invalid transition")
        valid=np.isfinite(km)&np.isfinite(tz)
        x["incoming_leg_known"]=valid
        x["incoming_distance_km"]=np.where(valid,km,np.nan)
        x["incoming_eastward_hours"]=np.where(valid,np.maximum(tz,0),np.nan)
        x["incoming_westward_hours"]=np.where(valid,np.maximum(-tz,0),np.nan)
        x["calendar_back_to_back"]=pd.to_datetime(x.date).diff().dt.days.eq(1).where(expected.notna()).astype("boolean")
        x["back_to_back_travel_km"]=x.incoming_distance_km.where(x.calendar_back_to_back.eq(True))
        # An incoming leg is known by the target game's start, not a measured flight.
        for n in WINDOWS:
            cutoff=ts-n*86400*10**9
            left=np.searchsorted(ts,cutoff,side="left")
            # Require within-season history at/before the window boundary;
            # any missing leg within the window invalidates the estimate.
            covered=ts[0]<=cutoff
            miss=np.r_[0,np.cumsum(~valid)]
            known=covered&((miss[np.arange(len(x))+1]-miss[left])==0)
            x[f"window_{n}d_complete"]=known
            for name,values in [("distance_km",km),("eastward_hours",np.maximum(tz,0)),("westward_hours",np.maximum(-tz,0)),("absolute_timezone_hours",np.abs(tz))]:
                sums=np.r_[0,np.cumsum(np.where(valid,values,0.))]
                x[f"{name}_{n}d"]=np.where(known,sums[np.arange(len(x))+1]-sums[left],np.nan)
            x[f"games_{n}d"]=np.where(covered,np.arange(len(x))-left,np.nan) # prior games, excludes target
        output.append(x)
    return pd.concat(output,ignore_index=True)

def summarize(d):
    reports=[]
    for season,x in [("all",d),*list(d.groupby("season"))]:
        r={"season":season,"team_games":len(x),"incoming_known":int(x.incoming_leg_known.sum()),"mean_incoming_km":float(x.incoming_distance_km.mean()),"eastward_legs":int(x.incoming_eastward_hours.gt(0).sum()),"westward_legs":int(x.incoming_westward_hours.gt(0).sum()),"calendar_b2b":int(x.calendar_back_to_back.sum()),"b2b_nonzero_travel":int(x.back_to_back_travel_km.gt(0).sum())}
        for n in WINDOWS:
            z=x[f"distance_km_{n}d"]
            r[f"complete_{n}d"]=int(z.notna().sum());r[f"median_km_{n}d"]=float(z.median());r[f"p90_km_{n}d"]=float(z.quantile(.9))
        reports.append(r)
    return pd.DataFrame(reports)
