import json,sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import grade_daily_shadow as g

def test_whole_second_upload_precision(tmp_path,monkeypatch):
    m=dict(date="2026-12-10",status="PREGAME_PENDING_ARTIFACT_VERIFICATION",core_artifact_created_at="2026-12-10T21:46:43Z",created_at_utc="2026-12-10T21:47:51.034831Z",first_puck_utc="2026-12-11T00:00:00Z",output_hashes={})
    (tmp_path/"atg").mkdir()
    (tmp_path/"manifest.json").write_text(json.dumps(m))
    (tmp_path/"atg/manifest.json").write_text(json.dumps(dict(target_date=m["date"],status=m["status"],created_at_utc="2026-12-10T21:47:45Z",first_puck_utc=m["first_puck_utc"])))
    monkeypatch.setattr(g,"load_lock",lambda *a:(None,None,"CLEAN_SHADOW_PREGAME"))
    a=dict(name="unified-daily-shadows-2026-12-10",created_at="2026-12-10T21:47:51Z")
    assert g.verify(tmp_path,a,False)[2]=="CLEAN_SHADOW_PREGAME"
    for stamp in ["2026-12-10T21:47:50Z","2026-12-11T00:00:00Z"]:
        with pytest.raises(ValueError):g.verify(tmp_path,{**a,"created_at":stamp},False)
