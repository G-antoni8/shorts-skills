---
name: analyze-channel
description: "Analyzes a YouTube channel from its link: lists the Shorts or videos and shows the most viewed, what beats the median, the posting pace and which videos credit someone else. Use on /analyze-channel, or when the person sends a channel link and asks to analyze it, dig through it or see what works there."
---

# analyze-channel

Reply in the person's language.

The program is `analyze.py`, in the same folder as this SKILL.md. It needs yt-dlp (the same one download-video uses). On Mac and Linux the command is usually `python3`.

1. Run: `python "<this skill's folder>/analyze.py" "CHANNEL LINK"`
   - Default: the Shorts tab, with details for the 20 most viewed. Long videos: `--tab videos`. More or fewer details: `--top 10`.
   - Huge channel: `--limit 300` looks at only the 300 most recent. Tell the person it was a partial look.
   - If YouTube's list comes without view counts, the program opens the videos one by one and, without `--limit`, looks at only the 60 most recent. It says so on screen; pass that on to the person.
2. Read the `analysis.md` it creates in `analysis/<channel>/`. The full list is in `videos.csv`, in the same folder.
3. Reply briefly:
   - what the most viewed have in common (topic, title, length), naming the videos;
   - what went far above the median, which is the most useful signal;
   - how many credit someone;
   - 3 ideas for the person to make in their own way.
4. If the person wants the source of the clips, use the `find-source` skill on the links in the list. Start with a few (5), because each one takes time.

## Rules
- Keep numbers and guesses apart. The program sees views, not retention or earnings.
- The credit comes from the description and may not be whoever filmed it. Say so.
- If YouTube blocks the request or asks for a login, stop and say so. Do not use cookies or passwords.
