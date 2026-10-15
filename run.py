# Daily JatinBots quiz short: pick question + language by date, render, write SEO, upload (private until API audit).
import datetime, json, os, sys
import make_quiz as mq
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
today = datetime.datetime.now(IST).date()
n = (today - datetime.date(2026, 10, 16)).days
if len(sys.argv) > 1: n = int(sys.argv[1])
bank = json.load(open("quiz_bank.json"))
q = bank[n % len(bank)]
lang = "en" if n % 2 == 0 else "hi"
out = f"out/{lang}"
vid = mq.build(q, lang, out, bgidx=n)
letters = "ABCD"
opts = "\n".join(f"{letters[i]}. {o}" for i, o in enumerate(q["opts"][lang]))
if lang == "en":
    title = f"Quiz: {q['q']['en']} | GK in 30 seconds #Shorts"
    desc = (f"{q['q']['en']}\n\n{opts}\n\nAnswer: {letters[q['correct']]}. {q['opts']['en'][q['correct']]}\n{q['fact']['en']}\n\n"
            "Daily GK quiz shorts by JatinBots. Follow for a new question every day.\n"
            "Try our Telegram bots: @TestSeries_jbot, @StudyNotes_jbot, @DailyGK_jbot\n\n"
            "#GK #Quiz #GeneralKnowledge #Shorts #JatinBots")
    tags = ["GK quiz", "general knowledge", "daily quiz", "GK in English", "quiz shorts", "competitive exam GK", "JatinBots", "India GK", "trivia"]
else:
    title = f"क्विज़: {q['q']['hi']} | रोज़ GK #Shorts"
    desc = (f"{q['q']['hi']}\n\n{opts}\n\nउत्तर: {letters[q['correct']]}. {q['opts']['hi'][q['correct']]}\n{q['fact']['hi']}\n\n"
            "JatinBots के रोज़ GK क्विज़ शॉर्ट्स। हर दिन नया सवाल, फ़ॉलो करें।\n"
            "हमारे Telegram bots: @TestSeries_jbot, @StudyNotes_jbot, @DailyGK_jbot\n\n"
            "#GK #Quiz #हिंदी #Shorts #JatinBots")
    tags = ["GK quiz Hindi", "सामान्य ज्ञान", "रोज़ GK", "हिंदी क्विज़", "GK in Hindi", "competitive exam GK", "JatinBots", "India GK", "quiz shorts"]
json.dump(dict(title=title[:100], description=desc, tags=tags, lang=lang, video=vid), open(f"{out}/seo.json", "w"), ensure_ascii=False, indent=1)
print("built", vid, title)
