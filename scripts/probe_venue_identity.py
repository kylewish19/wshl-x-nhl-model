"""Check physical venue identity fields from independent NHL gamecenter endpoints.
Sample first/last archived game for each venue name. No guessed coordinates.
"""
import argparse,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from build_goalie_features import BASE,get_json,localized
from run_daily_core import find

def probe(row):
    record=dict(game_id=int(row.game_id),date=row.date,venue=row.venue)
    for endpoint in ("landing","boxscore"):
        d=get_json(f"{BASE}/gamecenter/{row.game_id}/{endpoint}")
        if int(d["id"])!=row.game_id or d["gameDate"]!=row.date or d["homeTeam"]["abbrev"]!=row.home or d["awayTeam"]["abbrev"]!=row.away:
            raise ValueError("Gamecenter identity mismatch")
        record[endpoint+"_venue"]=localized(d.get("venue"))
        record[endpoint+"_city"]=localized(d.get("venueLocation"))
        record[endpoint+"_venue_id"]=d.get("venueId")
        record[endpoint+"_timezone"]=d.get("venueTimezone")
        record[endpoint+"_offset"]=d.get("venueUTCOffset")
        record[endpoint+"_geo_fields"]=json.dumps({k:v for k,v in d.items() if any(s in k.lower() for s in ("latitude","longitude","coordinate"))})
    return record

def main():
    p=argparse.ArgumentParser();p.add_argument("--schedule",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    d=pd.read_csv(find(a.schedule,"game_schedule.csv"))
    assert len(d)==6945 and d.game_id.is_unique
    d=d.sort_values(["date","game_id"])
    groups=d.groupby("venue",sort=True)
    s=pd.concat([groups.head(1),groups.tail(1)]).drop_duplicates("game_id")
    with ThreadPoolExecutor(max_workers=6) as pool:
        result=pd.DataFrame(pool.map(probe,s.itertuples(index=False)))
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    result.to_csv(out/"venue_identity_samples.csv",index=False)
    summary={"status":"VENUE_IDENTITY_FEASIBILITY_ONLY","sample_games":len(result),"venue_names":int(result.venue.nunique()),"fields":{}}
    for ep in ("landing","boxscore"):
        summary["fields"][ep]={"venue_named":int(result[ep+"_venue"].ne("").sum()),"city_named":int(result[ep+"_city"].ne("").sum()),"venue_id_present":int(result[ep+"_venue_id"].notna().sum()),"timezone_present":int(result[ep+"_timezone"].notna().sum()),"coordinate_fields_present":int(result[ep+"_geo_fields"].ne("{}").sum()),"same_venue_name":int(result[ep+"_venue"].eq(result.venue).sum())}
    (out/"manifest.json").write_text(json.dumps(summary,indent=2))
    print("=== VENUE IDENTITY ===");print(json.dumps(summary));print("=== END VENUE IDENTITY ===")
    print(result[["venue","landing_city","boxscore_city","landing_venue_id","boxscore_venue_id","landing_timezone","boxscore_timezone"]].drop_duplicates().to_csv(index=False))
if __name__=="__main__":main()
