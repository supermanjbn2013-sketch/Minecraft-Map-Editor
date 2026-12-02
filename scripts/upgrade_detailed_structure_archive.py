#!/usr/bin/env python3
"""Upgrade settlements to large, populated layouts and create one downloadable archive."""
from pathlib import Path
p=Path(__file__).resolve().parents[1]/"scripts"/"generate_offline_structure_pack.py"
s=p.read_text(encoding="utf-8")
old='dim=(40,96,40) if kind==9 else ((64,64,64) if kind in (7,8) else (64,48,64))'
new='dim=(48,128,48) if kind==9 else ((128,80,128) if kind in (7,8) else ((128,64,128) if kind in (2,3) else (64,64,64)))'
if old in s:s=s.replace(old,new,1)
elif new not in s:raise SystemExit("Structure dimension anchor missing")
# Add full town districts rather than leaving villages as a few isolated houses.
anchor=''' elif kind in (4,5,6):
  b.fill(0,0,0,63,0,63,"minecraft:grass_block")'''
expanded='''  # Expanded settlement districts: residential lanes, civic center, market,
  # barns, workshops, farms, perimeter paths and connected street lighting.
  b.road(3,62,124,66,2); b.road(62,3,66,124,2)
  b.road(8,30,120,34,2); b.road(8,94,120,98,2)
  b.road(30,8,34,120,2); b.road(94,8,98,120,2)
  plots=[(7,7,15,13),(40,7,16,14),(76,7,15,13),(105,7,16,14),
         (7,39,15,15),(40,40,16,14),(76,40,15,15),(105,40,16,14),
         (7,75,15,14),(40,76,16,14),(76,75,15,14),(105,76,16,14),
         (7,105,16,14),(40,105,16,14),(76,105,16,14),(105,105,16,14)]
  for j,(hx,hz,hw,hd) in enumerate(plots):
   b.house(hx,hz,hw,hd,17+(j%4)*3,(j+seed)%5,2 if j%3 else 3)
  # Distinct civic buildings and market hall.
  b.house(45,45,38,34,35,0,3)
  for mx,mz in ((14,54),(31,54),(80,54),(104,54),(14,87),(104,87)):
   b.fill(mx,2,mz,mx+10,2,mz+7,"minecraft:stone_bricks")
   b.fill(mx,3,mz,mx+10,6,mz+7,"minecraft:oak_log")
   b.fill(mx-1,7,mz-1,mx+11,7,mz+8,"minecraft:spruce_planks")
  for fx,fz in ((4,12),(110,12),(4,108),(110,108)):
   b.fill(fx,1,fz,fx+13,1,fz+17,"minecraft:dirt")
   b.fill(fx+6,2,fz,fx+7,2,fz+17,"minecraft:water")
   for xx in range(fx+1,fx+13,3):
    for zz in range(fz+1,fz+17,3): b.put(xx,2,zz,"minecraft:leaves")
  for tx,tz in ((22,22),(53,22),(86,22),(116,22),(22,85),(53,115),(86,115),(116,85)):
   b.tree(tx,tz,9,(tx+tz+seed)%3)
 elif kind in (4,5,6):
  b.fill(0,0,0,63,0,63,"minecraft:grass_block")'''
if anchor not in s:raise SystemExit("Village expansion anchor missing")
s=s.replace(anchor,expanded,1)
# City skyline and street grid; add 12 further buildings and a proper civic/transport district.
anchor=''' elif kind==9:
  b.fill(0,0,0,39,0,39,"minecraft:polished_andesite")'''
