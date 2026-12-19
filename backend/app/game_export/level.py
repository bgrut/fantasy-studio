"""Phase 32 — Level Designer: seeded LevelPlan with intent.

A level is no longer a flat plane with random scatter: it has TERRAIN
(seeded value-noise hills), a PATH from spawn to a GOAL beacon (corridor
flattened and kept clear of props), objectives placed ALONG the route, and
LANDMARKS at scenic points. All derived deterministically from the world
seed — "New level" rerolls the whole design; a favorite seed reproduces it.

Computed in Python (one source of truth), injected into the runtime as
world.level. The video side reuses the landmark placement through the shared
dressing pass (terrain-under-hero stays OFF for video until foot-IK lands —
video motion assumes flat ground).
"""
from __future__ import annotations

import math
import random


def _value_noise_grid(rng: random.Random, n: int, octaves=((6, 1.0), (12, 0.35))) -> list[list[float]]:
    """n x n heightfield in [0,1] from bilinearly-upsampled random lattices."""
    out = [[0.0] * n for _ in range(n)]
    total_amp = sum(a for _, a in octaves)
    for res, amp in octaves:
        lat = [[rng.random() for _ in range(res + 1)] for _ in range(res + 1)]
        for i in range(n):
            fi = i / (n - 1) * res
            i0 = min(int(fi), res - 1); ti = fi - i0
            for j in range(n):
                fj = j / (n - 1) * res
                j0 = min(int(fj), res - 1); tj = fj - j0
                v = (lat[i0][j0] * (1 - ti) * (1 - tj) + lat[i0 + 1][j0] * ti * (1 - tj)
                     + lat[i0][j0 + 1] * (1 - ti) * tj + lat[i0 + 1][j0 + 1] * ti * tj)
                out[i][j] += v * amp
    return [[v / total_amp for v in row] for row in out]


def _seg_dist(px, pz, ax, az, bx, bz) -> float:
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz
    t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L2))
    return math.hypot(px - (ax + t * dx), pz - (az + t * dz))


# ── SEMANTIC LAYOUT (2026-08-25, critique-loop phase 2) ────────────────────
# WorldClaw's layout stage, done locally and deterministically: spatial
# language in the prompt ("a lake in the north, a village on its southern
# shore") becomes REGIONS — organic blobs rasterized onto the same grid the
# heightfield lives on. Terrain, ground paint and vegetation all read them.
# No model in the loop: a parser and a noise-warped distance field give the
# controllable 80% of what their GPT-Image-2 layout map provides, and a
# neural map can slot in behind the same region schema later.

_REGION_KINDS = {
    "lake": "water", "pond": "water", "lagoon": "water", "bay": "water",
    "forest": "forest", "woods": "forest", "woodland": "forest",
    "pines": "forest", "pine forest": "forest", "grove": "forest",
    "village": "village", "town": "village", "hamlet": "village",
    "settlement": "village",
    "meadow": "meadow", "field": "meadow", "plains": "meadow",
    "clearing": "meadow",
    "rocks": "rock", "cliffs": "rock", "crags": "rock", "boulders": "rock",
    "quarry": "rock",
    "beach": "sand", "dunes": "sand", "desert": "sand",
    "hills": "hill", "hill": "hill", "mountain": "hill", "ridge": "hill",
}
_REGION_RADII = {"water": 0.30, "forest": 0.38, "village": 0.20,
                 "meadow": 0.32, "rock": 0.28, "sand": 0.32, "hill": 0.32}
_DIRS = {
    "north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0),
    "northeast": (0.7, -0.7), "northwest": (-0.7, -0.7),
    "southeast": (0.7, 0.7), "southwest": (-0.7, 0.7),
    "center": (0, 0), "centre": (0, 0), "middle": (0, 0),
}


def parse_regions(prompt: str) -> list[dict]:
    """Spatial language -> [{kind, name, dir:(ux,uz)}]. Deterministic; an
    empty list means the prompt asked for nothing spatial and the world
    builds exactly as it always did."""
    import re as _re
    low = (prompt or "").lower()
    out: list[dict] = []
    kind_pat = "|".join(sorted(_REGION_KINDS, key=len, reverse=True))
    dir_pat = "|".join(sorted(_DIRS, key=len, reverse=True))
    # "<kind> in/to/at/toward(s) the <dir>"
    for m in _re.finditer(
            rf"\b({kind_pat})\b[^.,;!?]{{0,26}}?\b(?:in|to|at|towards?|on)\s+the\s+"
            rf"({dir_pat})(?:ern)?\b", low):
        out.append({"kind": _REGION_KINDS[m.group(1)], "name": m.group(1),
                    "dir": _DIRS[m.group(2)]})
    # "<dir>ern <kind>" ("the northern lake")
    for m in _re.finditer(rf"\b({dir_pat})(?:ern)?\s+({kind_pat})\b", low):
        if not any(r["name"] == m.group(2) for r in out):
            out.append({"kind": _REGION_KINDS[m.group(2)], "name": m.group(2),
                        "dir": _DIRS[m.group(1)]})
    # "<kind> on its/the <dir>(ern) shore/bank/edge/side" — relative to the
    # most recent water region; falls back to the direction alone
    for m in _re.finditer(
            rf"\b({kind_pat})\b[^.,;!?]{{0,18}}?\bon\s+(?:its|the)\s+"
            rf"({dir_pat})(?:ern)?\s+(?:shore|bank|edge|side)\b", low):
        kind = _REGION_KINDS[m.group(1)]
        if any(r["name"] == m.group(1) for r in out):
            continue
        anchor = next((r for r in reversed(out) if r["kind"] == "water"), None)
        out.append({"kind": kind, "name": m.group(1),
                    "dir": _DIRS[m.group(2)], "shore_of": bool(anchor)})
    # dedupe by (kind, dir): "lake in the north ... the northern lake" is one
    seen, ded = set(), []
    for r in out:
        key = (r["kind"], r["dir"])
        if key in seen:
            continue
        seen.add(key)
        ded.append(r)
    return ded[:5]                        # a valley is not an atlas


def _rasterize_regions(regions: list[dict], grid_n: int, size_m: float,
                       seed: int, path: list[list[float]]) -> dict | None:
    """Region seeds -> per-cell (id, weight) on the heights grid. Blob
    boundaries are warped by value noise so nothing reads as a circle."""
    if not regions:
        return None
    rng = random.Random(seed * 17 + 3)
    half = size_m / 2.0

    def _pdist(x, z):
        return min(_seg_dist(x, z, *path[k], *path[k + 1])
                   for k in range(len(path) - 1))

    seeds = []
    prev_water = None
    for r in regions:
        ux, uz = r["dir"]
        if r.get("shore_of") and prev_water:
            # sit at the water blob's rim, on the stated side of it
            wx, wz, wrad = prev_water
            ax, az = wx + ux * wrad * 1.25, wz + uz * wrad * 1.25
        else:
            ax, az = ux * half * 0.55, uz * half * 0.55
        rad = _REGION_RADII.get(r["kind"], 0.3) * half
        # candidate seeds: water flees the mission path (a causeway through a
        # lake is a defect), a village hugs it (a village nobody passes is
        # scenery, not a place)
        best, best_score = (ax, az), None
        for _ in range(12):
            cx = max(-half * 0.8, min(half * 0.8,
                                      ax + rng.uniform(-0.16, 0.16) * half))
            cz = max(-half * 0.8, min(half * 0.8,
                                      az + rng.uniform(-0.16, 0.16) * half))
            d = _pdist(cx, cz)
            if r["kind"] == "water":
                score = d
            elif r["kind"] == "village":
                score = -abs(d - 14.0)    # near the path, not ON it
            else:
                score = 0 if best_score is None else best_score
            if best_score is None or score > best_score:
                best, best_score = (cx, cz), score
        seeds.append((best[0], best[1], rad, r["kind"]))
        if r["kind"] == "water":
            prev_water = (best[0], best[1], rad)

    wx_g = _value_noise_grid(rng, grid_n)
    wz_g = _value_noise_grid(rng, grid_n)
    grid, weights = [], []
    for i in range(grid_n):
        z = (i / (grid_n - 1) - 0.5) * size_m
        for j in range(grid_n):
            x = (j / (grid_n - 1) - 0.5) * size_m
            # domain warp: ±14% of half, enough to break every circle
            px = x + (wx_g[i][j] - 0.5) * 0.28 * half
            pz = z + (wz_g[i][j] - 0.5) * 0.28 * half
            bid, bw = -1, 0.0
            for si, (sx, sz, rad, _k) in enumerate(seeds):
                t = 1.0 - math.hypot(px - sx, pz - sz) / rad
                if t <= 0.04:
                    continue
                w = min(1.0, t * 1.4)
                w = w * w * (3 - 2 * w)   # smoothstep falloff
                if w > bw:
                    bid, bw = si, w
            grid.append(bid)
            weights.append(round(bw, 2))
    return {"grid": grid,
            "w": weights,
            "palette": [{"kind": k, "x": round(sx, 1), "z": round(sz, 1),
                         "r": round(rad, 1)}
                        for (sx, sz, rad, k) in seeds]}


def _cell_kind(raster: dict, grid_n: int, size_m: float,
               x: float, z: float) -> str | None:
    """Region kind at a world position, or None outside every region."""
    j = max(0, min(grid_n - 1, int((x / size_m + 0.5) * (grid_n - 1) + 0.5)))
    i = max(0, min(grid_n - 1, int((z / size_m + 0.5) * (grid_n - 1) + 0.5)))
    rid = raster["grid"][i * grid_n + j]
    return None if rid < 0 else raster["palette"][rid]["kind"]


def _archetype_height(kind: str, x: float, z: float, base: float,
                      amp: float, half: float, rng_seed: int) -> float:
    """The LANDFORM, applied before regions and before the path corridor.

    Every world used to be the same gently-rolling field: value noise times a
    small amplitude. Colour and silhouette varied; the shape of the ground
    never did. Each archetype here answers "what KIND of place is this" in
    the one term that reads from every camera angle.

    The corridor flattening downstream always has the last word, so even a
    canyon floor or an island chain stays walkable along the mission path.
    """
    import math as _m
    if kind == "plain" or not kind:
        return base
    # AMPLITUDE IS CAPPED FOR LANDFORMS (2026-08-30). amp is already boosted
    # by setting keywords, and a canyon prompt boosted it far enough that the
    # first built gorge came out 62m deep — walls that fill the frame from the
    # floor and read as a corridor, not a canyon. Landform relief is dramatic
    # by construction, so it does not also need the keyword boost stacked on
    # top; cap the term the archetype multiplies.
    # base arrives already multiplied by the CALLER's amplitude, so capping
    # amp alone leaves the two out of step — peaks read (base/amp)**1.9 and
    # blew up to a 121m span. Scale both by the same factor so the landform
    # keeps its proportions and only its size is bounded.
    amp0 = max(amp, 1e-6)
    amp = min(amp, 3.2)
    base = base * (amp / amp0)
    r = _m.hypot(x, z) / max(half, 1e-6)          # 0 centre .. 1 edge
    a = _m.atan2(z, x)
    if kind == "canyon":
        # high tableland split by a winding gorge; the gorge is the world
        wind = _m.sin(z / max(half, 1) * 2.4 + rng_seed % 7) * half * 0.22
        d = abs(x - wind) / max(half * 0.20, 1e-6)
        floor_t = max(0.0, 1.0 - d * d)           # 1 in the gorge, 0 on the rim
        rim = amp * 4.5 + base * 1.4
        return rim * (1.0 - floor_t) - 1.2 * floor_t
    if kind == "mesa":
        # stepped plateaus: quantise the noise so tops are flat and the
        # transitions are cliffs rather than slopes
        steps = 4.0
        q = _m.floor((base / max(amp, 1e-6) * 0.5 + 0.5) * steps) / steps
        return q * amp * 5.0
    if kind == "dunes":
        # long parallel ridges running one way, softened by the base noise
        ridge = _m.sin((x * 0.055) + (z * 0.017) + rng_seed % 5)
        return ridge * amp * 2.6 + base * 0.45
    if kind == "basin":
        # a bowl: low, sheltered centre inside a raised rim
        return base * 0.5 + (r ** 2.2) * amp * 6.0 - amp * 0.8
    if kind == "peaks":
        # alpine — the same noise pushed through a sharpening curve so
        # summits are pointed and valleys are deep
        sgn = 1.0 if base >= 0 else -1.0
        return sgn * ((abs(base) / max(amp, 1e-6)) ** 1.9) * amp * 4.2
    if kind == "volcano":
        # a lava field on a volcano's flank: blocky aa and ropy pahoehoe,
        # hummocks a person climbs over, never a smooth lawn. The channels
        # the lava runs in are cut by build_level, which knows the route.
        ridge = abs(_m.sin(x * 0.09 + rng_seed % 5 + _m.sin(z * 0.05) * 1.7)
                    * _m.cos(z * 0.08 - rng_seed % 3 + _m.sin(x * 0.04)))
        return base * 0.7 + ridge * amp * 0.9
    if kind == "archipelago":
        # sea level is the default state; islands are what rises out of it
        blob = _m.sin(x * 0.021 + rng_seed % 3) * _m.cos(z * 0.019 - rng_seed % 4)
        land = base * 0.8 + blob * amp * 3.2
        return land - amp * 1.4                   # most of the map falls below 0
    return base


