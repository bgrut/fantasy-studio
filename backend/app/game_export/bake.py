"""Bake a game-ready ANIMATION SET onto a Studio hero: auto-rig once, retarget
each CMU clip IN-PLACE onto its own NLA track (idle/walk/run...), export ONE
animated glTF whose named animations the web runtime switches between.

CPU-only — needs the headless Blender bridge (port 9876) but never the dGPU,
so this runs while the graphics card is down. Reuses the validated Tier A+B
rig (adaptive arm bones + voxel-proxy skin) from app.orchestrator.mocap_retarget.
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from app.orchestrator import mocap_retarget as M

BACKEND_ROOT = Path(__file__).resolve().parents[2]


def ensure_bridge(verbose: bool = True) -> bool:
    """Blender bridge self-heal: the headless Blender behind the bridge dies
    sometimes (flaky iGPU driver, crashes, restarts) and every bake after
    that fails silently as 'generation failed'. Try to connect; if down,
    relaunch the headless instance and wait for it. The wolf of 2026-07-06
    took 40 CPU-minutes to generate and then vanished because of this."""
    from app.mcp import bridge
    # ALIVE IS NOT ENOUGH (2026-10-02). A socket that accepts is not a Blender
    # that answers: after a heavy optimise timed out, Blender went on grinding
    # through it, the bridge "came back up", and every op behind it timed out
    # in turn, so the woman's and the castaway's rigs never baked. The test is
    # an answered ping; a Blender that is up but will not answer is our own
    # headless one stuck on abandoned work, and it is restarted.
    try:
        bridge.connect(timeout=8)
        if bridge.ping(timeout=30):
            return True
        stuck = True
    except Exception:
        stuck = False
    if stuck:
        killed = _kill_headless_blender()
        if verbose:
            print(f"[bake] blender bridge up but not answering: restarted ({killed} stuck instance(s) stopped)")
    elif verbose:
        print("[bake] blender bridge down — relaunching headless instance")
    try:
        bridge.disconnect()
    except Exception:
        pass
    import subprocess
    import time
    exe = r"C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
    # (2026-12-10) the machine may carry another Blender than the one written here (5.3 after the
    # reinstall): where that path is not on disk, the one config.py found by looking is used
    if not __import__("os").path.exists(exe):
        try:
            from app.config import BLENDER_EXE as _found_blender
            exe = str(_found_blender)
        except Exception:
            pass
    try:
        from app.main import get_setting   # lazy: avoids circular import at load time
        exe = get_setting("blender_executable_path") or exe
    except Exception:
        pass
    # (2026-12-10) and a saved setting can name a Blender that is gone too (the old machine's 5.1)
    if not __import__("os").path.exists(exe):
        try:
            from app.config import BLENDER_EXE as _found_blender2
            exe = str(_found_blender2)
        except Exception:
            pass
    try:
        subprocess.Popen(
            [exe, "--background", "--python",
             str(BACKEND_ROOT / "scripts" / "headless_bridge_startup.py")],
            cwd=str(BACKEND_ROOT),
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        # back means answering, not listening (up to ~90 s for addon boot)
        if bridge.wait_until_ready(timeout=90, poll_interval=2.0):
            if verbose:
                print("[bake] bridge back up")
            return True
    except Exception:
        pass
    if verbose:
        print("[bake] bridge relaunch FAILED — bake cannot proceed")
    return False


def _kill_headless_blender() -> int:
    """Stop the headless Blender instances this backend launched (and only
    those: a Blender the user has open never runs the startup script)."""
    n = 0
    try:
        import psutil
        for p in psutil.process_iter(["name", "cmdline"]):
            try:
                if "blender" in (p.info["name"] or "").lower() and any(
                        "headless_bridge_startup" in (c or "") for c in (p.info["cmdline"] or [])):
                    p.kill(); n += 1
            except Exception:  # noqa: BLE001
                continue
        if n:
            import time
            time.sleep(2)
    except Exception:  # noqa: BLE001
        pass
    return n

# default game clip set: state name -> (CMU bvh, frames at 24fps). Derived
# from assets/mocap/catalog.json so this and the retargeter's action table
# cannot drift; see mocap_retarget.game_clip_set.
DEFAULT_CLIPS = M.game_clip_set()
IDLE_FRAMES = 72


def _call(reg, label, code):
    res = reg.call("execute_python", {"code": code})
    raw = res.get("result") if isinstance(res, dict) else None
    try:
        return json.loads(raw) if isinstance(raw, str) else raw
    except Exception:
        return raw


# reset pose + push the freshly-baked action onto its own NLA track
_PUSH_NLA = r'''
import bpy, json
rig=bpy.data.objects.get("HeroRig")
ad=rig.animation_data
act=ad.action if ad else None
out={"ok":False}
if act:
    act.name="__NAME__"
    tr=ad.nla_tracks.new(); tr.name="__NAME__"
    tr.strips.new("__NAME__", 1, act)
    ad.action=None
    for pb in rig.pose.bones:            # clean slate for the next clip
        pb.rotation_quaternion=(1,0,0,0); pb.rotation_euler=(0,0,0); pb.location=(0,0,0)
    bpy.context.view_layer.update()
    out={"ok":True,"clip":"__NAME__","fcurves":-1}
__result__=json.dumps(out)
'''

# procedural idle: subtle breathing sway, exact-loop (whole sine cycles)
_IDLE_CODE = r'''
import bpy, json, math
from mathutils import Quaternion, Vector, Matrix
rig=bpy.data.objects.get("HeroRig")
TOTAL=__TOTAL__
for pb in rig.pose.bones: pb.rotation_mode="QUATERNION"
sc=bpy.context.scene; sc.frame_start=1
# ARMS DOWN (Phase 63): generated bipeds REST in a T-pose, so an idle that
# only sways around rest SHOWS the T-pose whenever the player stands still
# (the Mountain Dog Duty screenshot). Aim each upper arm mostly down, kept in
# its own outward plane so hands clear the thighs; the forearm/hand chain
# inherits. The CMU walk/run/attack clips already pose arms correctly.
armQ={}
for s in ("L","R"):
    p=rig.pose.bones.get("uparm_"+s)
    if not p: continue
    rest=p.bone.matrix_local
    d0=(rest.to_3x3() @ Vector((0,1,0))).normalized()
    dv=Vector((d0.x*0.22, d0.y*0.10, -1.0)).normalized()
    q=d0.rotation_difference(dv)
    p.matrix=Matrix.Translation(p.bone.head_local) @ ((q.to_matrix() @ rest.to_3x3()).to_4x4())
    armQ["uparm_"+s]=p.rotation_quaternion.copy()
sway={"spine":(0.020,'X'),"chest":(0.028,'X'),"head":(0.014,'X'),
      "uparm_L":(0.018,'Y'),"uparm_R":(0.018,'Y')}
AX={'X':(1,0,0),'Y':(0,1,0)}
for i in range(TOTAL):
    f=1+i; t=i/TOTAL
    for name,(amp,ax) in sway.items():
        pb=rig.pose.bones.get(name)
        if not pb: continue
        a=amp*math.sin(2*math.pi*t)        # one full cycle -> seamless loop
        qs=Quaternion(AX[ax], a)
        pb.rotation_quaternion=(armQ[name] @ qs) if name in armQ else qs
        pb.keyframe_insert("rotation_quaternion",frame=f)
__result__=json.dumps({"ok":True,"frames":TOTAL})
'''

_EXPORT_CODE = r'''
import bpy, json
rig=bpy.data.objects.get("HeroRig"); o=bpy.data.objects.get("__HERO__")
bpy.ops.object.select_all(action='DESELECT')
o.select_set(True); rig.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=r"__OUT__", use_selection=True,
                          export_animation_mode='NLA_TRACKS',
                          export_animations=True, export_skins=True,
                          export_yup=True, export_apply=False)
tracks=[t.name for t in rig.animation_data.nla_tracks] if rig.animation_data else []
__result__=json.dumps({"ok":True,"out":r"__OUT__","tracks":tracks})
'''


# ── QUADRUPED rig+skin: the video pipeline's validated recipe (motion_rig
# _QUADRUPED_GAIT rig section) — head-end check, per-quadrant foot detection,
# 11-bone skeleton, soft 1/d^3 nearest-bone skin. Gait is baked separately so
# each clip (walk/run) lands on its own NLA track.
_QUAD_RIG_CODE = r'''
import bpy, math, json
import numpy as np
from mathutils import Vector
o = bpy.data.objects.get("Hero")
if o is None or o.type != "MESH":
    __result__ = json.dumps({"ok": False, "reason": "no hero mesh"})
else:
    def _readV():
        mw = o.matrix_world
        return np.array([list(mw @ v.co) for v in o.data.vertices], dtype=np.float64)
    V = _readV()
    _Z = V[:, 2]; _Y = V[:, 1]
    _z0, _z1 = _Z.min(), _Z.max(); _hi = _Z > _z0 + 0.62 * (_z1 - _z0)
    if int(_hi.sum()) > 20 and float(_Y[_hi].mean()) < float((_Y.min() + _Y.max()) / 2.0):
        o.rotation_euler.z += math.pi
        bpy.context.view_layer.update()
        V = _readV()
    X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
    xmin, xmax = X.min(), X.max(); ymin, ymax = Y.min(), Y.max(); zmin, zmax = Z.min(), Z.max()
    cx = (xmin + xmax) / 2.0; ymid = (ymin + ymax) / 2.0
    L = ymax - ymin; W = xmax - xmin; H = zmax - zmin
    body_z = zmin + H * 0.60; knee_z = zmin + H * 0.30; foot_z = zmin + 0.01 * H
    head_y = ymax; back_y = ymin + L * 0.28; front_y = ymin + L * 0.70
    bottom = Z < (zmin + 0.40 * H)
    feet = {}
    for fb, ysel in (("F", Y > ymid), ("B", Y <= ymid)):
        for side, xsel in (("L", X <= cx), ("R", X > cx)):
            msk = bottom & ysel & xsel
            if int(msk.sum()) > 4:
                feet[fb + side] = (float(X[msk].mean()), float(Y[msk].mean()))
            else:
                feet[fb + side] = (cx + (W * 0.28 if side == "R" else -W * 0.28),
                                   front_y if fb == "F" else back_y)
    # NOTE (Phase 56, tested + rejected): anchoring leg columns at the true
    # foot clusters (bottom-15% centroid) was measured WORSE on the morph
    # harness (bear 0.702->0.738, cat 0.613->0.640) — it drags the thigh top
    # away from the upper-leg mass and increases bleed. The broad bottom-40%
    # centroid places the whole COLUMN better for binding. Keep as-is.
    arm = bpy.data.armatures.new("HeroRig"); rig = bpy.data.objects.new("HeroRig", arm)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig; rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.edit_bones
    segs = []
    def mk(name, h, t, parent=None, deform=True):
        b = eb.new(name); b.head = Vector(h); b.tail = Vector(t)
        if parent: b.parent = parent
        if deform: segs.append((name, np.array(h, dtype=np.float64), np.array(t, dtype=np.float64)))
        return b
    root = mk("root", (cx, ymid, body_z), (cx, ymid + 0.05 * max(L, 1e-3), body_z), deform=False)
    spine = mk("spine", (cx, back_y, body_z), (cx, front_y, body_z), root)
    mk("neck", (cx, front_y, body_z), (cx, head_y, zmax * 0.80 + zmin * 0.20), spine)
    mk("tail", (cx, back_y, body_z), (cx, ymin, body_z * 0.7 + zmin * 0.3), spine)
    LEGMAP = {}
    for key, (fx, fy) in feet.items():
        th = mk("thigh_" + key, (fx, fy, body_z), (fx, fy, knee_z), spine)
        sh = mk("shin_" + key, (fx, fy, knee_z), (fx, fy, foot_z), th, True)
        LEGMAP[key] = (th.name, sh.name)
    bpy.ops.object.mode_set(mode="OBJECT")
    names = [s[0] for s in segs]
    dmat = np.empty((len(V), len(segs)), dtype=np.float64)
    for bi, (nm, h, t) in enumerate(segs):
        seg = t - h; L2 = max(float(seg @ seg), 1e-9)
        u = np.clip(((V - h) @ seg) / L2, 0.0, 1.0)
        proj = h[None, :] + u[:, None] * seg[None, :]
        dmat[:, bi] = np.linalg.norm(V - proj, axis=1)
    # SKIN V2 (Phase 54): same-side/end constraints + geodesic leg distance.
    # Any failure falls back to the untouched Euclidean dmat above.
    _s2status = "off"
    if __SKINV2__:
        try:
            dmat = _s2_refine_dmat(dmat, V, segs, names, o)
            _s2status = "refined"
        except Exception as _s2e:
            _s2status = "refine_failed: %s: %s" % (type(_s2e).__name__, _s2e)
    K = min(3, dmat.shape[1])
    idxK = np.argsort(dmat, axis=1)[:, :K]
    dK = np.take_along_axis(dmat, idxK, 1)
    wK = 1.0 / np.maximum(dK, 1e-6) ** 3
    wK /= wK.sum(1, keepdims=True)
    wK[wK < 0.12] = 0.0
    wK /= np.maximum(wK.sum(1, keepdims=True), 1e-9)
    # SKIN V2 (Phase 54): Laplacian weight smoothing + max-4-influence clamp.
    if __SKINV2__:
        try:
            wK, idxK = _s2_smooth(wK, idxK, len(segs), V, o)
            _s2status += "+smoothed"
        except Exception as _s2e:
            _s2status += "; smooth_failed: %s: %s" % (type(_s2e).__name__, _s2e)
    amod = o.modifiers.new("HeroArmature", "ARMATURE"); amod.object = rig
    for bi, nm in enumerate(names):
        wv = (wK * (idxK == bi)).sum(1)
        lv = np.where(wv > 1e-4)[0]
        if not len(lv): continue
        vg = o.vertex_groups.get(nm) or o.vertex_groups.new(name=nm)
        q = np.round(wv[lv] * 63).astype(np.int64)
        for level in np.unique(q):
            if level == 0: continue
            vg.add(lv[q == level].tolist(), float(level) / 63.0, "REPLACE")
    # SKIN HEAT (Phase 71 experiment, FS_SKIN_HEAT): Blender's bone-heat auto
    # weights FAIL on raw TRELLIS topology (0 verts) but succeed on a
    # watertight VOXEL-REMESHED proxy of the same shape. Compute heat weights
    # on the proxy, then DataTransfer them onto the detailed hero (nearest
    # face-interpolated) — clean-topology weights, original mesh untouched.
    # Any failure keeps the manual weights already assigned above.
    _heat_status = "off"
    if __SKINHEAT__:
        try:
            bpy.ops.object.mode_set(mode="OBJECT")
            bpy.ops.object.select_all(action='DESELECT')
            o.select_set(True); bpy.context.view_layer.objects.active = o
            bpy.ops.object.duplicate()
            proxy = bpy.context.view_layer.objects.active
            proxy.name = "HeroProxy"
            proxy.modifiers.clear()
            # INSTANT-MESHES PROXY (Phase 105, the KEYSTONE unblocked): a
            # clean QUAD retopo beats the voxel blob for heat weights —
            # edge loops follow the limbs, so shoulder/armpit weights stop
            # bleeding. BSD-3 binary at tools/instant-meshes. Any failure
            # falls back to the proven voxel proxy below.
            _im_ok = False
            try:
                import subprocess as _sp, os as _os, tempfile as _tf
                _im = r"__IMEXE__"
                if _im and _os.path.exists(_im):
                    _t1 = _os.path.join(_tf.gettempdir(), "fs_im_src.obj")
                    _t2 = _os.path.join(_tf.gettempdir(), "fs_im_out.obj")
                    bpy.ops.object.select_all(action='DESELECT')
                    proxy.select_set(True)
                    bpy.context.view_layer.objects.active = proxy
                    bpy.ops.wm.obj_export(filepath=_t1,
                        export_selected_objects=True, export_materials=False)
                    _r = _sp.run([_im, _t1, "-o", _t2, "--faces", "9000",
                                  "--deterministic"], capture_output=True,
                                 timeout=180)
                    if _r.returncode == 0 and _os.path.exists(_t2):
                        _before = set(bpy.data.objects)
                        bpy.ops.wm.obj_import(filepath=_t2)
                        _news = [x for x in bpy.data.objects
                                 if x not in _before and x.type == 'MESH']
                        if _news:
                            bpy.data.objects.remove(proxy, do_unlink=True)
                            proxy = _news[0]
                            proxy.name = "HeroProxy"
                            # WATERTIGHT-IFY: bone heat solves a diffusion
                            # problem — open boundaries break it (0 weights
                            # on the raw IM mesh). Weld + fill closes it.
                            bpy.ops.object.select_all(action='DESELECT')
                            proxy.select_set(True)
                            bpy.context.view_layer.objects.active = proxy
                            bpy.ops.object.mode_set(mode='EDIT')
                            bpy.ops.mesh.select_all(action='SELECT')
                            bpy.ops.mesh.remove_doubles(threshold=0.0008)
                            bpy.ops.mesh.fill_holes(sides=0)
                            bpy.ops.mesh.normals_make_consistent(inside=False)
                            bpy.ops.object.mode_set(mode='OBJECT')
                            _im_ok = True
            except Exception:
                _im_ok = False
            if not _im_ok:
                rm = proxy.modifiers.new("VoxRM", "REMESH")
                rm.mode = 'VOXEL'; rm.voxel_size = max(float(H) / 64.0, 0.008)
                bpy.ops.object.modifier_apply(modifier=rm.name)
            for vg in list(proxy.vertex_groups):
                proxy.vertex_groups.remove(vg)
            bpy.ops.object.select_all(action='DESELECT')
            proxy.select_set(True); rig.select_set(True)
            bpy.context.view_layer.objects.active = rig
            bpy.ops.object.parent_set(type='ARMATURE_AUTO')
            _nw = sum(1 for v in proxy.data.vertices if v.groups)
            if _nw < len(proxy.data.vertices) * 0.5:
                raise RuntimeError("heat sparse: %d/%d verts weighted"
                                   % (_nw, len(proxy.data.vertices)))
            # replace the manual weights on the hero with the proxy's
            for vg in list(o.vertex_groups):
                o.vertex_groups.remove(vg)
            bpy.ops.object.select_all(action='DESELECT')
            o.select_set(True); bpy.context.view_layer.objects.active = o
            dt = o.modifiers.new("WDT", "DATA_TRANSFER")
            dt.object = proxy; dt.use_vert_data = True
            dt.data_types_verts = {'VGROUP_WEIGHTS'}
            dt.vert_mapping = 'POLYINTERP_NEAREST'
            dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
            bpy.ops.object.datalayout_transfer(modifier=dt.name)
            bpy.ops.object.modifier_apply(modifier=dt.name)
            bpy.data.objects.remove(proxy, do_unlink=True)
            _heat_status = ("heat_ok_im" if _im_ok else "heat_ok") + "(%d verts)" % _nw
        except Exception as _he:
            _heat_status = "heat_failed: %s: %s" % (type(_he).__name__, _he)
            try:
                _pr = bpy.data.objects.get("HeroProxy")
                if _pr: bpy.data.objects.remove(_pr, do_unlink=True)
            except Exception:
                pass
    __result__ = json.dumps({"ok": True, "legs": list(LEGMAP.keys()), "bones": len(arm.bones),
                             "H": round(float(H), 3), "skin_v2": _s2status,
                             "skin_heat": _heat_status})
'''

# one IN-PLACE trot clip: whole sine cycles -> seamless loop. AMP/STRIDE vary
# per clip (walk vs run); root bob + spine sway match the video-side gait.
_QUAD_CLIP_CODE = r'''
import bpy, math, json
TOTAL=__TOTAL__; STRIDE=__STRIDE__; AMP=__AMP__; GAIT="__GAIT__"
rig=bpy.data.objects.get("HeroRig"); o=bpy.data.objects.get("Hero")
import numpy as np
mw=o.matrix_world
_vs=o.data.vertices; _st=max(1,len(_vs)//200)
zs=[(mw @ _vs[i].co).z for i in range(0,len(_vs),_st)]
H=max(zs)-min(zs) if zs else 1.0
bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode="POSE")
try: bpy.context.preferences.edit.keyframe_new_interpolation_type="LINEAR"
except Exception: pass
pb=rig.pose.bones
for b in pb: b.rotation_mode="XYZ"
# THE GAITS (2026-09-26, LOCOMOTION.md). A walking quadruped is a lateral
# sequence in four beats: a hind foot, then the fore on the same side, then
# the other hind, then its fore, evenly spaced, two or three feet always
# down, the head bobbing twice a stride. A trot is diagonal pairs in two
# beats. A gallop gathers the hinds and then the fores with the spine
# flexing and extending and one suspension a stride. The old generator
# trotted for walk and run alike.
if GAIT=="walk":
    # measured on the first bake: a fore that leads its own hind is a primate's
    # diagonal sequence; a dog's or horse's hind lands first, the same side's
    # fore a quarter stride later (the thigh's forward peak lags its phase by a quarter)
    phase={"BL":0.0,"FL":1.5*math.pi,"BR":math.pi,"FR":0.5*math.pi}
elif GAIT=="gallop":
    phase={"BL":0.0,"BR":0.25*math.pi,"FL":math.pi,"FR":1.25*math.pi}
else:
    phase={"FL":0.0,"BR":0.0,"FR":math.pi,"BL":math.pi}
legs={k.split("_")[1]:None for k in pb.keys() if k.startswith("thigh_")}
for f in range(1, TOTAL+1):
    t=2*math.pi*(f-1)/STRIDE
    for leg in legs:
        ph=phase.get(leg,0.0)
        thn, shn = "thigh_"+leg, "shin_"+leg
        pb[thn].rotation_euler=(AMP*math.sin(t+ph),0,0)
        pb[thn].keyframe_insert("rotation_euler",frame=f)
        pb[shn].rotation_euler=(-0.5*AMP*(1+math.cos(t+ph)),0,0)
        pb[shn].keyframe_insert("rotation_euler",frame=f)
    if GAIT=="walk":
        pb["root"].location=(0,0,0.012*H*abs(math.sin(2*t)))                 # a small ride, four footfalls a stride
        pb["spine"].rotation_euler=(0,0,0.06*math.sin(t))                     # the lateral bend of a walking spine
        if "neck" in pb:
            pb["neck"].rotation_euler=(0.06*math.sin(2*t),0,0)                # the head bobs twice a stride
            pb["neck"].keyframe_insert("rotation_euler",frame=f)
    elif GAIT=="gallop":
        pb["root"].location=(0,0,0.05*H*max(0.0,math.sin(t)))                # the suspension, once a stride
        pb["spine"].rotation_euler=(0.22*math.sin(t+0.5*math.pi),0,0.02*math.sin(t))   # the spine flexes and extends
        if "neck" in pb:
            pb["neck"].rotation_euler=(-0.05*math.sin(t+0.5*math.pi),0,0)     # the head stays level and forward; at 0.12 it flung up at every extension
            pb["neck"].keyframe_insert("rotation_euler",frame=f)
    else:
        pb["root"].location=(0,0,0.03*H*abs(math.sin(t)))
        pb["spine"].rotation_euler=(0,0,0.05*math.sin(t))
    pb["root"].keyframe_insert("location",frame=f)
    pb["spine"].keyframe_insert("rotation_euler",frame=f)
    if "tail" in pb:
        pb["tail"].rotation_euler=(0,0,0.18*math.sin(t*0.5)) if GAIT!="gallop" else (0.10*math.sin(t+0.5*math.pi),0,0.06*math.sin(t*0.5))
        pb["tail"].keyframe_insert("rotation_euler",frame=f)
bpy.ops.object.mode_set(mode="OBJECT")
__result__=json.dumps({"ok":True,"frames":TOTAL,"legs":sorted(legs)})
'''

# quadruped idle: breathing bob + slow tail wag + gentle head dip, exact loop
_QUAD_IDLE_CODE = r'''
import bpy, math, json
rig=bpy.data.objects.get("HeroRig"); TOTAL=__TOTAL__
bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode="POSE")
pb=rig.pose.bones
for b in pb: b.rotation_mode="XYZ"
for i in range(TOTAL):
    f=1+i; t=i/TOTAL
    s1=math.sin(2*math.pi*t); s2=math.sin(4*math.pi*t)
    pb["root"].location=(0,0,0.004*s1)
    pb["root"].keyframe_insert("location",frame=f)
    if "neck" in pb:
        pb["neck"].rotation_euler=(0.03*s1,0,0)
        pb["neck"].keyframe_insert("rotation_euler",frame=f)
    if "tail" in pb:
        pb["tail"].rotation_euler=(0,0,0.22*s2)
        pb["tail"].keyframe_insert("rotation_euler",frame=f)
bpy.ops.object.mode_set(mode="OBJECT")
__result__=json.dumps({"ok":True,"frames":TOTAL})
'''


_OPTIMIZE_CODE = r'''
import bpy, json
import numpy as np
o=bpy.data.objects.get("Hero")
TARGET=__TARGET__
me=o.data
# ONE SURFACE FIRST (2026-09-30). glTF arrives split at every UV seam, about
# 1,300 of them on a TRELLIS atlas, so the shard cleanup below read the body
# as 14,000 "pieces" and the decimation collapsed each fragment on its own:
# a clean 497k-face horse came out in 6,848 pieces with pits all over its
# flank and slivers the height of the animal. Seam duplicates sit at exactly
# the same point; welding them makes one surface again, and UVs, which live
# on the corners, are kept.
import bmesh as _bmw
_b0=_bmw.new(); _b0.from_mesh(me)
_c0=np.array([v.co[:] for v in _b0.verts]) if len(_b0.verts) else np.zeros((1,3))
_bmw.ops.remove_doubles(_b0, verts=_b0.verts[:], dist=float(max(_c0.max(0)-_c0.min(0)))*1e-6)
_b0.to_mesh(me); _b0.free(); me.update()
# SHARD CLEANUP (video-side trellis2_clean port): TRELLIS meshes carry small
# disconnected islands ("strings"/floaters). Rigging them binds junk to bones
# and they smear in motion. Union-find on edges; keep only components >= 1.5%
# of verts (the body + large parts), drop the debris.
nv=len(me.vertices)
if nv>1000:
    par=np.arange(nv, dtype=np.int64)
    def _f(a):
        r=a
        while par[r]!=r: r=par[r]
        while par[a]!=r: par[a],a=r,par[a]
        return r
    ecount=len(me.edges)
    ev=np.empty(ecount*2, dtype=np.int64)
    me.edges.foreach_get("vertices", ev)
    ev=ev.reshape(-1,2)
    for a,b in ev:
        ra,rb=_f(a),_f(b)
        if ra!=rb: par[rb]=ra
    roots=np.array([_f(i) for i in range(nv)])
    uniq,counts=np.unique(roots, return_counts=True)
    keep=set(uniq[counts>=max(int(nv*0.015),50)].tolist())
    kill=np.where(~np.isin(roots, list(keep)))[0]
    if 0 < len(kill) < nv*0.4:
        import bmesh
        bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in kill.tolist()], context='VERTS')
        bm.to_mesh(me); bm.free(); me.update()
dropped=nv-len(me.vertices)
# FUSED-SPIKE (needle) filter — the #125 'strings', ported from the video
# pipeline but WITHOUT the organic skip: game characters can't wear needles.
# A needle is a CHAIN of sparse occupancy cells, long in one axis and tiny in
# the others; ears/tails/fur are dense cells and survive. (Validated on the
# samurai: vertical hair-thin strands through the body.)
nv2=len(me.vertices)
if nv2>1000:
    co=np.empty(nv2*3); me.vertices.foreach_get("co", co); co=co.reshape(-1,3)
    span=float(max(co.max(0)-co.min(0)))
    cellS=span*0.02
    gc=np.floor(co/cellS).astype(np.int64)
    cells,vcell=np.unique(gc, axis=0, return_inverse=True)
    vcell=np.asarray(vcell).reshape(-1)
    cl=cells.tolist()
    cmap={(c[0],c[1],c[2]):k for k,c in enumerate(cl)}
    offs=[(dx,dy,dz) for dx in(-1,0,1) for dy in(-1,0,1) for dz in(-1,0,1) if (dx,dy,dz)!=(0,0,0)]
    ncc=np.zeros(len(cl), dtype=np.int32)
    for _k,_c in enumerate(cl):
        _cnt=0
        for dx,dy,dz in offs:
            if (_c[0]+dx,_c[1]+dy,_c[2]+dz) in cmap: _cnt+=1
        ncc[_k]=_cnt
    tend=np.where(ncc<=6)[0]
    n_spike=0
    if 0 < len(tend) < int(len(cl)*0.6):
        tset=set(tend.tolist())
        cpar=np.arange(len(cl), dtype=np.int64)
        def _cf(a):
            r=a
            while cpar[r]!=r: r=cpar[r]
            while cpar[a]!=r: cpar[a],a=r,cpar[a]
            return r
        for _k in tend.tolist():
            _c=cl[_k]
            for dx,dy,dz in offs:
                _nb=cmap.get((_c[0]+dx,_c[1]+dy,_c[2]+dz))
                if _nb is not None and _nb in tset:
                    _ra,_rb=_cf(_k),_cf(_nb)
                    if _ra!=_rb: cpar[_rb]=_ra
        sroots=np.array([_cf(_k) for _k in tend])
        scell=[]
        for _r in np.unique(sroots):
            _grp=tend[sroots==_r]
            _pts=cells[_grp].astype(np.float64)*cellS
            _e=np.sort(_pts.max(0)-_pts.min(0))
            # needle: long (>=8% span) in ONE axis, hair-thin (<2.5 cells) in
            # the other two — ears/tails are thicker and keep their cells
            if _e[2]>=0.08*span and _e[1]<=cellS*2.5:
                scell.extend(_grp.tolist())
        if scell:
            spk=np.where(np.isin(vcell, scell))[0]
            if 0 < len(spk) <= int(nv2*0.12):
                n_spike=int(len(spk))
                import bmesh
                bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
                bmesh.ops.delete(bm, geom=[bm.verts[i] for i in spk.tolist()], context='VERTS')
                bm.to_mesh(me); bm.free(); me.update()
    dropped+=n_spike
tris0=sum(len(p.vertices)-2 for p in o.data.polygons)
# SAFETY (2026-07-06): a mangled import once exported an 80-tri husk OVER a
# healthy library asset (man.glb, restored from git). If the import looks
# broken, FAIL before the export can overwrite anything.
if tris0 < 500:
    raise RuntimeError(f"import produced only {tris0} tris — refusing to overwrite output")
if tris0>TARGET:
    m=o.modifiers.new("dec","DECIMATE"); m.ratio=max(TARGET/float(tris0),0.02)
    bpy.context.view_layer.objects.active=o; o.select_set(True)
    bpy.ops.object.modifier_apply(modifier="dec")
# NO SLIVERS (2026-09-30). Decimating thin hair sheets (a mane, a tail) leaves
# triangles as long as the animal and a hair wide: the black lines standing
# over the horse. No real surface has one, so a triangle longer than a few
# percent of the model and many times thinner than it is long is cut, and
# whatever the cut leaves floating goes with it; three passes, stricter
# each time. Measured on the horse: 3,617 slivers up to 77% of its length
# became one piece with none longer than 11%, mane and tail intact.
n_sliver=0
for _L, _R in ((0.06, 20.0), (0.025, 15.0), (0.025, 15.0)):
    _b1=_bmw.new(); _b1.from_mesh(me); _b1.faces.ensure_lookup_table()
    if not len(_b1.verts):
        _b1.free(); break
    _c1=np.array([v.co[:] for v in _b1.verts]); _span1=float(max(_c1.max(0)-_c1.min(0))) or 1.0
    _kill=[]
    for _fc in _b1.faces:
        _es=[e.calc_length() for e in _fc.edges]; _Lf=max(_es); _A=_fc.calc_area()
        _h=2.0*_A/max(_Lf,1e-12)
        if _Lf>_L*_span1 and _Lf/max(_h,1e-12)>_R:
            _kill.append(_fc)
    if len(_kill) > 0.2*len(_b1.faces):
        _b1.free(); break                     # a model made of slivers is not this problem: leave it
    _bmw.ops.delete(_b1, geom=_kill, context="FACES")
    n_sliver+=len(_kill)
    # what the cut left floating: loose pieces under half a percent of the model
    _b1.faces.ensure_lookup_table()
    _seen=set(); _small=[]
    _minp=max(40, int(0.005*len(_b1.faces)))
    for _fc in _b1.faces:
        if _fc.index in _seen: continue
        _st=[_fc]; _comp=[]
        while _st:
            _g=_st.pop()
            if _g.index in _seen: continue
            _seen.add(_g.index); _comp.append(_g)
            for _e in _g.edges:
                for _h2 in _e.link_faces:
                    if _h2.index not in _seen: _st.append(_h2)
        if len(_comp)<_minp: _small.extend(_comp)
    if len(_small) < 0.3*len(_b1.faces):
        _bmw.ops.delete(_b1, geom=_small, context="FACES")
    _bmw.ops.delete(_b1, geom=[v for v in _b1.verts if not v.link_faces], context="VERTS")
    _b1.to_mesh(me); _b1.free(); me.update()
tris1=sum(len(p.vertices)-2 for p in o.data.polygons)
# ALPHA REWIRE: TRELLIS hair/fringe strips rely on texture transparency; the
# import/export round-trip can drop the image->Alpha link, rendering the
# transparent strips as solid black "strands". If the base-color image carries
# an alpha channel, wire it to Principled Alpha and keep an alpha-aware blend.
alpha_wired=0
for _mt in me.materials:
    if not (_mt and _mt.use_nodes): continue
    _b=_mt.node_tree.nodes.get("Principled BSDF")
    if not _b: continue
    _ain=_b.inputs.get("Alpha")
    if _ain is None or _ain.is_linked: continue
    _base=_b.inputs.get("Base Color")
    _img=None
    if _base and _base.is_linked:
        _src=_base.links[0].from_node
        if _src.type=="TEX_IMAGE" and _src.image and _src.image.depth==32:
            _img=_src
    if _img is not None:
        _mt.node_tree.links.new(_img.outputs["Alpha"], _ain)
        # CLIP -> glTF alphaMode MASK: hard fragment discard, deterministic in
        # EVERY engine (three.js alphaTest, Godot, Unreal). BLEND left fringe
        # strips visible in three.js despite correct alpha.
        _mt.blend_method='CLIP'
        try: _mt.alpha_threshold=0.5
        except Exception: pass
        alpha_wired+=1
for _mt in me.materials:
    if _mt: _mt.use_backface_culling=True
# NORMALS HYGIENE (realism plan R1.2): generated meshes carry pockets of
# inverted faces that render BLACK under filmic tonemapping (the car-hood
# "black spots"). Recalculate consistent outside-facing normals.
try:
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.context.view_layer.objects.active=o
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
except Exception:
    try: bpy.ops.object.mode_set(mode='OBJECT')
    except Exception: pass
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
bpy.ops.export_scene.gltf(filepath=r"__OUT__", use_selection=True, export_yup=True)
__result__=json.dumps({"ok":True,"tris":[tris0,tris1],"shard_verts_dropped":int(dropped),"slivers_cut":int(n_sliver),
                       "alpha_wired":alpha_wired})
'''


class _RegistryRunner:
    """Adapter: composer texture helpers expect runner.run(name, op, params)."""
    def __init__(self, registry):
        self._r = registry

    def run(self, name, op, params, critical=False):
        return self._r.call(op, params)


def _glb_has_images(glb: str | Path) -> bool:
    import struct as _st
    try:
        with open(glb, "rb") as f:
            f.read(12)
            clen, _ = _st.unpack("<II", f.read(8))
            return bool(json.loads(f.read(clen)).get("images"))
    except Exception:
        return True                      # unsure → don't touch the materials


_DERIVE_NORMALS_CODE = r'''
import bpy, json
import numpy as np
o=bpy.data.objects.get('Hero')
made=0
seen=set()
for mt in (o.data.materials if o else []):
    if not (mt and mt.use_nodes): continue
    nt=mt.node_tree
    b=nt.nodes.get('Principled BSDF')
    if not b or b.inputs['Normal'].is_linked: continue
    base=b.inputs.get('Base Color')
    if not (base and base.is_linked): continue
    src=base.links[0].from_node
    if src.type!='TEX_IMAGE' or not src.image or src.image.name in seen: continue
    img=src.image; seen.add(img.name)
    w,h=img.size
    if w*h==0 or w<64: continue
    px=np.empty(w*h*4, dtype=np.float32)
    img.pixels.foreach_get(px)
    lum=px.reshape(h,w,4)[:,:,:3].mean(2)
    # light blur (3x3 box) so micro-noise doesn't become normal grain
    p=np.pad(lum,1,mode='edge')
    lum=(p[:-2,:-2]+p[:-2,1:-1]+p[:-2,2:]+p[1:-1,:-2]+p[1:-1,1:-1]+p[1:-1,2:]
         +p[2:,:-2]+p[2:,1:-1]+p[2:,2:])/9.0
    # sobel gradients -> tangent-space normal (albedo-as-height approximation)
    p=np.pad(lum,1,mode='edge')
    dx=(p[:-2,2:]+2*p[1:-1,2:]+p[2:,2:]) - (p[:-2,:-2]+2*p[1:-1,:-2]+p[2:,:-2])
    dy=(p[2:,:-2]+2*p[2:,1:-1]+p[2:,2:]) - (p[:-2,:-2]+2*p[:-2,1:-1]+p[:-2,2:])
    S=1.6   # strength: visible relief without embossing
    nx=-dx*S; ny=-dy*S; nz=np.ones_like(dx)
    ln=np.sqrt(nx*nx+ny*ny+nz*nz)
    out=np.empty((h,w,4), dtype=np.float32)
    out[:,:,0]=nx/ln*0.5+0.5; out[:,:,1]=ny/ln*0.5+0.5
    out[:,:,2]=nz/ln*0.5+0.5; out[:,:,3]=1.0
    nimg=bpy.data.images.new(img.name+'_nrm', width=w, height=h, alpha=False)
    nimg.colorspace_settings.name='Non-Color'
    nimg.pixels.foreach_set(out.ravel())
    if max(w,h) > 1024:                     # relief doesn't need albedo res —
        s=1024.0/max(w,h)                   # keeps library GLBs shippable
        nimg.scale(int(w*s), int(h*s))
    nimg.pack()
    tex=nt.nodes.new('ShaderNodeTexImage'); tex.image=nimg
    nm=nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=0.5
    nt.links.new(tex.outputs['Color'], nm.inputs['Color'])
    nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    made+=1
__result__=json.dumps({"ok":True,"normal_maps":made})
'''

# ── ATLAS GUTTERS (2026-09-25) ──────────────────────────────────────────────
# A generated atlas is a crowd of small UV islands with bare BLACK between
# them. Nothing samples that black at full resolution, so the asset looks
# right in a close-up and wrong everywhere else: every mip level averages
# island colour with the void, so each island darkens at its edge, and the
# result reads as dirt on a white coat and as gaps across a face. Worse, the
# normal map is DERIVED from this albedo, so each gutter becomes a cliff in
# the relief as well — a blotch you can light. The fix is the oldest one in
# texturing: push each island's colour outward into the empty space, so the
# average never finds black. Run BEFORE derive_normals.
_PAD_ATLAS_CODE = r'''
import bpy, json
import numpy as np
o=bpy.data.objects.get('Hero')
padded=0; imgs=0; before=[]
seen=set()
for mt in (o.data.materials if o else []):
    if not (mt and mt.use_nodes): continue
    for nd in mt.node_tree.nodes:
        if nd.type!='TEX_IMAGE' or not nd.image or nd.image.name in seen: continue
        img=nd.image; seen.add(img.name)
        # a normal map's flat blue is not a gutter; only colour is padded here
        if (nd.image.colorspace_settings.name or '').lower() not in ('srgb','') : continue
        w,h=img.size
        if w*h==0 or w<64 or h<64: continue
        px=np.empty(w*h*4, dtype=np.float32)
        img.pixels.foreach_get(px)
        px=px.reshape(h,w,4)
        rgb=px[:,:,:3]
        used=rgb.max(2) > (8.0/255.0)      # pure black is the void, not content
        share=float(used.mean()); before.append(round(share,3))
        if used.all() or share < 0.02: continue
        # 16 passes of four-neighbour spread: enough to cover any gutter a
        # mip chain can reach, short enough to leave real black content alone
        for _ in range(16):
            if used.all(): break
            acc=np.zeros_like(rgb); cnt=np.zeros((h,w), dtype=np.float32)
            for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
                sy0,sy1=(max(dy,0), h+min(dy,0)); sx0,sx1=(max(dx,0), w+min(dx,0))
                ty0,ty1=(max(-dy,0), h+min(-dy,0)); tx0,tx1=(max(-dx,0), w+min(-dx,0))
                um=used[sy0:sy1, sx0:sx1]
                acc[ty0:ty1, tx0:tx1] += rgb[sy0:sy1, sx0:sx1] * um[:,:,None]
                cnt[ty0:ty1, tx0:tx1] += um
            grow=(~used) & (cnt > 0)
            if not grow.any(): break
            rgb[grow]=acc[grow] / cnt[grow][:,None]
            used |= grow
            padded+=int(grow.sum())
        px[:,:,:3]=rgb
        img.pixels.foreach_set(px.ravel())
        img.update()
        imgs+=1
__result__=json.dumps({"ok":True,"padded_px":padded,"images":imgs,"coverage_before":before})
'''


# --- FLECKS ARE A MAPPING MISTAKE, NOT A PAINTING ONE (2026-09-25) ---------
# The generator does not paint a picture of the character; it packs one small
# patch per triangle into a sheet, and a few in every hundred point at the
# wrong patch. Skin lands on a triangle of coat, white shirt lands on a
# sleeve, and the body ends up with a rash of flecks that no image filter can
# see, because in the sheet each patch sits among strangers. On the BODY it
# has neighbours. A triangle whose colour disagrees with everything it
# touches, where those neighbours agree with each other, is one of the
# mistakes, and it is pointed at the patch its neighbour uses instead. The
# atlas itself is never edited, so nothing bleeds and nothing is resampled.
_FLECK_CODE = r'''
import bpy, json
import numpy as np
o = bpy.data.objects.get('Hero')
out = {"ok": False}
me = o.data if o and o.type == 'MESH' else None
img = None
for mt in (me.materials if me else []):
    if not (mt and mt.use_nodes):
        continue
    for nd in mt.node_tree.nodes:
        if nd.type == 'BSDF_PRINCIPLED':
            li = nd.inputs['Base Color'].links
            if li and li[0].from_node.type == 'TEX_IMAGE':
                img = li[0].from_node.image
    if img is None:
        for nd in mt.node_tree.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image and (nd.image.colorspace_settings.name or '').lower() in ('srgb', ''):
                img = nd.image; break
    if img is not None:
        break
if me is None or img is None or not me.uv_layers or img.size[0] < 8:
    out = {"ok": True, "flecks": 0, "why": "no colour map to read"}
else:
    me.calc_loop_triangles()
    lt = me.loop_triangles
    nt = len(lt)
    W, H = img.size
    px = np.empty(W * H * 4, dtype=np.float32); img.pixels.foreach_get(px)
    px = px.reshape(H, W, 4)[:, :, :3]
    tv = np.empty(nt * 3, dtype=np.int32); lt.foreach_get("vertices", tv); tv = tv.reshape(-1, 3)
    tl = np.empty(nt * 3, dtype=np.int32); lt.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
    ua = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get("uv", ua)
    ua = ua.reshape(-1, 2)
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)

    cuv = ua[tl].mean(axis=1)
    # blender's V runs up the image, numpy's row index runs down it
    cx = np.clip((cuv[:, 0] % 1.0 * W).astype(np.int64), 0, W - 1)
    cy = np.clip(((1.0 - cuv[:, 1] % 1.0) * H).astype(np.int64), 0, H - 1)
    col = px[cy, cx] * 255.0

    span = float(np.linalg.norm(co.max(axis=0) - co.min(axis=0))) or 1.0
    q = np.round(co / max(span * 1e-4, 1e-9)).astype(np.int64)
    _, weld = np.unique(q, axis=0, return_inverse=True)
    wt = weld.reshape(-1)[tv]
    e = np.sort(np.concatenate([wt[:, [0, 1]], wt[:, [1, 2]], wt[:, [2, 0]]]), axis=1)
    own = np.tile(np.arange(nt), 3)
    order = np.lexsort((own, e[:, 1], e[:, 0]))
    e, own = e[order], own[order]
    same = np.all(e[1:] == e[:-1], axis=1)
    pairs = np.concatenate([np.stack([own[:-1][same], own[1:][same]], 1),
                            np.stack([own[1:][same], own[:-1][same]], 1)]) if same.any() else np.zeros((0, 2), np.int64)
    flecks = 0
    if len(pairs):
        s1 = np.zeros((nt, 3), np.float32); c1 = np.zeros(nt, np.float32)
        np.add.at(s1, pairs[:, 0], col[pairs[:, 1]]); np.add.at(c1, pairs[:, 0], 1.0)
        ring1 = np.where(c1[:, None] > 0, s1 / np.maximum(c1, 1)[:, None], col)
        s2 = np.zeros((nt, 3), np.float32); c2 = np.zeros(nt, np.float32)
        np.add.at(s2, pairs[:, 0], ring1[pairs[:, 1]]); np.add.at(c2, pairs[:, 0], 1.0)
        ring2 = np.where(c2[:, None] > 0, s2 / np.maximum(c2, 1)[:, None], ring1)
        off = np.abs(col - ring2).max(axis=1)
        flat = np.abs(ring1 - ring2).max(axis=1)
        bad = (off > __THRESH__) & (flat < __FLAT__) & (c1 >= 2)
        if bad.any():
            # for each fleck, the neighbour that agrees most with the ring
            # VECTORISED (2026-10-06): this was a Python loop over every edge
            # pair and then one uv_layers.data[i] write per corner; on a raw
            # 470 k-triangle TRELLIS hero it ran past the bridge's ten-minute
            # limit, the optimise was abandoned mid-way, every later call
            # queued behind it and the hero shipped unrigged (barista,
            # snowboarder). Same choice, done in numpy, written back once.
            nd_ = np.abs(col[pairs[:, 1]] - ring2[pairs[:, 0]]).max(axis=1)
            o2 = np.lexsort((nd_, pairs[:, 0]))              # by triangle, then by disagreement
            first = np.ones(len(o2), dtype=bool); first[1:] = pairs[o2[1:], 0] != pairs[o2[:-1], 0]
            best = np.full(nt, -1, dtype=np.int64)
            best[pairs[o2[first], 0]] = pairs[o2[first], 1]
            sel = np.nonzero(bad & (best >= 0))[0]
            if len(sel):
                uvs = ua.copy()
                uvs[tl[sel].reshape(-1)] = np.repeat(cuv[best[sel]], 3, axis=0)
                me.uv_layers.active.data.foreach_set("uv", uvs.reshape(-1))
                flecks = int(len(sel))
            me.update()
    out = {"ok": True, "flecks": int(flecks), "triangles": int(nt)}
__result__ = json.dumps(out)
'''

_DESPECKLE_CODE = r'''
import bpy, json
import numpy as np
o=bpy.data.objects.get('Hero')
healed=0; imgs=0
seen=set()
for mt in (o.data.materials if o else []):
    if not (mt and mt.use_nodes): continue
    for nd in mt.node_tree.nodes:
        if nd.type!='TEX_IMAGE' or not nd.image or nd.image.name in seen: continue
        img=nd.image; seen.add(img.name)
        w,h=img.size
        if w*h==0 or w<64 or h<64: continue
        px=np.empty(w*h*4, dtype=np.float32)
        img.pixels.foreach_get(px)
        px=px.reshape(h,w,4)
        changed=False
        # two healing scales: 8px kills specks; 24px kills the LARGE dark
        # patches (hood blotches) whose 8px neighborhoods are themselves dark
        for B in (8, 24):
            lum=px[:,:,:3].mean(2)
            HB,WB=(h//B)*B,(w//B)*B
            if HB==0 or WB==0: continue
            blk=lum[:HB,:WB].reshape(HB//B,B,WB//B,B).mean((1,3))
            nb=np.repeat(np.repeat(blk,B,0),B,1)
            m=(lum[:HB,:WB] < 0.45*nb) & (nb > 0.18)
            n=int(m.sum())
            if n==0 or n > 0.15*HB*WB: continue
            blkc=px[:HB,:WB,:3].reshape(HB//B,B,WB//B,B,3).mean((1,3))
            nbc=np.repeat(np.repeat(blkc,B,axis=0),B,axis=1)
            sub=px[:HB,:WB,:3]
            sub[m]=nbc[m]
            px[:HB,:WB,:3]=sub
            healed+=n; changed=True
        if changed:
            img.pixels.foreach_set(px.ravel())
            img.update()
            imgs+=1
__result__=json.dumps({"ok":True,"healed_px":healed,"images":imgs})
'''


# ── ORIENTATION GUARANTEE (Phase 57) ────────────────────────────────────────
# The 24-view silhouette gate is best-effort (a belly-up bear once passed at
# IoU 0.34). This closes the loop: geometric feet-down/head-up check on the
# FINAL exported GLB — fresh import, actual verts, no renders — with
# auto-correct + re-export + re-check when clearly inverted. An unverified
# orientation never ships silently.
_ORIENT_VERIFY_CODE = r'''
import bpy, math, json
import numpy as np
from mathutils import Matrix
PAT="__PATTERN__"; FIX=__FIX__; OUT=r"__OUT__"
bpy.ops.import_scene.gltf(filepath=OUT)
meshes=[o for o in bpy.data.objects if o.type=="MESH"]
if not meshes:
    __result__=json.dumps({"ok":False,"reason":"no mesh in GLB"})
else:
    # Force rest pose: raw v.co on a SKINNED glTF mesh is Y-up BIND space —
    # measuring it flipped a correct bear once (2026-07-11). The EVALUATED
    # depsgraph mesh in REST position is true world-space Z-up geometry
    # (same method the quality harness uses).
    for _a in bpy.data.objects:
        if _a.type == "ARMATURE":
            _a.data.pose_position = "REST"
    bpy.context.view_layer.update()
    def _verts():
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        vs=[]
        for o in meshes:
            ev = o.evaluated_get(dg); me = ev.to_mesh()
            mw = ev.matrix_world
            vs += [list(mw @ v.co) for v in me.vertices]
            ev.to_mesh_clear()
        return np.array(vs, dtype=np.float64)
    def _gap(V, zlo, zhi):
        # leg-gap detector (same prior the composer gate uses): the FEET end
        # has a left/right (and front/back) split between limbs; the back/head
        # end is a solid blob. Gap at the TOP => the character is inverted.
        Z=V[:,2]; z0,z1=Z.min(),Z.max(); H=max(z1-z0,1e-6)
        sel=(Z>=z0+zlo*H)&(Z<z0+zhi*H)
        if int(sel.sum())<30: return 0.0
        best=0.0
        for ax in (0,1):
            a=V[sel,ax]; c=float(np.median(a)); hw=max((a.max()-a.min())/2,1e-6)
            fill=float((np.abs(a-c)<0.25*hw).mean())
            best=max(best,1.0-fill)
        return best
    V=_verts()
    bot=_gap(V,0.0,0.40 if PAT=="biped" else 0.35)
    top=_gap(V,0.60 if PAT=="biped" else 0.65,1.0)
    upright = not (top > bot + 0.05)      # only CLEAR inversions fail
    flipped=0
    if not upright and FIX:
        # quadruped: roll 180 about Y (body long axis) keeps the heading;
        # biped: flip about X (the composer prior's proven convention).
        ax = "X" if PAT=="biped" else "Y"
        R=Matrix.Rotation(math.pi,4,ax)
        for o in bpy.data.objects:
            if o.parent is None:
                o.matrix_world = R @ o.matrix_world
        bpy.context.view_layer.update()
        zmin=float(_verts()[:,2].min())
        for o in bpy.data.objects:
            if o.parent is None:
                o.matrix_world = Matrix.Translation((0,0,-zmin)) @ o.matrix_world
        bpy.context.view_layer.update()
        V=_verts()
        bot=_gap(V,0.0,0.40 if PAT=="biped" else 0.35)
        top=_gap(V,0.60 if PAT=="biped" else 0.65,1.0)
        upright = not (top > bot + 0.05)
        flipped=1
        for _a in bpy.data.objects:              # back to POSE before export
            if _a.type == "ARMATURE":
                _a.data.pose_position = "POSE"
        bpy.context.view_layer.update()
        bpy.ops.export_scene.gltf(filepath=OUT, export_animation_mode="NLA_TRACKS",
                                  export_animations=True, export_skins=True,
                                  export_yup=True, export_apply=False)
    __result__=json.dumps({"ok":True,"upright":bool(upright),"flipped":flipped,
                           "bottom_gap":round(bot,3),"top_gap":round(top,3)})
'''


def verify_glb_orientation(glb: str | Path, pattern: str | None, fix: bool = False,
                           verbose: bool = True) -> dict:
    """Orientation TELEMETRY on a final GLB (legged patterns only) — detection
    only, gated off by default (FS_ORIENT_VERIFY=1 to enable).

    AUTO-FIX IS REJECTED BY EVIDENCE (2026-07-11): two independent geometric
    leg-gap detectors (raw-bind-space AND evaluated-rest-space) both produced
    FALSE POSITIVES on known-good rigs — the first flipped a correct polar
    bear twice; the trimesh cross-check false-flagged a correct fox. Vertex
    statistics cannot tell a chunky animal's back from its belly reliably
    (same lesson as the Phase 52 silhouette CoM tiebreak). Orientation is
    guaranteed where it is provable: the 24-view silhouette gate vs the
    REFERENCE IMAGE at bake time (composer) + the feet-down/head-up priors +
    ensure_playable's mtime invalidation. A future render-based verifier
    (final GLB silhouette vs reference) may flag for RE-BAKE — but must never
    flip files in place on a statistical signal."""
    if os.environ.get("FS_ORIENT_VERIFY", "0") != "1":
        return {"ok": True, "skipped": "FS_ORIENT_VERIFY off"}
    if pattern not in ("quadruped", "biped"):
        return {"ok": True, "skipped": pattern or "unknown"}
    from app.mcp import registry, bridge
    try:
        bridge.connect(timeout=8)
        registry.call("reset_scene", {})
        code = (_ORIENT_VERIFY_CODE
                .replace("__PATTERN__", pattern)
                .replace("__FIX__", "1" if fix else "0")
                .replace("__OUT__", str(Path(glb).resolve()).replace("\\", "/")))
        r = _call(registry, "orient_verify", code)
    except Exception as e:  # verify must never kill a bake — but never be silent
        r = {"ok": False, "reason": f"{type(e).__name__}: {e}"}
    if verbose:
        if r and r.get("ok"):
            print(f"[bake] orientation verify: upright={r.get('upright')} "
                  f"flipped={r.get('flipped')} (gaps bottom={r.get('bottom_gap')} "
                  f"top={r.get('top_gap')})")
        else:
            print(f"[bake] orientation verify FAILED to run: {r}")
    return r or {"ok": False}


# HERO MESH BUDGET (Phase 117): 45k tris was tuned for the CPU era. Modern
# GPU-generated meshes + instanced NPCs run 70k comfortably at 120fps — finer
# silhouettes on faces, paws, armor edges for every FUTURE generation/reroll.
def optimize_asset(src_glb: str | Path, out_glb: str | Path, target_tris: int = 70000,
                   height_m: float = 1.0, verbose: bool = True,
                   ref_png: str | Path | None = None,
                   despeckle: bool = False,
                   derive_normals: bool = True,
                   pattern: str | None = None) -> dict:
    """Decimate a raw TRELLIS GLB into a game-budget asset (NPCs/props). Raw
    heroes run ~400k tris; two of those wedge an iGPU. CPU-only via bridge.

    ref_png (2026-07-05 quality round): when the mesh carries NO baked texture
    (TripoSR CPU generations arrive with washed-out vertex colors → ghosts),
    project the SDXL reference photo onto it — the video pipeline's Phase 19
    projection, REUSED — so the exported GLB ships real colors. TRELLIS gens
    already have textures and are left untouched."""
    from app.mcp import registry
    out_glb = Path(out_glb); out_glb.parent.mkdir(parents=True, exist_ok=True)
    if not ensure_bridge(verbose):
        raise RuntimeError("blender bridge unavailable and relaunch failed — "
                           "asset bake cannot run")
    registry.call("reset_scene", {})
    registry.call("import_mesh_file", {
        "filepath": str(src_glb), "name": "Hero", "normalize_size": height_m,
        "ground_to_z0": True, "join": True, "orientation_fix": None})
    if ref_png and Path(ref_png).exists():
        # ORIENTATION GATE (2026-07-06, the no-more-guessing fix): render the
        # mesh at all 24 axis-aligned orientations and BAKE the one whose
        # silhouette best matches the reference image. The runtime stops
        # guessing — assets arrive correct. Same verified machinery the video
        # side has used since Phase 20.
        try:
            from app.orchestrator.composer import _orient_hero_by_reference
            _scratch = out_glb.parent / "_orient_scratch"
            _scratch.mkdir(parents=True, exist_ok=True)
            _og = _orient_hero_by_reference(
                _RegistryRunner(registry), "Hero", str(ref_png), _scratch,
                upright_biped=(pattern == "biped"),
                wheels_down=(pattern == "vehicle"),
                quad_feet_down=(pattern == "quadruped"),
                verbose=verbose)
            if verbose:
                print(f"[bake] orientation gate: ok={_og.get('ok')} "
                      f"iou={_og.get('iou', 0):.2f}")
        except Exception as _oe:
            if verbose:
                print(f"[bake] orientation gate skipped ({type(_oe).__name__}: {_oe})")
        finally:
            shutil.rmtree(out_glb.parent / "_orient_scratch", ignore_errors=True)
        if not _glb_has_images(src_glb):
            try:
                from app.orchestrator.composer import _apply_reference_texture
                _apply_reference_texture(_RegistryRunner(registry), "Hero",
                                         str(ref_png), verbose=verbose)
                if verbose:
                    print(f"[bake] projected reference texture onto {Path(src_glb).name}")
                # TEXTURE V2 (Phase 60, FS_TEX_V2): the flat projection above
                # smears every surface not facing the reference camera (the
                # "half-stretched face"). Re-bake into a smart-UV atlas —
                # photo where trustworthy, pyramid-inpainted fur where not.
                # Failure keeps the v1 texture.
                from . import texture_v2
                if texture_v2.enabled():
                    _t2 = texture_v2.run(
                        "Hero", str(ref_png),
                        str(out_glb.with_suffix("")) + "_atlas.png")
                    if verbose:
                        print(f"[bake] texture v2: {_t2}")
            except Exception as _te:
                if verbose:
                    print(f"[bake] ref projection skipped ({type(_te).__name__}: {_te})")
    if despeckle:
        # heal dark speck clusters baked INTO the albedo (hood "black spots").
        # Vehicles only — organic textures have legitimate small dark features
        # (eyes, nostrils) this rule would eat.
        d = _call(registry, "despeckle", _DESPECKLE_CODE)
        if verbose and d:
            print(f"[bake] despeckle: healed {d.get('healed_px', 0)} px "
                  f"across {d.get('images', 0)} image(s)")
    if pattern in ("biped", "quadruped"):
        fl = _call(registry, "flecks",
                   _FLECK_CODE.replace("__THRESH__", "56").replace("__FLAT__", "44"))
        if verbose and fl:
            print(f"[bake] flecks: {fl.get('flecks', 0):,} of "
                  f"{fl.get('triangles', 0):,} triangles pointed at their neighbour")
    # gutters first: the normal map below is derived from this albedo, so a
    # black gutter left here becomes permanent relief in the lighting.
    pa = _call(registry, "pad_atlas", _PAD_ATLAS_CODE)
    if verbose and pa:
        print(f"[bake] atlas padding: filled {pa.get('padded_px', 0):,} texels "
              f"across {pa.get('images', 0)} image(s), coverage was "
              f"{pa.get('coverage_before')}")
    if derive_normals:
        # PHOTOREAL LADDER step 4 (2026-07-06): derive a tangent-space normal
        # map from the albedo (blur -> sobel -> normal). Approximate but
        # transformative — flat CPU-era textures gain surface relief that
        # responds to every light in both engines. Skipped automatically when
        # a real normal map already exists (GPU-era assets keep theirs).
        nr = _call(registry, "derive_normals", _DERIVE_NORMALS_CODE)
        if verbose and nr:
            print(f"[bake] derived {nr.get('normal_maps', 0)} normal map(s) from albedo")
    r = _call(registry, "optimize",
              _OPTIMIZE_CODE.replace("__TARGET__", str(int(target_tris)))
                            .replace("__OUT__", str(out_glb).replace("\\", "/")))
    if not (r and r.get("ok")):
        raise RuntimeError(f"optimize failed: {r}")
    if verbose:
        mb = out_glb.stat().st_size / 1e6
        print(f"[bake] optimized {Path(src_glb).name}: {r['tris'][0]:,} -> {r['tris'][1]:,} tris, {mb:.1f} MB")
    r["textures"] = repair_textures(out_glb, pattern, verbose=verbose)
    # ORIENTATION GUARANTEE (Phase 57): never ship an unverified orientation.
    r["orientation"] = verify_glb_orientation(out_glb, pattern, verbose=verbose)
    return r


def repair_textures(glb: str | Path, pattern: str | None = None,
                    verbose: bool = True) -> dict:
    """Last pass over the written file: gutters filled, specks healed, and a
    character made solid. A person is never meant to be see-through, and a
    generated one always arrives with a not-quite-solid alpha channel, so the
    camera finds its way through the odd patch of cheek into the inside of the
    head. Props keep their transparency: a window needs it."""
    from .glbedit import health, pad_glb
    solid = pattern in ("biped", "quadruped")
    try:
        r = pad_glb(Path(glb), check=False, opaque=solid, normals=solid, shrink=True)
    except Exception as exc:                       # never lose an export to a texture fix
        if verbose:
            print(f"[bake] texture repair skipped ({type(exc).__name__}: {exc})")
        return {"ok": False}
    if verbose and r.get("written"):
        filled = sum(i.get("filled") or 0 for i in r["images"])
        specks = sum(i.get("specks") or 0 for i in r["images"])
        print(f"[bake] texture repair: {filled:,} gutter texels filled, "
              f"{specks:,} specks healed, {r.get('opaque', 0)} material(s) made solid, "
              f"{r.get('normals', 0):,} normals recomputed")
        try:
            h = health(Path(glb))
            print(f"[bake] health: {h['normals_off'] * 100:.1f}% of normals adrift, "
                  f"{h['blend']} see-through material(s)")
        except Exception:
            pass
    return r


def bake_quadruped_anim_set(hero_glb: str | Path, out_glb: str | Path,
                            height_m: float = 0.6, verbose: bool = True) -> dict:
    """Species-correct playable QUADRUPED: video-side rig + trot gait baked
    in-place as idle/walk/run NLA clips, exported as one animated glTF."""
    from app.mcp import registry, bridge
    hero_glb = Path(hero_glb); out_glb = Path(out_glb)
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    bridge.connect(timeout=8)
    registry.call("reset_scene", {})
    registry.call("import_mesh_file", {
        "filepath": str(hero_glb), "name": "Hero", "normalize_size": height_m,
        "ground_to_z0": True, "join": True, "orientation_fix": None})
    from . import skin_v2, retopo
    # KEYSTONE (Phase 58, FS_RETOPO=1): rebuild the hero as even manifold
    # quads BEFORE rigging — clean joint loops for the skinning. Any failure
    # leaves the original mesh untouched.
    # QUADRUPEDS TAKE THE PASS TOO (2026-09-28): with the voxel sized by the
    # largest dimension and a solidify retry for open shells, the wolf came
    # out one closed body with its coat baked on; FS_RETOPO_QUAD=0 turns it
    # off for animals alone.
    if retopo.enabled() and os.environ.get("FS_RETOPO_QUAD", "1") == "1":
        rr = retopo.run("Hero", layers=False)            # long-timeout bridge call
        if verbose:
            print(f"[bake] retopo: {rr}")
    a = _call(registry, "quad_rig", skin_v2.wrap(_QUAD_RIG_CODE))
    if not (a and a.get("ok")):
        raise RuntimeError(f"quad rig failed: {a}")
    if verbose:
        print(f"[bake] quad rig: {a.get('bones')} bones, legs={a.get('legs')}, "
              f"skin_v2={a.get('skin_v2', '?')}, skin_heat={a.get('skin_heat', '?')}")
    r = _call(registry, "idle", _QUAD_IDLE_CODE.replace("__TOTAL__", "72"))
    if not (r and r.get("ok")):
        raise RuntimeError(f"quad idle failed: {r}")
    _call(registry, "push", _PUSH_NLA.replace("__NAME__", "idle"))
    # attack: one-shot POUNCE (pitch down + rebound) — quadruped strike
    r = _call(registry, "pounce", r'''
import bpy, math, json
rig=bpy.data.objects.get("HeroRig")
bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode="POSE")
pb=rig.pose.bones
for b in pb: b.rotation_mode="XYZ"
T=14
for f in range(1, T+1):
    t=(f-1)/(T-1)
    a=math.sin(t*math.pi)          # 0 -> peak -> 0
    pb["spine"].rotation_euler=(0.55*a,0,0)
    pb["spine"].keyframe_insert("rotation_euler",frame=f)
    if "neck" in pb:
        pb["neck"].rotation_euler=(-0.35*a,0,0)
        pb["neck"].keyframe_insert("rotation_euler",frame=f)
    pb["root"].location=(0,0.10*a,-0.02*a)
    pb["root"].keyframe_insert("location",frame=f)
bpy.ops.object.mode_set(mode="OBJECT")
__result__=json.dumps({"ok":True,"frames":T})
''')
    if r and r.get("ok"):
        _call(registry, "push", _PUSH_NLA.replace("__NAME__", "attack"))
    # walk: 2 cycles @ stride 20; run: 3 cycles @ stride 12, bigger swing
    # GAIT-SCALE (2026-07-15): big animals lope, small ones scurry — a 1.4 m
    # bear at cat cadence "moved kinda funny". Cycle length grows ~size^0.35.
    _gk = min(max((height_m / 0.6) ** 0.35, 0.8), 1.6)
    for name, gait, total, stride, amp in (
            ("walk", "walk", int(40 * _gk), max(int(20 * _gk), 8), 0.50),
            ("run", "gallop", int(36 * _gk), max(int(12 * _gk), 6), 0.72)):
        r = _call(registry, name, (_QUAD_CLIP_CODE
                                   .replace("__TOTAL__", str(total))
                                   .replace("__STRIDE__", str(stride))
                                   .replace("__AMP__", f"{amp:.2f}")
                                   .replace("__GAIT__", gait)))
        if not (r and r.get("ok")):
            raise RuntimeError(f"quad clip '{name}' failed: {r}")
        p = _call(registry, "push", _PUSH_NLA.replace("__NAME__", name))
        if not (p and p.get("ok")):
            raise RuntimeError(f"NLA push '{name}' failed: {p}")
        if verbose:
            print(f"[bake] quad clip '{name}': {total}f stride {stride}")
    e = _call(registry, "export",
              _EXPORT_CODE.replace("__HERO__", "Hero")
                          .replace("__OUT__", str(out_glb).replace("\\", "/")))
    if not (e and e.get("ok")):
        raise RuntimeError(f"export failed: {e}")
    if verbose:
        mb = out_glb.stat().st_size / 1e6 if out_glb.exists() else 0
        print(f"[bake] exported {out_glb.name} ({mb:.1f} MB, tracks={e.get('tracks')})")
    repair_textures(out_glb, "quadruped", verbose=verbose)
    # ORIENTATION GUARANTEE (Phase 57): verify the final animated artifact.
    ov = verify_glb_orientation(out_glb, "quadruped", verbose=verbose)
    return {"ok": True, "tracks": e.get("tracks"), "orientation": ov}


def _is_bust(glb: str | Path) -> bool:
    """True when a mesh meant to be a standing person is not much taller than
    its narrowest horizontal extent. Whole bodies in the library measure 2.3
    (a penguin) to 5.8; the castaway bust measured 1.34. It also catches the
    other way a person's name goes wrong: "nomad" and "striker" were made as
    cars (a Chevy Nomad), 0.9 and 0.4. Either way the mesh is the wrong thing
    for a person, and retiring it lets the name be made again as one.
    Unreadable meshes are given the benefit of the doubt."""
    try:
        import trimesh
        e = [float(v) for v in trimesh.load(str(glb), force="scene").extents]
        return e[1] / max(min(e[0], e[2]), 1e-6) < 1.8
    except Exception:
        return False


def _is_lying(glb: str | Path) -> bool:
    """True when the mesh is far longer along one horizontal axis than it is
    tall and than it is wide: a whole body laid flat, not a head and shoulders."""
    try:
        import trimesh
        e = [float(v) for v in trimesh.load(str(glb), force="scene").extents]
        lng, wid = max(e[0], e[2]), min(e[0], e[2])
        return lng / max(e[1], 1e-6) > 1.8 and lng / max(wid, 1e-6) > 1.8
    except Exception:
        return False


def _retire(p: Path, why: str) -> None:
    import time
    dst = p.parent / "_retired"
    dst.mkdir(exist_ok=True)
    # stamped to the second (2026-10-09): a day's stamp met an earlier
    # retirement of the same model and the rename died, taking the regen with it
    target = dst / f"{p.stem}_{time.strftime('%Y%m%d-%H%M%S')}_{why}{p.suffix}"
    k = 1
    while target.exists():
        target = dst / f"{p.stem}_{time.strftime('%Y%m%d-%H%M%S')}_{why}_{k}{p.suffix}"; k += 1
    p.rename(target)


def ensure_playable(kind: str, verbose: bool = True) -> str | None:
    try:
        from . import library as _lb
        kind = _lb.cast(_lb.canonical(kind) or kind)      # (2026-12-31) the name stays the word's own; only the body is the stand-in's. (2026-12-14) under the library's own name: a hare is rigged as the rabbit it is
    except Exception:
        pass
    """Return a PLAYER-grade (rigged+animated) GLB for `kind`, baking it on
    first use from the static library asset. Bipeds get the CMU mocap set,
    quadrupeds the trot gait; vehicles aren't playable yet (returns None)."""
    from . import library
    from .generate import guess_pattern
    anim = BACKEND_ROOT / "assets" / "library" / f"{kind.lower().replace(' ', '_')}_anim.glb"
    static = library.resolve(kind)
    if static and str(static).startswith("proc:"):
        return None                     # built in code by the runtime: nothing to rig
    # Serve the cached rig ONLY if it is at least as new as the static mesh it was
    # rigged from. A re-baked static (an orientation or texture fix) MUST
    # invalidate the derived _anim.glb — otherwise the stale rig ships silently.
    # This is exactly how a corrected polar bear kept playing UPSIDE-DOWN: the
    # static was fixed but the older _anim.glb (rigged from the belly-up mesh)
    # still existed, so the game used it (2026-07-08).
    if anim.exists():
        try:
            fresh = bool(static) and anim.stat().st_mtime >= Path(static).stat().st_mtime
        except OSError:
            fresh = True
        if fresh:
            # a cached rig of a bust is retired with its mesh (see below)
            if _is_bust(anim) and guess_pattern(kind) == "biped":
                for f in (anim, Path(static) if static else None):
                    if f is not None and f.exists():
                        _retire(f, "bust")
                if verbose:
                    print(f"[bake] ensure_playable('{kind}'): the cached rig is not a standing body; retired for regeneration")
                return None
            return str(anim)
    if not static:
        return str(anim) if anim.exists() else None
    # A STAND-IN NEVER REPLACES A RIG (2026-10-03). resolve() falls back on a
    # kin by its words, so "cat burglar" resolves to cat.glb and "goblin king"
    # to goblin.glb. A rebake of the cat burglar turned the CAT's mesh on disk
    # and rigged it as a biped over the burglar's own rig. A kind's rig is
    # only ever rebuilt from that kind's own mesh, and a stand-in of another
    # body plan is never rigged at all.
    _slug = kind.lower().replace(" ", "_")
    if Path(static).stem.lower() != _slug:
        if anim.exists():
            return str(anim)
        if guess_pattern(Path(static).stem.replace("_", " ")) != guess_pattern(kind):
            return static
    try:                       # already rigged+animated (e.g. the man player)?
        from .verify_game import _glb_json
        g = _glb_json(Path(static))
        if g.get("skins") and g.get("animations"):
            return static
    except Exception:
        pass
    pattern = guess_pattern(kind)
    h = library.default_height(kind)
    # A BODY LYING DOWN IS NOT A BUST (2026-10-24): "saxophonist" was made three times as a whole
    # person lying on their back (1.75 m along Z, 0.67 m tall) and each was retired as a bust,
    # so the hero fell to the explorer. A mesh far longer along one horizontal axis than it is
    # tall or wide is weighed in all six turns (tools/quad_upright.py) and stood up before the
    # bust check measures it.
    if pattern == "biped" and _is_lying(static) and os.environ.get("FS_QUAD_UPRIGHT", "1") != "0":
        try:
            import importlib.util as _ilu
            _sp = _ilu.spec_from_file_location("quad_upright", str(Path(__file__).resolve().parents[2] / "tools" / "quad_upright.py"))
            _qu = _ilu.module_from_spec(_sp); _sp.loader.exec_module(_qu)
            _r = _qu.fix(Path(static), kind, apply=True, stand=True)   # (2026-10-30) biped=False weighed it as an animal, which lies long
            if verbose:
                print(f"[bake] {Path(static).name} lies down: {_r}")
        except Exception as _le:
            if verbose:
                print(f"[bake] lying check skipped ({type(_le).__name__}: {_le})")
    if pattern == "biped" and _is_bust(static):
        # A BUST IS NOT A BODY (2026-10-02). "castaway" was generated while the
        # classifier still called it an object, so the picture was a portrait
        # and the mesh a head and shoulders; a later build rigged that bust as
        # the hero and the player was a head sliding over the sand. A standing
        # person is far taller than they are deep; a mesh that is not is
        # retired (kept in _retired, not deleted) so the next build that names
        # the kind generates it again as a whole body.
        _retire(Path(static), "bust")
        if anim.exists():
            _retire(anim, "bust")
        if verbose:
            print(f"[bake] ensure_playable('{kind}'): the library mesh is not a standing body; retired for regeneration")
        return None
    # STANDING BEFORE IT IS RIGGED (2026-10-09): the orientation gate passed a
    # sheep standing on its hind end, an elephant on its side and a T-rex
    # tipped over, and each was rigged that way. CLIP is asked which of six
    # rotations shows the animal standing on its legs (tools/quad_upright.py);
    # a clear winner is applied to the static, turned to face -Y like every
    # other rig, before the rig is built. FS_QUAD_UPRIGHT=0 skips it.
    # People too: a firefighter and a ghost were rigged standing on their heads;
    # for a biped only "as is" and "turned over" are weighed.
    if pattern in ("quadruped", "biped") and os.environ.get("FS_QUAD_UPRIGHT", "1") != "0":
        try:
            import importlib.util as _ilu
            _sp = _ilu.spec_from_file_location("quad_upright", str(Path(__file__).resolve().parents[2] / "tools" / "quad_upright.py"))
            _qu = _ilu.module_from_spec(_sp); _sp.loader.exec_module(_qu)
            _r = _qu.fix(Path(static), kind, apply=True, biped=(pattern == "biped"))
            if verbose:
                print(f"[bake] upright check {Path(static).name}: {_r}")
        except Exception as _ue:
            if verbose:
                print(f"[bake] upright check skipped ({type(_ue).__name__}: {_ue})")
    if pattern in ("quadruped", "biped") and not ensure_bridge(verbose):
        return static                       # honest fallback: static mesh > no mesh
    try:
        if pattern == "quadruped":
            bake_quadruped_anim_set(static, anim, height_m=h, verbose=verbose)
        elif pattern == "biped":
            bake_anim_set(static, anim, height_m=h, verbose=verbose)
        else:
            return None                      # vehicles: wheeled players are future work
        # ONE CLEAN COAT (2026-09-29): a generated character's atlas is
        # confetti and its normal map is embossed from it; the fox and the
        # guide played mottled. The coat rebuilds the colour on the surface and
        # ships it smooth (app/game_export/coat.py); an unsound result keeps
        # the rig as baked.
        try:
            from . import coat as _coat
            if _coat.enabled() and anim.exists():
                ok, msg = _coat.coat(anim, source=static)
                if verbose:
                    print(f"[bake] coat {anim.name}: {msg}")
        except Exception as _ce:
            if verbose:
                print(f"[bake] coat skipped ({type(_ce).__name__}: {_ce})")
        # A SHARP FRONT (2026-10-08): the coat is smooth but a vertex is a few
        # centimetres across, and close-ups read blurry. A person's reference
        # photo is projected onto the front of the coated body, aligned by its
        # agreement with the coat (scripts/_hd_front.py); FS_HDFRONT=0 skips it.
        if pattern == "biped" and os.environ.get("FS_HDFRONT", "1") != "0":
            try:
                import importlib.util as _ilu
                _spec = _ilu.spec_from_file_location("hd_front_library", str(Path(__file__).resolve().parents[2] / "tools" / "hd_front_library.py"))
                _hdm = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_hdm)
                _msg = _hdm.upgrade(anim)
                if verbose:
                    print(f"[bake] hd front {anim.name}: {_msg}")
            except Exception as _he:
                if verbose:
                    print(f"[bake] hd front skipped ({type(_he).__name__}: {_he})")
        # THE BODY AND THE HEAD PAINTED FROM THEIR OWN RENDERS (tools/hd_views.py,
        # its own process so SDXL leaves the card after). Every person and every
        # animal (2026-10-09): it had run only after a person's photo front, so
        # animals and people without a kept photo were never painted.
        if pattern in ("biped", "quadruped") and os.environ.get("FS_HDVIEWS", "1") != "0" and anim.exists():
            try:
                import subprocess as _sp, sys as _sys
                _r = _sp.run([_sys.executable, str(Path(__file__).resolve().parents[2] / "tools" / "hd_views.py"), kind],
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=2400)
                if verbose:
                    print(f"[bake] hd views {anim.name}: {(_r.stdout or '').strip().splitlines()[-1:] or _r.stderr[-200:]}")
            except Exception as _ve:
                if verbose:
                    print(f"[bake] hd views skipped ({type(_ve).__name__}: {_ve})")
        # THE FINISHED CHARACTER IS JUDGED (2026-10-11): every step above checks
        # its own input; nothing looked at the result, so a blotchy character
        # shipped and stayed in the library. It is rendered from four sides and
        # scored (colour mottle, CLIP against "blotchy, smeared", its eyes asked
        # about one at a time); under the bar it is painted again with other
        # seeds and the best attempt is kept. The verdict is written beside the
        # library (renders/_char_qa.json) for the build to report.
        if pattern in ("biped", "quadruped") and os.environ.get("FS_CHARQA", "1") != "0" and anim.exists():
            try:
                import subprocess as _sp, sys as _sys, json as _json
                _q = _sp.run([_sys.executable, "-c",
                              "import sys,json; sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[1] + '/tools'); "
                              "from char_qa import best_of; print('QAJSON ' + json.dumps(best_of(sys.argv[2])))",
                              str(Path(__file__).resolve().parents[2]), kind],
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=6000)
                _line = next((l for l in (_q.stdout or "").splitlines() if l.startswith("QAJSON ")), None)
                if _line:
                    _v = _json.loads(_line[7:])
                    _qp = Path(__file__).resolve().parents[2] / "renders" / "_char_qa.json"
                    try:
                        _all = _json.loads(_qp.read_text(encoding="utf-8")) if _qp.exists() else {}
                    except Exception:
                        _all = {}
                    _all[kind.strip().lower()] = {k: _v.get(k) for k in ("score", "pass", "mottle", "photo", "face", "eyes", "retried")}
                    _qp.write_text(_json.dumps(_all, indent=1), encoding="utf-8")
                    if verbose:
                        print(f"[bake] character judged {anim.name}: {_v.get('score')} {'pass' if _v.get('pass') else 'UNDER THE BAR'}"
                              f"{' after retries' if _v.get('retried') else ''}")
            except Exception as _qe:
                if verbose:
                    print(f"[bake] character judge skipped ({type(_qe).__name__}: {_qe})")
        return str(anim)
    except Exception as e:
        if verbose:
            print(f"[bake] ensure_playable('{kind}') failed ({type(e).__name__}: {e})")
        return None


