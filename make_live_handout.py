# Builds the Jatix Quiz handout (PDF + PPTX) for a live stream: the questions
# used in the live loop, with answers on a back page. Ghost mode: brand only.
import json, os, sys
n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
bank = json.load(open("quiz_bank.json"))[:n]
L = "ABCD"
os.makedirs("out/handout", exist_ok=True)

from fpdf import FPDF
DEV = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"
LAT = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"
pdf = FPDF()
pdf.add_font("dev", "", DEV); pdf.add_font("lat", "", LAT)
pdf.add_page()
pdf.set_font("lat", size=22); pdf.cell(0, 14, "JatinBots Live GK Quiz", new_x="LMARGIN", new_y="NEXT")
pdf.set_font("lat", size=12); pdf.cell(0, 8, "Questions from today's live - answers on the last page", new_x="LMARGIN", new_y="NEXT")
pdf.ln(4)
for i, q in enumerate(bank, 1):
    pdf.set_font("dev", size=14)
    pdf.multi_cell(0, 8, f"Q{i}. {q['q']['hi']}", wrapmode="CHAR")
    pdf.set_font("dev", size=12)
    for j, o in enumerate(q["opts"]["hi"]):
        pdf.multi_cell(0, 7, f"    {L[j]}) {o}", wrapmode="CHAR")
    pdf.ln(2)
pdf.add_page()
pdf.set_font("lat", size=16); pdf.cell(0, 12, "Answers", new_x="LMARGIN", new_y="NEXT")
for i, q in enumerate(bank, 1):
    pdf.set_font("dev", size=12)
    pdf.multi_cell(0, 8, f"Q{i}: {L[q['correct']]}) {q['opts']['hi'][q['correct']]} - {q['fact']['hi']}", wrapmode="CHAR")
pdf.output("out/handout/jatix-live-quiz.pdf")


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
