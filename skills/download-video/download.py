"""Downloads videos from links with yt-dlp and logs where they came from in SOURCES.csv.

Usage: python download.py LINK [LINK...] [--name NAME] [--folder FOLDER] [--audio] [--max 1920]
       python download.py --check
"""
import argparse
import csv
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


def find_ytdlp():
    if importlib.util.find_spec("yt_dlp"):
        return [sys.executable, "-m", "yt_dlp"]
    return ["yt-dlp"] if shutil.which("yt-dlp") else None


def check():
    js = next((x for x in ("deno", "node") if shutil.which(x)), None)
    items = [("yt-dlp", bool(find_ytdlp()), "required"),
             ("ffmpeg", bool(shutil.which("ffmpeg")), "required"),
             ("deno or node", bool(js), "recommended for YouTube")]
    for name, found, note in items:
        print(f"{'OK      ' if found else 'MISSING '} {name} ({note})")
    return items[0][1] and items[1][1]


def download(link, folder, name, audio, max_height):
    template = (name.replace("%", "%%") if name else "%(title).60B-%(id)s") + ".%(ext)s"
    cmd = find_ytdlp() + ["--no-warnings", "--no-playlist", "--windows-filenames", "--force-overwrites",
                          "--max-filesize", "500M", "-P", str(folder), "-o", template, "--encoding", "utf-8",
                          "--no-simulate", "--print",
                          "after_move:%(.{filepath,webpage_url,uploader,upload_date,title})j"]
    if not shutil.which("deno") and shutil.which("node"):
        cmd += ["--js-runtimes", "node"]
    if audio:
        cmd += ["-x", "--audio-format", "mp3"]
    else:
        cmd += ["-f", f"bv*[height<={max_height}]+ba/b[height<={max_height}]/b", "-S", "vcodec:h264,res,acodec:aac",
                "--merge-output-format", "mp4"]
    # For audio, if the separate track fails, try again by extracting the sound from the full video.
    for extra in ([], ["-f", "b"]) if audio else ([],):
        r = subprocess.run(cmd + extra + ["--", link], capture_output=True, text=True, encoding="utf-8", errors="replace")
        lines = [x for x in r.stdout.splitlines() if x.startswith("{")]
        if lines and not r.returncode:
            break
    if r.returncode or not lines:
        error = [x for x in r.stderr.splitlines() if "ERROR" in x]
        print(f"FAILED  {link}\n        {(error or ['nothing downloaded (it may be over 500 MB)'])[-1][:250]}")
        return False
    d = json.loads(lines[-1])
    file = Path(d["filepath"])
    sources = folder / "SOURCES.csv"
    rows = []
    if sources.exists():
        with open(sources, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f, delimiter=";"))[1:]
    rows = [x for x in rows if x and x[0] != file.name]
    day = d.get("upload_date") or ""
    rows.append([file.name, d.get("webpage_url") or link, d.get("uploader") or "", day and f"{day[:4]}-{day[4:6]}-{day[6:]}",
                 (d.get("title") or "").replace("\n", " "), date.today().isoformat()])
    with open(sources, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["file", "link", "posted by", "posted on", "title", "downloaded on"])
        w.writerows(sorted(rows))
    print(f"OK      {file}  ({file.stat().st_size / 1e6:.1f} MB)")
    return True


def main():
    p = argparse.ArgumentParser(description="Downloads videos from links with yt-dlp.")
    p.add_argument("links", nargs="*")
    p.add_argument("--name", help="file name, without extension (with several links: name-01, name-02...)")
    p.add_argument("--folder", default="downloads", help="where to save (default: downloads in the current folder)")
    p.add_argument("--audio", action="store_true", help="audio only, as mp3")
    p.add_argument("--max", type=int, default=1920, help="maximum video height")
    p.add_argument("--check", action="store_true", help="only check whether the programs are installed")
    a = p.parse_args()
    if a.check:
        sys.exit(0 if check() else 1)
    if not a.links:
        p.error("missing the link")
    if not (find_ytdlp() and shutil.which("ffmpeg")):
        check()
        sys.exit("Install what is missing (see the SKILL.md in this folder) and reopen the terminal.")
    bad = [x for x in a.links if not re.match(r"https?://", x)]
    if bad:
        sys.exit(f"Not a link: {bad[0]}")
    folder = Path(a.folder).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=True)
    name = re.sub(r'[\\/:*?"<>|]', "-", a.name) if a.name else None
    ok = [download(x, folder, f"{name}-{n:02d}" if name and len(a.links) > 1 else name, a.audio, a.max)
          for n, x in enumerate(a.links, 1)]
    sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    main()
