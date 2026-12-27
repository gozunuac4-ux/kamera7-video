import json, sys
sys.argv=['x','/tmp/r/intro.json','/tmp/r/lv','/tmp/r/_tmp']
exec(open('/tmp/r/comp.py').read().split("yy, xx = np.mgrid")[0])  # fonts, mono_text, consts
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
CH=json.load(open('/tmp/r/lv_chapters.json'))
W2,H2=1920,1080
def gtile(p,label,red=False,size=(230,409)):
    im=Image.open(p).convert('L').resize(size,Image.LANCZOS)
    a=np.asarray(im,np.float32)*0.85
    im=Image.fromarray(np.stack([a*0.86,a,a*0.9],-1).astype(np.uint8))
    d=ImageDraw.Draw(im); mono_text(d,(10,10),label,22,(235,240,235))
    if red: mono_text(d,(10,38),'+24 SAAT',20,RED)
    return im
tiles=[('/tmp/r/ep2/s5a/f0040.jpg','KAMERA 4',False),('/tmp/r/ep2/s1/f0010.jpg','KAMERA 7',True),('/tmp/r/k3/k3a/f0030.jpg','KAMERA 9',False),('/tmp/r/ep3/t3/f0050.jpg','KAMERA 2',False)]
base=Image.new('RGB',(W2,H2),(14,15,15)); d=ImageDraw.Draw(base)
# center monitor frame
d.rectangle((646,-2,1274,1082),outline=(60,62,60),width=10)
# right grid
for i,(p,l,r) in enumerate(tiles):
    x=1350+(i%2)*250; y=110+(i//2)*440
    t=gtile(p,l,r); base.paste(t,(x,y)); d.rectangle((x-3,y-3,x+233,y+412),outline=RED if r else (70,72,70),width=3)
mono_text(d,(1350,40),'CANLI · 12 KAMERA',30,(200,205,200))
def make(active,path,center_title=None):
    im=base.copy(); d=ImageDraw.Draw(im)
    mono_text(d,(70,40),'KAMERA 7',54,WHITE)
    d.text((72,100),'KAYIT ARŞİVİ · 1. HAFTA',font=font(SEMI,32),fill=(190,195,190))
    y=165
    for i,c in enumerate(CH):
        on=(i==active); col=WHITE if on else (120,124,120)
        if on: d.rectangle((58,y-6,600,y+40),fill=(60,16,14)); d.rectangle((58,y-6,64,y+40),fill=RED)
        mono_text(d,(80,y),c['ts'],26,(RED if on else (110,112,110)))
        d.text((175,y-4),c['name'],font=font(SEMI,34),fill=col)
        y+=64
    d.text((1350,1010),'Görüntüler ve seslendirme yapay zekâ ile üretilmiştir.',font=font(SEMI,22),fill=(100,104,100))
    im.save(path,quality=95)
for i in range(len(CH)): make(i,f'/tmp/r/lvbg/{i:02d}.png')
