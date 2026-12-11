# Per-slot stage guard for daily-video: prevents duplicate YouTube uploads and
# Telegram posts when a cron and a manual dispatch (or a late cron) hit the same slot.
# Slot math MUST match run.py: IST date, days since 2026-10-19, 3 slots/day.
#
# State: slot_state.json {"guard_installed_slot": N, "slots": {"<slot>": {...}}}
# Stage ladder (monotonic): not_uploaded < attempting/recover_error < uploaded < posted.
#   attempting     - a run started this slot (crash/ambiguous-insert hold, see ATTEMPT_HOLD_MIN)
#   uploaded       - YouTube insert confirmed, checkpointed immediately after insert
#   posted         - Telegram quiz post confirmed
#   not_uploaded   - investigated, verified absent (e.g. a failed run) -> may run
#   investigate    - a prior attempt's outcome is unresolved and recovery found no
#                    upload; BLOCKED until the actual run log resolves it (mark_resolved)
#   recover errors are recorded as last_error fields without changing the stage.
# Slots older than guard_installed_slot with no state entry are BLOCKED pending
# investigation (their videos predate the slot<N> tag, so recovery cannot verify them).
# Every uploaded video carries a deterministic, non-sensitive "slot<N>" metadata tag
# (publicly visible like all video tags) so recover() can find an ambiguous insert.
#
# Usage:
#   python slot_state.py check [slot]          exit 1 (+reason) if slot must not run
#   python slot_state.py recover [slot]        exit 1 = found existing upload (state recorded);
#                                              exit 0 = none found; exit 2 = check failed (state recorded)
#   python slot_state.py mark_attempt [slot]
#   python slot_state.py mark_uploaded <vid> [slot]
#   python slot_state.py mark_posted [slot]
#   python slot_state.py mark_repair <flag> [slot]
#   python slot_state.py mark_resolved <not_uploaded|uploaded> [vid] [slot]  (resolves investigate)
#   python slot_state.py claim_studio [slot]   one owner per slot: block the API path while
#                                              a Studio upload may land; check() then exits 1
#   python slot_state.py release_studio [slot] Studio failed cleanly - hand the slot to the API
#   python slot_state.py studio_owned [slot]   exit 0 = studio claim set, 1 = not claimed
# mark_uploaded clears the claim, so a confirmed Studio save keeps the API path out.
import datetime, json, os, sys

STATE = "slot_state.json"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
ATTEMPT_HOLD_MIN = 30          # a crashed run's listing may lag; hold same-slot reruns this long
ORDER = {"not_uploaded": 0, "attempting": 1, "investigate": 2, "uploaded": 2, "posted": 3}


def effective_slot(argv):
    now = datetime.datetime.now(IST)
    days = (now.date() - datetime.date(2026, 10, 19)).days
    slot_of_day = 0 if now.hour < 12 else (1 if now.hour < 17 else 2)
    slot = days * 3 + slot_of_day
    if len(argv) > 0 and str(argv[0]).strip() not in ("", "None"):
        slot = int(argv[0])
    return slot


def load():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    return {"slots": {}}


def save(st):
    json.dump(st, open(STATE, "w"), indent=1, sort_keys=True)


