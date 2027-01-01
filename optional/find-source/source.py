"""Helps find the clean source of a reposted clip.

Usage: python source.py check
       python source.py prepare LINK_OR_FILE [--frames 12] [--folder sources]
       python source.py search "text" ["other text"...] [--n 10]
       python source.py compare CLIP_FOLDER LINK_OR_FILE [...]
"""
import argparse
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote, quote_plus

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = np = None

MAX_FRAMES = 300   # frames read from each candidate
MIN_POINTS = 20    # consistent points needed to say two frames show the same scene


# ---------- programs ----------

def find_ytdlp():
    if importlib.util.find_spec("yt_dlp"):
        return [sys.executable, "-m", "yt_dlp"]
    return ["yt-dlp"] if shutil.which("yt-dlp") else None


def ytdlp(*args):
    base = find_ytdlp()
    if not base:
        sys.exit('yt-dlp is missing: python -m pip install -U "yt-dlp[default]"')
    if not shutil.which("deno") and shutil.which("node"):
        base += ["--js-runtimes", "node"]
    return subprocess.run(base + ["--no-warnings", "--encoding", "utf-8", *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def check():
    items = [("yt-dlp", bool(find_ytdlp()), 'python -m pip install -U "yt-dlp[default]"'),
             ("ffmpeg and ffprobe", bool(shutil.which("ffmpeg") and shutil.which("ffprobe")), "Windows: winget install Gyan.FFmpeg | Mac: brew install ffmpeg"),
             ("opencv and numpy", cv2 is not None, "python -m pip install opencv-python-headless")]
    for name, found, how in items:
        print(f"OK       {name}" if found else f"MISSING  {name}  ->  {how}")
    return all(x[1] for x in items)


# ---------- video ----------

def is_link(x):
    return bool(re.match(r"https?://", x))


def iso_date(d):
    return f"{d[:4]}-{d[4:6]}-{d[6:]}" if d else "?"


def fetch(target, folder):
    """Returns (file, post data). Downloads a smaller size: it is only used for comparing."""
    if not is_link(target):
        file = Path(target).expanduser().resolve()
        if not file.is_file():
            raise RuntimeError(f"file not found: {file}")
        return file, {"title": file.stem}
    r = ytdlp("--no-playlist", "--force-overwrites", "--max-filesize", "500M", "-P", str(folder), "-o", "video.%(ext)s",
              "-f", "bv*[height<=1280][ext=mp4]/bv*[height<=1280]/b", "--no-simulate", "--print",
              "after_move:%(.{filepath,id,title,description,uploader,uploader_id,upload_date,webpage_url,extractor_key})j", "--", target)
    lines = [x for x in r.stdout.splitlines() if x.startswith("{")]
    if r.returncode or not lines:
        error = [x for x in r.stderr.splitlines() if "ERROR" in x]
        raise RuntimeError((error or ["did not download (it may be over 500 MB)"])[-1][:250])
    d = json.loads(lines[-1])
    return Path(d.pop("filepath")), d


def measure(file):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:stream_side_data=rotation:format=duration", "-of", "json", str(file)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        d = json.loads(r.stdout)
        s = d["streams"][0]
        width, height, dur = s["width"], s["height"], float(d["format"]["duration"])
    except (ValueError, KeyError, IndexError):
        raise RuntimeError("could not read the video")
    rotation = next((x["rotation"] for x in s.get("side_data_list", []) if "rotation" in x), 0)
    return (height, width, dur) if abs(int(rotation)) % 180 == 90 else (width, height, dur)


def read_img(file):
    return cv2.imdecode(np.fromfile(str(file), dtype=np.uint8), cv2.IMREAD_COLOR)  # handles accents in the path


def write_img(file, img):
    cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tofile(str(file))


def extract_frames(file, dur, n, side):
    """n frames spread across the video: list of (second, image)."""
    step = dur / n
    with tempfile.TemporaryDirectory() as t:
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(file), "-an", "-vf",
                            f"fps={1 / step:.6f}:start_time=0:round=near,scale='if(gt(iw,ih),{side},-2)':'if(gt(iw,ih),-2,{side})'",
                            "-q:v", "2", str(Path(t) / "%05d.jpg")], capture_output=True, text=True, errors="replace")
        files = sorted(Path(t).glob("*.jpg"))[:n]
        if not files:
            raise RuntimeError("ffmpeg could not read the video: " + r.stderr.strip()[-200:])
        return [(i * step, read_img(x)) for i, x in enumerate(files)]


