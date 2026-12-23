"""Mission San Juan Capistrano, California (mission-san-juan-capistrano): this building's own generators.

The quadrangle's wings are not square to the stone church, so each wing is drawn in its own straight frame (x along
the wing, y across it, z up, meters) and set in place with `position` and `rotation_deg`. A long wall is drawn as if it
faced south: u runs along it, d goes into it from the outer face. Sizes come from the HABS sheets of 1936-37.
Whatever is laid on a surface stands at least 6 mm proud of it; parts that meet tuck 1 cm inside or stop short.
"""
import math

from ..generators import generator

B = "mission-san-juan-capistrano"
P = 0.008  # how far paint and thin trim stand proud
WOOD, DARKWOOD, STONE, TILE, BRICK, IRON = "#6b4a30", "#4a3222", "#b9a98a", "#b0633f", "#a8654a", "#2c2a28"
PLASTER, GLASS = "#efe9dc", "#2a3034"


def _g(*main):
    return generator("building", main=main or ("wall",), building=B)


def _move(s, start, x=0.0, y=0.0, deg=0.0, z=0.0):
    """Turn and shift everything drawn since `start`."""
    c, n = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    s.verts[start:] = [(x + a * c - b * n, y + a * n + b * c, h + z) for a, b, h in s.verts[start:]]


def _side(s, start, side, length, depth):
    """A wall drawn as the south wall (outside at y = 0, facing -y) of a length x depth block goes to its real side.
    Distances along W and E walls run north, along N and S walls east."""
    if side == "N":
        s.verts[start:] = [(x, depth - y, z) for x, y, z in s.verts[start:]]
    elif side == "W":
        s.verts[start:] = [(y, x, z) for x, y, z in s.verts[start:]]
    elif side == "E":
        s.verts[start:] = [(length - y, x, z) for x, y, z in s.verts[start:]]


# ---- openings -------------------------------------------------------------------------------------------------

def _hole(o, grow=0.0, lift=None, sill=None):
    """The edge of an opening, from its lower left corner up, over and down. `top`: flat, round, arch (low) or full (a circle)."""
    h, z0, z1 = o["w"] / 2 + grow, o.get("sill", 0) if sill is None else sill, o["head"] + (grow if lift is None else lift)
    a, b, kind = o["at"] - h, o["at"] + h, o.get("top", "flat")
    if kind == "full":
        r = (z1 - z0) / 2
        return [(o["at"] - r * math.cos(t), (z0 + z1) / 2 + r * math.sin(t)) for t in (2 * math.pi * i / 20 for i in range(20))]
    if kind == "flat":
        return [(a, z0), (a, z1), (b, z1), (b, z0)]
    rise = h if kind == "round" else o.get("rise", h * 0.25)
    return [(a, z0)] + [(o["at"] - h * math.cos(math.pi * i / 14), z1 - rise + rise * math.sin(math.pi * i / 14)) for i in range(15)] + [(b, z0)]


