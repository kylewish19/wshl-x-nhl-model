"""Explicit evening three-game research cohort. Never generates a full-slate official lock."""
import sys,json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
import run_atg_pregame as atg
DATE="2026-12-07"
GAMES={"NJD@NYR","CBJ@TBL","WSH@VAN"}
TEAMS={"NJD","NYR","CBJ","TBL","WSH","VAN"}
def scoped_cutoff(target,games):
    if target!=DATE or set(games)!=GAMES or datetime.now(ZoneInfo("America/New_York")).date().isoformat()!=DATE:
        raise ValueError("Wrong partial cohort or date")
    slate=atg.schedule(target)
    chosen=[g for g in slate if g["awayTeam"]["abbrev"]+"@"+g["homeTeam"]["abbrev"] in GAMES]
    if len(chosen)!=3 or any(g["gameState"] not in ("FUT","PRE") for g in chosen):
        raise ValueError("Selected game already started or unverified")
    for g in slate:
        a,h=g["awayTeam"]["abbrev"],g["homeTeam"]["abbrev"]
        if a+"@"+h not in GAMES and {a,h}&TEAMS:
            raise ValueError("Selected team also plays another game today")
    first=min(pd.Timestamp(g["startTimeUTC"]) for g in chosen)
    if pd.Timestamp.now(tz="UTC")>=first:raise ValueError("Selected matchup deadline missed")
    return first

def main():
    mode=sys.argv.pop(1)
    if mode=="atg":
        atg.live_cutoff=scoped_cutoff
        atg.main()
        return
    if mode!="core":raise ValueError("Unknown mode")
    import run_daily_core as core
    import build_resume_snapshot as snap
    scoped_cutoff(DATE,GAMES)
    # Current season aggregate data must match independently dated prior game
    # appearances for every included player. No other team's same-day stats
    # enter the original snapshot builder, including its limited-history fallback.
    path=Path("partial_inputs/skater/skater_games.parquet")
    cfg=json.loads(Path("config/atg_frozen_research_2026-11-25.json").read_text())
    assert atg.digest(path)==cfg["history"]["sha256"]
    hist=atg.extend_history(pd.read_parquet(path),DATE)
    assert pd.to_datetime(hist.date).lt(pd.Timestamp(DATE)).all()
    cur=hist[hist.season.astype(str).eq("20262027")]
    assert not cur.duplicated(["game_id","player_id"]).any()
    counts=cur.groupby("player_id").agg(gamesPlayed=("game_id","nunique"),goals=("goals","sum"),shots=("shots","sum"))
    original_stats=snap.get_season_stats
    original_roster=snap.current_roster
    rosters={t:original_roster(t) for t in sorted(TEAMS)}
    assert all(rosters.values()),"Missing roster"
    ids={r["player_id"] for rows in rosters.values() for r in rows}
    stats=original_stats(20262027)
    stats=stats[stats.playerId.isin(ids)].copy()
    a=stats.set_index("playerId")
    good=set()
    for pid in ids:
        expected=counts.loc[pid] if pid in counts.index else pd.Series(dict(gamesPlayed=0,goals=0,shots=0))
        if pid not in a.index:
            if expected.gamesPlayed==0:good.add(pid)
        elif all(float(a.loc[pid,k])==float(expected[k]) for k in ("gamesPlayed","goals","shots")):
            good.add(pid)
    if not good:raise ValueError("No independently verified current player stats")
    print("PARTIAL SKATER VERIFIED",len(good),"EXCLUDED",sorted(ids-good),flush=True)
    snap.get_season_stats=lambda season:stats[stats.playerId.isin(good)].copy() if season==20262027 else original_stats(season)
    snap.current_roster=lambda team:[r for r in rosters.get(team,[]) if r["player_id"] in good]
    core.live_cutoff=scoped_cutoff
    core.main()
    out=Path(sys.argv[sys.argv.index("--out")+1])
    p=out/(DATE+"_lock_manifest.json")
    m=json.loads(p.read_text())
    m.update(status="PARTIAL_MATCHUP_PREGAME_PENDING_ARTIFACT_VERIFICATION",cohort="PARTIAL_EVENING_THREE_GAME_RESEARCH",games=sorted(GAMES),skater_prior_count_verified=len(good),skater_prior_count_excluded=sorted(ids-good),official_records_changed=False)
    p.write_text(json.dumps(m,indent=2))
    scoped_cutoff(DATE,GAMES)
if __name__=="__main__":main()
