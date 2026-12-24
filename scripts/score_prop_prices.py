"""Paper scoring of saved pregame goalie-saves and player-shots prices. Research only.

Inputs are the private collector's rows. Weights are fixed files, history is strictly before the
slate, and every row must have been pulled before its game. Grading uses --results after the games.
Prices and row-level output are private; do not commit them to the public repository.
"""
import argparse, json, unicodedata
from datetime import datetime
from pathlib import Path
import numpy as np
import pandas as pd
from assemble_core_slate import TEAM_NAMES
from wshlx_nhl.daily_shadow import price_fields
from wshlx_nhl.master_models import GOALIE_MODEL, State, goalie_board
from wshlx_nhl.odds import american_to_implied
from wshlx_nhl.shots_master import MODEL, expected_shots, features, prob_over

KINDS = {"player_total_saves": "goalie_saves", "player_shots_on_goal": "player_shots"}


def norm(x):
    return "".join(c for c in unicodedata.normalize("NFKD", str(x)).encode("ascii", "ignore").decode().lower() if c.isalnum())


CODES = {norm(v): k for k, v in TEAM_NAMES.items()}


def load_prices(folder, date):
    """Newest pull per game and market, one row per book, player and half line with both sides."""
    rows, newest = [], {}
    for f in sorted(Path(folder).glob("*.json")):
        d = json.loads(f.read_text())
        pulled, start = datetime.fromisoformat(d["pulled_at"]), datetime.fromisoformat(d["start"].replace("Z", "+00:00"))
        if pulled >= start:
            raise ValueError("Price pulled after start: " + f.name)
        k = (d["response"]["id"], d["market"])
        if k not in newest or pulled > newest[k][0]:
            newest[k] = (pulled, d)
    for pulled, d in newest.values():
        away, home = CODES[norm(d["away"])], CODES[norm(d["home"])]
        for b in d["response"]["bookmakers"]:
            for m in b["markets"]:
                if m["key"] != d["market"]:
                    continue
                side = {}
                for o in m["outcomes"]:
                    k = (o["description"], float(o["point"]))
                    if o["name"] in side.setdefault(k, {}):
                        raise ValueError("Duplicate price side")
                    side[k][o["name"]] = int(o["price"])
                for (name, line), v in side.items():
                    if set(v) == {"Over", "Under"} and line % 1 == .5:
                        rows.append(dict(date=date, game=f"{away}@{home}", kind=KINDS[d["market"]], book=b["key"], name=name, line=line,
                                         over_odds=v["Over"], under_odds=v["Under"], pulled_at=pulled.isoformat()))
    return pd.DataFrame(rows, columns=["date", "game", "kind", "book", "name", "line", "over_odds", "under_odds", "pulled_at"])


def resolve(prices, lookup):
    """lookup: name, player_id, team. Matches only a unique player on one of the two teams."""
    look = lookup.assign(key=lookup.name.map(norm)).drop_duplicates(["key", "player_id"])
    found = []
    for r in prices[["game", "name"]].drop_duplicates().itertuples(index=False):
        away, home = r.game.split("@")
        c = look[look.key.eq(norm(r.name)) & look.team.isin([away, home])]
        if c.player_id.nunique() == 1:
            x = c.iloc[0]
            found.append(dict(game=r.game, name=r.name, player_id=x.player_id, team=x.team, opponent=home if x.team == away else away, is_home=int(x.team == home)))
    return pd.DataFrame(found, columns=["game", "name", "player_id", "team", "opponent", "is_home"])


def consensus(prices):
    """Average no-vig Over of the other books at FanDuel's exact line, and their most common line."""
    o = prices[prices.book.ne("fanduel")].copy()
    a, b = o.over_odds.map(american_to_implied), o.under_odds.map(american_to_implied)
    o["fair"] = a / (a + b)
    k = ["kind", "game", "name"]
    at = o.groupby(k + ["line"]).fair.agg(others_over="mean", others_books="size").reset_index()
    mode = o.groupby(k).line.agg(others_line=lambda v: v.mode().iloc[0]).reset_index()
    return at, mode


