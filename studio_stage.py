# After a Studio upload, finish what upload.py used to do: record the video id in
# out/*/seo.json, mark the slot uploaded, post the quiz to @jatixquiz and stage the
# 3h reveal. Usage:
#   python studio_stage.py --slot 160 --video-id XYZ --dry-run
#   python studio_stage.py --slot 160 --video-id XYZ
# The mp4 and seo.json come from the build_only run's "video" artifact.
import argparse, glob, json, os, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument("--slot", required=True, type=int)
ap.add_argument("--video-id", required=True)
ap.add_argument("--dry-run", action="store_true")
a = ap.parse_args()

files = [p for p in [os.path.join("out", str(a.slot), "seo.json")] if os.path.exists(p)]
if not files:
    sys.exit(f"no out/{a.slot}/seo.json - download the build_only artifact first")
seo_path = files[0]
seo = json.load(open(seo_path))
seo["video_id"] = a.video_id
if a.dry_run:
    print(f"dry-run: would set video_id={a.video_id} in {seo_path}")
    print(f"dry-run: would mark slot {a.slot} uploaded, post quiz, stage reveal")
    print("question:", seo.get("question", {}).get("q", {}).get(seo.get("lang", "en")))
    sys.exit(0)

json.dump(seo, open(seo_path, "w"), ensure_ascii=False, indent=1)

def run(*cmd):
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True)

run("python3", "slot_state.py", "mark_uploaded", a.video_id, str(a.slot))
# One post per slot, whichever path gets there first: the API publish path and this
# Studio path both record tg_posted, so neither can post the same quiz twice.
_state = json.load(open("slot_state.json"))
_sl = _state["slots"] if isinstance(_state, dict) and "slots" in _state else _state
if _sl.get(str(a.slot), {}).get("tg_posted") or _sl.get(str(a.slot), {}).get("stage") == "posted":
    print(f"slot {a.slot} quiz already posted; skipping the Telegram post")
else:
    run("python3", "post_telegram.py", "--slot", str(a.slot))
    # Mark the post in slot_state so the API publish path can never post this slot again.
    run("python3", "slot_state.py", "mark_posted", str(a.slot))
# out/ is gitignored, so only the tracked state files are committed here.
run("git", "add", "slot_state.json", "reveal_pending.json")
subprocess.run(["git", "commit", "-qm", f"slot {a.slot} studio upload, quiz posted"], check=False)
run("git", "pull", "--rebase", "-q")
run("git", "push", "-q")
print(f"staged slot {a.slot} video {a.video_id}")
