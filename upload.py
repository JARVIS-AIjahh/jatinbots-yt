# Uploads out/<lang>/seo.json's video with YouTube Data API v3. Private until the API audit passes.
import glob, json, os, sys, requests
def token():
    r = requests.post("https://oauth2.googleapis.com/token", data=dict(client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"], refresh_token=os.environ["YT_REFRESH_TOKEN"], grant_type="refresh_token"))
    r.raise_for_status(); return r.json()["access_token"]
for f in glob.glob("out/*/seo.json"):
    seo = json.load(open(f)); tok = token(); lang = seo["lang"]
    meta = dict(snippet=dict(title=seo["title"], description=seo["description"], tags=seo["tags"], categoryId="27",
                defaultLanguage=lang, defaultAudioLanguage=lang), status=dict(privacyStatus="private", selfDeclaredMadeForKids=False))
    h = {"Authorization": f"Bearer {tok}", "X-Upload-Content-Type": "video/mp4"}
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                      headers={**h, "Content-Type": "application/json"}, data=json.dumps(meta)); r.raise_for_status()
    u = requests.put(r.headers["Location"], headers={"Authorization": f"Bearer {tok}", "Content-Type": "video/mp4"},
                     data=open(seo["video"], "rb")); u.raise_for_status()
    vid_id = u.json()["id"]; seo["video_id"] = vid_id; json.dump(seo, open(f, "w"), ensure_ascii=False, indent=1); print("uploaded", vid_id)
