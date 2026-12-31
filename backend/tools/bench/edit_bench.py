"""The edit benchmark: does a click-and-edit land, and does everything else stay.

    python tools/bench/edit_bench.py [--ids a,b] [--bases A=123,B=456] [--out DIR]      (from backend/, the studio on 8789)

The studio's Inspect-and-edit is a handful of messages to the running game and ONE backend call:
POST /api/game/export with base_job_id (the game being edited) and, when a spot was clicked, at_x/at_z/at_target
(and at_x2/at_z2 for the line tool), or rule_index/rule_name/rule_on for a rule chip
(frontend/src/lib/gameApi.ts exportGame, frontend/src/components/GameStudio.tsx iterate / onGameDrop).
This drives the same call without the UI. It builds two small games, applies each edit to one of them
(or to the result of an earlier edit, where the edit needs something a click placed), and scores each edit on:
  landed   the change is in the rebuilt game's spec (spec_full.json)
  live     the change is in the RUNNING rebuilt game (window.__game.facts()/npcs()/placed(), fsTag), where
           the running game can say; n/a where it cannot
  kept     nothing else that was named changed: the hero, every character and what it does and how many, every
           objective and its count, every placed thing and where, the sky, the weather, the world, the seed
An edit WORKED when it landed, the running game does not contradict it, and nothing else was lost.
Edits that never rebuild (a live dial, a live drop) are run in the running game and scored there.
Not run here: the hero reroll (POST /api/game/reroll_asset), which retires the library's model and takes minutes of GPU.
Results: edit.json and edit.md in --out.
"""
import argparse, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
from detail_bench import probe, _base  # noqa: E402

BASES = {
    "A": ("a knight defeats three skeletons in a graveyard at night", 424242),
    "B": ("a farmer collects six pumpkins on a farm with four chickens and a dog", 515151),
}


def wait_job(jid, t0):
    while True:
        time.sleep(2)
        j = bench.get(f"/api/game/jobs/{jid}"); j = j.get("job", j)
        if j.get("status") in ("complete", "failed", "error"):
            return j
        if time.time() - t0 > 900:
            j["status"] = "timeout"
            return j


def full_spec(jid):
    p = os.path.join(HERE, "..", "..", "renders", "game_jobs", f"job_{jid}", "spec_full.json")
    if os.path.exists(p):
        return json.load(open(p, encoding="utf-8"))
    return bench.get(f"/games/job_{jid}/dist/spec.json")


def snapshot(spec):
    """Everything named in a game, flat, so two games can be compared key by key."""
    p, w = spec.get("player") or {}, spec.get("world") or {}
    s = {"hero": p.get("name"), "hero.asset": _base(p.get("asset")), "hero.mode": p.get("mode"),
         "sky": w.get("sky"), "weather": w.get("weather"), "world.name": w.get("name"), "world.archetype": w.get("archetype"),
         "world.grass": w.get("grass"), "world.size": w.get("size_m"), "seed": spec.get("seed"), "style": spec.get("style"), "view": spec.get("view")}
    for e in spec.get("entities") or []:
        k = f"ent.{str(e.get('name')).lower()}"
        s[k] = (s.get(k, "") + f" {e.get('behavior')} x{e.get('count')}").strip()
    for i, o in enumerate(spec.get("objectives") or []):
        s[f"obj.{i}"] = f"{o.get('kind')} {o.get('label')} x{o.get('count')}"
    for it in w.get("placed_items") or []:
        s[f"placed.{it.get('kind')}@{round(it.get('x') or 0)},{round(it.get('z') or 0)}"] = f"{it.get('interact') or ''}|{','.join(it.get('rules') or [])}"
    return s


def losses(before, after, allow):
    """Keys that changed or vanished, outside what the edit was allowed to touch."""
    out = []
    for k in sorted(set(before) | set(after)):
        if before.get(k) == after.get(k) or any(k == a or k.startswith(a) for a in allow):
            continue
        out.append(f"{k}: {before.get(k)!r} -> {after.get(k)!r}")
    return out


def placed(spec):
    return (spec.get("world") or {}).get("placed_items") or []


def ents(spec, word):
    return [e for e in spec.get("entities") or [] if word in str(e.get("name") or "").lower()]


def near(it, x, z, tol=3.0):
    return abs((it.get("x") or 0) - x) <= tol and abs((it.get("z") or 0) - z) <= tol


def live_npc(pr, word):
    return [n for n in (pr.get("npcs") or []) if word in str(n.get("name") or "").lower()]


