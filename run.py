# JatinBots quiz shorts: 3 runs/day (08:00, 14:00, 20:00 IST). Each run renders ONE short:
# a global slot counter picks the question. Channel Shorts default to approved Hindi GK/GS.
# Uploads stay Private (unaudited API); the daily Studio checks flip them Public automatically.
import datetime, json, os, sys
import make_quiz as mq
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
now = datetime.datetime.now(IST)
days = (now.date() - datetime.date(2026, 10, 19)).days
slot_of_day = 0 if now.hour < 12 else (1 if now.hour < 17 else 2)
slot = days * 3 + slot_of_day
if len(sys.argv) > 1: slot = int(sys.argv[1])
if slot < 0:
    print("before 3/day launch (2026-10-19) - nothing to do"); sys.exit(0)
# 20:00 slot = daily promo, but only once Jatin approves the promo (PROMO_LIVE=1 in workflow env).
if slot_of_day == 2 and os.environ.get("PROMO_LIVE") == "1" and len(sys.argv) <= 1:
    import make_promo as mp
    promo = mp.PROMOS[days % len(mp.PROMOS)]
    vid = mp.build(promo, "out/promo", bgidx=slot)
    print("built promo", vid); sys.exit(0)
bank = json.load(open("quiz_bank.json"))
q = bank[(slot + 3) % len(bank)]  # +3: bank[0..2] already aired Oct 16-18 under the old scheme
# Channel Shorts: Hindi GK/GS approved Oct29; separate EN live requests do not change this.
lang = "hi"
if len(sys.argv) > 2: lang = sys.argv[2]
# Clarify the Indian-stretch criterion, not total international river length.
if q["q"]["en"] == "Which is the longest river in India?":
    q["q"]["en"] = "Which river has the longest stretch within India?"
    q["q"]["hi"] = "भारत के भीतर लंबाई के आधार पर सबसे लंबी नदी कौन सी है?"
    q["fact"]["en"] = "The Ganga flows through Uttarakhand, Uttar Pradesh, Bihar, Jharkhand and West Bengal."
    q["fact"]["hi"] = "गंगा उत्तराखंड, उत्तर प्रदेश, बिहार, झारखंड और पश्चिम बंगाल से होकर बहती है।"
letters = "ABCD"


def seo(lang, vid):
    opts = "\n".join(f"{letters[i]}. {o}" for i, o in enumerate(q["opts"][lang]))
    if lang == "en":
        title = f"Quiz: {q['q']['en']} | Daily GK Challenge #Shorts #GK #Quiz"
        desc = (f"{q['q']['en']}\n\n{opts}\n\nAnswer: {letters[q['correct']]}. {q['opts']['en'][q['correct']]}\n{q['fact']['en']}\n\n"
                "New GK quiz every day - subscribe and test yourself in the comments!\n"
                "📲 Roz free GK quiz Telegram par: https://t.me/jatixquiz\n\n"
                "#Shorts #GK #Quiz #GeneralKnowledge #GKQuiz #DailyGK #CompetitiveExams #UPSC #SSC #CurrentAffairs #Facts #IndiaGK #Trivia #JatinBots")
        tags = ["gk", "gk quiz", "general knowledge", "daily gk", "gk questions", "gk shorts", "quiz shorts",
                "competitive exam gk", "ssc gk", "upsc gk", "current affairs", "india gk", "trivia", "facts shorts", "JatinBots"]
    else:
        title = f"क्विज़: {q['q']['hi']} | रोज़ GK Challenge #Shorts #GK #Quiz"
        desc = (f"{q['q']['hi']}\n\n{opts}\n\nउत्तर: {letters[q['correct']]}. {q['opts']['hi'][q['correct']]}\n{q['fact']['hi']}\n\n"
                "रोज़ नया GK क्विज़ - सब्सक्राइब करें और कमेंट में अपना स्कोर बताएं!\n"
                "📲 Roz free GK quiz Telegram par: https://t.me/jatixquiz\n\n"
                "#Shorts #GK #Quiz #GKinHindi #HindiGK #सामान्यज्ञान #DailyGK #CompetitiveExams #UPSC #SSC #CurrentAffairs #Facts #JatinBots")
        tags = ["gk in hindi", "hindi gk", "hindi quiz", "gk quiz hindi", "सामान्य ज्ञान", "रोज़ GK", "gk shorts",
                "competitive exam gk", "ssc gk hindi", "upsc gk", "current affairs hindi", "india gk", "quiz shorts", "facts hindi", "JatinBots"]
    tags = tags + [f"slot{slot}"]  # recovery marker for slot_state.py; video tags are public metadata, this label is deterministic and nonsensitive
    return dict(title=title[:100], description=desc, tags=tags, lang=lang, video=vid, question=q)


out = f"out/{lang}"
try:
    import make_quiz_v3 as mq3
    vid = mq3.build(q, lang, out, bgidx=slot)
    _r = "v3"
except Exception as _e:
    print("::warning::v3 renderer failed, falling back to old renderer: %r" % (_e,))
    vid = mq.build(q, lang, out, bgidx=slot)
    _r = "fallback_old:%r" % (_e,)
try:
    os.makedirs(os.path.join(out, lang), exist_ok=True)
    open(os.path.join(out, lang, "renderer.txt"), "w").write(_r)
except Exception:
    pass
meta = seo(lang, vid)
json.dump(meta, open(f"{out}/seo.json", "w"), ensure_ascii=False, indent=1)
print("built", vid, meta["title"])
