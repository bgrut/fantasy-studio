"""Build chosen benchmark sentences once with the seed of the last run and print each build's notes.

    python tools/bench/rebuild.py id [id ...]      (from backend/, the studio running on 8789)
"""
import json, os, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
API = "http://127.0.0.1:8789"
def call(path, body=None):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body is not None else None, headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())
prompts = {p["id"]: p for p in json.load(open(os.path.join(HERE, "prompts.json"), encoding="utf-8"))}
last = {r["id"]: r for r in json.load(open(os.path.join(HERE, "results", "bench.json"), encoding="utf-8"))}
ids = {}
for i in sys.argv[1:]:
    r = call("/api/game/export", {"prompt": prompts[i]["prompt"], "seed": last[i]["seed"]})
    ids[i] = r.get("job_id") or r.get("id")
for i, jid in ids.items():
    while True:
        j = call(f"/api/game/jobs/{jid}"); j = j.get("job", j)
        if j.get("status") in ("complete", "failed", "error"): break
        time.sleep(3)
    print(f"== {i} job {jid} {j.get('status')}")
    for n in j.get("notes", []): print("   -", n[:400])
    try:
        s = call(f"/games/job_{jid}/dist/spec.json")
        print("   HERO", s["player"].get("name"), s["player"].get("mode"), s["player"].get("ride"))
        for e in s.get("entities", []): print("   ENT", e.get("name"), e.get("count"), e.get("behavior"))
        for o in s.get("objectives", []): print("   OBJ", o.get("kind"), o.get("label"), o.get("count"))
    except Exception as ex: print("   no spec", ex)
print("IDS", json.dumps(ids))
