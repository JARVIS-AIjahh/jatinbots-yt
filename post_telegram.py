# Posts one slot's quiz to the Jatix Quiz Telegram channel (@jatixquiz) right after
# that slot's Short uploads, and stages the answer reveal (posted 3h later by the
# reveal dispatch wake).
#
# Only the slot named by --slot is posted. Other out/*/seo.json files in the tree are
# ignored, so keeping two slots' metadata around can never double-post.
#
#   python post_telegram.py --slot 161 --dry-run
#   python post_telegram.py --slot 161
#
# Fails soft: if the bot is not a channel admin yet, warn and exit 0.
import argparse, datetime, html, json, os, sys, requests

ap = argparse.ArgumentParser()
ap.add_argument("--slot", required=True, type=int, help="slot whose out/<slot>/seo.json to post")
ap.add_argument("--dry-run", action="store_true", help="show what would be posted, send nothing")
a = ap.parse_args()

TOK = os.environ.get("TG_BOT_TOKEN", "")
CHAT = "@jatixquiz"
L = "ABCD"

path = os.path.join("out", str(a.slot), "seo.json")
if not os.path.exists(path):
    sys.exit(f"nothing staged for slot {a.slot}: {path} does not exist")
seo = json.load(open(path))
q, vid, lang = seo.get("question"), seo.get("video_id"), seo.get("lang", "en")
if not q or not vid:
    sys.exit(f"slot {a.slot}: {path} has no question or no video_id")

link = f"https://www.youtube.com/shorts/{vid}"
e = html.escape
opts = "\n".join(f"{['🅰','🅱','🅲','🅳'][i]} {e(o)}" for i, o in enumerate(q["opts"][lang]))
msg = (f"<b>🎯 JatinBots Daily Quiz</b>\n\n"
       f"❓ {e(q['q'][lang])}\n\n{opts}\n\n"
       f"📺 Short dekho: {link}\n"
       f"🔔 Roz 3 naye quiz - JatinBots YT par subscribe karo!\n\n"
       f"(Answer 3 ghante baad isi channel par reveal hoga ⏳)")

if a.dry_run:
    print(f"dry-run: slot {a.slot} -> {path} (video {vid})")
    print(f"dry-run: would post to {CHAT}:")
    print(msg)
    sys.exit(0)

if not TOK:
    sys.exit("TG_BOT_TOKEN is not set")

def api(method, **kw):
    r = requests.post(f"https://api.telegram.org/bot{TOK}/{method}", json=kw, timeout=30)
    return r.json()

r = api("sendMessage", chat_id=CHAT, text=msg, parse_mode="HTML", disable_web_page_preview=False)
if not r.get("ok"):
    print("WARN telegram post failed:", r.get("description"))
    sys.exit(0)
due = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)).isoformat()
json.dump(dict(letter=L[q["correct"]], answer=q["opts"][lang][q["correct"]],
               fact=q["fact"][lang], link=link, due=due),
          open("reveal_pending.json", "w"), ensure_ascii=False, indent=1)
print(f"posted quiz for slot {a.slot} (video {vid}), reveal staged for {due}")
