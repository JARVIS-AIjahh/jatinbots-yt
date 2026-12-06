# Weekly GK notes PDF for the Jatix Quiz Telegram channel (@jatixquiz).
# Compiles the previous 7 days' 21 Hindi quiz questions (question + options +
# answer + fact) into one PDF, posts it via the channel bot and pins it.
# Run by weekly_pdf.yml (Monday 09:00 IST, covering the previous Mon-Sun week).
# Zero cost: same apt fonts + Pillow stack as the video pipeline; PIL image
# pages are saved straight into the PDF so Devanagari shaping (libraqm) is
# identical to the Shorts.
import datetime, json, os, re, sys, requests
from PIL import Image, ImageDraw, ImageFont

TOK = os.environ.get("TG_BOT_TOKEN", "")
CHAT = "@jatixquiz"
LAT = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
DEV = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
STATE = "weekly_pdf.json"
PW, PH = 1240, 1754  # A4 @150dpi

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
today = datetime.datetime.now(IST).date()
days = (today - datetime.date(2026, 10, 19)).days
slots = list(range((days - 7) * 3, days * 3))  # previous 7 days, 21 slots
if slots[0] < 0:
    print("before first full week - nothing to do"); sys.exit(0)

bank = json.load(open("quiz_bank.json"))
qs = []
for s in slots:
    q = dict(bank[(s + 3) % len(bank)])
    if q["q"]["en"] == "Which is the longest river in India?":
        q["q"] = dict(q["q"], hi="भारत के भीतर लंबाई के आधार पर सबसे लंबी नदी कौन सी है?")
        q["fact"] = dict(q["fact"], hi="गंगा उत्तराखंड, उत्तर प्रदेश, बिहार, झारखंड और पश्चिम बंगाल से होकर बहती है।")
    qs.append((s, q))

def font(path, size):
    return ImageFont.truetype(path, size)

def runs(text):
    out, cur, lat = [], "", None
    for ch in text:
        is_lat = bool(re.match(r"[A-Za-z0-9@./:%—-]", ch))
        if lat is None or is_lat == lat:
            cur += ch; lat = is_lat
        else:
            out.append((cur, lat)); cur = ch; lat = is_lat
    if cur:
        out.append((cur, lat))
    return out

def mlen(dr, text, f_dev, f_lat):
    return sum(dr.textlength(seg, font=(f_lat if lat else f_dev)) for seg, lat in runs(text))

def mdraw(dr, pos, text, f_dev, f_lat, fill):
    x, y = pos
    for seg, lat in runs(text):
        f = f_lat if lat else f_dev
        dr.text((x, y), seg, font=f, fill=fill)
        x += dr.textlength(seg, font=f)

