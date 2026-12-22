"""A photo's camera, fitted from pairs of photo pixels and model points.

The camera: where the eye stood (model meters, Z up), which way it looked (yaw from +X counter-clockwise, pitch up),
an optional roll, the focal length in the photo's pixels, and where the center of view lies in the photo (`shift`).
A perspective-corrected photo (parallel verticals) is a level camera (pitch 0) whose center of view has slid up or
down: `level` fits that shift. Pixels run right and down from the photo's top-left corner.

What a fit reads, `sources/<id>.fit.json` (next to the source, kept in the repo):
    image     direct link to the picture file (or give --photo)
    size_px   [width, height] of the picture the pixels were read on
    points    [{"px": [x, y], "at": [x, y, z], "what": "..."}]     photo pixel <-> model point
    lines     [{"px": [[x, y], [x, y]], "dir": "z" | "x" | "y" | [dx, dy, dz], "at": [x, y, z], "what": "..."}]   a straight
              edge in the photo that runs along a known model direction (its vanishing point is fitted); with `at`, a model
              point on that edge, the edge itself is known and the segment must lie on its image (its ends need not show)
    horizon   [[x, y], [x, y]]       two points on the horizon line (bldg vp proposes it)
    eye       model z of the eye, fixed           level   true: level camera with shift
    fov       [least, most] vertical degrees      roll    true: fit a roll too
    min_z     the lowest the eye may be (default 0.3)     year   the year the photo shows
    note      what you decided and why
"""
import math

from .data import BldgError

try:
    import numpy as np
except ImportError:
    np = None

QUALITY_GOOD = 5.0  # rms point error in pixels per 1000 px of the photo's long side
QUALITY_ROUGH = 15.0
FIT_FIELDS = {"image", "size_px", "points", "lines", "horizon", "eye", "level", "fov", "roll", "min_z", "year", "note", "source"}
AXES = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}


def need(what="fit-camera"):
    try:
        import numpy  # noqa: F401
        import scipy  # noqa: F401
    except ImportError:
        raise BldgError(f"{what} needs numpy and scipy", "pip install numpy scipy (or the full set: pip install numpy scipy opencv-python-headless pillow playwright)")


# The camera ------------------------------------------------------------------------------------------------------

def basis(yaw, pitch, roll=0.0):
    """forward, right, up unit vectors (model axes) for a camera's angles in radians."""
    cp, sp, cy, sy = math.cos(pitch), math.sin(pitch), math.cos(yaw), math.sin(yaw)
    f = np.array([cp * cy, cp * sy, sp])
    r = np.array([sy, -cy, 0.0])
    u = np.cross(r, f)
    if roll:
        c, s = math.cos(roll), math.sin(roll)
        r, u = c * r + s * u, -s * r + c * u
    return f, r, u


def project(cam, points):
    """Photo pixels of model points; also the depth in front of the eye (negative behind it)."""
    f, r, u = basis(cam["yaw"], cam["pitch"], cam.get("roll", 0.0))
    p = np.asarray(points, float).reshape(-1, 3) - cam["eye"]
    z = p @ f
    zz = np.where(np.abs(z) < 1e-9, 1e-9, z)
    return np.stack([cam["cx"] + cam["F"] * (p @ r) / zz, cam["cy"] - cam["F"] * (p @ u) / zz], axis=1), z


def vanishing(cam, direction):
    """The vanishing point of a model direction, homogeneous (x, y, w) in photo pixels: w is 0 for a point at infinity."""
    f, r, u = basis(cam["yaw"], cam["pitch"], cam.get("roll", 0.0))
    d = np.asarray(direction, float)
    x, y, z = d @ r, d @ u, d @ f
    return np.array([cam["F"] * x + cam["cx"] * z, cam["cy"] * z - cam["F"] * y, z])


def horizon(cam):
    """The horizon (the vanishing line of the ground) as a homogeneous line a x + b y + c = 0."""
    f = basis(cam["yaw"], cam["pitch"])[0]
    ahead = np.array([f[0], f[1], 0.0])
    if np.linalg.norm(ahead) < 1e-6:
        ahead = np.array([1.0, 0, 0])
    ahead /= np.linalg.norm(ahead)
    side = np.array([-ahead[1], ahead[0], 0.0])
    return np.cross(vanishing(cam, ahead + 0.5 * side), vanishing(cam, ahead - 0.5 * side))


