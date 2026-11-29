# Python / Pillow and standard library / Kori model validation and comparison sheet.
import json,struct,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path('D:/PLER/video/kori')
p=ROOT/'kori-blender-v3.glb';b=p.read_bytes()
magic,version,size=struct.unpack_from('<4sII',b)
assert magic==b'glTF' and version==2 and size==len(b)
jlen,jtype=struct.unpack_from('<II',b,12);assert jtype==0x4E4F534A
j=json.loads(b[20:20+jlen]);assert len(j.get('meshes',[]))>30
names=[n.get('name','') for n in j['nodes']]
assert any('Hair' in n for n in names)
assert any('GrippingHand' in n for n in names)
assert any('Drawstring' in n for n in names)
assert any('UpperLidInk' in n for n in names)
assert not j.get('cameras')
assert not j.get('animations')
assert j.get('images') and all('bufferView' in im for im in j['images'])
assert all('uri' not in buf for buf in j.get('buffers',[]))
for a in j['accessors']:
    if 'min' in a and 'max' in a: assert all(x<=y for x,y in zip(a['min'],a['max']))
report={'glb_bytes':len(b),'nodes':len(j['nodes']),'meshes':len(j['meshes']),'materials':len(j['materials']),'embedded_images':len(j['images']),'static_pose':True,'sha256':hashlib.sha256(b).hexdigest(),'checks':'header, bounds, geometry, accessories, embedded textures, no cameras; passed'}
(ROOT/'blender/validation-v3.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
W,H=448,600;sheet=Image.new('RGB',(W*3,656),'#111314');draw=ImageDraw.Draw(sheet)
try: font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
except OSError: font=ImageFont.load_default()
for i,(file,label) in enumerate([('kori-hero.jpg','KONSEP ASLI'),('kori-blender-render.png','MODEL SEBELUM'),('kori-v3-front.png','REVISI BLENDER v3')]):
    image=Image.open(ROOT/file).convert('RGB');image=ImageOps.fit(image,(W,H),method=Image.Resampling.LANCZOS)
    sheet.paste(image,(i*W,48));draw.text((i*W+20,15),label,font=font,fill='#efebe2')
sheet.save(ROOT/'kori-v3-comparison.png')
print(json.dumps(report,indent=2));print('Comparison saved')