def wrap(dr, text, f_dev, f_lat, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if mlen(dr, t, f_dev, f_lat) <= width:
            cur = t
        else:
            lines.append(cur); cur = w
    lines.append(cur)
    return lines

week_start = today - datetime.timedelta(days=7)
week_end = today - datetime.timedelta(days=1)
pages = []
per_page = 3
for pi in range(0, len(qs), per_page):
    img = Image.new("RGB", (PW, PH), (255, 255, 255))
    dr = ImageDraw.Draw(img)
    if pi == 0:
        dr.text((PW // 2, 90), "Sawal Setu", font=font(LAT, 58), fill=(20, 20, 60), anchor="mm")
        mdraw(dr, (PW // 2 - mlen(dr, "इस हफ्ते के GK सवाल और उत्तर", font(DEV, 52), font(LAT, 52)) // 2, 139),
              "इस हफ्ते के GK सवाल और उत्तर", font(DEV, 52), font(LAT, 52), (20, 20, 60))
        dr.text((PW // 2, 230), f"{week_start:%d %b} – {week_end:%d %b %Y}", font=font(LAT, 34), fill=(90, 90, 120), anchor="mm")
        dr.line((80, 270, PW - 80, 270), fill=(200, 200, 220), width=3)
        y0 = 310
    else:
        y0 = 70
    bh = (PH - y0 - 70) // per_page
    for bi, (s, q) in enumerate(qs[pi:pi + per_page]):
        y = y0 + bi * bh + 20
        n = pi + bi + 1
        f_q, f_o, f_a = font(DEV, 40), font(DEV, 34), font(DEV, 32)
        f_qL, f_oL, f_aL = font(LAT, 40), font(LAT, 34), font(LAT, 32)
        for ln in wrap(dr, f"प्रश्न {n}. {q['q']['hi']}", f_q, f_qL, PW - 160):
            mdraw(dr, (80, y), ln, f_q, f_qL, (15, 15, 40)); y += 52
        y += 8
        for i, o in enumerate(q["opts"]["hi"]):
            fill = (0, 120, 60) if i == q["correct"] else (40, 40, 60)
            for ln in wrap(dr, f"{'ABCD'[i]}. {o}", f_o, f_oL, PW - 200):
                mdraw(dr, (120, y), ln, f_o, f_oL, fill); y += 46
        y += 6
        for ln in wrap(dr, f"उत्तर: {'ABCD'[q['correct']]}. {q['opts']['hi'][q['correct']]} — {q['fact']['hi']}", f_a, f_aL, PW - 200):
            mdraw(dr, (120, y), ln, f_a, f_aL, (120, 60, 0)); y += 44
        if bi < per_page - 1 and pi + bi + 1 < len(qs):
            dr.line((80, y0 + (bi + 1) * bh, PW - 80, y0 + (bi + 1) * bh), fill=(230, 230, 240), width=2)
    if pi + per_page >= len(qs):
        foot = "रोज़ नया क्विज़: YouTube @JatinBots  |  Telegram t.me/jatixquiz"
        f_f, f_fL = font(DEV, 32), font(LAT, 32)
        mdraw(dr, (PW // 2 - mlen(dr, foot, f_f, f_fL) // 2, PH - 76), foot, f_f, f_fL, (90, 90, 120))
    pages.append(img)

pdf_path = "weekly_gk_notes.pdf"
pages[0].save(pdf_path, "PDF", save_all=True, append_images=pages[1:], resolution=150)
print("PDF built:", len(qs), "questions,", len(pages), "pages")

if not TOK:
    print("no TG_BOT_TOKEN - build only"); sys.exit(0)

old = {}
if os.path.exists(STATE):
    old = json.load(open(STATE))

with open(pdf_path, "rb") as fh:
    r = requests.post(f"https://api.telegram.org/bot{TOK}/sendDocument",
                      data=dict(chat_id=CHAT,
                                caption=f"📚 इस हफ्ते के {len(qs)} GK सवाल + उत्तर (फ्री PDF)\n"
                                        f"रोज़ नया क्विज़ YouTube @JatinBots पर - NOTES कमेंट करके PDF यहीं से लो!",
                                parse_mode="HTML"),
                      files=dict(document=("SawalSetu-Weekly-GK-Notes.pdf", fh, "application/pdf")),
                      timeout=60).json()
if not r.get("ok"):
    print("ERROR sendDocument failed:", r.get("description")); sys.exit(1)
mid = r["result"]["message_id"]
print("PDF posted, message_id", mid)

p = requests.post(f"https://api.telegram.org/bot{TOK}/pinChatMessage",
                  json=dict(chat_id=CHAT, message_id=mid, disable_notification=True), timeout=30).json()
print("pin:", p.get("ok"), p.get("description", ""))
if old.get("message_id") and old["message_id"] != mid:
    u = requests.post(f"https://api.telegram.org/bot{TOK}/unpinChatMessage",
                      json=dict(chat_id=CHAT, message_id=old["message_id"]), timeout=30).json()
    print("unpin old:", u.get("ok"))

json.dump(dict(message_id=mid, week_start=str(week_start), week_end=str(week_end),
               posted_at=datetime.datetime.now(datetime.timezone.utc).isoformat()),
          open(STATE, "w"), ensure_ascii=False, indent=1)
print("state saved")
