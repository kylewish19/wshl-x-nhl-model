"""Source-backed venue coordinate candidates, not a model fit.
Physical arena aliases must be explicitly reviewed; unresolved venues remain excluded.
"""
import argparse,json,math,re,unicodedata
from pathlib import Path
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import requests

WIKI="https://en.wikipedia.org/w/api.php"
WD="https://www.wikidata.org/w/api.php"
R=6371.0088

def haversine(lat1,lon1,lat2,lon2):
    a,b,c,d=np.radians([lat1,lon1,lat2,lon2])
    q=np.sin((c-a)/2)**2+np.cos(a)*np.cos(c)*np.sin((d-b)/2)**2
    return float(2*R*np.arcsin(np.sqrt(np.clip(q,0,1))))

def api(s,url,params):
    resp=s.get(url,params={**params,"format":"json","formatversion":2},timeout=45)
    resp.raise_for_status()
    p=resp.json()
    if "error" in p:raise ValueError("Source API error "+str(p["error"].get("code")))
    return p

def wiki_pages(s,titles):
    result={}
    for i in range(0,len(titles),20):
        batch=titles[i:i+20]
        p=api(s,WIKI,dict(action="query",titles="|".join(batch),redirects=1,prop="coordinates|pageprops|info|extracts",inprop="url",exintro=1,explaintext=1,exlimit=20,colimit=50))["query"]
        aliases={x["from"]:x["to"] for key in ("normalized","redirects") for x in p.get(key,[])}
        pages={x["title"]:x for x in p["pages"]}
        for title in batch:
            name=title;seen=set()
            while name in aliases and name not in seen:
                seen.add(name);name=aliases[name]
            result[title]=pages.get(name,{})
    return result

def wd_entities(s,ids):
    result={}
    for i in range(0,len(ids),20):
        p=api(s,WD,dict(action="wbgetentities",ids="|".join(ids[i:i+20]),props="claims|labels|descriptions",languages="en"))
        result.update(p["entities"])
    return result

def text_key(x):
    return re.sub(r"[^a-z0-9]+"," ",unicodedata.normalize("NFKD",str(x)).encode("ascii","ignore").decode().lower()).strip()

CITY_ALIASES={"Paradise":["Las Vegas"],"Elmont":["Belmont Park"],"St. Paul":["Saint Paul"],"New York":["Manhattan"],"Ottawa":["Kanata"],"Montreal":["Montréal"],"Prague":["Praha"],"Tempe":["Tempe"],"East Rutherford":["East Rutherford"]}
def city_matches(city,description):
    h=" "+text_key(description)+" "
    return any(" "+text_key(x)+" " in h for x in [city,*CITY_ALIASES.get(city,[])])

def registry(inventory,config,s):
    aliases=config["aliases"];over=config["title_overrides"]
    d=inventory.copy()
    if not d.venue.is_unique or not d.landing_city.eq(d.boxscore_city).all():raise ValueError("Venue sample identity inconsistent")
    d["physical"]=d.venue.map(lambda x:aliases.get(x,{}).get("physical",x))
    if d.groupby("physical").landing_city.nunique().gt(1).any():raise ValueError("Alias city mismatch")
    physical=d.drop_duplicates("physical").copy()
    physical["lookup"]=physical.physical.map(lambda x:over.get(x,x))
    pages=wiki_pages(s,physical.lookup.unique().tolist())
    ids=sorted({p.get("pageprops",{}).get("wikibase_item") for p in pages.values()}-{None})
    entities=wd_entities(s,ids) if ids else {}
    rows=[]
    for r in physical.itertuples():
        p=pages[r.lookup];qid=p.get("pageprops",{}).get("wikibase_item");e=entities.get(qid,{})
        coords=[x for x in p.get("coordinates",[]) if x.get("primary") is not None]
        if not coords:coords=p.get("coordinates",[])
        w=[]
        for claim in e.get("claims",{}).get("P625",[]):
            if claim.get("rank")=="deprecated":continue
            v=claim.get("mainsnak",{}).get("datavalue",{}).get("value",{})
            if v.get("globe","").endswith("/Q2") and "latitude" in v and "longitude" in v:w.append((v["latitude"],v["longitude"]))
        row=dict(physical=r.physical,city=r.landing_city,timezone=r.landing_timezone,lookup=r.lookup,wiki_title=p.get("title"),wiki_page_id=p.get("pageid"),wiki_url=p.get("fullurl"),wikidata_id=qid,wikidata_url=f"https://www.wikidata.org/wiki/{qid}" if qid else None,latitude=None,longitude=None,crosscheck_km=None,status="UNRESOLVED",reason="")
        if len(coords)!=1 or not w or not qid:row["reason"]="MISSING_OR_AMBIGUOUS_COORDINATES"
        else:
            co=coords[0];lat=float(co["lat"]);lon=float(co["lon"])
            distance=min(haversine(lat,lon,a,b) for a,b in w)
            desc=" ".join([p.get("extract",""),e.get("descriptions",{}).get("en",{}).get("value",""),e.get("labels",{}).get("en",{}).get("value","")])
            row.update(latitude=lat,longitude=lon,crosscheck_km=distance)
            if not (-90<=lat<=90 and -180<=lon<=180) or distance>1:row["reason"]="COORDINATE_DISAGREEMENT"
            elif not city_matches(r.landing_city,desc):row["reason"]="CITY_TEXT_NOT_CONFIRMED"
            elif "disambiguation" in p.get("pageprops",{}):row["reason"]="DISAMBIGUATION"
            else:row.update(status="SOURCE_MATCHED_CANDIDATE",reason="")
        rows.append(row)
    reg=pd.DataFrame(rows)
    ok=reg[reg.status.eq("SOURCE_MATCHED_CANDIDATE")]
    if ok.wikidata_id.duplicated().any() or ok.wiki_page_id.duplicated().any():raise ValueError("Distinct buildings resolved to same entity")
    return d[["venue","physical","landing_city","landing_timezone"]],reg

