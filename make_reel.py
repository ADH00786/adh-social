# ADH "10-Second Fix" reel maker.
# Usage: python3 make_reel.py spec.json out.mp4        (full render, with sound)
#        python3 make_reel.py spec.json preview 2.9 4.1 7.5 9.5   (PNG frames to check)
# spec keys: chaos_head (3 lines), chaos_hl (index), messages (10 x [title, body]),
#   pending_word ("pending"), calm_head (2 lines), done (4 x [title, body]), calm_note,
#   counter (int), counter_note, cta_main ("Comment AUTOMATE"), cta1, cta2
import sys, math, random, subprocess, os, json, tempfile
import numpy as np, wave
SPEC=json.load(open(sys.argv[1]))
HERE=os.path.dirname(os.path.abspath(__file__))
WORK=tempfile.mkdtemp()
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
NAVY=(15,11,53); PERI=(108,112,216); GOLD=(251,184,72); WHITE=(255,255,255)
MUTED=(80,78,120); RED=(230,72,72); GREEN=(46,170,110); LIGHT=(244,244,252)
FD="/usr/share/fonts/truetype/google-fonts/Poppins-"
_fc={}
def f(w,s):
    k=(w,s)
    if k not in _fc: _fc[k]=ImageFont.truetype(FD+w+".ttf",s)
    return _fc[k]
LOGO=Image.open(os.path.join(HERE,"logo.png")).convert("RGBA")

def ease(t): t=max(0,min(1,t)); return 1-(1-t)**3
def easeio(t): t=max(0,min(1,t)); return t*t*(3-2*t)
def back(t):
    t=max(0,min(1,t)); c=1.7; return 1+(c+1)*(t-1)**3+c*(t-1)**2

# ---------- static background (white + dots + circuit) ----------
def make_bg():
    im=Image.new("RGB",(W,H),WHITE); d=ImageDraw.Draw(im)
    for x in range(30,W,40):
        for y in range(30,H,40): d.ellipse([x-1.5,y-1.5,x+1.5,y+1.5],fill=(234,235,249))
    random.seed(11)
    def circuit(x,y,steps):
        pts=[(x,y)]
        for _ in range(steps):
            dx,dy=random.choice([(1,0),(0,1),(1,1),(0,-1),(1,-1),(-1,0)])
            L=random.choice([40,60,80]); x+=dx*L; y+=dy*L; pts.append((x,y))
        d.line(pts,fill=(230,231,248),width=3)
        ex,ey=pts[-1]; d.ellipse([ex-7,ey-7,ex+7,ey+7],outline=(212,214,243),width=3,fill=WHITE)
    for i in range(14): circuit(random.randint(820,1060),random.randint(0,1900),random.randint(3,5))
    for i in range(10): circuit(random.randint(0,200),random.randint(0,1900),random.randint(3,5))
    return im
BG=make_bg()

# ---------- pieces ----------
MSGS=[tuple(m) for m in SPEC["messages"]][:10]

def card(d,x,y,w,title,body,alpha_fill=WHITE,badge=None,check=None):
    d.rounded_rectangle([x+6,y+8,x+w+6,y+128],radius=26,fill=(225,226,242))   # shadow
    d.rounded_rectangle([x,y,x+w,y+120],radius=26,fill=alpha_fill,outline=(222,223,240),width=2)
    d.ellipse([x+24,y+28,x+88,y+92],fill=PERI if check is None else GREEN)
    if check is None:
        d.text((x+56,y+60),title[0],font=f("Bold",30),fill=WHITE,anchor="mm")
    else:
        d.line([(x+40,y+61),(x+52,y+74),(x+74,y+46)],fill=WHITE,width=7,joint="curve")
    d.text((x+108,y+22),title,font=f("Bold",30),fill=NAVY)
    d.text((x+108,y+64),body,font=f("Regular",28),fill=MUTED)
    if badge:
        d.ellipse([x+w-70,y+38,x+w-24,y+84],fill=RED); d.text((x+w-47,y+61),badge,font=f("Bold",24),fill=WHITE,anchor="mm")