def _slab(s, front, back, y0, y1, mat, inner=None, reveal=None):
    """A wall between y0 and y1 with holes. `front` and `back` are matching lists of rings (the outline first, then
    the holes), so a hole can be wider on the room side (splayed)."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    tri = tessellate_polygon([[Vector((x, z, 0)) for x, z in r] for r in front])
    a, n = len(s.verts), sum(map(len, front))
    s.verts += [(x, y0, z) for r in front for x, z in r] + [(x, y1, z) for r in back for x, z in r]
    s.faces += [tuple(a + i for i in t) for t in tri] + [tuple(a + n + i for i in t) for t in tri]
    s.mats += [mat] * len(tri) + [inner or mat] * len(tri)
    first = 0
    for k, r in enumerate(front):
        for i in range(len(r)):
            j = (i + 1) % len(r)
            s.faces.append((a + first + i, a + first + j, a + n + first + j, a + n + first + i))
            s.mats.append((reveal or inner or mat) if k else mat)
        first += len(r)


def _ragged(top, length, rough, seed=0):
    """Break a wall top into uneven courses, as fallen masonry leaves it: steps a hand to a half meter wide."""
    line = [(0.0, top), (length, top)] if isinstance(top, (int, float)) else [tuple(p) for p in top]
    if not rough:
        return line
    at = lambda u: next((a[1] + (b[1] - a[1]) * (u - a[0]) / (b[0] - a[0]) for a, b in zip(line, line[1:]) if a[0] <= u <= b[0]), line[-1][1])
    rnd = lambda i: (math.sin(seed * 12.9898 + i * 78.233) * 43758.5453) % 1
    out, u, i = [], line[0][0], 0
    end = line[-1][0]
    while u < end - 0.05:
        v = min(end, u + (0.22 + 0.4 * rnd(2 * i)) / (1 + 0.8 * abs(at(u + 0.3) - at(u)) / 0.3))
        z = at((u + v) / 2) + rough * (rnd(2 * i + 1) - 0.55)
        r = z - at((u + v) / 2)
        out += [(u + (0.02 if out else 0), at(u) * 0.75 + (z - r) * 0.25 + r), (v, at(v) * 0.75 + (z - r) * 0.25 + r - 0.03)]
        u, i = v, i + 1
    return [(round(a, 3), round(max(b, 0.05), 3)) for a, b in out]


def _wall(s, length, top, t, openings=(), mat="wall", inner=None, x0=0.0, z0=0.0):
    """A straight wall from x0 to length, `t` thick, facing -y, with its openings, frames, doors and glass.

    `top` is a height or a drawn top line [[x, z], ...] for a ruined wall.
    """
    line = [(x0, top), (length, top)] if isinstance(top, (int, float)) else [tuple(p) for p in top]
    doors = sorted((o for o in openings if o.get("sill", 0) <= z0), key=lambda o: o["at"])
    holes = [o for o in openings if o.get("sill", 0) > z0]
    front, back = [(x0, z0)], [(x0, z0)]
    for o in doors:
        sp = o.get("splay", 0)
        front += _hole(o, sill=z0)
        back += _hole(o, sp, lift=sp * 0.5, sill=z0)
    front, back = front + [(length, z0)] + line[::-1], back + [(length, z0)] + line[::-1]
    fr, bk = [front], [back]
    for o in holes:
        if o.get("blind"):
            continue
        sp = o.get("splay", 0)
        fr.append(_hole(o))
        ring = _hole(o, sp, lift=sp * 0.5)
        bk.append([(x, z - sp * 0.4 if z <= o["sill"] + 1e-6 else z) for x, z in ring] if o.get("top") != "full" else _hole({**o, "sill": o["sill"] - sp, "head": o["head"] + sp}))
    _slab(s, fr, bk, 0, t, mat, inner)
    for o in openings:
        _dress(s, o, t, z0)


def _dress(s, o, t, z0=0.0):
    """What stands in and around one opening: door leaves, glass, bars, shutters, a stone or plaster frame, a hood."""
    at, h, sill, head, kind = o["at"], o["w"] / 2, max(o.get("sill", 0), z0), o["head"], o.get("fill", "open")
    y = min(t * 0.45, o.get("set", 0.3))
    wood = o.get("wood", WOOD)
    if kind == "door":
        ring = _hole({**o, "sill": sill}, 0.01)
        s.prism(ring, y, y + 0.06, wood)
        cols, rows = o.get("panels", [2, 4])
        flat = head if o.get("top", "flat") == "flat" else head - (h if o.get("top") == "round" else o.get("rise", h * 0.25))
        cw, ch = 2 * h / cols, (flat - sill) / rows
        for i in range(cols):
            for j in range(rows):
                a, b, c, d = at - h + cw * i + 0.05, at - h + cw * (i + 1) - 0.05, sill + ch * j + 0.05, sill + ch * (j + 1) - 0.05
                s.solid([(a, y - 0.002, c), (b, y - 0.002, c), (b, y - 0.002, d), (a, y - 0.002, d)],
                        [(a + 0.05, y - 0.028, c + 0.05), (b - 0.05, y - 0.028, c + 0.05), (b - 0.05, y - 0.028, d - 0.05), (a + 0.05, y - 0.028, d - 0.05)], wood)
        if o.get("double", cols > 2):
            s.box(at - 0.02, y - 0.012, sill + 0.013, at + 0.02, y + 0.05, flat - 0.01, DARKWOOD)
        s.tube(at + h * (0.12 if cols > 2 else 0.7), y - 0.05, sill + 0.98, sill + 1.06, 0.03, IRON, sides=8)
    elif kind == "planks":
        s.prism(_hole({**o, "sill": sill}, 0.01), y, y + 0.05, wood)
        n = max(2, round(2 * h / 0.24))
        for i in range(1, n):
            x = at - h + 2 * h * i / n
            s.box(x - 0.012, y - 0.01, sill + 0.013, x + 0.012, y + 0.02, head - (0.02 if o.get("top", "flat") == "flat" else h * 0.6), DARKWOOD)
    elif kind == "niche":  # closed at the back: a round-topped recess seen from inside, `depth` deep
        s.prism(_hole({**o, "sill": sill}, 0.012), 0.008, t - o.get("depth", 0.3), "wall")
    elif kind in ("glass", "bars", "shutter"):
        s.prism(_hole(o if o.get("top") == "full" else {**o, "sill": sill - 0.01}, 0.01), y + 0.02, y + 0.04, GLASS if kind != "shutter" else wood)
        if o.get("top") == "full":
            r = (head - sill) / 2
            s.box(at - 0.015, y - 0.01, sill, at + 0.015, y + 0.03, head, wood)
            s.box(at - r, y - 0.012, (sill + head) / 2 - 0.015, at + r, y + 0.028, (sill + head) / 2 + 0.015, wood)
        else:
            for a, b, c, d in ((-h, -h + 0.06, sill, head), (h - 0.06, h, sill, head), (-h + 0.055, h - 0.055, sill, sill + 0.06), (-h + 0.055, h - 0.055, head - 0.06, head)):
                s.box(at + a, y - 0.02, c, at + b, y + 0.055, d, wood)
            cols, rows = o.get("panes", [2, 3])
            for i in range(1, cols):
                x = at - h + 2 * h * i / cols
                w = 0.03 if i * 2 == cols else 0.014
                s.box(x - w, y - 0.015, sill + 0.05, x + w, y + 0.05, head - 0.05, wood)
            for j in range(1, rows):
                z = sill + (head - sill) * j / rows
                s.box(at - h + 0.05, y - 0.012, z - 0.014, at + h - 0.05, y + 0.047, z + 0.014, wood)
        if kind == "bars":
            n = o.get("count", 4)
            for i in range(n):
                x = at - h + 2 * h * (i + 0.5) / n
                r = 0.031
                s.solid([(x - r, y - 0.12, sill - 0.01), (x, y - 0.12 - r, sill - 0.01), (x + r, y - 0.12, sill - 0.01), (x, y - 0.12 + r, sill - 0.01)],
                        [(x - r, y - 0.12, head + 0.01), (x, y - 0.12 - r, head + 0.01), (x + r, y - 0.12, head + 0.01), (x, y - 0.12 + r, head + 0.01)], wood)
    if o.get("frame"):  # [width, how far proud, color]: a raised band round the opening, in stone, brick or plaster
        w, d, *tone = o["frame"]
        tone = tone[0] if tone else STONE
        inner, outer = _hole({**o, "sill": sill}, -P), _hole({**o, "sill": sill}, w)  # just past the reveal, so they share no face
        if sill <= z0 + 1e-6 or o.get("top") == "full":
            pairs = list(zip(inner, outer))
            closed = o.get("top") == "full"
        else:
            outer = [(x, z - w if z <= sill + 1e-6 else z) for x, z in outer]
            inner = [(x, z + P if z <= sill + 1e-6 else z) for x, z in inner]
            pairs, closed = list(zip(inner, outer)), True
        for (p, q), (p2, q2) in zip(pairs, pairs[1:] + (pairs[:1] if closed else [])):
            if math.dist(p, p2) + math.dist(q, q2) > 1e-6:
                s.prism([p, q, q2, p2], -d, 0.03, tone)
    if o.get("hood"):  # [height above the head, half width past the opening, color]: a molded cornice over a door
        up, past, *tone = o["hood"]
        tone, z = tone[0] if tone else STONE, head + up
        for k, (dz, dh, out) in enumerate(((0, 0.05, 0.05), (0.05, 0.08, 0.09), (0.13, 0.05, 0.14))):
            s.box(at - h - past - out, -out, z + dz, at + h + past + out, 0.05, z + dz + dh, tone)
    if o.get("lintel"):  # an exposed wooden beam over the opening
        s.box(at - h - 0.2, -0.03, head - 0.012, at + h + 0.2, 0.15, head + 0.17, DARKWOOD)
    if o.get("sillstone"):
        s.box(at - h - 0.12, -0.07, sill - 0.09, at + h + 0.12, 0.1, sill - 0.006, STONE)


# ---- adobe wings ----------------------------------------------------------------------------------------------

@_g("wall")
def adobe_wing(s, length, depth, height, walls=(0.9, 0.9, 0.9, 0.9), S=(), N=(), W=(), E=(), cross=(), floor=0.1, ceiling=None,
               beams=1.2, lining=PLASTER, tops=None, base=0.0, floor_color=TILE, open_sides="", beam_color=WOOD, corbels=False):
    """A row of rooms with thick adobe walls and real doors and windows, open to look into.

    `walls` are the thicknesses S, N, W, E; `S`, `N`, `W`, `E` list each side's openings: "at" (along the wall from its
    west or south end), "w", "sill", "head", "top" (flat, round, arch, full), "fill" (open, door, planks, glass, bars,
    shutter), "splay", "frame" [width, proud, color], "hood", "lintel", "sillstone". `cross` are walls between rooms
    {"x", "t", "openings"} with distances from the south face. `ceiling` is a height or null (open to the rafters), with a
    beam every `beams` meters. `tops` gives a side a ruined top line [[u, z], ...]. `open_sides` leaves out a side
    where the wing runs into another building.
    """
    tops = tops or {}
    ts, tn, tw, te = walls
    inner = lining and f"+{lining}"
    for side, t, run, items in (("S", ts, length, S), ("N", tn, length, N), ("W", tw, depth, W), ("E", te, depth, E)):
        if side in open_sides:
            continue
        start = len(s.verts)
        a, b = (0.0, run) if side in "SN" else (ts - 0.005, run - tn + 0.005)
        _wall(s, b, tops.get(side, height), t, items, inner=inner, x0=a, z0=base)
        _side(s, start, side, length, depth)
    for c in cross:
        start = len(s.verts)
        _wall(s, depth - tn + 0.005, c.get("top", height - 0.02), c["t"], c.get("openings", ()), mat=inner or "wall", inner=inner, x0=ts - 0.005, z0=base)
        s.verts[start:] = [(c["x"] + y, x, z) for x, y, z in s.verts[start:]]
    x0, x1 = (0 if "W" in open_sides else tw), length - (0 if "E" in open_sides else te)
    if floor:
        s.box(x0 - 0.02, ts - 0.02, base - 0.05, x1 + 0.02, depth - tn + 0.02, floor, floor_color)
    if ceiling:
        s.box(x0 - 0.02, ts - 0.02, ceiling, x1 + 0.02, depth - tn + 0.02, ceiling + 0.08, inner or "wall")
        if beams:
            n = max(1, round((x1 - x0) / beams))
            for i in range(n):
                x = x0 + (x1 - x0) * (i + 0.5) / n
                if all(not (c["x"] - 0.14 < x < c["x"] + c["t"] + 0.14) for c in cross):
                    s.box(x - 0.12, ts - 0.1, ceiling - 0.24, x + 0.12, depth - tn + 0.1, ceiling + 0.03, beam_color)
                    for e, d in ((ts, 1), (depth - tn, -1)) if corbels else ():  # carved brackets under the beam ends
                        for run, z, half in ((0.62, 0.1, 0.1), (0.44, 0.19, 0.085), (0.24, 0.27, 0.07)):
                            ya, yb = sorted((e - d * (0.05 + z / 10), e + d * run))
                            s.box(x - half, ya, ceiling - 0.23 - z, x + half, yb, ceiling - 0.23 - z + 0.105, "#a98f62" if run == 0.62 else beam_color)


@_g("wall")
def wall_line(s, length, top, thickness, openings=(), lining=None, base=0.0, rough=0.0):
    """One free-standing wall, whole or ruined: `top` is a height or a drawn top line [[u, z], ...]. Openings as in adobe_wing."""
    _wall(s, length, _ragged(top, length, rough, length) if rough else top, thickness, openings, inner=lining and f"+{lining}", z0=base)


@_g("roof")
def tile_roof(s, length, span, rise, eave=0.6, rake=(0.2, 0.2), kind="gable", rafters=0.9, gables=True, thickness=0.1, tails=True, gable_color="#dccdb0", tiles=True):
    """A mission-tile roof: a gable along x, or a shed that is high on the north side ("shed").

    It sits on walls at z = 0 and spans `span` in y, `rise` up to the ridge. Half-round tiles are drawn along the eaves
    and the ridge, rafter tails under the eaves. `gables` closes the ends in the wall's plaster, `gable_color`.
    `tiles` false leaves out the round tile ends (a shake roof).
    """
    half = span if kind == "shed" else span / 2
    k = rise / half
    x0, x1 = -rake[0], length + rake[1]

    def slope(run, y0, sign):
        """One slope climbing from the eave at y0 toward +y (sign 1) or -y (sign -1)."""
        def q(x, r, z):
            return (x, y0 + sign * r, r * k + z)
        s.solid([q(x0, -eave, 0.06), q(x1, -eave, 0.06), q(x1, run, 0.06), q(x0, run, 0.06)],
                [q(x0, -eave, 0.06 + thickness), q(x1, -eave, 0.06 + thickness), q(x1, run, 0.06 + thickness), q(x0, run, 0.06 + thickness)], "roof")
        n = max(2, round((x1 - x0) / 0.23))
        w = (x1 - x0) / n
        for i in range(n if tiles else 0):  # the open ends of the cover tiles at the eave
            c = x0 + w * (i + 0.5)
            ring = [(c + w * 0.46 * math.cos(a), 0.055 + thickness + w * 0.5 * math.sin(a)) for a in (math.pi * j / 4 for j in range(5))]
            at = len(s.verts)  # no underside: it lies on the roof, and there are thousands of these
            s.verts += [q(x, -eave - 0.05, z) for x, z in ring] + [q(x, -eave + 0.32, z - 0.012) for x, z in ring]
            s.faces += [tuple(at + j for j in (4, 3, 2, 1, 0)), tuple(at + 5 + j for j in range(5))] + [(at + j, at + j + 1, at + 6 + j, at + 5 + j) for j in range(4)]
            s.mats += ["roof"] * 6
        if tails:
            m = max(2, round(length / rafters))
            for i in range(m + 1):
                x = 0.12 + (length - 0.24) * i / m
                s.solid([q(x - 0.05, -eave + 0.06, -0.06), q(x + 0.05, -eave + 0.06, -0.06), q(x + 0.05, 0.25, -0.06), q(x - 0.05, 0.25, -0.06)],
                        [q(x - 0.05, -eave + 0.06, 0.065), q(x + 0.05, -eave + 0.06, 0.065), q(x + 0.05, 0.25, 0.065), q(x - 0.05, 0.25, 0.065)], WOOD)
    slope(half, 0.0, 1)
    if kind == "gable":
        slope(half, span, -1)
        z = rise + 0.06 + thickness
        n = max(1, round((x1 - x0) / 0.42))
        for i in range(n):  # ridge tiles, each lapping the next
            a = x0 + (x1 - x0) * i / n
            s.rod((a, span / 2, z), (a + (x1 - x0) / n + 0.04, span / 2, z + 0.02), 0.125 if tiles else 0.07, "roof", flat=True, sides=6)
        if gables:
            for a in (0.0, length - 0.3):
                ring = [(0.012, -0.04), (span - 0.012, -0.04), (span - 0.012, 0.03 + 0.012 * k), (span / 2, rise + 0.03), (0.012, 0.03 + 0.012 * k)]
                s.solid([(a + 0.012, y, z) for y, z in ring], [(a + 0.288, y, z) for y, z in ring], gable_color)


@_g("wall")
def arcade(s, piers, spring, crown, top, size=0.56, base=(0.2, 0.15), cap=0.24, broken=None, roof=0.0, roof_rise=0.25, cornice=True, ring=0.0, drains=2,
           ring_color=BRICK, stubs=None, z0=0.0, stone=STONE):
    """A row of brick piers and low round arches along x, facing -y: piers at `piers` (centers), with stepped bases and capitals.

    `broken` gives the ruined top line [[x, z], ...] in place of the cornice; `stubs` {"pier number": height} are piers
    whose arches have fallen (no arch on either side). `roof` is the depth of the flat brick-and-lime roof behind it
    (0 = none), `ring` the depth of the exposed brick arch ring, `drains` a tile spout every so many bays.
    """
    h = size / 2
    stubs = {int(k): v for k, v in (stubs or {}).items()}
    for i, x in enumerate(piers):
        zt = stubs.get(i, spring)
        s.box(x - h - 0.2, -0.2, z0, x + h + 0.2, size + 0.2, z0 + base[0], stone)
        s.box(x - h - 0.1, -0.1, z0 + base[0] - 0.01, x + h + 0.1, size + 0.1, z0 + base[0] + base[1], stone)
        if i in stubs:
            s.solid([(x - h, 0, z0), (x + h, 0, z0), (x + h, size, z0), (x - h, size, z0)], [(x - h, 0.02, zt), (x + h - 0.05, 0, zt - 0.18), (x + h, size, zt - 0.1), (x - h + 0.04, size, zt + 0.08)], "wall")
            continue
        s.box(x - h, 0, z0, x + h, size, spring + 0.02, "wall")
        s.box(x - h - 0.07, -0.07, spring - cap, x + h + 0.07, size + 0.07, spring - cap * 0.55, stone)
        s.box(x - h - 0.14, -0.14, spring - cap * 0.55 - 0.004, x + h + 0.14, size + 0.14, spring, stone)
    runs, run = [], []
    for i in range(len(piers)):
        if i in stubs:
            if len(run) > 1:
                runs.append(run)
            run = []
        else:
            run.append(i)
    runs += [run] if len(run) > 1 else []
    for run in runs:
        a, b = piers[run[0]] - h, piers[run[-1]] + h
        low = [(a, spring + 0.01)]
        for i, j in zip(run, run[1:]):
            l, r = piers[i] + h, piers[j] - h
            c, w = (l + r) / 2, (r - l) / 2
            pts = [(c - w * math.cos(math.pi * k / 16), spring + 0.01 + (crown - spring - 0.01) * math.sin(math.pi * k / 16)) for k in range(17)]
            low += pts
            if ring:
                for (x0, za), (x1, zb), t0, t1 in ((*q, math.pi * k / 16, math.pi * (k + 1) / 16) for k, q in enumerate(zip(pts, pts[1:]))):
                    out = lambda t: (c - (w + ring) * math.cos(t), spring + 0.01 + (crown + ring - spring) * math.sin(t))
                    lo = min(piers[i], piers[j])
                    if out(t0)[0] > lo + 0.01 and out(t1)[0] < max(piers[i], piers[j]) - 0.01:
                        for y0, y1 in ((-P, 0.05), (size - 0.05, size + P)):
                            s.prism([(x0, za), (x1, zb), out(t1), out(t0)], y0, y1, ring_color)
        low += [(b, spring + 0.01)]
        if broken:
            line = [tuple(p) for p in broken if a - 1e-6 <= p[0] <= b + 1e-6]
            _slab(s, [low + line[::-1]], [low + line[::-1]], 0, size, "wall")
            continue
        _slab(s, [low + [(b, top - 0.12), (a, top - 0.12)]], [low + [(b, top - 0.12), (a, top - 0.12)]], 0, size, "wall")
        if cornice:  # a course of bricks set cornerwise under two flat courses
            s.box(a - 0.1, -0.1, top - 0.06, b + 0.1, size, top, BRICK)
            s.box(a, 0, top - 0.125, b, size - 0.01, top - 0.05, "wall")
            n = max(1, int((b - a) / 0.25))
            for i in range(n):
                x = a + (b - a) * (i + 0.5) / n
                s.solid([(x - 0.11, 0.02, top - 0.12), (x, -0.09, top - 0.12), (x + 0.11, 0.02, top - 0.12)], [(x - 0.11, 0.02, top - 0.055), (x, -0.09, top - 0.055), (x + 0.11, 0.02, top - 0.055)], BRICK)
        if drains:
            for i in run[1::drains]:
                x = piers[i]
                s.rod((x, 0.1, top - 0.36), (x, -0.4, top - 0.42), 0.07, TILE, sides=8)
    if roof:
        a, b = piers[0] - h + 0.013, piers[-1] + h - 0.013
        s.solid([(a, size - 0.02, top - 0.34), (b, size - 0.02, top - 0.34), (b, size + roof, top - 0.34 + roof_rise), (a, size + roof, top - 0.34 + roof_rise)],
                [(a, size - 0.02, top - 0.2), (b, size - 0.02, top - 0.2), (b, size + roof, top - 0.2 + roof_rise), (a, size + roof, top - 0.2 + roof_rise)], "#a89a86")
        n = max(2, round((b - a) / 0.8))
        for i in range(n + 1):
            x = a + 0.14 + (b - a - 0.28) * i / n
            s.solid([(x - 0.06, size - 0.1, top - 0.5), (x + 0.06, size - 0.1, top - 0.5), (x + 0.06, size + roof - 0.02, top - 0.5 + roof_rise), (x - 0.06, size + roof - 0.02, top - 0.5 + roof_rise)],
                    [(x - 0.06, size - 0.1, top - 0.335), (x + 0.06, size - 0.1, top - 0.335), (x + 0.06, size + roof - 0.02, top - 0.335 + roof_rise), (x - 0.06, size + roof - 0.02, top - 0.335 + roof_rise)], WOOD)


# ---- small parts of the wings ----------------------------------------------------------------------------------

@_g("wall")
def buttresses(s, items, slope=0.75):
    """Adobe buttresses against a south-facing wall: [x0, x1, how far out, height], with a sloping top."""
    for x0, x1, out, h in items:
        s.solid([(x0, -out, 0), (x1, -out, 0), (x1, 0.05, 0), (x0, 0.05, 0)], [(x0, -out, h * slope), (x1, -out, h * slope), (x1, 0.05, h), (x0, 0.05, h)], "wall")
        k = h * (1 - slope) / (out + 0.05)
        z = lambda y: h + (y - 0.05) * k
        ring = [(x0 - 0.03, -out - 0.04), (x1 + 0.03, -out - 0.04), (x1 + 0.03, -0.01), (x0 - 0.03, -0.01)]
        s.solid([(x, y, z(y) - 0.05) for x, y in ring], [(x, y, z(y) + 0.05) for x, y in ring], TILE)


def _lattice(s, x0, y0, x1, y1, z0, z1, cols, tone=TILE):
    """Crossed thin bricks between two corners of an upright rectangle."""
    n = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / n, (y1 - y0) / n
    w = n / cols
    for i in range(cols):
        for a, b in ((z0, z1), (z1, z0)):
            p, q = (x0 + ux * w * i, y0 + uy * w * i, a), (x0 + ux * w * (i + 1), y0 + uy * w * (i + 1), b)
            s.rod(p, q, 0.028, tone, sides=4)


@_g("wall")
def lattice_chimney(s, size, height, tiers=1, cols=2, cap="pyramid"):
    """A chimney with open sides of crossed bricks under a brick cap; `position` is the center of its base."""
    a, b = size[0] / 2, size[1] / 2
    low = height * 0.3
    s.box(-a, -b, 0, a, b, low, "wall")
    s.box(-a - 0.08, -b - 0.08, low, a + 0.08, b + 0.08, low + 0.07, BRICK)
    z, top = low + 0.06, height * 0.72
    h = (top - z) / tiers
    c = min(0.2, a * 0.35)
    for t in range(tiers):
        z0, z1 = z + h * t, z + h * (t + 1)
        for x in (-a, a - c):
            for y in (-b, b - c):
                s.box(x, y, z0, x + c, y + c, z1, BRICK)
        _lattice(s, -a + c, -b + 0.05, a - c, -b + 0.05, z0, z1, cols)
        _lattice(s, -a + c, b - 0.05, a - c, b - 0.05, z0, z1, cols)
        n = max(1, round(cols * (b - c) / (a - c)))
        _lattice(s, -a + 0.05, -b + c, -a + 0.05, b - c, z0, z1, n)
        _lattice(s, a - 0.05, -b + c, a - 0.05, b - c, z0, z1, n)
        s.box(-a - 0.07, -b - 0.07, z1 - 0.035, a + 0.07, b + 0.07, z1 + 0.03, BRICK)
    if cap == "pyramid":
        s.solid([(-a, -b, top + 0.02), (a, -b, top + 0.02), (a, b, top + 0.02), (-a, b, top + 0.02)],
                [(-a * 0.62, -0.06, height), (a * 0.62, -0.06, height), (a * 0.62, 0.06, height), (-a * 0.62, 0.06, height)], "wall")
    else:
        rows = [(1.04, 0.0), (0.98, 0.35), (0.8, 0.7), (0.5, 0.92), (0.15, 1.0)]
        for (k0, t0), (k1, t1) in zip(rows, rows[1:]):
            q = lambda k, t: [(x * k, y * k, top + 0.02 + (height - top) * t) for x, y in ((-a, -b), (a, -b), (a, b), (-a, b))]
            s.solid(q(k0, t0), q(k1, t1), "wall")


@_g("wall")
def kitchen_flue(s, width=5.43, y0=0.91, y1=5.44, z0=2.87, z1=5.08, top=6.3, mouth=(1.35, 0.94)):
    """The mission kitchen's great brick hood: four sloping sides over the whole room that close to a flue, and the
    lattice chimney on the ridge. x runs from the room's west wall."""
    cx, cy = width / 2, (y0 + y1) / 2
    a, b = mouth[0] / 2, mouth[1] / 2
    low = [(-0.1, y0 - 0.1), (width + 0.1, y0 - 0.1), (width + 0.1, y1 + 0.1), (-0.1, y1 + 0.1)]
    up = [(cx - a, cy - b), (cx + a, cy - b), (cx + a, cy + b), (cx - a, cy + b)]
    t = 0.22
    for i in range(4):
        j = (i + 1) % 4
        out = [(cx + (p[0] - cx) * (1 + t / a), cy + (p[1] - cy) * (1 + t / b)) for p in (up[i], up[j])]
        s.solid([(*low[i], z0), (*low[j], z0), (*up[j], z1), (*up[i], z1)], [(*low[i], z0 + 0.35), (*low[j], z0 + 0.35), (*out[1], z1 + 0.1), (*out[0], z1 + 0.1)], "+#d9cdb8")
    for x0, x1, ya, yb in ((-a - t, -a, -b - t, b + t), (a, a + t, -b - t, b + t), (-a + 0.002, a - 0.002, -b - t, -b), (-a + 0.002, a - 0.002, b, b + t)):
        s.box(cx + x0, cy + ya, z1 - 0.02, cx + x1, cy + yb, top, "wall")
    start = len(s.verts)
    lattice_chimney(s, [1.98, 1.12], 1.75, tiers=2, cols=5)
    _move(s, start, cx, cy, 0, top - 0.42)


