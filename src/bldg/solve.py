"""Sizes the photos agree on: several cameras and the unknown measurements solved together, then tried on photos held back.

What a solve reads, `solves/<name>.json` in the building's folder (kept in the repo; it holds measurements, no photos):
    unknowns  {"ridge": 12, "floor": {"start": 0, "min": -2, "max": 1, "near": [0.3, 0.2], "what": "..."}}   meters. A number is
              the starting guess; min and max bound it; near [value, give] is what another witness says and how far it may be off
    points    {"gable peak": [43, "mid", "ridge"], "south foot": ["mid - half", 0, 0], "floor edge": [null, 3.4, "floor"]}
              model coordinates: numbers, unknowns, or sums of them ("a + 1.2", "2*a - b"); null slides along that axis (an edge
              whose place along its length is not known), separately at every reading
    photos    {"<source id>": {"size_px": [w, h], "px": {"gable peak": [812, 90], "floor edge": [[10, 900], [400, 610]]}}}   and,
              as in a .fit.json: lines, horizon, eye, level, fov, roll, min_z; stretch: true fits an upright stretch of the
              picture, and photos naming the same stretch ("a word") share one
    check     [source ids] held back: they do not set the sizes, they test them
    note      what you decided and why
"""
import math
import re

from . import camera
from .camera import np
from .data import BldgError

FIELDS = {"unknowns", "points", "photos", "check", "note"}
UNKNOWN_FIELDS = {"start", "min", "max", "near", "what"}
CAMERA_FIELDS = ("lines", "horizon", "eye", "level", "fov", "roll", "min_z")
PHOTO_FIELDS = {"size_px", "px", "stretch", *CAMERA_FIELDS}
READING = 3.0  # expected reading error, px per 1000 px of the photo's long side: sets the robust loss and the weight of `near`
STRETCH = (0.75, 1.33)
WEAK_M = 0.5  # an unknown less certain than this is reported as weak
TERM = re.compile(r"\s*([+-]?)\s*(?:(\d+(?:\.\d+)?)\s*\*\s*)?([A-Za-z_]\w*|\d+(?:\.\d+)?)")
HELP = "see docs/data-model.md, \"Solving photos together\""


def bad(where, msg, fix=HELP):
    raise BldgError(f"{where}: {msg}", fix)


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def expression(value, names, where):
    """A coordinate as (constant, {unknown: factor}); None for a sliding one."""
    if value is None:
        return None
    if _num(value):
        return float(value), {}
    if not isinstance(value, str) or not value.strip():
        bad(where, f"a coordinate must be a number, a sum of unknowns or null, not {value!r}")
    total, terms, at = 0.0, {}, 0
    while value[at:].strip():
        m = TERM.match(value, at)
        if not m or (at and not m[1]):
            bad(where, f"cannot read '{value}'", "write a sum such as \"mid - half\", \"ridge + 0.3\" or \"2*bay\"")
        k = (-1 if m[1] == "-" else 1) * float(m[2] or 1)
        if m[3][0].isdigit():
            total += k * float(m[3])
        elif m[3] in names:
            terms[m[3]] = terms.get(m[3], 0) + k
        else:
            bad(where, f"'{m[3]}' is not one of the unknowns", f"add it to unknowns, or use one of: {', '.join(names) or 'none yet'}")
        at = m.end()
    return total, terms


