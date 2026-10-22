# Posts the day's quiz to the Jatix Quiz Telegram channel (@jatixquiz) right after
# the Short uploads, and stages the answer reveal (posted 3h later by reveal.yml).
# Fails soft: if the bot is not a channel admin yet, warn and exit 0.
import datetime, glob, html, json, os, sys, requests

TOK = os.environ.get("TG_BOT_TOKEN", "")
CHAT = "@jatixquiz"
L = "ABCD"

def api(method, **kw):
    r = requests.post(f"https://api.telegram.org/bot{TOK}/{method}", json=kw, timeout=30)
    return r.json()

posted = False
for f in glob.glob("out/*/seo.json"):
    seo = json.load(open(f))
    q, vid, lang = seo.get("question"), seo.get("video_id"), seo.get("lang", "en")
    if not q or not vid:
        continue
    link = f"https://www.youtube.com/shorts/{vid}"
    e = html.escape
    opts = "\n".join(f"{['🅰','🅱','🅲','🅳'][i]} {e(o)}" for i, o in enumerate(q["opts"][lang]))
    msg = (f"<b>🎯 JatinBots Daily Quiz</b>\n\n"
           f"❓ {e(q['q'][lang])}\n\n{opts}\n\n"
           f"📺 Short dekho: {link}\n"
           f"🔔 Roz 3 naye quiz - JatinBots YT par subscribe karo!\n\n"
           f"(Answer 3 ghante baad isi channel par reveal hoga ⏳)")
    r = api("sendMessage", chat_id=CHAT, text=msg, parse_mode="HTML", disable_web_page_preview=False)
    if not r.get("ok"):
        print("WARN telegram post failed:", r.get("description")); continue
    posted = True
    due = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)).isoformat()
    json.dump(dict(letter=L[q["correct"]], answer=q["opts"][lang][q["correct"]],
                   fact=q["fact"][lang], link=link, due=due),
              open("reveal_pending.json", "w"), ensure_ascii=False, indent=1)
    print("posted quiz, reveal staged for", due)
if not posted:
    print("nothing posted (bot not admin yet or no new upload)")