# ---- the Great Stone Church ------------------------------------------------------------------------------------
# Drawn in the building's own coordinates: +Y runs along the nave from the tower (y 0) to the sanctuary (y 56).

def _run(s, a, b, t, top, openings=(), z0=0.0, mat="wall", inner=None, rough=0.0):
    """A wall whose outer face runs from a to b with the building on its left; `top` as in _wall."""
    start = len(s.verts)
    n = math.dist(a, b)
    _wall(s, n, _ragged(top, n, rough, a[0] + b[1]) if rough else top, t, openings, mat=mat, inner=inner, z0=z0)
    _move(s, start, a[0], a[1], math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))


@_g("wall")
def stone_walls(s, runs, lining=None, rough=0.0):
    """Thick stone walls. Each run: {"a": [x, y], "b": [x, y], "t": thickness, "top": height or drawn line [[u, z], ...],
    "openings": [...], "z0": bottom}. The outer face runs from a to b with the inside on its left; u is measured from a."""
    for r in runs:
        _run(s, r["a"], r["b"], r["t"], r["top"], r.get("openings", ()), r.get("z0", 0.0), inner=(r.get("lining", lining) and f'+{r.get("lining", lining)}'), rough=r.get("rough", rough))


@_g("wall")
def sail_vault(s, ring, center, spring, radius=None, thickness=0.45, ribs=(), rib=(0.45, 0.16), rib_color=None, lantern=None, flat=1.0, trim_z=None, crust=None, steps=10):
    """A shallow masonry dome over a room of any plan: part of a ball that passes through the room's farthest corners.

    `ring` is the room's outline [[x, y], ...], `spring` the height of the corners, `flat` squashes the ball (1 = round).
    `ribs` are plan points from which raised bands climb to the crown. `lantern` [radius, height] opens the crown under a
    small lantern. `trim_z` cuts the shell off above that height, for a broken dome.
    """
    cx, cy = center
    R = radius or max(math.dist(p, center) for p in ring)
    pts = []
    for p, q in zip(ring, ring[1:] + ring[:1]):
        n = max(1, round(math.dist(p, q) / 0.75))
        pts += [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n)]
    pts.append(pts[0])
    z = lambda x, y, r=R: spring + flat * math.sqrt(max(0.0, r * r - (x - cx) ** 2 - (y - cy) ** 2))
    t0 = (lantern[0] / min(math.dist(p, center) for p in pts)) if lantern else 0.0
    rows, back = [], []
    for i in range(steps + 1):
        t = t0 + (1 - t0) * i / steps if (t0 or i) else 0.012
        rows.append([(cx + (x - cx) * t, cy + (y - cy) * t) for x, y in pts])
    front = [[(x, y, z(x, y)) for x, y in r] for r in rows]
    back = [[(x, y, max(z(x, y, R + thickness), z(x, y) + thickness)) for x, y in r] for r in rows]
    if trim_z:
        front = [[(x, y, min(h, trim_z)) for x, y, h in r] for r in front]
    s.sheet(front, back, "wall" if not crust else crust)
    for px, py in ribs:
        n = math.dist((px, py), center)
        ux, uy = (px - cx) / n, (py - cy) / n
        a = [(cx + ux * n * k / 14, cy + uy * n * k / 14) for k in range(1, 15)]
        w, d = rib[0] / 2, rib[1]
        lo = [[(x - uy * e, y + ux * e, z(x, y) - d) for x, y in a] for e in (-w, w)]
        up = [[(x - uy * e, y + ux * e, z(x, y) + 0.05) for x, y in a] for e in (-w, w)]
        s.sheet(lo, up, rib_color or "wall")
    if lantern:
        r, h = lantern
        zt = z(cx + r, cy) - 0.1
        for k in range(8):
            a = 2 * math.pi * (k + 0.5) / 8
            s.box(cx + r * math.cos(a) - 0.14, cy + r * math.sin(a) - 0.14, zt, cx + r * math.cos(a) + 0.14, cy + r * math.sin(a) + 0.14, zt + h * 0.62, "wall")
        s.lathe(cx, cy, [(r + 0.3, zt + h * 0.6), (r + 0.34, zt + h * 0.68), (r * 0.95, zt + h * 0.8), (r * 0.55, zt + h * 0.93), (0.05, zt + h)], "wall", sides=16)


def _band(s, p, q, spring, crown, w, d, mat, n=20):
    """An arch from plan point p to plan point q, `w` wide across and `d` deep, its underside from `spring` up to `crown`."""
    cx, cy, half = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, math.dist(p, q) / 2
    ux, uy = (q[0] - p[0]) / (2 * half), (q[1] - p[1]) / (2 * half)
    low = [[], []]
    up = [[], []]
    for i in range(n + 1):
        t = math.pi * i / n
        for k, e in enumerate((-w / 2, w / 2)):
            low[k].append((cx - ux * half * math.cos(t) - uy * e, cy - uy * half * math.cos(t) + ux * e, spring + (crown - spring) * math.sin(t)))
            up[k].append((cx - ux * (half + d) * math.cos(t) - uy * e, cy - uy * (half + d) * math.cos(t) + ux * e, spring + (crown + d - spring) * math.sin(t)))
    s.sheet(low, up, mat)


@_g("wall")
def stone_arches(s, items, color=None):
    """Arches between two plan points: {"p": [x, y], "q": [x, y], "spring", "crown", "w": width across, "d": depth}."""
    for it in items:
        _band(s, it["p"], it["q"], it["spring"], it["crown"], it.get("w", 1.2), it.get("d", 0.5), color or "wall")


@_g("wall")
def stone_pilasters(s, items, spring, pedestal=1.46, color=None, flutes=3):
    """Stepped, fluted pilasters on pedestals, with molded bases, a capital and a cornice block over it.

    Each item: {"at": [x, y] on the wall face, "deg": the way it faces (0 = east, 90 = north), "w": width, "out": how far
    it stands out, "top": a lower height for a broken one, "steps": side steps}. Sizes from HABS sheet 9.
    """
    m = color or "wall"
    for it in items:
        start = len(s.verts)
        w, out, top = it.get("w", 1.7) / 2, it.get("out", 0.9), it.get("top", spring)
        n = it.get("steps", 3)
        broken = top < spring - 0.05
        cap = 0.0 if broken else 0.75
        for k in range(n):  # wide and shallow behind, narrow and deep in front
            hw, d = w - 0.24 * k, out * (0.4 + 0.6 * k / max(1, n - 1))
            e = 0.012 * (n - k)
            pz = min(pedestal, top)
            s.box(-0.02, -hw - 0.12, 0, d + 0.12, hw + 0.12, pz - e, m)
            if top > pedestal + 0.6:
                s.box(-0.02, -hw - 0.17, pz - 0.14 - e, d + 0.17, hw + 0.17, pz + 0.02 - e, m)
                for z0, z1, g in ((pz, pz + 0.18, 0.11), (pz + 0.17, pz + 0.34, 0.07), (pz + 0.33, pz + 0.44, 0.12), (pz + 0.43, pz + 0.6, 0.04)):
                    s.box(-0.02, -hw - g, z0 - e, d + g, hw + g, z1 - e, m)
                s.box(-0.02, -hw, pz + 0.55, d, hw, top - cap - (0.15 * k if broken else 0), m)
                if k == n - 1 and flutes:
                    q = 2 * hw / (2 * flutes + 1)
                    for f in range(flutes + 1):
                        y0 = -hw + 2 * q * f
                        s.box(d - 0.02, y0 + 0.004, pz + 0.72, d + 0.045, y0 + q - 0.004, top - cap - (0.6 if broken else 0.12), m)
            if not broken:
                for z0, z1, g in ((0.74, 0.62, 0.07), (0.63, 0.5, 0.02), (0.51, 0.36, 0.1), (0.37, 0.24, 0.17), (0.25, 0.0, 0.26)):
                    s.box(-0.02, -hw - g, top - z0 - e, d + g, hw + g, top - z1 - e, m)
        _move(s, start, it["at"][0], it["at"][1], it.get("deg", 0))


@_g("wall")
def nave_panels(s, side, x, bays, floor, spring, half, depth=(0.29, 0.29, 0.29), rise=None, top=None, cuts=None, color=None):
    """The deep blind arches along the nave: between two pilasters the wall steps back three times under round arches.

    `x` is the plane of the wall's inner face, `bays` the y of each bay's center and its half length [[y, half], ...],
    `half` the inmost arch's half width, `depth` how deep each step goes, `side` is E or W. `cuts` keeps only part of a
    broken bay: [from u, to u] per bay, u from its center (null = whole).
    """
    sign = 1 if side == "E" else -1
    m = color or "wall"
    for i, (yc, hb) in enumerate(bays):
        lo, hi = (cuts or [None] * 9)[i] or (-hb + 0.012, hb - 0.012)
        x0 = 0.0
        for k, d in enumerate(depth):
            start = len(s.verts)
            wide = 0.25 * (len(depth) - 1 - k)
            h, crown = half + wide, spring + (rise or half) + wide
            arch = lambda u: spring + (crown - spring) * math.sqrt(max(0.0, 1 - (u / h) ** 2))
            us = [u for u in (-h * math.cos(math.pi * j / 24) for j in range(25)) if lo < u < hi]
            low = []
            if lo < -h:
                low += [(lo, floor), (-h, floor)]
            else:
                us = [lo] + us
            low += [(u, arch(u)) for u in us]
            if hi > h:
                low += [(h, floor), (hi, floor)]
            else:
                low += [(hi, arch(hi))]
            ring = low + [(hi, top), (lo, top)]
            _slab(s, [ring], [ring], x0, x0 + d + (0.004 if k < len(depth) - 1 else 0.03), m)
            s.verts[start:] = [(x + sign * b, yc + a, z) for a, b, z in s.verts[start:]]
            x0 += d


@_g("wall")
def inner_cornice(s, runs, top, color=None):
    """The stone cornice along the inside of the walls at the height of the capitals. Each run [[x0, y0], [x1, y1]] has the room on its left."""
    for (a, b) in runs:
        start, n = len(s.verts), math.dist(a, b)
        for z0, z1, g in ((0.78, 0.62, 0.07), (0.63, 0.38, 0.025), (0.39, 0.24, 0.15), (0.25, 0.01, 0.23)):
            s.box(0, -0.03, top - z0, n, g, top - z1, color or "wall")
        _move(s, start, a[0], a[1], math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))


