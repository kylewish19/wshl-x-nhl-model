"""Preserve exact daily core inputs and fitted goalie states; never publish raw state publicly."""
import argparse,base64,hashlib,importlib.metadata,io,json,os,re,subprocess,zipfile
from pathlib import Path

PRIVATE="kylewish19/wshl-x-nhl-private-data"
REQUIRED=("team.parquet","goalie.parquet","snapshot.csv","goalie01.joblib","goalie02.joblib")
OPTIONAL=("goalie03.joblib","active_atg.csv")
PACKAGES=("numpy","pandas","scipy","scikit-learn","joblib","pyarrow","wshlx-nhl")
def sha(data):return hashlib.sha256(data).hexdigest()
def file_sha(p):return sha(Path(p).read_bytes())

def inventory(work,inputs,date,history,research_error):
    work=Path(work)
    names=list(REQUIRED)+[n for n in OPTIONAL if (work/n).is_file()]
    if research_error is None and "goalie03.joblib" not in names:raise ValueError("Missing completed v0.3 state")
    files={}
    for n in names:
        p=work/n
        if not p.is_file() or p.is_symlink():raise ValueError("Missing or unsafe state member "+n)
        files["state/"+n]=file_sha(p)
    for k,p in sorted(inputs.items()):
        p=Path(p)
        if not p.is_file() or p.is_symlink():raise ValueError("Missing or unsafe input "+k)
        files["inputs/"+p.name]=file_sha(p)
    if files["state/team.parquet"]!=history["prepared_hashes"]["team"] or files["state/goalie.parquet"]!=history["prepared_hashes"]["goalie"]:raise ValueError("Prepared history hash mismatch")
    versions={}
    for n in PACKAGES:
        try:versions[n]=importlib.metadata.version(n)
        except importlib.metadata.PackageNotFoundError:versions[n]="not-installed"
    return dict(date=date,source_commit=os.environ.get("GITHUB_SHA"),source_run=os.environ.get("GITHUB_RUN_ID"),history_cutoff=history["last_date"],members=files,dependencies=versions,goalie_v03_complete=research_error is None,scope="Exact core prepared history, skater snapshot, submitted inputs and fitted goalie v0.1/v0.2/v0.3 models; not unified challenger bundles")

def package(work,inputs,manifest,lock):
    work=Path(work)
    byname={"state/"+n:work/n for n in REQUIRED+OPTIONAL}
    byname.update({"inputs/"+Path(p).name:Path(p) for p in inputs.values()})
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for n,h in sorted(manifest["members"].items()):
            b=byname[n].read_bytes()
            if sha(b)!=h:raise ValueError("Snapshot member changed "+n)
            z.writestr(n,b)
        z.writestr("state_manifest.json",json.dumps(manifest,sort_keys=True,indent=2)+"\n")
        z.writestr("lock_manifest.json",Path(lock).read_bytes())
    data=buf.getvalue()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if z.testzip() is not None:raise ValueError("Corrupt snapshot ZIP")
        for n,h in manifest["members"].items():
            if sha(z.read(n))!=h:raise ValueError("Snapshot ZIP member mismatch")
    return data

def api(path,token,method="GET",body=None):
    env=os.environ.copy();env["GH_TOKEN"]=token
    cmd=["gh","api","--method",method,path]
    if body is not None:cmd+=["--input","-"]
    p=subprocess.run(cmd,input=json.dumps(body).encode() if body is not None else None,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if p.returncode:raise RuntimeError("Private archive API request failed; no raw response logged")
    return json.loads(p.stdout)

def publish(data,date,run,token):
    r=api("repos/"+PRIVATE,token)
    if r.get("full_name")!=PRIVATE or not r.get("private") or r.get("default_branch")!="main":raise ValueError("Archive repository identity/privacy mismatch")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",date) or not str(run).isdigit():raise ValueError("Invalid archive identity")
    path=f"backup/daily_core_state/{date}/{run}.zip"
    if len(data)>40_000_000:raise ValueError("State archive exceeds conservative API upload limit")
    tree=api("repos/"+PRIVATE+"/git/trees/main?recursive=1",token)
    if tree.get("truncated") or any(x["path"]==path for x in tree["tree"]):raise ValueError("Archive already exists or tree incomplete")
    result=api("repos/"+PRIVATE+"/contents/"+path,token,"PUT",dict(message=f"Preserve exact NHL core state {date} run {run}",branch="main",content=base64.b64encode(data).decode()))
    blob=api("repos/"+PRIVATE+"/git/blobs/"+result["content"]["sha"],token)
    restored=base64.b64decode("".join(blob["content"].split()),validate=True)
    if restored!=data:raise ValueError("Private archive readback mismatch")
    return dict(status="VERIFIED_PRIVATE_ARCHIVE",path=path,sha256=sha(data),bytes=len(data),commit=result["commit"]["sha"])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--date",required=True);p.add_argument("--core",required=True)
    a=p.parse_args();root=Path(a.core);date=a.date
    token=os.environ.get("NHL_PRIVATE_ARCHIVE_WRITE_TOKEN")
    if not token:
        print("::warning::Exact daily state manifest retained; private archive write token absent. Raw state not uploaded.")
        return
    from run_daily_core import inputs
    lock=root/(date+"_lock_manifest.json")
    m=json.loads(lock.read_text());manifest_path=root/(date+"_state_manifest.json")
    if file_sha(manifest_path)!=m["state_manifest_sha256"]:raise ValueError("State manifest not bound to official lock")
    manifest=json.loads(manifest_path.read_text())
    if manifest["date"]!=date or manifest["source_run"]!=os.environ["GITHUB_RUN_ID"]:raise ValueError("State source mismatch")
    data=package(root/"private_work",inputs(date,"data"),manifest,lock)
    print(json.dumps(publish(data,date,manifest["source_run"],token)))
if __name__=="__main__":main()
