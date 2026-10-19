# JatinBots promo shorts: 1/day at the 20:00 IST slot (2 GK + 1 promo per day).
# Original render only (repo bgs, generated synth music, edge-tts) - no copied assets.
# Ghost mode: brand is "JatinBots" only; the contact route is the public business bot
# @AIDuniyaContact_jbot. No personal name/number/mail anywhere.
import asyncio, json, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw
import make_quiz as mq  # reuse: tts, to_wav, music, tick, ding, whoosh, put, photo, font, wrap, SR, W, H, FPS, LAT, DEV

W, H, FPS, SR, LAT, DEV = mq.W, mq.H, mq.FPS, mq.SR, mq.LAT, mq.DEV

# Promo bank: rotated by day count. Only true claims: bots/sites/tools that exist
# (test series, doubt, fee reminder bots; websites; AI tools; this channel's own
# 3-videos-a-day automation). No prices, no promises we can't keep.
PROMOS = [
 dict(id="systems1", lang="hi", voice="hi-IN-MadhurNeural", scenes=[
  dict(tts="Coaching centre chalate ho? Ya apna online business?",
       lines=[("Coaching centre?", 84), ("Online business?", 84)]),
  dict(tts="Hum banate hain Telegram bots: test series, doubt solving, fee reminder. Sab apne aap chalte hain.",
       lines=[("Telegram Bots", 80), ("Test Series \u2022 Doubt Solving", 52), ("Fee Reminder", 52)]),
  dict(tts="Websites aur AI tools bhi, jo chobis ghante kaam karte hain.",
       lines=[("Websites + AI Tools", 76), ("24x7 automatic", 56)]),
  dict(tts="Hamara JatinBots channel hi dekho: roz teen videos, poora automatic.",
       lines=[("Ye channel bhi", 64), ("poora automatic hai", 64), ("Roz 3 videos", 52)]),
  dict(tts="Aisa system banwana ho? Telegram pe message karo: at the rate A I Duniya Contact underscore j bot. Link description me hai.",
       lines=[("Aisa system chahiye?", 60), ("@AIDuniyaContact_jbot", 54), ("Telegram pe message karo", 44)]),
 ]),
]

def seo(promo, vid):
    title = "Automatic system banwana hai? Telegram bots, websites, AI tools #Shorts #Automation #JatinBots"
    desc = ("Hum banate hain: Telegram bots (test series, doubt solving, fee reminder), websites aur AI tools - sab 24x7 automatic.\n\n"
            "Aisa system banwana ho? Telegram pe message karo: @AIDuniyaContact_jbot\n"
            "https://t.me/AIDuniyaContact_jbot\n\n"
            "#Shorts #Automation #TelegramBot #AITools #Coaching #BusinessAutomation #WebsiteDevelopment #JatinBots")
    tags = ["telegram bot", "business automation", "ai tools", "coaching automation", "chatbot hindi",
            "website development", "automation hindi", "telegram bot kaise banaye", "ai automation", "JatinBots"]
    return dict(title=title[:100], description=desc, tags=tags, lang=promo["lang"], video=vid)

def build(promo, out, bgidx=0):
    os.makedirs(out, exist_ok=True)
    voice = promo["voice"]
    aud = []
    import time
    for i, sc in enumerate(promo["scenes"]):
        mp3 = f"{out}/s{i}.mp3"
        last = None
        for attempt in range(6):  # edge-tts flaky windows: retry before giving up
            try:
                asyncio.run(mq.tts(sc["tts"], voice, mp3))
                if os.path.getsize(mp3) > 0: break
            except Exception as e:
                last = e
            time.sleep(3)
        else:
            raise RuntimeError(f"TTS failed for scene {i}: {last}")
        aud.append(mq.to_wav(mp3))
    durs = [len(a)/SR for a in aud]
    gap = 0.55
    starts = [1.2]
    for d in durs[:-1]:
        starts.append(starts[-1] + d + gap)
    total = starts[-1] + durs[-1] + 2.4
    buf = mq.music(total) * 0.5
    for s, a in zip(starts, aud):
        mq.put(buf, a, s)
    mq.put(buf, mq.whoosh(), 0.05)
    for s in starts[1:]:
        mq.put(buf, mq.whoosh(0.2), s - 0.12, 0.7)
    mq.put(buf, mq.ding(), starts[-1] + 0.1)
    buf = np.tanh(buf * 1.3) * 0.9
    wav = f"{out}/mix.wav"
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((buf*32767).astype(np.int16).tobytes())
    vid = f"{out}/promo.mp4"
    p = subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24",
        "-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",wav,
        "-c:v","libx264","-preset","slow","-crf","17","-pix_fmt","yuv420p",
        "-af","loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000","-c:a","aac","-b:a","192k","-ac","2",
        "-movflags","+faststart","-shortest",vid], stdin=subprocess.PIPE)
    N = int(total*FPS)
    Y = (250,204,21); WH = (245,245,250)
    for fi in range(N):
        t = fi/FPS
        im = mq.photo(t, total, bgidx); d_ = ImageDraw.Draw(im, "RGBA")
        d_.text((W//2, 110), "JatinBots", font=mq.font(LAT,56), fill=Y, anchor="mm")
        si = 0
        for k, s in enumerate(starts):
            if t >= s - 0.25: si = k
        sc = promo["scenes"][si]
        rel = t - (starts[si] - 0.25)
        a = min(1.0, rel/0.4)
        block_h = sum(sz*1.45 for _, sz in sc["lines"])
        y0 = H*0.52 - block_h/2
        for txt, sz in sc["lines"]:
            fnt = mq.font(DEV if any('\u0900' <= c <= '\u097F' for c in txt) else LAT, sz)
            col = (*Y, int(255*a)) if txt.startswith("@") else (*WH, int(255*a))
            d_.text((W//2, y0), txt, font=fnt, fill=col, anchor="ma",
                    stroke_width=3, stroke_fill=(0,0,0,int(180*a)))
            y0 += sz*1.45
        for k in range(len(starts)):
            cx = W//2 + (k-(len(starts)-1)/2)*56
            d_.ellipse([cx-10, H-120, cx+10, H-100], fill=(*Y,230) if k==si else (255,255,255,70))
        p.stdin.write(np.asarray(im, dtype=np.uint8).tobytes())
    p.stdin.close(); p.wait()
    meta = seo(promo, vid)
    json.dump(meta, open(f"{out}/seo.json", "w"), ensure_ascii=False, indent=1)
    return vid

if __name__ == "__main__":
    import sys
    idx = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    out = sys.argv[2] if len(sys.argv) > 2 else "out/promo"
    v = build(PROMOS[idx % len(PROMOS)], out, bgidx=idx)
    print("built", v)