@_g("wall")
def carved_doorway(s, width=1.47, head=2.93, band=0.47, cornice=3.78, color=None):
    """The carved stone doorway of the sanctuary: a round arch on pilasters with sunk rounded panels, impost blocks, a small
    boss at the crown and a cornice above. Drawn on a wall whose face is y = 0 and looks to -y; x = 0 is the door's middle. HABS 1A-16 and 1A-20."""
    m, h, c = color or "wall", width / 2, head - width / 2
    arc = lambda r, n=20: [(-r * math.cos(math.pi * k / n), c + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    for r0, r1, d in ((h - 0.006, h + band, 0.09), (h + band - 0.07, h + band + 0.05, 0.13), (h - 0.012, h + 0.05, 0.12)):
        for (p, p2), (q, q2) in zip(zip(arc(r0), arc(r0)[1:]), zip(arc(r1), arc(r1)[1:])):
            s.prism([p, q, q2, p2], -d, 0.03, m)
    for sg in (-1, 1):
        x0, x1 = sorted((sg * (h - 0.006), sg * (h + band)))
        s.box(x0, -0.088, 0.02, x1, 0.03, c - 0.012, m)
        s.box(x0 - 0.05, -0.17, c - 0.2, x1 + 0.05, 0.03, c - 0.03, m)
        s.box(x0 - 0.02, -0.14, c - 0.27, x1 + 0.02, 0.03, c - 0.19, m)
        mid = sg * (h + band / 2)
        pill = [(mid - 0.1, 0.42)] + [(mid - 0.1 * math.cos(math.pi * k / 8), c - 0.45 + 0.1 * math.sin(math.pi * k / 8)) for k in range(9)] + [(mid + 0.1 * math.cos(math.pi * k / 8), 0.42 - 0.1 * math.sin(math.pi * k / 8)) for k in range(8)]
        s.prism(pill, -0.125, -0.02, m)
        a0, a1 = (0.2, 1.18) if sg > 0 else (math.pi - 1.18, math.pi - 0.2)  # the long rounded panel on each half of the arch
        r0, r1, n = h + band / 2 - 0.09, h + band / 2 + 0.09, 10
        pt = lambda r, k: (r * math.cos(a0 + (a1 - a0) * k / n), c + r * math.sin(a0 + (a1 - a0) * k / n))
        for k in range(n):
            s.prism([pt(r0, k), pt(r1, k), pt(r1, k + 1), pt(r0, k + 1)], -0.126, -0.02, m)
        for near, far, out, z0, z1 in ((0.08, 0.95, 0.06, 0.02, 1.12), (0.06, 0.97, 0.1, 1.1, 1.2)):  # the smooth stone dado and its rail
            x0, x1 = sorted((sg * (h + band + near), sg * (h + band + far)))
            s.box(x0, -out, z0, x1, 0.03, z1, m)
    s.lathe(0, -0.09, [(0.02, 0.0), (0.09, 0.03), (0.1, 0.12), (0.05, 0.2), (0.01, 0.22)], m, sides=12, z=head + 0.12)
    for dz, g, o in ((0.0, 0.0, 0.08), (0.1, 0.06, 0.13), (0.2, 0.12, 0.2)):
        s.box(-1.3 - g, -o, cornice + dz, 1.3 + g, 0.03, cornice + dz + 0.112, m)


@_g("wall")
def roof_terrace(s, ring, holes, z, thickness=0.25, cornice=0.35):
    """The flat lime-and-brick roof around the domes: an outline with round holes [x, y, radius] where domes come through."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    rings = [[tuple(p) for p in ring]] + [[(x + r * math.cos(2 * math.pi * i / 32), y + r * math.sin(2 * math.pi * i / 32)) for i in range(32)] for x, y, r in holes]
    tri = tessellate_polygon([[Vector((x, y, 0)) for x, y in r] for r in rings])
    flat = [p for r in rings for p in r]
    a, n = len(s.verts), len(flat)
    s.verts += [(x, y, z) for x, y in flat] + [(x, y, z + thickness) for x, y in flat]
    s.faces += [tuple(a + i for i in t) for t in tri] + [tuple(a + n + i for i in t) for t in tri]
    s.mats += ["#b7a78c"] * (2 * len(tri))
    first = 0
    for r in rings:
        for i in range(len(r)):
            j = (i + 1) % len(r)
            s.faces.append((a + first + i, a + first + j, a + n + first + j, a + n + first + i))
            s.mats.append("wall")
        first += len(r)
    if cornice:
        path = [(x, y, z + thickness - 0.42) for x, y in ring]
        prof = [(-0.1, 0.0), (0.08, 0.0), (0.12, 0.12), (cornice * 0.7, 0.24), (cornice, 0.3), (cornice, 0.46), (-0.1, 0.46)]
        s.sweep(prof, path, "wall", closed=True)


@_g("wall")
def church_tower(s, size, tiers, top, door=None, t=1.3, cap=None, windows=None):
    """The bell tower over the front door: a square base and stages that step in, a small dome and a weathercock.

    `tiers` are [width, height of the stage's top]; belfry stages have an arched opening in each side. `position` is the
    base's south-west corner.
    """
    c, z = size / 2, 0.0
    for i, (w, zt) in enumerate(tiers):
        a, th = c - w / 2, t if i == 0 else min(t, 0.95)
        bell = i > 0
        ops = [dict(at=w / 2, w=min(2.0, w * 0.32), sill=z + (zt - z) * 0.2, head=z + (zt - z) * 0.8, top="round")] if bell else []
        for side in "SNWE":
            start = len(s.verts)
            o = list(ops)
            if i == 0 and side == "S" and door:
                o = [door, dict(at=w / 2, w=1.3, sill=zt * 0.62, head=zt * 0.8, top="round")]
            if i == 0 and side == "N":
                o = [dict(at=w / 2, w=3.4, sill=0, head=6.2, top="round")]
            if side in "SN":
                _wall(s, w, zt, th, o, z0=z)
            else:
                _wall(s, w - th + 0.004, zt, th, o, x0=th - 0.004, z0=z)
            _side(s, start, side, w, w)
            s.verts[start:] = [(x + a, y + a, h) for x, y, h in s.verts[start:]]
        ring = [(a, a), (a + w, a), (a + w, a + w), (a, a + w)]
        s.sweep([(-0.1, 0.0), (0.06, 0.0), (0.1, 0.15), (0.3, 0.3), (0.38, 0.36), (0.38, 0.55), (-0.1, 0.55)], [(x, y, zt - 0.45) for x, y in ring], "wall", closed=True)
        s.box(a + 0.1, a + 0.1, zt - 0.2, a + w - 0.1, a + w - 0.1, zt + 0.06, "wall")
        if bell:
            for px in (a - 0.1, a + w - 0.5):
                for py in (a - 0.1, a + w - 0.5):
                    s.box(px, py, z + 0.12, px + 0.6, py + 0.6, zt - 0.46, "wall")
        z = zt + 0.05
    w = tiers[-1][1] and tiers[-1][0]
    r = w / 2 - 0.25
    h = (top - z) * 0.55
    s.lathe(c, c, [(r, 0), (r, 0.35)] + [(r * math.cos(math.pi / 2 * k / 8) + 0.02, 0.35 + h * 0.75 * math.sin(math.pi / 2 * k / 8)) for k in range(9)], "wall", sides=24, z=z)
    s.lathe(c, c, [(0.42, h * 0.75 + 0.2), (0.42, h * 0.92 + 0.3), (0.55, h * 0.94 + 0.3), (0.2, h + 0.5), (0.03, h + 0.9)], "wall", sides=12, z=z)
    s.rod((c, c, z + h + 0.8), (c, c, top - 0.6), 0.035, IRON)
    zc = top - 0.62  # the gilded cock
    s.prism([(c - 0.5, zc + 0.25), (c - 0.42, zc + 0.6), (c - 0.2, zc + 0.3), (c + 0.12, zc + 0.3), (c + 0.24, zc + 0.6), (c + 0.4, zc + 0.52), (c + 0.32, zc + 0.3), (c + 0.18, zc + 0.05), (c - 0.12, zc)], c - 0.03, c + 0.03, "#c9a24a")


@_g("wall")
def bell_wall(s, length, thickness, top, bells, original=2.56, lower=None):
    """The campanario: a thick wall with an arched opening for each bell, and a sloped top. x runs from the padres' house.

    `bells`: {"at", "w", "sill", "head", "bell": diameter}. Below `original` the wall is the older garden wall of field stone."""
    _wall(s, length, top - 0.32, thickness, [dict(at=b["at"], w=b["w"], sill=b["sill"], head=b["head"], top="round") for b in bells])
    s.solid([(0, -0.05, top - 0.33), (length, -0.05, top - 0.33), (length, thickness + 0.05, top - 0.33), (0, thickness + 0.05, top - 0.33)],
            [(0, thickness * 0.35, top), (length, thickness * 0.35, top), (length, thickness * 0.65, top), (0, thickness * 0.65, top)], "wall")
    for b in bells:
        d, x, y = b["bell"] / 2, b["at"], thickness * 0.42
        beam = b["head"] - b["w"] * 0.42
        s.box(x - b["w"] / 2 - 0.1, y - 0.1, beam, x + b["w"] / 2 + 0.1, y + 0.1, beam + 0.2, DARKWOOD)
        s.lathe(x, y, [(d, 0), (d * 0.97, d * 0.12), (d * 0.78, d * 0.45), (d * 0.62, d * 1.0), (d * 0.55, d * 1.45), (d * 0.4, d * 1.62), (0.03, d * 1.7)], "#5f6a4e", sides=20, z=beam - 0.16 - d * 1.7)
        s.rod((x, y, beam + 0.02), (x, y, beam - 0.2), 0.05, IRON)
        s.lathe(x, y, [(0.02, 0), (0.05, 0.05), (0.02, 0.12)], IRON, sides=8, z=beam - 0.24 - d * 1.7)
        for z0 in (b["sill"],):
            s.box(x - b["w"] / 2 - 0.06, -0.07, z0 - 0.13, x + b["w"] / 2 + 0.06, 0.08, z0 - 0.007, "wall")


@_g("wall")
def espadana(s, length, thickness, shoulder, radius, center, z0=0.0, cross=True):
    """The false front on the south end of the padres' house: a straight shoulder, a half-round top with a brick coping, and a cross."""
    pts = [(0, z0), (0, shoulder)] + [(center - radius * math.cos(math.pi * k / 20), shoulder + radius * math.sin(math.pi * k / 20)) for k in range(21)] + [(length, shoulder), (length, z0)]
    s.prism(pts, 0, thickness, "wall")
    path = [(0 - 0.02, 0, shoulder)] + [(x, 0, z) for x, z in pts[2:23]] + [(length + 0.02, 0, shoulder)]
    for (x0, _, a), (x1, _, b) in zip(path, path[1:]):
        n = math.hypot(x1 - x0, b - a)
        if n > 1e-6:
            ox, oz = -(b - a) / n, (x1 - x0) / n
            s.prism([(x0 - ox * 0.03, a - oz * 0.03), (x1 - ox * 0.03, b - oz * 0.03), (x1 + ox * 0.1, b + oz * 0.1), (x0 + ox * 0.1, a + oz * 0.1)], -0.08, thickness + 0.08, BRICK)
    if cross:
        z = shoulder + radius + 0.08
        s.box(center - 0.045, thickness / 2 - 0.045, z, center + 0.045, thickness / 2 + 0.045, z + 1.05, DARKWOOD)
        s.box(center - 0.32, thickness / 2 - 0.04, z + 0.66, center + 0.32, thickness / 2 + 0.04, z + 0.75, DARKWOOD)


# ---- the rest of the grounds -----------------------------------------------------------------------------------

@_g("wall")
def ruin_cross(s, items, vats=()):
    """Low broken cross walls [x, thickness, y0, length, height] and round brick vats [x, y, radius] of a ruined range."""
    for i, (x, t, y0, n, h) in enumerate(items):
        k = 5
        top = [(y0 + n * j / k, h * (0.72 + 0.28 * abs(math.sin(i * 2.3 + j * 1.9)))) for j in range(k + 1)]
        ring = [(y0, -0.02)] + top + [(y0 + n, -0.02)]
        s.solid([(x, y, z) for y, z in ring], [(x + t, y, z) for y, z in ring], "wall")
    for x, y, r in vats:
        s.lathe(x, y, [(r + 0.35, 0), (r + 0.33, 0.62), (r + 0.05, 0.66), (r, 0.6), (r * 0.8, 0.12), (0.02, 0.08)], BRICK, sides=20)


@_g("roof")
def post_porch(s, length, depth, height, rise, posts, thickness=0.12):
    """A lean-to tile roof on wooden posts along a wall, high on the north side; `height` is the underside at the posts."""
    k = rise / depth
    z = lambda y: height + k * y
    s.solid([(-0.2, -0.4, z(-0.4)), (length + 0.2, -0.4, z(-0.4)), (length + 0.2, depth, z(depth)), (-0.2, depth, z(depth))],
            [(-0.2, -0.4, z(-0.4) + thickness), (length + 0.2, -0.4, z(-0.4) + thickness), (length + 0.2, depth, z(depth) + thickness), (-0.2, depth, z(depth) + thickness)], "roof")
    s.box(0, 0.02, height - 0.2, length, 0.2, height - 0.008, WOOD)
    for i in range(posts):
        x = 0.1 + (length - 0.4) * i / (posts - 1)
        s.box(x, 0.012, 0, x + 0.2, 0.208, height - 0.19, WOOD)
        s.box(x - 0.25, 0.03, height - 0.36, x + 0.45, 0.19, height - 0.195, WOOD)
    n = round(length / 0.9)
    for i in range(n + 1):
        x = 0.05 + (length - 0.2) * i / n
        s.solid([(x, -0.3, z(-0.3) - 0.11), (x + 0.09, -0.3, z(-0.3) - 0.11), (x + 0.09, depth - 0.03, z(depth) - 0.11), (x, depth - 0.03, z(depth) - 0.11)],
                [(x, -0.3, z(-0.3) + 0.01), (x + 0.09, -0.3, z(-0.3) + 0.01), (x + 0.09, depth - 0.03, z(depth) + 0.01), (x, depth - 0.03, z(depth) + 0.01)], WOOD)


@_g("wall")
def belfry(s, size=2.2, height=3.6, bell=0.5):
    """A square plastered belfry that tapers, open on four sides, with a pyramid of tiles and a cross. `position` is its center."""
    a, b = size / 2 + 0.35, size / 2
    s.solid([(-a, -a, 0), (a, -a, 0), (a, a, 0), (-a, a, 0)], [(-b, -b, height * 0.55), (b, -b, height * 0.55), (b, b, height * 0.55), (-b, b, height * 0.55)], "wall")
    z0, z1, c = height * 0.55, height, b * 0.62
    s.box(-b - 0.1, -b - 0.1, z0 - 0.03, b + 0.1, b + 0.1, z0 + 0.1, "wall")
    w = 0.32
    for x in (-c - 0.2, c + 0.2 - w):
        for y in (-c - 0.2, c + 0.2 - w):
            s.box(x, y, z0 + 0.08, x + w, y + w, z1, "wall")
    s.box(-c - 0.3, -c - 0.3, z1 - 0.02, c + 0.3, c + 0.3, z1 + 0.16, "wall")
    e = c + 0.45
    s.solid([(-e, -e, z1 + 0.15), (e, -e, z1 + 0.15), (e, e, z1 + 0.15), (-e, e, z1 + 0.15)], [(-0.05, -0.05, z1 + 0.95), (0.05, -0.05, z1 + 0.95), (0.05, 0.05, z1 + 0.95), (-0.05, 0.05, z1 + 0.95)], TILE)
    s.box(-0.03, -0.03, z1 + 0.9, 0.03, 0.03, z1 + 1.75, IRON)
    s.box(-0.24, -0.025, z1 + 1.36, 0.24, 0.025, z1 + 1.42, IRON)
    d = bell / 2
    s.lathe(0, 0, [(d, 0), (d * 0.95, d * 0.12), (d * 0.75, d * 0.5), (d * 0.6, d * 1.1), (d * 0.4, d * 1.55), (0.03, d * 1.65)], "#5f6a4e", sides=16, z=z1 - 0.12 - d * 1.65)


@_g("wall")
def barracks_front(s, width=7.5, veranda=2.62, eave=4.07, ridge=5.97, thickness=0.75, opening=1.81, head=2.97, spring=2.2):
    """The south end as rebuilt about 1917: a bare adobe gable with a door set under a brick arch on brick piers, a small
    round-topped niche with a bracket above it, and an arch across the end of the veranda. HABS 1F-1, 1F-2."""
    c, r = width / 2, opening / 2
    _wall(s, width, [[0, eave], [c, ridge], [width, eave]], thickness, [dict(at=c, w=opening, sill=0, head=head, top="round"), dict(at=c, w=0.5, sill=4.02, head=5.2, top="round", fill="niche", depth=0.25)])
    s.box(c - r - 0.05, 0.3, 0, c - 0.55, 0.62, head, "wall")
    s.box(c + 0.55, 0.3, 0, c + r + 0.05, 0.62, head, "wall")
    s.box(c - 0.56, 0.31, 2.0, c + 0.56, 0.61, head - 0.01, "wall")
    s.box(c - r - 0.02, 0.2, 1.93, c + r + 0.02, 0.5, 2.1, WOOD)
    s.box(c - 0.54, 0.4, 0.06, c + 0.54, 0.46, 1.94, WOOD)
    s.box(c - 0.36, 0.385, 1.02, c + 0.36, 0.42, 1.8, "#20262a")
    s.box(c - 0.015, 0.37, 1.03, c + 0.015, 0.4, 1.79, WOOD)
    s.box(c - 0.35, 0.372, 1.4, c + 0.35, 0.4, 1.43, WOOD)
    s.box(c - 0.62, 0.05, 0, c + 0.62, 0.39, 0.07, BRICK)
    q = lambda a, d: (c + d * math.cos(a), head - r + d * math.sin(a))
    for k in range(29):
        if k == 14:
            continue
        a, b = math.pi * (k + 0.08) / 29, math.pi * (k + 0.92) / 29
        s.prism([q(a, r + 0.008), q(a, r + 0.4), q(b, r + 0.4), q(b, r + 0.008)], -0.05, 0.1, BRICK)
    s.prism([(c - 0.13, head - 0.1), (c + 0.13, head - 0.1), (c + 0.2, head + 0.5), (c - 0.2, head + 0.5)], -0.1, 0.12, "#c2ae8c")
    for sg in (-1, 1):
        x = sorted((c + sg * (r - 0.03), c + sg * (r + 0.36)))
        n = 22
        for k in range(n):
            s.box(x[0], -0.07, spring * 0.92 * k / n + 0.006, x[1], 0.12, spring * 0.92 * (k + 1) / n - 0.008, BRICK)
        s.box(x[0] - 0.05, -0.13, spring * 0.92, x[1] + 0.05, 0.13, spring * 0.92 + 0.08, BRICK)
        s.box(x[0] - 0.02, -0.1, spring * 0.92 + 0.085, x[1] + 0.02, 0.14, spring * 0.92 + 0.17, BRICK)
    s.box(c - 0.3, -0.12, 3.9, c + 0.3, 0.05, 4.01, BRICK)
    s.box(c - 0.2, -0.08, 3.78, c + 0.2, 0.06, 3.89, BRICK)
    start = len(s.verts)
    _wall(s, veranda + 0.3, [[0, 3.86], [veranda + 0.3, 2.98]], 0.6, [dict(at=1.4, w=1.75, sill=0, head=2.72, top="round")])
    s.verts[start:] = [(x + width - 0.04, y + 0.03, z) for x, y, z in s.verts[start:]]
    s.box(width + veranda - 0.38, -0.06, 1.72, width + veranda + 0.34, 0.7, 1.86, "#c2ae8c")


@_g("wall")
def gate_arch(s, length, thickness=0.55, top=3.9, rise=0.7, opening=2.9, head=3.1):
    """The street entrance: a wall with a wide round arch and a curved top with a tile coping."""
    c = length / 2
    line = [[0, top - 0.9], [0.5, top - 0.9], [0.9, top - 0.45]] + [[c - (c - 1.1) * math.cos(math.pi * k / 12), top - 0.3 + rise * math.sin(math.pi * k / 12)] for k in range(13)] + [[length - 0.9, top - 0.45], [length - 0.5, top - 0.9], [length, top - 0.9]]
    _wall(s, length, line, thickness, [dict(at=c, w=opening, sill=0, head=head, top="round")])
    line = [[-0.012, line[0][1]]] + line[1:-1] + [[length + 0.012, line[-1][1]]]
    for (u0, a), (u1, b) in zip(line, line[1:]):
        n = math.hypot(u1 - u0, b - a)
        ox, oz = -(b - a) / n, (u1 - u0) / n
        s.prism([(u0 - ox * 0.02, a - oz * 0.02), (u1 - ox * 0.02, b - oz * 0.02), (u1 + ox * 0.07, b + oz * 0.07), (u0 + ox * 0.07, a + oz * 0.07)], -0.08, thickness + 0.08, TILE)
    r, y = opening / 2 - 0.03, thickness * 0.5
    for sg in (-1, 1):  # iron gates standing open
        for i in range(8):
            s.rod((c + sg * r, y + 0.35 + i * 0.17, 0.08), (c + sg * r, y + 0.35 + i * 0.17, 2.05), 0.014, IRON, sides=6)
        for z in (0.15, 1.05, 2.0):
            s.box(c + sg * r - 0.018, y + 0.3, z, c + sg * r + 0.018, y + 1.6, z + 0.04, IRON)


@generator("site", main=("wall",), building=B)
def octagon_fountain(s, radius, wall=0.45, height=0.55, turn=22.5):
    """An eight-sided basin with a low wall and coping, water, and a small spout in the middle. `position` is the center."""
    q = lambda r, z: [(r * math.cos(math.radians(45 * k + turn)), r * math.sin(math.radians(45 * k + turn)), z) for k in range(8)]
    R = radius / math.cos(math.radians(22.5))
    for i in range(8):
        j = (i + 1) % 8
        for r0, r1, z0, z1 in ((R, R - wall, 0, height), (R + 0.08, R - wall - 0.08, height - 0.01, height + 0.1)):
            a, b, c, d = q(r0, 0)[i], q(r0, 0)[j], q(r1, 0)[j], q(r1, 0)[i]
            s.solid([(x, y, z0) for x, y, _ in (a, b, c, d)], [(x, y, z1) for x, y, _ in (a, b, c, d)], "wall")
    s.solid(q(R - wall - 0.02, 0.05), q(R - wall - 0.02, height - 0.16), "#4d6a62")
    s.lathe(0, 0, [(0.5, 0), (0.45, 0.5), (0.24, 0.62), (0.18, 1.0), (0.32, 1.1), (0.75, 1.32), (0.72, 1.38), (0.1, 1.3), (0.08, 1.55), (0.02, 1.6)], "wall", sides=20)


@generator("site", main=("wall",), building=B)
def lobed_fountain(s, radius, height=0.5, wall=0.35):
    """A basin of four round lobes with short straight corners between them (a Moorish quatrefoil). `position` is the center."""
    pts = []
    for k in range(4):
        a = math.pi / 2 * k
        cx, cy = radius * 0.42 * math.cos(a), radius * 0.42 * math.sin(a)
        for i in range(13):
            t = a - math.radians(66) + math.radians(132) * i / 12
            pts.append((cx + radius * 0.58 * math.cos(t), cy + radius * 0.58 * math.sin(t)))
    path = [(x, y, 0.0) for x, y in pts]
    s.sweep([(-wall / 2, 0), (wall / 2, 0), (wall / 2, height), (wall / 2 + 0.05, height), (wall / 2 + 0.05, height + 0.08), (-wall / 2 - 0.05, height + 0.08), (-wall / 2 - 0.05, height), (-wall / 2, height)], path, "wall", closed=True)
    s.solid([(x * 0.985, y * 0.985, 0.03) for x, y in pts], [(x * 0.985, y * 0.985, height - 0.14) for x, y in pts], "#4d6a62")
    s.lathe(0, 0, [(0.4, 0), (0.34, 0.45), (0.2, 0.6), (0.17, 0.95), (0.6, 1.2), (0.57, 1.26), (0.08, 1.18), (0.05, 1.42)], "wall", sides=20)


# ---- inside the Serra chapel -----------------------------------------------------------------------------------
# Drawn in the chapel's frame: x north from the south wall's outer face, y west from the east wall's outer face.

def _on_wall(s, start, y, sign, x=0.0):
    """Things drawn on a south-facing plane (u along x, outside at -y) go onto the east (sign 1) or west (-1) inner wall at y."""
    s.verts[start:] = [(x + a, y - sign * b, z) for a, b, z in s.verts[start:]]


@_g("wall")
def painted_wainscot(s, runs, height=1.42, floor=0.09, repeat=0.426):
    """The mission-era painted dado: a scroll line, a pale blue band with festoons, a red scalloped band with rosettes and a
    black field with hanging leaf garlands (HABS sheet 19). `runs`: [side "E" or "W", wall plane y, x0, x1]."""
    black, red, yellow, blue, white, brown = "#2f2a27", "#9c4a34", "#cfae62", "#a9b8bb", "#e9e2cf", "#7a4f35"
    for side, y, x0, x1 in runs:
        start, n = len(s.verts), max(1, round((x1 - x0) / repeat))
        w, top = (x1 - x0) / n, floor + height

        def flat(pts, d, mat):  # a painted patch d meters proud of the plaster
            a = len(s.verts)
            s.verts += [(u, -d, z) for u, z in pts]
            s.faces.append(tuple(range(a, a + len(pts))))
            s.mats.append(mat)
        flat([(x0, floor), (x1, floor), (x1, top - 0.30), (x0, top - 0.30)], 0.006, black)
        flat([(x0, top - 0.17), (x1, top - 0.17), (x1, top - 0.055), (x0, top - 0.055)], 0.006, blue)
        flat([(x0, top - 0.18), (x1, top - 0.18), (x1, top - 0.17), (x0, top - 0.17)], 0.0062, black)
        flat([(x0, top - 0.055), (x1, top - 0.055), (x1, top - 0.02), (x0, top - 0.02)], 0.0062, yellow)
        for i in range(n):
            u = x0 + w * i
            c = u + w / 2
            flat([(u, top - 0.18), (u, top - 0.235)] + [(c - w * 0.5 * math.cos(math.pi * k / 8), top - 0.235 - 0.075 * math.sin(math.pi * k / 8)) for k in range(1, 8)] + [(u + w, top - 0.235), (u + w, top - 0.18)], 0.0125, red)
            flat([(c + 0.045 * math.cos(math.pi * (k + 0.5) / 4), top - 0.235 + 0.045 * math.sin(math.pi * (k + 0.5) / 4)) for k in range(8)], 0.019, black)
            flat([(c + (0.034 if k % 2 else 0.014) * math.cos(math.pi * k / 8), top - 0.235 + (0.034 if k % 2 else 0.014) * math.sin(math.pi * k / 8)) for k in range(16)], 0.0255, yellow)
            for h in (0, 1):  # two festoons and two scrolls to each scallop
                a, m = u + w * h / 2, w / 2
                flat([(a + 0.012, top - 0.075)] + [(a + m * k / 6, top - 0.09 - 0.06 * math.sin(math.pi * k / 6)) for k in range(1, 6)] + [(a + m - 0.012, top - 0.075)] + [(a + m * k / 6, top - 0.09 - 0.045 * math.sin(math.pi * k / 6)) for k in range(5, 0, -1)], 0.0125, white)
                for q in range(2):
                    v = a + m * (q + 0.5) / 2
                    flat([(v - m * 0.22, top - 0.021), (v + m * 0.2, top - 0.021), (v + m * 0.24, top + 0.004), (v + m * 0.05, top + 0.012), (v - m * 0.1, top + 0.004)], 0.0125, brown)
            z = top - 0.33  # a garland under each scallop's corner
            flat([(u + w - 0.014 + 0.028 * (k in (1, 2)), z + 0.02 + 0.028 * (k in (2, 3))) for k in range(4)] if i < n - 1 else [(u, z), (u + 0.001, z), (u, z + 0.001)], 0.0125, yellow)
            if i < n - 1:
                for k in range(7):
                    zz, v = z - 0.05 * k, u + w
                    flat([(v, zz - 0.045), (v + 0.02, zz), (v + 0.028, zz + 0.012), (v, zz + 0.004), (v - 0.028, zz + 0.012), (v - 0.02, zz)], 0.0125, yellow if k % 2 == 0 else "#a87a45")
        _on_wall(s, start, y, 1 if side == "E" else -1)
        if side == "E":  # drawn into the wall by the turn: bring it to the room side
            s.verts[start:] = [(a, 2 * y - b, z) for a, b, z in s.verts[start:]]
            s.verts[start:] = [(a, y + abs(b - y), z) for a, b, z in s.verts[start:]]
        else:
            s.verts[start:] = [(a, y - abs(b - y), z) for a, b, z in s.verts[start:]]


@_g("wall")
def choir_balcony(s, x0=1.32, y0=1.45, y1=6.94, depth=4.62, floor=0.09, deck=2.95):
    """The choir loft at the back of the nave: heavy beams, a plank floor, an iron rail, and a brick stair along the east wall."""
    x1 = x0 + depth
    s.box(x0 - 0.02, y0 - 0.02, deck - 0.06, x1, y1 + 0.02, deck, WOOD)
    for x in (x0 + 0.5, x0 + 2.4, x1 - 0.32):
        s.box(x, y0 - 0.1, deck - 0.36, x + 0.27, y1 + 0.1, deck - 0.05, DARKWOOD)
        for y, sg in ((y0, 1), (y1, -1)):
            s.solid([(x + 0.012, y, deck - 0.6), (x + 0.258, y, deck - 0.6), (x + 0.258, y + sg * 0.12, deck - 0.6), (x + 0.012, y + sg * 0.12, deck - 0.6)],
                    [(x + 0.012, y, deck - 0.35), (x + 0.258, y, deck - 0.35), (x + 0.258, y + sg * 0.6, deck - 0.35), (x + 0.012, y + sg * 0.6, deck - 0.35)], DARKWOOD)
    ys = y0 + 1.1  # the well of the stair stays open
    for i in range(int((y1 - ys) / 0.13) + 1):
        s.rod((x1 - 0.1, ys + 0.13 * i, deck), (x1 - 0.1, ys + 0.13 * i, deck + 0.95), 0.009, IRON, sides=6)
    s.box(x1 - 0.125, y0 + 0.02, deck + 0.94, x1 - 0.075, y1 - 0.02, deck + 0.98, IRON)
    n = 13
    run = 3.79
    for i in range(n):
        a = x1 - 0.05 - run * i / n
        s.box(a - run / n - 0.02, y0 + 0.002, floor - 0.02, a, y0 + 1.09, floor + (deck - floor) * (i + 1) / (n + 1), "+#d9cdb8")
    s.box(x0 + 0.02, y0 + 1.092, floor - 0.02, x1 - 0.05, y0 + 1.52, deck - 0.4, "wall")


@_g("wall")
def side_altar(s, side, y, x, floor=0.54, gold="#b98f3e"):
    """A plaster side altar: a curved table on a waisted foot, a gradine, paired half columns beside a round niche, and a broken
    round pediment (HABS sheet 14). `x` is its center; it stands on the inner wall at `y`."""
    start = len(s.verts)
    c = "wall"
    out = [(0.53, 0), (0.53, 0.09), (0.4, 0.2), (0.32, 0.38), (0.42, 0.62), (0.75, 0.82), (0.9, 0.86), (0.94, 0.97)]
    for (h0, z0), (h1, z1) in zip(out, out[1:]):
        d0, d1 = 0.3 + (h0 - 0.32) * 1.05, 0.3 + (h1 - 0.32) * 1.05
        s.solid([(-h0, -d0, z0), (h0, -d0, z0), (h0, 0.02, z0), (-h0, 0.02, z0)], [(-h1, -d1, z1), (h1, -d1, z1), (h1, 0.02, z1), (-h1, 0.02, z1)], c)
    for z0, z1, h, d in ((0.965, 1.21, 1.05, 0.42), (1.205, 1.43, 1.0, 0.3), (1.425, 2.1, 0.93, 0.14), (2.09, 2.17, 1.0, 0.2)):
        s.box(-h, -d, z0, h, 0.02, z1, c)
    for sg in (-1, 1):
        s.box(sg * 0.42 if sg > 0 else -0.98, -0.1, 2.16, 0.98 if sg > 0 else -0.42, 0.02, 4.03, c)
        for q in (0.56, 0.84):
            s.lathe(sg * q, -0.1, [(0.13, 0), (0.13, 0.05), (0.1, 0.12), (0.1, 1.5), (0.12, 1.54), (0.1, 1.58), (0.15, 1.82), (0.16, 1.86)], c, sides=14, z=2.17)
            s.lathe(sg * q, -0.1, [(0.121, 0), (0.17, 0.2)], gold, sides=14, z=3.77)
    s.box(-1.04, -0.24, 4.025, 1.04, 0.02, 4.17, c)
    s.box(-0.97, -0.14, 4.165, 0.97, 0.02, 4.45, c)
    s.box(-1.09, -0.28, 4.445, 1.09, 0.02, 4.6, c)
    for sg in (-1, 1):  # two halves of a round pediment
        pts = [(sg * 1.08, 4.595), (sg * 0.42, 4.595)] + [(sg * (1.09 - 0.67 * k / 6), 4.6 + 0.4 * math.sin(math.pi / 2 * k / 6)) for k in range(6, -1, -1)]
        s.prism(pts, -0.25, 0.02, c)
    ring = [(-0.42, 2.16)] + [(-0.42 * math.cos(math.pi * k / 14), 3.5 + 0.42 * math.sin(math.pi * k / 14)) for k in range(15)] + [(0.42, 2.16)]
    s.prism(ring, -0.03, 0.011, "#8d3f33")
    s.lathe(0, -0.18, [(0.16, 0), (0.17, 0.1), (0.13, 0.5), (0.17, 0.8), (0.07, 0.95), (0.09, 1.05), (0.02, 1.18)], "#d8c9a8", sides=14, z=2.17)  # a figure, drawn plainly
    s.verts[start:] = [(a, b, z + floor) for a, b, z in s.verts[start:]]
    if side == "E":  # faces west
        s.verts[start:] = [(x + a, y - b, z) for a, b, z in s.verts[start:]]
    else:
        s.verts[start:] = [(x - a, y + b, z) for a, b, z in s.verts[start:]]


@_g("wall")
def chancel(s, x0=29.65, y0=1.45, y1=6.94, nave=0.09, sanctuary=0.54, beam=3.95, beam_z=4.9):
    """Where the nave meets the sanctuary: two plastered pilasters with molded caps, a great beam, three steps and an iron rail."""
    for a, b in ((y0 - 0.035, y0 + 0.23), (y1 - 0.23, y1 + 0.035)):
        s.box(x0, a, nave - 0.035, x0 + 0.92, b, beam, "wall")
        for z0, z1, g in ((0, 0.1, 0.06), (0.095, 0.2, 0.11), (0.195, 0.32, 0.17)):
            s.box(x0 - g, a - (g if a > 3 else 0), beam - 0.35 + z0, x0 + 0.92 + g, b + (g if a < 3 else 0), beam - 0.35 + z1, "wall")
        d = 1 if a < 3 else -1
        w = a + 0.02 if d > 0 else b - 0.02
        s.solid([(x0 + 0.33, w, beam), (x0 + 0.6, w, beam), (x0 + 0.6, w + d * 0.3, beam), (x0 + 0.33, w + d * 0.3, beam)], [(x0 + 0.33, w, beam + 0.52), (x0 + 0.6, w, beam + 0.52), (x0 + 0.6, w + d * 0.8, beam + 0.52), (x0 + 0.33, w + d * 0.8, beam + 0.52)], DARKWOOD)
    s.box(x0 + 0.3, y0 - 0.1, beam + 0.5, x0 + 0.63, y1 + 0.1, beam + 0.8, DARKWOOD)
    h = (sanctuary - nave) / 3
    for i, a in enumerate((x0 - 0.3, x0 + 0.02, x0 + 0.5)):
        s.box(a, y0 + (0.012 if i == 0 else 0.24), nave - 0.02, x0 + 1.0, y1 - (0.012 if i == 0 else 0.24), nave + h * (i + 1), "#a5644a")
    y = y0 + 0.3
    while y < y1 - 0.25:
        if abs(y - (y0 + y1) / 2) > 0.62:
            s.rod((x0 + 0.92, y, sanctuary - 0.01), (x0 + 0.92, y, sanctuary + 0.72), 0.011, IRON, sides=6)
        y += 0.13
    for a, b in ((y0 + 0.25, (y0 + y1) / 2 - 0.6), ((y0 + y1) / 2 + 0.6, y1 - 0.25)):
        s.box(x0 + 0.88, a, sanctuary + 0.71, x0 + 0.96, b, sanctuary + 0.75, WOOD)


@_g("wood")
def pulpit(s, height=1.66, body=1.35, canopy=4.05):
    """The eight-sided wooden pulpit on its turned post, with a domed canopy above (HABS sheet 17). `position` is its center."""
    g = "#b08a3c"
    s.lathe(0, 0, [(0.19, 0), (0.17, 0.12), (0.12, 0.24), (0.13, 0.82), (0.17, 0.9), (0.15, 1.02), (0.17, 1.05), (0.34, 1.35), (0.48, 1.55), (0.51, height)], "wood", sides=16)
    q = lambda r, z: [(r * math.cos(math.pi / 8 + math.pi / 4 * k), r * math.sin(math.pi / 8 + math.pi / 4 * k), z) for k in range(8)]
    s.solid(q(0.53, height - 0.01), q(0.53, height + body), "wood")
    s.solid(q(0.58, height + body - 0.01), q(0.58, height + body + 0.05), "wood")
    s.solid(q(0.56, height - 0.03), q(0.56, height + 0.06), g)
    for k in range(8):
        a, b = q(0.535, 0)[k], q(0.535, 0)[(k + 1) % 8]
        n = (math.cos(math.pi / 4 * (k + 1)), math.sin(math.pi / 4 * (k + 1)))
        p = lambda t, d: (a[0] + (b[0] - a[0]) * t + n[0] * d, a[1] + (b[1] - a[1]) * t + n[1] * d)
        for t0, t1, z0, z1 in ((0.14, 0.86, 0.14, 0.2), (0.14, 0.86, 1.12, 1.18), (0.14, 0.22, 0.19, 1.13), (0.78, 0.86, 0.19, 1.13)):
            s.solid([(*p(t0, -0.01), height + z0), (*p(t1, -0.01), height + z0), (*p(t1, 0.018), height + z0), (*p(t0, 0.018), height + z0)],
                    [(*p(t0, -0.01), height + z1), (*p(t1, -0.01), height + z1), (*p(t1, 0.018), height + z1), (*p(t0, 0.018), height + z1)], g)
    s.solid(q(0.66, canopy), q(0.66, canopy + 0.16), "wood")
    s.solid(q(0.68, canopy + 0.02), q(0.68, canopy + 0.07), g)
    s.lathe(0, 0, [(0.62, 0.15), (0.55, 0.3), (0.38, 0.43), (0.12, 0.5), (0.07, 0.54), (0.09, 0.62), (0.02, 0.7)], "wood", sides=16, z=canopy)


@_g("wood")
def pews(s, rows, start, pitch, y0, y1, aisle=1.3, floor=0.09, face=1):
    """Plain wooden benches in two blocks beside a center aisle, facing north (toward the altar)."""
    c = (y0 + y1) / 2
    for i in range(rows):
        x = start + pitch * i
        for a, b in ((y0 + 0.12, c - aisle / 2), (c + aisle / 2, y1 - 0.12)):
            s.box(x, a, floor + 0.42, x + 0.4, b, floor + 0.46, "wood")
            s.solid([(x - 0.06, a, floor + 0.44), (x - 0.02, a, floor + 0.44), (x - 0.02, b, floor + 0.44), (x - 0.06, b, floor + 0.44)], [(x - 0.13, a, floor + 0.88), (x - 0.09, a, floor + 0.88), (x - 0.09, b, floor + 0.88), (x - 0.13, b, floor + 0.88)], "wood")
            for y in (a - 0.03, b - 0.01):
                s.box(x - 0.15, y, floor - 0.01, x + 0.42, y + 0.04, floor + 0.6, "wood")
                s.box(x - 0.15, y + 0.003, floor + 0.59, x - 0.03, y + 0.037, floor + 0.93, "wood")
            s.box(x + 0.52, a, floor + 0.14, x + 0.68, b, floor + 0.18, "wood")


@_g("wall")
def wall_niche(s, side, y, x, width=0.95, sill=2.3, head=4.1):
    """A shallow round-topped niche with a molded shelf, drawn as a raised frame on the inner wall at `y`."""
    start, h = len(s.verts), width / 2
    arc = lambda r: [(-r, sill)] + [(-r * math.cos(math.pi * k / 14), head - h + r * math.sin(math.pi * k / 14)) for k in range(15)] + [(r, sill)]
    s.prism([(u, max(z, sill + 0.022)) for u, z in arc(h)], -0.02, 0.04, "#a9b8bb")
    for (a, b), (c, d) in zip(zip(arc(h - 0.004), arc(h + 0.09)), list(zip(arc(h - 0.004), arc(h + 0.09)))[1:]):
        if math.dist(a, c) > 1e-6:
            s.prism([a, b, d, c], -0.07, 0.01, "wall")
    for dz, o, g in ((-0.07, 0.16, 0.2), (-0.15, 0.12, 0.13), (-0.22, 0.07, 0.05)):
        s.box(-h - g, -o, sill + dz, h + g, 0.01, sill + dz + 0.078, "wall")
    s.lathe(0, -0.1, [(0.14, 0), (0.15, 0.08), (0.12, 0.5), (0.16, 0.82), (0.07, 0.96), (0.09, 1.06), (0.02, 1.2)], "#b9a27c", sides=14, z=sill + 0.01)
    s.verts[start:] = [(x + a, y - b, z) if side == "E" else (x - a, y + b, z) for a, b, z in s.verts[start:]]


@_g("base")
def baptismal_font(s):
    """The stone font: a fluted bowl on a waisted foot with a wooden lid (HABS sheet 19)."""
    s.box(-0.32, -0.32, 0, 0.32, 0.32, 0.055, TILE)
    s.lathe(0, 0, [(0.24, 0.05), (0.23, 0.2), (0.17, 0.26), (0.16, 0.42), (0.27, 0.5), (0.36, 0.6), (0.46, 0.76), (0.5, 0.9)], "base", sides=27)
    s.lathe(0, 0, [(0.515, 0.895), (0.515, 0.94)], IRON, sides=27)
    s.lathe(0, 0, [(0.52, 0.938), (0.52, 1.0), (0.46, 1.02), (0.1, 1.035), (0.05, 1.08), (0.02, 1.09)], WOOD, sides=27)


@_g("wall")
def rubble_mound(s, items):
    """Heaps of fallen stone and lime: each [x, y, half width, half length, height], an uneven mound with loose stones on it."""
    def noise(a, b):
        v = math.sin(a * 12.9898 + b * 78.233) * 43758.5453
        return v - math.floor(v)
    for n, (cx, cy, rx, ry, h) in enumerate(items):
        rings, sides, first = 6, 22, len(s.verts)
        for i in range(rings + 1):
            f = 1 - i / (rings + 0.6)
            for j in range(sides):
                a = 2 * math.pi * j / sides
                k = f * (0.86 + 0.28 * noise(j + n * 31, i))
                z = -0.05 if i == 0 else h * (1 - f ** 1.7) * (0.82 + 0.3 * noise(i + 50, j + n * 17))
                s.verts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a), z))
        for i in range(rings):
            for j in range(sides):
                p, q = first + i * sides, (j + 1) % sides
                s.faces.append((p + j, p + q, p + sides + q, p + sides + j))
                s.mats.append("wall")
        s.faces.append(tuple(first + rings * sides + j for j in range(sides)))
        s.faces.append(tuple(first + j for j in reversed(range(sides))))
        s.mats += ["wall", "wall"]
        for m in range(26):  # loose stones
            a, f = 6.283 * noise(m, n + 3), 0.25 + 0.72 * noise(n + 9, m)
            x, y, r = cx + rx * f * math.cos(a), cy + ry * f * math.sin(a), 0.16 + 0.3 * noise(m + 5, n)
            z = h * (1 - f ** 1.7) * 0.9
            t = 6.283 * noise(m, 77)
            ring = [(x + r * math.cos(t + k * 1.257), y + r * 0.75 * math.sin(t + k * 1.257)) for k in range(5)]
            s.solid([(u, v, z - 0.25) for u, v in ring], [(x + (u - x) * 0.7, y + (v - y) * 0.7, z + r * (0.7 + 0.1 * (k % 3))) for k, (u, v) in enumerate(ring)], "wall")