def read(raw, where="solve file"):
    """Check a solve file and return it ready to use; raise BldgError with a fix for the first problem."""
    camera.need("solve")
    if not isinstance(raw, dict):
        bad(where, "must be a JSON object")
    for key in sorted(set(raw) - FIELDS):
        bad(where, f"unknown field '{key}'", f"the fields are: {', '.join(sorted(FIELDS))}")
    if not isinstance(raw.get("unknowns", {}), dict) or not isinstance(raw.get("points"), dict) or not isinstance(raw.get("photos"), dict):
        bad(where, "unknowns, points and photos must be objects")
    unknowns = {}
    for name, u in raw.get("unknowns", {}).items():
        u = {"start": u} if _num(u) else u
        at = f"{where}: unknowns.{name}"
        if not re.fullmatch(r"[A-Za-z_]\w*", name):
            bad(at, "a name is letters, digits and _")
        if not isinstance(u, dict) or set(u) - UNKNOWN_FIELDS or not _num(u.get("start")):
            bad(at, "must be a starting guess in meters, or {\"start\": ..., \"min\", \"max\", \"near\", \"what\"}")
        lo, hi, near = u.get("min", -math.inf), u.get("max", math.inf), u.get("near")
        if not all(v in (-math.inf, math.inf) or _num(v) for v in (lo, hi)) or not lo <= u["start"] <= hi or lo == hi:
            bad(at, "start must lie between min and max", "to hold a value, use bldg solve --hold name=value")
        if near is not None and not (isinstance(near, list) and len(near) == 2 and all(map(_num, near)) and near[1] > 0):
            bad(at, "near must be [value, how far it may be off] in meters")
        unknowns[name] = {"start": float(u["start"]), "min": lo, "max": hi, "near": near}
    points = {}
    for name, at in raw["points"].items():
        if not isinstance(at, list) or len(at) != 3 or at.count(None) > 1:
            bad(f"{where}: points.{name}", "must be [x, y, z] with at most one null")
        points[name] = [expression(v, unknowns, f"{where}: points.{name}") for v in at]
    photos = {}
    for sid, p in raw["photos"].items():
        at = f"{where}: photos.{sid}"
        if not isinstance(p, dict) or set(p) - PHOTO_FIELDS:
            bad(at, "unknown field(s)", f"the fields are: {', '.join(sorted(PHOTO_FIELDS))}")
        if not isinstance(p.get("px"), dict):
            bad(at, "px must be {\"point name\": [x, y]}")
        readings = []
        for name, px in p["px"].items():
            if name not in points:
                bad(at, f"'{name}' is not in points", "give its model coordinates in points, spelled the same")
            many = px if isinstance(px, list) and px and isinstance(px[0], list) else [px]
            for xy in many:
                if not (isinstance(xy, list) and len(xy) == 2 and all(map(_num, xy))):
                    bad(at, f"'{name}' must be [x, y] pixels, or a list of them")
                readings.append((name, xy))
        stretch = p.get("stretch", False)
        if not isinstance(stretch, (bool, str)):
            bad(at, "stretch must be true, or a word photos share")
        pairs = camera.read_pairs({**{k: p[k] for k in CAMERA_FIELDS if k in p}, "size_px": p.get("size_px"),
                                   "points": [{"px": xy, "at": [0, 0, 0], "what": n} for n, xy in readings]}, at)
        photos[sid] = {"pairs": pairs, "readings": [n for n, _ in readings], "stretch": sid if stretch is True else stretch or None}
    held = raw.get("check", [])
    if not isinstance(held, list) or [s for s in held if s not in photos]:
        bad(where, "check must list sources that are in photos")
    return {"unknowns": unknowns, "points": points, "photos": photos, "check": held}


