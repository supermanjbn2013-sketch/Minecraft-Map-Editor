#!/usr/bin/env python3
"""Generate 1,000 deterministic, substantial Bedrock structures for offline use."""
from __future__ import annotations
import array, json, math, random, struct, sys, zlib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"upstream"/"BedrockMap"/"res"/"structures"
OUT.mkdir(parents=True,exist_ok=True)
NAMES=[
"minecraft:air","minecraft:stone","minecraft:dirt","minecraft:grass_block",
"minecraft:cobblestone","minecraft:stone_bricks","minecraft:mossy_stone_bricks",
"minecraft:cracked_stone_bricks","minecraft:oak_planks","minecraft:spruce_planks",
"minecraft:dark_oak_planks","minecraft:birch_planks","minecraft:glass",
"minecraft:bricks","minecraft:brick_block","minecraft:quartz_block",
"minecraft:smooth_quartz","minecraft:polished_andesite","minecraft:concrete","minecraft:deepslate_bricks",
"minecraft:polished_deepslate","minecraft:sandstone","minecraft:smooth_sandstone",
"minecraft:prismarine","minecraft:dark_prismarine","minecraft:oak_log",
"minecraft:spruce_log","minecraft:dark_oak_log","minecraft:oak_leaves",
"minecraft:spruce_leaves","minecraft:leaves","minecraft:iron_block",
"minecraft:copper_block","minecraft:sea_lantern","minecraft:glowstone",
"minecraft:water","minecraft:lava","minecraft:bookshelf","minecraft:stone_brick_stairs",
"minecraft:oak_stairs","minecraft:spruce_stairs","minecraft:stone_brick_wall",
"minecraft:oak_fence","minecraft:spruce_fence","minecraft:iron_bars",
"minecraft:packed_ice","minecraft:blue_ice","minecraft:terracotta",
"minecraft:nether_bricks","minecraft:polished_blackstone_bricks",
"minecraft:mud_bricks","minecraft:cut_sandstone","minecraft:stone_slab",
"minecraft:oak_slab"
]
P={n:i for i,n in enumerate(NAMES)}
assert sys.byteorder=="little"