def _figure(s, x, y, z, h, tone):
    """A plain robed figure for a niche: its shape only, since no source names most of them."""
    k = h / 1.2
    s.lathe(x, y, [(0.15 * k, 0), (0.16 * k, 0.05 * k), (0.12 * k, 0.45 * k), (0.17 * k, 0.78 * k), (0.13 * k, 0.9 * k), (0.05 * k, 0.95 * k),
                   (0.085 * k, 1.03 * k), (0.085 * k, 1.1 * k), (0.02 * k, 1.19 * k)], tone, sides=20, z=z)


def _twist(s, x, y, z0, z1, r, mat):
    """A twisted (Solomonic) column between two heights, with a base and a cushion capital."""
    rows, n = [], 26
    for i in range(n + 1):
        t = i / n
        a = t * 2 * math.pi * 3.5
        cx, cy = x + r * 0.42 * math.cos(a), y + r * 0.42 * math.sin(a)
        rows.append([(cx + r * 0.72 * math.cos(2 * math.pi * k / 10), cy + r * 0.72 * math.sin(2 * math.pi * k / 10), z0 + 0.1 + (z1 - z0 - 0.24) * t) for k in range(10)])
    first = len(s.verts)
    s.verts += [p for r_ in rows for p in r_]
    for i in range(n):
        for k in range(10):
            a, b = first + i * 10 + k, first + i * 10 + (k + 1) % 10
            s.faces.append((a, b, b + 10, a + 10))
            s.mats.append(mat)
    s.box(x - r * 1.25, y - r * 1.25, z0, x + r * 1.25, y + r * 1.25, z0 + 0.13, mat)
    s.box(x - r * 1.2, y - r * 1.2, z1 - 0.17, x + r * 1.2, y + r * 1.2, z1 - 0.08, mat)
    s.box(x - r * 1.45, y - r * 1.45, z1 - 0.085, x + r * 1.45, y + r * 1.45, z1, mat)


