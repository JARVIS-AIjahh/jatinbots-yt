import asyncio, json, math, os, subprocess, sys, wave
import numpy as np
import edge_tts
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
LAT = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
DEV = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
LANG = {
 "en": dict(voice="en-US-AndrewNeural", font=LAT, hook="QUIZ TIME!", ans="Answer", cta="Follow JatinBots for daily GK", t3=["3","2","1"], wrap=20, rate="+0%"),
 "hi": dict(voice="hi-IN-MadhurNeural", font=DEV, hook="क्विज़ टाइम!", ans="उत्तर", cta="रोज़ क्विज़ के लिए फ़ॉलो करें", t3=["3","2","1"], wrap=18, rate="+0%"),
}
SR = 24000
def ease(t): t=min(max(t,0),1); return 1-(1-t)**3
def pop(t):  # overshoot
    t=min(max(t,0),1); c=1.70158; return 1+(c+1)*(t-1)**3+c*(t-1)**2
F = {}
def font(p, s):
    k=(p,s)
    if k not in F: F[k]=ImageFont.truetype(p, s)
    return F[k]


def draw_text(draw, xy, text, **kw):
    # Preserve Devanagari shaping; select Noto Sans for Latin runs only.
    import re
    face = kw.get("font")
    if getattr(face, "path", None) != DEV or not re.search(r"[A-Za-z]", text):
        return draw.text(xy, text, **kw)
    runs = [(s, font(LAT if re.search(r"[A-Za-z]", s) else DEV, face.size))
            for s in re.split(r"([A-Za-z][A-Za-z0-9]*)", text) if s]
    widths = [draw.textlength(s, font=f) for s, f in runs]
    anchor = kw.pop("anchor", "la")
    x, y = xy
    if anchor[0] == "m": x -= sum(widths)/2
    elif anchor[0] == "r": x -= sum(widths)
    asc, desc = face.getmetrics()
    if anchor[1] == "m": y += (asc-desc)/2
    elif anchor[1] == "a": y += asc
    elif anchor[1] != "s": raise ValueError("Unsupported mixed-script anchor: "+anchor)
    for (s, f), width in zip(runs, widths):
        opts = dict(kw); opts["font"] = f; opts["anchor"] = "ls"
        draw.text((x, y), s, **opts)
        x += width

def wrap(text, n):
    if " " not in text: return [text]
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len((cur+" "+w).strip())>n and cur: lines.append(cur); cur=w
        else: cur=(cur+" "+w).strip()
    lines.append(cur); return lines

async def tts(text, voice, out):
    last = None
    for attempt in range(8):  # edge-tts is flaky (NoAudioReceived): retry with backoff
        try:
            selected_voice = "hi-IN-SwaraNeural" if voice == "hi-IN-MadhurNeural" and attempt >= 2 else voice
            await edge_tts.Communicate(text, selected_voice).save(out)
            if os.path.exists(out) and os.path.getsize(out) > 0:
                return
        except Exception as e:
            last = e
        await asyncio.sleep(4 + attempt * 4)
    raise last or RuntimeError("tts failed")
def to_wav(mp3):
    wav = mp3[:-4]+".wav"
    subprocess.check_call(["ffmpeg","-y","-loglevel","error","-i",mp3,"-ar",str(SR),"-ac","1",wav])
    with wave.open(wav) as w: return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)/32768

def music(dur):
    t = np.arange(int(dur*SR))/SR
    bpm=112; beat=60/bpm
    chords=[(220,261.63,329.63),(174.61,220,261.63),(196,246.94,293.66),(164.81,207.65,246.94)]  # Am F G E-ish
    out=np.zeros_like(t)
    for i,(a,b,c) in enumerate(chords*20):
        s=int(i*beat*2*SR); e=min(int((i+1)*beat*2*SR),len(t))
        if s>=len(t): break
        tt=t[s:e]-t[s]; env=np.minimum(1,tt/0.15)*np.exp(-tt*0.9)*0.8+0.2
        for f in (a,b,c): out[s:e]+=np.sin(2*np.pi*f*tt)*env*0.07+np.sin(2*np.pi*f*2*tt)*env*0.02
        out[s:e]+=np.sin(2*np.pi*(a/2)*tt)*0.10
    # soft kick on each beat, hat on offbeats
    for k in range(int(dur/beat)+1):
        s=int(k*beat*SR); n=int(0.18*SR)
        if s+n>len(t): break
        tt=np.arange(n)/SR; out[s:s+n]+=np.sin(2*np.pi*(120*np.exp(-tt*18)+45)*tt)*np.exp(-tt*14)*0.28
        s2=int((k+0.5)*beat*SR); n2=int(0.04*SR)
        if s2+n2<len(t): out[s2:s2+n2]+=(np.random.RandomState(k).randn(n2))*np.exp(-np.arange(n2)/SR*90)*0.05
    return out