def _aloft_noise(seed: int):
    """Smooth value noise on a seeded lattice, -1..1, for landforms seen from the air."""
    import math as _m
    r = random.Random(seed * 7919 + 17)
    P = list(range(256))
    r.shuffle(P)
    P += P

    def n(x: float, z: float) -> float:
        xi, zi = _m.floor(x), _m.floor(z)
        xf, zf = x - xi, z - zi
        xi, zi = int(xi) & 255, int(zi) & 255

        def h(a: int, b: int) -> float:
            return P[(P[a & 255] + b) & 511] / 127.5 - 1.0
        u, v = xf * xf * (3 - 2 * xf), zf * zf * (3 - 2 * zf)
        A, B, C, D = h(xi, zi), h(xi + 1, zi), h(xi, zi + 1), h(xi + 1, zi + 1)
        return A + (B - A) * u + (C - A) * v + (A - B - C + D) * u * v
    return n


def _aloft_height(noise, x: float, z: float, relief: str) -> float:
    """COUNTRY SEEN FROM A COCKPIT (2026-10-24). "a mail plane pilot flying over
    the snowy peaks of the andes" flew a 900 m world whose ground rose ten metres:
    a forest floor with the ranges standing only at the rim, so the plane flew
    over nothing it had to clear. From the air a mountain range is ridged noise at
    the kilometre scale: sharp crests, gullies between, cols to fly through. Alpine
    country stands to about 150 m; other country rolls in hills of 30 to 40, and
    a prairie under a crop duster lies almost flat, a few metres of swell."""
    s, a, f = 0.0, 1.0, 1.0 / 210.0
    for o in range(5):
        k = 1.0 - abs(noise(x * f + o * 17.3, z * f - o * 9.1))
        s += k * k * a
        a *= 0.48
        f *= 2.1
    s /= 1.9                                          # ~0 in the gullies .. ~1 on a crest
    if relief == "alpine":
        lift = 0.55 + 0.45 * noise(x / 520.0 + 4.1, z / 520.0 - 2.7)   # some massifs stand taller than others
        return (s ** 1.6) * 260.0 * lift + 4.0
    if relief == "plains":
        return (s ** 1.3) * 6.0 + noise(x / 140.0, z / 140.0) * 1.5
    return (s ** 1.3) * 38.0 + noise(x / 90.0, z / 90.0) * 4.0


LEDGE_STEP, LEDGE_LEN, LEDGE_HALF, GLACIER_Y = 1.6, 8.0, 6.0, -22.0   # a step under the climb's reach (1.7 m), jump or no jump


def _ledge_height(x: float, z: float, goal: list[float], goal_r: float, noise) -> float:
    """CLIFF LEDGES OVER A GLACIER (2026-10-25). "a mountain goat leaping between cliff
    ledges above a glacier" walked a sandy wood: the peaks landform is a few metres of
    relief. Here the route is a band of rock shelves climbing toward the goal, each a
    leap and a scramble above the last; on the uphill side the cliff stands sheer, on
    the other the band breaks off and drops twenty metres to the ice. u runs along the
    route, s across it (the glacier lies on +s)."""
    import math as _m
    ux, uz = goal[0] / max(goal_r, 1e-6), goal[1] / max(goal_r, 1e-6)
    u = x * ux + z * uz
    s = -x * uz + z * ux
    k = max(0, min(int(_m.floor(max(u, 0.0) / LEDGE_LEN)), int(goal_r / LEDGE_LEN)))
    base = k * LEDGE_STEP + noise(u * 0.4, s * 0.4) * 0.12
    wob = noise(u / 23.0 + 3.1, 0.7) * 2.2                     # the cliff line wanders
    if s < -LEDGE_HALF + wob:                                   # the wall above
        up = -s - LEDGE_HALF + wob
        return base + min(16.0, up * 3.2) + noise(u / 6.0, s / 6.0) * 1.6 * min(1.0, up / 3.0)
    if s > LEDGE_HALF + wob * 0.5:                              # the edge, then the drop to the ice
        t = min(1.0, (s - LEDGE_HALF - wob * 0.5) / 4.5)
        t = t * t * (3 - 2 * t)
        ice = GLACIER_Y + noise(x / 30.0, z / 30.0) * 1.2
        return base + (ice - base) * t
    return base


def _berg_height(kind: str, x: float, z: float, d: float, goal: list[float], goal_r: float,
                 seed: int, n1: float, n2: float, corridor: float) -> float:
    """AN ICEBERG HAS A TOP AND A SIDE (2026-12-19). The iceberg of the round before was a
    flat white island with a beach. An iceberg ("berg") is a block of ice standing in deep
    water: the hero starts on its high end, the ice falls toward the far end where it comes
    down near the water, a pinnacle stands behind the start, and all round the edge is a
    sheer wall into the sea with no shore. Pack ice ("floes") is many flat floes a step
    above the water with dark leads of open water between them; the way across is whole.
    d is the distance to the route."""
    import math as _m
    ux, uz = goal[0] / max(goal_r, 1e-6), goal[1] / max(goal_r, 1e-6)
    u = (x * ux + z * uz) / max(goal_r, 1e-6)
    sq = -x * uz + z * ux
    SEA = -6.0
    if kind == "floes":
        W = 46.0 + 9.0 * _m.sin(u * 5.0 + seed % 7) + 5.0 * (n1 - 0.5)
        if d > W:
            return SEA
        # jittered cells sixteen metres across: a lead runs where two floes meet
        C = 16.0
        cx, cz = _m.floor(x / C), _m.floor(z / C)
        f1 = f2 = 1e9
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                gx, gz = int(cx + a), int(cz + b)
                hh = (gx * 73856093) ^ (gz * 19349663) ^ (seed * 83492791)
                jx = ((hh & 1023) / 1023.0) * 0.7 + 0.15
                jz = (((hh >> 10) & 1023) / 1023.0) * 0.7 + 0.15
                dd = _m.hypot(x - (gx + jx) * C, z - (gz + jz) * C)
                if dd < f1:
                    f1, f2 = dd, f1
                elif dd < f2:
                    f2 = dd
        gap = (f2 - f1) * 0.5                       # metres to the nearest floe edge
        top = 0.55 + 0.18 * (n2 - 0.5)
        if d < corridor * 1.4 or gap > 1.5:
            edge = min(1.0, (W - d) / 1.5)
            return SEA + (top - SEA) * edge * edge * (3 - 2 * edge)
        # a lead about two metres wide, its sides sheer. Its floor is a shelf of ice knee-deep under the
        # water: a seal that slips in swims, and a walker wades across and climbs out the other side
        t = max(0.0, gap - 0.9) / 0.6
        edge = min(1.0, (W - d) / 1.5)
        lead = SEA + (-0.5 - SEA) * edge * edge * (3 - 2 * edge)
        return lead + (top - lead) * t * t * (3 - 2 * t)
    W = 21.0 + 6.0 * _m.sin(u * 6.3 + seed % 5) * _m.cos(sq * 0.07 + seed % 3) + 5.0 * (n1 - 0.5)
    inside = W - d
    if inside <= 0.0:
        return SEA
    t = max(0.0, min(1.0, (u - 0.12) / 0.8))
    top = 1.3 + 10.0 * (1.0 - t * t * (3 - 2 * t))
    if d > corridor:
        # off the way the ice stands in broad steps, the way a berg's top is broken
        k = min(1.0, (d - corridor) / 4.0)
        top += k * (_m.floor(n1 * 4.0) * 0.55 - 0.5 + (n2 - 0.5) * 0.5)
    # the pinnacle behind the start
    pr = _m.hypot(x - (-ux * 7.0 - uz * 9.0), z - (-uz * 7.0 + ux * 9.0))
    if pr < 9.0:
        q = 1.0 - pr / 9.0
        top += 13.0 * q ** 1.4
    wall = min(1.0, inside / 1.6)
    return SEA + (max(top, 0.9) - SEA) * wall * wall * (3 - 2 * wall)


def _fjord_height(x: float, z: float, base: float, goal: list[float],
                  goal_r: float, seed: int) -> float:
    """A FJORD IS SEA BETWEEN WALLS (2026-10-11). "a viking rows a longship up
    a misty norwegian fjord" was built as an archipelago: low green islands in
    a lake. A fjord is one long arm of the sea running from behind the spawn to
    its head below the village, a grass shelf along the near shore that the
    route walks, and rock rising sheer on both sides to fifty metres and more.
    u runs along the fjord toward the goal, s across it; the water lies on +s.
    """
    import math as _m
    def ss(t: float) -> float:
        t = max(0.0, min(1.0, t))
        return t * t * (3 - 2 * t)
    ux, uz = goal[0] / max(goal_r, 1e-6), goal[1] / max(goal_r, 1e-6)
    u = x * ux + z * uz
    s = -x * uz + z * ux
    rock = base * 2.2 + _m.sin(u * 0.11 + seed % 7) * 3.0 + _m.sin(u * 0.043 - s * 0.05) * 5.0
    head = goal_r - 22.0
    # near shore: the shelf widens round the head, where the village stands
    shelf = 11.0 + 26.0 * ss((u - (goal_r - 50.0)) / 30.0)
    # the water: from behind the spawn to the head, its far shore wandering
    wob = _m.sin(u * 0.031 + seed % 5) * 7.0 + _m.sin(u * 0.087) * 2.5
    open_w = ss((head - u) / 18.0)                   # 1 open water .. 0 past the head
    far = 7.0 + (52.0 + wob) * open_w                # the far shore's distance across
    if s < -shelf:                                   # the near wall
        return 0.6 + (46.0 + rock) * ss((-shelf - s) / 13.0)
    if s < 6.0:                                      # the shelf the track walks
        h = 0.5 + base * 0.25
    elif s < far:                                    # beach, then the deep water
        h = -4.2 * ss((s - 6.0) / 4.0) * ss((far - s) / 4.0) + 0.5 * (1 - ss((s - 6.0) / 4.0))
    else:                                            # the far wall
        h = 0.4 + (58.0 + rock) * ss((s - far - 2.0) / 15.0)
    # the head wall closes the fjord behind the village
    if u > goal_r + 34.0:
        h = max(h, 0.6 + (50.0 + rock) * ss((u - goal_r - 34.0) / 16.0))
    return h


def _coast_height(x: float, z: float, base: float, goal: list[float],
                  goal_r: float, seed: int, harbor: bool = False) -> float:
    """A BEACH IS A COAST (2026-10-11). "a lifeguard rescues three swimmers at
    a crowded summer beach" was a plain of acacias with the sea a far line.
    The route walks the top of a sand beach; the sand runs down into the sea
    on +s, shallow for twenty metres and then deep, and behind the beach the
    ground rises through low dunes to grass. u runs along the coast."""
    import math as _m
    def ss(t: float) -> float:
        t = max(0.0, min(1.0, t))
        return t * t * (3 - 2 * t)
    ux, uz = goal[0] / max(goal_r, 1e-6), goal[1] / max(goal_r, 1e-6)
    u = x * ux + z * uz
    s = -x * uz + z * ux
    if harbor:
        # A HARBOUR HAS A QUAY (2026-10-11): a straight stone edge at s = 6, the
        # quayside flat a metre over the water, deep water at its foot for the
        # boats; behind it the ground climbs gently to the town
        if s > 6.0:
            return -3.6
        return 1.1 + max(0.0, (-s - 26.0)) * 0.08 + base * 0.15 * ss((-s - 22.0) / 10.0)
    shore = 9.0 + _m.sin(u * 0.045 + seed % 5) * 3.0           # the waterline wanders a little
    if s > shore:                                               # the sea: a gentle shelf, then the drop
        d = s - shore
        return -0.1 - 1.3 * ss(d / 18.0) - 3.5 * ss((d - 22.0) / 30.0)
    if s > -14.0:                                               # the beach, falling gently to the water
        return 0.55 * (shore - s) / (shore + 14.0) + 0.05
    # behind it the dunes and then the grass
    return 0.6 + (base * 0.6 + 1.6 + _m.sin(u * 0.13) * 0.6) * ss((-14.0 - s) / 16.0)


def _apply_terrain_form(h: list[float], n: int, form: str, amp: float) -> list[float]:
    """The SHAPE of the ground, as an art-direction decision.

    Every world this engine has ever made was value-noise heightfield: the
    same gently-rolling ground under seventeen different colour grades, which
    is most of why the third-person styles all rhyme with each other however
    much the props and palette differ. Landform (archetype) answers "what kind
    of place"; this answers "what is it MADE of" — folded planes, rounded clay,
    faceted rock, or nature.

    Applied to the finished height field so it composes with archetype rather
    than competing with it. The path corridor is flattened downstream either
    way, so a stepped or terraced world stays walkable.
    """
    if form in ("natural", "", None) or not h:
        return h
    if form == "stepped":
        # folded paper / cut card / terraces: quantise to a handful of planes
        step = max(amp * 0.55, 0.35)
        return [round(round(v / step) * step, 3) for v in h]
    if form == "smooth":
        # clay and watercolour: rounded forms, no sharp noise. One 3x3 box
        # blur is enough to kill the high frequency and keep the silhouette.
        cur = list(h)
        for _pass in range(3):          # one pass barely moved it; three reads
            nxt = list(cur)             # as modelled clay rather than as noise
            for i in range(n):
                for j in range(n):
                    acc = c = 0.0
                    for di in (-1, 0, 1):
                        for dj in (-1, 0, 1):
                            ii, jj = i + di, j + dj
                            if 0 <= ii < n and 0 <= jj < n:
                                acc += cur[ii * n + jj]; c += 1
                    nxt[i * n + j] = round(acc / c, 3)
            cur = nxt
        return cur
    if form == "faceted":
        # low-poly: big flat facets. Average each 2x2 block so the mesh reads
        # as large planes even though the grid stays fine enough to collide on.
        out = list(h)
        for i in range(0, n - 1, 2):
            for j in range(0, n - 1, 2):
                q = [h[(i + a) * n + (j + b)] for a in (0, 1) for b in (0, 1)]
                m = round(sum(q) / 4.0, 3)
                for a in (0, 1):
                    for b in (0, 1):
                        out[(i + a) * n + (j + b)] = m
        return out
    return h