@_g("base")
def reredos(s, width=5.5, height=6.86, depth=0.84):
    """The gilded altarpiece: a base band, two tiers of three arched niches between twisted columns, heavy broken-out
    cornices, a lifted arch in the middle of each and flame finials on top. Faces -y with its back at y = 0. HABS 1B-7, 1B-8."""
    g, dark, h = "base", "#4a3418", width / 2
    back = -depth + 0.42
    s.box(-h, back, 0, h, -0.01, height * 0.94, g)
    s.box(-h - 0.04, back - 0.3, 0, h + 0.04, back + 0.02, 1.15, g)
    s.box(-h - 0.1, back - 0.36, 1.13, h + 0.1, back + 0.02, 1.27, g)
    cols = (-h + 0.2, -0.86, 0.86, h - 0.2)
    for z0, z1 in ((1.27, 3.62), (3.98, 6.05)):
        for x in cols:
            _twist(s, x, back - 0.17, z0, z1, 0.13, g)
            s.box(x - 0.24, back - 0.05, z0 + 0.004, x + 0.24, back + 0.02, z1 - 0.004, g)
            s.box(x - 0.23, back - 0.4, z1 - 0.004, x + 0.23, back + 0.02, z1 + 0.3, g)
        s.box(-h - 0.03, back - 0.24, z1 + 0.02, h + 0.03, back + 0.02, z1 + 0.28, g)
        s.box(-h - 0.14, back - 0.44, z1 + 0.27, h + 0.14, back + 0.02, z1 + 0.37, g)
        for x, w in ((-1.72, 0.92), (0, 1.06), (1.72, 0.92)):
            lift = 0.0 if x else 0.16
            a, zs, r = z0 + 0.42, z1 - 0.32 - w / 2 + lift, w / 2 - 0.08
            pts = [(x - r, a)] + [(x - r * math.cos(math.pi * k / 16), zs + r * math.sin(math.pi * k / 16)) for k in range(17)] + [(x + r, a)]
            s.prism(pts, back - 0.012, back + 0.01, dark)
            for (p, p2) in zip(pts[1:-1], pts[2:-1]):  # the scalloped arch over the niche
                out = lambda q: (x + (q[0] - x) * 1.24, zs + (q[1] - zs) * 1.24)
                s.prism([p, out(p), out(p2), p2], back - 0.13, back + 0.01, "#ead9b0")
            for k in range(1, 16, 2):
                q = pts[1 + k]
                s.lathe(q[0], back - 0.1, [(0.01, -0.035), (0.035, 0), (0.01, 0.035)], g, sides=8, z=q[1])
            for sg in (-1, 1):
                s.box(x + sg * (r + 0.05) - 0.05, back - 0.12, a, x + sg * (r + 0.05) + 0.05, back + 0.01, zs - 0.004, "#ead9b0")
            s.box(x - w / 2 - 0.04, back - 0.34, a - 0.16, x + w / 2 + 0.04, back + 0.01, a - 0.004, g)
            s.box(x - w / 2 + 0.06, back - 0.27, a - 0.3, x + w / 2 - 0.06, back + 0.01, a - 0.15, g)
            if x or z0 > 2:
                _figure(s, x, back - 0.17, a - 0.01, 1.05 if x else 1.32, "#6d5a45")
        arch = [(-0.95 + 1.9 * k / 12, z1 + 0.32 + 0.36 * math.sin(math.pi * k / 12)) for k in range(13)]
        for p, q in zip(arch, arch[1:]):
            s.prism([p, q, (q[0], q[1] + 0.13), (p[0], p[1] + 0.13)], back - 0.46, back + 0.02, g)
        s.prism([(-0.93, z1 + 0.3)] + [(u, v + 0.02) for u, v in arch[1:-1]] + [(0.93, z1 + 0.3)], back - 0.3, back + 0.02, g)
    for x in cols:
        s.lathe(x, back - 0.12, [(0.09, 0), (0.12, 0.05), (0.05, 0.1), (0.13, 0.22), (0.09, 0.36), (0.02, 0.5)], g, sides=10, z=6.45)
    s.lathe(0, back - 0.12, [(0.2, 0), (0.26, 0.12), (0.2, 0.26), (0.24, 0.36), (0.08, 0.5), (0.02, 0.58)], g, sides=14, z=height - 0.58 + 0.2)
    y = back - 0.62  # tabernacle, crucifix, gradine and altar table
    s.box(-1.55, y, 0.0, 1.55, back - 0.29, 1.21, g)
    s.box(-0.62, y + 0.02, 1.2, 0.62, back - 0.28, 1.78, g)
    s.box(-0.68, y - 0.03, 1.77, 0.68, back - 0.27, 1.87, g)
    s.prism([(-0.17, 1.24), (-0.17, 1.55)] + [(-0.17 * math.cos(math.pi * k / 8), 1.55 + 0.17 * math.sin(math.pi * k / 8)) for k in range(1, 8)] + [(0.17, 1.55), (0.17, 1.24)], y - 0.02, y + 0.03, "#7d5a24")
    s.box(-0.03, y + 0.17, 1.86, 0.03, y + 0.23, 2.98, dark)
    s.box(-0.3, y + 0.175, 2.56, 0.3, y + 0.225, 2.62, dark)
    _figure(s, 0, y + 0.13, 1.98, 0.75, "#d9c4a4")
    s.box(-1.4, y - 0.78, 0.0, 1.4, y - 0.01, 0.93, g)
    s.box(-1.5, y - 0.85, 0.92, 1.5, y - 0.03, 1.0, "#f2eee2")
    s.box(-1.49, y - 0.875, 0.72, 1.49, y - 0.84, 0.985, "#f2eee2")
    for sg in (-1, 1):
        for x in (0.75, 1.15, 1.42):
            s.tube(sg * x, y + 0.14, 1.24, 1.62, 0.018, "#efe6cf", sides=8)
            s.lathe(sg * x, y + 0.14, [(0.05, 0), (0.02, 0.05), (0.035, 0.1)], g, sides=8, z=1.2)


