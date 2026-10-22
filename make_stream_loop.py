# Builds one loop segment for the 24x7-style GK live stream: N quiz questions
# (alternating EN/HI) rendered by the same engine as the shorts, concatenated
# into a single loop.mp4 that the live workflow streams with ffmpeg -stream_loop.
import json, os, subprocess, sys
import make_quiz as mq

n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
bank = json.load(open("quiz_bank.json"))
os.makedirs("out/stream", exist_ok=True)
segs = []
for i in range(n):
    q = bank[i % len(bank)]
    lang = "hi" if i % 2 else "en"
    print(f"building segment {i+1}/{n} ({lang})", flush=True)
    segs.append(mq.build(q, lang, f"out/stream/{i}_{lang}", bgidx=i))
with open("out/stream/list.txt", "w") as f:
    f.write("\n".join(f"file '{os.path.abspath(v)}'" for v in segs))
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                       "-i", "out/stream/list.txt", "-c", "copy", "out/stream/loop.mp4"])
print("LOOP out/stream/loop.mp4")
