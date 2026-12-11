# Posts the staged answer reveal to @jatixquiz when due (run by reveal.yml).
import datetime, html, json, os, requests
TOK = os.environ.get("TG_BOT_TOKEN", "")
if not os.path.exists("reveal_pending.json"):
    print("no pending reveal"); raise SystemExit(0)
p = json.load(open("reveal_pending.json"))
if datetime.datetime.fromisoformat(p["due"]) > datetime.datetime.now(datetime.timezone.utc):
    print("not due yet:", p["due"]); raise SystemExit(0)

# Guard: never post an answer that links a video viewers cannot open.
vid = (p.get("link") or "").rstrip("/").split("/")[-1]
if not vid:
    print("HOLD no video id in staged reveal; not posting"); raise SystemExit(0)
try:
    o = requests.get("https://www.youtube.com/oembed",
                     params={"url": f"https://www.youtube.com/watch?v={vid}", "format": "json"},
                     timeout=30)
except Exception as ex:
    print(f"HOLD public check failed for {vid}: {ex}"); raise SystemExit(0)
if o.status_code != 200:
    print(f"HOLD video {vid} is not public (oembed {o.status_code}); reveal stays staged")
    raise SystemExit(0)
print(f"public check ok for {vid}")

e = html.escape
msg = (f"✅ <b>Pichle quiz ka answer: {e(p['letter'])}) {e(p['answer'])}</b>\n"
       f"💡 Fact: {e(p['fact'])}\n\nNaya quiz yahan: {p['link']}")
r = requests.post(f"https://api.telegram.org/bot{TOK}/sendMessage",
                  json=dict(chat_id="@jatixquiz", text=msg, parse_mode="HTML"), timeout=30).json()
if r.get("ok"):
    mid = (r.get("result") or {}).get("message_id")
    os.remove("reveal_pending.json"); print("reveal posted message_id=", mid)
else:
    print("WARN reveal failed:", r.get("description"))