_FACING_GATE_CODE = r"""
import bpy, math, json
import numpy as np
o = bpy.data.objects['Hero']
dg = bpy.context.evaluated_depsgraph_get()
me = o.evaluated_get(dg).to_mesh()
n = len(me.vertices)
co = np.empty(n*3, dtype=np.float64); me.vertices.foreach_get('co', co)
V = co.reshape(-1,3)
M = np.array(o.matrix_world)
Vw = V @ M[:3,:3].T + M[:3,3]
z = Vw[:,2]; zmin, zmax = z.min(), z.max(); H = zmax - zmin
torso = Vw[(z > zmin + 0.35*H) & (z < zmin + 0.75*H)]
ext_x = float(torso[:,0].max()-torso[:,0].min())
ext_y = float(torso[:,1].max()-torso[:,1].min())
ratio = max(ext_x, ext_y) / max(min(ext_x, ext_y), 1e-6)
if ratio < 1.3:
    __result__ = json.dumps({"ok": True, "skipped": "ambiguous", "ratio": round(ratio,2)})
else:
    fb = 0 if ext_x < ext_y else 1
    feet = Vw[z < zmin + 0.08*H]
    sign = 1.0 if float(feet[:,fb].mean()) > float(np.median(torso[:,fb])) else -1.0
    v = (sign, 0.0) if fb == 0 else (0.0, sign)
    fwd = math.degrees(math.atan2(v[1], v[0]))
    rot = math.radians(90.0 - fwd)          # hunter convention: +Y forward
    if abs(rot) > 1e-3:
        o.rotation_euler[2] += rot
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.transform_apply(rotation=True)
    __result__ = json.dumps({"ok": True, "was_deg": fwd, "rotated_deg": round(math.degrees(rot),1)})
"""


