import hashlib,io,json,sys,zipfile
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from archive_daily_state import inventory,package,REQUIRED,sha

def setup(tmp_path):
    w=tmp_path/"work";w.mkdir()
    for n in REQUIRED+("goalie03.joblib",):
        (w/n).write_bytes(n.encode())
    p=tmp_path/"input.csv";p.write_bytes(b"frozen odds")
    h={"prepared_hashes":{"team":sha((w/"team.parquet").read_bytes()),"goalie":sha((w/"goalie.parquet").read_bytes())},"last_date":"2026-11-30"}
    return w,{"goalie":p},h

def test_exact_archive(tmp_path):
    w,inputs,h=setup(tmp_path)
    m=inventory(w,inputs,"2026-12-01",h,None)
    lock=tmp_path/"lock.json";lock.write_text("{}")
    z=package(w,inputs,m,lock)
    with zipfile.ZipFile(io.BytesIO(z)) as f:
        for n,d in m["members"].items():assert sha(f.read(n))==d
        assert f.read("state/goalie03.joblib")==b"goalie03.joblib"
        assert json.loads(f.read("state_manifest.json"))==m

def test_mutated_state_rejected(tmp_path):
    w,inputs,h=setup(tmp_path);m=inventory(w,inputs,"2026-12-01",h,None)
    lock=tmp_path/"lock.json";lock.write_text("{}")
    (w/"goalie02.joblib").write_bytes(b"changed")
    with pytest.raises(ValueError,match="changed"):package(w,inputs,m,lock)

def test_missing_model_or_history_rejected(tmp_path):
    w,inputs,h=setup(tmp_path)
    (w/"goalie03.joblib").unlink()
    with pytest.raises(ValueError,match="v0.3"):inventory(w,inputs,"2026-12-01",h,None)
    assert not inventory(w,inputs,"2026-12-01",h,"failed")["goalie_v03_complete"]
    (w/"team.parquet").write_bytes(b"wrong")
    with pytest.raises(ValueError,match="history hash"):inventory(w,inputs,"2026-12-01",h,"failed")
