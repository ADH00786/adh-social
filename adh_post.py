# Usage: python3 adh_post.py spec.json out.png
import sys,json,random,base64,io
from PIL import Image, ImageDraw, ImageFont
S=json.load(open(sys.argv[1]))
W,H=1080,1350
NAVY=(15,11,53); PERI=(108,112,216); GOLD=(251,184,72); WHITE=(255,255,255); MUTED=(80,78,120)
F="/usr/share/fonts/truetype/google-fonts/Poppins-"
f=lambda w,s: ImageFont.truetype(F+w+".ttf",s)
im=Image.new("RGB",(W,H),WHITE); d=ImageDraw.Draw(im)
for x in range(30,W,40):
    for y in range(30,H,40): d.ellipse([x-1.5,y-1.5,x+1.5,y+1.5],fill=(232,233,248))
random.seed(S.get("seed",7)); LINE=(228,229,248); NODE=(208,210,242)
def circuit(x,y,steps):
    pts=[(x,y)]
    for _ in range(steps):
        dirn=random.choice([(1,0),(0,1),(1,1),(0,-1),(1,-1)])
        if x>1060: dirn=(0,random.choice([1,-1]))
        L=random.choice([40,60,80,100]); x+=dirn[0]*L; y+=dirn[1]*L; pts.append((x,y))
    d.line(pts,fill=LINE,width=3)
    ex,ey=pts[-1]; d.ellipse([ex-8,ey-8,ex+8,ey+8],outline=NODE,width=3,fill=WHITE)
    sx,sy=pts[0]; d.ellipse([sx-5,sy-5,sx+5,sy+5],fill=NODE)
for i in range(16):
    r=random.random()
    if r<0.45: circuit(random.randint(820,1000),random.randint(230,560),random.randint(3,6))
    elif r<0.7: circuit(random.randint(480,760),random.randint(0,40),random.randint(3,5))
    else: circuit(random.randint(880,1020),random.randint(1110,1240),random.randint(2,4))
bf=f("Regular",18)
for i in range(18): d.text((random.randint(860,1040),random.randint(240,560)),random.choice(["0","1","01","10","{}","</>"]),font=bf,fill=(214,216,242))
import os
LOGO_PATH=os.path.join(os.path.dirname(os.path.abspath(__file__)),"logo.png")
logo=Image.open(LOGO_PATH).convert("RGBA").resize((150,150),Image.LANCZOS)
im.paste(logo,(W-220,45),logo)
tag=S["tag"]; tf=f("Bold",24); tw=d.textlength(tag,font=tf)
d.rounded_rectangle([70,80,70+tw+70,138],radius=29,fill=GOLD); d.text((70+(tw+70)/2,109),tag,font=tf,fill=NAVY,anchor="mm")
# headline: auto-size so the longest line fits 760px (lines may overlap the texture zone slightly)
lines=S["headline"]; size=104
while max(d.textlength(t,font=f("Bold",size)) for t in lines)>900 and size>60: size-=4
hf=f("Bold",size); y=250; step=int(size*1.35)
for i,t in enumerate(lines):
    if i==S.get("highlight",len(lines)-1):
        bb=d.textbbox((70,y),t,font=hf); d.rectangle([bb[0]-10,bb[1]+int(size*0.38),bb[2]+10,bb[3]+12],fill=GOLD)
    d.text((70,y),t,font=hf,fill=NAVY); y+=step
y+=30; d.rectangle([70,y,190,y+8],fill=PERI); y+=50
for t in S["sub"][:3]: d.text((70,y),t,font=f("Regular",38),fill=MUTED); y+=56
y=900
d.rounded_rectangle([70,y,W-70,y+190],radius=28,fill=NAVY)
d.text((110,y+38),"HOURS SAVED FOR BUSINESSES",font=f("Medium",28),fill=(180,183,240))
cv=str(S["counter"]).zfill(4); cf=f("Bold",72); d.text((110,y+80),cv,font=cf,fill=GOLD)
d.text((110+d.textlength(cv,font=cf)+36,y+108),S.get("counter_note",""),font=f("Regular",32),fill=WHITE)
d.text((70,1150),S["cta1"],font=f("Bold",36),fill=NAVY)
d.text((70,1200),S["cta2"],font=f("Medium",34),fill=PERI)
d.text((W-70,1290),"alldigihub.com",font=f("Medium",28),fill=MUTED,anchor="rm")
im.save(sys.argv[2])