class Joint:
    """One solve: the unknowns, the sliding coordinates and the photos' cameras in one vector, residuals in px per 1000 px."""

    def __init__(self, spec, photos, held=None, stretches=None):
        self.spec, self.held, self.stretches = spec, dict(held or {}), dict(stretches or {})
        self.ids = list(photos)
        self.names = [n for n in spec["unknowns"] if n not in self.held and any(n in self.uses(s) for s in self.ids)]
        self.photos, at = [], len(self.names)
        for sid in self.ids:
            p = spec["photos"][sid]
            prob = camera.Problem(p["pairs"])
            coords = [spec["points"][n] for n in p["readings"]]
            const = np.array([[c[0] if c else 0.0 for c in row] for row in coords]).reshape(-1, 3)
            factor = np.zeros((len(coords), 3, len(self.names)))
            slides = []
            for i, row in enumerate(coords):
                for k, c in enumerate(row):
                    if c is None:
                        slides.append((i, k))
                        continue
                    for n, f in c[1].items():
                        if n in self.held:
                            const[i, k] += f * self.held[n]
                        else:
                            factor[i, k, self.names.index(n)] = f
            self.photos.append({"id": sid, "prob": prob, "const": const, "factor": factor, "slides": slides, "at": at,
                                "size": len(prob.free) + len(slides), "stretch": p["stretch"], "uv": prob.uv.copy(), "per_k": 1000 / max(prob.w, prob.h)})
            at += len(prob.free) + len(slides)
        self.groups = sorted({p["stretch"] for p in self.photos if p["stretch"]} - set(self.stretches))
        self.stretch_at, self.size = at, at + len(self.groups)
        self.near = [(i, *spec["unknowns"][n]["near"]) for i, n in enumerate(self.names) if spec["unknowns"][n]["near"]]

    def uses(self, sid):
        return {n for name in self.spec["photos"][sid]["readings"] for c in self.spec["points"][name] if c for n in c[1]}

    def bounds(self):
        lo, hi = np.full(self.size, -np.inf), np.full(self.size, np.inf)
        for i, n in enumerate(self.names):
            lo[i], hi[i] = self.spec["unknowns"][n]["min"], self.spec["unknowns"][n]["max"]
        for p in self.photos:
            a, b = p["prob"].bounds()
            lo[p["at"]:p["at"] + len(a)], hi[p["at"]:p["at"] + len(b)] = a, b
        lo[self.stretch_at:], hi[self.stretch_at:] = map(math.log, STRETCH)
        return lo, hi

    def places(self, p, x):
        """The model points of one photo's readings."""
        xyz = p["const"] + p["factor"] @ x[:len(self.names)]
        first = p["at"] + len(p["prob"].free)
        for j, (i, k) in enumerate(p["slides"]):
            xyz[i, k] = x[first + j]
        return xyz

    def stretch(self, p, x):
        """How much taller than true this picture is (1 when it is not in question)."""
        if p["stretch"] in self.groups:
            return math.exp(x[self.stretch_at + self.groups.index(p["stretch"])])
        return self.stretches.get(p["stretch"], 1.0)

    def seen(self, p, x):
        """One photo's camera and errors: points, lines and horizon in its pixels."""
        prob = p["prob"]
        prob.xyz = self.places(p, x)
        s = self.stretch(p, x)
        prob.uv = p["uv"].copy()
        prob.uv[:, 1] = prob.h / 2 + (prob.uv[:, 1] - prob.h / 2) / s  # take the stretch out of the reading, weigh it in photo pixels
        cam = prob.camera(x[p["at"]:p["at"] + len(prob.free)])
        pts, lines, hz = prob.parts(cam)
        return cam, pts * [1.0, s], lines, hz

    def one(self, p, x):
        _, pts, lines, hz = self.seen(p, x)
        return np.concatenate([pts.ravel(), lines, hz]) * p["per_k"]

    def prior(self, x):
        return np.array([(x[i] - v) / give * READING for i, v, give in self.near])

    def residuals(self, x):
        return np.concatenate([self.one(p, x) for p in self.photos] + [self.prior(x)])

    def jacobian(self, x):
        """Forward differences; a camera's own numbers touch only its own photo."""
        base = [self.one(p, x) for p in self.photos]
        starts = np.cumsum([0] + [len(b) for b in base])
        J = np.zeros((starts[-1] + len(self.near), self.size))

        def column(j, which):
            step = 1e-6 * max(1.0, abs(x[j]))
            moved = x.copy()
            moved[j] += step
            for i in which:
                J[starts[i]:starts[i + 1], j] = (self.one(self.photos[i], moved) - base[i]) / step
        for j in range(len(self.names)):
            column(j, range(len(self.photos)))
        for i, p in enumerate(self.photos):
            for j in range(p["at"], p["at"] + p["size"]):
                column(j, [i])
        for g, name in enumerate(self.groups):
            column(self.stretch_at + g, [i for i, p in enumerate(self.photos) if p["stretch"] == name])
        for row, (i, _, give) in enumerate(self.near):
            J[starts[-1] + row, i] = READING / give
        return J

    def cameras(self, values, restarts, seed):
        """Each photo's candidate cameras for guessed sizes, best first, from its fully known points."""
        x = np.zeros(self.size)
        x[:len(values)] = values
        out = []
        for p in self.photos:
            xyz, sliding = self.places(p, x), {i for i, _ in p["slides"]}
            pairs = dict(p["prob"].p, points=[(px, at, what) for i, ((px, _, what), at) in enumerate(zip(p["prob"].p["points"], xyz)) if i not in sliding])
            try:
                found = camera.fit(pairs, restarts=restarts, seed=seed)
            except BldgError as e:
                raise BldgError(f"{p['id']}: no camera to start from: {e.message}",
                                "each photo needs about 5 points that do not slide (null), or a fixed eye or fov; check its pixels and the starting guesses")
            out.append([found["best"]["cam"]] + [r["cam"] for r in found["rivals"]])
        return out

    def start(self, values, cams):
        x = np.zeros(self.size)
        x[:len(self.names)] = values
        for p, cam in zip(self.photos, cams):
            n = len(p["prob"].free)
            x[p["at"]:p["at"] + n] = p["prob"].vector(cam)
            xyz = self.places(p, x)
            known = np.delete(xyz, [i for i, _ in p["slides"]], axis=0)
            for j, (i, k) in enumerate(p["slides"]):  # where along its edge the reading falls nearest its pixel
                lo, hi = min(known[:, k].min(), cam["eye"][k]) - 10, max(known[:, k].max(), cam["eye"][k]) + 10
                trial = np.repeat(xyz[i:i + 1], 400, axis=0)
                trial[:, k] = np.linspace(lo, hi, 400)
                uv, depth = camera.project(cam, trial)
                miss = np.where(depth > 0.3, np.linalg.norm(uv - p["uv"][i], axis=1), np.inf)
                x[p["at"] + n + j] = trial[int(np.argmin(miss)), k]
        return x

    def run(self, rounds=4, seed=1, restarts=24, cams=None):
        """Solve from several starting points. Returns the runs, best first."""
        from scipy.optimize import least_squares
        lo, hi = self.bounds()
        rng = np.random.default_rng(seed)
        guess = np.array([self.spec["unknowns"][n]["start"] for n in self.names])
        cams = cams or self.cameras(guess, restarts, seed)
        runs = []
        for r in range(rounds):
            values = guess if r == 0 else np.clip(guess + rng.normal(0, np.maximum(0.5, 0.05 * np.abs(guess))), lo[:len(guess)], hi[:len(guess)])
            x0 = self.start(values, [c[r % len(c)] for c in cams])
            x0 = np.clip(x0, lo + 1e-9, hi - 1e-9)
            try:
                got = least_squares(self.residuals, x0, jac=self.jacobian, bounds=(lo, hi), loss="soft_l1", f_scale=READING, x_scale="jac", max_nfev=300)
            except (ValueError, np.linalg.LinAlgError):
                continue
            runs.append({"x": got.x, "misfit": float(got.cost)})
        if not runs:
            raise BldgError("the photos could not be solved together", "check each photo alone first with bldg fit-camera, then the starting guesses")
        return sorted(runs, key=lambda r: r["misfit"])

    def certainty(self, x):
        """Each unknown's standard deviation in meters, None where these photos leave it free (or let it trade off freely)."""
        J, res = self.jacobian(x), self.residuals(x)
        noise = max(0.5, math.sqrt(float(np.sum(res ** 2)) / max(1, len(res) - self.size)))
        scale = np.linalg.norm(J, axis=0)
        scale[scale == 0] = 1.0
        _, s, Vt = np.linalg.svd(J / scale, full_matrices=True)
        s = np.concatenate([s, np.zeros(self.size - len(s))])
        loose = s < 1e-5 * s[0]
        var = np.sum((Vt[~loose] / s[~loose, None]) ** 2, axis=0) * noise ** 2 / scale ** 2
        free = np.sum(Vt[loose] ** 2, axis=0) > 1e-6
        return [None if free[i] else math.sqrt(var[i]) for i in range(len(self.names))]


