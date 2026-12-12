# Upstream.so API notes (cloud live path)

Goal: run the daily maths lives from Upstream's cloud instead of the GitHub encoder
runner, so no runner and no local machine is involved.

## Accounts and allowance (checked 12 Dec 2026)
- GAGAN FAN CLUB 2.0 - account JPS / j32871142@gmail.com. Free plan, 24h of 24h left,
  0m streamed, 1 stream, 100 GB storage, resets in 30 days.
- Gagan pratap fans channel - account gaganpratapsir12. Free plan, 12h of 12h left.
- Allowance is per Upstream account, so the two channels can run at the same time.
- This allowance caps Upstream-based streaming only. The runner path pushes RTMP straight
  to YouTube and never touches Upstream, so it has no monthly cap (its practical limit is
  the runner cut at about 5.5 hours).
- Daily arithmetic on the free plan: 24h = 1440 min a month on 2.0, so about 46 min a day
  across a 31-day month; 12h = 720 min on fans, so about 23 min a day. A daily 60 min slot
  on 2.0 would use its 24h by about day 24, and a daily 30 min slot on fans its 12h by
  about day 24. Longer daily lives cannot run on the free Upstream plan alone.

## Credentials
- Both live in the vault, never in this repo or a message.
- 2.0 account: login "Upstream.so JPS 2.0 maths channel" (email + generated password),
  API key "Upstream API key JPS 2.0 (agent)", key name on the site: jatinbots-agent (full key).
- Upstream will not create API keys until the account has a password (Google sign-up
  accounts start without one), which is why the password was set.

## API basics
- Base URL: https://studio.upstream.so
- Auth: `Authorization: Bearer <API key>` on every request.
- Rate limit: 60 requests a minute per account; 429 carries `Retry-After`.
- Responses wrap payloads in `data`; paginated lists add `links` and `meta`.
- Read-only keys can call every GET and POST /api/v1/realtime/auth; anything else returns
  403 read_only_key. The pipeline key is a full key.
- OpenAPI spec: https://studio.upstream.so/docs/api.openapi

## Calls the daily live needs
1. `GET /api/v1/youtube-connections` - find the connected channel's id (the 2.0 channel
   was connected 12 Dec; it shows as "Ready to reuse" in the UI).
2. `POST /api/v1/streams` with name, `platform: youtube`, `type: video`,
   `youtube_connection_id`, `youtube_privacy_status` (default unlisted).
3. `POST /api/v1/media/uploads` - returns a TUS endpoint plus a 24h bearer token.
   Upload the class file with any TUS 1.0 client, then poll `GET /api/v1/media/{id}`
   until `is_processing` is false.
4. `POST /api/v1/streams/{id}/queues/{type}` - put the media on the stream's queue.
5. `POST /api/v1/streams/{id}/start` and `POST /api/v1/streams/{id}/stop`.
6. Status reads: `GET /api/v1/streams/{id}/now-playing`, `/play-history`, `/as-run`.

## Rules learned from their docs
- YouTube rate-limits live changes hard (starting, deleting, renaming, rescheduling all
  count). Change a few streams per minute, not dozens. A 429 with `code:
  youtube_rate_limited` means do not retry; Upstream starts the stream itself.
- Reuse one stream per channel per day by updating its name and schedule instead of
  deleting and recreating it.
- Old encoder-path runs were cut around 5.5 hours by the runner cap. That cap belongs to
  the runner, not to YouTube and not to Upstream.

## Status (12 Dec 2026)
- 2.0 destination connected, API key created and verified with live read calls.
- Class files live as release assets in the private repo JARVIS-AIjahh/live-runner-hd,
  tag v1: disc1..disc11 (Discount), dsk_1..dsk_3 (Dishonest Shopkeeper), hd1.
  The fans channel's Profit and Loss file is not in that release yet.
- Proven end to end on 12 Dec: ticket mint, TUS upload (12 MB, 11.9 s), server processing
  (10.4 s), stream create on the 2.0 connection (unlisted), media queued as playable,
  start, live on YouTube, stop.
- Timings from that run: start call returns status booting at once, booting to active took
  56 s, the media started playing 26 s after the start call, and stop to paused took about
  2 s. Live on YouTube was confirmed from the watch page (isLive true, view count 1) and
  gone within about 30 s of stop.
- A stream has no YouTube broadcast id until it starts (event_mode on_start), so the event
  is created at start time, not at stream creation. The YouTube event title comes from the
  stream's `name`.
- The test left an ended, unlisted broadcast 7VWtmw_t6LY on the channel. Deleting it needs
  the owner's OK; nothing deletes automatically.
