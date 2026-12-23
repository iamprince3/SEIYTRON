"""Safe Windows-or-portable preflight for SEIYTRON. No PLC or service writes.

Stage a trusted kit into a NEW directory; inspect exact V2 project paths;
optionally copy existing V2 directory into a new working version. No scanning
other drives, installations, changing permissions, or overwrite/deletion.
"""
from __future__ import annotations
import argparse,hashlib,json,os,re,shutil,stat,sys,zipfile
from pathlib import Path,PurePosixPath

MAX_BYTES=500_000_000;MAX_ENTRIES=2000
class PreflightError(ValueError):pass
def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()
def safe_member(name):
    if not isinstance(name,str) or "\\" in name or ":" in name or "\0" in name or name.startswith("/"):
        raise PreflightError("Unsafe archive path")
    pieces=name.split("/")
    if any(not x or x in (".","..") or x.endswith((" ",".")) or re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?",x) for x in pieces):
        raise PreflightError("Unsafe Windows archive name")
    return PurePosixPath(name)
def archive_verify(zip_path,expected_sha):
    path=Path(zip_path)
    if not re.fullmatch(r"[0-9a-fA-F]{64}",expected_sha or ""):raise PreflightError("Trusted expected SHA-256 is required")
    if sha(path)!=expected_sha.lower():raise PreflightError("Archive SHA-256 mismatch")
    with zipfile.ZipFile(path) as z:
        infos=z.infolist()
        if not infos or len(infos)>MAX_ENTRIES or sum(i.file_size for i in infos)>MAX_BYTES:raise PreflightError("Archive bounds exceeded")
        names={}
        for i in infos:
            name=str(safe_member(i.filename))
            if i.is_dir() or stat.S_ISLNK(i.external_attr>>16) or i.flag_bits&1:raise PreflightError("Directory, symlink or encrypted entry not allowed")
            key=name.casefold()
            if key in names:raise PreflightError("Duplicate/case-colliding archive entry")
            names[key]=name
        if "manifest.json" not in names or "MANIFEST.json" not in names.values():raise PreflightError("Manifest missing")
        manifest=json.loads(z.read("MANIFEST.json"))
        expected={}
        for row in manifest["files"]:
            name=str(safe_member(row["name"]))
            if name in expected:raise PreflightError("Duplicate manifest member")
            expected[name]=row
        if set(expected)!=(set(names.values())-{"MANIFEST.json"}):raise PreflightError("Manifest inventory mismatch")
        for name,row in expected.items():
            h=hashlib.sha256();n=0
            with z.open(name) as f:
                for chunk in iter(lambda:f.read(1024*1024),b""):n+=len(chunk);h.update(chunk)
            if h.hexdigest()!=row["sha256"] or n!=row["bytes"]:raise PreflightError("Member hash/size mismatch: "+name)
        if z.testzip() is not None:raise PreflightError("Archive CRC failed")
    return {"sha256":expected_sha.lower(),"files":len(infos),"manifest_verified":True}
def stage(zip_path,dest,expected_sha):
    info=archive_verify(zip_path,expected_sha)
    dest=Path(dest)
    if dest.exists() or dest.is_symlink():raise PreflightError("Destination already exists; use a new directory")
    dest.mkdir(parents=False)
    marker=dest/"STAGE_INCOMPLETE"
    marker.write_text("Staging in progress. Do not use until verified.")
    with zipfile.ZipFile(zip_path) as z:
        for i in z.infolist():
            out=dest.joinpath(*safe_member(i.filename).parts)
            if not out.resolve().is_relative_to(dest.resolve()):raise PreflightError("Unsafe resolved destination")
            out.parent.mkdir(parents=True,exist_ok=True)
            with z.open(i) as src,out.open("xb") as target:shutil.copyfileobj(src,target)
    # Read back staged bytes before removing only our own sentinel.
    manifest=json.loads((dest/"MANIFEST.json").read_text())
    for row in manifest["files"]:
        p=dest.joinpath(*safe_member(row["name"]).parts)
        if sha(p)!=row["sha256"] or p.stat().st_size!=row["bytes"]:raise PreflightError("Staged member mismatch")
    marker.unlink()
    return {**info,"destination":str(dest.resolve()),"verified_staged":True}
def inspect(project_root):
    root=Path(project_root)
    if not root.is_dir() or root.is_symlink():raise PreflightError("Expected SEIYTRON root is inaccessible")
    v2=root/"Industrial_HMI_V2";proj=v2/"SEIYTRON_Industrial_HMI_V2.project"
    if not v2.is_dir() or v2.is_symlink() or getattr(v2.lstat(),"st_file_attributes",0)&1024:
        raise PreflightError("V2 is inaccessible or a reparse point")
    if not proj.is_file() or proj.is_symlink() or getattr(proj.lstat(),"st_file_attributes",0)&1024:raise PreflightError("Expected V2 native project unavailable")
    entries=[]
    for p in sorted(v2.iterdir()):
        if p.is_file() and p.suffix.lower() in (".ps1",".py",".project",".json",".md",".txt",".js",".html"):
            entries.append({"name":p.name,"bytes":p.stat().st_size})
    return {"project":str(proj.resolve()),"project_sha256":sha(proj),"project_bytes":proj.stat().st_size,
            "launchers":[p for p in entries if p["name"].lower().endswith(".ps1")],
            "top_level_relevant_files":entries,"python":sys.version.split()[0],"node_present":bool(shutil.which("node")),
            "qualification":"File presence/hash only; native runtime identity and compile still unverified."}
def checkpoint(project_root,new_directory):
    root=Path(project_root);inspection=inspect(root);src=root/"Industrial_HMI_V2";dest=Path(new_directory)
    if dest.parent.resolve()!=root.resolve() or dest.exists() or dest.is_symlink():
        raise PreflightError("New checkpoint must be a new sibling directory under SEIYTRON root")
    if dest.name.casefold()==src.name.casefold():raise PreflightError("Do not overwrite original V2")
    files=[]
    for d,dirs,names in os.walk(src,followlinks=False):
        for n in dirs+names:
            p=Path(d)/n
            if p.is_symlink() or getattr(p.lstat(),"st_file_attributes",0)&1024:raise PreflightError("Reparse/symlink in V2, inspect manually")
        for n in names:
            p=Path(d)/n
            if not p.is_file():raise PreflightError("Nonregular file in V2")
            files.append(p)
            if len(files)>MAX_ENTRIES:raise PreflightError("Too many files for bounded checkpoint")
    if sum(p.stat().st_size for p in files)>MAX_BYTES:raise PreflightError("Checkpoint size exceeds 500 MB; review manually")
    hashes={str(p.relative_to(src)):sha(p) for p in files}
    shutil.copytree(src,dest)
    for rel,expected in hashes.items():
        if sha(dest/rel)!=expected or sha(src/rel)!=expected:raise PreflightError("Checkpoint/source changed: "+rel)
    return {"original":str(src.resolve()),"new_version":str(dest.resolve()),"files":len(files),
            "manifest":hashes,"original_unchanged":True,"native_execution_verified":False}
def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="op",required=True)
    for op in ("verify","stage"):
        a=sub.add_parser(op);a.add_argument("archive");a.add_argument("--sha256",required=True)
        if op=="stage":a.add_argument("--destination",required=True)
    for op in ("inspect","checkpoint"):
        a=sub.add_parser(op);a.add_argument("project_root")
        if op=="checkpoint":a.add_argument("--destination",required=True)
    a=p.parse_args()
    if a.op=="verify":r=archive_verify(a.archive,a.sha256)
    elif a.op=="stage":r=stage(a.archive,a.destination,a.sha256)
    elif a.op=="inspect":r=inspect(a.project_root)
    else:r=checkpoint(a.project_root,a.destination)
    print(json.dumps(r,indent=2))
if __name__=="__main__":
    try:main()
    except (OSError,ValueError,KeyError,zipfile.BadZipFile) as exc:
        print("PREFLIGHT BLOCKED:",str(exc),file=sys.stderr);sys.exit(2)
