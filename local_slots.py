# Local slot runner for days when GitHub Actions cannot run (billing outage, quota, outage).
#
# It does the part of daily.yml that can happen on this machine: build each of today's three
# quiz Shorts and stage the metadata the upload step needs. It does NOT upload, publish, post
# or pin - those stay in the agent's Studio path, because the browser step needs a signed-in
# Studio session and the public flip needs the visibility checks.
#
#   python3 local_slots.py --dry-run          # plan only, builds nothing
#   python3 local_slots.py                    # build every slot that has no video_id yet
#   python3 local_slots.py --slot 169         # build one slot
#   python3 local_slots.py --force            # rebuild even if slot_state already has a video_id
#
# After it runs, each built slot has:
#   out/<slot>/video_hi.mp4   the Short to upload
#   out/<slot>/seo.json       title, description, tags, question, fact
#   staged/<slot>.json        committed copy of seo.json, so a lost /tmp can restore it
#
# Next steps per slot (agent side): claim_studio, Studio upload as Private, mark_uploaded,
# publication at the target time, studio_stage for the quiz post, pin, then the local reveal.
import argparse, datetime, json, os, shutil, subprocess, sys

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
START = datetime.date(2026, 10, 19)
BASE = [(8, 45), (14, 45), (20, 45)]
REPO = os.path.dirname(os.path.abspath(__file__))


def slots_for(day):
    """(slot, target datetime) for the day's three uploads."""
    out = []
    for i in range(3):
        slot = day * 3 + i
        extra = (day * 11 + 21 + i * 7) % 31
        h, m = BASE[i]
        target = datetime.datetime.combine(START, datetime.time(h, m)) + datetime.timedelta(
            days=day, minutes=extra)
        out.append((slot, target.replace(tzinfo=IST)))
    return out


def state():
    path = os.path.join(REPO, "slot_state.json")
    st = json.load(open(path))
    return st["slots"] if isinstance(st, dict) and "slots" in st else st


def build(slot):
    print(f"building slot {slot} ...")
    r = subprocess.run([sys.executable, "run.py", str(slot)], cwd=REPO)
    if r.returncode != 0:
        return False
    dst = os.path.join(REPO, "out", str(slot))
    os.makedirs(dst, exist_ok=True)
    shutil.copy(os.path.join(REPO, "out", "hi", "video_hi.mp4"), os.path.join(dst, "video_hi.mp4"))
    shutil.copy(os.path.join(REPO, "out", "hi", "seo.json"), os.path.join(dst, "seo.json"))
    os.makedirs(os.path.join(REPO, "staged"), exist_ok=True)
    shutil.copy(os.path.join(dst, "seo.json"), os.path.join(REPO, "staged", f"{slot}.json"))
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slot", type=int, default=None, help="build only this slot")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, build nothing")
    ap.add_argument("--force", action="store_true", help="rebuild even when a video_id exists")
    a = ap.parse_args()

    now = datetime.datetime.now(IST)
    day = (now.date() - START).days
    if day < 0:
        sys.exit("before the 3/day launch (2026-10-19)")
    st = state()

    print(f"day {day} ({now.date()}), local time {now:%H:%M} IST")
    plan = []
    for slot, target in slots_for(day):
        if a.slot is not None and slot != a.slot:
            continue
        entry = st.get(str(slot), {})
        vid = entry.get("video_id")
        todo = "build" if (a.force or not vid) else "already uploaded"
        plan.append((slot, target, vid, todo))
        print(f"  slot {slot}  target {target:%H:%M}  video {vid or '-'}  {todo}")

    if a.dry_run:
        print("dry run: nothing built")
        return

    for slot, target, vid, todo in plan:
        if todo != "build":
            continue
        if not build(slot):
            print(f"slot {slot}: build FAILED, nothing staged")
            continue
        seo = json.load(open(os.path.join(REPO, "out", str(slot), "seo.json")))
        print(f"slot {slot}: staged out/{slot}/video_hi.mp4  ->  {seo['title'][:60]}")
        print(f"  fact: {seo['question']['fact']['hi']}")

    print("\nnext (agent side, per slot): claim_studio -> Studio upload Private -> mark_uploaded "
          "-> publish at target -> studio_stage --slot N --video-id ID -> pin -> local reveal")


if __name__ == "__main__":
    main()