# Each edit: id, what a person does, the base (A, B or an earlier edit's id), the click (offsets from where the
# hero stands in the base game, or "npc:<name>" = click that character), what must be true after (spec, then live),
# and which named things the edit is allowed to change.
def EDITS():
    return [
        {"id": "campfire_here", "kind": "place at a point", "base": "A", "prompt": "place a campfire here", "at": (6, 5), "target": "ground",
         "spec": lambda s, c: any(i.get("kind") == "campfire" and near(i, *c["p1"]) for i in placed(s)),
         "live": lambda pr, c: any(i.get("kind") == "campfire" and near(i, *c["p1"]) for i in pr.get("placed") or []),
         "allow": ["placed.campfire"]},
        {"id": "fence_line", "kind": "a run along a line", "base": "A", "prompt": "place a fence here", "at": (-8, 8), "at2": (4, 8), "target": "ground",
         "spec": lambda s, c: len([i for i in placed(s) if i.get("kind") == "fence" and abs(i.get("z", 0) - c["p1"][1]) < 1.5
                                   and c["p1"][0] - 1 <= i.get("x", 0) <= c["p2"][0] + 1]) >= 5,
         "live": lambda pr, c: len([i for i in pr.get("placed") or [] if i.get("kind") == "fence"]) >= 5,
         "allow": ["placed.fence"]},
        {"id": "sign_with_words", "kind": "place a readable thing", "base": "A", "prompt": "place a sign here that says Beware of the crypt", "at": (-5, -4), "target": "ground",
         "spec": lambda s, c: any(i.get("kind") == "sign" and near(i, *c["p1"]) and "beware" in str(i.get("interact") or "").lower() for i in placed(s)),
         "live": lambda pr, c: any(i.get("kind") == "sign" and i.get("interact") for i in pr.get("placed") or []),
         "allow": ["placed.sign"]},
        {"id": "time_sunset", "kind": "time of day", "base": "A", "prompt": "make it sunset",
         "spec": lambda s, c: (s.get("world") or {}).get("sky") == "sunset",
         "live": lambda pr, c: ((pr.get("facts") or {}).get("light") or {}).get("night") is False,
         "allow": ["sky"]},
        {"id": "swap_enemies", "kind": "swap a character", "base": "A", "prompt": "replace the skeletons with zombies",
         "spec": lambda s, c: bool(ents(s, "zombie")) and not ents(s, "skeleton") and all(e.get("behavior") in ("hostile", "guard") for e in ents(s, "zombie"))
                              and sum(int(e.get("count") or 1) for e in ents(s, "zombie")) == 3,
         "live": lambda pr, c: bool(live_npc(pr, "zombie")) and not live_npc(pr, "skeleton"),
         "allow": ["ent.skeleton", "ent.zombie", "obj."]},
        {"id": "swap_hero", "kind": "swap a character", "base": "A", "prompt": "make the player a wizard instead of a knight",
         "spec": lambda s, c: "wizard" in str((s.get("player") or {}).get("name") or "").lower() and "wizard" in _base((s.get("player") or {}).get("asset")),
         "live": lambda pr, c: "wizard" in str((pr.get("facts") or {}).get("hero") or "").lower(),
         "allow": ["hero"]},
        {"id": "remove_campfire", "kind": "remove a named thing", "base": "campfire_here", "prompt": "remove the campfire", "at": (6, 5), "target": "campfire",
         "spec": lambda s, c: not any(i.get("kind") == "campfire" or "campfire" in str(i.get("name") or "") for i in placed(s)),
         "live": lambda pr, c: not any(i.get("kind") == "campfire" for i in pr.get("placed") or []),
         "allow": ["placed.campfire"]},
        {"id": "fence_rule_chip", "kind": "rule chip on a placed thing", "base": "fence_line", "prompt": "rule: blocks_enemies on",
         "rule": (0, "blocks_enemies", True),
         "spec": lambda s, c: bool(placed(s)) and "blocks_enemies" in (placed(s)[0].get("rules") or []),
         "live": None, "allow": ["placed.fence"]},
        {"id": "recolour_fence", "kind": "recolour a named thing", "base": "fence_line", "prompt": "paint the fence red", "at": (-2, 8), "target": "fence",
         "spec": lambda s, c: any("red" in json.dumps(i).lower() for i in placed(s) if "fence" in str(i.get("kind"))),
         "live": None, "allow": ["placed.fence"]},
        {"id": "recolour_hero", "kind": "recolour a named thing", "base": "A", "prompt": "make the knight's armour gold",
         "spec": lambda s, c: "gold" in json.dumps({k: v for k, v in (s.get("player") or {}).items() if k != "anims"}).lower(),
         "live": None, "allow": ["hero"]},
        {"id": "weather_rain", "kind": "weather", "base": "B", "prompt": "make it rain",
         "spec": lambda s, c: (s.get("world") or {}).get("weather") == "rain",
         "live": None, "allow": ["weather"]},
        {"id": "add_wolves", "kind": "add characters at a spot", "base": "B", "prompt": "add two wolves as enemies here", "at": (10, -6), "target": "ground",
         "spec": lambda s, c: sum(int(e.get("count") or 1) for e in ents(s, "wol") if e.get("behavior") == "hostile") == 2,
         "live": lambda pr, c: len([n for n in live_npc(pr, "wol") if n.get("behavior") == "hostile"]) == 2,
         "allow": ["ent.wol"]},
        {"id": "remove_chickens", "kind": "remove a named thing", "base": "B", "prompt": "remove the chickens",
         "spec": lambda s, c: not ents(s, "chicken") and not ents(s, "hen"),
         "live": lambda pr, c: not live_npc(pr, "chicken"),
         "allow": ["ent.chicken", "ent.hen"]},
        {"id": "goal_count", "kind": "change the goal's count", "base": "B", "prompt": "change the goal to collect ten pumpkins",
         "spec": lambda s, c: any(o.get("kind") == "collect" and "pumpkin" in str(o.get("label")).lower() and int(o.get("count") or 0) == 10 for o in s.get("objectives") or []),
         "live": lambda pr, c: "10" in str((pr.get("quest") or {}).get("active") or ""),
         "allow": ["obj."]},
        {"id": "swap_clicked_dog", "kind": "swap the character you clicked", "base": "B", "prompt": "replace this with a cat", "at": "npc:dog", "target": "dog",
         "spec": lambda s, c: bool(ents(s, "cat")) and not ents(s, "dog"),
         "live": lambda pr, c: bool(live_npc(pr, "cat")) and not live_npc(pr, "dog"),
         "allow": ["ent.dog", "ent.cat"]},
        {"id": "no_grass", "kind": "grass and ground", "base": "B", "prompt": "remove the grass from the ground",
         "spec": lambda s, c: (s.get("world") or {}).get("grass") is False,
         "live": None, "allow": ["world.grass", "world.grass_user"]},
        # SUPPLEMENT: the same kinds of edit typed with NOTHING clicked, so the planner places the thing itself.
        # They are not counted in the headline; they say what the planner can do when the click path is out of the way.
        {"id": "typed_campfire", "kind": "place (typed, nothing clicked)", "base": "A", "prompt": "add a campfire next to the knight", "supp": True,
         "spec": lambda s, c: any(i.get("kind") == "campfire" for i in placed(s)),
         "live": lambda pr, c: any(i.get("kind") == "campfire" for i in pr.get("placed") or []),
         "allow": ["placed.campfire"]},
        {"id": "typed_remove", "kind": "remove a named thing (typed, nothing clicked)", "base": "typed_campfire", "prompt": "remove the campfire", "supp": True,
         "spec": lambda s, c: not any(i.get("kind") == "campfire" or "campfire" in str(i.get("name") or "") for i in placed(s)),
         "live": lambda pr, c: not any(i.get("kind") == "campfire" for i in pr.get("placed") or []),
         "allow": ["placed.campfire"]},
        {"id": "typed_rule_chip", "kind": "rule chip on a placed thing", "base": "typed_campfire", "prompt": "rule: safe_zone off", "supp": True,
         "rule": (0, "safe_zone", False),
         "spec": lambda s, c: bool(placed(s)) and "safe_zone" not in (placed(s)[0].get("rules") or []),
         "live": None, "allow": ["placed.campfire"]},
        {"id": "typed_recolour", "kind": "recolour a named thing (typed, nothing clicked)", "base": "typed_campfire", "prompt": "make the campfire's flames blue", "supp": True,
         "spec": lambda s, c: len(placed(s)) == 1 and any("blue" in json.dumps({k: v for k, v in i.items() if k != "name"}).lower() for i in placed(s)),   # a colour, not a second fire called "blue glow"
         "live": None, "allow": ["placed.campfire"]},
        # the two that never rebuild
        {"id": "dial_fog", "kind": "live dial (no rebuild)", "base": "B", "prompt": "make the fog thicker", "hot": True},
        {"id": "live_drop", "kind": "drag and drop (live, no rebuild)", "base": "B", "prompt": "drop a bench from the palette", "drop": "bench", "at": (4, 4)},
    ]