def line_distance(line, points):
    points = np.asarray(points, float).reshape(-1, 2)
    norm = math.hypot(line[0], line[1]) or 1e-12
    return (points @ line[:2] + line[2]) / norm


def from_model(model, size=None):
    """A camera from a source's view.model and the photo size [w, h] (view.model's size_px if it has one)."""
    w, h = size or model.get("size_px") or (1600, 1000)
    eye, look = np.array(model["at"], float), np.array(model["look"], float)
    d = look - eye
    fov = model.get("fov") or 32.0
    F = h / 2 / math.tan(math.radians(fov) / 2)
    sx, sy = model.get("shift") or (0.0, 0.0)
    return {"eye": eye, "yaw": math.atan2(d[1], d[0]), "pitch": math.atan2(d[2], math.hypot(d[0], d[1])),
            "roll": math.radians(model.get("roll_deg") or 0.0), "F": F, "cx": w * (0.5 + sx), "cy": h * (0.5 + sy), "size": (w, h)}


def to_model(cam, look_at=None):
    """view.model for a camera: at, look (a point straight ahead, as far as `look_at` is), fov of the photo's height."""
    w, h = cam["size"]
    f = basis(cam["yaw"], cam["pitch"])[0]
    reach = max(5.0, float((np.asarray(look_at) - cam["eye"]) @ f)) if look_at is not None else 20.0
    model = {"at": [round(float(v), 3) for v in cam["eye"]], "look": [round(float(v), 3) for v in cam["eye"] + f * reach],
             "fov": round(math.degrees(2 * math.atan(h / 2 / cam["F"])), 3)}
    shift = [round(cam["cx"] / w - 0.5, 4), round(cam["cy"] / h - 0.5, 4)]
    if any(abs(v) > 1e-4 for v in shift):
        model["shift"] = shift
    if abs(cam.get("roll", 0.0)) > 1e-5:
        model["roll_deg"] = round(math.degrees(cam["roll"]), 3)
    model["size_px"] = [int(w), int(h)]
    return model


# Rendering a camera through the viewer, which knows only centered cameras with no roll ---------------------------

def render_plan(model, out_height=900, cap=2600, size=None):
    """How to picture a camera with the viewer: render a larger centered, unrolled view, then warp it into the photo's
    frame. Returns the render's size and vertical fov, the output size, and the PIL AFFINE coefficients mapping each
    output pixel to the render."""
    need("shot")
    cam = from_model(model, size)
    w, h = cam["size"]
    k = out_height / h
    out = (max(1, round(w * k)), max(1, round(out_height)))
    c, s = math.cos(cam["roll"]), math.sin(cam["roll"])
    corners = np.array([[0, 0], [w, 0], [0, h], [w, h]], float)
    a = (corners[:, 0] - cam["cx"]) / cam["F"]
    b = -(corners[:, 1] - cam["cy"]) / cam["F"]
    X, Y = a * c - b * s, a * s + b * c  # the corners' directions in the unrolled, centered camera (tangents)
    half_w, half_h = float(np.max(np.abs(X))), float(np.max(np.abs(Y)))
    Fr = cam["F"] * k
    if 2 * max(half_w, half_h) * Fr > cap:
        Fr = cap / (2 * max(half_w, half_h))
    Wr, Hr = math.ceil(2 * half_w * Fr) + 2, math.ceil(2 * half_h * Fr) + 2
    fov = math.degrees(2 * math.atan(Hr / 2 / Fr))
    if fov >= 170:
        raise BldgError("this camera's view is too wide to render", "check the fit: a shift or roll that large is not a real photo")
    G = Fr / cam["F"]
    affine = (G * c / k, G * s / k, Wr / 2 - G * (c * cam["cx"] + s * cam["cy"]),
              -G * s / k, G * c / k, Hr / 2 + G * (s * cam["cx"] - c * cam["cy"]))
    return {"render": (Wr, Hr), "fov": fov, "out": out, "affine": affine, "plain": affine == (1, 0, 0, 0, 1, 0)}


# The fit ---------------------------------------------------------------------------------------------------------

def _direction(value):
    if isinstance(value, str) and value.lower() in AXES:
        return np.array(AXES[value.lower()], float)
    if isinstance(value, list) and len(value) == 3 and all(isinstance(v, (int, float)) for v in value) and any(value):
        return np.array(value, float) / np.linalg.norm(value)
    raise ValueError


