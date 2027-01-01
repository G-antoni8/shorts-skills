---
name: find-source
description: "Finds where the clip in a reposted Short or video came from: looks for a full, clean version (no text, bars or logo on top) and checks that it is the same video by comparing frames. Use on /find-source, or when the person sends a video and asks for the source, the original, the full video or the version without text."
---

# find-source

Reply in the person's language.

Goal: the **most complete and cleanest** version of the clip. It does not have to come from whoever filmed it, but if the author turns up, write it down.

The program is `source.py`, in the same folder as this SKILL.md. On Mac and Linux the command is usually `python3`. The first time: `python "<folder>/source.py" check`. If something is missing, show what it is and install only with the person's OK.

## Steps

1. **Prepare**: `python "<folder>/source.py" prepare "LINK or file"`
   Creates `sources/<id>/` with `frames/`, `sheet.jpg` (all the frames together) and `clues.md` (title, description, credits and search links).
2. **Look** at `sheet.jpg` and read `clues.md`. Note what appears (animal, place, action, clothes, signs) and any @ or watermark in the picture. If it cuts between different scenes, it is several clips: treat each one as its own search.
3. **Search**, in this order, until you have about 3 to 6 candidates:
   1. The @ in the credit or watermark: open the profile and look for the clip.
   2. Image search. With a browser available, open the links in `clues.md` or upload a frame from `frames/` to Google Lens and Yandex. Pick sharp frames and, if there is text on top, crop just the clean part. Without a browser, ask the person to open the links and send you the results.
   3. Text search: `python "<folder>/source.py" search "short description" "same description in another language"` lists YouTube videos. Use web search too. Try English and the language of the place where the clip seems to have been filmed.
   Prefer whatever is older, longer, or posted by an author, sanctuary or zoo.
4. **Compare**: `python "<folder>/source.py" compare "sources/<id>" "LINK1" "LINK2" ...`
   Says whether it is the same clip, at which second it starts, whether the candidate is longer, whether it shows more of the picture and whether it has bars. Saves a contact sheet for each one.
5. **Look at the sheet of every candidate that matched.** The program cannot see text or logos: you decide whether it is clean, by looking. Discard the ones with text, captions, a frame or a logo on top.
6. **Reply** with the link to the best one and one line for each point: clean or not, length, the second where the clip starts, who posted it and how certain you are. If there is only a version with text, say so and show the least bad one. If nothing matches, say "not found".
7. If the person wants the file, use the `download-video` skill with the chosen link.

## Certainty
- **Clean source**: the frames match and the sheet shows nothing on top.
- **Same clip, with something on screen**: the frames match, but it is not clean.
- **Likely**: it looks the same, but could not be compared (login, video taken down).
- **Not found**.
Never call it "the original" just because it matched: that proves it is the same video, not who filmed it.

## Rules
- Do not erase a watermark, logo or author name from a video. The idea is to find the clean version that already exists.
- Finding the source does not give the right to repost. Say who posted it, so the person can ask permission.
- Captcha, block or login request: stop on that site and try another. Do not use cookies or passwords.
- Do not keep going forever: after about 8 searches with no result, say what you tried and stop.
