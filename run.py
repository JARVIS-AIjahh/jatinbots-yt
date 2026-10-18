# Daily JatinBots quiz shorts: one question per date, rendered in BOTH English and Hindi, uploaded.
# Uploads stay Private (unaudited API); the daily Studio check flips them Public automatically.
import datetime, json, os, sys
import make_quiz as mq
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
today = datetime.datetime.now(IST).date()
n = (today - datetime.date(2026, 10, 16)).days
if len(sys.argv) > 1: n = int(sys.argv[1])
only_lang = sys.argv[2] if len(sys.argv) > 2 else None
bank = json.load(open("quiz_bank.json"))
q = bank[n % len(bank)]
letters = "ABCD"

def seo(lang, vid):
    opts = "\n".join(f"{letters[i]}. {o}" for i, o in enumerate(q["opts"][lang]))
    if lang == "en":
        title = f"Quiz: {q['q']['en']} | Daily GK Challenge #Shorts #GK #Quiz"
        desc = (f"{q['q']['en']}\n\n{opts}\n\nAnswer: {letters[q['correct']]}. {q['opts']['en'][q['correct']]}\n{q['fact']['en']}\n\n"
                "New GK quiz every day - subscribe and test yourself in the comments!\n"
                "Try our Telegram bots: @TestSeries_jbot, @StudyNotes_jbot, @DailyGK_jbot\n\n"
                "#Shorts #GK #Quiz #GeneralKnowledge #GKQuiz #DailyGK #CompetitiveExams #UPSC #SSC #CurrentAffairs #Facts #IndiaGK #Trivia #JatinBots")
        tags = ["gk", "gk quiz", "general knowledge", "daily gk", "gk questions", "gk shorts", "quiz shorts",
                "competitive exam gk", "ssc gk", "upsc gk", "current affairs", "india gk", "trivia", "facts shorts", "JatinBots"]
    else:
        title = f"क्विज़: {q['q']['hi']} | रोज़ GK Challenge #Shorts #GK #Quiz"
        desc = (f"{q['q']['hi']}\n\n{opts}\n\nउत्तर: {letters[q['correct']]}. {q['opts']['hi'][q['correct']]}\n{q['fact']['hi']}\n\n"
                "रोज़ नया GK क्विज़ - सब्सक्राइब करें और कमेंट में अपना स्कोर बताएं!\n"
                "हमारे Telegram bots: @TestSeries_jbot, @StudyNotes_jbot, @DailyGK_jbot\n\n"
                "#Shorts #GK #Quiz #GKinHindi #HindiGK #सामान्यज्ञान #DailyGK #CompetitiveExams #UPSC #SSC #CurrentAffairs #Facts #JatinBots")
        tags = ["gk in hindi", "hindi gk", "hindi quiz", "gk quiz hindi", "सामान्य ज्ञान", "रोज़ GK", "gk shorts",
                "competitive exam gk", "ssc gk hindi", "upsc gk", "current affairs hindi", "india gk", "quiz shorts", "facts hindi", "JatinBots"]
    return dict(title=title[:100], description=desc, tags=tags, lang=lang, video=vid)

langs = ("en", "hi") if only_lang is None else (only_lang,)
for i, lang in enumerate(langs):
    out = f"out/{lang}"
    vid = mq.build(q, lang, out, bgidx=n + i)
    meta = seo(lang, vid)
    json.dump(meta, open(f"{out}/seo.json", "w"), ensure_ascii=False, indent=1)
    print("built", vid, meta["title"])
