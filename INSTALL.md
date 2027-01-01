# Installing the Shorts skills (steps for Claude)

The person asked you to install these skills on their computer. Reply in the person's language, in short steps; they may be a beginner.

This only works in Claude Code running on the person's computer (the Code tab of the app, or the terminal). If you are in the website chat, on a phone or in a cloud session, stop and explain that.

## 1. See what is missing (installs nothing)

Read the `SKILL.md` and `.py` files in `skills/` and `optional/`. Then check for Python (3.9 or newer), ffmpeg, deno or node, and yt-dlp:

- Windows: `python --version`. If it opens the Microsoft Store or gives an error, Python is not installed.
- Mac/Linux: `python3 --version`.
- Once Python works: `python skills/download-video/download.py --check` shows the rest.

## 2. Ask for the OK

Ask whether the person also wants the optional part: `analyze-channel` (analyzes a YouTube channel) and `find-source` (finds the clean version of a reposted clip). `find-source` needs one more program, OpenCV.

Show the list of only what is missing and ask whether you can install it. Wait for the yes. Do not install what is already there.

## 3. Install only what is missing

Windows (PowerShell):

```powershell
winget install --id Python.Python.3.12 -e --accept-package-agreements --accept-source-agreements
winget install --id Gyan.FFmpeg -e --accept-package-agreements --accept-source-agreements
winget install --id DenoLand.Deno -e --accept-package-agreements --accept-source-agreements
```

An open terminal does not see newly installed programs. Before using them, refresh the PATH **in the same command** (each new command may need this until the app is reopened):

```powershell
$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')
python -m pip install -U "yt-dlp[default]"
```

Mac with Homebrew: `brew install python ffmpeg deno yt-dlp`. Without Homebrew, show https://brew.sh and let the person install it.

Linux: `ffmpeg` from the system package manager and `yt-dlp` with `pipx install "yt-dlp[default]"`.

If a password prompt or a system permission window appears, the person is the one who answers it.

Only if they wanted the optional part, in the same Python: `python -m pip install opencv-python-headless`. If the system refuses `pip` (common on Mac and Linux), create an environment with `python3 -m venv ~/.shorts-venv`, install `"yt-dlp[default]" opencv-python-headless` in it and use its Python to run the skills.

## 4. Copy the skills

In this repository's folder: `python install.py`, or `python install.py --optional` to include the optional part. It copies them to `~/.claude/skills/`. If it says `ALREADY EXISTS`, ask before using `--update`, which replaces them.

## 5. Test

1. `python "<skills>/download-video/download.py" --check` must show `OK` for yt-dlp and ffmpeg.
2. With the optional part: `python "<skills>/find-source/source.py" check` must show `OK` for everything.
3. Ask the person for a short link and download it with `--folder` pointing to their Downloads folder. It must print `OK`.

## 6. Wrap up

Say what was installed and where. Ask the person to fully close and reopen the Claude app and then, in a new conversation, write `/download-video` followed by the link. If you installed the optional part, introduce `/analyze-channel` and `/find-source` too.