def tick(freq=880, d=0.12):
    tt=np.arange(int(d*SR))/SR; return np.sin(2*np.pi*freq*tt)*np.exp(-tt*25)*0.5
def ding():
    tt=np.arange(int(0.8*SR))/SR
    return (np.sin(2*np.pi*784*tt)+0.6*np.sin(2*np.pi*1175*tt))*np.exp(-tt*5)*0.35
def whoosh(d=0.25):
    n=int(d*SR); x=np.random.RandomState(1).randn(n)*np.hanning(n)*0.12; return np.convolve(x,np.ones(20)/20,'same')

def put(buf, clip, at, g=1.0):
    s=int(at*SR); e=min(s+len(clip),len(buf))
    if s<len(buf): buf[s:e]+=clip[:e-s]*g

def bg(t, ph):
    # animated diagonal gradient
    y=np.linspace(0,1,H)[:,None]; x=np.linspace(0,1,W)[None,:]
    v=(y*0.8+x*0.2+0.15*np.sin(t*0.8+ph))
    r=(30+60*v+25*np.sin(t*0.5)).clip(0,255); g=(20+30*v).clip(0,255); b=(90+120*(1-v)).clip(0,255)
    return np.stack([r,g,b],-1).astype(np.uint8)

BGI={}
def photo(t,total,idx):
    import glob
    fs=sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)),"bgs","*.jpg")))
    f=fs[idx%len(fs)]
    if f not in BGI: BGI[f]=Image.open(f).convert("RGB")
    src=BGI[f]; sw,sh=src.size; z=1.08+0.10*(t/total); bw=sw/z; bh=bw*H/W
    if bh>sh: bh=sh; bw=bh*W/H
    cx=sw/2+(t/total-0.5)*0.25*(sw-bw); cy=sh/2
    im=src.resize((W,H),Image.LANCZOS,box=(cx-bw/2,cy-bh/2,cx+bw/2,cy+bh/2)).convert("RGBA")
    im.alpha_composite(Image.new("RGBA",(W,H),(5,10,30,150)))
    return im.convert("RGB")