def score(prices, skaters, teams, starts, names, date, shots_cfg, master_cfg):
    fd = prices[prices.book.eq("fanduel")]
    out, skipped = [], []
    s = fd[fd.kind.eq("player_shots")]
    if len(s):
        team = skaters.sort_values("date").groupby("player_id").team.last()
        look = names.assign(team=names.player_id.map(team)).dropna(subset=["team"])
        r = resolve(s, look)
        skipped += sorted(set(s.name) - set(r.name))
        if len(r):
            F = features(skaters, teams, date, r)
            mean = pd.Series(expected_shots(F, shots_cfg), index=F.player_id)
            x = s.merge(r, on=["game", "name"])
            x["expected"] = x.player_id.map(mean)
            x["over_probability"] = prob_over(x.expected, x.line, shots_cfg)
            out.append(x.assign(model=MODEL))
    g = fd[fd.kind.eq("goalie_saves")]
    if len(g):
        last = starts.sort_values("date").groupby("goalie_id").tail(1)
        r = resolve(g, last.rename(columns={"goalie_name": "name", "goalie_id": "player_id"})[["name", "player_id", "team"]])
        skipped += sorted(set(g.name) - set(r.name))
        x = g.merge(r, on=["game", "name"])
        if len(x):
            b = goalie_board(State(starts, teams, date, master_cfg), x.rename(columns={"name": "goalie_name", "player_id": "goalie_id"}), master_cfg, date)
            x["expected"], x["over_probability"] = b.expected_saves.to_numpy(), b.over_probability.to_numpy()
            out.append(x.assign(model=GOALIE_MODEL))
    if not out:
        return pd.DataFrame(), skipped
    d = pd.concat(out, ignore_index=True)
    at, mode = consensus(prices)
    d = d.merge(at, on=["kind", "game", "name", "line"], how="left").merge(mode, on=["kind", "game", "name"], how="left")

    def best(p, r):
        v = [(n, price_fields(q, o, .04)) for n, q, o in (("Over", p, r.over_odds), ("Under", 1 - p, r.under_odds))]
        return max(v, key=lambda z: z[1]["expected_roi"])
    rows = []
    for r in d.itertuples():
        side, f = best(float(r.over_probability), r)
        base = r._asdict()
        base.pop("Index")
        rows.append({**base, "selection": side, **f})
        if r.others_books >= 2:  # no model: other books' fair price against FanDuel
            side, f = best(float(r.others_over), r)
            f["qualifies"] = bool(f["expected_roi"] > 0)
            rows.append({**base, "model": "other_books_fair_price", "over_probability": r.others_over, "selection": side, **f})
    return pd.DataFrame(rows), skipped


def grade(board, skaters, starts):
    """Actuals from the same date. Skaters or goalies who did not appear are voids."""
    a = pd.concat([skaters.rename(columns={"shots": "actual"})[["player_id", "actual"]].assign(kind="player_shots"),
                   starts.rename(columns={"goalie_id": "player_id", "saves": "actual"})[["player_id", "actual"]].assign(kind="goalie_saves")])
    a["player_id"] = a.player_id.astype(str)
    if a.duplicated(["kind", "player_id"]).any():
        raise ValueError("Duplicate actuals")
    d = board.assign(player_id=board.player_id.astype(str)).merge(a, on=["kind", "player_id"], how="left", validate="many_to_one")
    won = np.where(d.selection.eq("Over"), d.actual.gt(d.line), d.actual.lt(d.line))
    d["result"] = np.where(d.actual.isna(), "VOID", np.where(won, "WIN", "LOSS"))
    pay = np.where(d.odds_american > 0, d.odds_american / 100, 100 / d.odds_american.abs())
    d["profit_if_bet"] = np.where(d.result.eq("VOID"), 0., np.where(won, pay, -1.))
    return d


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--date", required=True)
    for n in ("prices", "skaters", "teams", "starts", "out"):
        a.add_argument("--" + n, type=Path, required=True)
    v = a.parse_args()
    root = Path(__file__).parents[1] / "config"
    shots_cfg, master_cfg = (json.loads((root / n).read_text()) for n in ("dec24_shots_master.json", "dec23_master_models.json"))
    if v.date < max(shots_cfg["first_eligible_date"], master_cfg["first_eligible_date"]):
        raise SystemExit("Before first eligible date")
    H = [pd.read_parquet(p) for p in (v.skaters, v.teams, v.starts)]
    for h in H:
        h["date"] = pd.to_datetime(h.date)
    day = pd.Timestamp(v.date)
    past = [h[h.date < day] for h in H]
    b, skipped = score(load_prices(v.prices, v.date), *past, pd.read_csv(root / "skater_names.csv"), v.date, shots_cfg, master_cfg)
    v.out.mkdir(parents=True, exist_ok=True)
    today = [h[h.date == day] for h in H]
    if len(b) and len(today[2]):
        b = grade(b, today[0], today[2])
    b.to_csv(v.out / f"{v.date}_prop_paper.csv", index=False)
    print("rows", len(b), "graded", "result" in b, "skipped names", skipped)
    if len(b):
        print(b.groupby(["kind", "model"]).qualifies.agg(["size", "sum"]).to_string())
