# Posts the staged answer reveal to @jatixquiz when due (run by reveal.yml cron).
import datetime, html, json, os, requests
TOK = os.environ.get("TG_BOT_TOKEN", "")
if not os.path.exists("reveal_pending.json"):
    print("no pending reveal"); raise SystemExit(0)
p = json.load(open("reveal_pending.json"))
if datetime.datetime.fromisoformat(p["due"]) > datetime.datetime.now(datetime.timezone.utc):
    print("not due yet:", p["due"]); raise SystemExit(0)
e = html.escape
msg = (f"✅ <b>Pichle quiz ka answer: {e(p['letter'])}) {e(p['answer'])}</b>\n"
       f"💡 Fact: {e(p['fact'])}\n\nNaya quiz yahan: {p['link']}")
r = requests.post(f"https://api.telegram.org/bot{TOK}/sendMessage",
                  json=dict(chat_id="@jatixquiz", text=msg, parse_mode="HTML"), timeout=30).json()
if r.get("ok"):
    os.remove("reveal_pending.json"); print("reveal posted")
else:
    print("WARN reveal failed:", r.get("description"))
