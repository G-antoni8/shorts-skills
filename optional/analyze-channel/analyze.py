"""Analyzes a YouTube channel with yt-dlp, no API key.

Usage: python analyze.py CHANNEL_LINK [--tab shorts|videos] [--top 20] [--limit N] [--folder analysis]
"""
import argparse
import csv
import importlib.util
import json
import re
import shutil
import statistics
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

NO_VIEWS_LIMIT = 60  # how many videos to open one by one when the channel list comes without view counts

# Matches credits written in English, Portuguese or Spanish.
CREDIT = re.compile(r"(?<!\w)(?:cr[eé]dit\w*|cr[eé]ditos? a|v[ií]a|cortes[ií]a|fonte|fuente|source|original|cr\.?|by|por|📷|🎥|📹)"
                    r"\s*(?:de|do|da|to|by|video|v[ií]deo)?\s*[:：\-]?\s*@([\w.]{2,40})", re.I)


def ytdlp(*args):
    if importlib.util.find_spec("yt_dlp"):
        base = [sys.executable, "-m", "yt_dlp"]
    elif shutil.which("yt-dlp"):
        base = ["yt-dlp"]
    else:
        sys.exit('yt-dlp is missing: python -m pip install -U "yt-dlp[default]"')
    if not shutil.which("deno") and shutil.which("node"):
        base += ["--js-runtimes", "node"]
    return subprocess.run(base + ["--no-warnings", "--encoding", "utf-8", *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def tab_url(link, tab):
    """Takes @name, a channel link or a link to one of its tabs, and returns the link of the requested tab."""
    if link.startswith("@"):
        link = "https://www.youtube.com/" + link
    m = re.match(r"https?://(?:www\.|m\.)?youtube\.com/(@[^/?#]+|(?:channel|c|user)/[^/?#]+)", link)
    if not m:
        sys.exit("That does not look like a channel link. Example: https://www.youtube.com/@name")
    return f"https://www.youtube.com/{m.group(1)}/{tab}"


def credits(text, channel=""):
    found = {x.rstrip(".") for x in CREDIT.findall(text or "")}
    return sorted(x for x in found if x.lower() != channel.lstrip("@").lower())


def thousands(n):
    return "?" if n is None else f"{n:,}"


def iso_date(d):
    return f"{d[:4]}-{d[4:6]}-{d[6:]}"


def cell(t):
    return re.sub(r"\s+", " ", str(t or "")).replace("|", "/").replace("[", "(").replace("]", ")")


def get_details(ids):
    def part(batch):
        return ytdlp("--ignore-errors", "--skip-download", "--print",
                     "%(.{id,duration,upload_date,description,view_count,like_count,comment_count,channel_follower_count})j",
                     *[f"https://www.youtube.com/watch?v={i}" for i in batch]).stdout

    result = {}
    with ThreadPoolExecutor(3) as pool:
        for text in pool.map(part, [x for x in (ids[i::3] for i in range(3)) if x]):
            for line in text.splitlines():
                if line.startswith("{"):
                    d = json.loads(line)
                    result[d["id"]] = d
    return result


def report(info, videos, top, det, recent, tab, limit):
    channel = info.get("channel") or info.get("title") or "channel"
    with_views = [v for v in videos if v.get("view_count") is not None]
    median = statistics.median(v["view_count"] for v in with_views) if with_views else 0
    scope = f"the {len(videos)} most recent (partial look)" if limit and len(videos) >= limit else f"{len(videos)}, the whole tab"
    out = [f"# Analysis of {channel}", "", f"Made on {date.today().isoformat()}. Tab {tab}: {scope}.", "", "## Numbers", "",
           f"- Subscribers: {thousands(info.get('channel_follower_count'))}",
           f"- Median views: {thousands(int(median))} (half of the videos are below this)"]
    if with_views:
        total = sum(v["view_count"] for v in with_views)
        top_tenth = sorted((v["view_count"] for v in with_views), reverse=True)[:max(1, len(with_views) // 10)]
        if total:
            out.append(f"- The 10% most viewed add up to {100 * sum(top_tenth) / total:.0f}% of the views")
    dates = sorted({det[v["id"]]["upload_date"] for v in recent if det.get(v["id"], {}).get("upload_date")})
    all_dates = [det[v["id"]]["upload_date"] for v in recent if det.get(v["id"], {}).get("upload_date")]
    if len(all_dates) > 1:
        days = (datetime.strptime(dates[-1], "%Y%m%d") - datetime.strptime(dates[0], "%Y%m%d")).days
        out.append(f"- Pace: the {len(all_dates)} most recent came out over {days + 1} day(s); the last one on "
                   f"{iso_date(dates[-1])}")
    durations = [det[v["id"]]["duration"] for v in top if det.get(v["id"], {}).get("duration")]
    if durations:
        out.append(f"- Length of the most viewed: {min(durations):.0f} to {max(durations):.0f} s, median {statistics.median(durations):.0f} s")
    tags = Counter(t.lower() for v in top for t in set(re.findall(r"#\w+", f"{v.get('title')} {det.get(v['id'], {}).get('description') or ''}")))
    if tags:
        out.append("- Hashtags in the most viewed: " + ", ".join(f"{t} ({n})" for t, n in tags.most_common(8)))
    missing = [v for v in top if v["id"] not in det]
    if missing:
        out.append(f"- No details for {len(missing)} of the most viewed (YouTube did not respond): length, date and credit are blank")
    out += ["", f"## The {len(top)} most viewed", "", "| # | Video | Views | x median | Length | Date | Credit in the description |",
            "|---|---|---|---|---|---|---|"]
    for n, v in enumerate(top, 1):
        d = det.get(v["id"], {})
        day = d.get("upload_date")
        times = f"{v['view_count'] / median:.1f}" if median else "?"
        cred = ", ".join("@" + c for c in credits(d.get("description"), info.get("uploader_id") or "")) or "-"
        out.append(f"| {n} | [{cell(v.get('title'))}](https://www.youtube.com/watch?v={v['id']}) | {thousands(v['view_count'])} | {times} "
                   f"| {str(round(d['duration'])) + ' s' if d.get('duration') else '?'} "
                   f"| {iso_date(day) if day else '?'} | {cred} |")
    return "\n".join(out) + "\n"


def main():
    p = argparse.ArgumentParser(description="Analyzes a YouTube channel.")
    p.add_argument("channel", help="channel link or @name")
    p.add_argument("--tab", choices=["shorts", "videos"], default="shorts")
    p.add_argument("--top", type=int, default=20, help="how many of the most viewed to detail (default: 20)")
    p.add_argument("--limit", type=int, help="look at only the N most recent (default: all)")
    p.add_argument("--folder", default="analysis", help="where to save (default: analysis in the current folder)")
    a = p.parse_args()
    url = tab_url(a.channel, a.tab)
    print(f"Reading {url} ...", flush=True)
    r = ytdlp("--flat-playlist", "-J", *(["--playlist-end", str(a.limit)] if a.limit else []), "--", url)
    try:
        info = json.loads(r.stdout)
    except json.JSONDecodeError:
        info = None
    videos = [v for v in (info or {}).get("entries") or [] if v and v.get("id")]
    if not videos:
        error = [x for x in r.stderr.splitlines() if "ERROR" in x]
        sys.exit("FAILED  " + (error or [f"no videos in the {a.tab} tab; try the other tab"])[-1][:300])
    det = {}
    if all(v.get("view_count") is None for v in videos):
        # YouTube sometimes changes the page and the list comes without view counts: get them from each video.
        if len(videos) > NO_VIEWS_LIMIT and not a.limit:
            print(f"The list has {len(videos)} videos but came without view counts: looking at only the {NO_VIEWS_LIMIT} most recent (use --limit to change this).")
            a.limit = NO_VIEWS_LIMIT
            videos = videos[:NO_VIEWS_LIMIT]
        print(f"Reading the view counts of {len(videos)} videos, one by one (this can take a few minutes) ...", flush=True)
        det = get_details([v["id"] for v in videos])
        for v in videos:
            v["view_count"] = det.get(v["id"], {}).get("view_count")
        if all(v["view_count"] is None for v in videos):
            sys.exit("FAILED  YouTube did not provide the view counts. Update yt-dlp or try again later.")
    top = sorted((v for v in videos if v.get("view_count") is not None), key=lambda v: -v["view_count"])[:a.top]
    recent = videos[:10]
    ids = [i for i in dict.fromkeys(v["id"] for v in top + recent) if i not in det]
    if ids:
        print(f"{len(videos)} videos. Getting details for {len(ids)} (a few seconds each) ...", flush=True)
        det.update(get_details(ids))
    if info.get("channel_follower_count") is None:
        info["channel_follower_count"] = next((d["channel_follower_count"] for d in det.values() if d.get("channel_follower_count")), None)
    name = re.sub(r"[^\w.-]", "", (info.get("uploader_id") or info.get("channel") or info.get("id") or "channel").lstrip("@")) or "channel"
    folder = Path(a.folder).expanduser().resolve() / name
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "videos.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["title", "link", "views"])
        w.writerows([v.get("title"), f"https://www.youtube.com/watch?v={v['id']}", v.get("view_count")] for v in videos)
    (folder / "analysis.md").write_text(report(info, videos, top, det, recent, a.tab, a.limit), encoding="utf-8")
    print(f"OK      {folder / 'analysis.md'}")


if __name__ == "__main__":
    main()