def _photo_report(joint, p, x):
    cam, pts, lines, hz = joint.seen(p, x)
    err = np.linalg.norm(pts, axis=1)
    rms = math.sqrt(float(np.mean(np.concatenate([err ** 2, lines ** 2, hz ** 2]))))
    label = "good" if rms * p["per_k"] <= camera.QUALITY_GOOD else "rough" if rms * p["per_k"] <= camera.QUALITY_ROUGH else "failed"
    names = joint.spec["photos"][p["id"]]["readings"]
    out = {"rms_px": round(rms, 1), "quality": label, "eye": [round(float(v), 2) for v in cam["eye"]], "fov": camera.to_model(cam)["fov"],
           "worst": [{"what": names[i], "error_px": round(float(err[i]), 1)} for i in np.argsort(-err)[:3]]}
    if p["stretch"]:
        out["stretch"] = round(joint.stretch(p, x), 3)
    return out


def _try_on(spec, sid, values, stretches, restarts, seed):
    """One held-back photo against the solved sizes: only its camera is fitted. Then, one unknown at a time, what this photo
    alone would make it, which is the independent error in meters."""
    p = spec["photos"][sid]
    if p["stretch"] and p["stretch"] not in stretches:
        bad(f"photos.{sid}", "a held-back photo cannot fit a stretch of its own", "remove stretch, or name one that a solving photo has too")
    fixed = Joint(spec, [sid], held=values, stretches=stretches)
    q = fixed.photos[0]
    cams = fixed.cameras([], restarts, seed)
    x = fixed.run(rounds=1, cams=[cams[0][:1]])[0]["x"]
    out = _photo_report(fixed, q, x)
    cam, pts, _, _ = fixed.seen(q, x)
    _, depth = camera.project(cam, q["prob"].xyz)
    off = np.linalg.norm(pts, axis=1) * depth / cam["F"]
    out["error_m"] = {"median": round(float(np.median(off)), 2), "worst": round(float(np.max(off)), 2)}
    alone = {}
    for name in sorted(fixed.uses(sid)):
        one = Joint(spec, [sid], held={k: v for k, v in values.items() if k != name}, stretches=stretches)
        one.near = []  # its own word, not the other witness's
        one.spec = {**spec, "unknowns": {**spec["unknowns"], name: {**spec["unknowns"][name], "start": values[name]}}}
        got = one.run(rounds=1, cams=[[cam]])[0]["x"]
        sd = one.certainty(got)[0]
        if sd is not None and sd < 2 * WEAK_M:
            alone[name] = {"value": round(float(got[0]), 2), "off_by_m": round(float(got[0]) - values[name], 2), "sd_m": round(sd, 2)}
    out["alone_says"] = alone
    if not alone:
        out["note"] = "this photo reads none of the unknowns well enough to test them: hold back one that shows them"
    return out


