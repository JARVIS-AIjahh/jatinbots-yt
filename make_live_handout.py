# Builds the Jatix Quiz handout (PDF + PPTX) for a live stream: the questions
# used in the live loop, with answers on a back page. PDF pages are rendered
# with PIL (proper Devanagari shaping, no fpdf line-breaking issues) and saved
# as a single PDF. Ghost mode: brand only, no personal info.
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
bank = json.load(open("quiz_bank.json"))[:n]
L = "ABCD"
os.makedirs("out/handout", exist_ok=True)

DEV = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
LAT = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
LATR = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"
W, H, M = 1240, 1754, 90
NAVY = (18, 24, 64); GOLD = (250, 204, 21); INK = (25, 25, 35)

def F(p, s): return ImageFont.truetype(p, s)

def wrap(d, text, fnt, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=fnt) <= width: cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines or [""]

pages = []
def new_page():
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 150], fill=NAVY)
    d.text((M, 75), "JatinBots Live GK Quiz", font=F(LAT, 56), fill=GOLD, anchor="lm")
    d.text((W - M, 75), "t.me/jatixquiz", font=F(LATR, 34), fill="white", anchor="rm")
    pages.append([img, d, 220])

def put(pg, text, fnt, fill=INK, gap=14):
    lh = fnt.size + 18
    for ln in wrap(pg[1], text, fnt, W - 2 * M):
        if pg[2] + lh > H - 80:
            new_page(); pg = pages[-1]
        pg[1].text((M, pg[2]), ln, font=fnt, fill=fill)
        pg[2] += lh
    pg[2] += gap
    return pg

new_page()
pg = put(pages[-1], "Aaj ke live ke questions - answers last page par hain", F(LATR, 36), (90, 90, 110), gap=28)
qf, of = F(DEV, 44), F(DEV, 38)
for i, q in enumerate(bank, 1):
    pg = put(pg, f"Q{i}. {q['q']['hi']}", qf, NAVY, gap=8)
    for j, o in enumerate(q["opts"]["hi"]):
        pg = put(pg, f"{L[j]})  {o}", of, INK, gap=6)
    pg[2] += 22

new_page()
pg = put(pages[-1], "Answers", F(LAT, 52), NAVY, gap=24)
af = F(DEV, 36)
for i, q in enumerate(bank, 1):
    pg = put(pg, f"Q{i}: {L[q['correct']]}) {q['opts']['hi'][q['correct']]}", af, (0, 120, 60), gap=4)
    pg = put(pg, q["fact"]["hi"], F(DEV, 30), (100, 100, 120), gap=16)

pages[0][0].save("out/handout/jatix-live-quiz.pdf", save_all=True,
                 append_images=[p[0] for p in pages[1:]], resolution=150.0)
print("pdf pages:", len(pages))

from pptx import Presentation
from pptx.util import Inches, Pt
prs = Presentation(); prs.slide_width = Inches(13.33); prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]
def slide():
    s = prs.slides.add_slide(blank)
    return s.shapes.add_textbox(Inches(0.8), Inches(0.8), Inches(11.7), Inches(6)).text_frame
tf = slide(); tf.text = "JatinBots Live GK Quiz"; tf.paragraphs[0].font.size = Pt(44)
p = tf.add_paragraph(); p.text = "Aaj ke live ke questions - answers last slide me"; p.font.size = Pt(24)
for i, q in enumerate(bank, 1):
    tf = slide(); tf.text = f"Q{i}. {q['q']['hi']}"; tf.paragraphs[0].font.size = Pt(32)
    for j, o in enumerate(q["opts"]["hi"]):
        p = tf.add_paragraph(); p.text = f"{L[j]}) {o}"; p.font.size = Pt(26)
tf = slide(); tf.text = "Answers"; tf.paragraphs[0].font.size = Pt(40)
for i, q in enumerate(bank, 1):
    p = tf.add_paragraph(); p.text = f"Q{i}: {L[q['correct']]}) {q['opts']['hi'][q['correct']]}"; p.font.size = Pt(22)
prs.save("out/handout/jatix-live-quiz.pptx")
print("handout built")