_FACING_DETECT_FILE = r"""
import bpy, math, json
import numpy as np
bpy.ops.wm.read_homefile(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r"__GLB__")
ms = [o for o in bpy.data.objects if o.type == 'MESH']
o = ms[0]
dg = bpy.context.evaluated_depsgraph_get()
me = o.evaluated_get(dg).to_mesh()
co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co)
V = co.reshape(-1,3)
M = np.array(o.matrix_world)
Vw = V @ M[:3,:3].T + M[:3,3]
z = Vw[:,2]; zmin, zmax = z.min(), z.max(); H = zmax - zmin
torso = Vw[(z > zmin + 0.35*H) & (z < zmin + 0.75*H)]
ext_x = float(torso[:,0].max()-torso[:,0].min())
ext_y = float(torso[:,1].max()-torso[:,1].min())
ratio = max(ext_x, ext_y) / max(min(ext_x, ext_y), 1e-6)
if ratio < 1.3:
    __result__ = json.dumps({"ok": True, "skipped": "ambiguous"})
else:
    fb = 0 if ext_x < ext_y else 1
    # THE FEET SAY WHERE THE FRONT IS (2026-09-26): toes reach farther from the
    # ankle than heels do, so the foot cloud's extents along the depth axis,
    # against the shank's centre, give front and back with a wide margin
    # (a scientist measured toe 0.131 of height, heel 0.034). The feet's mean
    # against the torso's median, the old test, was a coin toss and every
    # 180-degree call was deferred to a photo match that is log-only.
    feet = Vw[z < zmin + 0.07*H]; shank = Vw[(z > zmin + 0.10*H) & (z < zmin + 0.22*H)]
    c = float(np.median(shank[:,fb])) if len(shank) > 30 else float(np.median(torso[:,fb]))
    toe = float(np.percentile(feet[:,fb], 97)) - c; heel = c - float(np.percentile(feet[:,fb], 3))
    sign = 1.0 if toe > heel else -1.0
    v = (sign, 0.0) if fb == 0 else (0.0, sign)
    __result__ = json.dumps({"ok": True, "forward_deg": math.degrees(math.atan2(v[1], v[0])),
                             "toe": round(toe/H, 3), "heel": round(heel/H, 3), "margin": round(abs(toe-heel)/H, 3)})
"""


