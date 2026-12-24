import json, sys
from pathlib import Path
import numpy as np, pandas as pd, pytest
ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from score_prop_prices import grade, load_prices, score
from wshlx_nhl.shots_master import expected_shots, features, prob_over

CFG = json.loads((ROOT / "config/dec24_shots_master.json").read_text())
MASTER = json.loads((ROOT / "config/dec23_master_models.json").read_text())
DATE, T = "2026-12-26", ["ANA", "BOS", "BUF", "CGY"]
FULL = {"ANA": "Anaheim Ducks", "BOS": "Boston Bruins"}


def history(end="2026-12-27"):
    r = np.random.default_rng(2); sk, tm, st = [], [], []
    for i, day in enumerate(pd.date_range("2026-08-20", end)):
        o = list(r.permutation(T)) if day != pd.Timestamp(DATE) else ["BOS", "ANA", "BUF", "CGY"]
        for j, (h, a) in enumerate(((o[0], o[1]), (o[2], o[3]))):
            for me, op, home in ((h, a, 1), (a, h, 0)):
                k = T.index(me) * 10; sh = []
                for n in range(6):
                    x = r.poisson(4 if n == 0 else 1.5); sh.append(x)
                    sk.append(dict(date=day, game_id=i * 2 + j, season="20262027", player_id=k + n, team=me, opponent=op, position="D" if n > 3 else "F", is_home=home, goals=0, shots=x, toi_seconds=1100, pp_goals=0))
                sa = int(r.poisson(27))
                tm.append(dict(date=day, game_id=i * 2 + j, season="20262027", team=me, opponent=op, is_home=home, shots_for=sum(sh) + 15, shots_against=sa, goals_for=2 + home, goals_against=3 - home))
                st.append(dict(date=day, game_id=i * 2 + j, season="20262027", team=me, opponent=op, is_home=home, goalie_id=str(900 + T.index(me)), goalie_name="Goalie " + me, saves=sa - 2, shots_against=sa, toi_seconds=3600))
    return [pd.DataFrame(x) for x in (sk, tm, st)]


def before(h):
    return [x[x.date < DATE] for x in h]


def write(folder, pulled="2026-12-26T22:30:00+00:00"):
    def out(name, line, o, u):
        return [dict(name="Over", description=name, point=line, price=o), dict(name="Under", description=name, point=line, price=u)]
    for m, name, line in (("player_shots_on_goal", "Ace Ána", 2.5), ("player_total_saves", "Goalie BOS", 24.5)):
        books = [dict(key="fanduel", markets=[dict(key=m, outcomes=out(name, line, 120, -150))])] + [dict(key=b, markets=[dict(key=m, outcomes=out(name, line, -150, 120))]) for b in ("x", "y")]
        d = dict(pulled_at=pulled, start="2026-12-26T23:00:00Z", away=FULL["ANA"], home=FULL["BOS"], market=m, response=dict(id="e", bookmakers=books))
        (folder / f"e__{m}__1.json").write_text(json.dumps(d))


def test_features_ignore_target_day_and_rank_shooters():
    s, t, _ = history(); p = s[(s.date == DATE) & s.team.eq("ANA")][["player_id", "team", "opponent", "is_home"]]
    a, b, _ = before((s, t, s)); m = expected_shots(features(a, b, DATE, p), CFG)
    assert m[0] == max(m) and m[0] > 2.5
    with pytest.raises(ValueError):
        features(s, t, DATE, p)
    assert prob_over([3.], [2.5], CFG)[0] > prob_over([3.], [3.5], CFG)[0]
    with pytest.raises(ValueError):
        prob_over([3.], [3.], CFG)


def test_end_to_end_paper_scoring_and_grading(tmp_path):
    write(tmp_path); h = history(); a, b, c = before(h)
    names = pd.DataFrame([dict(name="Ace Ana", player_id=0)])
    d, skipped = score(load_prices(tmp_path, DATE), a, b, c, names, DATE, CFG, MASTER)
    assert not skipped and set(d.model) == {"player_shots_s1", "goalie_master_m1", "other_books_fair_price"} and len(d) == 4
    x = d[d.model.eq("other_books_fair_price")]
    assert x.selection.eq("Over").all() and x.qualifies.all()  # FanDuel far off the other books
    g = grade(d, *(z[z.date == DATE] for z in (h[0], h[2])))
    assert g.result.isin(["WIN", "LOSS"]).all()
    assert grade(d, h[0].iloc[:0], h[2].iloc[:0]).result.eq("VOID").all()


def test_late_price_is_rejected(tmp_path):
    write(tmp_path, "2026-12-26T23:00:01+00:00")
    with pytest.raises(ValueError):
        load_prices(tmp_path, DATE)
