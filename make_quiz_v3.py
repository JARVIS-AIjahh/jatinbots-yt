import asyncio, json, math, os, subprocess, wave, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import make_quiz as M
from make_quiz import W,H,FPS,SR,DEV,LAT,font,draw_text,wrap,to_wav,music,tick,ding,put,ease,pop
import edge_tts
VOICE="hi-IN-SwaraNeural"
async def tts2(text,out,rate="+8%",pitch="+0Hz"):
    for a in range(8):
        try:
            await edge_tts.Communicate(text,VOICE,rate=rate,pitch=pitch).save(out)
            if os.path.getsize(out)>0: return
        except Exception as e: last=e
        await asyncio.sleep(3+a*3)
    raise RuntimeError("tts")
COL=[(59,130,246),(236,72,153),(245,158,11),(139,92,246)]
def bgframe(t,total):
    y=np.linspace(0,1,H)[:,None]; x=np.linspace(0,1,W)[None,:]
    v=y*0.9+0.1*np.sin(t*0.6+x*3)
    r=(14+34*v).clip(0,255); g=(10+14*v).clip(0,255); b=(40+70*(1-v)+20*np.sin(t*0.5)).clip(0,255)
    base=np.stack([r*np.ones_like(x),g*np.ones_like(x),b*np.ones_like(x)],-1).astype(np.uint8)
    im=Image.fromarray(base)
    ov=Image.new("RGBA",(W//4,H//4),(0,0,0,0)); d=ImageDraw.Draw(ov)
    rs=random.Random(7)
    for i in range(9):
        cx=(rs.random()*W+60*math.sin(t*0.5+i))/4; cy=(rs.random()*H+80*math.cos(t*0.4+i*2))/4; rad=rs.randint(140,320)/4
        c=COL[i%4]; d.ellipse([cx-rad,cy-rad,cx+rad,cy+rad],fill=c+(26,))
    ov=ov.filter(ImageFilter.GaussianBlur(15)).resize((W,H),Image.BILINEAR)
    im=im.convert("RGBA"); im.alpha_composite(ov); return im
def build(q,lang,out,bgidx=0):
    if lang!="hi": raise ValueError("v3 renderer is Hindi only")
    q=dict(q); q['q']=q['q']['hi']; q['opts']=q['opts']['hi']; q['fact']=q['fact']['hi']
    os.makedirs(out,exist_ok=True)
    L="ABCD"
    parts={"hook":"रुको! बताओ?","q":q["q"],"opts":", ".join(f"{L[i]}. {o}" for i,o in enumerate(q["opts"])),
           "ans":f"सही जवाब {L[q['correct']]}, {q['opts'][q['correct']]}! {q['fact']}"}
    aud={}
    for k,v in parts.items():
        mp=f"{out}/{k}.mp3"
        if not os.path.exists(mp): asyncio.run(tts2(v,mp,rate="+12%" if k!="ans" else "+8%"))
        aud[k]=to_wav(mp)
    d=lambda k:len(aud[k])/SR
    T_q=0.0; T_hookend=d("hook")+0.1
    T_qs=T_hookend; T_show=T_qs+d("q")*0.55; T_opts=T_qs+d("q")+0.1
    T_cd=T_opts+d("opts")+0.1; T_rev=T_cd+2.0
    end=T_rev+0.2+d("ans")+0.5; total=end
    buf=music(total)*0.35
    put(buf,aud["hook"],0.0,1.25); put(buf,aud["q"],T_qs,1.2); put(buf,aud["opts"],T_opts,1.2)
    put(buf,tick(880),T_cd); put(buf,tick(1175),T_cd+1.0); put(buf,ding(),T_rev); put(buf,aud["ans"],T_rev+0.2,1.2)
    buf=np.tanh(buf*1.3)*0.9
    wav=f"{out}/mix.wav"
    with wave.open(wav,"wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((buf*32767).astype(np.int16).tobytes())
    vid=f"{out}/video_hi.mp4"
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",wav,
      "-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-af","loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000","-c:a","aac","-b:a","192k","-ac","2","-movflags","+faststart","-shortest",vid],stdin=subprocess.PIPE)
    ql=wrap(q["q"],17)
    if len(ql)>3: ql=wrap(q["q"],22)
    if len(ql)>4: raise ValueError("question too long for v3 layout")
    N=int(total*FPS)
    global CTX
    CTX=dict(q=q,ql=ql,total=total,T_hookend=T_hookend,T_opts=T_opts,T_show=T_show,T_cd=T_cd,T_rev=T_rev,L=L)
    p.stdin.close(); p.wait()
    import multiprocessing as mp_
    os.makedirs(out+"/fr",exist_ok=True); CTX["out"]=out
    with mp_.Pool(min(8,os.cpu_count() or 2)) as pool: pool.map(render,range(N),chunksize=20)
    if total>35: raise ValueError("v3 video too long")
    subprocess.check_call(["ffmpeg","-y","-loglevel","error","-framerate",str(FPS),"-i",out+"/fr/%05d.jpg","-i",wav,"-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-af","loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000","-c:a","aac","-b:a","192k","-ac","2","-movflags","+faststart","-shortest",vid])
    import shutil; shutil.rmtree(out+"/fr",ignore_errors=True)
    return vid
def render(fi):
    q=CTX["q"];ql=CTX["ql"];total=CTX["total"];T_hookend=CTX["T_hookend"];T_opts=CTX["T_opts"];T_show=CTX["T_show"];T_cd=CTX["T_cd"];T_rev=CTX["T_rev"];L=CTX["L"]
    if True:
        t=fi/FPS
        im=bgframe(t,total).convert("RGB"); dr=ImageDraw.Draw(im,"RGBA")
        # brand + progress
        draw_text(dr,(W//2,100),"JatinBots",font=font(LAT,54),fill=(250,204,21),anchor="mm")
        dr.rounded_rectangle([60,150,W-60,162],radius=6,fill=(255,255,255,40)); dr.rounded_rectangle([60,150,60+int((W-120)*t/total),162],radius=6,fill=(250,204,21))
        # question card (slides in with pop)
        k=pop(min(t/0.4,1)); sc=0.6+0.4*min(k,1.05)
        qh=len(ql)*(100 if len(ql)<=3 else 86)+80; qy=200
        OPT_STEP=195 if len(ql)<=2 else (175 if len(ql)==3 else 160)
        OPT_H=150 if len(ql)<=2 else (145 if len(ql)==3 else 135)
        BAND=qy+qh+70+3*OPT_STEP+OPT_H+65
        dr.rounded_rectangle([50,qy+10,W-50,qy+qh+14],radius=48,fill=(0,0,0,90))
        dr.rounded_rectangle([50,qy,W-50,qy+qh],radius=48,fill=(30,38,78,235),outline=(250,204,21,200),width=5)
        for li,ln in enumerate(ql): draw_text(dr,(W//2,qy+qh//2+(li-(len(ql)-1)/2)*(100 if len(ql)<=3 else 86)),ln,font=font(DEV,76 if len(ql)<=3 else 62),fill=(255,255,255),anchor="mm",stroke_width=2,stroke_fill=(0,0,30))
        # hook phase
        if t<T_hookend:
            s=pop(min(t/0.3,1)); a=255
            sz=int(110*max(s,0.2))
            dr.rounded_rectangle([60,820,W-60,1220],radius=60,fill=(250,204,21,255))
            draw_text(dr,(W//2,940),"रुको!",font=font(DEV,max(int(sz*1.5),10)),fill=(20,20,50),anchor="mm")
            draw_text(dr,(W//2,1110),"सही बताओ तो जानें!",font=font(DEV,int(80*max(s,0.2))),fill=(20,20,50),anchor="mm")
        # options
        if t>=T_show:
            for i,o in enumerate(q["opts"]):
                st=T_show+i*0.12; kk=ease((t-st)/0.35)
                if kk<=0: continue
                y=qy+qh+70+i*OPT_STEP; x0=60+int((1-kk)*(W if i%2 else -W))
                rev=t>=T_rev; corr=i==q["correct"]
                fill=(255,255,255,55); oc=(255,255,255,140)
                if rev: fill,oc=((34,197,94,240),(255,255,255,255)) if corr else ((255,255,255,18),(255,255,255,40))
                gr=int(8+8*math.sin((t-T_rev)*9)) if rev and corr else 0
                dr.rounded_rectangle([x0-gr,y-gr,x0+W-120+gr,y+OPT_H+gr],radius=40,fill=fill,outline=oc,width=4)
                dr.ellipse([x0+22,y+OPT_H//2-55,x0+132,y+OPT_H//2+55],fill=COL[i]+(255,))
                draw_text(dr,(x0+77,y+OPT_H//2),L[i],font=font(LAT,66),fill=(255,255,255),anchor="mm")
                tc=(255,255,255,255) if not rev or corr else (255,255,255,90)
                osz=68
                while dr.textlength(o,font=font(DEV,osz))>W-120-175-170 and osz>36: osz-=4
                draw_text(dr,(x0+175,y+OPT_H//2+26*osz//68),o,font=font(DEV,osz),fill=tc,anchor="ls",stroke_width=2,stroke_fill=(0,0,30,160))
                if rev and corr: draw_text(dr,(x0+W-190,y+OPT_H//2),"सही!",font=font(DEV,60),fill=(255,255,255),anchor="mm")
        # comment prompt
        if T_show<=t<T_cd:
            dr.rounded_rectangle([120,BAND,W-120,BAND+100],radius=50,fill=(250,204,21,255))
            draw_text(dr,(W//2,BAND+52),"कमेंट में जवाब लिखो!",font=font(DEV,56),fill=(20,20,50),anchor="mm")
        # 2-second countdown with bar
        if T_cd<=t<T_rev:
            f=(t-T_cd)/2.0; idx=int(t-T_cd)
            dr.rounded_rectangle([120,BAND+140,W-120,BAND+170],radius=15,fill=(255,255,255,50)); dr.rounded_rectangle([120,BAND+140,120+int((W-240)*(1-f)),BAND+170],radius=15,fill=(239,68,68))
            frac=(t-T_cd)-idx; sz=int(200*(1.3-0.3*ease(frac*2)))
            draw_text(dr,(W//2,BAND+60),str(2-idx),font=font(LAT,sz+60),fill=(255,255,255),anchor="mm",stroke_width=3,stroke_fill=(239,68,68))
        # reveal
        if T_rev<=t:
            if t<T_rev+0.25: dr.rectangle([0,0,W,H],fill=(255,255,255,int(150*(1-(t-T_rev)/0.25))))
            rs=random.Random(3)
            for i in range(60):
                bx=rs.random()*W; sp=300+rs.random()*500; by=-50+((t-T_rev)*sp+rs.random()*400)%(H+100)
                if t-T_rev<2.0: dr.rectangle([bx,by,bx+14,by+22],fill=COL[i%4]+(230,))
            fl=wrap(q["fact"],34)
            fy=BAND; dr.rounded_rectangle([55,fy,W-55,fy+210],radius=34,fill=(5,12,30,245),outline=(34,197,94,255),width=4)
            for li,ln in enumerate(fl[:3]): draw_text(dr,(W//2,fy+55+li*62),ln,font=font(DEV,46),fill=(255,255,255),anchor="mm")
        im.convert("RGB").save(f"{CTX['out']}/fr/{fi:05d}.jpg",quality=95)