def _lava_channels(seed: int, half: float, goal: list[float]) -> list[dict]:
    """THE LAVA RUNS ACROSS THE WAY UP (2026-10-03). Three flows come down
    from the cone that stands past the goal, each crossing the line from the
    spawn to the goal a set way along it (three tenths, a little over half,
    four fifths) on a slant downhill, so every flow lies between the start and
    the summit and the route has to cross all three. The path corridor is
    flattened afterwards, which leaves a bridge of cooled crust where the
    route meets each flow. Crossing the line that far along also keeps the
    spawn and the goal on solid ground by construction: the first plan
    fanned the flows out from the goal side, and the middle one ran along the
    route, through the spawn and the shrine both."""
    import math as _m
    r = random.Random(seed * 7 + 91)       # its own stream: the rest of the level is unchanged
    gl = _m.hypot(goal[0], goal[1]) or 1.0
    ux, uz = goal[0] / gl, goal[1] / gl
    out = []
    for k, f in enumerate((0.3, 0.55, 0.8)):
        f += r.uniform(-0.04, 0.04)
        cx, cz = goal[0] * f, goal[1] * f
        # downhill is away from the cone (-u), turned 40 to 60 degrees off it,
        # alternately left and right, so the flows braid rather than run parallel
        ang = _m.radians(r.uniform(40, 60)) * (1 if k % 2 == 0 else -1)
        dx = -ux * _m.cos(ang) - (-uz) * _m.sin(ang)
        dz = -ux * _m.sin(ang) - uz * _m.cos(ang)
        nx, nz = -dz, dx
        L = half * 1.7
        amp = r.uniform(0.03, 0.06) * half
        fr, ph = r.uniform(1.5, 2.6), r.uniform(0, 6.28)
        pts = []
        for i in range(37):
            s = (i / 36 - 0.5) * 2 * L
            t = i / 36
            # the meander dies away where the flow crosses the route, so the
            # crossing stays where it was put
            m = _m.sin(t * _m.pi * fr + ph) * amp * min(1.0, abs(s) / (half * 0.35))
            pts.append([round(cx + dx * s + nx * m, 2), round(cz + dz * s + nz * m, 2)])
        out.append({"pts": pts, "w": round(r.uniform(2.4, 3.6), 2)})
    return out


LAVA_LEVEL = -0.45     # the lava's surface; a channel's floor lies at -1.4
RIVER_LEVEL = -0.5     # a river's surface; its bed lies at -1.7