def build(q, lang, out, bgidx=0):
    cfg=LANG[lang]; os.makedirs(out,exist_ok=True); fp=cfg["font"]
    letters="ABCD"
    parts = {"q": q["q"][lang], "opts": ", ".join(f"{letters[i]}. {o}" for i,o in enumerate(q["opts"][lang])),
             "ans": f"{cfg['ans']}: {letters[q['correct']]}. {q['opts'][lang][q['correct']]}. {q['fact'][lang]}"}
    aud={}
    for k,v in parts.items():
        mp3=f"{out}/{k}.mp3"; asyncio.run(tts(v,cfg["voice"],mp3)); aud[k]=to_wav(mp3)
    d=lambda k: len(aud[k])/SR
    # timeline
    # Approved Nov14 opening/pacing test: no intro, no dead CTA hold.
    T_hook=0; T_q=0; T_opts=d("q")+0.1; T_cd=T_opts+d("opts")+0.1
    T_rev=T_cd+3.0
    T_cta=max(15.0,T_rev+0.2+d("ans")+0.3); total=T_cta+0.4
    if total>35: raise ValueError("Quiz exceeds approved test duration")
    # audio
    buf=music(total)*0.55
    put(buf,aud["q"],T_q); put(buf,aud["opts"],T_opts); put(buf,aud["ans"],T_rev+0.2)
    for i in range(3): put(buf,tick(880 if i<2 else 1100),T_cd+i)
    put(buf,ding(),T_rev)
    
    buf=np.tanh(buf*1.3)*0.9
    wav=f"{out}/mix.wav"
    with wave.open(wav,"wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((buf*32767).astype(np.int16).tobytes())
    # video
    vid=f"{out}/video_{lang}.mp4"
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",wav,
        "-c:v","libx264","-preset","slow","-crf","17","-pix_fmt","yuv420p","-af","loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000","-c:a","aac","-b:a","192k","-ac","2","-movflags","+faststart","-shortest",vid],stdin=subprocess.PIPE)
    N=int(total*FPS)
    qlines=wrap(q["q"][lang], cfg["wrap"]+4)
    for fi in range(N):
        t=fi/FPS
        # Plain background for every frame, with a short clean loop return.
        im=Image.new("RGB",(W,H),(10,18,35)); d_=ImageDraw.Draw(im,"RGBA")
        loop_end=t>=T_cta
        if loop_end: t=0.0
        # header brand
        draw_text(d_, (W//2,110),"JatinBots",font=font(LAT,56),fill=(250,204,21),anchor="mm")
        d_.rectangle([0,0,int(W*t/total),12],fill=(250,204,21))
        # hook
        if False:
            s=pop((t-T_hook)/0.5); a=int(255*(1-ease((t-(T_q-0.4))/0.5)))
            size=int(130*max(s,0.01))
            if a>0: draw_text(d_, (W//2,H//2),cfg["hook"],font=font(fp,max(size,10)),fill=(255,255,255,a),anchor="mm")
        # question
        if t>=T_q:
            k=1.0; yq=420
            d_.rounded_rectangle([60,yq-60+0,W-60,yq+len(qlines)*95+40],radius=40,fill=(255,255,255,int(40*k)))
            for li,ln in enumerate(qlines):
                draw_text(d_, (W//2,yq+40+li*95),ln,font=font(fp,70),fill=(255,255,255,int(255*k)),anchor="mm",stroke_width=2,stroke_fill=(0,0,20,int(200*k)))
        # options
        if True:
            for i,o in enumerate(q["opts"][lang]):
                st=0; k=1.0
                if k<=0: continue
                y=860+i*200; x0=60+int((1-k)*(W if i%2 else -W))
                correct = i==q["correct"]; revealed = t>=T_rev
                fill=(255,255,255,70); outline=(255,255,255,160)
                if revealed:
                    if correct:
                        pulse=1+0.03*math.sin((t-T_rev)*8); fill=(34,197,94,235); outline=(255,255,255,255)
                    else: fill=(255,255,255,25); outline=(255,255,255,50)
                elif T_cd<=t<T_rev: pass
                grow=0
                if revealed and correct: grow=int(10*math.sin((t-T_rev)*8)+10)
                d_.rounded_rectangle([x0-grow,y-grow,x0+W-120+grow,y+160+grow],radius=36,fill=fill,outline=outline,width=4)
                d_.ellipse([x0+25,y+30,x0+125,y+130],fill=(250,204,21,255))
                draw_text(d_, (x0+75,y+82),letters[i],font=font(LAT,64),fill=(20,20,60),anchor="mm")
                tc=(255,255,255,255) if not revealed or correct else (255,255,255,90)
                draw_text(d_, (x0+160,y+82+(24 if fp==DEV else 0)),o,font=font(fp,64),fill=tc,anchor=("ls" if fp==DEV else "lm"),stroke_width=2,stroke_fill=(0,0,20,160))
                if revealed and correct: draw_text(d_, (x0+W-170,y+82),"✔" if False else "OK",font=font(LAT,56),fill=(255,255,255,255),anchor="mm")
        # Visible fact at reveal: silent viewers must see the correction too.
        if T_rev<=t<T_cta:
            flines=wrap(q["fact"][lang],42 if lang=="en" else 40)
            d_.rounded_rectangle([55,1660,W-55,1890],radius=24,fill=(5,12,30,245))
            for li,ln in enumerate(flines[:3]):
                draw_text(d_, (W//2,1710+li*66),ln,font=font(fp,46),fill=(255,255,255),anchor="mm")
        # countdown
        if T_cd<=t<T_rev:
            idx=int(t-T_cd); frac=(t-T_cd)-idx
            sz=int(260*(1.35-0.35*ease(frac*2))); cx,cy=W//2,1760
            d_.arc([cx-150,cy-150,cx+150,cy+150],-90,-90+360*(1-frac),fill=(250,204,21,255),width=16)
            draw_text(d_, (cx,cy),cfg["t3"][idx],font=font(LAT,min(sz,200)),fill=(255,255,255,255),anchor="mm")
        # reveal flash
        if T_rev<=t<T_rev+0.25:
            d_.rectangle([0,0,W,H],fill=(255,255,255,int(160*(1-(t-T_rev)/0.25))))
        # cta
        if False:
            k=ease((t-T_cta)/0.4)
            d_.rectangle([0,0,W,H],fill=(10,10,40,int(215*k)))
            for li,ln in enumerate(wrap(cfg["cta"],20)):
                draw_text(d_, (W//2,H//2-60+li*110),ln,font=font(fp,int(80*pop((t-T_cta)/0.5))+1),fill=(250,204,21,255),anchor="mm")
            draw_text(d_, (W//2,H//2+200),"@JatinBots",font=font(LAT,70),fill=(255,255,255,255),anchor="mm")
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait(); return vid

if __name__=="__main__":
    qs=json.load(open("quiz.json")); q=qs[int(sys.argv[1]) if len(sys.argv)>1 else 0]
    for l in ("en","hi"): print(build(q,l,f"out/{l}"))
