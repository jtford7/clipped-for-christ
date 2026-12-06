# Clipped For Christ: clip and description rules

Format v2, adopted 2026-11-30. Reference channel: TikTok @encounterjesusdaily (its teaching, apologetics and testimony content, not its gossip or controversy posts). The rules from before v2 are backed up in `backups/2026-11-30-pre-format-v2/`.

## What we post

Gospel clarity comes before engagement. Post in three content lanes:

1. **Teaching on hard truths.** Sin, repentance, the cross, grace, judgment, holiness, the fear of the Lord, suffering and refining. These were the reference channel's biggest hits, so this is the main lane.
2. **Apologetics and debate.** Why Jesus, the resurrection, other religions (Islam, New Age, Hebrew Israelite teaching), and whether the Bible can be trusted.
3. **Testimony.** Ordinary believers, and well-known people (athletes, artists) who speak clearly about Jesus. A well-known name can be the hook only when the clip itself carries the gospel.

Do not post gossip, scandal, "what are your thoughts on this pastor's jewelry" content, or rage bait. Do not post a well-known person's faith claim unless the clip itself makes the gospel clear.

## Cut points (the most important section)

Earlier clips were often cut too short: the median was about 40 seconds, and some were under 20. They started mid-thought or ended before the point landed. Context now comes before length.

- **Read the transcript around the moment first.** Read at least 2 minutes before and 2 minutes after the moment you want, and find where the thought actually starts and resolves.
- **Start on the setup.** Open on the question, claim or story beat that the rest of the clip answers. Never open mid-sentence, on a stray word, or on a reply whose question is missing. If the question came from a caller or another speaker, include it.
- **End on the resolution.** End after the answer lands: the Scripture, the conclusion, or the gospel point. Never end on a setup, "and so…", or a half sentence. If the next 30–60 seconds finish the thought, include them.
- **Length:** 60–180 seconds is normal. A single clip can be up to 3:00, which fits TikTok, Reels and Shorts. Under 45 seconds is fine only when the thought is truly complete.
- **Tighten without changing the meaning.** Trim dead air and false starts. Keep natural breaths and meaningful pauses. End promptly after the last spoken word, without a silent tail. Never stitch two separate statements together so they sound like one.
- **Check before rendering.** Read the transcript of only the chosen in and out points, as a stranger would. Does the first line make sense with no context? Does the last line feel finished? If either answer is no, move the cut.

## Multi-part series

When a thought needs more than about 3 minutes, split it into parts instead of cutting the context.

- Each part must end at a natural pause in the thought, never mid-sentence. Each part should also be satisfying on its own, so the next part is wanted but not required.
- Show a label in the hook area that names the series and part, like "PART 1/3". Keep the same hook wording across all parts.
- From part 2 onward, open with one recap line in the on-screen hook, like "PART 2/3 · WHY THE CROSS: THE TREE IN EDEN".
- Each description says "Part X of Y". Add the parts to a TikTok playlist when one exists.
- **Post back to back.** Schedule the parts in consecutive slots, part 1 first, with no unrelated clip between them. Record the series in the tracker with a shared `series` id and a `part` number.
- **Listen to the whole series first.** No part is scheduled until Jacob has approved every part.

## Sources

- Use reaction and clip channels (like the reference channel) to **find** moments. Cut from the **original full-length source**, never from another channel's clip or reaction video. The original gives the full context, better quality, and an honest credit.
- Credit the original channel, not the account where the clip was found. Keep both URLs in the internal records.
- **Theological lens: Reformed / Calvinist** (Jacob, 2026-11-30). Every clip must teach what a Reformed reading of Scripture affirms: salvation by grace alone through faith alone in Christ alone, God's sovereignty in salvation, Christ's substitutionary death and bodily resurrection, and Scripture as the final authority.
- Catholic, Orthodox, charismatic and Messianic Jewish speakers can be used **only when the clip itself fits that lens**. Never use a clip that teaches what Reformed theology rejects: works or sacraments as the way to be saved, Mary or the saints as mediators, prosperity teaching, or new revelation placed above Scripture.
- Prefer plain Bible truth over denominational content. Skip clips about one church's distinctives, church politics, or which denomination is right.
- Before adding a speaker to `sources/channel-list.md`, check their teaching against the gospel. Then judge each clip by what the speaker actually says in it, not only by who they are.

