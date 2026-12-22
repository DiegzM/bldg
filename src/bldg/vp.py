"""Straight lines and vanishing points in a photo, found automatically, and what they say about its camera.

The lines come from OpenCV's line segment detector. Vanishing points are found one after another by RANSAC
(the point most long segments aim at), then refined by least squares. From them: which family is vertical, the
horizon line, whether the verticals are parallel (a level or perspective-corrected camera), a field of view if two
families meet at right angles, and an eye height from a reference of known height.
"""
import math

from .data import BldgError

try:
    import numpy as np
except ImportError:
    np = None

MAX_SIDE = 1600  # lines are found on a copy this size; everything printed is in the photo's own pixels
AGREE_DEG = 1.5  # a segment belongs to a vanishing point when it aims at it within this angle


def need():
    try:
        import cv2  # noqa: F401
        import numpy  # noqa: F401
    except ImportError:
        raise BldgError("bldg vp needs OpenCV and numpy", "pip install opencv-python-headless numpy")


def segments(image):
    """Straight segments (x1, y1, x2, y2) in the image's pixels, longest first; `image` is a PIL image."""
    import cv2
    gray = np.asarray(image.convert("L"))
    scale = min(1.0, MAX_SIDE / max(gray.shape))
    small = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) if scale < 1 else gray
    try:
        found = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD).detect(small)[0]
    except (cv2.error, AttributeError):
        found = None
    if found is None or not len(found):
        edges = cv2.Canny(small, 60, 160)
        found = cv2.HoughLinesP(edges, 1, math.pi / 360, 40, minLineLength=small.shape[0] * 0.03, maxLineGap=3)
    if found is None:
        return np.zeros((0, 4))
    segs = found.reshape(-1, 4).astype(float) / scale
    length = np.hypot(segs[:, 2] - segs[:, 0], segs[:, 3] - segs[:, 1])
    keep = length >= 0.025 * math.hypot(*gray.shape)
    segs = segs[keep]
    return segs[np.argsort(-np.hypot(segs[:, 2] - segs[:, 0], segs[:, 3] - segs[:, 1]))]


def _lines(segs):
    a = np.c_[segs[:, :2], np.ones(len(segs))]
    b = np.c_[segs[:, 2:], np.ones(len(segs))]
    lines = np.cross(a, b)
    return lines / np.linalg.norm(lines[:, :2], axis=1, keepdims=True)


def _angle_to(segs, vp):
    """Angle in degrees between each segment and the direction from its middle to the (homogeneous) point."""
    mid = (segs[:, :2] + segs[:, 2:]) / 2
    toward = np.c_[vp[0] - vp[2] * mid[:, 0], vp[1] - vp[2] * mid[:, 1]]
    along = segs[:, 2:] - segs[:, :2]
    cos = np.abs(np.einsum("ij,ij->i", toward, along)) / np.maximum(np.linalg.norm(toward, axis=1) * np.linalg.norm(along, axis=1), 1e-12)
    return np.degrees(np.arccos(np.clip(cos, 0, 1)))


def _refine(segs, weights):
    """The point all the segments' lines pass closest to (weighted), homogeneous, unit length."""
    lines = _lines(segs) * np.sqrt(weights)[:, None]
    scale = np.array([1000.0, 1000.0, 1.0])  # v = scale * v', which balances pixel-sized and unit terms
    _, _, vt = np.linalg.svd(lines * scale[None, :])
    v = vt[-1] * scale
    return v / np.linalg.norm(v)


def vanishing_points(segs, count=3, tries=1500, seed=0):
    """Up to `count` vanishing points by successive RANSAC: [(homogeneous point, indexes of its segments)]."""
    rng = np.random.default_rng(seed)
    length = np.hypot(segs[:, 2] - segs[:, 0], segs[:, 3] - segs[:, 1])
    left = np.arange(len(segs))
    found = []
    for _ in range(count):
        if len(left) < 4:
            break
        lines = _lines(segs[left])
        best, best_score = None, 0
        p = length[left] / length[left].sum()
        for _ in range(tries):
            i, j = rng.choice(len(left), 2, replace=False, p=p)
            vp = np.cross(lines[i], lines[j])
            if np.linalg.norm(vp) < 1e-12:
                continue
            agree = _angle_to(segs[left], vp) < AGREE_DEG
            score = length[left][agree].sum()
            if score > best_score:
                best, best_score = vp, score
        if best is None:
            break
        members = left[_angle_to(segs[left], best) < AGREE_DEG]
        if len(members) < 3:
            break
        vp = _refine(segs[members], length[members])
        members = left[_angle_to(segs[left], vp) < AGREE_DEG]
        found.append((vp, members))
        left = np.setdiff1d(left, members)
    return found