def read_pairs(pairs, where):
    """Check a fit file and return it as arrays; raise BldgError with a fix for the first problem."""
    def bad(msg, fix="see `bldg fit-camera --help` and docs/data-model.md, \"Fitting a camera\""):
        raise BldgError(f"{where}: {msg}", fix)

    if not isinstance(pairs, dict):
        bad("must be a JSON object")
    extra = sorted(set(pairs) - FIT_FIELDS)
    if extra:
        bad(f"unknown field(s): {', '.join(extra)}", f"the fields are: {', '.join(sorted(FIT_FIELDS))}")
    size = pairs.get("size_px")
    if not (isinstance(size, list) and len(size) == 2 and all(isinstance(v, int) and v > 0 for v in size)):
        bad("size_px must be [width, height] in pixels", "give the size of the picture you read the pixels on (bldg inspect prints it)")
    points, lines = [], []
    for i, p in enumerate(pairs.get("points") or []):
        try:
            px, at = np.array(p["px"], float), np.array(p["at"], float)
            assert px.shape == (2,) and at.shape == (3,)
        except (KeyError, TypeError, ValueError, AssertionError):
            bad(f"points[{i}] must be {{\"px\": [x, y], \"at\": [x, y, z], \"what\": \"...\"}}")
        points.append((px, at, p.get("what", f"point {i + 1}")))
    for i, line in enumerate(pairs.get("lines") or []):
        try:
            ends = np.array(line["px"], float)
            assert ends.shape == (2, 2) and np.linalg.norm(ends[1] - ends[0]) > 3
            d = _direction(line["dir"])
            through = np.array(line["at"], float) if line.get("at") is not None else None
            assert through is None or through.shape == (3,)
        except (KeyError, TypeError, ValueError, AssertionError):
            bad(f"lines[{i}] must be {{\"px\": [[x, y], [x, y]], \"dir\": \"z\" or [dx, dy, dz], \"at\": [x, y, z] (optional)}} with two distinct ends")
        lines.append((ends, d, line.get("what", f"line {i + 1}"), through))
    hz = pairs.get("horizon")
    if hz is not None:
        try:
            hz = np.array(hz, float)
            assert hz.shape == (2, 2) and abs(hz[1, 0] - hz[0, 0]) > 3
        except (TypeError, ValueError, AssertionError):
            bad("horizon must be [[x, y], [x, y]], two points apart across the photo")
    fov = pairs.get("fov")
    if fov is not None:
        fov = [fov, fov] if isinstance(fov, (int, float)) else fov
        if not (isinstance(fov, list) and len(fov) == 2 and all(isinstance(v, (int, float)) for v in fov) and 5 <= fov[0] <= fov[1] <= 120):
            bad("fov must be [least, most] vertical degrees (5 to 120, as view.model allows), or one number")
    for key in ("eye", "min_z", "year"):
        if pairs.get(key) is not None and not isinstance(pairs[key], (int, float)):
            bad(f"{key} must be a number")
    for key in ("level", "roll"):
        if not isinstance(pairs.get(key, False), bool):
            bad(f"{key} must be true or false")
    return {"size": tuple(size), "points": points, "lines": lines, "horizon": hz, "eye": pairs.get("eye"), "level": pairs.get("level", False),
            "fov": fov, "roll": pairs.get("roll", False), "min_z": pairs.get("min_z", 0.3), "year": pairs.get("year")}


NAMES = ("ex", "ey", "ez", "yaw", "pitch", "roll", "logF", "cy")