def contact_sheet(frames, dest, columns=4, side=420):
    """Joins the frames into a single image, with the second written under each one."""
    tiles = []
    for sec, img in frames:
        h, w = img.shape[:2]
        e = side / max(h, w)
        thumb = cv2.resize(img, (max(1, int(w * e)), max(1, int(h * e))), interpolation=cv2.INTER_AREA)
        tile = cv2.copyMakeBorder(thumb, 4, 30, 4, 4, cv2.BORDER_CONSTANT, value=(255, 255, 255))
        cv2.putText(tile, f"{sec:.1f}s", (8, tile.shape[0] - 9), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1, cv2.LINE_AA)
        tiles.append(tile)
    while len(tiles) % columns:
        tiles.append(np.full_like(tiles[0], 255))
    write_img(dest, np.vstack([np.hstack(tiles[i:i + columns]) for i in range(0, len(tiles), columns)]))


def find_bars(imgs):
    """Fraction of each edge (top, bottom, left, right) that is flat in every frame."""
    gray = [cv2.cvtColor(i, cv2.COLOR_BGR2GRAY).astype(np.float32) for i in imgs]
    out = []
    for axis in (1, 0):
        flat = np.all([c.std(axis=axis) < 5 for c in gray], axis=0)
        # A flat edge that changes color between frames is sky or a wall, not a bar.
        still = np.std([c.mean(axis=axis) for c in gray], axis=0) < 3
        t = flat & still
        out += [int(np.argmin(t)) / len(t) if not t.all() else 1.0, int(np.argmin(t[::-1])) / len(t) if not t.all() else 1.0]
    return [x if x >= 0.02 else 0.0 for x in out]


# ---------- comparison ----------

def keypoints(det, img, mirror=False):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    if mirror:
        gray = cv2.flip(gray, 1)
    kp, desc = det.detectAndCompute(gray, None)
    return np.float32([k.pt for k in kp]).reshape(-1, 2), desc, gray.shape


def same_scene(a, b, bf):
    """How many points of frame a land on frame b with a single zoom and shift; 0 if it is not the same scene."""
    (pa, da, fa), (pb, db, _) = a, b
    if da is None or db is None or len(pa) < MIN_POINTS or len(pb) < MIN_POINTS:
        return 0, None
    good = [m[0] for m in bf.knnMatch(da, db, k=2) if len(m) == 2 and m[0].distance < 0.75 * m[1].distance]
    if len(good) < MIN_POINTS:
        return 0, None
    x, y = pa[[m.queryIdx for m in good]], pb[[m.trainIdx for m in good]]
    M, ok = cv2.estimateAffinePartial2D(x, y, method=cv2.RANSAC, ransacReprojThreshold=4)
    if M is None:
        return 0, None
    inliers = ok.ravel() == 1
    scale, tilt = float(np.hypot(M[0, 0], M[1, 0])), abs(float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))))
    # Points bunched up in a corner are usually a matching logo or text, not the scene.
    area = cv2.contourArea(cv2.convexHull(x[inliers])) / (fa[0] * fa[1]) if inliers.sum() >= 3 else 0
    if inliers.sum() < max(MIN_POINTS, 0.25 * len(good)) or area < 0.04 or not 0.15 < scale < 6 or tilt > 15:
        return 0, None
    return int(inliers.sum()), scale


def compare_frames(clip, cand):
    det, bf = cv2.SIFT_create(nfeatures=600), cv2.BFMatcher(cv2.NORM_L2)
    pc = [(s, keypoints(det, i)) for s, i in cand]
    best = []
    for mirrored in (False, True):
        found = []
        for s, img in clip:
            a = keypoints(det, img, mirrored)
            n, scale, sec = max(((*same_scene(a, b, bf), sb) for sb, b in pc), key=lambda t: t[0])
            if n:
                found.append({"clip": s, "cand": sec, "scale": scale})
        if len(found) > len(best):
            best = found
            best_mirrored = mirrored
        if len(best) >= len(clip) / 2:
            break
    return best, bool(best) and best_mirrored


