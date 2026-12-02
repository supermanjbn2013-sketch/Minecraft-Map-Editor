#!/usr/bin/env python3
"""Validate the generated offline Bedrock structure pack, including its compressed NBT."""
from __future__ import annotations
import array, hashlib, json, struct, sys, zlib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PACK=ROOT/"upstream"/"BedrockMap"/"res"/"structures"
LIMIT=25*1024*1024
REQUIRED={"village","city","mansion","castle","modern_mansion","modern_city","big_house","terrain","skyscraper","underground_city","tree_house","medieval_village","fortress"}

def read_name(data,pos):
    n=struct.unpack_from("<H",data,pos)[0];pos+=2
    return data[pos:pos+n].decode("utf-8"),pos+n

def payload(data,pos,t):
    if t==1:return data[pos],pos+1
    if t==2:return struct.unpack_from("<h",data,pos)[0],pos+2
    if t==3:return struct.unpack_from("<i",data,pos)[0],pos+4
    if t==4:return struct.unpack_from("<q",data,pos)[0],pos+8
    if t==5:return struct.unpack_from("<f",data,pos)[0],pos+4
    if t==6:return struct.unpack_from("<d",data,pos)[0],pos+8
    if t==7:
        n=struct.unpack_from("<i",data,pos)[0];pos+=4
        return data[pos:pos+n],pos+n
    if t==8:return read_name(data,pos)
    if t==9:
        et=data[pos];n=struct.unpack_from("<i",data,pos+1)[0];pos+=5;items=[]
        for _ in range(n):
            value,pos=payload(data,pos,et);items.append(value)
        return (et,items),pos
    if t==10:return compound(data,pos)
    if t==11:
        n=struct.unpack_from("<i",data,pos)[0];pos+=4
        return (n,data[pos:pos+n*4]),pos+n*4
    if t==12:
        n=struct.unpack_from("<i",data,pos)[0];pos+=4
        return (n,data[pos:pos+n*8]),pos+n*8
    raise ValueError(f"Unsupported NBT tag {t}")

def compound(data,pos):
    result={}
    while True:
        t=data[pos];pos+=1
        if t==0:return result,pos
        name,pos=read_name(data,pos)
        value,pos=payload(data,pos,t)
        result[name]=value

def root_compound(data):
    if not data or data[0]!=10:raise ValueError("NBT root is not a compound")
    name,pos=read_name(data,1)
    if name:raise ValueError("NBT root name must be empty")
    root,pos=compound(data,pos)
    if pos!=len(data):raise ValueError("Trailing bytes after NBT root")
    return root

def verify_structure(path,entry):
    raw=path.read_bytes()
    root=root_compound(raw)
    if root.get("format_version")!=2 or root.get("compression")!=1:
        raise ValueError(f"{path.name}: expected compressed version-2 mcstructure")
    size_type,size_values=root.get("size",(0,[]))
    if size_type!=3 or len(size_values)!=3 or list(size_values)!=entry["dimensions"]:
        raise ValueError(f"{path.name}: size metadata mismatch")
    if min(size_values)<36:
        raise ValueError(f"{path.name}: build is too small to be in the curated library")
    compressed=root.get("structure")
    if not isinstance(compressed,bytes):raise ValueError(f"{path.name}: compressed structure byte array missing")
    inner=root_compound(zlib.decompress(compressed))
    block_type,block_layers=inner.get("block_indices",(0,[]))
    if block_type!=11 or len(block_layers)!=1:raise ValueError(f"{path.name}: invalid block-index layer")
    count,raw_indices=block_layers[0]
    expected=size_values[0]*size_values[1]*size_values[2]
    if count!=expected or len(raw_indices)!=expected*4:raise ValueError(f"{path.name}: block-index volume mismatch")
    values=array.array("i");values.frombytes(raw_indices)
    if not values or min(values)<0:raise ValueError(f"{path.name}: empty or invalid block-index data")
    palette=inner.get("palette",{}).get("default",{}).get("block_palette",(0,[]))
    if palette[0]!=10 or len(palette[1])<10 or max(values)>=len(palette[1]):
        raise ValueError(f"{path.name}: block palette is missing or inconsistent")
    if not inner.get("entities") or inner["entities"][0]!=10:
        raise ValueError(f"{path.name}: entity list is malformed")
    if len(raw)!=entry["fileSizeBytes"]:raise ValueError(f"{path.name}: manifest file size mismatch")
    return len(raw),hashlib.sha256(raw).hexdigest()