@_g("base")
def altar_rail(s, length=5.2, height=0.92):
    """A thin wrought-iron rail with twisted uprights and a gate in the middle."""
    s.box(0, -0.02, height - 0.03, length, 0.02, height, IRON)
    s.box(0, -0.015, 0.1, length, 0.015, 0.125, IRON)
    n = round(length / 0.16)
    for i in range(n + 1):
        x = length * i / n
        r = 0.02 if i % 8 == 0 else 0.009
        s.box(x - r, -r, 0.0 if i % 8 == 0 else 0.11, x + r, r, height - 0.01, IRON)


@_g("base")
def chapel_lights(s, spots, ceiling=5.4, drop=1.75):
    """Turned wooden chandeliers with bent iron arms, hung from the beams at [x, y] spots."""
    for x, y in spots:
        z = ceiling - drop
        s.rod((x, y, z + 0.9), (x, y, ceiling), 0.012, IRON)
        s.lathe(x, y, [(0.02, -0.12), (0.07, -0.05), (0.03, 0.06), (0.11, 0.24), (0.05, 0.42), (0.13, 0.62), (0.05, 0.82), (0.02, 0.93)], "base", sides=12, z=z)
        for k in range(6):
            a = 2 * math.pi * k / 6
            pts = [(x + r * math.cos(a), y + r * math.sin(a), z + h) for r, h in ((0.06, 0.16), (0.25, 0.03), (0.42, 0.06), (0.52, 0.2))]
            for p, q in zip(pts, pts[1:]):
                s.rod(p, q, 0.012, IRON)
            s.tube(pts[-1][0], pts[-1][1], z + 0.19, z + 0.34, 0.016, "#efe6cf", sides=8)


@_g("base")
def stations(s, items, width=0.5, height=0.66, sill=2.2):
    """Framed pictures of the Stations of the Cross with a small cross on top. Items: [side, wall y, x]."""
    for side, y, x in items:
        start, h = len(s.verts), width / 2
        s.box(-h, -0.05, sill, h, 0.02, sill + height, "base")
        s.box(-h + 0.07, -0.058, sill + 0.07, h - 0.07, 0.0, sill + height - 0.07, "#3d3a34")
        s.box(-0.012, -0.03, sill + height - 0.01, 0.012, -0.006, sill + height + 0.24, "base")
        s.box(-0.07, -0.028, sill + height + 0.13, 0.07, -0.008, sill + height + 0.155, "base")
        s.verts[start:] = [(x + a, y - b, z) if side == "E" else (x - a, y + b, z) for a, b, z in s.verts[start:]]


@_g("wall")
def garden_wall(s, runs, height=1.75, thickness=0.42, bay=5.2, dip=0.32):
    """A plastered garden wall whose top rises and dips in long waves, with a rounded coping. Runs: [[x0, y0], [x1, y1]]."""
    for a, b in runs:
        start, n = len(s.verts), math.dist(a, b)
        bays = max(1, round(n / bay))
        w = n / bays
        for i in range(bays):
            line = [(i * w + w * k / 10, height - dip * math.sin(math.pi * k / 10)) for k in range(11)]
            s.prism([(i * w, 0.0)] + line + [((i + 1) * w, 0.0)], 0, thickness, "wall")
            for p, q in zip(line, line[1:]):
                s.prism([(p[0], p[1] - 0.03), (q[0], q[1] - 0.03), (q[0], q[1] + 0.09), (p[0], p[1] + 0.09)], -0.06, thickness + 0.06, "wall")
        _move(s, start, a[0], a[1], math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))


@_g("wall")
def scroll_gate(s, length=3.4, thickness=0.6, opening=1.35, head=3.0, shoulder=2.75, top=4.3):
    """The gate of about 1920: a narrow round arch in cut stone under a curved gable with a cross and a lantern."""
    c = length / 2
    line = [[0, shoulder - 0.25], [0.12, shoulder], [0.45, shoulder + 0.02], [0.52, shoulder + 0.3], [0.66, shoulder + 0.55], [0.9, shoulder + 0.7]]
    r = c - 0.9
    line += [[c - r * math.cos(math.pi * k / 12), shoulder + 0.72 + (top - shoulder - 0.72) * math.sin(math.pi * k / 12)] for k in range(1, 12)]
    line += [[length - u, z] for u, z in line[5::-1]]
    _wall(s, length, line, thickness, [dict(at=c, w=opening, sill=0, head=head, top="round")])
    for (u0, a), (u1, b) in zip(line[1:-1], line[2:-1]):
        n = math.hypot(u1 - u0, b - a)
        ox, oz = -(b - a) / n, (u1 - u0) / n
        s.prism([(u0 - ox * 0.03, a - oz * 0.03), (u1 - ox * 0.03, b - oz * 0.03), (u1 + ox * 0.08, b + oz * 0.08), (u0 + ox * 0.08, a + oz * 0.08)], -0.09, thickness + 0.09, "wall")
    r, z = opening / 2, head - opening / 2
    stone = "#b9a888"
    for k in range(9):
        a, b = math.pi * (k + 0.04) / 9, math.pi * (k + 0.96) / 9
        q = lambda t, d: (c + d * math.cos(t), z + d * math.sin(t))
        s.prism([q(a, r + 0.01), q(a, r + 0.33), q(b, r + 0.33), q(b, r + 0.01)], -0.05, 0.02, stone)
    for sg in (-1, 1):
        for k in range(6):
            w = 0.36 if k % 2 else 0.28
            x = sorted((c + sg * (r + 0.01), c + sg * (r + w)))
            s.box(x[0], -0.05, k * z / 6 + 0.015, x[1], 0.02, (k + 1) * z / 6 - 0.01, stone)
    s.box(c - 0.03, thickness / 2 - 0.03, top + 0.02, c + 0.03, thickness / 2 + 0.03, top + 0.75, IRON)
    s.box(c - 0.2, thickness / 2 - 0.025, top + 0.47, c + 0.2, thickness / 2 + 0.025, top + 0.53, IRON)
    s.rod((c, 0, head + 0.75), (c, -0.4, head + 0.85), 0.018, IRON)
    s.lathe(c, -0.4, [(0.02, 0.62), (0.13, 0.5), (0.11, 0.48), (0.08, 0.14), (0.02, 0.1)], IRON, sides=6, z=head + 0.2)


@_g("wall")
def pedestal_cross(s, height=4.6):
    """A tall plain wooden cross on a small plastered pedestal."""
    s.box(-0.45, -0.45, 0, 0.45, 0.45, 1.5, "wall")
    s.box(-0.53, -0.53, 1.49, 0.53, 0.53, 1.62, "wall")
    s.box(-0.3, -0.3, 1.61, 0.3, 0.3, 1.95, "wall")
    s.box(-0.08, -0.08, 1.94, 0.08, 0.08, height, "#6b4a30")
    s.box(-0.7, -0.07, height - 0.85, 0.7, 0.07, height - 0.7, "#6b4a30")


@_g("wall")
def bell_gable(s, width=1.55, depth=1.15, base=4.6, height=7.35):
    """The school's bell tower: a tapering plastered block with an arched opening for one bell, a small gable and a cross."""
    a, b, c, d = width / 2 + 0.42, width / 2 + 0.06, depth + 0.35, depth
    s.solid([(-a, -0.35, 0), (a, -0.35, 0), (a, c, 0), (-a, c, 0)], [(-b, -0.06, base), (b, -0.06, base), (b, d + 0.02, base), (-b, d + 0.02, base)], "wall")
    s.box(-b - 0.1, -0.16, base - 0.02, b + 0.1, d + 0.12, base + 0.1, "wall")
    start, h = len(s.verts), width / 2
    _wall(s, width, [[0, height - 0.55], [h, height], [width, height - 0.55]], d - 0.04, [dict(at=h, w=0.72, sill=base + 0.32, head=height - 0.7, top="round")], z0=base + 0.08)
    s.verts[start:] = [(x - h, y, z) for x, y, z in s.verts[start:]]
    for sg in (-1, 1):
        s.prism([(0, height + 0.01), (sg * (h + 0.14), height - 0.65), (sg * (h + 0.14), height - 0.55), (0, height + 0.12)], -0.1, d + 0.08, TILE)
    y = d / 2
    s.box(-0.42, y - 0.05, height - 1.05, 0.42, y + 0.05, height - 0.95, WOOD)
    s.lathe(0, y, [(0.25, 0), (0.235, 0.03), (0.18, 0.14), (0.15, 0.3), (0.1, 0.4), (0.02, 0.43)], "#5f6a4e", sides=16, z=height - 1.48)
    s.box(-0.03, y - 0.03, height + 0.08, 0.03, y + 0.03, height + 0.85, IRON)
    s.box(-0.24, y - 0.025, height + 0.52, 0.24, y + 0.025, height + 0.58, IRON)