def headline(d,y,lines,size=92,col=NAVY,hl=None,alpha=1.0):
    for i,t in enumerate(lines):
        fnt=f("Bold",size)
        if hl==i:
            bb=d.textbbox((W//2,y),t,font=fnt,anchor="mt")
            d.rectangle([bb[0]-14,bb[1]+int(size*0.42),bb[2]+14,bb[3]+12],fill=GOLD)
        d.text((W//2,y),t,font=fnt,fill=col,anchor="mt"); y+=int(size*1.25)

def tag(d,text,y=120):
    tf=f("Bold",30); tw=d.textlength(text,font=tf)
    d.rounded_rectangle([W//2-tw/2-40,y,W//2+tw/2+40,y+70],radius=35,fill=GOLD)
    d.text((W//2,y+35),text,font=tf,fill=NAVY,anchor="mm")

def timer(d,t):  # small running timer top-right
    s=f"0:{min(10,int(t)):02d}"
    d.rounded_rectangle([W-230,128,W-60,188],radius=30,fill=NAVY)
    d.text((W-145,158),s,font=f("Bold",32),fill=GOLD,anchor="mm")

def paste_logo(im,cx,cy,size,squash=1.0,rot=0):
    lg=LOGO.resize((max(2,int(size*squash)),size),Image.LANCZOS)
    if rot: lg=lg.rotate(rot,resample=Image.BICUBIC,expand=True)
    im.paste(lg,(int(cx-lg.width/2),int(cy-lg.height/2)),lg)

# ---------- scenes ----------
CARD_Y0=760; CARD_X=110; CARD_W=860

def scene_chaos(t):   # 0 - 3.2 s
    im=BG.copy(); d=ImageDraw.Draw(im)
    tag(d,"THE 10-SECOND FIX"); timer(d,t)
    headline(d,300,SPEC["chaos_head"],size=96,hl=SPEC.get("chaos_hl",1))
    n=min(len(MSGS),int(t/0.26)+1)
    random.seed(5)
    offs=[(random.randint(-60,60),random.uniform(-7,7)) for _ in MSGS]
    shake=3+int(10*min(1,t/3))
    for i in range(n):
        age=t-i*0.26; p=back(age/0.25)
        title,body=MSGS[i]
        x=CARD_X+offs[i][0]+random.randint(-shake,shake)*(i==n-1 or t>2.2)
        y=CARD_Y0+(i%7)*120+random.randint(-shake,shake)*(t>2.2)
        layer=Image.new("RGBA",(CARD_W+40,150),(0,0,0,0)); ld=ImageDraw.Draw(layer)
        card(ld,10,10,CARD_W,title,body,badge=str(min(99,(i+1)*7)))
        sc=0.6+0.4*p
        layer=layer.resize((int(layer.width*sc),int(layer.height*sc)),Image.LANCZOS).rotate(offs[i][1],expand=True,resample=Image.BICUBIC)
        im.paste(layer,(int(x+(1-sc)*CARD_W/2),int(y)),layer)
    # big red counter
    cnt=min(48,int(t*16))
    d.rounded_rectangle([W//2-210,1640,W//2+210,1760],radius=60,fill=RED)
    d.text((W//2,1700),f"{cnt} "+SPEC.get("pending_word","pending"),font=f("Bold",50),fill=WHITE,anchor="mm")
    return im

def scene_snap(t):    # 3.2 - 4.4 s (t local 0..1.2)
    base=scene_chaos(3.2)
    # cover with white wipe circle from center
    p=ease(t/0.45)
    mask=Image.new("L",(W,H),0); md=ImageDraw.Draw(mask)
    r=int(1200*p); md.ellipse([W//2-r,H//2-r,W//2+r,H//2+r],fill=255)
    im=Image.composite(BG.copy(),base,mask); d=ImageDraw.Draw(im)
    # cube spins (squash) and clicks
    spin=ease(t/0.7)
    squash=abs(math.cos(spin*math.pi*2)) if t<0.7 else 1.0
    size=int(520*back(t/0.5)) if t<0.5 else 520 + int(40*math.sin(min(1,(t-0.7)/0.25)*math.pi)) if t>0.7 else 520
    if size>4: paste_logo(im,W//2,H//2-60,size,squash=max(0.05,squash))
    if t>0.7:  # click ring
        q=ease((t-0.7)/0.45); rr=int(300+380*q); a=int(255*(1-q))
        ring=Image.new("RGBA",(W,H),(0,0,0,0)); rd=ImageDraw.Draw(ring)
        rd.ellipse([W//2-rr,H//2-60-rr,W//2+rr,H//2-60+rr],outline=GOLD+(a,),width=14)
        im.paste(ring,(0,0),ring); d=ImageDraw.Draw(im)
        d.text((W//2,H//2+320),"CLICK.",font=f("Bold",80),fill=NAVY,anchor="mm")
    tag(d,"THE 10-SECOND FIX"); timer(d,3.2+t)
    return im

DONE=[tuple(m) for m in SPEC["done"]][:4]
def scene_calm(t):    # 4.4 - 8.2 s (t local 0..3.8)
    im=BG.copy(); d=ImageDraw.Draw(im)
    tag(d,"THE 10-SECOND FIX"); timer(d,4.4+t)
    paste_logo(im,W//2,300,170)
    headline(d,430,SPEC["calm_head"],size=110,hl=len(SPEC["calm_head"])-1)
    for i,(a,b) in enumerate(DONE):
        p=ease((t-0.25-i*0.3)/0.35)
        if p<=0: continue
        y=830+i*165; x=CARD_X+int((1-p)*700)
        card(d,x,y,CARD_W,a,b,check=True)
    if t>1.8:
        p=ease((t-1.8)/0.4)
        d.rounded_rectangle([W//2-230,1540,W//2+230,1650],radius=55,fill=GREEN)
        d.text((W//2,1595),"0 "+SPEC.get("pending_word","pending"),font=f("Bold",50),fill=WHITE,anchor="mm")
        d.text((W//2,1720),SPEC.get("calm_note","Runs by itself. Every day."),font=f("Medium",40),fill=PERI,anchor="mm")
    return im

def scene_end(t):     # 8.2 - 10.5 s (t local 0..2.3)
    im=BG.copy(); d=ImageDraw.Draw(im)
    paste_logo(im,W//2,330,260)
    d.text((W//2,560),"All Digi Hub",font=f("Bold",64),fill=NAVY,anchor="mm")
    # counter card
    y=720
    d.rounded_rectangle([110,y,W-110,y+300],radius=36,fill=NAVY)
    d.text((W//2,y+70),"HOURS SAVED FOR BUSINESSES",font=f("Medium",32),fill=(180,183,240),anchor="mm")
    d.text((W//2,y+175),str(SPEC.get("counter",0)).zfill(4),font=f("Bold",120),fill=GOLD,anchor="mm")
    d.text((W//2,y+258),SPEC.get("counter_note",""),font=f("Regular",30),fill=WHITE,anchor="mm")
    # CTA with pulse
    pul=1+0.04*math.sin(t*2*math.pi*1.6)
    bw,bh=int(760*pul),int(150*pul)
    d.rounded_rectangle([W//2-bw//2,1180-bh//2,W//2+bw//2,1180+bh//2],radius=bh//2,fill=GOLD)
    d.text((W//2,1180),SPEC.get("cta_main","Comment AUTOMATE"),font=f("Bold",int(58*pul)),fill=NAVY,anchor="mm")
    d.text((W//2,1340),SPEC.get("cta1","Tell us your most boring task."),font=f("Medium",42),fill=MUTED,anchor="mm")
    d.text((W//2,1400),SPEC.get("cta2","We'll 10-Second Fix it next."),font=f("Medium",42),fill=PERI,anchor="mm")
    d.text((W//2,1800),"alldigihub.com",font=f("Medium",36),fill=MUTED,anchor="mm")
    return im

SCENES=[("chaos",3.2,scene_chaos),("snap",1.2,scene_snap),("calm",3.8,scene_calm),("end",2.3,scene_end)]

def frame_at(T):
    acc=0
    for name,dur,fn in SCENES:
        if T<acc+dur: return fn(T-acc)
        acc+=dur
    return SCENES[-1][2](SCENES[-1][1])

def sfx(path):
    SR=44100; n=int(SR*10.5); a=np.zeros(n); rng=np.random.default_rng(1)
    def add(t0,sig):
        i=int(t0*SR); m=min(len(sig),n-i); a[i:i+m]+=sig[:m]
    def tone(fq,d,amp=0.3,decay=8):
        t=np.arange(int(d*SR))/SR; return amp*np.sin(2*np.pi*fq*t)*np.exp(-decay*t)
    def noise(d,amp=0.3,decay=30):
        t=np.arange(int(d*SR))/SR; return amp*rng.standard_normal(len(t))*np.exp(-decay*t)
    for i in range(10): add(i*0.26,tone(1200+60*i,0.12,0.18,25))
    t=0.0
    while t<3.2: add(t,noise(0.03,0.12,120)); t+=0.32-0.21*(t/3.2)
    tt=np.arange(int(3.2*SR))/SR; add(0,0.06*np.sin(2*np.pi*(60+20*tt)*tt)*(tt/3.2))
    w=int(0.5*SR); add(3.2,rng.standard_normal(w)*0.2*np.hanning(w))
    add(3.9,noise(0.08,0.6,60)); add(3.9,tone(180,0.3,0.45,15))
    for fq in (523.25,659.25,783.99): add(4.4,tone(fq,1.6,0.12,2.2))
    for i in range(4): add(4.65+i*0.3,tone(880,0.2,0.12,18))
    for k in range(5): add(8.2+k*0.45,tone(110,0.25,0.35,14))
    add(8.2,tone(1046.5,1.2,0.1,3))
    a=a/np.max(np.abs(a))*0.8
    wf=wave.open(path,"wb"); wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes((a*32767).astype(np.int16).tobytes()); wf.close()

if __name__=="__main__":
    if sys.argv[2]=="preview":
        for T in sys.argv[3:]:
            frame_at(float(T)).save(f"preview_{T}.png"); print("preview_"+T+".png")
        sys.exit()
    out=sys.argv[2]; parts=[]
    for name,dur,fn in SCENES:
        part=os.path.join(WORK,name+".mp4"); tmp=os.path.join(WORK,name+".tmp.mp4")
        p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
            "-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p",tmp],stdin=subprocess.PIPE)
        for i in range(int(round(dur*FPS))): p.stdin.write(fn(i/FPS).convert("RGB").tobytes())
        p.stdin.close()
        if p.wait()!=0: sys.exit("ffmpeg failed on "+name)
        os.replace(tmp,part); parts.append(part)
    lst=os.path.join(WORK,"list.txt")
    with open(lst,"w") as fl:
        for pth in parts: fl.write(f"file '{pth}'\n")
    vid=os.path.join(WORK,"video.mp4"); wav=os.path.join(WORK,"sfx.wav"); sfx(wav)
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",lst,"-c","copy",vid],check=True)
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",vid,"-i",wav,"-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",out+".tmp.mp4"],check=True)
    os.replace(out+".tmp.mp4",out); print("saved",out)