PATCH_JS = """new Promise(res => { const fg = window.__scene.fog, vis = f => !f ? null : f.density !== undefined ? -f.density : f.far, before = vis(fg);
  const kind = !fg ? 'none' : fg.isFogExp2 ? 'exp2' : 'linear';
  addEventListener('message', e => { if (e.data && e.data.type === 'fs-patched') res(JSON.stringify({ before, fog: kind, after: vis(window.__scene.fog), ok: e.data.ok, applied: e.data.applied })); });
  window.postMessage({ type: 'fs-patch', patch: __PATCH__ }, '*');
  setTimeout(() => res(JSON.stringify({ before, timeout: true })), 4000); })"""
DROP_JS = """new Promise(res => { const count = () => { let n = 0; window.__scene.traverse(o => { const t = o.userData && o.userData.fsTag; if (t && t.type === 'placed' && t.name === '__KIND__') n++; }); return n; };
  const before = count();
  addEventListener('message', e => { if (e.data && e.data.type === 'fs-spawned') res(JSON.stringify({ before, after: count(), ok: e.data.ok, err: e.data.err || null })); });
  window.postMessage({ type: 'fs-spawn', kind: '__KIND__', x: __X__, z: __Z__ }, '*');
  setTimeout(() => res(JSON.stringify({ before, after: count(), timeout: true })), 4000); })"""
