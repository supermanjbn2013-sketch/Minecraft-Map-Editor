#!/usr/bin/env python3
"""Validate online .mcstructure catalog entries."""
import json, re, sys
from pathlib import Path
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parents[1]
ALLOWED={"house","castle","mansion","village","city","tower","modern","medieval","other"}
ID=re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
def validate(data):
    if not isinstance(data,dict) or set(data)!={"schemaVersion","structures"} or type(data["schemaVersion"]) is not int or data["schemaVersion"]!=1 or not isinstance(data["structures"],list):
        raise ValueError("Invalid catalog envelope.")
    seen=set()
    for i,item in enumerate(data["structures"]):
        required={"id","title","creator","category","description","downloadUrl"}
        if not isinstance(item,dict) or set(item)!=required: raise ValueError(f"structures[{i}] has invalid fields.")
        if not isinstance(item["id"],str) or not ID.fullmatch(item["id"]) or item["id"] in seen: raise ValueError("Invalid or duplicate id.")
        seen.add(item["id"])
        for field,limit in (("title",120),("creator",80),("description",1000)):
            if not isinstance(item[field],str) or len(item[field])>limit or (field!="description" and not item[field].strip()): raise ValueError(f"Invalid {field}.")
        if item["category"] not in ALLOWED: raise ValueError("Invalid category.")
        u=urlparse(item["downloadUrl"]) if isinstance(item["downloadUrl"],str) else None
        if not u or u.scheme!="https" or not u.hostname or u.username or u.password: raise ValueError("Download URL must be HTTPS.")
def main():
    path=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"catalog/structures.json"
    try:
        data=json.loads(path.read_text(encoding="utf-8")); validate(data)
    except (OSError,json.JSONDecodeError,ValueError) as exc:
        print(f"Online structure catalog validation failed: {exc}",file=sys.stderr); return 1
    print(f"Online structure catalog valid: {len(data['structures'])} entries."); return 0
if __name__=="__main__": raise SystemExit(main())