def _river_course(seed: int, half: float, path: list[list[float]], creek: bool = False, near: bool = False) -> dict:
    """A RIVER RUNS BESIDE THE WAY (2026-10-17). "An explorer canoes down a
    jungle river" and "a scout follows the river back to camp" stood by a
    round lake: a river was only ever a water region. It is a channel now,
    carved the way the lava is, running beside the route a safe distance off
    its shoulder from one edge of the map to the other: the route's own
    bends, smoothed, pushed twenty to twenty-four metres to one side, and a slow
    meander of its own on top. Past the spawn and past the goal it carries
    on along the route's end directions to the map's edges.

    A CREEK CROSSES THE WAY (2026-10-27). "a kid splashes through a shallow
    creek catching frogs" stood beside a river six metres wide twenty metres
    off. A creek is narrow and shallow and it wanders: it meanders back and
    forth across the route, so the walk splashes through it again and again.

    A RIVER YOU FOLLOW IS IN SIGHT (2026-11-17). "a shepherd follows the river through an autumn
    valley" walked a meadow with the water twenty metres off behind the trees, and ended at a
    beacon. Followed, the river runs at the path's shoulder: its bank top a few metres from the way
    the whole walk (near=True), its own bends kept small so it does not swing away."""
    import math as _m
    r = random.Random(seed * 13 + 7)
    side = 1 if r.random() < 0.5 else -1
    off = r.uniform(20.0, 24.0)
    _w_near = r.uniform(4.5, 6.0) if near else None
    if near:
        off = _w_near * 1.1 + 8.0          # and its own small bends (+-3.2 m) never reach the path
    # the route, densely resampled, and each sample's left normal
    dense = []
    for k in range(len(path) - 1):
        (ax, az), (bx, bz) = path[k], path[k + 1]
        n = max(2, int(_m.hypot(bx - ax, bz - az) / 4.0))
        for i in range(n):
            t = i / n
            dense.append([ax + (bx - ax) * t, az + (bz - az) * t])
    dense.append(list(path[-1]))
    # extend both ends to past the map's edge
    for end in (0, -1):
        a, b = (dense[1], dense[0]) if end == 0 else (dense[-2], dense[-1])
        dx, dz = b[0] - a[0], b[1] - a[1]
        dl = _m.hypot(dx, dz) or 1.0
        dx, dz = dx / dl, dz / dl
        ext = [[b[0] + dx * s, b[1] + dz * s] for s in range(4, int(half * 2.2), 4)]
        dense = (ext[::-1] + dense) if end == 0 else (dense + ext)
    # smooth (the route's corners would kink the banks)
    for _ in range(6):
        dense = [dense[0]] + [[(dense[i - 1][0] + 2 * dense[i][0] + dense[i + 1][0]) / 4,
                               (dense[i - 1][1] + 2 * dense[i][1] + dense[i + 1][1]) / 4]
                              for i in range(1, len(dense) - 1)] + [dense[-1]]
    fr, ph = r.uniform(0.018, 0.03), r.uniform(0, 6.28)
    if creek:
        # crossings where the walk will meet them: a third of the way along the route and near its end
        _ext0 = len(range(4, int(half * 2.2), 4))
        _run0 = sum(_m.hypot(dense[i][0] - dense[i - 1][0], dense[i][1] - dense[i - 1][1]) for i in range(1, min(len(dense), _ext0 + 1)))
        _lr = max(30.0, sum(_m.hypot(path[k + 1][0] - path[k][0], path[k + 1][1] - path[k][1]) for k in range(len(path) - 1)))
        fr = _m.pi / max(24.0, _lr * 0.5)
        ph = -fr * (_run0 + _lr * 0.3)
    pts, run = [], 0.0
    for i, p in enumerate(dense):
        a, b = dense[max(0, i - 1)], dense[min(len(dense) - 1, i + 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]
        tl = _m.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl, tx / tl
        if i:
            run += _m.hypot(p[0] - dense[i - 1][0], p[1] - dense[i - 1][1])
        # (2026-11-09) and a creek wanders on a small scale too: bends every twenty metres or so, a metre and a
        # half each way, so its banks are not a canal's between the long sweeps that bring it across the way
        m = (_m.sin(run * fr + ph) * 8.0 + _m.sin(run * fr * 2.7 + 1.3) * 1.2
             + _m.sin(run * 0.29 + ph * 1.7 + 0.6) * 1.5 + _m.sin(run * 0.47 + ph * 0.6 + 2.1) * 0.7) if creek else off + (_m.sin(run * fr + ph) * 1.0 + _m.sin(run * 0.13 + ph * 1.3) * 1.6 + _m.sin(run * 0.31 + ph * 0.7) * 0.6 if near else _m.sin(run * fr + ph) * 3.0)
        q = [round(p[0] + nx * side * m, 2), round(p[1] + nz * side * m, 2)]
        if abs(q[0]) < half * 1.15 and abs(q[1]) < half * 1.15:
            pts.append(q)
    return {"pts": pts[::2] if len(pts) > 160 else pts, "w": round(r.uniform(1.7, 2.4) if creek else (_w_near or r.uniform(4.5, 6.5)), 2), "creek": creek,
            "near": near, "side": side}


def _stack_plan(seed: int, half: float, ang: float) -> dict:
    """A SEA STACK YOU CLIMB (2026-11-04). "a botanist climbs to the top of a sea stack in the fog"
    walked a flat sandbar to a flag on a beach, the stacks standing far off. A stack is a pillar of
    rock standing in the sea, joined to the shore by a spit the tide uncovers, and the only way up
    is a ledge winding round it, two turns from the rocks at its foot to the turf on top. The whole
    of it is one heightfield: each turn of the ledge is a bench cut into the rock, a sheer riser up
    to the next turn, and a rocky apron round the foot to land on if you come off."""
    R = min(24.0, half * 0.26)
    H = R * 1.1
    dist = half * 0.62
    cx, cz = math.cos(ang) * dist, math.sin(ang) * dist
    th0 = math.atan2(-cz, -cx)                       # the ledge starts on the side facing the shore
    spin = 1.0 if (seed % 2) else -1.0
    s = (seed % 97) * 0.13
    wob = lambda th: math.sin(3 * th + s) * R * 0.04 + math.sin(5 * th + 2 * s) * R * 0.025
    bench = 0.31 * R                                 # a turn of the ledge, wall to edge
    edge = lambda t: R * (1.0 - 0.62 * t)
    climb = lambda t: 1.2 + (H - 1.2) * t

    def height(x: float, z: float, rough: float) -> float | None:
        dx, dz = x - cx, z - cz
        r = math.hypot(dx, dz)
        if r > R + 12.0:
            return None
        th = math.atan2(dz, dx)
        rp = r + wob(th)
        a = ((th - th0) * spin) % (2 * math.pi)
        t0 = a / (4 * math.pi)                       # the first turn at this bearing
        t1 = t0 + 0.5                                # the second
        # each riser eased over a metre and a half: a hard step sampled on the grid came out a
        # staircase of square notches all round the rim
        ease = lambda e: (lambda u: u * u * (3 - 2 * u))(max(0.0, min(1.0, (e - rp) / 1.5 + 0.5)))
        d = rp - edge(t0)                            # the apron of fallen rock at the foot
        h = max(-3.0, min(climb(t0), 3.0 - max(d, 0.0))) + rough * 3.0
        h += (climb(t0) + rough - h) * ease(edge(t0))
        h += (climb(t1) + rough - h) * ease(edge(t1))
        h += (H + rough * 2.0 - h) * ease(edge(t1 + 0.5))   # the top: turf, not a table; the ledge runs out onto it
        return h

    # the way: from the start across the spit, round the ledge to the middle of the top
    path = [[0.0, 0.0]]
    t = 0.0
    while t < 1.0:
        th = th0 + spin * t * 4 * math.pi
        rc = edge(t) - bench * 0.5 - wob(th)
        path.append([round(cx + math.cos(th) * rc, 2), round(cz + math.sin(th) * rc, 2)])
        t += 1.0 / 28
    path.append([round(cx, 2), round(cz, 2)])
    return {"c": [cx, cz], "R": R, "H": H, "height": height, "path": path, "foot": path[1]}


def build_level(seed: int, size_m: float, n_objectives: int = 0,
                amplitude_m: float = 2.4, grid_n: int = 48,
                regions: list[dict] | None = None,
                archetype: str = "plain", terrain_form: str = "natural", sea: bool = False,
                fjord: bool = False, coast: bool = False, harbor: bool = False, slot: bool = False,
                river: bool = False, creek: bool = False, river_near: bool = False, layout: str = "route", aloft: bool = False, aloft_relief: str = "hills", ledges: bool = False,
                headland: bool = False, stack: bool = False, berg: str = "") -> dict:
    """Deterministic LevelPlan. Returns a JSON-safe dict for the runtime.

    sea (2026-10-06): a sea battle sails, it does not walk. The islands sit
    lower (open water is most of the map) and the route is a deep shipping
    lane, not a strip flattened to the waterline: at sea level the walking
    corridor came out as a beach running through the middle of the sea."""
    rng = random.Random(seed)
    if slot:
        # a two-metre crack needs a finer grid than a hillside: at 128 the
        # walls stood in two-metre facets (2026-10-14)
        grid_n = max(grid_n, 200)
    if aloft:
        grid_n = max(grid_n, 176)                    # a crest seen from the air is sharp, not a 7 m facet
    if ledges:
        grid_n = max(grid_n, int(size_m / 0.9))      # a ledge's riser is a step, not a ramp
    if stack:
        grid_n = max(grid_n, int(size_m / 0.9))      # a riser round a sea stack, the same
    if berg:
        grid_n = max(grid_n, int(size_m / 1.1))      # an ice cliff is sheer, and a lead between floes is two metres wide
        layout = "route"                             # the way runs the length of the ice

    # ── zones: spawn at origin; goal at a far edge; corridor between ────────
    half = size_m / 2.0
    ang = rng.uniform(0, 2 * math.pi)
    goal_r = half * rng.uniform(0.62, 0.80)
    goal = [math.cos(ang) * goal_r, math.sin(ang) * goal_r]

    # path: spawn -> two jittered midpoints -> goal (a walk, not a beeline)
    path = [[0.0, 0.0]]
    for f in (0.35, 0.68):
        mx, mz = goal[0] * f, goal[1] * f
        # jitter perpendicular to the spawn->goal axis
        px, pz = -goal[1] / max(goal_r, 1e-6), goal[0] / max(goal_r, 1e-6)
        j = rng.uniform(-0.22, 0.22) * goal_r
        if fjord or coast:
            j *= 0.15                                # the shore track runs along the water
        if slot:
            j *= 0.6                                 # a slot canyon winds, but within its walls
        path.append([mx + px * j, mz + pz * j])
    path.append(list(goal))
    corridor = 5.5                                   # flattened, prop-free (m)
    _stk = None
    if stack:
        _stk = _stack_plan(seed, half, ang)
        goal = list(_stk["c"])
        goal_r = math.hypot(goal[0], goal[1])
        path = _stk["path"]
        corridor = 2.2
        layout = "route"                             # the ledge is the shape
    # ── THE LAYOUT (2026-10-20, design.py) ──────────────────────────────────
    # The shape above was every game's. A designed game unfolds its own way:
    # a loop that brings you home, a hub with spokes to the places you go,
    # things scattered to be found, a climb on switchbacks. The route stays
    # for every shape another system owns (the planner only asks otherwise
    # for open walking worlds).
    _cps = None                                      # where the things to find lie, when the layout says
    _spokes = None                                   # a hub's spoke ends: where the rounds go
    lift = None                                      # the ascent's rising ground, f(x, z) -> metres
    if headland and coast and not harbor:
        # (2026-10-25) A HILL ABOVE THE TOWN: "a child flying a kite on a windy hill above a
        # seaside town" stood in a street grid on the flat. The journey's end is a grassy hill,
        # its crown stood back from the shore so the seaward side is a slope, not a bank; the
        # town on the low ground at its foot, the beach below. A lift, so the path climbs it
        _hR = max(34.0, goal_r * 0.95)
        _hux, _huz = goal[0] / max(goal_r, 1e-6), goal[1] / max(goal_r, 1e-6)
        _hcx, _hcz = goal[0] + _huz * _hR * 0.12, goal[1] - _hux * _hR * 0.12

        def lift(x: float, z: float) -> float:
            t = max(0.0, 1.0 - math.hypot(x - _hcx, z - _hcz) / _hR)
            sq = -x * _huz + z * _hux
            land = max(0.0, min(1.0, (13.0 - sq) / 16.0))
            return 14.0 * (t * t * (3 - 2 * t)) * (land * land * (3 - 2 * land))
    if layout == "loop" and not (fjord or coast or slot or sea or ledges):
        R0 = half * rng.uniform(0.5, 0.64)
        a0 = ang + rng.uniform(0.6, 0.9)
        n_wp = 6
        path = [[0.0, 0.0]]
        for k in range(n_wp):
            a = a0 + (k + 0.5) / n_wp * 2 * math.pi * 0.86
            rr = R0 * rng.uniform(0.82, 1.12)
            path.append([math.cos(a) * rr, math.sin(a) * rr])
        hr = half * 0.17                              # home: the goal is back where you set out
        goal = [math.cos(a0 - 0.5) * hr, math.sin(a0 - 0.5) * hr]
        path.append(list(goal))
        _cps = [path[1 + int((k + 0.5) * n_wp / max(1, n_objectives))] for k in range(n_objectives)] if n_objectives else []
    elif layout == "hub" and not (fjord or coast or slot or sea or ledges):
        n_sp = max(3, min(6, n_objectives or 3))
        b0 = rng.uniform(0, 2 * math.pi)
        ends = []
        for k in range(n_sp + 1):                      # one more spoke: where it ends
            a = b0 + k / (n_sp + 1) * 2 * math.pi + rng.uniform(-0.25, 0.25)
            rr = half * rng.uniform(0.42, 0.7)
            ends.append([math.cos(a) * rr, math.sin(a) * rr])
        goal = ends[-1]
        path = [[0.0, 0.0]]
        for e in ends[:-1]:
            path += [e, [0.0, 0.0]]
        path.append(list(goal))
        _cps = [ends[k % n_sp] for k in range(n_objectives)] if n_objectives else []
        _spokes = [[round(e[0], 2), round(e[1], 2)] for e in ends[:-1]]
    elif layout == "scatter" and not (fjord or coast or slot or sea or ledges):
        n_pt = max(3, n_objectives or 3)
        pts = []
        for _ in range(n_pt):
            for _try in range(60):
                a = rng.uniform(0, 2 * math.pi); rr = half * rng.uniform(0.28, 0.78)
                q = [math.cos(a) * rr, math.sin(a) * rr]
                if all(math.hypot(q[0] - o[0], q[1] - o[1]) > half * 0.42 for o in pts) and math.hypot(q[0] - goal[0], q[1] - goal[1]) > half * 0.3:
                    pts.append(q); break
        # the way between them is the walker's own: a tour, nearest first, with no trodden trail
        tour, cur, left = [[0.0, 0.0]], [0.0, 0.0], pts[:]
        while left:
            nxt = min(left, key=lambda q: math.hypot(q[0] - cur[0], q[1] - cur[1]))
            tour.append(nxt); left.remove(nxt); cur = nxt
        path = tour + [list(goal)]
        corridor = 3.5
        _cps = [pts[k % len(pts)] for k in range(n_objectives)] if n_objectives else []
    elif layout == "ascent" and not (fjord or coast or slot or sea or ledges):
        # switchbacks across the fall line, the land rising toward the goal
        ux, uz = goal[0] / max(goal_r, 1e-6), goal[1] / max(goal_r, 1e-6)
        px_, pz_ = -uz, ux
        path = [[0.0, 0.0]]
        for k, f in enumerate((0.18, 0.34, 0.5, 0.66, 0.82)):
            sd = (1 if k % 2 == 0 else -1) * goal_r * rng.uniform(0.24, 0.34)
            path.append([ux * goal_r * f + px_ * sd, uz * goal_r * f + pz_ * sd])
        path.append(list(goal))
        climb = 8.0 + amplitude_m * 2.4

        def lift(x, z, _ux=ux, _uz=uz, _gr=goal_r, _c=climb):
            t = max(0.0, min(1.0, (x * _ux + z * _uz) / _gr))
            t = max(0.0, (t - 0.1) / 0.9)
            return _c * t * t * (3 - 2 * t)
    elif layout == "descent" and not (fjord or coast or slot or sea or ledges):
        # (2026-10-29) A RUN DOWN A HILL: the start on the brow, the finish at the foot, the
        # course bending gently across the fall line the way a lane does. The fall is steepest
        # in the middle and eases out at both ends, so the start line is a level ledge to push
        # off from and the finish runs out on the flat
        ux, uz = goal[0] / max(goal_r, 1e-6), goal[1] / max(goal_r, 1e-6)
        px_, pz_ = -uz, ux
        # the whole fall of the land: the finish as far down as the map allows
        goal_r = half * 0.86
        goal = [ux * goal_r, uz * goal_r]
        path = [[0.0, 0.0]]
        for k, f in enumerate((0.25, 0.5, 0.75)):
            sd = (1 if k % 2 == 0 else -1) * goal_r * rng.uniform(0.06, 0.1)
            path.append([ux * goal_r * f + px_ * sd, uz * goal_r * f + pz_ * sd])
        path.append(list(goal))
        # a fall of one in four on average, one in three at its steepest: a steep village hill
        drop = 0.2 * goal_r + amplitude_m * 0.5

        def lift(x, z, _ux=ux, _uz=uz, _gr=goal_r, _d=drop):
            t = max(0.0, min(1.0, ((x * _ux + z * _uz) / _gr - 0.06) / 0.86))
            return _d * (1.0 - t * t * (3 - 2 * t))
    if slot:
        corridor = 1.6                               # the slot's floor is barely a body wide
    if ledges:
        path = [[0.0, 0.0], list(goal)]              # the ledges climb straight to the top
        _cps = None
        corridor = 3.0

    # ── terrain: hills, flattened along the corridor + zones ────────────────
    raster = _rasterize_regions(regions or [], grid_n, size_m, seed, path)
    _arch = archetype or "plain"
    has_water = bool(raster) and any(
        p["kind"] == "water" for p in raster["palette"])
    hgrid = _value_noise_grid(rng, grid_n)
    lava = _lava_channels(seed, half, goal) if _arch == "volcano" else []
    lava_segs = [(c["w"], c["pts"][k], c["pts"][k + 1])
                 for c in lava for k in range(len(c["pts"]) - 1)]
    riv = _river_course(seed, half, path, creek=creek, near=river_near and not creek) if (river and not lava and not slot and _arch != "cave") else None
    riv_segs = [(riv["pts"][k], riv["pts"][k + 1]) for k in range(len(riv["pts"]) - 1)] if riv else []
    heights: list[float] = []
    _anoise = _aloft_noise(seed) if (aloft or ledges) else None
    for i in range(grid_n):
        z = (i / (grid_n - 1) - 0.5) * size_m
        for j in range(grid_n):
            x = (j / (grid_n - 1) - 0.5) * size_m
            h = (hgrid[i][j] - 0.45) * 2.0 * amplitude_m
            h0 = h
            h = _archetype_height(archetype, x, z, h, amplitude_m, half, seed)
            if fjord:
                h = _fjord_height(x, z, h0, goal, goal_r, seed)
            elif coast:
                h = _coast_height(x, z, h0, goal, goal_r, seed, harbor)
            if sea:
                h -= amplitude_m * 1.1                # fewer, smaller islands
            if aloft:
                h = _aloft_height(_anoise, x, z, "alpine" if _arch == "peaks" else aloft_relief)
            if ledges:
                h = _ledge_height(x, z, goal, goal_r, _anoise)
            # MICRO-RELIEF (Phase 93): a second, higher-frequency octave —
            # real ground undulates at the metre scale, not only in big
            # hills. Mesh + collider share these heights, so feet/wheels
            # track the detail for free.
            i2, j2 = (i * 3) % grid_n, (j * 3) % grid_n
            h += (hgrid[i2][j2] - 0.5) * 0.5 * min(amplitude_m, 1.2)
            if coast and harbor:
                # a quay is laid level: the metre-scale bumps came up through the cobbles
                _sq = (-x * goal[1] + z * goal[0]) / max(goal_r, 1e-6)
                if _sq > -24.0:
                    h = _coast_height(x, z, h0, goal, goal_r, seed, True)
            # LAVA CHANNELS: a flat floor under the flow, a raised levee of
            # cooled rock along each bank (a real channel builds its own
            # walls), then the field again
            _ch = False
            if lava_segs:
                _best = 1e9
                for (_w, _a, _b) in lava_segs:
                    _d = _seg_dist(x, z, _a[0], _a[1], _b[0], _b[1]) - _w
                    if _d < _best:
                        _best = _d
                if _best < 4.0:
                    _ch = _best < 1.5
                    if _best < 0:
                        _cw = 1.0 + _best / 3.6           # 0 at the centre line .. 1 at the edge
                        h = -1.4 + 0.4 * max(0.0, _cw) ** 4
                    elif _best < 1.5:
                        _s = _best / 1.5
                        h = -1.0 + (h + 0.9 + 1.0) * (_s * _s * (3 - 2 * _s))
                    else:
                        _s = (_best - 1.5) / 2.5
                        h = (h + 0.9) + (-0.9) * (_s * _s * (3 - 2 * _s))
            # REGION MODULATION, before the corridor flattens the path: the
            # route must stay walkable whatever the layout asked for, so the
            # corridor always has the last word.
            if raster is not None:
                _rid = raster["grid"][i * grid_n + j]
                if _rid >= 0:
                    _w = raster["w"][i * grid_n + j]
                    _rk = raster["palette"][_rid]["kind"]
                    if _rk == "water":
                        # basin: sharpen the weight so the bed is flat and
                        # the shore is a real slope, not a 40m ramp
                        _wb = _w ** 0.65
                        h = h * (1 - _wb) + (-2.6) * _wb
                    elif _rk == "hill":
                        h += _w * max(3.4, amplitude_m * 1.6)
                    elif _rk == "rock":
                        h += _w * 1.6 + (hgrid[i2][j2] - 0.5) * _w * 1.8
                    elif _rk in ("village", "meadow"):
                        h *= (1 - _w * 0.75)
                if has_water and h < -0.35 and (
                        _rid < 0 or raster["palette"][_rid]["kind"] != "water"):
                    h = -0.35            # nothing but the lake dips below water
            # THE RIVER: a bed under the water, banks that slope up to the land
            # over four metres, and nothing else below its surface
            _cv = None                                   # a creek's carve, kept where the route crosses it
            if riv_segs and riv.get("creek"):
                # a creek: a shallow bed, knee deep at most, on gravel, its banks a step down over two metres
                _rd = min(_seg_dist(x, z, _a[0], _a[1], _b[0], _b[1]) for (_a, _b) in riv_segs) - riv["w"] * (0.85 + 0.3 * hgrid[i2][j2])
                if _rd < 0:
                    _c = min(1.0, -_rd / riv["w"])
                    h = RIVER_LEVEL - 0.06 - 0.42 * (_c * (2 - _c))
                    _cv = h
                elif _rd < 2.2:
                    _s = _rd / 2.2
                    _s = _s * _s * (3 - 2 * _s)
                    h = (RIVER_LEVEL - 0.06) + (max(h, RIVER_LEVEL + 0.35) - (RIVER_LEVEL - 0.06)) * _s
                    _cv = h
                else:
                    h = max(h, RIVER_LEVEL + 0.35)
            elif riv_segs:
                _rd = min(_seg_dist(x, z, _a[0], _a[1], _b[0], _b[1]) for (_a, _b) in riv_segs) - riv["w"] * (0.9 + 0.2 * hgrid[i2][j2])
                if _rd < 0:
                    _c = min(1.0, -_rd / riv["w"])           # 0 at the bank .. 1 mid-stream
                    h = RIVER_LEVEL - 0.25 - 0.95 * (_c * (2 - _c))
                elif _rd < 4.0:
                    _s = _rd / 4.0
                    _s = _s * _s * (3 - 2 * _s)
                    h = (RIVER_LEVEL - 0.25) + (max(h, RIVER_LEVEL + 0.3) - (RIVER_LEVEL - 0.25)) * _s
                else:
                    h = max(h, RIVER_LEVEL + 0.3)
            d = min(_seg_dist(x, z, *path[k], *path[k + 1]) for k in range(len(path) - 1))
            if _arch == "cave":
                # UNDERGROUND (2026-10-03): the route is a tunnel through rock
                # that opens into chambers where the hero starts and where the
                # goal waits; everywhere else the floor rises into walls that
                # meet the ceiling the runtime hangs over it (proc/cave.js).
                # The walls are the ground itself, so they are solid for free.
                wid = 10.0 + 6.0 * (hgrid[i2][j2] - 0.5)          # tunnel half-width, 7 to 13 m
                open_d = min(d - wid, math.hypot(x, z) - 17.0,
                             math.hypot(x - goal[0], z - goal[1]) - 18.0)
                if open_d > 0:
                    wall = min(1.0, open_d / 6.0)
                    wall = wall * wall * (3 - 2 * wall)
                    h = h * 0.3 + wall * (13.0 + 6.0 * hgrid[i][j]) + (hgrid[i2][j2] - 0.5) * 1.4 * wall
                else:
                    h *= 0.35                                      # a rubbly floor, not hills
            if slot:
                # A SLOT CANYON (2026-10-13): "a climber trapped in a remote desert
                # slot canyon" walked an open desert to an exit. A slot is a crack in
                # the sandstone: a floor two to four metres wide winding along the
                # route between walls thirty to forty metres high, open to a strip of
                # sky, widening into a small chamber where the hero starts and into
                # the open mouth of the canyon at the goal.
                wid = 1.2 + 0.9 * hgrid[i2][j2]                     # floor half-width, 1.2 to 2.1 m
                open_d = min(d - wid, math.hypot(x, z) - 4.5, math.hypot(x - goal[0], z - goal[1]) - 16.0)
                # the way out: toward the goal the walls fall away over twenty
                # metres and the slot opens onto open desert in full sun (2026-10-14)
                _along = (x * goal[0] + z * goal[1]) / max(goal_r, 1e-6)
                _mouth = min(1.0, max(0.0, (_along - (goal_r - 24.0)) / 20.0))
                if open_d > 0:
                    wall = min(1.0, open_d / 2.2)                    # sheer: the wall is up within two metres
                    wall = wall * wall * (3 - 2 * wall)
                    lip = (30.0 + 10.0 * hgrid[i][j]) * (1.0 - _mouth) ** 1.5 + 1.2 * _mouth
                    h = wall * lip + (hgrid[i2][j2] - 0.5) * 2.2 * wall + h * 0.15
                else:
                    h = h * 0.12 + (hgrid[i2][j2] - 0.5) * 0.25        # a sand and rubble floor
            d = min(d, math.hypot(x, z), math.hypot(x - goal[0], z - goal[1]))
            if slot or ledges:
                pass                                 # the slot's own floor and the ledges are their own walkable ground
            elif sea:
                if d < corridor * 3.0:               # a deep lane for the hulls
                    h = min(h, -3.5)
            elif coast and harbor:
                # (2026-10-21) a harbour's path is laid at the quay's own height: flattened to
                # zero it cut a lane a metre under the cobbles, and the postwoman and the town
                # walked waist-deep through the quayside
                _qh = _coast_height(x, z, h0, goal, goal_r, seed, True)
                if d < corridor:
                    h = _qh
                elif d < corridor * 2.2:
                    t = (d - corridor) / (corridor * 1.2)
                    h = _qh + (h - _qh) * t * t * (3 - 2 * t)
            elif aloft:
                # the route is a valley the plane follows, its floor a fifth of the
                # crests; the strip at the spawn and the field at the goal lie level
                dr = min(_seg_dist(x, z, *path[k], *path[k + 1]) for k in range(len(path) - 1))
                v = max(0.0, min(1.0, (dr - 20.0) / 80.0))
                h *= 0.3 + 0.7 * v * v * (3 - 2 * v)
                dp = min(math.hypot(x, z), math.hypot(x - goal[0], z - goal[1]))
                if dp < 32.0:
                    h = 0.0
                elif dp < 80.0:
                    t = (dp - 32.0) / 48.0
                    h *= t * t * (3 - 2 * t)
            elif _arch == "dunes" and _cv is None:
                # (2026-10-28) A ROUTE OVER THE DUNES: flattened to zero, the path cut a trench
                # through every ridge with sand walls at fifty degrees, and "a desert caravan
                # leads camels across the dunes" walked a slot with its camels on the walls. A
                # caravan crosses the dunes: the path keeps a third of their swell and eases back
                # into them over a broad shoulder
                if d < corridor:
                    h *= 0.3
                elif d < corridor * 5.0:
                    t = (d - corridor) / (corridor * 4.0)
                    h *= 0.3 + 0.7 * t * t * (3 - 2 * t)
            elif d < corridor:
                h = 0.0 if _cv is None else min(0.0, _cv)   # the creek runs on across the path
            elif d < corridor * 2.2:                 # smooth shoulder
                t = (d - corridor) / (corridor * 1.2)
                h *= t * t * (3 - 2 * t)
                if _cv is not None:
                    h = min(h, _cv)
            if lift is not None:
                h += lift(x, z)                      # the mountainside, the path cut into it
            edge = max(abs(x), abs(z)) / half        # settle flat at the walls
            if aloft:
                if edge > 0.86:                      # a range falls away over sixty metres, not a cliff at the wall
                    _e = (1.0 - edge) / 0.14
                    h *= _e * _e * (3 - 2 * _e)
            elif edge > 0.92 and _arch != "cave" and not fjord and not coast and not slot:   # (ledges settle too: the glacier rises to meet the land at the margin)   # a cave is walled to its edge, a fjord cut to it
                h *= max(0.0, (1.0 - edge) / 0.08)
            if lava_segs and not _ch:
                h = max(h, LAVA_LEVEL + 0.25)   # only a channel lies under the lava
            if berg:
                h = _berg_height(berg, x, z, d, goal, goal_r, seed, hgrid[i][j], hgrid[i2][j2], corridor)
            if _stk is not None:
                # the sea all round; the shore you start on; the spit out to the foot of the ledge
                _rgh = (hgrid[i2][j2] - 0.5) * 0.3
                _r0 = math.hypot(x, z)
                _ts = max(0.0, min(1.0, (30.0 - _r0) / 14.0))
                h = -3.0 + (4.1 + _rgh * 2.0 + 0.5 * (hgrid[i][j] - 0.45)) * _ts * _ts * (3 - 2 * _ts)
                _dc = _seg_dist(x, z, 0.0, 0.0, _stk["foot"][0], _stk["foot"][1])
                if _dc < 8.5:
                    _tc = max(0.0, min(1.0, (8.5 - _dc) / 5.5))
                    h = max(h, -3.0 + (3.95 + _rgh) * _tc * _tc * (3 - 2 * _tc))
                _sh = _stk["height"](x, z, _rgh)
                if _sh is not None:
                    h = max(h, _sh)
            heights.append(round(h, 3))

    heights = _apply_terrain_form(heights, grid_n, terrain_form, amplitude_m)

    # ── objectives along the route (progress-ordered, lateral jitter) ───────
    collect_points = []
    for k in range(0 if _cps is not None else n_objectives):
        f = (k + 1) / (n_objectives + 1)
        # position along the polyline at fraction f
        seg = min(int(f * (len(path) - 1)), len(path) - 2)
        t = f * (len(path) - 1) - seg
        x = path[seg][0] + (path[seg + 1][0] - path[seg][0]) * t
        z = path[seg][1] + (path[seg + 1][1] - path[seg][1]) * t
        px, pz = -(path[seg + 1][1] - path[seg][1]), (path[seg + 1][0] - path[seg][0])
        m = math.hypot(px, pz) or 1.0
        j = rng.uniform(-corridor * 0.5, corridor * 0.5)
        collect_points.append([round(x + px / m * j, 2), round(z + pz / m * j, 2)])
    if _cps is not None:
        collect_points = [[round(q[0], 2), round(q[1], 2)] for q in _cps]

    # ── landmarks: 2 scenic giants off the path ─────────────────────────────
    landmarks = []
    for _ in range(2):
        for _try in range(24):
            la = rng.uniform(0, 2 * math.pi)
            lr = half * rng.uniform(0.35, 0.75)
            lx, lz = math.cos(la) * lr, math.sin(la) * lr
            d = min(_seg_dist(lx, lz, *path[k], *path[k + 1]) for k in range(len(path) - 1))
            if raster is not None and _cell_kind(raster, grid_n, size_m, lx, lz) == "water":
                continue                  # a 30m tree in a lake is a defect
            if d > corridor * 2.0:
                landmarks.append([round(lx, 2), round(lz, 2), round(rng.uniform(2.2, 3.2), 2)])
                break

    # ── POINTS OF INTEREST (moon plan 2.1): 3-5 templated micro-locations
    # off the mission path — a ruined tower, a campsite, a shrine, a stone
    # circle, a lumber camp. Each is a prop cluster + a reward spot. This is
    # what makes open worlds read as DESIGNED: players route POI to POI.
    _POI_KINDS = ["ruin", "camp", "shrine", "circle", "lumber"]
    pois = []
    for _pk in range(rng.randint(3, 5)):
        for _try in range(30):
            pa = rng.uniform(0, 2 * math.pi)
            pr = half * rng.uniform(0.30, 0.78)
            px2, pz2 = math.cos(pa) * pr, math.sin(pa) * pr
            d = min(_seg_dist(px2, pz2, *path[k], *path[k + 1])
                    for k in range(len(path) - 1))
            far_others = all(math.hypot(px2 - q["x"], pz2 - q["z"]) > 18
                             for q in pois)
            if raster is not None and _cell_kind(raster, grid_n, size_m, px2, pz2) == "water":
                continue
            if d > corridor * 1.8 and far_others:
                pois.append({"kind": rng.choice(_POI_KINDS),
                             "x": round(px2, 2), "z": round(pz2, 2),
                             "rot": round(rng.uniform(0, 6.28), 2)})
                break
    if raster is not None:
        for pal in raster["palette"]:
            if pal["kind"] == "village":
                # the flattened clearing gets its settlement — prepended so
                # the camp props cluster at the village heart, not randomly
                pois.insert(0, {"kind": "camp", "x": pal["x"], "z": pal["z"],
                                "rot": round(rng.uniform(0, 6.28), 2)})
    out_level = {
        "layout": layout if (lift is not None or _cps is not None or _spokes is not None) else "route",
        "spokes": _spokes or [],
        "pois": pois,
        "grid_n": grid_n, "size_m": size_m, "amplitude_m": amplitude_m,
        "heights": heights,                    # row-major, z rows then x cols
        "path": [[round(a, 2), round(b, 2)] for a, b in path],
        "corridor_m": corridor,
        **({"berg": berg} if berg else {}),
        **({"ledges": {"step": LEDGE_STEP, "len": LEDGE_LEN, "half": LEDGE_HALF, "glacier": GLACIER_Y}} if ledges else {}),
        "goal": [round(goal[0], 2), round(goal[1], 2)],
        "collect_points": collect_points,
        "landmarks": landmarks,                # [x, z, scale]
    }
    if _stk is not None:
        out_level["landmarks"] = []
        out_level["pois"] = []
        out_level["stack"] = {"c": [round(_stk["c"][0], 2), round(_stk["c"][1], 2)], "r": round(_stk["R"], 2), "h": round(_stk["H"], 2)}
    if slot:
        # the slot is all rock off the route: no giant tree, no campsite up on the walls
        out_level["landmarks"] = []
        out_level["pois"] = []
        out_level["slot"] = {"floor_half": 1.6, "wall": 35.0}
    if _arch == "cave":
        out_level["cave"] = {"ceiling": 11.0}     # the roof's mean height over the floor (m)
        # no thirty-metre landmark tree and no campsite: off the route is rock
        out_level["landmarks"] = []
        out_level["pois"] = []
    if coast:
        gl = math.hypot(goal[0], goal[1]) or 1.0
        out_level["coast"] = {"axis": [round(goal[0] / gl, 3), round(goal[1] / gl, 3)], "sea_s": 6.0 if harbor else 9.0, "harbor": bool(harbor)}
        out_level["pois"] = [q for q in out_level["pois"] if (-q["x"] * goal[1] + q["z"] * goal[0]) / gl < -24]
        out_level["landmarks"] = []
    if fjord:
        # the walls are sheer rock and the rest is sea: a thirty-metre tree or
        # a campsite placed at random lands on a cliff face or in the water
        out_level["landmarks"] = []
        out_level["pois"] = []
        gl = math.hypot(goal[0], goal[1]) or 1.0
        out_level["fjord"] = {"axis": [round(goal[0] / gl, 3), round(goal[1] / gl, 3)], "head": round(gl - 22.0, 1)}
    if lava:
        gl = math.hypot(goal[0], goal[1]) or 1.0
        out_level["lava"] = {"level": LAVA_LEVEL, "channels": lava,
                             # the cone stands past the goal, beyond the playfield
                             "cone_dir": [round(goal[0] / gl, 3), round(goal[1] / gl, 3)]}
    if riv:
        out_level["river"] = {"level": RIVER_LEVEL, "w": riv["w"], "pts": riv["pts"], "creek": bool(riv.get("creek")),
                              "near": bool(riv.get("near")), "side": riv.get("side", 1)}
    if raster is not None:
        out_level["regions"] = raster
        out_level["regions_src"] = regions     # edits re-parse from here
        if has_water:
            out_level["water_suggest"] = -0.8  # lake level; bed is at -2.6
    return out_level


def landmark_spots(seed: int, size_m: float) -> list[list[float]]:
    """Video-side flow-back: the SAME landmark placement for set dressing."""
    return build_level(seed, size_m)["landmarks"]


# ── REAL CITIES (shared with the video pipeline's OSM system) ────────────────
_CITY_ALIASES = {
    "new york": "new_york", "manhattan": "new_york", "nyc": "new_york",
    "london": "london", "tokyo": "tokyo", "paris": "paris",
    "chicago": "chicago", "san francisco": "san_francisco", "sf ": "san_francisco",
}


def detect_place(prompt: str) -> str | None:
    t = (prompt or "").lower()
    for alias, key in _CITY_ALIASES.items():
        if alias in t:
            return key
    return None


def _road_route(roads: list[dict], half: float) -> list[list[float]] | None:
    """Longest drivable route through the road graph, starting from the point
    nearest the city center. Dijkstra over snapped polyline nodes; the race
    path (and every vehicle NPC) follows REAL streets, not a random walk."""
    key = lambda p: (round(p[0] / 3.0), round(p[1] / 3.0))
    adj: dict = {}
    coord: dict = {}
    for r in roads:
        pts = r["pts"]
        for a, b in zip(pts, pts[1:]):
            ka, kb = key(a), key(b)
            if ka == kb:
                continue
            coord.setdefault(ka, a)
            coord.setdefault(kb, b)
            d = math.hypot(b[0] - a[0], b[1] - a[1])
            adj.setdefault(ka, []).append((kb, d))
            adj.setdefault(kb, []).append((ka, d))
    if not adj:
        return None
    start = min(coord, key=lambda k: coord[k][0] ** 2 + coord[k][1] ** 2)
    import heapq
    dist = {start: 0.0}
    prev: dict = {}
    pq = [(0.0, start)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, 1e18):
            continue
        for v, w in adj.get(u, []):
            nd = d + w
            if nd < dist.get(v, 1e18):
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))
    # farthest reachable node, capped so the route fits the world
    target_len = half * 1.5
    end = max(dist, key=lambda k: min(dist[k], target_len))
    chain = [end]
    while chain[-1] != start:
        chain.append(prev[chain[-1]])
    chain.reverse()
    route, acc = [list(coord[start])], 0.0
    for k in chain[1:]:
        p = coord[k]
        acc += math.hypot(p[0] - route[-1][0], p[1] - route[-1][1])
        route.append([p[0], p[1]])
        if acc >= target_len:
            break
    if acc < 40.0:                       # too short to race — keep procedural path
        return None
    # resample to ~10m spacing (waypoint AI cuts corners on sparse polylines),
    # capped at 40 points (runtime pathDist cost)
    dense = [route[0]]
    for a, b in zip(route, route[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        for k in range(1, int(seg // 10) + 1):
            t = k * 10 / seg
            dense.append([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t])
        dense.append(list(b))
    step = max(1, len(dense) // 40)
    thinned = dense[::step]
    if thinned[-1] != dense[-1]:
        thinned.append(dense[-1])
    return [[round(x, 1), round(z, 1)] for x, z in thinned]


def build_osm_city(place: str, size_m: float, max_buildings: int = 500) -> dict | None:
    """Real building footprints + roads for `place` (video pipeline's OSM
    fetch/parse, shared cache). The whole district is SHIFTED so the road
    route starts at the player spawn (origin). Returns None on any failure —
    the procedural city recipe stays the fallback."""
    try:
        from pathlib import Path
        from app.orchestrator import osm_city
        center = osm_city.CITY_CENTERS.get(place)
        if not center:
            return None
        cache = Path(__file__).resolve().parents[2] / "renders" / "_osm_cache" / f"{place}_{int(size_m)}.osm"
        cache.parent.mkdir(parents=True, exist_ok=True)
        bb = osm_city.make_bbox(*center, radius_m=size_m / 2.0)
        # RESILIENCE (2026-07-29 Tokyo report): Overpass hiccups are common —
        # one retry after a beat before giving up on the real city
        try:
            osm_city.fetch_osm(*bb, cache_path=cache)
        except Exception:
            import time as _t
            _t.sleep(3)
            try:
                osm_city.fetch_osm(*bb, cache_path=cache)
            except Exception:
                # r15 CACHE FALLBACK (Tokyo report): a different world size
                # misses the size-keyed cache and a live Overpass failure
                # then silently dropped the REAL city. Any cached scan of
                # this place beats the procedural fallback — use the
                # largest one we have.
                others = sorted(cache.parent.glob(f"{place}_*.osm"),
                                key=lambda p: p.stat().st_size, reverse=True)
                if not others:
                    raise
                cache = others[0]
        data = osm_city.parse_osm(cache)
        half = size_m / 2.0
        blds = []
        for b in data.get("buildings", []):
            pts = [(round(float(x), 1), round(float(y), 1)) for x, y in b["footprint"]]
            if not pts:
                continue
            cx = sum(p[0] for p in pts) / len(pts)
            cz = sum(p[1] for p in pts) / len(pts)
            if abs(cx) > half or abs(cz) > half:
                continue
            blds.append({"pts": pts, "h": round(float(b.get("height", 9.0)), 1),
                         "use": str(b.get("use") or "")[:24],
                         "d": cx * cx + cz * cz})
        blds.sort(key=lambda b: b["d"])
        for b in blds:
            b.pop("d", None)
        roads = []
        for r in data.get("roads", [])[:120]:
            pts = [(round(float(x), 1), round(float(y), 1)) for x, y in r.get("path", [])]
            if len(pts) >= 2:
                roads.append({"pts": pts, "w": round(float(r.get("width", 7.0)), 1)})
        if len(blds) < 10:
            return None

        return _finish_city(place, blds, roads, half, max_buildings)
    except Exception:
        return None

def build_interior(seed: int, kind: str = "castle") -> dict:
    """Room-plan for INTERIOR levels (Phase 95): a hall plus side chambers,
    doorway gaps, furniture placements and torch lights — the geometry the
    runtime turns into textured walls with colliders. Deterministic per seed.

    kind: castle | house | dungeon — picks wall/floor texture + furniture mix.
    """
    import random as _random
    rng = _random.Random(seed * 31 + 7)
    # A LIGHTHOUSE IS A STAIR (2026-10-25): "a lighthouse keeper climbing the stairs in a storm to
    # relight the lamp" stepped through the door into a castle's great hall forty metres long, in a
    # tower six across. Inside a lighthouse is one round room and a stair winding up its wall to
    # the lamp; the runtime builds the tower from these numbers
    if kind == "lighthouse":
        return {"kind": "lighthouse", "wall_h": 22.0, "wall_t": 0.3, "pillars": [], "floors": 1,
                "rooms": [[0.0, 0.0, 5.8, 5.8]], "walls": [], "furniture": [], "torches": [],
                "tower": {"r": 2.9, "newel": 0.85, "rise": 0.24, "turn": 0.27}, "bounds": [12.0, 12.0]}
    # A CLOCK TOWER (2026-10-27): a square shaft 7.6 m across, a stair of four flights round its walls
    # to the clock room 17.6 m up; the runtime builds the stair, the movement, the dials and the bell
    if kind == "clocktower":
        return {"kind": "clocktower", "wall_h": 22.6, "wall_t": 0.3, "pillars": [], "floors": 1,
                "rooms": [[0.0, 0.0, 7.6, 7.6]], "walls": [], "furniture": [], "torches": [],
                "clock": {"w": 7.6, "band": 1.0, "rise": 0.22, "go": 0.28}, "bounds": [12.0, 12.0]}
    # AN ATTIC (2026-10-26): "a bookbinder searching a cluttered attic for a lost page" searched a
    # wood. One long room under the roof; the runtime builds its rafters, gables and clutter
    if kind == "attic":
        aw, ad = round(rng.uniform(7.4, 8.4), 2), round(rng.uniform(16, 19), 2)
        return {"kind": "attic", "wall_h": 4.4, "wall_t": 0.2, "knee": 1.3, "pillars": [], "floors": 1,
                "rooms": [[0.0, 0.0, aw, ad]], "walls": [], "furniture": [], "torches": [], "bounds": [aw + 4, ad + 4]}
    # A LIBRARY (2026-10-11) is planned as a museum is, a tall hall with
    # galleries off it; the runtime lines it with books instead of pictures
    _lib = kind == "library"
    if _lib:
        kind = "museum"
    H = 4.2 if kind in ("castle",) else 5.0 if kind == "mall" else 5.4 if kind == "museum" else 4.0 if kind == "lab" \
        else 3.4 if kind in ("hospital", "school", "station") else 3.6 if kind == "cafe" else 3.0   # wall height (m)
    T = 0.5                                          # wall thickness
    rooms = []                                       # [cx, cz, w, d]
    # PER-KIND LAYOUT (2026-07-23: 'the viking dungeon was the same style as
    # the mansion') — a castle is a grand pillared hall, a house is cosy
    # small rooms, a dungeon is a long narrow corridor-hall with cells.
    if kind == "cafe":
        # A CAFE (2026-10-06): one warm room, the counter across the back with
        # the brewing stations behind it, tables in the front half
        hall_w = rng.uniform(13, 15)
        hall_d = rng.uniform(13, 15)
    elif kind in ("hospital", "school"):
        # A HOSPITAL OR A SCHOOL (2026-10-05) is a corridor with rooms off
        # both sides: wards, or classrooms. Wider than a dungeon's spine and
        # lit like daytime.
        hall_w = rng.uniform(5.0, 6.0) if kind == "hospital" else rng.uniform(5.5, 6.5)
        hall_d = rng.uniform(46, 54)
    elif kind == "station":
        # A SPACE STATION (2026-10-06) is a pressurised spine with modules off
        # both sides: crew quarters, a lab, an airlock, engineering
        hall_w = rng.uniform(4.6, 5.4)
        hall_d = rng.uniform(40, 48)
    elif kind == "lab":
        # A LAB is one open floor of benches with a few rooms off it.
        hall_w = rng.uniform(18, 22)
        hall_d = rng.uniform(26, 32)
    elif kind == "museum":
        # A MUSEUM (2026-10-10) is a tall pillared hall with galleries off both
        # sides, each opening on it; a heist there was a stone cellar with a
        # plank floor, because a museum was planned as a castle
        hall_w = rng.uniform(14, 17)
        hall_d = rng.uniform(34, 42)
    elif kind == "mall":
        # A MALL (2026-10-05) is a long, wide concourse lined both sides with
        # store units, each open to it through a broad front; one storey, so
        # the whole length reads down the middle the moment you step in.
        hall_w = rng.uniform(15, 18)
        hall_d = rng.uniform(56, 66)
    elif kind == "shop":
        # A store is one wide room you can see across the moment you step in
        # — shallow, no processional hall, with a back-of-house behind it.
        hall_w = rng.uniform(13, 17)
        hall_d = rng.uniform(11, 15)
    elif kind == "office":
        # A tower's floor plate is WIDE and shallow with a service core, not a
        # long processional hall. Walking into a skyscraper and finding a
        # pillared mansion was the loudest thing wrong with the city heist.
        hall_w = rng.uniform(20, 26)
        hall_d = rng.uniform(20, 26)
    elif kind == "castle":
        hall_w = rng.uniform(17, 22)
        hall_d = rng.uniform(32, 42)
    elif kind == "dungeon":
        hall_w = rng.uniform(7.5, 9.5)               # narrow corridor spine
        hall_d = rng.uniform(38, 48)
    else:                                            # house
        hall_w = rng.uniform(9, 12)
        hall_d = rng.uniform(16, 22)
    rooms.append([0.0, 0.0, hall_w, hall_d])
    n_side = {"castle": rng.randint(2, 3), "dungeon": rng.randint(4, 6),
              "office": rng.randint(3, 4), "shop": rng.randint(1, 2)}.get(
                  kind, rng.randint(2, 4))
    if kind == "mall":                               # not drawn from rng: the other kinds' plans stay as they were
        n_side = 8 + 2 * (seed % 2)
    elif kind == "museum":
        n_side = 4 + 2 * (seed % 2)
    elif kind in ("hospital", "school"):
        n_side = 6 + 2 * (seed % 2)
    elif kind == "station":
        n_side = 6 + 2 * (seed % 2)
    elif kind == "lab":
        n_side = 2 + (seed % 2)
    elif kind == "cafe":
        n_side = 0
    for k in range(n_side):
        side = 1 if k % 2 == 0 else -1
        if kind in ("hospital", "school", "station"):   # a ward, a classroom, a module
            rw = rng.uniform(7.5, 9.0)
            rd = min(rng.uniform(8.0, 9.5), hall_d / n_side * 2 - 0.8)
        elif kind == "lab":                          # a cold room, a server room, an office
            rw = rng.uniform(6.5, 8.5)
            rd = rng.uniform(7, 9)
        elif kind == "museum":                         # a gallery
            rw = rng.uniform(10, 12)
            rd = min(rng.uniform(9.5, 11.5), hall_d / n_side * 2 - 0.8)
        elif kind == "mall":                           # a store unit, its width a fair share of the side
            rw = rng.uniform(9, 12)
            rd = min(rng.uniform(8.5, 10.5), hall_d / n_side * 2 - 0.8)
        elif kind == "dungeon":                        # cells off the corridor
            rw = rng.uniform(4.5, 6.5)
            rd = rng.uniform(4.5, 6.5)
        elif kind == "shop":                         # stock room / back office
            rw = rng.uniform(4.5, 6.5)
            rd = rng.uniform(4, 6)
        elif kind == "office":                       # meeting rooms off the floor
            rw = rng.uniform(6.5, 9)
            rd = rng.uniform(6, 8.5)
        elif kind == "house":
            rw = rng.uniform(5.5, 8)
            rd = rng.uniform(5.5, 9)
        else:
            rw = rng.uniform(8, 12)
            rd = rng.uniform(8, 13)
        if kind in ("mall", "hospital", "school", "museum"):   # rooms in pairs facing across the hall
            cz = -hall_d / 2 + (k // 2 + 0.5) * (hall_d / (n_side // 2))
        else:
            cz = -hall_d / 2 + (k + 0.5 + rng.uniform(0, 0.3)) * (hall_d / n_side)
        rooms.append([side * (hall_w / 2 + rw / 2), cz, rw, rd])
    # A DUNGEON ENDS IN A CRYPT (2026-10-17): the corridor ran to a blank
    # wall. Through a door at its far end is the crypt, wider than the
    # corridor and deeper than a cell, where a crawl's last fight belongs.
    # Its own rng stream, so the other kinds' plans are unchanged
    crypt = None
    if kind == "dungeon":
        _cr = _random.Random(seed * 97 + 13)
        cw, cdp = _cr.uniform(12.0, 15.0), _cr.uniform(10.0, 13.0)
        crypt = [0.0, hall_d / 2 + cdp / 2, cw, cdp]
    walls = []                                       # [cx, cz, len, rotY(0|90), doorAt(-1 none | 0..1)]
    def _wall(cx, cz, ln, rot, door=-1.0):
        walls.append([round(cx, 2), round(cz, 2), round(ln, 2), rot, round(door, 2)])
    hw, hd = hall_w / 2, hall_d / 2
    # hall perimeter; door gaps where side rooms attach + entry at one end
    _wall(0, -hd, hall_w, 0, 0.5)                    # entry door (south)
    _wall(0, hd, hall_w, 0, -1)
    for i, (cx, cz, rw, rd) in enumerate(rooms[1:]):
        side = 1 if cx > 0 else -1
        # hall wall segment sharing this room gets a door at the room center
        door_t = (cz + hd) / hall_d
        _wall(side * hw, 0, hall_d, 90, door_t)
        # room's outer three walls
        _wall(cx + side * rw / 2, cz, rd, 90, -1)
        _wall(cx, cz - rd / 2, rw, 0, -1)
        _wall(cx, cz + rd / 2, rw, 0, -1)
    # dedupe shared hall-side walls (one per side, keep the FIRST with door)
    seen_side = {}
    ded = []
    for w in walls:
        key = (w[0], w[1], w[3]) if w[3] == 90 else None
        if key and key in seen_side:
            continue
        if key:
            seen_side[key] = True
        ded.append(w)
    walls = ded
    # any hall side with NO room still needs its wall
    for side in (1, -1):
        if not any(w[3] == 90 and abs(w[0] - side * hw) < 0.1 for w in walls):
            _wall(side * hw, 0, hall_d, 90, -1)
    # (2026-10-17) and EVERY kind with side rooms: the dedupe above keeps one
    # hall wall a side, carrying the FIRST room's door only, so a dungeon of
    # five cells had two you could enter and three sealed, and a castle or
    # a house lost a room a side the same way
    if kind in ("mall", "hospital", "school", "museum", "dungeon", "castle", "house", "office", "shop", "lab", "station"):
        # every unit opens on the concourse: the long side walls are laid in
        # pieces, one with an opening at each unit's front and plain wall
        # between units (one door per wall is all a plan wall can carry)
        walls = []
        _wall(0, -hd, hall_w, 0, 0.5)
        _wall(0, hd, hall_w, 0, 0.5 if crypt else -1)
        if crypt:
            ccx, ccz, cw, cdp = crypt
            _wall(ccx - cw / 2, ccz, cdp, 90, -1)
            _wall(ccx + cw / 2, ccz, cdp, 90, -1)
            _wall(ccx, ccz + cdp / 2, cw, 0, -1)
            # the crypt is wider than the corridor: its south wall's shoulders
            for sx in (1, -1):
                _wall(sx * (hall_w / 2 + (cw - hall_w) / 4), hd, (cw - hall_w) / 2, 0, -1)
        for side in (1, -1):
            cur = -hd
            for cx, cz, rw, rd in sorted((r for r in rooms[1:] if (r[0] > 0) == (side > 0)), key=lambda r: r[1]):
                z0, z1 = cz - rd / 2, cz + rd / 2
                if z0 > cur + 0.05:
                    _wall(side * hw, (cur + z0) / 2, z0 - cur, 90, -1)
                _wall(side * hw, cz, rd, 90, 0.5)
                _wall(cx + side * rw / 2, cz, rd, 90, -1)
                _wall(cx, z0, rw, 0, -1)
                _wall(cx, z1, rw, 0, -1)
                cur = z1
            if hd > cur + 0.05:
                _wall(side * hw, (cur + hd) / 2, hd - cur, 90, -1)
    if crypt:
        rooms.append(crypt)
    # furniture: name + position + yaw; runtime resolves to props
    FURN = {
        "castle": ["table", "chair", "chair", "barrel", "crate", "bookshelf"],
        "house":  ["table", "chair", "chair", "bed", "bookshelf", "crate"],
        "dungeon": ["barrel", "crate", "crate", "barrel", "table"],
        # desks and filing cabinets, expressed in props that already exist —
        # a new interior kind must not also become an asset dependency
        "office": ["table", "chair", "chair", "bookshelf", "table", "crate"],
        # shelving and stock: the runtime draws the real fittings, these are
        # only the scatter that keeps the floor from reading as empty
        "shop": ["bookshelf", "crate", "table", "crate", "bookshelf"],
        # a mall's units: shelving and stock; the runtime draws the concourse
        "mall": ["bookshelf", "crate", "table", "bookshelf", "crate"],
        # the runtime draws beds, desks and benches; these only keep a corner busy
        "hospital": ["crate", "table", "chair"],
        "school": ["bookshelf", "crate", "table"],
        "lab": ["crate", "bookshelf", "crate"],
        "cafe": [],
        "museum": [],                                # the runtime hangs the pictures and fills the cases
    }[kind if kind in ("castle", "house", "dungeon", "office", "shop", "mall", "hospital", "school", "lab", "cafe", "museum") else "castle"]
    furniture = []
    for cx, cz, rw, rd in ([] if kind in ("cafe", "museum") else rooms[1:] if kind in ("mall", "hospital", "school", "lab") else rooms):   # a concourse stays clear to walk
        for name in rng.sample(FURN, k=min(1 if kind in ("hospital", "school", "lab") else 3, len(FURN))):
            fx = cx + rng.uniform(-rw / 2 + 1.2, rw / 2 - 1.2)
            fz = cz + rng.uniform(-rd / 2 + 1.2, rd / 2 - 1.2)
            furniture.append([name, round(fx, 2), round(fz, 2),
                              round(rng.uniform(0, 6.28), 2)])
    # torches on the hall walls + one per room
    torches = []
    for k in range(4):
        tz = -hd + (k + 0.5) * (hall_d / 4)
        for side in (1, -1):
            torches.append([round(side * (hw - 0.3), 2), round(tz, 2)])
    for cx, cz, rw, rd in rooms[1:]:
        torches.append([round(cx, 2), round(cz - rd / 2 + 0.4, 2)])
    # castle/temple grandeur: two rows of pillars down the hall
    pillars = []
    if kind in ("castle", "mall", "museum"):
        px = hall_w / 4 if kind == "castle" else hall_w * 0.3
        n_pil = max(2, int(hall_d // 7))
        for k in range(n_pil):
            pz = -hall_d / 2 + (k + 0.5) * (hall_d / n_pil)
            pillars.append([round(px, 2), round(pz, 2)])
            pillars.append([round(-px, 2), round(pz, 2)])
    # MULTI-FLOOR (moon plan 2.4): castles and houses get a second story
    # reached by real stairs (dungeons stay single-level crawls)
    floors = 2 if kind in ("castle", "house") else 1
    return {
        "kind": "library" if _lib else kind, "wall_h": H, "wall_t": T, "pillars": pillars,
        "floors": floors,
        "rooms": [[round(v, 2) for v in r] for r in rooms],
        "walls": walls, "furniture": furniture, "torches": torches,
        "bounds": [round(max(hall_w, crypt[2] if crypt else 0) + 26, 1), round(hall_d + 8 + (2 * crypt[3] if crypt else 0), 1)],
    }


# ── MULTI-BUILDING HEIST (2026-08-05) ───────────────────────────────────────
# A city heist is a ROUTE, not a room: pick a handful of real OSM footprints,
# give each one its own interior plan parked past the map edge, and put a
# glowing door on the street face of each. The player works the block —
# in, steal, out, next door. Selection has to agree with the runtime's own
# building cull or a door ends up floating where no building was drawn, so
# the chosen footprints are TAGGED (`enter`) and the runtime keeps them.

def _poly_exit_point(pts, cx, cz, ux, uz) -> tuple[float, float]:
    """Where the ray (c + t*u) last leaves the footprint polygon."""
    best = 0.0
    n = len(pts)
    for i in range(n):
        ax, az = pts[i]
        bx, bz = pts[(i + 1) % n]
        ex, ez = bx - ax, bz - az
        den = ux * ez - uz * ex
        if abs(den) < 1e-9:
            continue
        t = ((ax - cx) * ez - (az - cz) * ex) / den
        s = ((ax - cx) * uz - (az - cz) * ux) / den
        if t > best and -0.001 <= s <= 1.001:
            best = t
    return cx + ux * best, cz + uz * best


def _road_dist(roads, x, z) -> float:
    best = 1e9
    for r in roads:
        p = r["pts"]
        for i in range(len(p) - 1):
            d = _seg_dist(x, z, p[i][0], p[i][1], p[i + 1][0], p[i + 1][1])
            if d < best:
                best = d
                if best < 1.0:
                    return best
    return best


def _nearest_road_point(roads, x, z) -> tuple[float, float]:
    best, bp = 1e9, (x + 1.0, z)
    for r in roads:
        p = r["pts"]
        for i in range(len(p) - 1):
            ax, az, bx, bz = p[i][0], p[i][1], p[i + 1][0], p[i + 1][1]
            dx, dz = bx - ax, bz - az
            L2 = dx * dx + dz * dz
            t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / L2))
            qx, qz = ax + t * dx, az + t * dz
            d = math.hypot(x - qx, z - qz)
            if d < best:
                best, bp = d, (qx, qz)
    return bp


def nearest_road_yaw(roads, x, z) -> float | None:
    """Heading (degrees, runtime yaw convention) of the road segment nearest
    (x, z), or None when there are no roads.

    A dropped shopfront that ignores the street reads as a mistake even when
    it lands exactly where the user aimed (2026-08-06): real buildings face
    the road they front onto. Returning the SEGMENT direction rather than the
    bearing to the road lets callers align a facade parallel to the kerb.
    """
    best, ang = 1e9, None
    for r in roads or []:
        p = r.get("pts") or []
        for i in range(len(p) - 1):
            ax, az, bx, bz = p[i][0], p[i][1], p[i + 1][0], p[i + 1][1]
            dx, dz = bx - ax, bz - az
            L2 = dx * dx + dz * dz
            if L2 < 1e-9:
                continue
            t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / L2))
            qx, qz = ax + t * dx, az + t * dz
            d = math.hypot(x - qx, z - qz)
            if d < best:
                best = d
                ang = math.degrees(math.atan2(dx, dz))
    return None if ang is None else round(ang % 360.0, 1)


def plan_enterables(osm: dict, level: dict, seed: int, size_m: float,
                    want: int = 4) -> list[dict]:
    """Choose `want` OSM buildings to make enterable and plan each interior.

    Returns [{plan, door, ox, label, kind, center}] — `ox` is the x-offset the
    runtime builds that building's rooms at (far past the map edge, one lane
    each so two interiors can never share a wall). Tags the chosen footprints
    in `osm` with `enter` so the runtime's path/spawn cull spares them.
    """
    blds = osm.get("buildings") or []
    roads = osm.get("roads") or []
    if not blds or not roads:
        return []
    path = level.get("path") or []
    corr = (level.get("corridor_m") or 5.5) + 1.5
    goal = level.get("goal") or [1e9, 1e9]
    half = size_m / 2.0

    def _path_dist(x, z) -> float:
        if len(path) < 2:
            return 1e9
        return min(_seg_dist(x, z, path[k][0], path[k][1],
                             path[k + 1][0], path[k + 1][1])
                   for k in range(len(path) - 1))

    def _sweep(min_side, min_r, max_r, sep):
        cands = []
        for b in blds:
            pts = b["pts"]
            xs = [p[0] for p in pts]
            zs = [p[1] for p in pts]
            w, d = max(xs) - min(xs), max(zs) - min(zs)
            cx, cz = (max(xs) + min(xs)) / 2, (max(zs) + min(zs)) / 2
            r = math.hypot(cx, cz)
            if not (min_side <= w <= 80.0 and min_side <= d <= 80.0):
                continue                              # too thin to read as a venue
            if not (min_r <= r <= max_r):             # a walk, but not a hike
                continue
            if math.hypot(cx - goal[0], cz - goal[1]) < 14.0:
                continue                              # runtime skips these
            if _path_dist(cx, cz) < corr + max(w, d) / 2 + 1.0:
                continue
            if _road_dist(roads, cx, cz) > 30.0:      # no street, no burglary
                continue
            cands.append((r, b, cx, cz, w, d))
        cands.sort(key=lambda c: c[0])                # nearest first: a block walk
        out2 = []
        for c in cands:
            if any(math.hypot(c[2] - p[2], c[3] - p[3]) < sep for p in out2):
                continue                              # spread across the block
            out2.append(c)
            if len(out2) >= want:
                break
        return out2

    # A REAL OSM DISTRICT IS THINNER THAN IT LOOKS (2026-08-05): the cached
    # 360 m Manhattan scan carries 46 footprints, and the handsome-venue
    # filter left three. Sweep once for the ideal block, then relax the
    # radius and the spacing rather than shipping a one-door "multi" heist.
    picked = _sweep(11.0, 24.0, half * 0.62, 34.0)
    if len(picked) < min(want, 3):
        picked = _sweep(8.0, 15.0, half * 0.88, 22.0)
    if len(picked) < 2:
        return []

    _LABELS = ["the brownstone", "the corner gallery", "the townhouse",
               "the old bank", "the loft building", "the counting house"]
    out = []
    ox = size_m * 2.2
    for k, (r, b, cx, cz, w, d) in enumerate(picked):
        h = float(b.get("h") or 9.0)
        area = w * d
        # 2026-08-07: every low venue was a "house", so walking into a shop
        # on a commercial street gave you somebody's sitting room. Ground
        # floors on a street are retail; a house is what you get when the
        # footprint is big and set back enough to be one.
        kind = ("office" if h >= 20.0
                else "dungeon" if area > 1600
                else "shop" if h < 14.0
                else "house")
        # NO TWO VENUES IN A ROW LOOK ALIKE (2026-08-05 playtest): the block's
        # two towers both scored `castle` and the second break-in was the
        # first one repeated — same stone, same red runner, same pillars. The
        # kind drives ALL of a room's identity, so rotate off a repeat.
        if out and out[-1]["kind"] == kind:
            kind = {"castle": "house", "house": "shop", "shop": "house",
                    "dungeon": "office", "office": "shop"}[kind]
        plan = build_interior(seed + 101 + k * 37, kind)
        # ONE STOREY PER VENUE in a city heist: four two-storey plans is four
        # extra ceilings, four staircases and eight more point lights, and the
        # WebGL2 light budget is the thing that renders a black room rather
        # than warning you. The stairs stay for single-building heists.
        plan["floors"] = 1
        b["enter"] = k                                # runtime must not cull it
        # the door goes on the street face: ride the centroid->nearest-road
        # direction out through the footprint, then a step clear of the wall
        rx, rz = _nearest_road_point(roads, cx, cz)
        ux, uz = rx - cx, rz - cz
        m = math.hypot(ux, uz) or 1.0
        ux, uz = ux / m, uz / m
        ex, ez = _poly_exit_point(b["pts"], cx, cz, ux, uz)
        door = [round(ex + ux * 1.1, 2), round(ez + uz * 1.1, 2)]
        out.append({
            "plan": plan, "door": door, "ox": round(ox, 1),
            "label": _LABELS[k % len(_LABELS)], "kind": kind,
            "center": [round(cx, 2), round(cz, 2)],
        })
        ox += plan["bounds"][0] + 30.0
    return out


def spread_loot(enterables: list[dict], n: int, seed: int) -> list[list[float]]:
    """`n` collect points spread ACROSS the enterable buildings' rooms.

    Round-robin by building so a 4-jewel heist really is four break-ins, and
    never in a hall's entry strip (rooms[0]) where the player lands.
    """
    import random as _random
    rng = _random.Random(seed * 17 + 3)
    pts = []
    for i in range(n):
        e = enterables[i % len(enterables)]
        rooms = e["plan"]["rooms"]
        pool = rooms[1:] if len(rooms) > 1 else rooms
        cx, cz, rw, rd = pool[(i // len(enterables)) % len(pool)]
        pts.append([round(e["ox"] + cx + rng.uniform(-rw / 2 + 1.2, rw / 2 - 1.2), 2),
                    round(cz + rng.uniform(-rd / 2 + 1.2, rd / 2 - 1.2), 2)])
    return pts


def _finish_city(place: str, blds: list[dict], roads: list[dict], half: float,
                 max_buildings: int = 500) -> dict:
    """Shared by the OSM and procedural builders: pick the longest drivable
    route, shift the district so it starts at the player spawn (origin),
    re-clip to the world, truncate the route at the walls."""
    # ROUTE: longest street chain from the district center; shift the whole
    # district so the route STARTS at the player spawn (origin).
    route = _road_route(roads, half)
    sx, sz = (route[0][0], route[0][1]) if route else (0.0, 0.0)
    if sx or sz:
        for b in blds:
            b["pts"] = [(round(x - sx, 1), round(z - sz, 1)) for x, z in b["pts"]]
        for r in roads:
            r["pts"] = [(round(x - sx, 1), round(z - sz, 1)) for x, z in r["pts"]]
        if route:
            route = [[round(x - sx, 1), round(z - sz, 1)] for x, z in route]
    # re-filter to world bounds after the shift
    def _inside(pts):
        cx = sum(p[0] for p in pts) / len(pts)
        cz = sum(p[1] for p in pts) / len(pts)
        return abs(cx) < half * 0.95 and abs(cz) < half * 0.95
    blds = [b for b in blds if _inside(b["pts"])]
    if route:                        # truncate the route at the walls
        clipped = []
        for p in route:
            if abs(p[0]) >= half * 0.85 or abs(p[1]) >= half * 0.85:
                break
            clipped.append(p)
        route = clipped if len(clipped) >= 3 else None
    out = {"place": place, "buildings": blds[:max_buildings], "roads": roads}
    if route:
        out["route"] = route
    return out


def build_proc_city(seed: int, size_m: float, place: str = "city",
                    max_buildings: int = 500, town: bool = False, old: bool = False) -> dict | None:
    """A district with no network, in build_osm_city's shape. A jittered grid
    of avenues (12 m) and streets (8 m); every block cut into lots along its
    long side; heights fall from a tall core to low edges; one lot in eight is
    a plaza. Deterministic from the seed, like everything else in a build."""
    import random
    rnd = random.Random(int(seed) * 7919 + 17)
    half = float(size_m) / 2.0
    ext = half * 0.96                              # streets run edge to edge
    # avenue/street positions: a pitch with jitter, always one through the middle
    def lines(pitch: float, jit: float) -> list[float]:
        out = [0.0]
        x = 0.0
        while True:
            x += pitch + rnd.uniform(-jit, jit)
            if x > ext - pitch * 0.45:
                break
            out.append(x)
        x = 0.0
        while True:
            x -= pitch + rnd.uniform(-jit, jit)
            if x < -ext + pitch * 0.45:
                break
            out.append(x)
        return sorted(out)
    # A TOWN IS NOT A CITY (2026-10-06): "cats explore a cozy town" stood in
    # a core of glass towers. A small town is narrow lanes, small lots, and
    # houses and shops of two or three storeys, one taller building (a church,
    # a town hall) here and there; no core, no curtain walls.
    xs = lines(34.0 if town else 52.0, 4.0 if town else 6.0)   # avenues run north-south (constant x)
    zs = lines(28.0 if town else 42.0, 3.5 if town else 5.0)   # streets run east-west (constant z)
    roads = []
    for x in xs:
        roads.append({"pts": [(round(x, 1), round(-ext, 1)), (round(x, 1), round(ext, 1))], "w": (7.0 if abs(x) < 1.0 else 6.0) if town else (12.0 if abs(x) < 1.0 else 9.0)})
    for z in zs:
        roads.append({"pts": [(round(-ext, 1), round(z, 1)), (round(ext, 1), round(z, 1))], "w": (7.0 if abs(z) < 1.0 else 5.5) if town else (12.0 if abs(z) < 1.0 else 8.0)})
    # blocks between the lines, inset by half a road plus a sidewalk
    blds = []
    uses = ["residential", "residential", "house", "retail", "shop"] if town else ["commercial", "residential", "retail", "office", "apartments"]
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            x0, x1 = xs[i] + 5.0 + 3.0, xs[i + 1] - 5.0 - 3.0
            z0, z1 = zs[j] + 4.5 + 2.5, zs[j + 1] - 4.5 - 2.5
            if old:
                # (2026-10-25) AN OLD TOWN IS BUILT WALL TO WALL: "a street musician playing violin in a snowy
                # Prague square" stood among offices. The houses of an old quarter stand shoulder to shoulder to
                # the pavement's edge, three to five storeys, round a square at the heart of it
                x0, x1 = xs[i] + 3.2 + 1.8, xs[i + 1] - 3.2 - 1.8
                z0, z1 = zs[j] + 3.0 + 1.8, zs[j + 1] - 3.0 - 1.8
                if max(abs(xs[i]), abs(xs[i + 1])) < 40 and max(abs(zs[j]), abs(zs[j + 1])) < 34 and abs((xs[i] + xs[i + 1]) / 2) < 22 and abs((zs[j] + zs[j + 1]) / 2) < 20:
                    continue                                # the square
            bw, bd = x1 - x0, z1 - z0
            if bw < 9 or bd < 9:
                continue
            cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
            d = (cx * cx + cz * cz) ** 0.5 / half    # 0 at the core, ~1 at the edge
            # lots along the block's long side; a deep block has a row on each
            # long side with a service lane between, as real blocks do
            along_x = bw >= bd
            length = bw if along_x else bd
            depth = bd if along_x else bw
            rows = 2 if depth >= 26 else 1
            n = max(1, min(9 if town else 7, int(round(length / (rnd.uniform(6.5, 9.5) if town else rnd.uniform(11.0, 17.0))))))
            gap = 0.0 if old else 2.0
            lot = (length - gap * (n - 1)) / n
            row_d = (depth - 4.0) / 2 if rows == 2 else depth
            for row in range(rows):
              for k in range(n):
                if rnd.random() < (0.0 if old else 0.12):
                    continue                        # a plaza, a car park, a gap in the wall
                a0 = k * (lot + gap)
                a1 = a0 + lot
                inset = rnd.uniform(0.0, 0.35) if old else rnd.uniform(0.0, 2.5)        # a setback, so facades do not all align
                d0 = row * (row_d + 4.0)             # this row's near edge across the block
                d1 = d0 + row_d
                if along_x:
                    px0, px1, pz0, pz1 = x0 + a0, x0 + a1, z0 + d0 + inset, z0 + d1 - inset
                else:
                    px0, px1, pz0, pz1 = x0 + d0 + inset, x0 + d1 - inset, z0 + a0, z0 + a1
                if old:
                    h = rnd.uniform(10.5, 17.0)             # three to five storeys
                    if rnd.random() < 0.03:
                        h = rnd.uniform(24.0, 34.0)          # a church tower over the roofs
                elif town:
                    h = rnd.uniform(6.5, 11.0)              # two or three storeys
                    if rnd.random() < 0.04:
                        h = rnd.uniform(14.0, 18.0)          # the church, the town hall
                elif d < 0.30:
                    h = rnd.uniform(28.0, 72.0)
                elif d < 0.62:
                    h = rnd.uniform(12.0, 32.0)
                else:
                    h = rnd.uniform(6.0, 15.0)
                if not town and rnd.random() < 0.08:
                    h *= 1.6                         # a landmark tower here and there
                pts = [(round(px0, 1), round(pz0, 1)), (round(px1, 1), round(pz0, 1)),
                       (round(px1, 1), round(pz1, 1)), (round(px0, 1), round(pz1, 1))]
                blds.append({"pts": pts, "h": round(h, 1), "use": rnd.choice(uses)})
    if len(blds) < 10:
        return None
    blds.sort(key=lambda b: sum(q[0] for q in b["pts"]) ** 2 + sum(q[1] for q in b["pts"]) ** 2)
    # THE ROUTE IS A LOOP FROM SPAWN. The shared finish shifts a district so
    # the route starts at the origin, which for a grid centred on the origin
    # throws half of it outside the world. This grid already has the player
    # at its centre crossroads, so the route starts there: north on the
    # central avenue, round three sides of the district, and back along the
    # southern street to a beacon one block short of home.
    def near(vals, target):
        return min(vals, key=lambda v: abs(v - target))
    zn, zs_ = near(zs, ext * 0.72), near(zs, -ext * 0.72)
    xe, xw = near(xs, ext * 0.72), near(xs, -ext * 0.72)
    route = [[0.0, 0.0], [0.0, zn], [xe, zn], [xe, zs_], [xw, zs_], [xw, 0.0]]
    # a point every ~12 m so rivals and collectibles have somewhere to sit
    dense = []
    for (ax, az), (bx, bz) in zip(route, route[1:]):
        n = max(1, int(((bx - ax) ** 2 + (bz - az) ** 2) ** 0.5 / 12.0))
        for k in range(n):
            dense.append([round(ax + (bx - ax) * k / n, 1), round(az + (bz - az) * k / n, 1)])
    dense.append([round(route[-1][0], 1), round(route[-1][1], 1)])
    return {"place": place or "city", "buildings": blds[:max_buildings], "roads": roads,
            "route": dense, "procedural": True, "town": bool(town), "old": bool(old)}
