import sys,io,zipfile,hashlib
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from restore_frozen_inputs import restore_bytes,get
def bundle(name="data.parquet",value=b"test"):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:z.writestr(name,value)
    data=b.getvalue()
    return data,{"key":"team_goalie","size_bytes":len(data),"zip_digest":"sha256:"+hashlib.sha256(data).hexdigest(),"members":{Path(name).name:hashlib.sha256(value).hexdigest()}}
def test_exact_restore(tmp_path):
    b,e=bundle();p=tmp_path/"restored"
    restore_bytes(b,e,p)
    assert (p/"data.parquet").read_bytes()==b"test"
    with pytest.raises(ValueError):restore_bytes(b,e,p)
    with pytest.raises(ValueError):restore_bytes(b+b"x",e,tmp_path/"bad")
def test_traversal(tmp_path):
    b,e=bundle("../data.parquet")
    with pytest.raises(ValueError):restore_bytes(b,e,tmp_path/"bad")
def test_local_private_source(tmp_path):
    b,e=bundle();(tmp_path/"team_goalie.zip").write_bytes(b)
    assert get(e,tmp_path/"out",local=tmp_path)["source"]=="private_checkout"
    with pytest.raises(ValueError):get({**e,"key":"nov25_core"},tmp_path/"bad",local=tmp_path)