class Problem:
    """The free and fixed numbers of one fit, and its residuals in pixels."""

    def __init__(self, pairs):
        self.p = pairs
        w, h = pairs["size"]
        self.w, self.h = w, h
        lo, hi = pairs["fov"] or (5.0, 120.0)
        self.logF_range = (math.log(h / 2 / math.tan(math.radians(hi) / 2)), math.log(h / 2 / math.tan(math.radians(lo) / 2)))
        self.fixed = {"roll": 0.0} if not pairs["roll"] else {}
        if pairs["level"]:
            self.fixed["pitch"] = 0.0
        else:
            self.fixed["cy"] = h / 2
        if pairs["eye"] is not None:
            self.fixed["ez"] = float(pairs["eye"])
        if hi - lo < 1e-6:
            self.fixed["logF"] = self.logF_range[0]
        self.free = [n for n in NAMES if n not in self.fixed]
        self.uv = np.array([p[0] for p in pairs["points"]]).reshape(-1, 2)
        self.xyz = np.array([p[1] for p in pairs["points"]]).reshape(-1, 3)

    def bounds(self):
        lo, hi = [], []
        limits = {"ez": (self.p["min_z"], np.inf), "pitch": (-math.radians(89), math.radians(89)), "roll": (-math.radians(30), math.radians(30)),
                  "logF": self.logF_range, "cy": (-1.5 * self.h, 2.5 * self.h)}
        for n in self.free:
            a, b = limits.get(n, (-np.inf, np.inf))
            lo.append(a)
            hi.append(b)
        return np.array(lo), np.array(hi)

    def camera(self, x):
        v = dict(self.fixed)
        v.update(zip(self.free, x))
        return {"eye": np.array([v["ex"], v["ey"], v["ez"]]), "yaw": v["yaw"], "pitch": v["pitch"], "roll": v["roll"], "F": math.exp(v["logF"]),
                "cx": self.w / 2, "cy": v["cy"], "size": (self.w, self.h)}

    def vector(self, cam):
        v = {"ex": cam["eye"][0], "ey": cam["eye"][1], "ez": cam["eye"][2], "yaw": cam["yaw"], "pitch": cam["pitch"], "roll": cam.get("roll", 0.0),
             "logF": math.log(cam["F"]), "cy": cam["cy"]}
        return np.array([v[n] for n in self.free])

    def parts(self, cam):
        """Residuals in pixels: points (x, y each), lines (both ends' distance from the line to the vanishing point), horizon."""
        uv, z = project(cam, self.xyz)
        near = 0.05
        point_res = (uv - self.uv)
        behind = z < near
        if behind.any():  # a point behind the eye: a steep, smooth penalty that pushes the camera round
            point_res[behind] = (near - z[behind])[:, None] * 1000 + 5 * max(self.w, self.h)
        line_res = []
        for ends, d, _, through in self.p["lines"]:
            v = vanishing(cam, d)
            if through is None:  # only the direction is known: the segment must aim at its vanishing point
                anchor = np.append(ends.mean(axis=0), 1.0)
            else:  # a known edge: the segment must lie on the edge's image, through the point and the vanishing point
                seen, depth = project(cam, [through])
                anchor = np.append(seen[0], 1.0) if depth[0] > 0.05 else np.append(ends.mean(axis=0), 1.0)
            line_res.extend(line_distance(np.cross(anchor, v), ends))
        hz_res = line_distance(horizon(cam), self.p["horizon"]) if self.p["horizon"] is not None else []
        return point_res, np.array(line_res), np.array(hz_res)

    def residuals(self, x):
        pts, lines, hz = self.parts(self.camera(x))
        return np.concatenate([pts.ravel(), lines, hz])

    def count(self):
        return 2 * len(self.xyz) + 2 * len(self.p["lines"]) + (2 if self.p["horizon"] is not None else 0)


def _starts(prob, count, rng):
    """Spread starting cameras: all round the points, near and far, low and high, wide and long lenses."""
    xyz = prob.xyz if len(prob.xyz) else np.zeros((1, 3))
    center = xyz.mean(axis=0)
    spread = max(2.0, float(np.max(np.linalg.norm(xyz - center, axis=1))))
    lo, hi = prob.logF_range
    out = []
    for i in range(count):
        logF = lo + (hi - lo) * rng.random() if "logF" in prob.free else prob.fixed["logF"]
        half = math.atan(prob.h / 2 / math.exp(logF))
        reach = spread / math.tan(half) * math.exp(rng.uniform(math.log(0.15), math.log(3.0)))
        turn = rng.uniform(0, 2 * math.pi)
        if "ez" in prob.fixed:
            z = prob.fixed["ez"]
        else:
            z = 1.6 if i % 2 == 0 else rng.uniform(prob.p["min_z"], center[2] + spread * 1.5 + 2)
        eye = np.array([center[0] + reach * math.cos(turn), center[1] + reach * math.sin(turn), max(z, prob.p["min_z"])])
        d = center - eye
        yaw = math.atan2(d[1], d[0])
        pitch = 0.0 if "pitch" in prob.fixed else math.atan2(d[2], math.hypot(d[0], d[1]))
        cam = {"eye": eye, "yaw": yaw, "pitch": pitch, "roll": 0.0, "F": math.exp(logF), "cx": prob.w / 2, "cy": prob.h / 2, "size": (prob.w, prob.h)}
        if "cy" in prob.free and len(prob.uv):  # put the points' middle row where the photo has it
            tilt = math.atan2(d[2], math.hypot(d[0], d[1]))
            cam["cy"] = float(np.clip(prob.uv[:, 1].mean() + cam["F"] * math.tan(tilt), -1.4 * prob.h, 2.4 * prob.h))
        out.append(prob.vector(cam))
    return out


