"""Restore exact pinned historical inputs, never new pregame lock artifacts.
Original public Actions archive first; optional read-only private backup on expiration.
No credentials written to disk, no raw output to logs, no unpickling.
"""
import argparse,base64,hashlib,io,json,os,subprocess,zipfile
from pathlib import Path,PurePosixPath

PRIVATE="kylewish19/wshl-x-nhl-private-data"
PUBLIC="kylewish19/wshl-x-nhl-model"
ALLOWED={"team_goalie","skater_history","atg_bundle","margin_bundle"}

def sha(b):return hashlib.sha256(b).hexdigest()

def restore_bytes(data,entry,dest):
    if len(data)!=entry["size_bytes"] or "sha256:"+sha(data)!=entry["zip_digest"]:
        raise ValueError("Original archive digest or size mismatch")
    dest=Path(dest)
    if dest.exists() and any(dest.iterdir()):raise ValueError("Restore target is not empty")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or z.testzip() is not None:raise ValueError("Invalid ZIP")
        for n in names:
            p=PurePosixPath(n)
            if p.is_absolute() or ".." in p.parts or "\\" in n or ":" in n:raise ValueError("Unsafe ZIP path")
        for name,h in entry["members"].items():
            matches=[n for n in names if PurePosixPath(n).name==name]
            if len(matches)!=1 or sha(z.read(matches[0]))!=h:raise ValueError("Pinned member mismatch")
        dest.mkdir(parents=True,exist_ok=True)
        z.extractall(dest)
    return {"key":entry["key"],"sha256":entry["zip_digest"],"verified_members":len(entry["members"])}

def api(path,token,raw=False):
    env=os.environ.copy()
    env["GH_TOKEN"]=token
    # Never print response or credentials on failure.
    args=["gh","api",path]
    if raw:args+=["-H","Accept: application/vnd.github.raw+json"]
    p=subprocess.run(args,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if p.returncode:raise RuntimeError("GitHub archive endpoint unavailable")
    return p.stdout

def original(entry,token):
    path=f"repos/{PUBLIC}/actions/artifacts/{entry['artifact_id']}"
    a=json.loads(api(path,token))
    if a.get("expired"):raise RuntimeError("Original archive expired")
    if a["name"]!=entry["name"] or a["workflow_run"]["id"]!=entry["run_id"] or a["digest"]!=entry["zip_digest"]:raise ValueError("Original archive metadata mismatch")
    return api(path+"/zip",token)

def private_copy(entry,token):
    if not token:raise RuntimeError("Private archive read token not configured")
    repo=json.loads(api(f"repos/{PRIVATE}",token))
    if not repo.get("private") or repo.get("full_name")!=PRIVATE:raise ValueError("Backup destination not private")
    tree=json.loads(api(f"repos/{PRIVATE}/git/trees/main?recursive=1",token))
    if tree.get("truncated"):raise ValueError("Truncated backup tree")
    matches=[v for v in tree["tree"] if v["path"]==f"backup/archives/{entry['key']}.zip" and v["type"]=="blob"]
    if len(matches)!=1 or matches[0]["size"]!=entry["size_bytes"]:raise ValueError("Private backup tree mismatch")
    blob=json.loads(api(f"repos/{PRIVATE}/git/blobs/{matches[0]['sha']}",token))
    if blob["encoding"]!="base64":raise ValueError("Unexpected backup blob encoding")
    return base64.b64decode("".join(blob["content"].split()),validate=True)

def get(entry,dest,source="auto",local=None):
    if entry["key"] not in ALLOWED:raise ValueError("Only historical model inputs may be restored")
    if local is not None:
        data=(Path(local)/(entry["key"]+".zip")).read_bytes();used="private_checkout"
    elif source=="private":
        data=private_copy(entry,os.environ.get("NHL_PRIVATE_ARCHIVE_READ_TOKEN"));used="private_backup"
    else:
        try:data=original(entry,os.environ.get("GH_TOKEN",""));used="original_artifact"
        except RuntimeError:
            data=private_copy(entry,os.environ.get("NHL_PRIVATE_ARCHIVE_READ_TOKEN"));used="private_backup"
    # A digest mismatch never silently falls back.
    return {**restore_bytes(data,entry,dest),"source":used}

def main():
    p=argparse.ArgumentParser();p.add_argument("--key",required=True,choices=sorted(ALLOWED));p.add_argument("--dest",required=True);p.add_argument("--source",choices=["auto","private"],default="auto");p.add_argument("--local-backup")
    a=p.parse_args();inv=json.loads(Path("config/frozen_archive_inventory.json").read_text())
    entry=next(e for e in inv["archives"] if e["key"]==a.key)
    print(json.dumps(get(entry,a.dest,a.source,a.local_backup)))
if __name__=="__main__":main()