def fix_facing_on_disk(hero_glb: Path, verbose: bool = True) -> None:
    """FACING GUARANTEE v2 (Phase 84): rotate the STATIC glb ON DISK to the
    hunter convention (+Y forward) before rigging. The in-session gate
    rotation does NOT survive the armature bake/export (verified: soldier
    and knight shipped un-rotated despite the gate reporting success), so
    the file itself must be fixed — exactly the manual path that made the
    hunter correct. Detection: shoulders = wide axis, toes point forward.
    Ambiguous silhouettes (T-pose arms) are left untouched."""
    import math
    import subprocess
    from app.mcp import registry
    code = _FACING_DETECT_FILE.replace("__GLB__", str(hero_glb).replace("\\", "/"))
    r = _call(registry, "facing-detect", code)
    if not (isinstance(r, dict) and r.get("ok")) or r.get("skipped"):
        if verbose:
            print(f"[bake] disk facing: skip ({r})")
        return
    rot = 90.0 - float(r["forward_deg"])
    while rot > 180: rot -= 360
    while rot < -180: rot += 360
    # NOTE: no early return on rot==0 — the toe detector reads '90 = fine'
    # on backward-facing meshes (ranger), so REF-MATCH must always run
    # REF-MATCH SIGN (Phase 110, replaces the 2026-07-20 axis-only policy):
    # the toe heuristic lied on soldier/knight/ranger, so the SIGN now comes
    # from evidence — render the mesh from both front/back candidates and
    # pick the side that matches the character's own front-facing reference
    # photo. The axis part of the detector is still trusted for +/-90.
    if abs(abs(rot) - 180.0) < 45.0 and float(r.get("margin", 0.0)) < 0.02:
        if verbose:
            print(f"[bake] disk facing: {rot:.0f} deg is a sign call the feet cannot settle (margin {r.get('margin')}); left as is")
        rot = 0.0
    elif verbose:
        print(f"[bake] disk facing: toes {r.get('toe')} heel {r.get('heel')} of height; forward at {r.get('forward_deg'):.0f} deg")
    exe = r"C:\Program Files\Blender Foundation\Blender 5.1\\blender.exe"
    # (2026-12-10) the machine may carry another Blender than the one written here (5.3 after the
    # reinstall): where that path is not on disk, the one config.py found by looking is used
    if not __import__("os").path.exists(exe):
        try:
            from app.config import BLENDER_EXE as _found_blender
            exe = str(_found_blender)
        except Exception:
            pass
    try:
        from app.main import get_setting
        exe = get_setting("blender_executable_path") or exe
    except Exception:
        pass
    # (2026-12-12) the saved setting can name a Blender that is gone as well (it was read after the
    # check above, and put the old machine's 5.1 back): any body the toes said to turn failed to rig
    # with "file not found", and the build quietly used the unrigged statue instead (the three ronin)
    if not __import__("os").path.exists(exe):
        try:
            from app.config import BLENDER_EXE as _found_blender3
            exe = str(_found_blender3)
        except Exception:
            pass
    # A ROBE HIDES THE FEET (2026-10-13): the toes decide which way a body
    # faces, and under a floor-length robe they were read off the hem at the
    # back: the regenerated buddhist monk came out with his face on the back
    # of his head. A kind whose facing has been seen to be wrong is turned by
    # assets/facing_overrides.json after the toes have had their say.
    try:
        import json as _json
        _ov = _json.loads((BACKEND_ROOT / "assets" / "facing_overrides.json").read_text(encoding="utf-8"))
        _stem = hero_glb.stem.replace("_anim", "")
        if _stem in _ov:
            rot += float(_ov[_stem])
            while rot > 180: rot -= 360
            while rot < -180: rot += 360
            if verbose:
                print(f"[bake] disk facing: {_stem} turned a further {_ov[_stem]} deg (facing_overrides.json)")
    except FileNotFoundError:
        pass
    except Exception as _oe:
        if verbose:
            print(f"[bake] facing overrides unread ({type(_oe).__name__})")
    if abs(rot) >= 1.0:
        subprocess.run([exe, "--background", "--python",
                        str(BACKEND_ROOT / "scripts" / "_apply_euler.py"), "--",
                        str(hero_glb), str(hero_glb), "0", "0", str(rot)],
                       capture_output=True, timeout=300)
        if verbose:
            print(f"[bake] disk facing: rotated {hero_glb.name} by {rot:.0f} deg (axis)")
    # ref-match is LOG-ONLY (2026-07-24): photo-correlation failed calibration
    # (hunter would have been flipped wrong). The biped default flip at
    # generation time (generate.py) is the acting rule; this stays as telemetry.
    _refmatch_wants_flip(hero_glb, exe, verbose=verbose)