## Layout (no on-camera host)

The reference channel's signature is a host reacting on camera. Jacob is not on camera, so the hook text carries that role instead.

- **Hook:** a short question or claim, like "IS GOD REFINING YOU?" or "WHY DID JESUS DIE ON A TREE?". **It stays on screen for the whole clip.** This replaces the old 4-second opening title.
- **Full-screen layout** (one speaker fills the 9:16 frame): the hook sits at the top of the safe area, with phrase-based captions over the video.
- **Stacked layout** (several people, debates, Scripture, screen shares, important gestures): the hook and context header go in the top band, with the wider video below.
- For debates and responses, name who is involved and the point being discussed in the header. Verify identity and stated religious position from the source. Tell a debate opponent apart from a caller asking a question. Treat an on-screen display name as a display name, not a verified legal name.
- Keep the subject centered as well as the footage allows. Text must never cover a face or an important gesture. Check every camera change, and leave room for the platform's description overlay at the bottom.
- **Captions break at phrase boundaries,** never mid-phrase (for example "Christ to / save me forever" is wrong). Use 1–2 lines and roughly 3–7 words per panel.
- No "Clipped for Christ" branding, label or watermark on the videos.
- **Style presets by lane** (Jacob, 2026-11-30, in `style_presets` in `styles/style-guide.json`): A1 Highlighter for hard truths, C1 Electric periwinkle for general teaching, D1 Debate red chip for apologetics and debate. S1 Sermon cinematic (Midnight Gold) for preaching clips: footage in a rounded letterbox, small serif hook, stacked serif captions with a gold key word, and cutaways of creation footage from `broll/creation/` (added 2026-12-01; rules in `cutaways.creation_broll`). S2 Storybook cutaway (added 2026-12-03) for sermons where the preacher tells a Bible story: full 9:16 sermon footage hard-cut against hand-built 2D cartoon scenes of that story. Never depict Jesus; show him only through symbols. Give every bright color a dark outline or a solid block behind it, and use at most two bright colors per clip. Add a thin progress bar (no timer text). No "hold for 2×" label.
- Use the settings in `styles/style-guide.json`. Center titles and headings horizontally, keep them at least 200 px from the top of a 1080×1920 export, and use the periwinkle (#C2CBFF) bold style with a dark outline.
- **Top shift (Jacob, 2026-12-04).** TikTok's Following/For You bar was covering the hook, so every renderer now moves the hook and the footage (and the S1 frame top) down by `top_shift.px` (120) in `styles/style-guide.json`. Captions stay where they were, unless the stacked footage would reach them. This applies to new renders only; clips rendered before 2026-12-04 keep the old layout.

## Descriptions

Write each description in this order:

1. **Hook line.** Restate the question or claim in one line.
2. **Short devotional paragraph** (2–4 sentences). Say what the clip teaches and name the verse, quoting it when it helps.
3. **A question to the viewer** that invites a real answer, like "Have you ever felt God refining you through a hard season?". Avoid vague prompts like "Thoughts?".
4. **For a series:** "Part X of Y".
5. **Credit and hashtags.** The source channel hashtag first, then `#jesus #god #faith #christiantiktok #gospel`.

Credit the source channel by its channel name as a hashtag, not the speaker's personal name. Use `#NeedGodNet` for needgod.net, `#DesiringGod` for Desiring God, `#2819Church` for 2819 Church, `#TrueChristianMinistry` for True Christian Ministry, `#GodLogicApologetics` for GodLogic Apologetics, `#LakepointeChurch` for Lakepointe Church, and `#BryceCrawfordPodcast` for Bryce Crawford Podcast. Use `#BryceCrawford` when the source channel is Bryce Crawford himself. For any other channel, remove spaces and punctuation from its name to form the hashtag. `sources/channel-list.md` lists the hashtag for every approved channel.

Do not include original video links or @ mentions in published descriptions on YouTube Shorts, TikTok or Instagram Reels. Keep source URLs in the internal research and edit records.

When a clip already has approved description copy, keep it and only add what this format is missing.
