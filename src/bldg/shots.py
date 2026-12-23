"""Pictures of the model through the viewer, matched to photos: one browser for many cameras, the warp that turns a
centered render into a shifted or rolled photo's frame, and the overlays and contact sheets made from them."""
import functools
import http.server
import os
import sys
import threading
from pathlib import Path

from . import data
from .camera import QUALITY_GOOD
from .data import BldgError

WAIT_FIRST_MS = 3500  # parts fade in and the camera settles after the page loads
WAIT_NEXT_MS = 1500  # after moving the camera or changing the year in a loaded page


def _handler():
    from .cli import Handler
    return functools.partial(Handler, directory=str(data.REPO))


def render(building_id, jobs, quality="high", land=True):
    """Render each job {at, look, fov, inside, year, width, height, path} in one headless browser. Outside views go
    first: the inside view changes the light for the rest of the page. Returns (page errors, console warnings)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise BldgError("rendering needs Playwright", "pip install playwright, then python3 -m playwright install chromium (or set CHROME=/path/to/chrome)")
    if not (data.out_dir(building_id) / "timeline.glb").exists():
        raise BldgError("there is no built model to look at", f"run `bldg build --timeline --building {building_id}` first")
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _handler())
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/viewer/index.html?b={building_id}&cover&q={quality}{'' if land else '&land=0'}"
    flags = ["--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"] + (["--use-angle=swiftshader"] if sys.platform.startswith("linux") else [])
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    errors, warnings = [], []
    ordered = sorted(jobs, key=lambda j: bool(j.get("inside")))
    try:
        with sync_playwright() as p:
            options = {"args": flags, **({"proxy": {"server": proxy, "bypass": "127.0.0.1,localhost"}} if proxy else {})}
            try:
                browser = p.chromium.launch(executable_path=os.environ.get("CHROME") or None, **options)
            except Exception:
                browser = p.chromium.launch(channel="chrome", **options)  # the installed Google Chrome
            first = ordered[0] if ordered else {"width": 1600, "height": 1000}
            page = browser.new_page(viewport={"width": first["width"], "height": first["height"]}, ignore_https_errors=True)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: warnings.append(m.text) if m.type in ("warning", "error") else None)
            page.goto(url, wait_until="networkidle", timeout=120000)
            page.wait_for_function("window.bldg && window.bldg.items && window.bldg.items.size > 0 && window.bldg.settled !== false", timeout=120000)  # settled: the landscape is in, or there is none
            start_year = page.evaluate("window.bldg.api.year")
            waited = False
            for job in ordered:
                page.set_viewport_size({"width": job["width"], "height": job["height"]})
                page.evaluate("(y) => window.bldg.api.showYear(y)", job.get("year") if job.get("year") is not None else start_year)
                if job.get("at") is not None:
                    page.evaluate("([from, at, inside, fov]) => window.bldg.api.look(from, at, inside, fov)",
                                  [job["at"], job["look"], bool(job.get("inside")), job.get("fov")])
                page.wait_for_timeout(WAIT_NEXT_MS if waited else WAIT_FIRST_MS)
                waited = True
                Path(job["path"]).parent.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(job["path"]))
            browser.close()
    except BldgError:
        raise
    except Exception as e:
        raise BldgError(f"the browser failed: {type(e).__name__}: {e}", "check that Chrome or Playwright's Chromium is installed (python3 -m playwright install chromium)")
    finally:
        server.shutdown()
    return errors, warnings


def job_for(model, path, out_height=900, size=None, inside=False, year=None):
    """A render job for a camera, and how to warp the render into the photo's frame afterwards.

    A camera with no size, shift or roll is rendered straight at the asked size, as before."""
    if not (size or model.get("size_px") or model.get("shift") or model.get("roll_deg")):
        return {"at": model["at"], "look": model["look"], "fov": model.get("fov"), "inside": inside, "year": year,
                "width": round(out_height * 1.6), "height": out_height, "path": path, "warp": None}
    from .camera import render_plan
    plan = render_plan(model, out_height=out_height, size=size)
    raw = Path(path).with_name(Path(path).stem + "-raw.png")
    return {"at": model["at"], "look": model["look"], "fov": plan["fov"], "inside": inside, "year": year,
            "width": plan["render"][0], "height": plan["render"][1], "path": raw, "warp": plan, "final": path}


def finish(job):
    """Warp a rendered job into the photo's frame (crop for a shift, turn for a roll). Returns the final picture's path."""
    if not job.get("warp"):
        return Path(job["path"])
    from PIL import Image
    plan = job["warp"]
    img = Image.open(job["path"]).convert("RGB")
    out = img.transform(plan["out"], Image.AFFINE, plan["affine"], resample=Image.BICUBIC)
    out.save(job["final"])
    Path(job["path"]).unlink(missing_ok=True)
    return Path(job["final"])


def compare(photo, shot_path, folder, stem):
    """The photo and the shot side by side, and laid over each other at half strength. Returns the two paths."""
    from PIL import Image
    shot = Image.open(shot_path).convert("RGB").resize(photo.size)
    both = Image.new("RGB", (photo.width * 2, photo.height))
    both.paste(photo, (0, 0))
    both.paste(shot, (photo.width, 0))
    folder.mkdir(parents=True, exist_ok=True)
    side, over = folder / f"{stem}-side-by-side.jpg", folder / f"{stem}-overlay.jpg"
    both.save(side, quality=90)
    Image.blend(photo, shot, 0.5).save(over, quality=90)
    return side, over


def mark_fit(photo, pairs, result, path, shot_path=None):
    """The photo (or photo and shot blended) with each pair: green circle where it is in the photo, red cross where the
    fitted camera puts the model point, a line between; lines and the horizon as the camera sees them."""
    import numpy as np
    from PIL import Image, ImageDraw
    from .camera import horizon, line_distance, project, vanishing  # noqa: F401
    w, h = pairs["size"]
    img = photo.resize((w, h)) if photo.size != (w, h) else photo.copy()
    if shot_path:
        img = Image.blend(img, Image.open(shot_path).convert("RGB").resize((w, h)), 0.5)
    d = ImageDraw.Draw(img)
    r = max(4, round(max(w, h) / 250))
    cam = result["best"]["cam"]
    if len(result["problem"].xyz):
        seen, _ = project(cam, result["problem"].xyz)
        for n, ((px, _, _), q) in enumerate(zip(pairs["points"], seen)):
            x, y = px
            d.ellipse([x - r, y - r, x + r, y + r], outline=(0, 255, 0), width=2)
            d.line([(q[0] - r, q[1] - r), (q[0] + r, q[1] + r)], fill=(255, 0, 0), width=2)
            d.line([(q[0] - r, q[1] + r), (q[0] + r, q[1] - r)], fill=(255, 0, 0), width=2)
            d.line([(x, y), tuple(q)], fill=(255, 255, 0), width=1)
            d.text((x + r + 2, y - r), str(n + 1), fill=(255, 255, 0))
    for ends, direction, _, _ in pairs["lines"]:
        d.line([tuple(ends[0]), tuple(ends[1])], fill=(0, 255, 0), width=2)
        v = vanishing(cam, direction)
        mid = ends.mean(axis=0)
        toward = np.array([v[0] - v[2] * mid[0], v[1] - v[2] * mid[1]])
        if np.linalg.norm(toward) > 0:
            toward = toward / np.linalg.norm(toward) * np.linalg.norm(ends[1] - ends[0]) * 0.75
            d.line([tuple(mid - toward), tuple(mid + toward)], fill=(255, 0, 0), width=1)
    hz = horizon(cam)
    if abs(hz[1]) > 1e-9:
        d.line([(0, -hz[2] / hz[1]), (w, -(hz[0] * w + hz[2]) / hz[1])], fill=(255, 0, 255), width=1)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    img.save(path, quality=90)
    return path


def per_thousand(model):
    """A fitted camera's error in pixels per 1000 px of the photo's long side, or None."""
    if model.get("residual_px") is None or not model.get("size_px"):
        return None
    return model["residual_px"] * 1000 / max(model["size_px"])


def choose(sources, only=None, good_only=False):
    """The sources whose camera is worth laying over the photo: fitted good or rough, closest fit first; `only` takes any camera."""
    wanted = {"good"} if good_only else {"good", "rough"}
    picked = []
    for src in sources:
        model = (src.get("view") or {}).get("model")
        if model and (src["id"] in only if only is not None else model.get("quality") in wanted):
            picked.append(src)
    order = {"good": 0, "rough": 1}

    def rank(src):
        model, error = src["view"]["model"], per_thousand(src["view"]["model"])
        return order.get(model.get("quality"), 2), error if error is not None else 1e9, src["id"]
    return sorted(picked, key=rank)


def trust(model):
    """What a mismatch in this overlay means, in a few words."""
    error = per_thousand(model)
    if model.get("quality") not in ("good", "rough") or error is None:
        return "camera not fitted: shows the view, proves no size"
    if error > QUALITY_GOOD:
        return "weak fit: mismatches up to about this error prove nothing"
    return "close fit" if model["quality"] == "good" else "close fit, but the eye's place is loose or one pair is off"


def contact_sheets(entries, folder, rows=4, height=260):
    """Sheets of photo | model | both, one row per source, labeled with id, year, quality and error."""
    from PIL import Image, ImageDraw
    paths = []
    for start in range(0, len(entries), rows):
        chunk = entries[start:start + rows]
        tiles = []
        for e in chunk:
            photo = e["photo"]
            scale = height / photo.height
            size = (max(1, round(photo.width * scale)), height)
            shot = Image.open(e["shot"]).convert("RGB").resize(photo.size)
            row = [photo.resize(size), shot.resize(size), Image.blend(photo, shot, 0.5).resize(size)]
            tiles.append((row, e["label"]))
        width = max(sum(t.width for t in row) + 8 * 2 for row, _ in tiles)
        sheet = Image.new("RGB", (width, len(tiles) * (height + 26)), (24, 24, 24))
        d = ImageDraw.Draw(sheet)
        for i, (row, label) in enumerate(tiles):
            y, x = i * (height + 26), 0
            d.text((4, y + 6), label, fill=(255, 255, 255))
            for t in row:
                sheet.paste(t, (x, y + 24))
                x += t.width + 8
        path = folder / f"sheet-{start // rows + 1}.jpg"
        sheet.save(path, quality=85)
        paths.append(path)
    return paths
