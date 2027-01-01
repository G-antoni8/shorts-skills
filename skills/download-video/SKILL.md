---
name: download-video
description: "Downloads a video (or just the audio as mp3) from a YouTube, TikTok, Instagram, X or other link, using yt-dlp, and logs where it came from. Use on /download-video, or when the person sends a link and asks to download the video or the audio."
---

# download-video

Reply in the person's language.

The program is `download.py`, in the same folder as this SKILL.md. Use its full path in the commands.

1. The first time, check the programs: `python "<this skill's folder>/download.py" --check`
   - If something is missing, show the person the install commands (Windows: `winget install Gyan.FFmpeg`, `winget install DenoLand.Deno` and `python -m pip install -U "yt-dlp[default]"`; Mac: `brew install ffmpeg deno yt-dlp`) and install only with their OK.
   - On Mac and Linux the command is usually `python3`.
2. Download: `python "<this skill's folder>/download.py" "LINK" --name short-name`
   - Several links: all on the same line. Audio only: `--audio`. Smaller file: `--max 1280`.
   - Saves to `downloads`, in the open folder. To save elsewhere: `--folder "PATH"`.
   - Where each video came from is logged in `SOURCES.csv`, in the same folder.
3. Check that it printed `OK` and say where the file is.

## Rules
- Download only the links the person asked for.
- Other people's videos have owners: do not repost or publish them without permission or a license. Say so if the person wants to do that.
- If the site asks for a login or the video is private, stop and say so. Do not use cookies or passwords.
- If a site that used to work stops working, yt-dlp may be out of date. Suggest the update: `python -m pip install -U "yt-dlp[default]"`.
