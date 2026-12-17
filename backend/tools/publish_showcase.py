"""Publish built games to the share hub as playable links: one project per game, exported afresh, uploaded, listed.
usage (from backend/, the studio running):  python tools/publish_showcase.py 10426 "10457=Pixel Pumpkin Harvest" ...
       "10426=Desert Tank Assault@ce99760b" publishes over the game already at that id: the link stays, the build is new
Prints one line per game: job, title, link. Publishing is public; run it only for games meant to be seen."""
import json, os, sys, urllib.request
API = os.environ.get("FS_API", "http://127.0.0.1:8789")
def call(path, body=None, timeout=1800):
    req = urllib.request.Request(API + path, data=json.dumps(body or {}).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"}, method="POST" if body is not None else "GET")
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read())
for arg in sys.argv[1:]:
    jid, _, title = arg.partition("=")
    title, _, gid = title.partition("@")
    job = call(f"/api/game/jobs/{jid}"); job = job.get("job", job)
    title = title or (job.get("spec_resolved") or {}).get("title") or f"game {jid}"
    pid = call("/api/game/projects", {"name": title})["project"]["id"]
    call(f"/api/game/projects/{pid}/levels", {"job_id": int(jid)})
    ex = call(f"/api/game/projects/{pid}/export", {})
    pub = call("/api/share/publish/game", {"project_id": pid, "title": title, "description": (job.get("prompt") or "")[:300], **({"game_id": gid} if gid else {})})
    print(f"{jid} | {title} | {ex.get('zip_mb')} MB zip | {pub.get('files')} files | {pub.get('url')}", flush=True)
