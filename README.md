# Shorts Skills for Claude Code

`#ClaudeCode` `#AISkills` `#YouTubeShorts` `#ComputerVision` `#OpenCV` `#Python` `#ContentCreation`

```
/download-video    paste a link, get the video or just the audio
/analyze-channel   paste a channel, see what actually works there
/find-source       paste a reposted clip, find the full version with no text or bars
```

Skills that help you research and collect material for YouTube Shorts, TikToks and Reels: download a video from a link, see what works on a channel, and trace a reposted clip back to a clean, full version.

| Skill | What it does | |
|---|---|---|
| `/download-video` | Downloads the video, or just the audio, from a YouTube, TikTok, Instagram, X or other link, and logs where it came from | core |
| `/analyze-channel` | Shows a YouTube channel's most viewed videos, what beat the median, the posting pace and the credits | optional |
| `/find-source` | Looks for where a reposted clip came from: the full version, with no text or bars, checked by comparing frames | optional |

## Install

Works only in **Claude Code on a computer** (the Code tab of the app, or the terminal), not in the website chat or on a phone.

1. On this page, click **Code**, then **Download ZIP**. Leave the file in your Downloads folder.
2. Open Claude Code and write:

   > Extract the shorts-skills-main.zip in my Downloads folder, read INSTALL.md and install it for me.

3. It shows what is missing, asks whether you want the optional part, and asks for your permission.
4. When it is done, close and reopen Claude.

To install by hand, with Python, ffmpeg and yt-dlp already on the computer: `python install.py`, or `python install.py --optional` for everything.

## Use

```
/download-video LINK
/analyze-channel https://www.youtube.com/@channel
/find-source SHORT-LINK
```

You can combine them: "analyze this channel and find the source of its 5 most viewed".

## What to expect from find-source

- It does not always find one. Some clips only survive with text on top, and it will tell you so.
- "Same clip" means the frames match. It does not prove who filmed it.
- Text and logos are checked by Claude, by looking at the frames. Take a look yourself too.
- Image search (Google Lens, Yandex) works best when Claude has a browser. Without one, it asks you to open the links.

## Please note

- Downloading a video or finding its source **does not give you the right to repost it**. Ask the owner for permission, or use freely licensed video.
- Private videos, or ones that need a login, will not download. Nothing here uses passwords, cookies or keys.
- Stopped working? Update: `python -m pip install -U "yt-dlp[default]"`

---

## Under the hood

The interesting part is `find-source`. Reposted clips are cropped, zoomed, mirrored, recompressed and covered in captions, so file hashes and plain pixel comparison are useless. It treats the problem as **geometry** instead: if two frames show the same scene, a single zoom and shift should map one onto the other.

```mermaid
flowchart LR
    A[Reposted clip] --> B[12 evenly spaced frames]
    B --> C[Clues: credits, image search, text search]
    C --> D[Candidate videos]
    D --> E[Sample up to 300 frames each]
    B --> F[SIFT keypoints]
    E --> F
    F --> G[Ratio test + RANSAC]
    G --> H[Verdict, start time, crop, bars]
    H --> I[Claude looks at the frames for text and logos]
```

**1. Sampling.** FFmpeg pulls 12 frames from the clip and about 2 per second from each candidate, capped at 300, all compared at 480 px on the long side.

**2. Local features.** Each frame becomes up to 600 [SIFT](https://docs.opencv.org/4.x/da/df5/tutorial_py_sift_intro.html) keypoints. These descriptors tolerate scaling, compression and partial occlusion, so a caption hides a few points without breaking the match.

**3. Matching.** Every clip frame is compared with every sampled candidate frame by brute-force nearest neighbours (L2). Lowe's ratio test, at 0.75, drops ambiguous matches.

**4. Geometric check.** RANSAC fits a 4-parameter transform (zoom, rotation, x and y shift) and keeps only the points that agree with it. A pair of frames counts as the same scene when:

- at least 20 points, and at least 25% of the matches, agree;
- those points cover at least 4% of the frame, which helps reject pairs that share only a logo or a caption;
- the zoom is plausible and the tilt is under 15°.

If fewer than half the frames match, it tries again with the clip mirrored, a common repost trick.

**5. What the geometry reveals.** The same transform gives more than a yes or no:

| Output | How it is computed |
|---|---|
| Verdict | `SAME CLIP` when at least half of the clip's frames match |
| Where the clip starts | median time offset between matched frames |
| How much was cropped | zoom² × the ratio of frame areas, so 49% means the repost kept about half the picture |
| Black bars | edge rows and columns that stay flat and unchanged in the sampled frames |

**6. Visual review.** Geometry cannot tell a clean frame from a captioned one. The script builds a contact sheet for each candidate, and Claude looks at it to judge text, logos and watermarks.

### Tests

| Case | Frames matched | Result |
|---|---|---|
| Real repost (captioned, black bar) vs the sanctuary's own post | 12 of 12 | same clip, clean and longer |
| Two unrelated Shorts | 0 of 12 | not the same |
| Synthetic: 30% crop + caption | 12 of 12 | same clip, crop measured at 49% of the area |
| Synthetic: 30% crop + caption + mirrored | 12 of 12 | same clip, mirroring detected |
| Synthetic: source shrunk inside black bars | 11 of 12 | same clip, 12% bars detected |
| Synthetic: different part of the same edited video | 0 of 12 | not the same |

A small set of checks, not a benchmark. Known limits: very dark, blurry or flat scenes give few keypoints, and a static shot makes the start time a rough estimate.

**Stack:** Python, [OpenCV](https://opencv.org), NumPy, [FFmpeg](https://ffmpeg.org), [yt-dlp](https://github.com/yt-dlp/yt-dlp), Claude Code skills. No API keys.

## Credits

Created by Gabe ([@G-antoni8](https://github.com/G-antoni8)).