@_g("wall")
def mission_gate(s, length=5.6, thickness=0.95, opening=1.85, head=3.45, shoulder=3.4, top=5.15, trim=True):
    """The street gate of 2012: a flared curved gable edged in brick tile over a brick arch with imposts, urns on the shoulders and a cross."""
    c = length / 2
    half = [(0.0, shoulder), (0.62, shoulder), (0.68, shoulder + 0.14), (0.88, shoulder + 0.42), (1.12, shoulder + 0.85), (1.4, shoulder + 1.24), (1.75, shoulder + 1.52), (2.2, top - 0.1)]
    line = half + [(c, top)] + [(length - u, z) for u, z in half[::-1]]
    _wall(s, length, line, thickness, [dict(at=c, w=opening, sill=0, head=head, top="round")])
    ends = [(-0.012, line[0][1])] + line[1:-1] + [(length + 0.012, line[-1][1])]
    for (u0, a), (u1, b) in zip(ends, ends[1:]):
        n = math.hypot(u1 - u0, b - a)
        ox, oz = -(b - a) / n, (u1 - u0) / n
        s.prism([(u0 - ox * 0.03, a - oz * 0.03), (u1 - ox * 0.03, b - oz * 0.03), (u1 + ox * 0.08, b + oz * 0.08), (u0 + ox * 0.08, a + oz * 0.08)], -0.08, thickness + 0.08, "#a5583c")
    brick, r, z = "#b4623f", opening / 2, head - opening / 2
    for k in range(27):
        a, b = math.pi * (k + 0.06) / 27, math.pi * (k + 0.94) / 27
        q = lambda t, d: (c + d * math.cos(t), z + d * math.sin(t))
        s.prism([q(a, r + 0.008), q(a, r + 0.4), q(b, r + 0.4), q(b, r + 0.008)], -0.09, 0.03, brick)
    s.prism([(c - 0.16, head - 0.04), (c + 0.16, head - 0.04), (c + 0.24, head + 0.56), (c - 0.24, head + 0.56)], -0.15, 0.045, "#cbb795")
    for sg in (-1, 1):
        x = sorted((c + sg * (r + 0.008), c + sg * (r + 0.46)))
        n = round(z / 0.085)
        for k in range(n):
            s.box(x[0], -0.17, z * k / n + 0.006, x[1], 0.03, z * (k + 1) / n - 0.006, brick)
        s.box(x[0] - 0.05, -0.23, z - 0.2, x[1] + 0.05, 0.03, z - 0.1, brick)
        s.box(x[0] - 0.09, -0.27, z - 0.09, x[1] + 0.09, 0.03, z + 0.01, brick)
        s.box(x[0] - 0.04, -0.21, 0.62, x[1] + 0.04, 0.045, 0.72, "#d8c6a4")
        s.box(*sorted((c + sg * (r - 0.09), c + sg * (r - 0.02)))[:1], thickness * 0.4, 0.05, sorted((c + sg * (r - 0.09), c + sg * (r - 0.02)))[1], thickness * 0.4 + 0.9, 2.5, WOOD)
        if trim:
            s.lathe(c + sg * (c - 0.32), thickness / 2, [(0.13, 0), (0.13, 0.05), (0.06, 0.1), (0.08, 0.16), (0.21, 0.42), (0.23, 0.52), (0.14, 0.62), (0.06, 0.72), (0.04, 0.88), (0.06, 0.93), (0.01, 0.99)], "#cdb99a", sides=18, z=shoulder + 0.07)
    if trim:
        s.box(c - 0.07, thickness / 2 - 0.07, top + 0.05, c + 0.07, thickness / 2 + 0.07, top + 0.95, "#5a4c3f")
        s.box(c - 0.3, thickness / 2 - 0.06, top + 0.55, c + 0.3, thickness / 2 + 0.06, top + 0.68, "#5a4c3f")


@_g("wall")
def sala_chapel(s, x0=0.91, x1=19.44, y0=0.91, y1=6.45, top=4.05, loft=4.6):
    """The padres' sala fitted up as the church: coved ceiling, altar with stepped shelves at the north end, a small arched
    side altar, rail and step, bench pews, and a choir loft with a boxed stair at the south. x runs north, y west. CHS-724, 726."""
    white, dark = "+#e9dfc8", "#4a3323"
    cy, spring, run = (y0 + y1) / 2, 3.18, 1.0
    s.box(x0 + 0.025, y0 + run - 0.03, top + 0.006, x1 - 0.025, y1 - run + 0.03, top + 0.04, "#5b4330")
    for e, d in ((y0, 1), (y1, -1)):
        a = [(e + d * 0.01, spring), (e + d * run, top), (e + d * run, top + 0.05), (e + d * 0.01, spring + 0.12)]
        a = a if d == 1 else a[::-1]
        s.solid([(x0 + 0.01, y, z) for y, z in a], [(x1 - 0.01, y, z) for y, z in a], white)
        for z, o in ((spring - 0.05, 0.06), (spring - 0.12, 0.035)):
            s.box(x0 + 0.01, *sorted((e - d * 0.0 + d * 0.004, e + d * o))[:1], z, x1 - 0.01, sorted((e + d * 0.004, e + d * o))[1], z + 0.06, white)
    s.box(x1 - 3.6, y0 + 0.02, 0.05, x1 - 0.02, y1 - 0.02, 0.21, "#7a6a55")
    s.box(x1 - 3.3, y0 + 0.02, 0.2, x1 - 0.02, y1 - 0.02, 0.36, "#7a6a55")
    s.box(x1 - 1.5, cy - 1.15, 0.35, x1 - 0.72, cy + 1.15, 1.32, "#e8dfcb")
    s.box(x1 - 1.54, cy - 1.2, 1.31, x1 - 0.7, cy + 1.2, 1.37, "#f3efe4")
    s.box(x1 - 1.565, cy - 1.19, 1.12, x1 - 1.53, cy + 1.19, 1.36, "#f3efe4")
    for i, (d, z, w) in enumerate(((0.71, 1.52, 1.3), (0.5, 1.8, 1.26), (0.3, 2.08, 1.22))):
        s.box(x1 - d, cy - w, 0.36 + i * 0.01, x1 - 0.03, cy + w, z, "#efe8d8")
    s.box(x1 - 0.66, cy - 0.28, 1.51, x1 - 0.34, cy + 0.28, 2.12, "#8f7441")
    for u in (-1.05, -0.72, -0.42, 0.42, 0.72, 1.05):
        s.lathe(x1 - 0.6, cy + u, [(0.06, 0), (0.02, 0.06), (0.03, 0.2), (0.015, 0.24), (0.015, 0.62)], "#d9cba8", sides=8, z=1.515)
    s.box(x1 - 0.06, cy - 0.42, 2.5, x1 - 0.02, cy + 0.42, 3.62, dark)
    s.box(x1 - 0.068, cy - 0.34, 2.58, x1 - 0.05, cy + 0.34, 3.54, "#6f6048")
    w = 0.52  # the arched side altar left of the high altar, and a small table on the right
    yc = y1 - 0.72
    s.box(x1 - 0.55, yc - w, 0.355, x1 - 0.03, yc + w, 1.15, "#e8dfcb")
    s.box(x1 - 0.17, yc - w + 0.02, 1.14, x1 - 0.025, yc + w - 0.02, 2.55, "#dcd0b4")
    pts = [(yc + (w - 0.02) * math.cos(math.pi * k / 14), 2.54 + (w - 0.02) * math.sin(math.pi * k / 14)) for k in range(15)]
    s.solid([(x1 - 0.17, y, z) for y, z in pts], [(x1 - 0.025, y, z) for y, z in pts], "#dcd0b4")
    pts = [(yc - 0.33, 1.3)] + [(yc - 0.33 * math.cos(math.pi * k / 14), 2.15 + 0.33 * math.sin(math.pi * k / 14)) for k in range(15)] + [(yc + 0.33, 1.3)]
    s.solid([(x1 - 0.185, y, z) for y, z in pts], [(x1 - 0.16, y, z) for y, z in pts], "#8b99a0")
    _figure(s, x1 - 0.36, yc, 1.14, 1.05, "#8d7350")
    s.box(x1 - 0.6, y0 + 0.15, 0.355, x1 - 0.03, y0 + 1.1, 1.1, "#ece4d2")
    _figure(s, x1 - 0.3, y0 + 0.62, 1.09, 1.2, "#4e3d30")
    for a, b in ((y0 + 0.05, cy - 0.65), (cy + 0.65, y1 - 0.05)):  # communion rail
        s.box(x1 - 3.52, a, 1.05, x1 - 3.36, b, 1.12, dark)
        n = round((b - a) / 0.22)
        for i in range(n + 1):
            s.lathe(x1 - 3.44, a + 0.05 + (b - a - 0.1) * i / n, [(0.03, 0), (0.02, 0.15), (0.045, 0.4), (0.02, 0.62), (0.03, 0.72)], dark, sides=8, z=0.345)
    x = x1 - 4.6
    while x > x0 + 4.6:
        for a, b in ((y0 + 0.12, cy - 0.5), (cy + 0.5, y1 - 0.12)):
            s.box(x - 0.42, a + 0.05, 0.45, x, b - 0.05, 0.49, dark)
            s.box(x - 0.46, a + 0.05, 0.12, x - 0.42, b - 0.05, 0.95, dark)
            for e in (a, b - 0.05):
                s.box(x - 0.48, e, 0.05, x + 0.02, e + 0.05, 0.75, dark)
        x -= 0.92
    f = x0 + loft  # the loft: floor, front board, balusters, stair along the east side
    s.box(x0 + 0.01, y0 + 0.01, 2.32, f, y1 - 0.01, 2.42, "#8a7557")
    s.box(f - 0.03, y0 + 0.022, 2.2, f + 0.05, y1 - 0.022, 2.62, white[1:])
    s.box(f - 0.02, y0 + 0.4, 3.22, f + 0.06, y1 - 0.4, 3.29, "#6d5238")
    for i in range(19):
        s.lathe(f + 0.02, y0 + 0.5 + (y1 - y0 - 1.0) * i / 18, [(0.025, 0), (0.02, 0.1), (0.04, 0.25), (0.018, 0.5), (0.025, 0.62)], "#6d5238", sides=8, z=2.61)
    n = 11
    for i in range(n):
        s.box(f - 1.0 - 0.27 * i, y0 + 0.02, 0.05, f - 0.73 - 0.27 * i, y0 + 0.88, 0.05 + 2.27 * (i + 1) / n - 0.01 * (i == n - 1), "#a08c6b")


@_g("wall")
def painted_doorcase(s, opening=1.55, head=2.05):
    """The red and green painted doorcase of the chapel's south door: two tapering pilasters with stacked urns, a deep lintel
    and a plaque under a stepped, flaring cornice. Faces -y, centered on x = 0."""
    red, cream, green = "#7c2f26", "#dcc58a", "#4f7a45"
    h = opening / 2 + 0.06
    for x0, x1, z0, z1 in ((-2.66, -h - 0.004, 0.0, 4.39), (h + 0.004, 2.66, 0.0, 4.39), (-h - 0.005, h + 0.005, head + 0.07, 4.385)):
        s.box(x0, -0.012, z0 + 0.02, x1, 0.032, z1, "+#e6dabd")  # the cream wall of the passage
    s.box(-h - 0.02, -0.16, head + 0.06, h + 0.02, 0.005, head + 0.46, red)
    s.box(-0.32, -0.168, head + 0.16, 0.32, -0.15, head + 0.34, green)
    for sg in (-1, 1):
        x = lambda a, b: sorted((sg * (h + a), sg * (h + b)))
        for z0, z1, a, b, d, c in ((0, 0.25, -0.03, 0.4, 0.27, red), (0.24, head + 0.5, 0.01, 0.35, 0.21, red), (head + 0.49, head + 0.57, -0.05, 0.42, 0.29, cream),
                                   (head + 0.56, head + 0.76, 0.05, 0.31, 0.17, red), (head + 0.75, head + 0.8, -0.01, 0.37, 0.23, cream),
                                   (head + 0.79, head + 0.93, 0.09, 0.27, 0.13, red), (head + 0.92, head + 0.96, 0.04, 0.32, 0.18, cream)):
            q = x(a, b)
            s.box(q[0], -d, z0, q[1], 0.04 + d * 0.1, z1, c)
        s.lathe(sg * (h + 0.18), -0.1, [(0.06, 0), (0.1, 0.05), (0.105, 0.1), (0.07, 0.18), (0.01, 0.2)], red, sides=14, z=head + 0.955)
        for k in range(8):  # the painted chain of bellflowers
            s.box(sg * (h + 0.18) - 0.05, -0.218, 0.5 + k * 0.2, sg * (h + 0.18) + 0.05, -0.2, 0.62 + k * 0.2, green)
    z = head + 0.45
    s.box(-0.46, -0.14, z, 0.46, 0.004, z + 0.5, red)
    s.box(-0.3, -0.148, z + 0.12, 0.3, -0.13, z + 0.38, "#5b2019")
    for k, (w, d, a, b, c) in enumerate(((0.52, 0.2, 0.49, 0.54, cream), (0.6, 0.24, 0.53, 0.68, red), (0.74, 0.32, 0.67, 0.71, cream), (0.71, 0.3, 0.7, 0.86, green), (0.77, 0.34, 0.85, 0.9, cream),
                          (0.55, 0.24, 0.89, 0.98, red), (0.42, 0.19, 0.97, 1.06, green), (0.24, 0.13, 1.05, 1.13, red), (0.08, 0.08, 1.12, 1.28, cream))):
        s.box(-w, -d, z + a, w, 0.042 + 0.008 * k, z + b, c)


@_g("wall")
def statue_pedestal(s, width=4.2, height=1.5, figure=2.0):
    """A low wall that sweeps up to a pedestal carrying a robed figure with a child at its side."""
    h = width / 2
    line = [(-h, 0.0), (-h, 0.45)] + [(-h + (h - 0.42) * k / 10, 0.45 + (height - 0.45) * (k / 10) ** 2.2) for k in range(1, 11)]
    s.prism(line + [(-x, z) for x, z in line[::-1]], -0.3, 0.3, "wall")
    s.box(-0.5, -0.38, height - 0.01, 0.5, 0.38, height + 0.14, "wall")
    _figure(s, -0.08, 0, height + 0.13, figure, "#8a8272")
    _figure(s, 0.3, -0.12, height + 0.13, figure * 0.58, "#8a8272")
    s.box(-0.55, -0.317, 0.35, 0.55, -0.29, 0.85, "#5d5348")