def derive(schedule,aliases,registry):
    cols=["physical","latitude","longitude","status"]
    d=schedule.merge(aliases,on="venue",validate="many_to_one",how="left").merge(registry[cols],on="physical",validate="many_to_one",how="left")
    if d.physical.isna().any():raise ValueError("Missing venue mapping")
    d["start_utc"]=pd.to_datetime(d.start_utc,utc=True)
    def offset_ok(r):
        try:return r.start_utc.tz_convert(ZoneInfo(r.landing_timezone)).strftime("%z")==str(r.venue_offset).replace(":","")
        except Exception:return False
    d["offset_verified"]=[offset_ok(r) for r in d.itertuples()]
    d["geo_eligible"]=d.status.eq("SOURCE_MATCHED_CANDIDATE")&d.offset_verified
    x=pd.concat([d.assign(team=d.home),d.assign(team=d.away)],ignore_index=True).sort_values(["season","team","start_utc","game_id"])
    grp=x.groupby(["season","team"],sort=False)
    for col in ("game_id","start_utc","physical","latitude","longitude","landing_timezone","geo_eligible"):
        x["prior_"+col]=grp[col].shift()
    x["hours_between_scheduled_starts"]=(x.start_utc-x.prior_start_utc).dt.total_seconds()/3600
    if not x.hours_between_scheduled_starts.dropna().gt(0).all():raise ValueError("Nonchronological schedule")
    x["distance_proxy_km"]=np.nan;x["timezone_delta_hours"]=np.nan
    valid=x.geo_eligible & x.prior_geo_eligible.eq(True)
    for r in x[valid].itertuples():
        km=0. if r.physical==r.prior_physical else haversine(r.prior_latitude,r.prior_longitude,r.latitude,r.longitude)
        # Compare time zones at the SAME instant; same-venue DST is not travel.
        prev=r.start_utc.tz_convert(ZoneInfo(r.prior_landing_timezone)).utcoffset()
        curr=r.start_utc.tz_convert(ZoneInfo(r.landing_timezone)).utcoffset()
        x.loc[r.Index,"distance_proxy_km"]=km
        x.loc[r.Index,"timezone_delta_hours"]=(curr-prev).total_seconds()/3600
    return d,x

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--schedule",required=True);p.add_argument("--out",required=True)
    a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    inv=pd.read_csv("data/results/2026-11-29_venue_identity_inventory.csv")
    config=json.loads(Path("config/venue_physical_aliases.json").read_text())
    schedule=pd.read_csv(Path(a.schedule)/"game_schedule.csv")
    assert len(schedule)==6945 and schedule.game_id.is_unique and set(schedule.venue)==set(inv.venue)
    with requests.Session() as s:
        s.headers["User-Agent"]="WSHLX-NHL-research/1.0 (historical venue coordinate validation)"
        aliases,reg=registry(inv,config,s)
    d,x=derive(schedule,aliases,reg)
    transitions=x[x.prior_game_id.notna()]
    valid=transitions[transitions.distance_proxy_km.notna()]
    summary={"status":"COORDINATE_CANDIDATE_RESEARCH_ONLY","venue_labels":len(aliases),"physical_candidates":len(reg),"source_matched_candidates":int(reg.status.eq("SOURCE_MATCHED_CANDIDATE").sum()),"unresolved":int(reg.status.ne("SOURCE_MATCHED_CANDIDATE").sum()),"games":len(d),"offset_verified_games":int(d.offset_verified.sum()),"geographic_candidate_games":int(d.geo_eligible.sum()),"team_transitions":len(transitions),"distance_proxy_transitions":len(valid),"nonzero_distance_transitions":int(valid.distance_proxy_km.gt(0).sum()),"notes":["Wikipedia and Wikidata are related sources, not independent geospatial verification. Coordinates are source-matched candidates, not certified locations.","No actual team routes, travel times, layovers, or cumulative distance inferred. Same-instant time-zone delta excludes same-venue DST.","No model fit, no picks, no promotion."]}
    for n,f in [("aliases",aliases),("registry",reg),("game_venues",d),("team_travel_proxies",x)]:
        f.to_csv(out/(n+".csv"),index=False)
    (out/"manifest.json").write_text(json.dumps(summary,indent=2))
    print("=== REGISTRY ===");print(reg.to_csv(index=False));print("=== END REGISTRY ===")
    print("=== MANIFEST ===");print(json.dumps(summary));print("=== END MANIFEST ===")
if __name__=="__main__":main()
