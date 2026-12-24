"""Official Playable card v2, effective 2026-12-26 by owner decision of 2026-12-24.

Picks come only from the fixed combined master models and their existing gate. The former
PLAYABLE_PRICE card is a background comparison. Labels describe evidence; none means proven.
"""
import pandas as pd

LABELS = {"WATCH": "Watch", "DONT_BET_YET": "Don't bet yet"}
PROPS = {"moneyline": "Moneyline", "spread": "Spread", "total": "Total goals", "goalie_saves": "Goalie saves"}
KEYS = ["date", "game", "prop", "pick", "line"]
COLUMNS = KEYS + ["goalie_id", "odds_american", "probability", "break_even", "edge", "expected_roi", "label", "old_card", "rank"]


def _old_picks(old):
    """{(game, prop, subject): picks} from the background card, four markets only."""
    seen = {}
    for r in old[old.market.isin(PROPS)].itertuples():
        subject = r.selection.rsplit(" ", 1)[0] if r.market == "goalie_saves" else ""
        seen.setdefault((r.game, r.market, subject), set()).add(r.selection)
    return seen


def build(team, goalies, old, config, date):
    if set(config["labels"]) != set(PROPS) or not set(config["labels"].values()) <= set(LABELS):
        raise ValueError("Invalid Playable labels")
    t = team[team.model.eq("master_u1") & team.qualifies.astype(bool)]
    g = goalies[goalies.qualifies.astype(bool)]
    rows = [dict(date=r.date, game=r.game, prop=r.market.replace("_master_paper", ""), pick=r.selection, line=r.line, goalie_id="", subject="",
                 odds_american=r.odds_american, probability=r.probability, edge=r.edge, expected_roi=r.expected_roi) for r in t.itertuples()]
    rows += [dict(date=r.date, game=r.game, prop="goalie_saves", pick=f"{r.goalie_name} {r.selection}", line=r.line, goalie_id=str(r.goalie_id), subject=r.goalie_name,
                  odds_american=r.odds_american, probability=r.probability, edge=r.edge, expected_roi=r.expected_roi) for r in g.itertuples()]
    d = pd.DataFrame(rows, columns=[c for c in COLUMNS if c not in ("break_even", "label", "old_card", "rank")] + ["subject"])
    if len(d) and (not d.date.astype(str).eq(date).all() or d.duplicated(KEYS).any() or d.duplicated(["game", "prop", "subject"]).any()):
        raise ValueError("Wrong date, duplicate or two-sided Playable pick")
    gate = config["gate"]
    floor = d.prop.eq("goalie_saves").map({True: gate["goalie_edge"], False: gate["team_edge"]}).astype(float)
    if d.edge.lt(floor - 1e-9).any() or d.expected_roi.lt(gate["expected_roi"] - 1e-9).any():
        raise ValueError("Pick below the fixed gate")
    seen = _old_picks(old)

    def compare(r):
        prior = seen.get((r.game, r.prop, r.subject))
        return "not on old card" if not prior else "same pick" if r.pick in prior else "opposite pick"
    d["break_even"], d["label"] = d.probability - d.edge, d.prop.map(config["labels"])
    d["old_card"] = [compare(r) for r in d.itertuples()]
    d = d.assign(first=d.label.ne("WATCH")).sort_values(["first", "expected_roi", "game"], ascending=[True, False, True])
    d["rank"] = range(1, len(d) + 1)
    return d[COLUMNS].reset_index(drop=True)


def text(card, date):
    out = [f"PLAYABLE CARD v2 - {date}", "No label here means a proven winning bet.", ""]
    for key, title in LABELS.items():
        x = card[card.label.eq(key)]
        out.append(f"{title.upper()} ({len(x)})")
        if x.empty:
            out.append("- none")
        for r in x.itertuples():
            line = "" if pd.isna(r.line) else f" {r.line:+g}" if r.prop == "spread" else f" {r.line:g}"
            out.append(f"- {r.game} | {PROPS[r.prop]} | {r.pick}{line} ({int(r.odds_american):+d}) | our chance {100 * r.probability:.0f}%, break-even {100 * r.break_even:.0f}% | {r.old_card}")
        out.append("")
    return "\n".join(out)


def coverage(card):
    return {p: int(card.prop.eq(p).sum()) for p in PROPS}


def grade(card, team_graded, goalie_graded):
    """Results are taken from the graded master boards, so there is one settlement rule."""
    t = team_graded[team_graded.model.eq("master_u1")].copy()
    t["prop"], t["pick"], t["goalie_id"] = t.market.str.replace("_master_paper", ""), t.selection, ""
    g = goalie_graded.copy()
    g["prop"], g["pick"], g["goalie_id"] = "goalie_saves", g.goalie_name + " " + g.selection, g.goalie_id.astype(str)
    r = pd.concat([t, g], ignore_index=True)[KEYS + ["goalie_id", "odds_american", "result"]]
    r["_line"], c = r.line.fillna(0.), card.assign(_line=card.line.fillna(0.), goalie_id=card.goalie_id.fillna("").astype(str).str.replace(r"\.0$", "", regex=True))
    k = ["date", "game", "prop", "pick", "_line", "goalie_id", "odds_american"]
    d = c.merge(r[k + ["result"]], on=k, how="left", validate="one_to_one")
    if not d.result.isin(["WIN", "LOSS", "VOID"]).all():
        raise ValueError("Ungraded Playable pick")
    pay = d.odds_american.map(lambda o: o / 100 if o > 0 else 100 / abs(o))
    d["profit_units"] = [p if x == "WIN" else -1. if x == "LOSS" else 0. for x, p in zip(d.result, pay)]
    return d.drop(columns="_line")


LEDGER = ["date", "cohort", "source_run_id", "prop", "label", "wins", "losses", "voids", "profit_units"]


def ledger_rows(graded, date, cohort, run, labels):
    """One row per prop, zero-pick props included, so skipped nights stay visible."""
    rows = []
    for p in PROPS:
        x = graded[graded.prop.eq(p)]
        rows.append(dict(date=date, cohort=cohort, source_run_id=run, prop=p, label=labels[p], wins=int(x.result.eq("WIN").sum()),
                         losses=int(x.result.eq("LOSS").sum()), voids=int(x.result.eq("VOID").sum()), profit_units=float(x.profit_units.sum())))
    return pd.DataFrame(rows, columns=LEDGER)