def _refmatch_wants_flip(hero_glb: Path, exe: str, verbose: bool = True) -> bool:
    """Render the mesh from +Y and -Y; compare both against the character's
    front-facing reference photo. Returns True when the -Y (back) view matches
    the photo better by a clear margin — i.e. the mesh faces backward."""
    import hashlib
    import subprocess
    import tempfile
    kind = hero_glb.stem.replace("_", " ")
    ref = (BACKEND_ROOT / "renders" / "_actor_cache"
           / (hashlib.md5(kind.encode()).hexdigest()[:12] + "_ref.png"))
    if not ref.exists():
        if verbose:
            print(f"[bake] ref-match: no reference photo for '{kind}' — sign unchecked")
        return False
    try:
        import numpy as np
        from PIL import Image
        with tempfile.TemporaryDirectory() as td:
            r = subprocess.run(
                [exe, "--background", "--python",
                 str(BACKEND_ROOT / "scripts" / "_facing_refmatch.py"), "--",
                 str(hero_glb), td],
                capture_output=True, timeout=420)
            if b"REFMATCH-RENDERED back" not in r.stdout:
                return False

            def _fore(img_arr):
                """foreground mask + normalized 32x32 RGB crop"""
                h, w = img_arr.shape[:2]
                border = np.concatenate([img_arr[0], img_arr[-1],
                                         img_arr[:, 0], img_arr[:, -1]])
                bg = np.median(border, axis=0)
                mask = (np.abs(img_arr.astype(float) - bg).sum(axis=2) > 60)
                if mask.sum() < 50:
                    return None
                ys, xs = np.where(mask)
                crop = img_arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
                im = Image.fromarray(crop).resize((32, 32))
                v = np.asarray(im, dtype=float)
                v = (v - v.mean()) / (v.std() + 1e-6)
                return v

            rv = _fore(np.asarray(Image.open(ref).convert("RGB")))
            fv = _fore(np.asarray(Image.open(Path(td) / "front.png").convert("RGB")))
            bv = _fore(np.asarray(Image.open(Path(td) / "back.png").convert("RGB")))
            if rv is None or fv is None or bv is None:
                return False
            sf = float((rv * fv).mean())
            sb = float((rv * bv).mean())
            if verbose:
                print(f"[bake] ref-match '{kind}': front={sf:.3f} back={sb:.3f}")
            # flip only on a CLEAR verdict — ties leave the file untouched
            return sb > sf + 0.03
    except Exception as e:
        if verbose:
            print(f"[bake] ref-match failed ({type(e).__name__}) — sign unchecked")
        return False