def fit(pairs, restarts=60, seed=1, check=None):
    """Fit the camera from several spread starts, so it cannot settle in a wrong minimum unseen.

    `check(cam)` returns None for an acceptable camera, or why it is refused (below ground, inside a wall, the
    points hidden). Returns the best acceptable camera with its errors, the refused ones, and the other
    acceptable cameras that fit nearly as well from somewhere else (an ambiguous fit)."""
    need()
    from scipy.optimize import least_squares
    prob = Problem(pairs)
    if not len(prob.xyz) and not pairs["lines"]:
        raise BldgError("no points to fit", "add at least 4 points (photo pixel and model point) to the fit file")
    if prob.count() < len(prob.free) + 2:
        raise BldgError(f"{prob.count() // 2} pairs cannot fix {len(prob.free)} unknowns", "add points or lines, or fix some unknowns (eye height, a fov, level)")
    rng = np.random.default_rng(seed)
    lo, hi = prob.bounds()
    scale = 0.02 * max(prob.w, prob.h)
    found = []
    for x0 in _starts(prob, restarts, rng):
        x0 = np.clip(x0, lo + 1e-9, hi - 1e-9)
        try:
            rough = least_squares(prob.residuals, x0, bounds=(lo, hi), loss="soft_l1", f_scale=scale, x_scale="jac", max_nfev=400)
            sharp = least_squares(prob.residuals, rough.x, bounds=(lo, hi), x_scale="jac", max_nfev=200)
        except (ValueError, np.linalg.LinAlgError):
            continue
        cam = prob.camera(sharp.x)
        pts, lines, hz = prob.parts(cam)
        _, depth = project(cam, prob.xyz)
        if len(depth) and (depth <= 0.05).any():
            continue  # a point behind the eye
        err = np.linalg.norm(pts, axis=1) if len(pts) else np.zeros(0)
        rms = float(np.sqrt(np.mean(np.concatenate([err ** 2, lines ** 2, hz ** 2])))) if prob.count() else 0.0
        found.append({"cam": cam, "rms": rms, "point_px": err, "line_px": lines, "horizon_px": hz})
    if not found:
        raise BldgError("no start led to a camera with every point in front of it", "check the pairs: a pixel matched to the wrong model point, or the model points' axes")
    found.sort(key=lambda r: r["rms"])
    distinct = []
    for r in found:  # the same camera reached from several starts counts once
        if all(np.linalg.norm(r["cam"]["eye"] - d["cam"]["eye"]) > 0.3 or abs(r["rms"] - d["rms"]) > 0.5 for d in distinct):
            distinct.append(r)
    refused, kept = [], []
    for r in distinct:
        why = check(r["cam"]) if check else None
        (refused if why else kept).append(r if not why else {**r, "why": why})
    if not kept:
        return {"best": None, "refused": refused, "problem": prob, "starts": restarts, "converged": 0}
    best = kept[0]
    reach = float(np.linalg.norm(prob.xyz.mean(axis=0) - best["cam"]["eye"])) if len(prob.xyz) else 10.0
    best.update(spread(prob, best), reach_m=reach)
    near_as_good = max(best["rms"] * 1.5, best["rms"] + 0.002 * max(prob.w, prob.h))
    rivals = [r for r in kept[1:] if r["rms"] <= near_as_good and np.linalg.norm(r["cam"]["eye"] - best["cam"]["eye"]) > max(1.0, 0.05 * reach)]
    same = sum(np.linalg.norm(r["cam"]["eye"] - best["cam"]["eye"]) < max(0.3, 0.01 * reach) for r in found)
    return {"best": best, "rivals": rivals, "refused": [r for r in refused if r["rms"] < best["rms"]], "problem": prob, "starts": restarts, "converged": int(same)}