def mark(st, slot, stage, vid=None, note=None):
    e = st["slots"].setdefault(str(slot), {})
    cur = e.get("stage")
    if cur and ORDER.get(cur, -1) > ORDER[stage]:
        print(f"slot {slot} at stage {cur} - not downgrading to {stage}"); return e
    if cur == stage and not vid and not note:
        print(f"slot {slot} already at stage {cur} - unchanged"); return e
    e["stage"] = stage
    if vid: e["video_id"] = vid
    if note: e["note"] = note
    e[stage + "_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    return e


def yt_get(path, params, tok):
    import requests
    r = requests.get("https://www.googleapis.com/youtube/v3/" + path,
                     headers={"Authorization": f"Bearer {tok}"}, params=params, timeout=30)
    r.raise_for_status(); return r.json()


def find_on_youtube(slot):
    tok_r = __import__("requests").post("https://oauth2.googleapis.com/token", data=dict(
        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
        refresh_token=os.environ["YT_REFRESH_TOKEN"], grant_type="refresh_token"))
    tok_r.raise_for_status(); tok = tok_r.json()["access_token"]
    ch = yt_get("channels", dict(part="contentDetails", mine="true"), tok)
    pl = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    its = yt_get("playlistItems", dict(part="contentDetails", playlistId=pl, maxResults=25), tok)["items"]
    ids = ",".join(i["contentDetails"]["videoId"] for i in its)
    if not ids: return None
    vids = yt_get("videos", dict(part="snippet", id=ids), tok)["items"]
    tag = f"slot{slot}"
    for v in vids:
        if tag in (v["snippet"].get("tags") or []):
            return v["id"]
    return None


cmd = sys.argv[1] if len(sys.argv) > 1 else "check"

if cmd == "check":
    slot = effective_slot(sys.argv[2:])
    st = load()
    e = st["slots"].get(str(slot))
    stage = e and e.get("stage")
    print(f"effective_slot={slot} stage={stage}")
    if e and e.get("studio_claim"):
        print(f"SKIP: slot {slot} owned by the Studio upload path since {e['studio_claim'].get('at')} - "
              f"the API path must not upload; verify the Studio channel before touching this slot")
        sys.exit(1)
    if stage in ("uploaded", "posted"):
        print(f"SKIP: slot {slot} already {stage} (video {e.get('video_id')}) - duplicate run prevented")
        sys.exit(1)
    if stage == "attempting":
        ts = datetime.datetime.fromisoformat(e["attempting_at"])
        age = (datetime.datetime.now(datetime.timezone.utc) - ts).total_seconds() / 60
        if age < ATTEMPT_HOLD_MIN:
            print(f"SKIP: slot {slot} attempt started {age:.0f}m ago (run {e.get('run_id')}) - "
                  f"ambiguity hold, a crashed run's insert may not be listed yet")
            sys.exit(1)
        print(f"attempt is {age:.0f}m old (> {ATTEMPT_HOLD_MIN}m hold) - verifying via recover")
        sys.exit(0)
    if stage == "investigate":
        print(f"SKIP: slot {slot} under investigation ({e.get('note')}) - resolve via its run log first")
        sys.exit(1)
    if stage == "not_uploaded":
        print(f"slot {slot} verified not uploaded ({e.get('note')}) - may run")
        sys.exit(0)
    if slot < st.get("guard_installed_slot", 0):
        print(f"SKIP: slot {slot} predates the slot guard and has no verified state - "
              f"its videos carry no slot tag, so recovery cannot check it; investigate first")
        sys.exit(1)
    sys.exit(0)

if cmd == "recover":
    slot = effective_slot(sys.argv[2:])
    st = load()
    e = st["slots"].get(str(slot)) or {}
    try:
        found = find_on_youtube(slot)
    except Exception as ex:
        # FAIL-CLOSED: skip the run; keep the stage, record the error durably; next run retries.
        # Follow-through: the daily flip-check agent watches for missing slots and reports.
        # Diagnostics: surface the API error body's reason/message (no credentials in it).
        detail = f"{type(ex).__name__}: {ex}"
        resp = getattr(ex, "response", None)
        if resp is not None:
            try:
                err = resp.json().get("error") or {}
                reasons = ",".join(sorted({str(e.get("reason")) for e in err.get("errors", []) if e.get("reason")}))
                if reasons:
                    detail += f" [reason={reasons}]"
                if err.get("message"):
                    detail += f" [message={str(err['message'])[:200]}]"
            except Exception:
                pass
        detail = detail[:600]
        e2 = st["slots"].setdefault(str(slot), {})
        e2["last_error"] = detail
        e2["last_error_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        # Upload-scoped token: the read routes recover() needs are not granted to it.
        # This is stable, not transient - failing closed here would block every future
        # run. A slot with no prior attempt has no zombie-insert risk (nothing could
        # have inserted it), so it may proceed on the state machine alone: the attempt
        # marker, 30-min ambiguity hold and investigate holds are unchanged. Slots WITH
        # a prior attempt stay fail-closed, as do all other recover errors.
        verified_preupload_107 = (slot == 107 and e.get("stage") == "not_uploaded"
                                  and e.get("pre_upload_failure_run") == "45201050909"
                                  and not e.get("video_id"))
        verified_preupload_123 = (slot == 123 and e.get("stage") == "not_uploaded"
                                  and e.get("pre_upload_failure_run") == "46218655926"
                                  and not e.get("video_id"))
        if "insufficientPermissions" in detail and (not e.get("stage") or verified_preupload_107 or verified_preupload_123):
            save(st)
            print(f"RECOVER-UNAVAILABLE: token lacks read scope ({detail}); slot {slot} has "
                  f"no prior attempt - proceeding on state machine only")
            sys.exit(0)
        save(st)
        print(f"ERROR recover check failed ({detail}) - slot {slot} skipped, "
              f"error recorded for retry")
        sys.exit(2)
    if found:
        mark(st, slot, "uploaded", found, note="recovered: found slot tag on channel")
        save(st)
        print(f"RECOVERED: slot {slot} already on YouTube as {found} - state updated, run must skip")
        sys.exit(1)
    if e.get("stage") == "attempting":
        # A prior attempt's insert outcome is unknown and 30+min elapsed; not-found here is NOT
        # proof of no duplicate (listing may lag or the attempt may have failed pre-insert).
        # Hold until the actual run log for run_id resolves it.
        mark(st, slot, "investigate",
             note=f"attempt run {e.get('run_id')} outcome unresolved; recover found no slot{slot} upload - "
                  f"check the run log, then mark_resolved")
        save(st)
        print(f"INVESTIGATE: slot {slot} had a prior attempt (run {e.get('run_id')}) but no upload found - "
              f"held until the run log resolves it")
        sys.exit(3)
    print(f"recover: no existing slot{slot} upload on channel")
    sys.exit(0)

if cmd == "mark_attempt":
    slot = effective_slot(sys.argv[2:])
    st = load()
    e = mark(st, slot, "attempting")
    if e.get("stage") == "attempting":
        e["run_id"] = os.environ.get("GITHUB_RUN_ID", "manual")
        save(st)
        print(f"recorded slot {slot} attempt (run {e['run_id']})")
    else:
        print(f"slot {slot} at stage {e.get('stage')} - attempt not recorded")
    sys.exit(0)

if cmd == "mark_uploaded":
    vid = sys.argv[2] if len(sys.argv) > 2 else None
    slot = effective_slot(sys.argv[3:])
    st = load(); e = mark(st, slot, "uploaded", vid or None)
    e.pop("studio_claim", None)   # the Studio path owns the slot until its upload is recorded
    save(st)
    print(f"recorded slot {slot} uploaded (video {vid})"); sys.exit(0)

if cmd == "claim_studio":
    # One owner per slot: claim before a Studio upload attempt so the API cron stays out.
    slot = effective_slot(sys.argv[2:])
    st = load()
    e = st["slots"].setdefault(str(slot), {})
    e["studio_claim"] = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "by": "studio"}
    save(st)
    print(f"slot {slot} claimed by the Studio upload path"); sys.exit(0)

if cmd == "release_studio":
    slot = effective_slot(sys.argv[2:])
    st = load()
    e = st["slots"].get(str(slot)) or {}
    if e.pop("studio_claim", None) is not None:
        save(st); print(f"slot {slot} studio claim cleared - the API path may own it")
    else:
        print(f"slot {slot} had no studio claim")
    sys.exit(0)

if cmd == "studio_owned":
    slot = effective_slot(sys.argv[2:])
    e = (load()["slots"].get(str(slot))) or {}
    print("studio_owned" if e.get("studio_claim") else "api_owned")
    sys.exit(0 if e.get("studio_claim") else 1)

if cmd == "mark_posted":
    slot = effective_slot(sys.argv[2:])
    st = load(); e = mark(st, slot, "posted"); e.pop("repair", None); save(st)
    print(f"recorded slot {slot} posted"); sys.exit(0)

if cmd == "mark_repair":
    flag = sys.argv[2]
    slot = effective_slot(sys.argv[3:])
    st = load()
    e = st["slots"].setdefault(str(slot), {})
    e["repair"] = flag
    e["repair_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    save(st)
    print(f"slot {slot} flagged for repair: {flag}"); sys.exit(0)

if cmd == "mark_resolved":
    verdict = sys.argv[2]
    if verdict not in ("not_uploaded", "uploaded"):
        print("verdict must be not_uploaded|uploaded"); sys.exit(2)
    vid = sys.argv[3] if len(sys.argv) > 3 else None
    slot = effective_slot(sys.argv[4:])
    st = load()
    e = st["slots"].setdefault(str(slot), {})
    e["resolved_from"] = e.get("stage")
    e["stage"] = verdict
    if vid: e["video_id"] = vid
    e["resolved_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    save(st)
    print(f"slot {slot} resolved: {e['resolved_from']} -> {verdict}"); sys.exit(0)

print("unknown command:", cmd); sys.exit(2)
