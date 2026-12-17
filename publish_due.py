# Publishes due slots through the YouTube API and posts their quiz, so a cron-first
# upload can never sit Private without its Telegram post and reveal.
#
# Runs from .github/workflows/publish.yml every 10 minutes in the IST daytime window.
# Every action is idempotent against slot_state.json:
#   published_at  set once the video is Public (oembed confirms it)
#   tg_posted     set once the quiz post for that slot went out
# A slot with both set is skipped forever, so the agent path and this path can never
# post the same slot twice.
#
#   python3 publish_due.py --dry-run
#   python3 publish_due.py
import datetime, json, os, subprocess, sys, time, requests

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
START = datetime.date(2026, 10, 19)
BASE = [(8, 45), (14, 45), (20, 45)]
EXCLUDED = {"tl8DZ88n4nA", "fNopHJ6VwH8", "fB47KO9ZoxE", "ku_tWI44VFs", "lQotYuLH3nY"}
STATE = "slot_state.json"


def targets(day):
    out = []
    for i in range(3):
        extra = (day * 11 + 21 + i * 7) % 31
        h, m = BASE[i]
        t = datetime.datetime.combine(START, datetime.time(h, m)) + datetime.timedelta(days=day, minutes=extra)
        out.append((day * 3 + i, t.replace(tzinfo=IST)))
    return out


def load():
    st = json.load(open(STATE))
    return st["slots"] if isinstance(st, dict) and "slots" in st else st


def save(st):
    raw = json.load(open(STATE))
    if isinstance(raw, dict) and "slots" in raw:
        raw["slots"] = st
    else:
        raw = st
    json.dump(raw, open(STATE, "w"), ensure_ascii=False, indent=1, sort_keys=True)


def token():
    r = requests.post("https://oauth2.googleapis.com/token", data=dict(
        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
        refresh_token=os.environ["YT_REFRESH_TOKEN"], grant_type="refresh_token"), timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]


def is_public(vid):
    try:
        r = requests.get("https://www.youtube.com/oembed",
                         params={"url": f"https://www.youtube.com/watch?v={vid}", "format": "json"}, timeout=30)
        return r.status_code == 200
    except Exception:
        return False


def make_public(vid, tok):
    r = requests.put("https://www.googleapis.com/youtube/v3/videos", params={"part": "status"},
                     headers={"Authorization": f"Bearer {tok}"},
                     json={"id": vid, "status": {"privacyStatus": "public"}}, timeout=30)
    if r.status_code >= 300:
        print(f"  publish {vid}: HTTP {r.status_code} {r.text[:200]}")
        return False
    print(f"  publish {vid}: API accepted the privacy change")
    return True


def seo_for(slot):
    path = os.path.join("out", str(slot), "seo.json")
    if os.path.exists(path):
        return path
    staged = os.path.join("staged", f"{slot}.json")
    if os.path.exists(staged):
        os.makedirs(os.path.join("out", str(slot)), exist_ok=True)
        json.dump(json.load(open(staged)), open(path, "w"), ensure_ascii=False, indent=1)
        return path
    print(f"  no staged metadata for slot {slot}; building it")
    subprocess.run([sys.executable, "run.py", str(slot)], check=False)
    if os.path.exists(os.path.join("out", "hi", "seo.json")):
        os.makedirs(os.path.join("out", str(slot)), exist_ok=True)
        json.dump(json.load(open(os.path.join("out", "hi", "seo.json"))), open(path, "w"), ensure_ascii=False, indent=1)
        return path
    return None


def main():
    dry = "--dry-run" in sys.argv
    now = datetime.datetime.now(IST)
    day = (now.date() - START).days
    st = load()
    changed = False

    for slot, target in targets(day):
        e = st.get(str(slot), {})
        vid = e.get("video_id")
        if not vid or e.get("stage") not in ("uploaded", "posted"):
            continue
        if now < target:
            print(f"slot {slot} ({vid}): not due until {target:%H:%M} IST")
            continue
        if vid in EXCLUDED:
            print(f"slot {slot} ({vid}): HARD excluded, never publishing")
            continue

        if not e.get("published_at"):
            if is_public(vid):
                print(f"slot {slot} ({vid}): already Public")
            else:
                print(f"slot {slot} ({vid}): publishing now (target {target:%H:%M})")
                if dry:
                    continue
                if not make_public(vid, token()):
                    continue
                ok = False
                for _ in range(6):
                    if is_public(vid):
                        ok = True
                        break
                    time.sleep(5)
                if not ok:
                    print(f"slot {slot} ({vid}): API said ok but oembed still not public; leaving published_at unset")
                    continue
                print(f"slot {slot} ({vid}): oembed confirms Public")
            if not dry:
                e["published_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
                e["published_by"] = "api"
                changed = True

        if not e.get("tg_posted") and e.get("stage") == "uploaded":
            if seo_for(slot) is None:
                print(f"slot {slot}: no metadata, cannot post the quiz")
                continue
            print(f"slot {slot}: posting the quiz")
            if dry:
                continue
            r = subprocess.run([sys.executable, "post_telegram.py", "--slot", str(slot)],
                               env=dict(os.environ), capture_output=True, text=True)
            print("  " + (r.stdout or "").strip().replace("\n", "\n  "))
            if "posted quiz" in (r.stdout or "") and os.path.exists("reveal_pending.json"):
                e["tg_posted"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
                e["stage"] = "posted"
                e["posted_at"] = e["tg_posted"]
                e.pop("repair", None)
                e.pop("repair_at", None)
                changed = True

    if os.path.exists("reveal_pending.json") and not dry:
        print("reveal pending: running reveal_telegram.py")
        r = subprocess.run([sys.executable, "reveal_telegram.py"], env=dict(os.environ), capture_output=True, text=True)
        print("  " + (r.stdout or "").strip().replace("\n", "\n  "))
        if not os.path.exists("reveal_pending.json"):
            changed = True

    if changed:
        save(st)
        print("slot_state.json updated")
    else:
        print("nothing to change")


if __name__ == "__main__":
    main()
