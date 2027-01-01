"""The sentence benchmark: what a fixed set of sentences builds, measured, not looked at.

    python tools/bench/bench.py [--only cat,cat] [--ids a,b] [--out DIR]        (from backend/, the studio running on 8789)

For every sentence in prompts.json it builds the game TWICE with the same seed and reports:
  built       the build finished
  seconds     wall time of the first build
  fidelity    the share of the things the sentence names that are in the built spec: the hero, the cast,
              how many foes, the objective and its count, the look, the camera, the sky, the weather.
              The expectations are written next to each sentence and checked by rule; nothing is judged by eye.
  same        the two builds' specs, with the job's id taken out of paths, are byte-for-byte the same
  same world  the same, leaving out the words the planner writes afresh each time (title, intro, story, win text):
              the world, the hero, the cast, the mission and the level are the same
  runs        the page boots with no script error and holds a frame rate
  moves       holding W for two seconds moves the hero
  falls       lifted six metres and let go, the hero comes back to the ground (a walker; craft are skipped)
  closes      the mission ends in a win when its targets are met (each pickup touched, each foe struck down,
              the goal reached, by the test hooks; a person still has to play it to say it is fun). A mission the
              script cannot play (herd, deliver, repair, hold out, name a culprit) is n/a, with its name listed
    --reprobe   measure the games of an earlier run again without building (after the probe itself changes)
Results: bench.json (everything) and bench.md (the table) in --out.
"""
import argparse, hashlib, json, os, re, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
API = "http://127.0.0.1:8789"


def post(path, body):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())


def get(path):
    return json.loads(urllib.request.urlopen(API + path, timeout=60).read())


def build(prompt, seed=None):
    t0 = time.time()
    body = {"prompt": prompt}
    if seed is not None:
        body["seed"] = seed
    r = post("/api/game/export", body)
    jid = r.get("job_id") or r.get("id")
    while True:
        time.sleep(3)
        j = get(f"/api/game/jobs/{jid}")
        j = j.get("job", j)
        if j.get("status") in ("complete", "failed", "error"):
            break
        if time.time() - t0 > 900:
            j["status"] = "timeout"
            break
    spec = None
    if j.get("status") == "complete":
        try:
            spec = get(f"/games/job_{jid}/dist/spec.json")
        except Exception:
            spec = None
    return jid, j, spec, round(time.time() - t0, 1)


WORDS = ("title", "intro", "story", "win_text")
_VOLATILE = re.compile(r"job_\d+|\b\d{10}\.\d+\b")


def canon(spec):
    """The spec with what must differ between two builds taken out: the job's id in paths, and nothing else."""
    s = json.dumps(spec, sort_keys=True)
    return _VOLATILE.sub("J", s)


def differing_keys(a, b):
    out = []
    for k in sorted(set(a) | set(b)):
        if _VOLATILE.sub("J", json.dumps(a.get(k), sort_keys=True)) != _VOLATILE.sub("J", json.dumps(b.get(k), sort_keys=True)):
            out.append(k)
    return out


def fidelity(spec, ex):
    """Each expectation is one check. Returns (passed, total, [failed descriptions])."""
    p = spec.get("player") or {}
    w = spec.get("world") or {}
    ents = spec.get("entities") or []
    objs = spec.get("objectives") or []
    hero = " ".join(str(x) for x in (p.get("name"), p.get("called") or "", p.get("asset"), (p.get("car_params") or {}).get("kind") if isinstance(p.get("car_params"), dict) else "", p.get("ride"), p.get("rider"))).lower()
    # a cast member is in the game under its name, its model, the part it plays (a guard is whoever stands guard),
    # or as the thing an objective puts in the world with a model of its own (three villagers to rescue)
    names = [" ".join(str(e.get(k) or "").lower() for k in ("name", "asset", "role", "behavior")) for e in ents]
    names += [str(o.get("label") or "").lower() for o in objs if o.get("asset")]
    checks = []
    if "hero" in ex:
        checks.append((bool(re.search(ex["hero"], hero)), f"hero is {ex['hero']} (got {p.get('name')})"))
    for c in ex.get("cast", []):
        checks.append((any(re.search(c, n) for n in names) or bool(re.search(c, hero)), f"cast has {c}"))
    if "hostile" in ex:
        n = sum(int(e.get("count") or 1) for e in ents if e.get("behavior") in ("hostile", "guard"))
        checks.append((n == ex["hostile"], f"{ex['hostile']} foes (got {n})"))
    if "objective" in ex:
        kind, cnt = ex["objective"]
        got = [(o.get("kind"), o.get("count")) for o in objs]
        checks.append((any(k == kind for k, _ in got), f"a {kind} objective (got {got})"))
        checks.append((any(k == kind and int(c or 0) == cnt for k, c in got), f"{kind} count {cnt} (got {got})"))
    for key, src in (("style", spec.get("style") or "default"), ("view", spec.get("view") or "3d"), ("genre", spec.get("genre")),
                     ("sky", w.get("sky")), ("weather", w.get("weather")), ("mode", p.get("mode"))):
        if key in ex:
            checks.append((bool(re.fullmatch(ex[key], str(src or ""))), f"{key} is {ex[key]} (got {src})"))
    ok = sum(1 for c, _ in checks if c)
    return ok, len(checks), [d for c, d in checks if not c]