def main():
    cmake=(ROOT/"upstream"/"BedrockMap"/"CMakeLists.txt").read_text(encoding="utf-8")
    service=(ROOT/"upstream"/"BedrockMap"/"src/controller/structurelibrary.cpp").read_text(encoding="utf-8")
    header=(ROOT/"upstream"/"BedrockMap"/"src/include/controller/structurelibrary.h").read_text(encoding="utf-8")
    qml=(ROOT/"upstream"/"BedrockMap"/"src/qml/WorldListPage.qml").read_text(encoding="utf-8")
    volume_source=(ROOT/"upstream"/"BedrockMap"/"src/controller/mcstructurevolumesource.cpp").read_text(encoding="utf-8")
    contracts={
        "CMake resource glob":"BEDROCKMAP_STRUCTURE_RESOURCE_FILES" in cmake and "qt_add_resources(BedrockMap offline_structure_assets" in cmake,
        "Android zlib linkage":"target_link_libraries(BedrockMapCore PUBLIC log z)" in cmake,
        "compressed v2 parser support":"inflateInit(&stream)" in volume_source and "bl::nbt::byte_array_tag" in volume_source and "maximumExpandedBytes" in volume_source,
        "private-library seeding":"void StructureLibrary::installBundledStructures()" in service and "installBundledStructures();" in header,
        "qrc asset source":'":/bedrockmap/structures/manifest.json"' in service,
        "search field":"property string structureSearch" in qml and "TextField {" in qml,
        "category filter":"structureFilterCategory" in qml and "page.filteredStructureEntries" in qml,
        "offline preview":"App.openFile(modelData.url)" in qml,
        "active-world placement":"App.importStructureIntoActiveWorld(modelData.url)" in qml,
        "virtualized list":"ListView {" in qml,
        "readable category labels":'textRole: "text"' in qml and 'valueRole: "value"' in qml,
        "bundled asset deletion guard":'modelData.importedAt !== "bundled"' in qml,
    }
    failed=[name for name,ok in contracts.items() if not ok]
    if failed:raise SystemExit(f"Offline library integration contract failed: {failed}")
    manifest_path=PACK/"manifest.json"
    data=json.loads(manifest_path.read_text(encoding="utf-8"))
    entries=data.get("structures",[])
    if data.get("schemaVersion")!=1 or len(entries)<280:
        raise SystemExit("Offline pack must have schema 1 and at least 280 substantial structures")
    categories={e.get("category") for e in entries}
    missing=REQUIRED-categories
    if missing:raise SystemExit(f"Missing required build categories: {sorted(missing)}")
    ids=set();hashes=set();total=0
    for entry in entries:
        ident=entry.get("id")
        if not isinstance(ident,str) or ident in ids:raise SystemExit(f"Duplicate or invalid structure ID: {ident}")
        ids.add(ident)
        for field in ("title","description","file"):
            if not isinstance(entry.get(field),str) or not entry[field].strip():raise SystemExit(f"{ident}: missing {field}")
        if Path(entry["file"]).name!=entry["file"] or not entry["file"].endswith(".mcstructure"):
            raise SystemExit(f"{ident}: unsafe asset filename")
        file_size,digest=verify_structure(PACK/entry["file"],entry)
        if digest in hashes:raise SystemExit(f"Duplicate structure data detected: {entry['file']}")
        hashes.add(digest)
        total+=file_size
    total+=manifest_path.stat().st_size
    if total>LIMIT:raise SystemExit(f"Offline pack uses {total:,} bytes; 25 MiB maximum is {LIMIT:,}")
    print(f"Offline pack verified: {len(entries)} distinct detailed structures, {len(categories)} categories, {total:,} bytes including manifest ({total/1048576:.2f} MiB).")
if __name__=="__main__":main()
