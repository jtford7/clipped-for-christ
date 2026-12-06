# Daily scheduler and morning brief

Set up by Jacob on 2026-12-01. Two scheduled tasks use this file:

- **`c4c-daily-scheduler`, 10:30 PM ET:** schedules **tomorrow's** posts on TikTok and YouTube (Instagram paused 2026-12-02) (everything above "The morning brief"), and writes a run log. It runs at night because Buffer's free plan holds only 10 scheduled posts per channel. By 10:30 PM today's posts are done, so tomorrow's full day fits.
- **`c4c-morning-brief`, 7:45 AM ET:** schedules nothing. It reads today's queue and last night's log and briefs Jacob ("The morning brief" below).

Project folder: `/Users/jacob/Documents/Projects/Clipped For Christ`. Read `CLAUDE.md` and `AGENTS.md` there first. This file wins where they differ on posting mode (see "Auto vs reminder").

## Ground rules

- Schedule only clips whose **latest** entry in `review/decisions.json` is `approved`, and only the exact approved export: the file's `size-mtime` (from `stat -f "%z-%m"`) must equal that decision's `fingerprint`. If it doesn't match, skip it and say so in the log.
- Never schedule a test variant: any export under `exports/cutaway-tests/`, or a queue entry whose title starts with "TEST". Jacob posts those by hand (2026-12-02).
- A series is scheduled only when every part is approved, in consecutive slots on the same day, part 1 first. If it doesn't fit in tomorrow's open slots, leave it for a later day.
- Never edit, reschedule or delete a post that is already scheduled or sent, on any platform. Converting a Buffer **draft** into a scheduled post is allowed (that's how most clips are queued).
- Back up `buffer-posting-tracker.json` to `backups/<today>-daily-scheduler/` before writing to it. Write nothing to temporary folders.
- If something blocks you (Buffer or Postiz down, permission denied, channel missing), schedule what you can, and lead the log with what failed.

## Slots and platforms

Daily targets (Jacob, 2026-12-01, while building a base of content):

| Platform | Posts a day | Slots (ET) |
|---|---|---|
| TikTok | 6 | 8:00 AM, 10:30 AM, 1:00 PM, 3:30 PM, 6:00 PM, 9:00 PM |
| Instagram | **0, paused** | none (was 8:00 AM, 1:00 PM, 6:00 PM, 9:00 PM) |
| YouTube | 5 | 8 AM, 12 PM, 3 PM, 6 PM, 9 PM |

- Bring tomorrow up to the target count on each platform. Count posts already scheduled for that day, including ones at older slot times (earlier posts used 8, 12, 3, 6, 9). Add posts only in open slots that are at least 90 minutes from any post already scheduled that day on that platform. Never move existing posts.
- **Instagram is paused (Jacob, 2026-12-02).** Instagram flagged 10 of 15 clips for originality. Create, schedule and share nothing on Instagram, and don't convert Instagram drafts. Write "Instagram paused" in the log. This holds until Jacob changes this line himself. (When it's restarted: pick the strongest clips from tomorrow's TikTok lineup and keep them in the same time slot where the slots match.)
- Run out of clips? Schedule what's left, and put "approved clips running out" in the log.

| Platform | Tool | ID |
|---|---|---|
| TikTok | Buffer MCP | org `6b0b5b8ce3cd5604196517d6`, channel `6b0b5ca88541f09ecbda8b96` |
| Instagram | Buffer MCP | channel `6b0f326e8541f09ecb0fa606` (business account; reconnected 2026-12-01, the old ID `6b0b5be2…` is gone) |
| YouTube Shorts | `postiz` CLI (key and URL in `~/.zshrc`, server https://post.digitalblindspots.com) | integration `<postiz-integration-id>` |

- Buffer free plan: 10 scheduled posts per channel. If a channel is full, schedule what fits and say so.
- YouTube: 5 a day at most, `type: "public"`, `selfDeclaredMadeForKids: "no"`, title = the hook in title case, 100 characters or fewer. `postiz upload` the export first. Postiz allows 30 requests an hour (uploads and posts both count). Follow the shape of `backups/2026-12-01-buffer-to-postiz/youtube-plan.json`. YouTube always posts automatically; there's no sound step there.

## Auto vs reminder (TikTok and Instagram)

Jacob adds sounds by hand in the app. Decide per clip:

**Needs a sound → reminder** (`schedulingType: "notification"`). Buffer pings Jacob; he adds the sound and posts. A clip needs a sound when any of these is true:
1. Its edit spec (`find edit-specs -name "<slug>.json"`) has `sound_to_add`. Use that sound.
2. It's tagged inspirational (`lane` or `tags` mentions inspirational / encouragement / devotional), or uses the S1 sermon-cinematic preset.
3. In your judgment it plays better with music behind it: a devotional, encouraging, worshipful or testimony-mood clip, not a teaching breakdown, Q&A, debate, interview or street conversation. When you judge it this way, suggest a sound from `music/catalog.json` (instrumental, fits the mood) and say it's your suggestion.

**No sound → automatic** (`schedulingType: "automatic"`). It posts by itself with the description.

Record the decision in the tracker under the platform entry: `soundNeeded` (true/false), `sound` (name or null), `soundSource` (`"spec"`, `"tag"` or `"claude-judgment"`).

## Choosing clips

Eligible clips are approved (as above) and not already `sent`, `scheduled`, `dropped`, `pulled` or `held` on that platform in the tracker.

**Held (don't schedule unless Jacob says so):** old-format clips from heavily clipped sources: `meet-jesus-beyond-church-hurt`, `faithful-people-made-a-difference`, `god-wants-a-relationship-with-you` (Bryce Crawford), `let-your-feelings-inform-your-faith` (Lakepointe), `a-prayer-when-god-feels-distant`, `keep-crying-out-to-god` (Desiring God).

**Under-60s length test, v2-batch-4 (Jacob approved all 20 on 2026-12-03 and asked for them to be scheduled):** these 20 clips (specs in `edit-specs/v2-batch-4/`, all under 60 s) each have a TikTok Buffer draft or post. Fill **3 of each day's 6 TikTok slots** with v2-batch-4 drafts (8:00 AM, 1:00 PM, 6:00 PM) until none are left, and the other 3 slots with clips from the priority order below. Alternating short and long clips on the same days makes the views comparable. Take batch-4 drafts in the order of `work/v2-batch-4/youtube-plan.json`, skipping any already scheduled. Their YouTube posts are already queued in Postiz for Dec 8–16, so skip them on YouTube. Remove this paragraph when all 20 are scheduled on TikTok.

**Storybook cutaway clips (S2), one a week (Jacob, 2026-12-03):** sermon clips with hand-built 2D cartoon cutaways, exports in `exports/animated-scripture/`, specs in `edit-specs/animated-scripture/`. Post exactly **one a week** on each platform (TikTok and YouTube): on **Sunday at 6:00 PM ET**, in the 6:00 PM slot. Never put two in the same Monday–Sunday week, and never use them to fill other slots. So the run on Saturday night is the only one that schedules an S2 clip. Take the oldest approved S2 clip that hasn't been posted, and post it on both platforms the same Sunday. They post **automatically** (teaching, no sound) unless the spec has `sound_to_add`. If no S2 clip is approved for that Sunday, fill the slot normally and write "no storybook clip ready" in the log.

**Priority order:**
1. v2 clips (60–180 s, in `exports/v2/` or `exports/sermon-cinematic/`) from sources rarely clipped on TikTok: NeedGod, GodLogic, Mike Winger, Acts17 / David Wood.
2. Other v2 clips: Living Waters / Ray Comfort, Cliffe Knechtle (Give Me An Answer), Wes Huff, Grace Family Baptist, sermon-cinematic.
3. Old-format clips from livestreams (GodLogic and NeedGod batch-20).
4. Last: v2 clips of very famous, heavily reposted moments: `the-man-on-the-middle-cross` (Begg), `dont-waste-your-life` parts 1–2 (Piper), `can-you-play-with-temptation` and `the-lie-behind-every-temptation` (Washer), `cant-forgive-yourself` and `did-constantine-decide-jesus-was-god` (Lakepointe).

Within that order: don't put two clips from the same source back to back on a platform, and keep a clip in the same slot across platforms when you can.

**Duplicate pre-check (TikTok):** for each pick, search TikTok in the built-in browser for the speaker plus a key phrase from the clip's first caption panels (`panels` in the edit spec). If the original creator, or several accounts, already posted that exact moment with big views, skip it, move it down to priority 4, and say so in the log. If the browser isn't available, go ahead and note "pre-check skipped".

## Posting mechanics

- **TikTok:** most approved clips already have a Buffer draft (`platforms.tiktok.postId` in the tracker, status `draft`). Convert it with `edit_post`: `postId` and `draftId` both set to that ID, `saveToDraft: false`, `mode: "customScheduled"`, `dueAt` (ET offset, -05:00 in winter), and `schedulingType`. If there's no draft, use `create_post` with the video URL.
- **Instagram:** the old channel's drafts are gone, so use `create_post` on `6b0f326e…` with `metadata.instagram: {type: "reel", shouldShareToFeed: true}`, the same description as TikTok, and the same video URL the TikTok post uses.
- **Where videos go:** a clip with no video URL yet gets its exact approved export copied into `~/My Drive/Command Center/Clipped For Christ/Post Videos/` (one flat folder, file named `<clipId>.mp4`), shared "anyone with link" per file, with the link `https://drive.usercontent.google.com/download?id=<fileId>&export=download`. No dated or batch subfolders, and no C4C files at the top of My Drive. Check the link actually serves video (`curl -s -o /dev/null -r 0-1023 -L -w '%{content_type}' <url>` must say `video/mp4`): a private file returns a sign-in page, and a file over 100 MB returns a virus-scan page unless the URL ends in `&confirm=t`.
- **Verify the video before scheduling:** a Drive URL's file (Drive connector `get_file_metadata`) or an S3 URL (`curl -sI`, Content-Length) must have the export's exact byte size.
- Descriptions follow AGENTS.md (hook line, devotional paragraph, question, "Part X of Y" for a series, then the source hashtag and `#jesus #god #faith #christiantiktok #gospel`). Keep approved copy as written.
- Record every post in the tracker under `platforms.<platform>`: `postId` (or `postizPostId` with `scheduler: "postiz"`), `status: "scheduled"`, `dueAt` (UTC), `schedulingType`, the sound fields, `scheduledBy: "claude-daily-scheduler"`. Then run `python3 scripts/publish-c4c-status.py`.
- Bring the tracker up to date for posts that went out since the last run (Buffer `sent` status, TikTok profile).

## End of the night run: the log

Write `automation/logs/<tomorrow's date>.md` (the day you just scheduled). Include each post per platform with time, clip, auto or reminder, and the sound for reminders. Then list anything skipped or failed and why, and how many approved, unscheduled clips are left per platform. End the run with a 3-line summary. Send a push notification (PushNotification tool) only if something failed; otherwise stay quiet, because Jacob gets the brief in the morning.

## The morning brief (7:45 AM task)

Schedule nothing and change nothing in Buffer or Postiz. Read today's queue (Buffer `list_posts` for both channels, filtered to today; YouTube from the tracker or `postiz`), plus `automation/logs/<today>.md` if it exists. Then give a brief of 12 lines or fewer, in plain language:

1. **Today (<date>):** every post going out today, by time, on each platform. Mark the ones Jacob must handle by hand: "**Reminder:** add sound *<sound>*, then post". List auto posts without comment.
2. **Last night's run:** what it scheduled for today, or "no log, scheduler didn't run" if the log is missing. Also flag any posts from yesterday that show `error` in Buffer or never went out.
3. **Needs Jacob:** anything that failed or was skipped, and supply running low (fewer than 5 days of approved clips left at the current pace). Also flag when fewer than 2 approved, unposted storybook (S2) clips are left, since one goes out every Sunday.

Then send a push notification (PushNotification tool, under 200 characters), for example: "C4C today: 2 reminders need sounds (10:30 AM, 6 PM). 15 posts going out. Clips left: 6 days." If nothing today needs Jacob, say so.