def bake_anim_set(hero_glb: str | Path, out_glb: str | Path,
                  clips: dict | None = None, height_m: float = 1.75,
                  fps: int = 24, verbose: bool = True, fwd_sign: float = 1.0) -> dict:
    """Returns {"ok": bool, "tracks": [...], "skin": "..."}; raises on bridge
    failure (a bake with no bridge is a hard setup error, not a fallback)."""
    from app.mcp import registry, bridge
    clips = clips or DEFAULT_CLIPS
    hero_glb = Path(hero_glb); out_glb = Path(out_glb)
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    bridge.connect(timeout=8)
    fix_facing_on_disk(hero_glb, verbose=verbose)   # Phase 84: fix the FILE
    registry.call("reset_scene", {})
    registry.call("import_mesh_file", {
        "filepath": str(hero_glb), "name": "Hero", "normalize_size": height_m,
        "ground_to_z0": True, "join": True, "orientation_fix": None})

    # BIPED FACING GATE (Phase 80): every biped rig must share ONE facing
    # convention or in-game heading is per-character roulette (soldier walked
    # sideways, knight backward, hunter fine). Detect facing from the BODY:
    # shoulders span the wide axis, the front-back axis is the narrow one,
    # and toes point forward. Rotate to the hunter-calibrated convention
    # (+Y forward). Skips when the silhouette is ambiguous (T-pose arms make
    # the extents near-equal, e.g. the legacy 'man' mesh).
    fg = _call(registry, "facing-gate", _FACING_GATE_CODE)
    if verbose and fg:
        print(f"[bake] facing gate: {fg.get('result') or fg}")

    # KEYSTONE (Phase 58, FS_RETOPO=1): clean quad topology before rigging.
    from . import retopo
    if retopo.enabled():
        rr = retopo.run("Hero")            # long-timeout bridge call
        if verbose:
            print(f"[bake] retopo: {rr}")
    a = _call(registry, "autorig", M._AUTORIG_CODE.replace("__HERO__", "Hero"))
    if not (a and a.get("ok")):
        raise RuntimeError(f"autorig failed: {a}")
    if verbose:
        print(f"[bake] rig: {a.get('bones')} bones, skin={a.get('skin')}, orphans {a.get('orphans')}, hat {a.get('hat')}, arm sleeves {a.get('armfix')}, arm line {a.get('armline')}, facing {a.get('facing')}")

    # idle first (procedural), then each mocap clip — every one to its own track
    # A MOCAP IDLE WINS OVER THE PROCEDURAL ONE (2026-09-04). This always
    # baked a procedural breathing idle and pushed it as "idle"; when a real
    # idle clip is also in the set, both tracks are called "idle", one of them
    # silently loses at export, and the survivor was the procedural pose --
    # the flared-arm stance in every screenshot. The procedural idle stays as
    # the fallback for when no idle clip is configured.
    if "idle" not in clips:
        r = _call(registry, "idle", _IDLE_CODE.replace("__TOTAL__", str(IDLE_FRAMES)))
        if not (r and r.get("ok")):
            raise RuntimeError(f"idle bake failed: {r}")
        _call(registry, "push", _PUSH_NLA.replace("__NAME__", "idle"))

    # ROTATION TRANSFER (2026-10-03, app/orchestrator/retarget_rot.py) is the
    # default: joint rotations against a matched reference pose, one whole
    # gait cycle per loop, no corrections layered on. FS_RETARGET=aim keeps
    # the old bone-aiming retarget for comparison.
    _rot = os.environ.get("FS_RETARGET", "rot").lower() != "aim"
    if _rot:
        from app.orchestrator.retarget_rot import RETARGET_ROT_CODE as _ROT
        _fc = (a or {}).get("facing") or {}
        _rigface = (f"{_fc['toe']},{_fc['heel']}"
                    if isinstance(_fc.get("toe"), (int, float)) and isinstance(_fc.get("heel"), (int, float)) else "-")
    for name, (bvh, frames) in clips.items():
        if _rot:
            _bvhp = Path(bvh) if Path(bvh).is_absolute() else (M.MOCAP_DIR / bvh)
            _cyc = name in ("walk", "run", "sneak", "jog", "sprint", "idle")
            _lo, _hi = M.state_window(name)
            code = (_ROT.replace("__HERO__", "Hero")
                        .replace("__BVH__", str(_bvhp).replace("\\", "/"))
                        .replace("__TOTAL__", str(int(frames)))
                        .replace("__FPS__", str(int(fps)))
                        .replace("__CYCLIC__", "True" if (_cyc and name != "idle") else "False")
                        .replace("__FWDSIGN__", f"{fwd_sign:.1f}")
                        .replace("__RIGFACE__", _rigface)
                        .replace("__LOOPBLEND__", "1" if name == "idle" else "0")
                        .replace("__LOF__", f"{_lo:.4f}").replace("__HIF__", f"{_hi:.4f}"))
            r = _call(registry, name, code)
            if not (r and r.get("ok")):
                raise RuntimeError(f"retarget '{name}' failed: {r}")
            p = _call(registry, "push", _PUSH_NLA.replace("__NAME__", name))
            if not (p and p.get("ok")):
                raise RuntimeError(f"NLA push '{name}' failed: {p}")
            if verbose:
                print(f"[bake] clip '{name}' (rotation transfer): {r.get('frames')}f from {Path(bvh).name}, "
                      f"src {r.get('src_fps')} fps, period {r.get('period_s')} s, {r.get('mapped')} bones, yaw {r.get('yaw_deg')}, toes {r.get('fwd_auto')}")
            continue
        # the legacy aim retarget only knows CMU joint names: a clip from
        # another dataset falls back to the action's first CMU candidate
        if "/" in str(bvh) or "\\" in str(bvh):
            for _a in M.ACTIONS.values():
                if _a.get("game_state") == name and _a.get("clips"):
                    bvh = next((c for c in _a["clips"] if "/" not in c), bvh)
        code = (M._RETARGET_CODE
                .replace("__HERO__", "Hero")
                .replace("__BVH__", str((M.MOCAP_DIR / bvh)).replace("\\", "/"))
                .replace("__TOTAL__", str(int(frames)))
                .replace("__FPS__", str(int(fps)))
                .replace("__TRACK__", "False")
                .replace("__WIDE__", "1.00")
                .replace("__INPLACE__", "True")
                .replace("__FWDSIGN__", f"{fwd_sign:.1f}")
                # THE GAIT'S OWN POSTURE (2026-09-26, LOCOMOTION.md): a run
                # leans the trunk five to eight degrees and carries the elbows
                # near ninety; a sneak leans further; a walk stands upright.
                .replace("__LEAN__", {"run": "0.11", "sneak": "0.22", "attack": "0.06"}.get(name, "0.0"))
                .replace("__ELBOW__", {"run": "0.12"}.get(name, "0.35"))
                .replace("__ABDUCT__", {"attack": "0"}.get(name, "0.17"))
                .replace("__STAND__", {"idle": "0.85"}.get(name, "0")))
        _lo, _hi = M.state_window(name)
        code = code.replace("__LOF__", f"{_lo:.4f}").replace("__HIF__", f"{_hi:.4f}")
        r = _call(registry, name, code)
        if not (r and r.get("ok")):
            raise RuntimeError(f"retarget '{name}' failed: {r}")
        p = _call(registry, "push", _PUSH_NLA.replace("__NAME__", name))
        if not (p and p.get("ok")):
            raise RuntimeError(f"NLA push '{name}' failed: {p}")
        if verbose:
            print(f"[bake] clip '{name}': {frames}f from {bvh}")

    e = _call(registry, "export",
              _EXPORT_CODE.replace("__HERO__", "Hero")
                          .replace("__OUT__", str(out_glb).replace("\\", "/")))
    if not (e and e.get("ok")):
        raise RuntimeError(f"export failed: {e}")
    if verbose:
        mb = out_glb.stat().st_size / 1e6 if out_glb.exists() else 0
        print(f"[bake] exported {out_glb.name} ({mb:.1f} MB, tracks={e.get('tracks')})")
    repair_textures(out_glb, "biped", verbose=verbose)
    # ORIENTATION GUARANTEE (Phase 57): verify the final animated artifact.
    ov = verify_glb_orientation(out_glb, "biped", verbose=verbose)
    return {"ok": True, "tracks": e.get("tracks"), "skin": a.get("skin"),
            "orientation": ov}