class Build:
 def __init__(self,title,category,dim,seed,description):
  self.title,self.category,self.dim,self.seed,self.description=title,category,dim,seed,description
  self.x,self.y,self.z=dim
  self.a=array.array("i",[0])*(self.x*self.y*self.z)
 def ix(self,x,y,z): return (x*self.y+y)*self.z+z
 def put(self,x,y,z,b):
  if 0<=x<self.x and 0<=y<self.y and 0<=z<self.z: self.a[self.ix(x,y,z)]=P[b] if isinstance(b,str) else b
 def fill(self,x1,y1,z1,x2,y2,z2,b):
  x1,x2=sorted((max(0,x1),min(self.x-1,x2))); y1,y2=sorted((max(0,y1),min(self.y-1,y2))); z1,z2=sorted((max(0,z1),min(self.z-1,z2)))
  if x1>x2 or y1>y2 or z1>z2:return
  v=P[b] if isinstance(b,str) else b
  row=array.array("i",[v])*(z2-z1+1)
  for x in range(x1,x2+1):
   for y in range(y1,y2+1):
    start=self.ix(x,y,z1); self.a[start:start+len(row)]=row
 def wall(self,x1,y1,z1,x2,y2,z2,b):
  self.fill(x1,y1,z1,x2,y2,z1,b); self.fill(x1,y1,z2,x2,y2,z2,b)
  self.fill(x1,y1,z1,x1,y2,z2,b); self.fill(x2,y1,z1,x2,y2,z2,b)
 def line(self,p1,p2,b):
  n=max(abs(p2[0]-p1[0]),abs(p2[1]-p1[1]),abs(p2[2]-p1[2]),1)
  for i in range(n+1):
   t=i/n; self.put(*(round(p1[k]+(p2[k]-p1[k])*t) for k in range(3)),b)
 def house(self,x,z,w,d,h,style=0,floors=2):
  rng=random.Random(self.seed*997+x*97+z*31+w*13+d*7)
  mats=[
   ("minecraft:stone_bricks","minecraft:spruce_planks","minecraft:spruce_log"),
   ("minecraft:quartz_block","minecraft:smooth_quartz","minecraft:polished_andesite"),
   ("minecraft:bricks","minecraft:oak_planks","minecraft:oak_log"),
   ("minecraft:deepslate_bricks","minecraft:dark_oak_planks","minecraft:dark_oak_log"),
   ("minecraft:sandstone","minecraft:smooth_sandstone","minecraft:oak_log")]
  wall,plank,beam=mats[style%len(mats)]
  fh=max(5,h//floors)
  for f in range(floors):
   y=3+f*fh; top=min(self.y-3,y+fh-1)
   self.fill(x,y,z,x+w-1,y,z+d-1,plank)
   self.wall(x,y+1,z,x+w-1,top,z+d-1,wall)
   step=max(3,w//rng.choice((3,4,5)))
   for xx in range(x,x+w,step):
    self.fill(xx,y+1,z,xx,top,z,beam); self.fill(xx,y+1,z+d-1,xx,top,z+d-1,beam)
   for zz in range(z,z+d,max(3,d//rng.choice((3,4,5)))):
    self.fill(x,y+1,zz,x,top,zz,beam); self.fill(x+w-1,y+1,zz,x+w-1,top,zz,beam)
   spacing=max(3,min(w,d)//rng.choice((3,4,5)))
   for xx in range(x+2,x+w-2,spacing):
    self.fill(xx,y+2,z,xx+1,y+3,z,"minecraft:glass")
    self.fill(xx,y+2,z+d-1,xx+1,y+3,z+d-1,"minecraft:glass")
   for zz in range(z+2,z+d-2,spacing):
    self.fill(x,y+2,zz,x,y+3,zz+1,"minecraft:glass")
    self.fill(x+w-1,y+2,zz,x+w-1,y+3,zz+1,"minecraft:glass")
   if rng.randrange(2):
    split=z+d//2+rng.choice((-1,0,1)); self.fill(x+2,y+1,split,x+w-3,top-1,split,plank)
   else:
    split=x+w//2+rng.choice((-1,0,1)); self.fill(split,y+1,z+2,split,top-1,z+d-3,plank)
   for xx in (x+3,x+w-4):
    for zz in (z+3,z+d-4): self.fill(xx,y+1,zz,xx,top-1,zz,beam)
  roof=3+floors*fh
  self.fill(x-1,roof,z-1,x+w,roof,z+d,plank)
  self.fill(x+1,roof+1,z+1,x+w-2,roof+1,z+d-2,wall)
  cx,cz=x+w//2,z+d//2; r=rng.choice((2,3)); ch=rng.choice((3,4,5))
  self.fill(cx-r,roof+1,cz-r,cx+r,roof+ch,cz+r,"minecraft:glass")
  self.fill(cx-r-1,roof+ch+1,cz-r-1,cx+r+1,roof+ch+1,cz+r+1,beam)
  self.fill(x+w//2-1,3,z-1,x+w//2+1,5,z,"minecraft:air")
  self.fill(x+w//2-2,1,z-3,x+w//2+2,1,z-1,"minecraft:stone_bricks")
  self.fill(x+w//2-1,3,z+d//2-1,x+w//2+1,roof-2,z+d//2+1,"minecraft:air")
  for yy in range(4,roof,5):
   for xx in (x+3,x+w-4):
    for zz in (z+3,z+d-4): self.put(xx,yy,zz,beam)
 def road(self,x1,z1,x2,z2,y=1):
  self.fill(x1,y,z1,x2,y,z2,"minecraft:polished_andesite")
  for x in range(min(x1,x2),max(x1,x2)+1,8):
   for z in range(min(z1,z2),max(z1,z2)+1,8): self.put(x,y+1,z,"minecraft:sea_lantern")
 def tree(self,x,z,height,kind=0):
  log=("minecraft:oak_log","minecraft:spruce_log","minecraft:dark_oak_log")[kind%3]
  leaves=("minecraft:oak_leaves","minecraft:spruce_leaves","minecraft:leaves")[kind%3]
  self.fill(x,1,z,x,1+height,z,log)
  for y in range(max(4,height-5),height+2):
   r=max(1,(height+1-y)//2)
   for xx in range(x-r,x+r+1):
    for zz in range(z-r,z+r+1):
     if abs(xx-x)+abs(zz-z)<=r+1:self.put(xx,1+y,zz,leaves)

def build(index):
 seed=index*37+11; rng=random.Random(seed); kind=index%14
 names=[
  ("castle","Highland Citadel","Large fortified castle with keep, curtain walls, towers, gatehouse, moat and inner bailey."),
  ("fortress","Ironcrest Medieval Fortress","Massive fortress with nested defensive walls, bastions, battlements, gatehouse and barracks."),
  ("medieval_village","Ravenford Medieval Village","Extensive medieval settlement with full-sized homes, guild hall, farms, roads and defensive perimeter."),
  ("village","Stonebridge Grand Village","Large planned village with substantial residences, central hall, market square, fields and bridge."),
  ("modern_mansion","Glasswater Modern Mansion","Large luxury modern mansion with multiple wings, glazed atrium, terraces, pool and detailed interior."),
  ("mansion","Royalwood Grand Mansion","Formal multi-wing mansion with multiple floors, grand entrance, conservatory and landscaped grounds."),
  ("big_house","Grand Estate House","Large three-storey estate residence with broad wings, room divisions, conservatory and roof terrace."),
  ("modern_city","Aurora Modern City","Modern downtown block with high-rises, connected skywalks, transit roads and civic plaza."),
  ("city","Harborlight Coastal City","Large coastal city district with towers, broad roads, civic plaza and waterfront promenade."),
  ("skyscraper","Meridian Skyscraper","Large multi-storey skyscraper with office floors, glazed curtain walls, core, sky lobby and crown."),
  ("underground_city","Deepstone Underground City","Subterranean city beneath a vaulted cavern with districts, underground roads, canal and civic hall."),
  ("tree_house","Canopy Treehouse Settlement","Large elevated forest settlement with giant trees, multi-level houses and suspended bridges."),
  ("terrain","Emerald Highland Terrain","Large sculpted mountain valley with layered ridges, river, waterfalls and cliffs."),
  ("terrain","Frostfall Mountain Terrain","High-altitude mountain basin with snow-capped ridges, steep slopes and river gorge.")]
 cat,title,desc=names[kind]; title+=f" {index+1:04d}"
 dim=(40,96,40) if kind==9 else ((64,64,64) if kind in (7,8) else (64,48,64))
 b=Build(title,cat,dim,seed,desc); X,Y,Z=dim
 if kind in (0,1):
  b.fill(0,0,0,63,0,63,"minecraft:stone")
  b.fill(3,1,3,60,2,60,"minecraft:water")
  b.wall(5,1,5,58,20,58,"minecraft:stone_bricks")
  for x,z in ((5,5),(58,5),(5,58),(58,58)):
   ht=26+rng.randrange(-3,5); b.fill(x-4,1,z-4,x+4,ht,z+4,"minecraft:stone_bricks")
   b.fill(x-3,2,z-3,x+3,ht-1,z+3,"minecraft:air")
   b.fill(x-4,ht,z-4,x+4,ht+1,z+4,"minecraft:cracked_stone_bricks")
  for x in range(8,57,4):
   b.fill(x,21,5,x+1,23,5,"minecraft:stone_bricks"); b.fill(x,21,58,x+1,23,58,"minecraft:stone_bricks")
  b.fill(27,1,1,36,13,10,"minecraft:stone_bricks"); b.fill(29,1,0,34,10,11,"minecraft:air")
  b.house(19,19,26,26,31,0,3); b.house(8,18,10,14,16,2,2); b.house(46,18,10,14,16,3,2)
  b.house(10,40,13,11,14,0,2); b.house(42,40,12,11,14,2,2)
  b.road(8,30,56,33,2)
  for x,z in ((15,15),(48,15),(15,48),(48,48)):b.tree(x,z,9,(x+z+seed)%3)
 elif kind in (2,3):
  b.fill(0,0,0,63,0,63,"minecraft:grass_block")
  b.road(4,29,59,34); b.road(28,4,34,59); b.road(8,13,55,17); b.road(8,46,55,50)
  specs=[(5,5,16,13,17),(42,5,16,13,18),(5,39,16,16,18),(42,39,16,16,18),(21,5,20,14,20),(21,44,20,14,20)]
  for x,z,w,d,h in specs:
   x+=rng.choice((-1,0,1));z+=rng.choice((-1,0,1))
   b.house(x,z,w+rng.randrange(-1,2),d+rng.randrange(-1,2),h+rng.choice((-2,0,2)),seed%5,2)
  b.house(21,22,22,19,27,0,3)
  b.wall(1,1,1,62,9,62,"minecraft:stone_bricks")
  b.fill(27,2,0,36,8,3,"minecraft:air")
  for x,z in ((4,20),(44,20),(4,52),(44,52)):
   b.fill(x,1,z,x+14,1,z+8,"minecraft:dirt");b.fill(x+7,2,z,x+7,2,z+8,"minecraft:water")
  for x,z in ((15,28),(48,34),(18,48),(46,16)):b.tree(x,z,8,(x+z+seed)%3)
 elif kind in (4,5,6):
  b.fill(0,0,0,63,0,63,"minecraft:grass_block")
  if kind==4:
   b.house(7,7,29,22,23,1,2);b.house(35,7,20,22,21,1,2);b.house(14,34,37,20,21,1,2)
   b.fill(27,3,25,36,25,33,"minecraft:glass");b.fill(28,4,26,35,24,32,"minecraft:air")
   b.fill(5,1,40,19,1,57,"minecraft:quartz_block");b.fill(7,2,42,17,2,55,"minecraft:water")
  elif kind==5:
   b.house(7,7,42,30,29,0,3);b.house(15,35,26,14,22,2,2)
   b.fill(21,2,1,34,2,8,"minecraft:stone_bricks");b.fill(23,3,3,32,10,6,"minecraft:glass")
  else:
   b.house(7,7,42,30,31,0,3);b.house(15,35,26,14,24,2,2)
   b.fill(20,2,1,35,2,9,"minecraft:stone_bricks")
  for x,z in ((4,4),(59,4),(4,59),(59,59)):b.tree(x,z,9,(x+z+seed)%3)
 elif kind in (7,8):
  b.fill(0,0,0,63,0,63,"minecraft:polished_andesite");b.road(0,29,63,34);b.road(29,0,34,63)
  towers=[(4,4,18,18,42+seed%13),(41,4,18,18,45+(seed//3)%15),(4,41,18,18,37+(seed//5)%17),(41,41,18,18,39+(seed//7)%19)]
  for ti,(x,z,w,d,h) in enumerate(towers):
   mat=("minecraft:quartz_block","minecraft:concrete","minecraft:terracotta","minecraft:polished_andesite")[ti]
   b.fill(x,1,z,x+w-1,3,z+d-1,"minecraft:iron_block")
   for y in range(4,h,5):
    b.fill(x,y,z,x+w-1,y,z+d-1,"minecraft:smooth_quartz");b.wall(x,y+1,z,x+w-1,min(y+4,h),z+d-1,mat)
    b.fill(x+1,y+1,z+1,x+w-2,min(y+3,h-1),z+d-2,"minecraft:air")
    for xx in range(x+1,x+w-1,3):
     b.fill(xx,y+1,z,xx,y+3,z,"minecraft:glass");b.fill(xx,y+1,z+d-1,xx,y+3,z+d-1,"minecraft:glass")
   b.fill(x-1,h,z-1,x+w,h,z+d,"minecraft:sea_lantern")
  b.fill(22,1,22,42,2,42,"minecraft:quartz_block");b.fill(29,3,29,34,4,34,"minecraft:water")
  if kind==8:b.fill(0,1,58,63,3,63,"minecraft:water");b.fill(0,4,55,63,4,57,"minecraft:prismarine")
 elif kind==9:
  b.fill(0,0,0,39,0,39,"minecraft:polished_andesite")
  floors=20+seed%11
  facade=("minecraft:concrete","minecraft:terracotta","minecraft:quartz_block","minecraft:deepslate_bricks")[seed%4]
  window_step=2+seed%3
  for f in range(floors):
   y=6+f*3;b.fill(5,y,5,34,y,34,"minecraft:quartz_block")
   b.wall(5,y+1,5,34,min(y+2,93),34,facade)
   b.fill(6,y+1,6,33,min(y+2,93),33,"minecraft:air")
   for xx in range(6+seed%window_step,34,window_step):
    b.fill(xx,y+1,5,xx,y+2,5,"minecraft:glass");b.fill(xx,y+1,34,xx,y+2,34,"minecraft:glass")
   for zz in range(6+(seed//3)%window_step,34,window_step):
    b.fill(5,y+1,zz,5,y+2,zz,"minecraft:glass");b.fill(34,y+1,zz,34,y+2,zz,"minecraft:glass")
  roof=min(6+floors*3,91);cx=16+seed%3;cz=16+(seed//3)%3
  b.fill(cx,6,cz,cx+5,roof,cz+5,"minecraft:quartz_block")
  crown=8+seed%5
  b.fill(20-crown//2,roof+1,20-crown//2,20+crown//2,roof+3,20+crown//2,"minecraft:iron_block")
  b.fill(20-3,roof+4,20-3,20+3,min(roof+9,95),20+3,"minecraft:glass")
 elif kind==10:
  b.fill(0,0,0,63,0,63,"minecraft:deepslate_bricks");b.fill(0,1,0,63,47,63,"minecraft:stone")
  for y in range(5,39):
   r=28-int(abs(y-21)*.48)
   for x in range(4,60):
    for z in range(4,60):
     if (x-31)**2+(z-31)**2<=r*r:b.put(x,y,z,"minecraft:air")
  b.fill(5,7,29,58,7,34,"minecraft:polished_deepslate");b.fill(29,7,5,34,7,58,"minecraft:water")
  for x,z in ((8,8),(39,8),(8,39),(39,39)):b.house(x,z,16,16,23,3,3)
  b.fill(22,8,22,41,8,41,"minecraft:polished_deepslate");b.fill(24,9,24,39,21,39,"minecraft:stone_bricks")
  b.fill(26,10,26,37,20,37,"minecraft:air")
  for x in range(8,60,8):
   for z in range(8,60,8):b.fill(x,8,z,x+1,35,z+1,"minecraft:deepslate_bricks");b.fill(x,36,z,x+1,36,z+1,"minecraft:glowstone")
 elif kind==11:
  b.fill(0,0,0,63,0,63,"minecraft:grass_block")
  for i,(x,z,h) in enumerate(((12,12,35),(49,12,39),(12,49,37),(49,49,36),(31,31,45))):
   b.tree(x,z,h+seed%5,i+seed%3)
   for y in (12,22,32):
    b.fill(x-8,y,z-7,x+8,y,z+7,"minecraft:spruce_planks")
    b.wall(x-8,y+1,z-7,x+8,y+5,z+7,"minecraft:oak_log")
    b.fill(x-7,y+2,z-6,x+7,y+4,z+6,"minecraft:air")
    b.fill(x-5,y+6,z-4,x+5,y+6,z+4,"minecraft:dark_oak_planks")
  for y in (15,25,35):
   b.line((12,y,12),(49,y,12),"minecraft:spruce_planks");b.line((12,y,49),(49,y,49),"minecraft:spruce_planks")
   b.line((12,y,12),(12,y,49),"minecraft:spruce_planks");b.line((49,y,12),(49,y,49),"minecraft:spruce_planks")
  b.house(23,23,18,18,27,3,3)
 else:
  rng2=random.Random(seed)
  for x in range(64):
   for z in range(64):
    ridge=10+int(15*max(0,math.sin((x+z*.7+seed%11)/8)))+int(8*max(0,math.cos((x-z+seed%7)/10)))
    valley=int((7+seed%6)*math.exp(-((z-(29+seed%7))/10)**2))
    h=max(3,min(42,ridge-valley+int(3*math.sin((x+seed%5)/5)*math.cos((z+seed%9)/6))+rng2.randrange(-2,3)))
    for y in range(h+1):b.put(x,y,z,"minecraft:stone" if y<h-3 else ("minecraft:dirt" if y<h else ("minecraft:packed_ice" if kind==13 and h>29 else "minecraft:grass_block")))
    if h>34:b.put(x,h,z,"minecraft:packed_ice")
  for z in range(4,60):
   x=31+int(4*math.sin((z+seed%9)/8));b.fill(x-2,5,z,x+2,5,z,"minecraft:water")
   if z in (18,37,49):b.fill(x-2,6,z,x+2,10,z,"minecraft:water")
 return b

def nname(s):
 q=s.encode();return struct.pack("<H",len(q))+q
def tag(t,n,p):return bytes([t])+nname(n)+p
def ti(n,v):return tag(3,n,struct.pack("<i",v))
def ts(n,v):
 q=v.encode();return tag(8,n,struct.pack("<H",len(q))+q)
def tc(n,children):return tag(10,n,b"".join(children)+b"\0")
def list_payload(t,items):return bytes([t])+struct.pack("<i",len(items))+b"".join(items)
def write(b):
 palette=[b"".join([ts("name",n),tc("states",[]),ti("version",18168865)])+b"\0" for n in NAMES]
 arr=b.a.tobytes()
 inner=b"\x0a"+nname("")+tag(9,"block_indices",list_payload(11,[struct.pack("<i",len(b.a))+arr]))+tag(9,"entities",list_payload(10,[]))+tc("palette",[tc("default",[tag(9,"block_palette",list_payload(10,palette)),tc("block_position_data",[])])])+b"\0"
 comp=zlib.compress(inner,9)
 root=ti("format_version",2)+ti("compression",1)+tag(9,"size",list_payload(3,[struct.pack("<i",v) for v in b.dim]))+tag(7,"structure",struct.pack("<i",len(comp))+comp)+tag(9,"structure_world_origin",list_payload(3,[struct.pack("<i",0)]*3))
 return b"\x0a"+nname("")+root+b"\0"
def slug(s):return "".join(c.lower() if c.isalnum() else "-" for c in s).strip("-")
def main():
 total=0;entries=[]
 for i in range(1008):
  b=build(i);name=f"{i+1:04d}-{slug(b.title)}.mcstructure";raw=write(b)
  if min(b.dim)<36:raise SystemExit(f"Small structure rejected: {name}")
  total+=len(raw)
  if total>25*1024*1024:raise SystemExit(f"Pack exceeds 25 MiB at item {i+1}: {total:,} bytes")
  (OUT/name).write_bytes(raw)
  entries.append({"id":name[:-12],"title":b.title,"category":b.category,"file":name,"fileSizeBytes":len(raw),"importedAt":"bundled","dimensions":list(b.dim),"description":b.description})
  if (i+1)%100==0:print(f"Generated {i+1}/1008 detailed builds: {total:,} bytes")
 (OUT/"manifest.json").write_text(json.dumps({"schemaVersion":1,"structures":entries},indent=2)+"\n",encoding="utf-8")
 print(f"Offline pack complete: {len(entries)} large structures, {total:,} bytes ({total/1048576:.2f} MiB)")
if __name__=="__main__":main()