# what a click reports, over a grid of the screen (the Inspector's own pick, window.__game.pick)
PICK_JS = """new Promise(res => { const got = {}; let sent = 0, back = 0;
  addEventListener('message', e => { const d = e.data; if (d && d.type === 'fs-pick') { back++; const k = d.target.type + ':' + d.target.name; got[k] = (got[k] || 0) + 1; } });
  for (let y = 20; y < innerHeight; y += 36) for (let x = 20; x < innerWidth; x += 36) { sent++; window.__game.pick(x, y); }
  setTimeout(() => res(JSON.stringify({ sent, answered: back, no_answer: sent - back, picks: got })), 1500); })"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids"); ap.add_argument("--bases"); ap.add_argument("--out", default=os.path.join(HERE, "results"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    given = dict(kv.split("=") for kv in a.bases.split(",")) if a.bases else {}
    jobs, specs, lives, base_rows = {}, {}, {}, {}
    for name, (prompt, seed) in BASES.items():
        if name in given:
            jid, secs = int(given[name]), 0
        else:
            jid, job, spec, secs = bench.build(prompt, seed)
            if not spec:
                print(f"base {name} did not build: {job.get('status')} {job.get('error')}", flush=True)
                base_rows[name] = {"prompt": prompt, "job": jid, "built": False, "error": job.get("error")}
                continue
        jobs[name] = jid; specs[name] = full_spec(jid); lives[name] = probe(jid)
        base_rows[name] = {"prompt": prompt, "job": jid, "built": True, "seconds": secs, "snapshot": snapshot(specs[name]),
                           "live_error": lives[name].get("error"), "picks": probe(jid, js=PICK_JS)}
        print(f"base {name} job {jid} {secs:.0f}s hero at {lives[name].get('pos')} picks {base_rows[name]['picks']}", flush=True)
    rows = []
    for E in EDITS():
        if a.ids and E["id"] not in a.ids.split(",") and not any(x.get("base") == E["id"] and x["id"] in a.ids.split(",") for x in EDITS()):
            continue
        row = {"id": E["id"], "kind": E["kind"], "prompt": E["prompt"], "base": E["base"], "supp": bool(E.get("supp"))}
        rows.append(row)
        if E["base"] not in jobs:
            row.update(worked=False, why=f"could not be tried: the edit it builds on ({E['base']}) failed, so there was nothing to click"); print(E["id"], row["why"], flush=True); continue
        bj, bs, bl = jobs[E["base"]], specs[E["base"]], lives[E["base"]]
        row["base_job"] = bj
        root = E["base"]
        while root not in BASES:
            root = next(x["base"] for x in EDITS() if x["id"] == root)
        hx, hz = ((lives[root].get("pos") or [0, 0, 0])[0], (lives[root].get("pos") or [0, 0, 0])[2])
        ctx = {}
        body = {"prompt": E["prompt"], "base_job_id": bj}
        if isinstance(E.get("at"), tuple):
            ctx["p1"] = (round(hx + E["at"][0], 2), round(hz + E["at"][1], 2))
        elif isinstance(E.get("at"), str):
            n = live_npc(bl, E["at"].split(":")[1])
            ctx["p1"] = (n[0]["x"], n[0]["z"]) if n else (round(hx + 3, 2), round(hz + 3, 2))
            row["clicked_live_body"] = bool(n)
        if "p1" in ctx and not E.get("drop"):
            body.update(at_x=ctx["p1"][0], at_z=ctx["p1"][1])
            if E.get("target"):
                body["at_target"] = E["target"]
        if E.get("at2"):
            ctx["p2"] = (round(hx + E["at2"][0], 2), round(hz + E["at2"][1], 2))
            body.update(at_x2=ctx["p2"][0], at_z2=ctx["p2"][1])
        if E.get("rule"):
            body.update(rule_index=E["rule"][0], rule_name=E["rule"][1], rule_on=E["rule"][2])
        row["request"] = body
        t0 = time.time()
        if E.get("drop"):                    # the palette drop: the running game builds it at once
            r = probe(bj, js=DROP_JS.replace("__KIND__", E["drop"]).replace("__X__", str(ctx["p1"][0])).replace("__Z__", str(ctx["p1"][1])))
            row.update(live_result=r, landed=None, live=bool(r.get("ok") and (r.get("after") or 0) > (r.get("before") or 0)), lost=[],
                       note="live only: it is in the running game until the page reloads; the studio stages 'place a bench here' for Apply edit to keep it")
            row["worked"] = bool(row["live"])
            print(f"{E['id']:18} live drop {r}", flush=True)
            continue
        try:
            resp = bench.post("/api/game/export", body)
        except Exception as ex:  # noqa: BLE001
            row.update(worked=False, why=f"the request failed: {ex}"); print(E["id"], row["why"], flush=True); continue
        if E.get("hot"):
            row["response"] = resp
            if not resp.get("hot"):
                # it went to a rebuild instead: let it finish so nothing is left running, and say so
                j = wait_job(resp.get("job_id"), t0)
                row.update(worked=False, landed=False, job=resp.get("job_id"), why=f"expected a live patch, got a rebuild ({j.get('status')})")
                print(E["id"], row["why"], flush=True); continue
            r = probe(bj, js=PATCH_JS.replace("__PATCH__", json.dumps(resp.get("patch"))))
            row.update(live_result=r, landed=None, lost=[], live=bool(r.get("ok") and r.get("after") is not None and r.get("before") is not None and r["after"] < r["before"]),
                       note="live only: the patch is applied to the running game and is not written to the spec, so a later rebuild starts from the old value")
            row["worked"] = bool(row["live"])
            print(f"{E['id']:18} hot patch {resp.get('patch')} {r}", flush=True)
            continue
        if resp.get("hot"):
            row.update(worked=False, landed=False, response=resp, why="the studio answered with a live dial patch and did not rebuild"); print(E["id"], row["why"], flush=True); continue
        jid = resp.get("job_id")
        j = wait_job(jid, t0)
        row.update(job=jid, seconds=round(time.time() - t0, 1), status=j.get("status"), notes=j.get("notes"), error=j.get("error"))
        if j.get("status") != "complete":
            try:
                row["trace"] = (bench.get(f"/api/game/jobs/{jid}").get("trace") or "")[-700:]
            except Exception:  # noqa: BLE001
                pass
            row.update(worked=False, landed=False, why=f"the rebuild {j.get('status')}: {str(j.get('error'))[:200]}"); print(E["id"], row["why"], flush=True); continue
        spec = full_spec(jid)
        pr = probe(jid)
        jobs[E["id"]], specs[E["id"]], lives[E["id"]] = jid, spec, pr
        try:
            landed = bool(E["spec"](spec, ctx))
        except Exception as ex:  # noqa: BLE001
            landed = False; row["spec_check_error"] = str(ex)
        lv = None
        if pr.get("error"):
            row["live_error"] = pr["error"]
        elif E.get("live"):
            try:
                lv = bool(E["live"](pr, ctx))
            except Exception as ex:  # noqa: BLE001
                row["live_check_error"] = str(ex)
        lost = losses(snapshot(bs), snapshot(spec), E["allow"])
        row.update(landed=landed, live=lv, lost=lost, runs=not pr.get("error"),
                   after={"hero": (spec.get("player") or {}).get("name"), "sky": (spec.get("world") or {}).get("sky"), "weather": (spec.get("world") or {}).get("weather"),
                          "entities": [f"{e.get('name')} {e.get('behavior')} x{e.get('count')}" for e in spec.get("entities") or []],
                          "objectives": [f"{o.get('kind')} {o.get('label')} x{o.get('count')}" for o in spec.get("objectives") or []],
                          "placed": [f"{i.get('kind')}@{i.get('x')},{i.get('z')}" for i in placed(spec)][:12], "placed_n": len(placed(spec))},
                   worked=bool(landed and lv is not False and not lost and not pr.get("error")))
        print(f"{E['id']:18} job {jid} {row['seconds']:5.0f}s landed={landed} live={lv} lost={lost} worked={row['worked']}", flush=True)
        if not a.ids:
            json.dump({"bases": base_rows, "edits": rows}, open(os.path.join(a.out, "edit.json"), "w", encoding="utf-8"), indent=1, default=str)
    jp = os.path.join(a.out, "edit.json")
    if a.ids and os.path.exists(jp):         # a partial run keeps the other rows of the last full one
        old = json.load(open(jp, encoding="utf-8"))
        ran = {r["id"] for r in rows if "request" in r or r.get("job")}
        order = [e["id"] for e in EDITS()]
        keep = [r for r in old.get("edits", []) if r["id"] not in ran]
        rows = sorted(keep + [r for r in rows if r["id"] in ran], key=lambda r: order.index(r["id"]) if r["id"] in order else 99)
        base_rows = {**old.get("bases", {}), **{k: v for k, v in base_rows.items() if k not in old.get("bases", {})}}
    json.dump({"bases": base_rows, "edits": rows}, open(jp, "w", encoding="utf-8"), indent=1, default=str)
    write_md(base_rows, rows, a.out)


def write_md(base_rows, rows, out):
    def yn(v):
        return "n/a" if v is None else ("yes" if v else "NO")
    supp = [r for r in rows if r.get("supp")]
    main_rows = [r for r in rows if not r.get("supp")]
    ok = sum(1 for r in main_rows if r.get("worked"))
    L = ["# The edit benchmark", "",
         f"{len(main_rows)} edits driven through the studio's own edit call (POST /api/game/export with base_job_id and the clicked point), no UI. "
         f"**Edits that worked: {ok} of {len(main_rows)}.** Worked means: the change is in the rebuilt game's spec, the running game does not "
         f"contradict it, and nothing else that was named changed. 'live' is n/a where the running game cannot say (weather, colour, a rule). "
         f"An edit that could not be tried because the edit before it failed counts as not worked."
         + (f" Below the line, {len(supp)} more edits typed with nothing clicked (not in the count): {sum(1 for r in supp if r.get('worked'))} of {len(supp)} worked." if supp else ""), "",
         "Base games: " + "; ".join(f"{k} = \"{v.get('prompt')}\" (job {v.get('job')})" for k, v in base_rows.items()), "",
         "| edit | kind | on | job | s | landed (spec) | live | nothing else lost | worked | what went wrong |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in main_rows + supp:
        wrong = r.get("why") or ""
        if r.get("supp"):
            r = dict(r, kind="(supplement) " + r["kind"])
        if r.get("lost"):
            wrong += ("; " if wrong else "") + "changed besides: " + "; ".join(r["lost"])[:300]
        if r.get("landed") is False and not r.get("why"):
            wrong += ("; " if wrong else "") + "the change is not in the rebuilt spec"
        if r.get("live") is False:
            wrong += ("; " if wrong else "") + "not in the running game"
        if r.get("live_error"):
            wrong += ("; " if wrong else "") + "the rebuilt game did not answer the probe: " + str(r["live_error"])[:80]
        if r.get("note"):
            wrong += ("; " if wrong else "") + r["note"]
        L.append(f"| {r['prompt']} | {r['kind']} | {r['base']} | {r.get('job', '')} | {r.get('seconds', '')} | {yn(r.get('landed'))} | {yn(r.get('live'))} | "
                 f"{yn(None if r.get('lost') is None else not r['lost'])} | {yn(r.get('worked'))} | {wrong} |")
    L += ["", "## What a click reports", "",
          "A grid of clicks over each base game's first view, through the Inspector's own pick (window.__game.pick). "
          "Every answer is a tagged thing or 'ground'; a click with no answer hit nothing (the sky).", ""]
    for k, v in base_rows.items():
        L.append(f"- {k} (job {v.get('job')}): {json.dumps(v.get('picks'))}")
    open(os.path.join(out, "edit.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