def spread(prob, best):
    """How far the camera could move for the pairs' own noise: one standard deviation of the eye's place (its longest
    axis, in meters, and that axis) and of the fov, from the fit's Jacobian. A flat valley, such as points nearly in one
    plane seen square on (distance and lens trade off), shows as a large spread even when the error is small."""
    x = prob.vector(best["cam"])
    steps = np.maximum(np.abs(x) * 1e-6, 1e-6)
    cols = []
    for i in range(len(x)):
        up, down = x.copy(), x.copy()
        up[i] += steps[i]
        down[i] -= steps[i]
        cols.append((prob.residuals(up) - prob.residuals(down)) / (2 * steps[i]))
    J = np.array(cols).T
    noise = max(best["rms"], 0.5)
    cov = noise ** 2 * np.linalg.pinv(J.T @ J)
    where = [i for i, n in enumerate(prob.free) if n in ("ex", "ey", "ez")]
    out = {"eye_sd_m": 0.0, "eye_sd_axis": [0.0, 0.0, 0.0], "fov_sd_deg": 0.0}
    if where:
        sub = cov[np.ix_(where, where)]
        values, vectors = np.linalg.eigh(sub)
        axis = np.zeros(3)
        for k, i in enumerate(where):
            axis[NAMES.index(prob.free[i])] = vectors[k, -1]
        out["eye_sd_m"] = float(math.sqrt(max(values[-1], 0)))
        out["eye_sd_axis"] = [round(float(v), 2) for v in axis]
    if "logF" in prob.free:
        i = prob.free.index("logF")
        F = best["cam"]["F"]
        dfov = 2 * (prob.h / 2 / F) / (1 + (prob.h / 2 / F) ** 2)  # d fov / d logF in radians
        out["fov_sd_deg"] = float(math.degrees(dfov * math.sqrt(max(cov[i, i], 0))))
    return out


SPREAD_LIMIT = 0.05  # the eye's place may be uncertain by at most this share of its distance to the points for a good camera


def quality(result):
    """good / rough / failed, and why, from the rms error per 1000 px of the photo's long side, the redundancy, and rivals."""
    best, prob = result["best"], result["problem"]
    if best is None:
        return "failed", "every camera that fits was refused: " + "; ".join(sorted({r["why"] for r in result["refused"]}))[:300]
    per_k = best["rms"] * 1000 / max(prob.w, prob.h)
    worst = float(np.max(best["point_px"])) * 1000 / max(prob.w, prob.h) if len(best["point_px"]) else 0.0
    spare = prob.count() - len(prob.free)
    why = [f"rms {best['rms']:.1f} px ({per_k:.1f} per 1000 px)"]
    label = "good" if per_k <= QUALITY_GOOD else "rough" if per_k <= QUALITY_ROUGH else "failed"
    if label == "good" and worst > 3 * QUALITY_GOOD:
        label, _ = "rough", why.append(f"one point is off by {worst:.0f} per 1000 px: a wrong pair, or the model is off there")
    if label == "good" and spare < 4:
        label, _ = "rough", why.append(f"only {spare} more measurements than unknowns: add points or lines to confirm it")
    if label == "good" and best.get("eye_sd_m", 0) > SPREAD_LIMIT * best.get("reach_m", 1e9):
        label, _ = "rough", why.append(f"the eye's place is uncertain by about {best['eye_sd_m']:.1f} m (of {best['reach_m']:.0f} m) along {best['eye_sd_axis']}: "
                                       "the pairs barely tell distance from lens; add a point in depth, an upright far from the others, or fix the fov")
    if label != "failed" and result["rivals"]:
        label, _ = "rough", why.append(f"{len(result['rivals'])} other camera(s) fit nearly as well from elsewhere: add an eye height, a line or a point in depth")
    return label, "; ".join(why)


def report(result, pairs):
    """The per-pair errors, worst first."""
    best, prob = result["best"], result["problem"]
    out = []
    if best is None:
        return out
    uv, _ = project(best["cam"], prob.xyz)
    for (px, at, what), e, seen in zip(pairs["points"], best["point_px"], uv):
        out.append({"what": what, "px": [round(float(v), 1) for v in px], "model_px": [round(float(v), 1) for v in seen], "error_px": round(float(e), 1)})
    for i, (ends, d, what, _) in enumerate(pairs["lines"]):
        e = best["line_px"][2 * i:2 * i + 2]
        out.append({"what": what, "line": True, "error_px": round(float(np.max(np.abs(e))), 1)})
    if pairs["horizon"] is not None:
        out.append({"what": "horizon", "error_px": round(float(np.max(np.abs(best["horizon_px"]))), 1)})
    return sorted(out, key=lambda r: -r["error_px"])