def run_probe(jid):
    try:
        out = subprocess.run(["node", "_benchrun.mjs"], env=dict(os.environ, J=str(jid)),
                             capture_output=True, text=True, timeout=240, cwd=os.path.join(HERE, "..", "shotgate"))
        line = [l for l in out.stdout.splitlines() if l.startswith("BENCH ")]
        return json.loads(line[-1][6:]) if line else {"error": (out.stderr or out.stdout)[-300:]}
    except Exception as e:
        return {"error": str(e)[:300]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only"); ap.add_argument("--ids"); ap.add_argument("--out", default=os.path.join(HERE, "results"))
    ap.add_argument("--once", action="store_true", help="skip the second build (no determinism column)")
    ap.add_argument("--reprobe", action="store_true")
    a = ap.parse_args()
    prompts = json.load(open(os.path.join(HERE, "prompts.json"), encoding="utf-8"))
    if a.only:
        prompts = [p for p in prompts if p["cat"] in a.only.split(",")]
    if a.ids:
        prompts = [p for p in prompts if p["id"] in a.ids.split(",")]
    os.makedirs(a.out, exist_ok=True)
    if a.reprobe:
        rows = json.load(open(os.path.join(a.out, "bench.json"), encoding="utf-8"))
        for r in rows:
            if r.get("built"):
                r["probe"] = run_probe(r["job"]); print(r["id"], r["probe"], flush=True)
        json.dump(rows, open(os.path.join(a.out, "bench.json"), "w", encoding="utf-8"), indent=1)
        return write_md(rows, a.out)
    rows = []
    for P in prompts:
        seed = int(hashlib.sha1(P["id"].encode()).hexdigest()[:6], 16) % 900000 + 1000
        j1, job1, s1, t1 = build(P["prompt"], seed)
        row = {"id": P["id"], "cat": P["cat"], "prompt": P["prompt"], "job": j1, "built": bool(s1), "seconds": t1, "seed": seed}
        if s1:
            ok, tot, failed = fidelity(s1, P.get("expect", {}))
            row.update(fid_ok=ok, fid_total=tot, fid_failed=failed, checks=job1.get("checks"), audit=job1.get("audit"),
                       title=s1.get("title"), genre=s1.get("genre"), style=s1.get("style"), view=s1.get("view"))
            row["probe"] = run_probe(j1)
            if not a.once:
                j2, job2, s2, t2 = build(P["prompt"], seed)
                row["job2"] = j2; row["seconds2"] = t2
                row["same"] = bool(s2) and canon(s1) == canon(s2)
                row["differs_in"] = [] if row["same"] or not s2 else differing_keys(s1, s2)
                row["same_world"] = bool(s2) and not [k for k in row["differs_in"] if k not in WORDS]
        rows.append(row)
        pr = row.get("probe", {})
        print(f"{P['id']:18} job {j1} built={row['built']} {t1:5.0f}s fid={row.get('fid_ok')}/{row.get('fid_total')} same={row.get('same')} world={row.get('same_world')} "
              f"runs={pr.get('runs')} fps={pr.get('fps')} moves={pr.get('moves')} falls={pr.get('falls')} closes={pr.get('closes')} {row.get('fid_failed') or ''} {row.get('differs_in') or ''}", flush=True)
        json.dump(rows, open(os.path.join(a.out, "bench.json"), "w", encoding="utf-8"), indent=1)
    write_md(rows, a.out)


def write_md(rows, out):
    def yn(v):
        return "n/a" if v is None else ("yes" if v else "NO")
    n = len(rows); built = [r for r in rows if r["built"]]
    fo = sum(r.get("fid_ok", 0) for r in built); ft = sum(r.get("fid_total", 0) for r in built)
    def cnt(key, src="probe"):
        vals = [(r.get("probe", {}) if src == "probe" else r).get(key) for r in built]
        vals = [v for v in vals if v is not None]
        return f"{sum(1 for v in vals if v)} of {len(vals)}"
    secs = sorted(r["seconds"] for r in built)
    L = ["# The sentence benchmark", "",
         f"{n} sentences, each built twice with the same seed. Built: {len(built)} of {n}. "
         f"Median build {secs[len(secs) // 2] if secs else 0:.0f} s (fastest {secs[0] if secs else 0:.0f}, slowest {secs[-1] if secs else 0:.0f}). "
         f"Named things present: {fo} of {ft} checks. Same spec twice: {cnt('same', 'row')}; same world twice (the written words aside): {cnt('same_world', 'row')}. "
         f"Runs: {cnt('runs')}. Hero moves: {cnt('moves')}. Falls back to ground: {cnt('falls')}. Mission closes: {cnt('closes')}."
         + (f" Drawn on: {', '.join(sorted({(r.get('probe') or {}).get('gpu') for r in rows if (r.get('probe') or {}).get('gpu')}))} (headless Chrome, 1280x720, capped at the screen's 60)." if any((r.get('probe') or {}).get('gpu') for r in rows) else ""), "",
         "| sentence | built | s | named things | same twice | same world | runs | fps | moves | falls | closes | missed |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        p = r.get("probe", {})
        miss = "; ".join(r.get("fid_failed") or [])
        if r.get("differs_in"):
            miss += ("; " if miss else "") + "second build differs in: " + ", ".join(r["differs_in"])
        if p.get("error"):
            miss += ("; " if miss else "") + "probe: " + str(p["error"])[:80]
        if p.get("unplayed"):
            miss += ("; " if miss else "") + "not played by the script: " + str(p["unplayed"])
        if p.get("errs"):
            miss += ("; " if miss else "") + "script errors: " + " | ".join(p["errs"])[:160]
        L.append(f"| {r['prompt']} | {yn(r['built'])} | {r['seconds']:.0f} | {r.get('fid_ok', 0)}/{r.get('fid_total', 0)} | {yn(r.get('same'))} | {yn(r.get('same_world'))} | {yn(p.get('runs'))} | {p.get('fps', '')} | {yn(p.get('moves'))} | {yn(p.get('falls'))} | {yn(p.get('closes'))} | {miss} |")
    open(os.path.join(out, "bench.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