def far(vp, size):
    """Whether a vanishing point is so far away its lines look parallel (over 20 photo heights from the middle)."""
    w, h = size
    if abs(vp[2]) < 1e-12:
        return True
    x, y = vp[0] / vp[2], vp[1] / vp[2]
    return math.hypot(x - w / 2, y - h / 2) > 20 * h


def analyse(image, refs=()):
    """Lines, vanishing points, horizon, and proposals for fit-camera. `refs`: [(x_bottom, y_bottom, x_top, y_top, height_m)]."""
    need()
    size = image.size
    w, h = size
    segs = segments(image)
    if len(segs) < 6:
        raise BldgError("too few straight lines in this photo to find vanishing points", "use a sharper or larger copy, or give fit-camera points instead")
    length = np.hypot(segs[:, 2] - segs[:, 0], segs[:, 3] - segs[:, 1])
    families = []
    for vp, members in vanishing_points(segs):
        along = segs[members, 2:] - segs[members, :2]
        steep = np.degrees(np.arctan2(np.abs(along[:, 0]), np.abs(along[:, 1])))  # 0 = upright in the photo
        families.append({"vp": vp, "members": members, "upright": float(np.average(steep, weights=length[members])) < 20, "support_px": float(length[members].sum())})
    vertical = next((f for f in sorted(families, key=lambda f: -f["support_px"]) if f["upright"]), None)
    flat = [f for f in families if f is not vertical and not f["upright"]]
    center = np.array([w / 2, h / 2])
    out = {"size_px": [w, h], "segments": int(len(segs)), "families": []}
    for n, f in enumerate(families):
        vp = f["vp"]
        entry = {"id": n + 1, "kind": "vertical" if f is vertical else "horizontal" if f in flat else "other",
                 "segments": int(len(f["members"])), "length_px": round(f["support_px"]),
                 "lines": [[[round(float(v), 1) for v in segs[i, :2]], [round(float(v), 1) for v in segs[i, 2:]]] for i in f["members"][:8]]}
        if far(vp, size):
            d = vp[:2] / np.linalg.norm(vp[:2])
            entry["at_infinity"] = {"direction": [round(float(d[0]), 4), round(float(d[1]), 4)]}
        else:
            entry["px"] = [round(float(vp[0] / vp[2]), 1), round(float(vp[1] / vp[2]), 1)]
        f["entry"] = entry
        out["families"].append(entry)

    # The horizon: through two horizontal vanishing points, or level through one when the verticals are parallel.
    hz = None
    strongest = max((f["support_px"] for f in flat), default=0)
    flat = [f for f in flat if f["support_px"] >= 0.25 * strongest]  # a weak family is stray lines, not a direction of the building
    finite = sorted([f for f in flat if not far(f["vp"], size)], key=lambda f: -f["support_px"])
    level = vertical is not None and far(vertical["vp"], size)
    apart = None
    if len(finite) >= 2:  # two families that truly run different ways: their points lie in clearly different directions
        a, b = (f["vp"][:2] / f["vp"][2] - center for f in finite[:2])
        turn = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))))))
        apart = turn >= 25
        if not apart:
            finite = finite[:1]  # the weaker one is the same family split, or stray lines
    if len(finite) >= 2:
        a, b = finite[0]["vp"], finite[1]["vp"]
        hz = np.cross(a / a[2], b / b[2])
    elif finite and level:
        y = finite[0]["vp"][1] / finite[0]["vp"][2]
        hz = np.array([0.0, 1.0, -y])
    elif finite and vertical is not None:  # the horizon is square to the line from the vertical point through the middle
        v = vertical["vp"] / vertical["vp"][2]
        d = center - v[:2]
        p = finite[0]["vp"] / finite[0]["vp"][2]
        hz = np.array([d[0], d[1], -(d[0] * p[0] + d[1] * p[1])])
    if hz is None and flat and not finite:
        out["horizon_note"] = "every level family's lines are parallel (a wall faced square on): the horizon cannot be found from lines; give fit-camera points at several heights instead"
    if hz is not None and abs(hz[1]) > 1e-9:
        ys = [-(hz[0] * x + hz[2]) / hz[1] for x in (0, w)]
        out["horizon"] = [[0, round(ys[0], 1)], [w, round(ys[1], 1)]]
        reach = max(math.hypot(*(f["vp"][:2] / f["vp"][2] - center)) for f in finite)
        if reach > 3 * w:  # nearly parallel level lines: the point's height is poorly known
            out["horizon_uncertain_px"] = round(reach * math.tan(math.radians(0.25)))
        out["horizon_note"] = ("from two horizontal vanishing points" if len(finite) >= 2 else
                               "level through one horizontal vanishing point (the verticals are parallel)" if level else
                               "through one horizontal vanishing point, square to the vertical one (assumes the photo is not cropped off-center)")

    # Field of view: two square directions meet as -(v1 - c).(v2 - c) = f^2 when the center of view is the photo's middle.
    pairs = []
    if len(finite) >= 2:
        pairs.append((finite[0]["vp"], finite[1]["vp"], "two horizontal families, assumed square to each other"))
    if vertical is not None and not level and finite:
        pairs.append((vertical["vp"], finite[0]["vp"], "the vertical and a horizontal family"))
    for a, b, basis in pairs:
        f2 = -float(np.dot(a[:2] / a[2] - center, b[:2] / b[2] - center))
        if f2 > 0:
            focal = math.sqrt(f2)
            out["fov_deg"] = round(math.degrees(2 * math.atan(h / 2 / focal)), 1)
            out["fov_note"] = f"from {basis}; only right if the photo is uncropped and not perspective-corrected: give fit-camera a range around it"
            break
    out["level"] = bool(level)
    if level:
        out["level_note"] = "the verticals are parallel: the camera was level or the photo was perspective-corrected; fit it with level: true"
    elif vertical is not None:
        v = vertical["vp"] / vertical["vp"][2]
        out["tilt_note"] = "the verticals meet " + ("above: the camera looked up" if v[1] < h / 2 else "below: the camera looked down")

    # Eye height from references of known height standing on the ground (cross-ratio along each upright).
    estimates = []
    for xb, yb, xt, yt, height in refs:
        if hz is None:
            raise BldgError("no horizon was found, so no eye height", "give fit-camera points instead, or a photo with more straight horizontal edges")
        upright = np.cross([xb, yb, 1.0], [xt, yt, 1.0])
        meet = np.cross(upright, hz)
        if abs(meet[2]) < 1e-12:
            continue
        meet = meet[:2] / meet[2]
        axis = np.array([xt - xb, yt - yb]) / math.hypot(xt - xb, yt - yb)
        tb, tt, th = 0.0, float(np.dot([xt - xb, yt - yb], axis)), float(np.dot(meet - [xb, yb], axis))
        ratio = (th - tb) / (th - tt)
        if vertical is not None and not far(vertical["vp"], size):
            v = vertical["vp"][:2] / vertical["vp"][2]
            tv = float(np.dot(v - [xb, yb], axis))
            ratio *= (tv - tt) / (tv - tb)
        if abs(ratio - 1) > 1e-9:
            estimates.append(round(ratio * height / (ratio - 1), 2))
    if estimates:
        out["eye_m"] = estimates
        out["eye_note"] = "the eye's height above the ground the references stand on"
    snippet = {}
    if "horizon" in out and "horizon_uncertain_px" not in out:
        snippet["horizon"] = out["horizon"]
    elif "horizon" in out:
        out["horizon_note"] += (f"; the level lines are nearly parallel (the wall was faced square on), so the horizon is uncertain by about "
                                f"{out['horizon_uncertain_px']} px: it is left out of fit_snippet, and so is the eye height")
    if vertical is not None:
        snippet["lines"] = [{"px": line, "dir": "z", "what": "an upright edge"} for line in vertical["entry"]["lines"][:3]]
    if estimates and "horizon_uncertain_px" not in out:
        snippet["eye"] = round(sum(estimates) / len(estimates), 2)
    if level:
        snippet["level"] = True
    out["fit_snippet"] = snippet
    out["families_draw"] = [(f["members"], f["entry"]["kind"]) for f in families]
    out["_segs"] = segs
    return out


def draw(image, result, path):
    """The photo with each family's segments in its own color and the horizon, saved to `path`."""
    from PIL import ImageDraw
    img = image.copy()
    d = ImageDraw.Draw(img)
    colors = {"vertical": (255, 60, 60), "horizontal": (60, 200, 255), "other": (255, 200, 0)}
    width = max(2, round(max(img.size) / 600))
    segs = result["_segs"]
    used = set()
    for n, (members, kind) in enumerate(result["families_draw"]):
        color = colors[kind] if kind != "horizontal" or n % 2 == 0 else (80, 255, 120)
        for i in members:
            used.add(int(i))
            d.line([tuple(segs[i, :2]), tuple(segs[i, 2:])], fill=color, width=width)
    for i in range(len(segs)):
        if i not in used:
            d.line([tuple(segs[i, :2]), tuple(segs[i, 2:])], fill=(150, 150, 150), width=1)
    if "horizon" in result:
        (x0, y0), (x1, y1) = result["horizon"]
        d.line([(x0, y0), (x1, y1)], fill=(255, 0, 255), width=width)
    img.save(path, quality=90)