city='''  # Extend the downtown into a connected multi-district city with towers,
  # apartment blocks, transit corridors, plazas and landscaped public spaces.
  b.road(0,62,127,66,2); b.road(62,0,66,127,2)
  b.road(0,30,127,34,2); b.road(0,94,127,98,2)
  b.road(30,0,34,127,2); b.road(94,0,98,127,2)
  towers=[(72,5,18,18,54),(103,5,18,18,61),(72,39,18,18,48),
          (103,39,18,18,68),(5,72,18,18,57),(39,72,18,18,63),
          (72,103,18,18,52),(103,103,18,18,59)]
  for ti,(tx,tz,tw,td,th) in enumerate(towers):
   mat=("minecraft:quartz_block","minecraft:concrete","minecraft:terracotta","minecraft:polished_andesite")[ti%4]
   b.fill(tx,1,tz,tx+tw-1,4,tz+td-1,"minecraft:iron_block")
   for yy in range(5,th,4):
    b.fill(tx,yy,tz,tx+tw-1,yy,tz+td-1,"minecraft:smooth_quartz")
    b.wall(tx,yy+1,tz,tx+tw-1,min(yy+3,th),tz+td-1,mat)
    b.fill(tx+1,yy+1,tz+1,tx+tw-2,min(yy+2,th-1),tz+td-2,"minecraft:air")
    for wx in range(tx+2,tx+tw-2,3):
     b.fill(wx,yy+1,tz,wx+1,yy+2,tz,"minecraft:glass")
     b.fill(wx,yy+1,tz+td-1,wx+1,yy+2,tz+td-1,"minecraft:glass")
   b.fill(tx-1,th,tz-1,tx+tw,th,tz+td,"minecraft:sea_lantern")
  # Civic plaza, park, elevated walkway and transport terminal.
  b.fill(39,3,39,89,3,89,"minecraft:quartz_block")
  b.fill(54,4,54,74,4,74,"minecraft:water")
  b.fill(57,5,57,71,8,71,"minecraft:prismarine")
  b.house(8,39,18,20,28,1,3); b.house(8,103,18,18,24,2,3)
  b.house(39,8,20,18,26,1,3); b.house(103,72,18,20,25,2,3)
  for px,pz in ((38,39),(88,39),(38,88),(88,88)):
   b.tree(px,pz,12,(px+pz+seed)%3)
 elif kind==9:
  b.fill(0,0,0,39,0,39,"minecraft:polished_andesite")'''
if anchor not in s:raise SystemExit("City expansion anchor missing")
s=s.replace(anchor,city,1)
# Increase mansion/castle dimensions left alone; enrich each house with interior detail.
house_anchor='''  for yy in range(4,roof,5):
   for xx in (x+3,x+w-4):
    for zz in (z+3,z+d-4): self.put(xx,yy,zz,beam)
 def road'''
house_add='''  for yy in range(4,roof,5):
   for xx in (x+3,x+w-4):
    for zz in (z+3,z+d-4): self.put(xx,yy,zz,beam)
  # Visible interior fittings on each floor: stair flights, beds, tables,
  # shelves, counters and warm lighting so rooms are not empty shells.
  for f in range(floors):
   fy=3+f*fh
   self.fill(x+2,fy+1,z+2,x+3,fy+1,z+4,"minecraft:oak_planks")
   self.fill(x+4,fy+1,z+2,x+5,fy+1,z+4,"minecraft:oak_planks")
   self.fill(x+2,fy+2,z+2,x+5,fy+2,z+2,"minecraft:bookshelf")
   self.fill(x+w-6,fy+1,z+3,x+w-3,fy+1,z+5,"minecraft:oak_planks")
   self.put(x+w//2,fy+2,z+d//2,"minecraft:glowstone")
   self.fill(x+3,fy+1,z+d-6,x+6,fy+1,z+d-5,"minecraft:quartz_block")
   for step in range(min(fh-2,5)):
    self.put(x+w-4-step,fy+1+step,z+d-4,"minecraft:stone_brick_stairs")
 def road'''
if house_anchor in s:s=s.replace(house_anchor,house_add,1)
elif "Visible interior fittings on each floor" not in s:raise SystemExit("House interior detail anchor missing")
# Generate one ZIP containing every structure and the manifest.
old=''' (OUT/"manifest.json").write_text(json.dumps({"schemaVersion":1,"structures":entries},indent=2)+"\\n",encoding="utf-8")
 print(f"Offline pack complete: {len(entries)} large structures, {total:,} bytes ({total/1048576:.2f} MiB)")'''
new=''' manifest_path=OUT/"manifest.json"
 manifest_path.write_text(json.dumps({"schemaVersion":1,"structures":entries},indent=2)+"\\n",encoding="utf-8")
 import zipfile
 archive=ROOT/"build"/"offline-structures-complete.zip"
 archive.parent.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as zf:
  zf.write(manifest_path,"manifest.json")
  for entry in entries: zf.write(OUT/entry["file"],entry["file"])
 print(f"Offline pack complete: {len(entries)} structures, {len({e['category'] for e in entries})} categories, {total:,} bytes of assets.")
 print(f"Single archive created: {archive} ({archive.stat().st_size:,} bytes)")'''
if old in s:s=s.replace(old,new,1)
elif "offline-structures-complete.zip" not in s:raise SystemExit("Generator archive output anchor missing")
p.write_text(s,encoding="utf-8")
print("Generator upgraded with expanded settlement/city layouts, interior fittings and a single ZIP archive.")
