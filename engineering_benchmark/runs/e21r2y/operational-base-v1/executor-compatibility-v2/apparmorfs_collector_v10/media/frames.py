"""Bounded serial transport. This protocol verifies integrity, not guest origin."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import zlib

BEGIN="EXEC_EVIDENCE_V1 BEGIN"
END="EXEC_EVIDENCE_V1 END"
CHUNK=288
PACKED_MAX=2800*1024
FILE_BYTES_MAX=8*1024*1024
JSON_MAX=12*1024*1024
FILES_MAX=256
WIRE_MAX=4*1024*1024
HIST=frozenset(("base.json","summary.json","include-inventory.json","preprocessed.out",
                "compiled.out","parser_help.out","apparmor_profiles.out","apparmor_profiles.after",
                "file_ownership.out","mapping_helpers.out"))
NEW=frozenset(("summary.json","parser-help.txt","parser-version.txt","package-owners.txt",
               "preprocessed.out","compiled.out","compile-repeat.out","compile-report.json","profiles-before.txt","profiles-after.txt"))
SAFE=re.compile(r"[A-Za-z0-9_.-]{1,96}\Z")

def require(ok, detail):
    if not ok:raise ValueError(detail)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def label_ok(label):
    if not isinstance(label,str) or len(label)>220:return False
    parts=label.split("/")
    if any(not SAFE.fullmatch(x) or x in (".","..") for x in parts):return False
    head,*tail=parts
    if head=="compat":return tail==["observations.json"]
    if head=="history":return len(tail)==1 and tail[0] in HIST
    if head=="new":return len(tail)==1 and tail[0] in NEW
    if head=="feature":return 1<=len(tail)<=8
    if head in ("include","history-include"):
        return tail==["abi","4.0"] or 2<=len(tail)<=8 and tail[0]=="tunables"
    return False

def packed_files(files):
    require(0<len(files)<=FILES_MAX,"file count")
    require(sum(map(len,files.values()))<=FILE_BYTES_MAX,"expanded byte limit")
    rows=[]
    for label,data in sorted(files.items()):
        require(label_ok(label),"unapproved evidence label")
        rows.append(dict(label=label,size=len(data),sha256=sha(data),data=base64.b64encode(data).decode("ascii")))
    raw=json.dumps(rows,sort_keys=True,separators=(",",":")).encode("ascii")
    require(len(raw)<=JSON_MAX,"encoded inventory limit")
    blob=zlib.compress(raw,9)
    require(0<len(blob)<=PACKED_MAX,"serial compressed size limit")
    return raw,blob

def encode(files):
    raw,blob=packed_files(files)
    frames=[blob[off:off+CHUNK] for off in range(0,len(blob),CHUNK)]
    head=f"{BEGIN} {len(frames)} {len(blob)} {len(raw)} {sha(blob)} {sha(raw)}"
    rows=[f"{i:04d} "+base64.b64encode(chunk).decode("ascii") for i,chunk in enumerate(frames)]
    return ("\n".join([head,*rows,f"{END} {sha(blob)}"])+"\n").encode("ascii")

def unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,"duplicate JSON property")
        out[k]=v
    return out

def decode(wire):
    require(0<len(wire)<=WIRE_MAX,"wire byte limit")
    lines=wire.decode("ascii").replace("\r\n","\n").split("\n")
    require(lines[-1]=="","missing final newline")
    lines.pop()
    require(len(lines)>=3,"truncated serial envelope")
    bounds=re.fullmatch(r"EXEC_EVIDENCE_V1 BEGIN ([1-9][0-9]{0,3}) ([1-9][0-9]{0,6}) ([1-9][0-9]{0,6}) ([0-9a-f]{64}) ([0-9a-f]{64})",lines[0])
    require(bounds is not None,"invalid envelope header")
    count,size,expanded=map(int,bounds.groups()[:3])
    packed_hash,raw_hash=bounds.groups()[3:]
    require(size<=PACKED_MAX and expanded<=JSON_MAX and count==(size+CHUNK-1)//CHUNK and len(lines)==count+2,"inconsistent/truncated frame count")
    require(lines[-1]==f"{END} {packed_hash}","invalid envelope end")
    chunks=[]
    for i,line in enumerate(lines[1:-1]):
        require(line.startswith(f"{i:04d} ") and len(line)<=5+CHUNK*4//3,"unexpected frame ordinal or length")
        data=base64.b64decode(line[5:],validate=True)
        require(len(data)==min(CHUNK,size-i*CHUNK),"wrong chunk size")
        chunks.append(data)
    blob=b"".join(chunks)
    require(len(blob)==size and sha(blob)==packed_hash,"wire digest mismatch")
    d=zlib.decompressobj()
    raw=d.decompress(blob,expanded+1)
    require(len(raw)==expanded and d.eof and not d.unused_data and not d.unconsumed_tail and sha(raw)==raw_hash,
            "expanded evidence integrity or size mismatch")
    rows=json.loads(raw,object_pairs_hook=unique)
    require(type(rows) is list and 0<len(rows)<=FILES_MAX,"inventory count")
    files={}
    total=0
    for row in rows:
        require(type(row) is dict and set(row)=={"label","size","sha256","data"},"inventory schema")
        label=row["label"]
        require(label_ok(label) and label not in files,"unknown or duplicate evidence label")
        data=base64.b64decode(row["data"],validate=True)
        total+=len(data)
        require(type(row["size"]) is int and len(data)==row["size"] and sha(data)==row["sha256"] and total<=FILE_BYTES_MAX,
                "member digest or size mismatch")
        files[label]=data
    # Require one canonical representation of the evidence inventory.
    require(packed_files(files)[0]==raw,"noncanonical file inventory")
    return files

def collection_status(files):
    if "new/summary.json" not in files:
        return "VERIFIED_TRANSPORT"
    result=json.loads(files["new/summary.json"],object_pairs_hook=unique)
    require(type(result) is dict and result.get("status") in ("COLLECTED","INCOMPLETE"),"invalid collector status")
    if result["status"]=="INCOMPLETE":
        return "VERIFIED_INCOMPLETE_COLLECTION"
    required={"history/base.json","history/summary.json","history/include-inventory.json",
              "history/preprocessed.out","history/compiled.out","new/parser-help.txt",
              "new/parser-version.txt","new/package-owners.txt","new/preprocessed.out",
              "new/compiled.out","new/compile-repeat.out","new/compile-report.json","new/profiles-before.txt","new/profiles-after.txt",
              "include/abi/4.0","include/tunables/global"}
    require(required<=files.keys() and any(k.startswith("feature/") for k in files),"collected status is missing required artifacts")
    require(sorted(files["new/profiles-before.txt"].splitlines())==sorted(files["new/profiles-after.txt"].splitlines()),
            "loaded profile inventories differ")
    require(bool(files["new/compiled.out"]) and files["new/compile-repeat.out"]==files["new/compiled.out"],
            "revised compile artifacts differ")
    return "VERIFIED_COLLECTION"

def reconstruct(wire, destination):
    files=decode(wire)
    status=collection_status(files)
    destination=Path(destination)
    require(destination.name not in ("",".","..") and destination.parent.resolve()==destination.parent.absolute(),
            "unsafe output parent")
    destination.mkdir(mode=0o700)
    entries=[]
    try:
        for num,(label,data) in enumerate(sorted(files.items()),1):
            slot=f"artifact-{num:04d}.bin"
            with (destination/slot).open("xb") as out:
                out.write(data)
            entries.append(dict(label=label,slot=slot,size=len(data),sha256=sha(data)))
        with (destination/"verified.json").open("x") as out:
            json.dump({"status":status,"wire_sha256":sha(wire),"files":entries},out,indent=2);out.write("\n")
    except BaseException:
        # Keep partial evidence. No completion marker until all files exist.
        raise
    return len(entries)

if __name__=="__main__":
    if len(sys.argv)!=3:
        sys.exit("Usage: frames.py SERIAL_BLOCK.txt NEW_OUTPUT_DIRECTORY")
    try:
        with Path(sys.argv[1]).open("rb") as f:
            data=f.read(WIRE_MAX+1)
        count=reconstruct(data,sys.argv[2])
        print(f"Verified and reconstructed {count} artifacts")
    except (OSError,ValueError,TypeError,zlib.error) as exc:
        sys.exit("Evidence rejected: "+str(exc))
