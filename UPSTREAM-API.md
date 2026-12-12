# Upstream.so API notes (cloud live path)

Goal: run the daily maths lives from Upstream's cloud instead of the GitHub encoder
runner, so no runner and no local machine is involved.

## Accounts and allowance (checked 12 Dec 2026)
- GAGAN FAN CLUB 2.0 - account JPS / j32871142@gmail.com. Free plan, 24h of 24h left,
  0m streamed, 1 stream, 100 GB storage, resets in 30 days.
- Gagan pratap fans channel - account gaganpratapsir12. Free plan, 12h of 12h left.
- Allowance is per Upstream account, so the two channels can run at the same time.
- Daily plan: 2.0 60 min at 20:00 IST, fans 30 min at 07:00 IST.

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
- Old encoder-path runs were cut around 5.5 hours by the runner cap; 60 minutes is a hard
  cap for the daily slot, not a target to overshoot.

## Status
- 2.0 destination connected, API key created 12 Dec.
- Media upload and the first short test stream are waiting on the class files
  (2.0: Discount continuation, fans: Profit and Loss continuation) from the uploader.