def solve(spec, hold=None, rounds=4, seed=1, restarts=24, test=True):
    """Solve the photos that are not held back; returns the sizes, each photo's error, and the test on the held-back ones (`test`)."""
    hold = dict(hold or {})
    for name in hold:
        if name not in spec["unknowns"]:
            raise BldgError(f"--hold {name}: there is no such unknown", f"the unknowns are: {', '.join(spec['unknowns'])}")
    used = [s for s in spec["photos"] if s not in spec["check"]]
    if len(used) < 2:
        raise BldgError("a solve needs at least 2 photos that are not held back", "for one photo, use bldg fit-camera")
    joint = Joint(spec, used, held=hold)
    unread = [n for n in spec["unknowns"] if n not in hold and n not in joint.names]
    if unread:
        raise BldgError(f"no solving photo reads: {', '.join(unread)}", "add a point that uses it to a photo that is not held back, or remove it")
    count = len(joint.residuals(np.zeros(joint.size)))
    if count < joint.size:
        raise BldgError(f"{count} measurements cannot fix {joint.size} unknowns", "read more points, share points between photos, or fix what you know (eye, level, fov, a coordinate)")
    runs = joint.run(rounds, seed, restarts)
    x, best = runs[0]["x"], runs[0]["misfit"]
    n = len(joint.names)
    same = [r for r in runs if np.all(np.abs(r["x"][:n] - x[:n]) < 0.05)]
    rivals = [r for r in runs if r["misfit"] <= 1.1 * best + 1 and not np.all(np.abs(r["x"][:n] - x[:n]) < 0.05)]
    warnings, unknowns = [], {}
    for i, (name, sd) in enumerate(zip(joint.names, joint.certainty(x))):
        seen = [s for s in used if name in joint.uses(s)]
        unknowns[name] = {"value": round(float(x[i]), 3), "sd_m": None if sd is None else round(sd, 3), "photos": len(seen)}
        u = spec["unknowns"][name]
        if sd is None:
            warnings.append(f"{name} is not fixed by these photos: give a known size or coordinate near it, or read it in another photo")
        elif sd > WEAK_M:
            warnings.append(f"{name} is weak (about {sd:.1f} m either way): read it from another angle")
        elif len(seen) == 1 and not u["near"]:
            warnings.append(f"{name} rests on one photo ({seen[0]})")
        if min(abs(x[i] - u["min"]), abs(x[i] - u["max"])) < 1e-3:
            warnings.append(f"{name} ran into its min or max")
    values = {**{k: float(v) for k, v in zip(joint.names, x)}, **hold}
    photos = {p["id"]: _photo_report(joint, p, x) for p in joint.photos}
    for sid, p in photos.items():
        if p["quality"] == "failed":
            warnings.append(f"{sid} does not agree with the others: a wrong reading, a year when the building differed, or an edited picture")
    stretches = {p["stretch"]: joint.stretch(p, x) for p in joint.photos if p["stretch"]}
    for name, s in stretches.items():
        if abs(s - 1) > 0.02:
            who = ", ".join(p["id"] for p in joint.photos if p["stretch"] == name)
            warnings.append(f"read as {abs(s - 1):.0%} {'too tall' if s > 1 else 'too flat'} (a stretched picture): {who}. Heights that rest on them depend on that")
    if rivals:
        warnings.append("other sizes fit about as well: " + "; ".join(", ".join(f"{k} {v:.2f}" for k, v in zip(joint.names, r["x"])) for r in rivals[:2]))
    checks = {s: _try_on(spec, s, values, stretches, restarts, seed) for s in spec["check"]} if test else {}
    if not spec["check"]:
        warnings.append("no photo is held back, so nothing here tests the sizes: list 2 or 3 in check")
    solid = all(u["sd_m"] is not None for u in unknowns.values()) and all(p["quality"] != "failed" for p in photos.values())
    return {"ok": solid, "unknowns": unknowns, **({"held": hold} if hold else {}), "misfit": round(best, 1), "photos": photos, "check": checks,
            "reached_by": f"{len(same)} of {len(runs)} starts", "warnings": warnings, "values": values}