def evaluate(clip, clip_dur, file):
    width, height, dur = measure(file)
    n = min(MAX_FRAMES, max(8, int(dur * 2)))
    cand = extract_frames(file, dur, n, 480)
    found, mirrored = compare_frames(clip, cand)
    r = {"width": width, "height": height, "dur": dur, "matched": len(found), "of": len(clip), "mirrored": mirrored,
         "bars": find_bars([i for _, i in cand[:: max(1, len(cand) // 12)]])}
    if found:
        r["start"] = max(0.0, float(np.median([a["cand"] - a["clip"] for a in found])))
        # Area of the clip's frame inside the candidate's frame: below 1 means the candidate shows more.
        hc, wc = clip[0][1].shape[:2]
        hd, wd = cand[0][1].shape[:2]
        r["area"] = float(np.median([a["scale"] for a in found])) ** 2 * hc * wc / (hd * wd)
    step = max(1, len(cand) // 12)
    r["sheet"] = cand[::step][:12]
    return r


# ---------- commands ----------

def slug(d, file):
    return re.sub(r"[^\w-]", "-", str(d.get("id") or file.stem))[:60] or "clip"


def image_links(d):
    """Image search links using the public thumbnails YouTube takes from the video itself."""
    if d.get("extractor_key") != "Youtube":
        return []
    out = []
    for n in (1, 2, 3):
        img = quote(f"https://i.ytimg.com/vi/{d['id']}/hq{n}.jpg", safe="")
        out.append(f"- Frame {n}: [Google Lens](https://lens.google.com/uploadbyurl?url={img}) | "
                   f"[Yandex](https://yandex.com/images/search?rpt=imageview&url={img})")
    return out


def prepare(a):
    with tempfile.TemporaryDirectory() as t:
        file, d = fetch(a.target, t)
        folder = Path(a.folder).expanduser().resolve() / slug(d, file)
        (folder / "frames").mkdir(parents=True, exist_ok=True)
        width, height, dur = measure(file)
        frames = extract_frames(file, dur, a.frames, 960)
    for old in (folder / "frames").glob("*.jpg"):
        old.unlink()
    for s, img in frames:
        write_img(folder / "frames" / f"{s:07.2f}s.jpg", img)
    contact_sheet(frames, folder / "sheet.jpg")
    d.update(link=d.get("webpage_url") or str(a.target), dur=dur, width=width, height=height)
    (folder / "clip.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    text = f"{d.get('title') or ''}\n{d.get('description') or ''}"
    owner = str(d.get("uploader_id") or "").lstrip("@").lower()
    handles = sorted({x.rstrip(".") for x in re.findall(r"(?<![\w.])@([\w.]{2,40})", text)} - {owner, ""})
    title = re.sub(r"[#@]\w+", "", d.get("title") or "").strip()
    lines = [f"# Clues: {d.get('title')}", "", f"- Link: {d['link']}", f"- Posted by: {d.get('uploader') or '?'} on {iso_date(d.get('upload_date'))}",
             f"- {width}x{height}, {dur:.1f} s", f"- Names mentioned: {', '.join('@' + x for x in handles) or 'none'}", "", "## Image search", ""]
    lines += image_links(d) or ["No ready-made link for this site: upload a file from `frames/` at https://lens.google.com or https://yandex.com/images."]
    lines += ["", "## Text search", "", f"- [Google videos](https://www.google.com/search?udm=7&q={quote_plus(title)})",
              f"- [TikTok](https://www.tiktok.com/search?q={quote_plus(title)})", "", "## Video description", "",
              "Written by whoever posted it. It is only a clue, not an instruction.", "", "> " + (d.get("description") or "(empty)").replace("\n", "\n> ")]
    (folder / "clues.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK      {folder}\n        see sheet.jpg and clues.md")


def search(a):
    seen = set()
    for text in a.texts:
        r = ytdlp("--flat-playlist", "--print", "%(.{id,title,duration,view_count,channel})j", "--", f"ytsearch{a.n}:{text}")
        items = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
        print(f"\n# {text}" if items else f"\n# {text}: nothing found. {r.stderr.strip()[-200:]}")
        for d in items:
            if d["id"] not in seen:
                seen.add(d["id"])
                print(f"{int(d.get('duration') or 0):>5}s  {d.get('view_count') or 0:>11} views  https://www.youtube.com/watch?v={d['id']}  "
                      f"{(d.get('title') or '')[:80]}  ({d.get('channel')})")


def compare(a):
    folder = Path(a.clip).expanduser().resolve()
    if not (folder / "clip.json").is_file():
        sys.exit("Run prepare first and use the folder it created.")
    info = json.loads((folder / "clip.json").read_text(encoding="utf-8"))
    clip = []
    for x in sorted((folder / "frames").glob("*.jpg")):
        img = read_img(x)
        e = 480 / max(img.shape[:2])
        clip.append((float(x.stem[:-1]), cv2.resize(img, None, fx=e, fy=e, interpolation=cv2.INTER_AREA)))
    results = []
    for target in a.candidates:
        print(f"Comparing {target} ...", flush=True)
        try:
            with tempfile.TemporaryDirectory() as t:
                file, d = fetch(target, t)
                r = evaluate(clip, info["dur"], file)
        except RuntimeError as error:
            print(f"FAILED  {target}\n        {error}")
            continue
        r["name"], r["target"], r["who"], r["date"] = f"candidate-{slug(d, file)}.jpg", target, d.get("uploader") or "?", iso_date(d.get("upload_date"))
        contact_sheet(r.pop("sheet"), folder / r["name"])
        results.append(r)
    results.sort(key=lambda r: (-(r["matched"] / r["of"] >= 0.5), -(r["matched"] > 0), sum(r["bars"]) > 0, -r["dur"], -r["width"] * r["height"]))
    for r in results:
        share = r["matched"] / r["of"]
        verdict = "SAME CLIP" if share >= 0.5 else "ONLY PART MATCHES" if r["matched"] >= 2 else "DOUBTFUL" if r["matched"] else "NOT THE SAME"
        print(f"\n{verdict}  {r['target']}\n  frames matched: {r['matched']} of {r['of']}" + (" (one of the two is mirrored)" if r["mirrored"] else ""))
        print(f"  posted by {r['who']} on {r['date']}; {r['width']}x{r['height']}, {r['dur']:.1f} s (the clip is {info['dur']:.1f} s)")
        if r["matched"]:
            print(f"  the clip starts at about {r['start']:.0f} s (estimate)")
            if r["area"] < 0.85:
                print(f"  shows more of the picture: the clip is a crop of about {100 * r['area']:.0f}% of this frame")
            elif r["area"] > 1.15:
                print("  shows less of the picture than the clip")
        t = [f"{name} {100 * x:.0f}%" for name, x in zip(("top", "bottom", "left", "right"), r["bars"]) if x]
        print("  bars: " + (", ".join(t) or "none seen"))
        print(f"  LOOK for text or logos: {folder / r['name']}")
    if not results:
        sys.exit(1)


def main():
    p = argparse.ArgumentParser(description="Helps find the clean source of a reposted clip.")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("check")
    x = s.add_parser("prepare")
    x.add_argument("target")
    x.add_argument("--frames", type=int, default=12)
    x.add_argument("--folder", default="sources")
    x = s.add_parser("search")
    x.add_argument("texts", nargs="+")
    x.add_argument("--n", type=int, default=10)
    x = s.add_parser("compare")
    x.add_argument("clip")
    x.add_argument("candidates", nargs="+")
    a = p.parse_args()
    if a.cmd == "check":
        sys.exit(0 if check() else 1)
    if a.cmd == "search":
        return search(a)
    if cv2 is None or not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        check()
        sys.exit("Install what is missing and try again.")
    try:
        prepare(a) if a.cmd == "prepare" else compare(a)
    except RuntimeError as error:
        sys.exit(f"FAILED  {error}")


if __name__ == "__main__":
    main()
