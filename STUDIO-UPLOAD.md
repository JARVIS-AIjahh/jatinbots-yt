# Uploading a slot through YouTube Studio (no API quota)

Slots used to upload through the Data API (`upload.py`), about 1600 quota units each.
The API quota is shared with the class channels, so slots move to Studio. The workflow
still builds the video; the agent does the upload in the browser and then runs
`studio_stage.py` to finish the same post-upload steps the API path did.

## Steps

1. Build only, no upload:
   `gh workflow run daily.yml -f slot=<slot> -f build_only=true`
   The `video` artifact then holds `out/<slot>/video_hi.mp4` and `out/<slot>/seo.json`.

2. Download the artifact and unzip it into the repo root so `out/<slot>/` exists.

3. Upload in Studio as Sawal Setu (`UChy6IZjo3KV1RPeU9EkdI7A`), signed in as
   kumarshingofficial:
   - Create, Upload videos. The file input has no addressable ref: set the file on the
     **Select files** button's ref (`cloud_browser upload-file --ref <select-files-ref>`).
   - Title and description from `seo.json`.
   - Audience: not made for kids (already the default).
   - Next through Video elements and Checks, then on Visibility **click the Private radio
     explicitly** (it can look pre-selected while Studio has registered nothing), then Save.
     The first Save otherwise fails with "You need to choose a visibility setting".
   - Confirm the toast "This video is only visible to you" and the row reading Private.
   - Read the video id from the Studio row / the video link and keep it.

4. Finish the slot:
   `TG_BOT_TOKEN=... python studio_stage.py --slot <slot> --video-id <id>`
   That writes the video id into `seo.json`, marks the slot uploaded, posts the quiz to
   @jatixquiz with the Short link, stages the 3h reveal, and commits/pushes.
   `--dry-run` first if anything looks off.

5. Publish at the slot's target: flip the row to Public in Studio (same explicit-radio
   caveat), post and pin the NOTES comment from the public Shorts page after checking the
   comment composer avatar reads Sawal Setu, and confirm Public.

## Fallback

If the Studio upload fails twice (browser, account or UI), fall back to the API for that
slot: `gh workflow run daily.yml -f slot=<slot>` with no `build_only`, which runs
`upload.py` and the rest of the API path. A late slot beats a missing one.

## Measured

5.43 MB Short, file set to saved: 1 min 36 s, thumbnail included, on 2026-12-11.
