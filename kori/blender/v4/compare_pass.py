# Python / Pillow / aligned reference-versus-render diagnostic (not a likeness score).
from PIL import Image,ImageDraw,ImageFont,ImageChops
from pathlib import Path
import sys
ROOT=Path('D:/PLER/video/kori')
render=Path(sys.argv[1]);tag=sys.argv[2]
ref=Image.open(ROOT/'kori-hero.jpg').convert('RGB')
r=Image.open(render).convert('RGB').resize(ref.size,Image.Resampling.LANCZOS)
region=(170,80,730,590)
a=ref.crop(region);b=r.crop(region)
sheet=Image.new('RGB',(1680,560),'#17191b');d=ImageDraw.Draw(sheet)
f=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
for i,(im,label) in enumerate([(a,'KONSEP / HERO'),(b,tag+' / WIP'),(Image.blend(a,b,.5),'OVERLAY 50:50 / BUKAN SKOR')]):
    sheet.paste(im,(560*i,43));d.text((560*i+16,12),label,font=f,fill='white')
sheet.save(ROOT/'blender/v4'/('compare-'+tag+'.png'))
print(ROOT/'blender/v4'/('compare-'+tag+'.png'))
