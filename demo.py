# Weekly JatinBots demo short: rotating topic, realistic photo backgrounds, Ken-Burns, Andrew voice. Writes out/demo/seo.json.
import asyncio, datetime, glob, json, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import make_quiz as mq
W, H, FPS, SR = mq.W, mq.H, mq.FPS, mq.SR
LAT = mq.LAT
TOPICS = [
 dict(name="Quiz Bot", bg=0, head="Telegram Quiz Bot", pts=["Mock tests inside Telegram", "Instant score and answers", "Perfect for coaching centres"], bot="@TestSeries_jbot",
      vo="Meet our Test Series bot. Students take mock tests right inside Telegram and get instant scores. Perfect for coaching centres."),
 dict(name="Study Notes Bot", bg=4, head="Study Notes Bot", pts=["Notes on demand", "Organised by subject", "Share with your whole class"], bot="@StudyNotes_jbot",
      vo="Meet our Study Notes bot. Students get organised notes on demand, by subject, right in Telegram."),
 dict(name="Daily GK Bot", bg=1, head="Daily GK Bot", pts=["A new fact every day", "Great for exam prep", "Free to use"], bot="@DailyGK_jbot",
      vo="Meet our Daily G K bot. A new general knowledge fact every day, free, and great for exam preparation."),
 dict(name="Websites", bg=2, head="Business Websites", pts=["Clean and fast design", "Works on every phone", "Built to bring clients"], bot=None,
      vo="We build clean, fast websites that work on every phone and help your business win clients."),
 dict(name="Automation", bg=3, head="Automation", pts=["Replace manual work", "Daily reports and posts", "Runs on its own"], bot=None,
      vo="We automate the boring work. Daily posts, reports and replies, running on their own, so you save hours every day."),
]
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
n = (datetime.datetime.now(IST).date() - datetime.date(2026, 10, 18)).days // 7
if len(sys.argv) > 1: n = int(sys.argv[1])
T = TOPICS[n % len(TOPICS)]
out = "out/demo"; os.makedirs(out, exist_ok=True)
CTA = "Your idea, our development. Follow JatinBots."
mp3 = f"{out}/vo.mp3"; asyncio.run(mq.tts(T["vo"] + " " + CTA, "en-US-AndrewNeural", mp3)); a = mq.to_wav(mp3)
total = len(a) / SR + 1.6
buf = np.zeros(int(total * SR), dtype=np.float32)
t_ = np.arange(len(buf)) / SR
for i, c in enumerate([(196, 246.94, 293.66), (220, 261.63, 329.63), (174.61, 220, 261.63), (196, 246.94, 293.66)] * 12):
    s = int(i * 4 * SR); e = min(int((i + 1) * 4 * SR), len(buf))
    if s >= len(buf): break
    tt = t_[s:e] - t_[s]; env = np.minimum(1, tt / 1.2) * np.minimum(1, (4 - tt) / 1.0)
    for fr in c: buf[s:e] += np.sin(2 * np.pi * fr * tt) * env * 0.05
mq.put(buf, a, 0.5); buf = np.tanh(buf * 1.2) * 0.9
wav = f"{out}/mix.wav"
with wave.open(wav, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((buf * 32767).astype(np.int16).tobytes())
vid = f"{out}/video_demo.mp4"
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
    "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-movflags", "+faststart", "-shortest", vid], stdin=subprocess.PIPE)
f_ = lambda s: ImageFont.truetype(LAT, s)
def txt(d, xy, s, fnt, fill=(255, 255, 255, 255), anchor="mm"):
    d.text((xy[0] + 3, xy[1] + 4), s, font=fnt, fill=(0, 0, 0, 150), anchor=anchor); d.text(xy, s, font=fnt, fill=fill, anchor=anchor)
for fi in range(int(total * FPS)):
    t = fi / FPS
    im = mq.photo(t, total, T["bg"]).convert("RGBA")
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    ta = mq.ease((t - 0.3) / 0.6); dy = int((1 - ta) * 40)
    txt(d, (W // 2, 330 + dy), "JatinBots", f_(60), fill=(250, 204, 21, 255))
    txt(d, (W // 2, 520 + dy), T["head"], f_(96))
    d.rectangle([W // 2 - 120, 610 + dy, W // 2 + 120, 616 + dy], fill=(250, 204, 21, 255))
    for j, s in enumerate(T["pts"]):
        a_ = mq.ease((t - 1.2 - j * 1.2) / 0.5); y = 1060 + j * 150 + int((1 - a_) * 30)
        d.rounded_rectangle([90, y, W - 90, y + 110], radius=24, fill=(8, 15, 35, int(190 * a_)))
        d.rectangle([90, y, 100, y + 110], fill=(250, 204, 21, int(255 * a_)))
        d.text((140, y + 55), s, font=f_(46), fill=(255, 255, 255, int(255 * a_)), anchor="lm")
    if T["bot"]:
        b_ = mq.ease((t - 4.8) / 0.6)
        d.rounded_rectangle([140, 1580, W - 140, 1690], radius=55, fill=(250, 204, 21, int(255 * b_)))
        d.text((W // 2, 1635), "Try it: " + T["bot"], font=f_(46), fill=(15, 23, 42, int(255 * b_)), anchor="mm")
    L.putalpha(L.getchannel("A").point(lambda v: int(v * min(1, ta + 0.0)))) if False else None
    im.alpha_composite(L)
    fade = min(mq.ease(t / 0.5), 1 - mq.ease((t - (total - 0.5)) / 0.5))
    im.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * (1 - fade)))))
    p.stdin.write(im.convert("RGB").tobytes())
p.stdin.close(); p.wait()
title = f"{T['head']} by JatinBots | Telegram Bots, Websites, Automation #Shorts"
desc = (f"{T['vo']}\n\n" + ("Try it on Telegram: " + T["bot"] + "\n\n" if T["bot"] else "") +
        "JatinBots builds Telegram bots, websites and automation.\nAapka idea, hamari development - Telegram bots, websites aur automation, sab ek jagah.\n\n"
        "Our bots: @TestSeries_jbot, @StudyNotes_jbot, @DailyGK_jbot\n\n#TelegramBot #Automation #WebDevelopment #JatinBots #Shorts")
tags = ["JatinBots", "Telegram bot", "custom Telegram bot", "bot development", "website development", "business automation", "chatbot", "no code automation", T["name"]]
json.dump(dict(title=title[:100], description=desc, tags=tags, lang="en", video=vid), open(f"{out}/seo.json", "w"), indent=1)
print("built", vid, title)