def fit_files(spec, raw, values):
    """points, size and camera options of each photo's .fit.json with the solved sizes filled in."""
    out = {}
    for sid, p in spec["photos"].items():
        points = []
        for (px, _, what), name in zip(p["pairs"]["points"], p["readings"]):
            at = spec["points"][name]
            if None not in at:
                points.append({"px": [round(float(v), 1) for v in px], "at": [round(c + sum(f * values[n] for n, f in t.items()), 3) for c, t in at], "what": what})
        out[sid] = {"source": sid, "size_px": list(p["pairs"]["size"]), "points": points, **{k: raw["photos"][sid][k] for k in CAMERA_FIELDS if k in raw["photos"][sid]}}
    return out


def starter(fits, check):
    """A solve file begun from pairs files: points with the same description become one point. Every coordinate is still a
    number; replace the ones to solve for with names."""
    points, photos = {}, {}
    for sid, fit in fits.items():
        px = {}
        for i, p in enumerate(fit.get("points") or []):
            name = p.get("what") or f"{sid} point {i + 1}"
            if points.setdefault(name, p["at"]) != p["at"]:
                name = f"{name} ({sid})"
                points[name] = p["at"]
            px[name] = p["px"]
        photos[sid] = {"size_px": fit.get("size_px"), "px": px, **{k: fit[k] for k in CAMERA_FIELDS if k in fit}}
    return {"unknowns": {}, "points": points, "photos": photos, "check": check, "note": ""}
