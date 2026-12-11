"""Phase 24 — mocap retargeting.

Retarget a commercial-safe CMU BVH clip onto an auto-rigged TRELLIS biped, so
"walk"/"run"/"fight" actions use real motion-capture instead of procedural
gaits. Validated recipe (see docs/motion_library_plan.md):
  1. canonical 19-bone skeleton (landmark-placed) + manual nearest-bone skin
     (NO mesh parenting — armature modifier only);
  2. import BVH (axis -Z/Y), frame-align the source to the hero (yaw about Z);
  3. per frame, parents-before-children, aim each canonical bone along its
     mapped source bone's world direction (pb.matrix), keyframe; hips stays
     upright, forward translation = scaled source-hip displacement;
  4. loop the clip to fill the requested duration; side-tracking camera.

Never raises — any failure returns False and the composer falls back to the
procedural gait.
"""
import json
import os
from pathlib import Path

MOCAP_DIR = Path(__file__).resolve().parents[2] / "assets" / "mocap" / "cmu"

# ONE CATALOG (2026-09-03). This table and bake.py's clip set named the same
# BVH files independently, so nothing stopped them drifting apart -- and they
# already disagreed on the name of the fight action ("fight" here, "attack"
# there). Both now read assets/mocap/catalog.json; adding an action is a data
# edit plus the .bvh, not a code change in two places.
_CATALOG_FILE = MOCAP_DIR.parent / "catalog.json"


def _load_catalog() -> dict:
    try:
        raw = json.loads(_CATALOG_FILE.read_text(encoding="utf-8"))
        acts = raw.get("actions", {})
        if acts:
            return acts
    except Exception:  # noqa: BLE001
        pass
    # the engine must still animate if the catalog is missing or malformed
    return {"walk": {"clips": ["02_01.bvh"], "game_state": "walk", "frames": 40}}


ACTIONS = _load_catalog()
# action -> candidate clips (random/seeded pick — the "Fortnite emote" idea)
CATALOG = {k: v["clips"] for k, v in ACTIONS.items()}
MOCAP_ACTIONS = set(CATALOG.keys())


def game_clip_set() -> dict:
    """state name -> (bvh, frames), the per-character clip set bake.py bakes."""
    # UNVERIFIED CLIPS DO NOT SHIP (2026-09-04). A clip is "verified" once a
    # bake using it has actually been looked at. Measuring a window is not the
    # same as watching the result, and this whole week has been about the
    # difference.
    return {v.get("game_state", k): (v["clips"][0], int(v.get("frames", 40)))
            for k, v in ACTIONS.items()
            if v.get("clips") and v.get("verified")}


def action_window(action: str) -> tuple[float, float]:
    """(lo, hi) as fractions of the source clip that actually hold the motion.

    Cyclic locomotion can use nearly the whole trial. A one-shot cannot: the
    slice has to be named, or looping re-enters the motion mid-air.
    """
    a = ACTIONS.get(action) or {}
    w = a.get("window") or [0.06, 0.98]
    lo, hi = float(w[0]), float(w[1])
    if not (0.0 <= lo < hi <= 1.0):
        return 0.06, 0.98
    return lo, hi


def state_window(game_state: str) -> tuple[float, float]:
    """Same, addressed by the GAME state name bake.py uses (attack vs fight)."""
    for k, v in ACTIONS.items():
        if v.get("game_state", k) == game_state:
            return action_window(k)
    return 0.06, 0.98


def pick_clip(action, seed=0):
    clips = CATALOG.get(action) or CATALOG["walk"]
    return clips[int(seed) % len(clips)]


# ── BLOCK 1: canonical skeleton + manual skin (validated). __HERO__ substituted.
_AUTORIG_CODE = r'''
import bpy, json
import numpy as np
from mathutils import Vector
o=bpy.data.objects.get("__HERO__"); me=o.data; mw=o.matrix_world
V=np.array([list(mw@v.co) for v in me.vertices], dtype=np.float64)
X,Y,Z=V[:,0],V[:,1],V[:,2]
# A CREST IS NOT THE HEAD (2026-10-09): every joint is a fraction of the height,
# and a samurai's helmet crest stood the top a hand above the dome, so the head
# joint sat inside the helmet and the head turned about the chin. The top is
# the highest slice still half as wide as the head, when that is clearly below
# the highest vertex (a crest, a plume, a hat's point); otherwise unchanged.
def _robust_top(X, Y, Z):
    z0, z1 = float(Z.min()), float(Z.max()); h = z1 - z0
    if h <= 0: return z1
    zz = np.linspace(z1 - 0.20 * h, z1, 41); wd = []
    for z in zz:
        sel = np.abs(Z - z) < 0.004 * h
        if sel.sum() < 12: wd.append(0.0); continue
        # the body's own column: arms held out are not the head's width
        xs, ys = X[sel], Y[sel]
        xs = xs[np.abs(xs - np.median(xs)) < 0.10 * h]; ys = ys[np.abs(ys - np.median(ys)) < 0.10 * h]
        wd.append(max(float(np.percentile(xs, 98) - np.percentile(xs, 2)) if len(xs) > 6 else 0.0,
                      float(np.percentile(ys, 98) - np.percentile(ys, 2)) if len(ys) > 6 else 0.0))
    wd = np.array(wd); win = (zz >= z1 - 0.12 * h) & (zz <= z1 - 0.04 * h)
    hw = float(wd[win].max()) if win.any() else 0.0
    if hw <= 0: return z1
    top = float(zz[np.nonzero(wd >= 0.5 * hw)[0].max()])
    # a round crown loses up to ~0.025 H to this rule; only a crest loses more
    return top if (z1 - top) > 0.05 * h else z1
zmin=Z.min(); zmax=_robust_top(X,Y,Z); H=zmax-zmin; cx=(X.min()+X.max())/2; cy=(Y.min()+Y.max())/2
ab=(Z>zmin+0.68*H)&(Z<zmin+0.95*H)
ax=float(X[ab].max()-X[ab].min()) if ab.sum()>20 else (X.max()-X.min())
ay=float(Y[ab].max()-Y[ab].min()) if ab.sum()>20 else (Y.max()-Y.min())
sx = not (ay>=ax); SA=(X if sx else Y); smid=(cx if sx else cy)
# THE FEET SAY WHERE THE FRONT IS (2026-09-26). The runtime authors a
# character's front on local -Z (FRONT_IS_MINUS_Z in main.js.tpl turns the
# holder by pi), which is Blender +Y, and the rig has always put its forward
# there. The meshes did not all agree: TRELLIS.2 figures came out facing the
# other way, so the chase camera saw the scientist's face while he walked
# away and his knees read as bending backward. Toes reach farther from the
# ankle than heels do, so the foot cloud's depth against the shank's says
# which way a figure faces; the mesh is turned so the arms lie along X and
# the toes point +Y, and the turn is applied to the mesh itself.
import math as _mth
def _measure(o, me):
    mw=o.matrix_world
    V=np.array([list(mw@v.co) for v in me.vertices], dtype=np.float64); X,Y,Z=V[:,0],V[:,1],V[:,2]
    zmin=Z.min(); zmax=_robust_top(X,Y,Z); H=zmax-zmin; cx=(X.min()+X.max())/2; cy=(Y.min()+Y.max())/2
    ab=(Z>zmin+0.68*H)&(Z<zmin+0.95*H)
    ax=float(X[ab].max()-X[ab].min()) if ab.sum()>20 else (X.max()-X.min())
    ay=float(Y[ab].max()-Y[ab].min()) if ab.sum()>20 else (Y.max()-Y.min())
    sx = not (ay>=ax); SA=(X if sx else Y); smid=(cx if sx else cy)
    return V,X,Y,Z,zmin,zmax,H,cx,cy,ab,ax,ay,sx,SA,smid
def _turn(o, deg):
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active=o; o.select_set(True)
    o.rotation_euler[2]+=_mth.radians(deg); bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
# The turn itself happens on the FILE before import (fix_facing_on_disk in
# bake.py): an in-session rotation does not survive the export. Here the
# feet are only read back, so the rig result says which way the mesh faces.
facing={"toe":None,"heel":None,"faces":"?"}
try:
    _zfv=(Z-zmin)/H; _foot=_zfv<0.07; _shank=(_zfv>0.10)&(_zfv<0.22)
    if int(_foot.sum())>30 and int(_shank.sum())>30:
        _dax=Y if sx else X
        _c=float(np.median(_dax[_shank])); _toe=float(np.percentile(_dax[_foot],97))-_c; _heel=_c-float(np.percentile(_dax[_foot],3))
        facing["toe"]=round(_toe/H,3); facing["heel"]=round(_heel/H,3)
        facing["faces"]="+fwd (right)" if _toe>_heel else "-fwd (BACKWARD)"
except Exception as _fe:
    facing["error"]=type(_fe).__name__
def pt(so,zf,fwd=0.0):
    z=zmin+zf*H
    return (smid+so,cy+fwd,z) if sx else (cx+fwd,smid+so,z)   # forward is +Y (glTF -Z, the runtime's front)
# HANDEDNESS (2026-08-05, #ARMS): pt() puts FORWARD on +Y when the side axis is
# X but on +X when it is Y. Anatomical left is (up x forward), which is -X in
# the first case and +Y in the second — the sign FLIPS with the axis swap. The
# old fixed "L = negative side offset" was therefore mirrored for every mesh
# that landed on the Y branch. A mirrored rig is invisible on the legs (they are
# near-vertical, so swapping them only shifts the stride phase) but the clavicle
# is a purely LATERAL bone: retargeting it against a mirrored frame rotates the
# entire arm chain ~180 deg across the chest. Measured 160-169 deg of clavicle
# flip on the Y-branch asset vs 15-19 deg on the X-branch ones — that is the
# folded/splayed-arm bug. LSGN is the lateral sign of the true left side.
LSGN = -1.0 if sx else 1.0
amax=float(SA.max()); amin=float(SA.min())
for old in ("HeroRig",):
    ob=bpy.data.objects.get(old)
    if ob: bpy.data.objects.remove(ob, do_unlink=True)
arm=bpy.data.armatures.new("HeroRig"); rig=bpy.data.objects.new("HeroRig",arm)
bpy.context.scene.collection.objects.link(rig); bpy.context.view_layer.objects.active=rig; rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT"); eb=arm.edit_bones; segs=[]
def mk(n,h,t,p=None):
    b=eb.new(n); b.head=Vector(h); b.tail=Vector(t)
    if p: b.parent=p; b.use_connect=False
    segs.append((n,np.array(h,dtype=np.float64),np.array(t,dtype=np.float64))); return b
hips=mk("hips",pt(0,0.50),pt(0,0.55)); spine=mk("spine",pt(0,0.55),pt(0,0.62),hips)
chest=mk("chest",pt(0,0.62),pt(0,0.72),spine); neck=mk("neck",pt(0,0.78),pt(0,0.86),chest)
mk("head",pt(0,0.86),pt(0,1.0),neck)
# ADAPTIVE ARM PLACEMENT — lay the arm bones along the REAL arm line
# (shoulder->hand), DETECTED from the mesh, instead of a flat horizontal T.
# TRELLIS bipeds come in an arms-out/down A-pose (hands sit ~0.18H BELOW the
# shoulders); a flat-T skeleton bound to drooping arms is exactly what sheared
# the geometry into "string arms". zf=height frac, latS=signed lateral offset.
_zf=(Z-zmin)/H; _latS=(SA-smid)
# THE SHOULDER IS WHERE THE BODY THINS (2026-09-26). The 85th percentile
# of width in the shoulder band put the joint far out on the arm whenever
# the arms were held level (every T-posed reference), so the clavicle spanned
# the real upper arm and held it level while only the outer half hung: the
# marionette arm. A torso is thick front to back and an arm is thin, so the
# joint is where the depth of the band, walked outward from the centre,
# drops below half of the torso's; the percentile stays as the fallback.
_sb=(_zf>=0.70)&(_zf<0.85)
_shoff=0.12*H
try:
    _dep0=(Y-cy) if sx else (X-cx)
    _la0=np.abs(_latS[_sb]); _d0=_dep0[_sb]
    if int(_sb.sum())>60:
        _bins=np.arange(0.0,float(_la0.max())+0.01*H,0.01*H); _thick=[]
        for _k in range(len(_bins)-1):
            _m=(_la0>=_bins[_k])&(_la0<_bins[_k+1])
            _thick.append(float(np.percentile(_d0[_m],95)-np.percentile(_d0[_m],5)) if int(_m.sum())>=8 else 0.0)
        _thick=np.array(_thick); _core=_thick[:max(2,int(0.05*H/(0.01*H)))]
        _T0=float(np.median(_core[_core>0])) if (_core>0).any() else 0.0
        _edge=None
        for _k in range(len(_thick)):
            if _bins[_k]>=0.07*H and _thick[_k]<0.5*_T0: _edge=float(_bins[_k]); break
        if _T0>0 and _edge is not None: _shoff=_edge
        else: _shoff=float(np.percentile(_la0,85))
except Exception:
    pass
# THE ARMPIT CAPS IT (2026-10-08). A monk's shawl and loose sleeves are as
# deep as his chest is, so the band never thinned to half until a third of
# the height out; the clamp put the joint at a fifth of the height, halfway
# down the upper arm, and the arm hung from the end of a shelf. Under the
# arm there is air: in each slice below the shoulder, walked outward on the
# surface (vertices leave gaps on flat cloth), the torso ends where the
# first empty strip begins with arm beyond it. The highest such slice is
# the armpit, and the joint sits no further out than its edge and a little.
_armpit=None
try:
    me.calc_loop_triangles(); _nt=len(me.loop_triangles)
    if _nt>100:
        _tri=np.empty(_nt*3,np.int32); me.loop_triangles.foreach_get("vertices",_tri); _tri=_tri.reshape(-1,3)
        _a,_b,_c=V[_tri[:,0]],V[_tri[:,1]],V[_tri[:,2]]
        _ar=0.5*np.linalg.norm(np.cross(_b-_a,_c-_a),axis=1); _rng=np.random.default_rng(1)
        _pick=_rng.choice(_nt,60000,p=_ar/max(float(_ar.sum()),1e-12))
        _r1=np.sqrt(_rng.random(60000)); _r2=_rng.random(60000)
        _P=(1-_r1)[:,None]*_a[_pick]+(_r1*(1-_r2))[:,None]*_b[_pick]+(_r1*_r2)[:,None]*_c[_pick]
        _pz=(_P[:,2]-zmin)/H; _pl=(_P[:,0] if sx else _P[:,1])-smid
        _eds=[]
        for _sg in (1.0,-1.0):
            _top=[]
            for _z0 in np.arange(0.56,0.80,0.02):
                _m=(_pz>=_z0)&(_pz<_z0+0.02)&(_sg*_pl>0); _la=_sg*_pl[_m]
                if len(_la)<30: continue
                _cnt,_=np.histogram(_la,np.arange(0.0,0.45*H,0.01*H))
                _e=next((k for k in range(len(_cnt)) if _cnt[k]==0),None)
                if _e is not None and _e>=5 and int((_la>(_e+1)*0.01*H).sum())>=10: _top.append(_e*0.01*H)
            if _top: _eds.append(float(np.median(_top[-3:])))
        if _eds: _armpit=float(np.mean(_eds))
except Exception:
    _armpit=None
if _armpit is not None and _shoff>_armpit+0.02*H:
    _shoff=_armpit+0.015*H
_shoff=min(max(_shoff,0.06*H),0.20*H)
_armline={"shoulder_lat":round(float(_shoff)/H,3),"armpit":(round(_armpit/H,3) if _armpit is not None else None)}
for s in ("L","R"):
    sgn=LSGN if s=="L" else -LSGN; lg=sgn*0.10*H
    sh_lat=sgn*_shoff
    # THE BONE RUNS THROUGH THE ARM (2026-09-26). The hand used to be the
    # lowest outboard vertex, so a drooping fingertip pulled the whole chain
    # 42 to 55 degrees below horizontal under an arm the mesh held at 20; the
    # bone ran beneath the sleeve, and when the walk hung it straight down the
    # sleeve, off-axis, hung out sideways: the forty-five-degree arm that
    # survived every runtime fix. The arm is sliced along its length and a
    # line is fitted through each slice's median height, weighted by count;
    # the chain follows that line from the shoulder to the outermost slice.
    sh_zf=0.80; _fit=False; el_zf=None; sh_fw=0.0; el_fw=0.0; hand_fw=0.0; _how="default"
    _dep=(Y-cy) if sx else (X-cx)                  # depth: forward (+Y) of the body's centre plane, in pt()'s fwd units
    _side=(np.sign(_latS)==sgn)&(np.abs(_latS)>1.15*_shoff)&(_zf<0.92)&(_zf>0.28)
    _cs=[]; _old=None
    if int(_side.sum())>40:
        _la=np.abs(_latS[_side]); _za=_zf[_side]; _da=_dep[_side]
        _ed=np.linspace(float(_la.min()),float(_la.max()),9)
        for _k in range(8):
            _m=(_la>=_ed[_k])&(_la<_ed[_k+1]+(1e-9 if _k==7 else 0))
            if int(_m.sum())>=6: _cs.append((0.5*(_ed[_k]+_ed[_k+1]),float(np.median(_za[_m])),float(_m.sum()),float(np.median(_da[_m]))))
        if len(_cs)>=3:
            _L=np.array([c[0] for c in _cs]); _Zc=np.array([c[1] for c in _cs]); _Wc=np.sqrt(np.array([c[2] for c in _cs]))
            _A=np.vstack([_L,np.ones_like(_L)]).T*_Wc[:,None]
            _slope,_icpt=np.linalg.lstsq(_A,_Zc*_Wc,rcond=None)[0]
            _shz=float(_slope*_shoff+_icpt); _hl=float(_L.max()); _hz=float(_slope*_hl+_icpt)
            if 0.62<_shz<0.90 and 0.30<_hz<0.88 and _hl>0.9*_shoff: _old=(_shz,_hl,_hz,_cs)
    # THE ARM IS WHAT IS ON TOP (2026-12-11). Each slice's median height took
    # in whatever hung beside or below the arm: a hip, a skirt, a coat's hem, a
    # ski pole. One such slice outweighed the arm's own, the line through them
    # missed the shoulder, the fit was thrown out, and the chain fell back to a
    # fixed forty-five degrees under an arm the mesh held level. Twenty-seven
    # people were skinned to bones that lay outside their sleeves, and the
    # sleeve hung off the arm like a bag. Nothing lies above an arm held out,
    # so each slice keeps only what is within an arm's thickness of its own
    # top (the thickness is the arm's depth, read where the arm is alone) and
    # the line is fitted through those. Where both fits stand and agree, the
    # median one is kept, so a figure that rigged well rigs the same.
    _env=None
    _armh=(np.sign(_latS)==sgn)&(np.abs(_latS)>1.15*_shoff)&(_zf<1.02)&(_zf>0.50)
    _reach=float(np.abs(_latS[_armh]).max()) if int(_armh.sum())>40 else 0.0
    try:
        _sideE=(np.sign(_latS)==sgn)&(np.abs(_latS)>1.15*_shoff)&(_zf<1.02)&(_zf>0.28)
        if _reach>=1.6*_shoff and int(_sideE.sum())>40:
            _la=np.abs(_latS[_sideE]); _za=_zf[_sideE]; _da=_dep[_sideE]
            # walked from the hand inward, each slice looking no higher than a
            # little above the one outside it: a goblin's ears and a hat's brim
            # stand over the shoulder, and the hand is the one place only the arm reaches
            _ed=np.linspace(1.15*_shoff,_reach,11); _rows=[]; _pv=None
            for _k in range(9,-1,-1):
                _m=(_la>=_ed[_k])&(_la<_ed[_k+1]+(1e-9 if _k==9 else 0))
                if _pv is not None: _m=_m&(_za<_pv+0.08)
                if int(_m.sum())<6: continue
                _tp=float(np.percentile(_za[_m],97)); _nr=_m&(_za>_tp-0.12); _pv=_tp-0.03
                _rows.append((0.5*(_ed[_k]+_ed[_k+1]),_tp,0.5*float(np.percentile(_da[_nr],95)-np.percentile(_da[_nr],5))/H,_m))
            _rows.reverse()
            if len(_rows)>=4:
                _rr=float(np.clip(np.median([x[2] for x in _rows[len(_rows)//2:]]),0.02,0.09)); _ce=[]
                for _Lk,_tp,_rk,_m in _rows:
                    _am=_m&(_za>_tp-2.2*_rr)
                    _ce.append((_Lk,float(np.median(_za[_am])),float(_am.sum()),float(np.median(_da[_am]))))
                _L=np.array([c[0] for c in _ce]); _Zc=np.array([c[1] for c in _ce]); _Wc=np.sqrt(np.array([c[2] for c in _ce]))
                _A=np.vstack([_L,np.ones_like(_L)]).T*_Wc[:,None]
                _slope,_icpt=np.linalg.lstsq(_A,_Zc*_Wc,rcond=None)[0]
                _shz=float(_slope*_shoff+_icpt); _hl=float(_L.max()); _hz=float(_slope*_hl+_icpt)
                if 0.62<_shz<0.92 and 0.30<_hz<1.0: _env=(_shz,_hl,_hz,_ce)
    except Exception:
        _env=None
    _use=None
    if _reach>=1.6*_shoff or _reach==0.0:
        if _env is not None and (_old is None or abs(_env[0]-_old[0])>0.05 or abs(_env[2]-_old[2])>0.05): _use=_env; _how="top"
        elif _old is not None: _use=_old; _how="median"
    if _use is None and 0.0<_reach<1.6*_shoff:
        # ARMS HELD AT THE SIDES (2026-12-11). A figure made with its arms
        # down has nothing reaching out to slice: the mail carrier's fit failed
        # and the pirate captain's ran seven hundredths of the height, so one
        # got the fixed forty-five degrees through empty air and the other an
        # arm a hand long. The arm is then the body's outline between shoulder
        # and hip, and the chain runs down just inside it.
        try:
            def _edge(zc):
                m=(sgn*_latS>0)&(np.abs(_zf-zc)<0.02)
                if int(m.sum())<12: return None
                la=np.abs(_latS[m]); e=float(np.percentile(la,97))
                return e, float(np.median(_dep[m][la>e-0.07*H]))
            _e1=_edge(0.63); _e2=_edge(0.47)
            if _e1 and _e2:
                _ell=max(_e1[0]-0.035*H,_shoff)
                hand_lat=sgn*max(_shoff,min(_e2[0]-0.035*H,_ell+0.03*H)); hand_zf=0.47; sh_zf=0.80; el_zf=0.63
                _cap=0.2*H; el_fw=float(max(-_cap,min(_cap,_e1[1]))); hand_fw=float(max(-_cap,min(_cap,_e2[1]))); sh_fw=0.5*el_fw
                _fit=True; _how="sides"
        except Exception:
            pass
    if _use is not None:
            _shz,_hl,_hz,_cs=_use
            _L=np.array([c[0] for c in _cs]); _Zc=np.array([c[1] for c in _cs])
            if True:
                sh_zf=_shz; hand_lat=sgn*_hl; hand_zf=_hz; _fit=True
                # THE ELBOW IS ON THE ARM (2026-09-26): a reference holds its
                # arms a little bent, so one straight line from shoulder to
                # hand runs beside the upper arm, not through it, and a sleeve
                # bound off-axis swung fifteen degrees wide of its bone. The
                # elbow sits on the measured centreline at 45% of the reach.
                _elL=_shoff+0.45*(_hl-_shoff); _elz=float(np.interp(_elL,_L,_Zc))
                if 0.40<_elz<0.90: el_zf=_elz
                # THE ARM'S DEPTH (2026-09-26): the chain sat on the body's
                # centre plane while the reference held its arms forward of
                # it; a sleeve bound a quarter of a bone length off-axis swung
                # fifteen degrees wide once the bone hung. Each joint takes the
                # depth of the arm's own slice, capped at a fifth of the height.
                _Dc=np.array([c[3] for c in _cs]); _cap=0.2*H
                sh_fw=float(max(-_cap,min(_cap,np.interp(_shoff,_L,_Dc)))); el_fw=float(max(-_cap,min(_cap,np.interp(_elL,_L,_Dc)))); hand_fw=float(max(-_cap,min(_cap,_Dc[int(np.argmax(_L))])))
    if not _fit:
        # the old detection: lowest vertex clearly outboard, else the A-pose default
        _side=(np.sign(_latS)==sgn)&(np.abs(_latS)>0.55*_shoff)&(_zf<0.80)&(_zf>0.28)
        if int(_side.sum())>8:
            _zz=Z[_side]; _jl=int(np.argmin(_zz))
            hand_lat=float(_latS[_side][_jl]); hand_zf=float((_zz[_jl]-zmin)/H)
            if abs(hand_lat)<0.5*_shoff or hand_zf>0.78 or hand_zf<0.30:
                hand_lat=sgn*0.40*H; hand_zf=0.52     # detection unreliable -> A-pose default
        else:
            hand_lat=sgn*0.40*H; hand_zf=0.52
    if el_zf is None: el_zf=sh_zf+(hand_zf-sh_zf)*0.45
    _armline[s]={"fit":_fit,"how":_how,"shoulder_zf":round(sh_zf,3),"elbow_zf":round(el_zf,3),"hand_zf":round(hand_zf,3),"hand_lat":round(abs(hand_lat)/H,3),"depth":[round(sh_fw/H,3),round(el_fw/H,3),round(hand_fw/H,3)]}
    _al=lambda t: sh_lat+(hand_lat-sh_lat)*t      # lateral along shoulder->hand
    if el_zf is None: el_zf=sh_zf+(hand_zf-sh_zf)*0.45
    _az=lambda t: (sh_zf+(el_zf-sh_zf)*(t/0.45)) if t<=0.45 else (el_zf+(hand_zf-el_zf)*((t-0.45)/0.55))   # height along shoulder->elbow->hand, on the arm's own centreline
    _af=lambda t: (sh_fw+(el_fw-sh_fw)*(t/0.45)) if t<=0.45 else (el_fw+(hand_fw-el_fw)*((t-0.45)/0.55))   # depth along the same chain
    cl=mk("clav_"+s,pt(0,0.80),pt(sh_lat,sh_zf,sh_fw),chest)
    ua=mk("uparm_"+s,pt(_al(0.0),_az(0.0),_af(0.0)),pt(_al(0.45),_az(0.45),_af(0.45)),cl)
    fa=mk("lowarm_"+s,pt(_al(0.45),_az(0.45),_af(0.45)),pt(_al(0.85),_az(0.85),_af(0.85)),ua)
    # THE FOREARM TWISTS ALONG ITS LENGTH (2026-09-26). The palm's turn used
    # to be a rigid roll of the whole forearm against an upper arm that
    # turned less, and the sleeve creased at the elbow. A twist bone lies
    # along the forearm; the forearm bone bends, the twist bone turns, and
    # the skin's share of the turn ramps from the elbow to the wrist.
    mk("lowarm_tw_"+s,pt(_al(0.45),_az(0.45),_af(0.45)),pt(_al(0.85),_az(0.85),_af(0.85)),fa)
    # HANDS CARRY ALMOST NO WEIGHT, AND IT IS NOT THE BONE LENGTH
    # (2026-09-04). Measured on a shipped character, the outermost arm
    # vertices carry lowarm 56.8% and hand 2.6%, so hands never articulate.
    # The obvious theory was that this tail stops at t=1.0 -- the DETECTED
    # hand point -- leaving the fingers past it with no bone reaching them.
    # Tested: extending the tail to t=1.14 and baking the SAME mesh both ways
    # gives identical weights, hand absent from the top twenty either way.
    # Bone-heat simply never assigns these hands anything, whatever the bone
    # length, so the fix has to be a deterministic post-pass that reassigns
    # vertices past the wrist plane. Left at 1.0; the note is the result.
    mk("hand_"+s,pt(_al(0.85),_az(0.85),_af(0.85)),pt(_al(1.0),_az(1.0),_af(1.0)),fa)
    # NOTE (2026-08-05, tested + rejected): a rest "knee bend hint" (knee offset
    # 1.8cm forward) was tried to give the hinge a preferred fold direction.
    # It is a NO-OP here and was reverted — aim() points each bone AT the source
    # direction absolutely, so the rest pose only sets the bone's ROLL, never the
    # resulting direction. Re-baked clips were bit-identical with and without it
    # (attack knee offset -0.0750..-0.0216 either way). Keep the legs straight;
    # knee direction is inherited from the source clip, so fix knees there.
    # THE LEG BONES RUN THROUGH THE LEG (2026-09-27). A fixed tenth of the
    # height put the shin bone three to five centimetres behind the shin's
    # own centre; the hip, knee and ankle now take the lateral and depth
    # medians of this side's leg cloud at their heights, so the knee sits
    # forward of the hip-ankle line as a knee does.
    _legside=(sgn*_latS>0.02*H)&(_zf<0.52)
    def _jc(zlo,zhi,default_lat,default_fw=0.0):
        m=_legside&(_zf>=zlo)&(_zf<zhi)
        if int(m.sum())<20: return default_lat, default_fw
        return float(np.median(_latS[m])), float(np.median(_dep[m]))
    _dep=(Y-cy) if sx else (X-cx)
    hip_l,hip_f=_jc(0.44,0.52,lg); kne_l,kne_f=_jc(0.25,0.31,lg); ank_l,ank_f=_jc(0.03,0.08,lg)
    th=mk("upleg_"+s,pt(hip_l,0.50,hip_f),pt(kne_l,0.28,kne_f),hips)
    sh=mk("lowleg_"+s,pt(kne_l,0.28,kne_f),pt(ank_l,0.05,ank_f),th)
    mk("foot_"+s,pt(ank_l,0.05,ank_f),pt(ank_l,0.0,ank_f+0.12),sh)
bpy.ops.object.mode_set(mode="OBJECT")
amod=o.modifiers.get("HeroArmature") or o.modifiers.new("HeroArmature","ARMATURE"); amod.object=rig
# ── SMOOTH SKIN via a watertight VOXEL PROXY + bone-heat, weights transferred to
# the detail mesh. Bone-heat fails on raw TRELLIS shells (non-watertight -> empty
# weights), but a voxel remesh is closed/manifold so it succeeds, giving smooth
# deltoid/shoulder/elbow falloff instead of crude nearest-bone steps. Weights come
# back via data_transfer (nearest-interpolated). Falls back to manual nearest-bone
# on ANY problem, so this can never bind worse than before.
skin_mode="manual"
# RETRY LADDER (Phase 82): bone-heat goes SPARSE when the voxel proxy still
# has disconnected shells (armor plates, gear). Coarser voxels FUSE the
# shells into one watertight body, so step up until the heat solve covers.
for _vox in (max(0.012,H/110.0), max(0.02,H/70.0), max(0.03,H/45.0)):
    try:
        bpy.ops.object.select_all(action='DESELECT')
        proxy=o.copy(); proxy.data=o.data.copy(); proxy.name="HeroProxy"
        for _m in list(proxy.modifiers): proxy.modifiers.remove(_m)
        bpy.context.scene.collection.objects.link(proxy)
        _rm=proxy.modifiers.new("rm","REMESH"); _rm.mode='VOXEL'; _rm.voxel_size=_vox
        bpy.context.view_layer.objects.active=proxy; proxy.select_set(True)
        bpy.ops.object.modifier_apply(modifier="rm")
        bpy.ops.object.select_all(action='DESELECT')
        proxy.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active=rig
        bpy.ops.object.parent_set(type='ARMATURE_AUTO')   # bone-heat onto the watertight proxy
        proxy.parent=None
        _cov=sum(1 for v in proxy.data.vertices if len(v.groups))
        if not len(proxy.vertex_groups) or _cov < 0.6*len(proxy.data.vertices):
            raise RuntimeError("boneheat_sparse")
        for vg in proxy.vertex_groups:
            if vg.name not in o.vertex_groups: o.vertex_groups.new(name=vg.name)
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True); proxy.select_set(True); bpy.context.view_layer.objects.active=proxy
        bpy.ops.object.data_transfer(data_type='VGROUP_WEIGHTS', vert_mapping='POLYINTERP_NEAREST',
                                     layers_select_src='ALL', layers_select_dst='NAME')
        skin_mode="voxel_proxy(v%.3f)"%_vox
    except Exception as _e:
        skin_mode="manual("+type(_e).__name__+")"
        for _g in list(o.vertex_groups):      # half-written groups poison retry
            o.vertex_groups.remove(_g)
    finally:
        _p=bpy.data.objects.get("HeroProxy")
        if _p: bpy.data.objects.remove(_p, do_unlink=True)
        bpy.ops.object.select_all(action='DESELECT')
    if skin_mode.startswith("voxel"): break
if skin_mode.startswith("voxel"):
    # THE WEIGHTS ARE CLEANED (2026-09-27). Bone heat on the proxy, carried
    # over by nearest interpolation, left the right thigh holding a fifth of
    # the shin's middle and the ankle an even split over four centimetres,
    # and nothing kept a left bone off the right leg. Same-side mask, a
    # prune, a few passes of smoothing over the mesh's own edges, and a
    # renormalize; the arm and leg passes below then shape the joints.
    try:
        _names=[sg[0] for sg in segs]; _gidx={vg.name:vg.index for vg in o.vertex_groups}
        _nb=len(o.vertex_groups); _W=np.zeros((len(V),_nb),dtype=np.float64)
        for _v in me.vertices:
            for _g in _v.groups: _W[_v.index,_g.group]=float(_g.weight)
        _LSm=LSGN*(SA-smid); _mar=0.05*H; _mask=np.ones_like(_W)
        for _gn,_gi in _gidx.items():
            if _gn.endswith("_L"): _mask[_LSm<-_mar,_gi]=0.0
            elif _gn.endswith("_R"): _mask[_LSm>_mar,_gi]=0.0
        _W*=_mask
        _ecount=len(me.edges); _ev=np.empty(_ecount*2,dtype=np.int64); me.edges.foreach_get("vertices",_ev); _ev=_ev.reshape(-1,2)
        _cnt=np.zeros(len(V)); np.add.at(_cnt,_ev[:,0],1); np.add.at(_cnt,_ev[:,1],1); _cnt=np.maximum(_cnt,1)[:,None]
        _acc=np.zeros_like(_W)
        for _it in range(3):
            _acc[:]=0.0; np.add.at(_acc,_ev[:,0],_W[_ev[:,1]]); np.add.at(_acc,_ev[:,1],_W[_ev[:,0]])
            _W=0.5*_W+0.5*(_acc/_cnt); _W*=_mask
        _W[_W<0.02]=0.0
        _top=np.argsort(-_W,axis=1)[:,4:]; np.put_along_axis(_W,_top,0.0,axis=1)   # four influences at most
        _W/=np.maximum(_W.sum(1,keepdims=True),1e-9)
        for _gn,_gi in _gidx.items():
            _vg=o.vertex_groups[_gi]; _col=_W[:,_gi]; _on=np.where(_col>1e-4)[0]; _off=np.where(_col<=1e-4)[0]
            if len(_off): _vg.remove(_off.tolist())
            _q=np.round(_col[_on]*127).astype(np.int64)
            for _L in np.unique(_q):
                if _L: _vg.add(_on[_q==_L].tolist(),float(_L)/127.0,"REPLACE")
        skin_mode+="+clean"
    except Exception as _ce:
        skin_mode+="+clean_failed("+type(_ce).__name__+")"
if not skin_mode.startswith("voxel"):
    # ── MANUAL nearest-bone fallback (proven). SAME-SIDE limb constraint: a vertex
    # clearly on one side of the centreline must NOT bind to the opposite side's
    # leg/arm bones (else thin close-set legs merge into a blob under stride).
    names=[s[0] for s in segs]; dmat=np.empty((len(V),len(segs)))
    for bi,(nm,h,t) in enumerate(segs):
        seg=t-h; L2=max(float(seg@seg),1e-9); u=np.clip(((V-h)@seg)/L2,0,1)
        proj=h[None,:]+u[:,None]*seg[None,:]; dmat[:,bi]=np.linalg.norm(V-proj,axis=1)
    _mar=0.05*H
    # _LS is +ve on the anatomical LEFT half, so the masks follow the same
    # handedness the bones were built with instead of assuming L == -side.
    _LS=LSGN*(SA-smid)
    for bi,nm in enumerate(names):
        if nm.endswith("_L"):       dmat[_LS<-_mar, bi]=1e9
        elif nm.endswith("_R"):     dmat[_LS> _mar, bi]=1e9
    K=min(4,dmat.shape[1]); idxK=np.argsort(dmat,axis=1)[:,:K]; dK=np.take_along_axis(dmat,idxK,1)
    wK=1.0/np.maximum(dK,1e-6)**2; wK/=wK.sum(1,keepdims=True); wK[wK<0.03]=0; wK/=np.maximum(wK.sum(1,keepdims=True),1e-9)
    # densify: W (nv x nbones)
    W=np.zeros((len(V), len(segs)), dtype=np.float64)
    np.put_along_axis(W, idxK, wK, axis=1)
    # LAPLACIAN WEIGHT SMOOTHING: hard nearest-bone steps tear thin strands in
    # motion (the 'strings'). Diffuse weights over mesh adjacency so joints get
    # bone-heat-like smooth falloff; re-assert the same-side mask each pass so
    # L/R never bleed across the centreline.
    ecount=len(me.edges)
    ev=np.empty(ecount*2, dtype=np.int64); me.edges.foreach_get("vertices", ev)
    ev=ev.reshape(-1,2)
    nb_acc=np.zeros_like(W); nb_cnt=np.zeros(len(V))
    np.add.at(nb_cnt, ev[:,0], 1); np.add.at(nb_cnt, ev[:,1], 1)
    nb_cnt=np.maximum(nb_cnt,1)[:,None]
    side_mask=np.ones_like(W)
    for bi,nm in enumerate(names):
        if nm.endswith("_L"):   side_mask[_LS<-_mar, bi]=0.0
        elif nm.endswith("_R"): side_mask[_LS> _mar, bi]=0.0
    for _it in range(8):
        nb_acc[:]=0.0
        np.add.at(nb_acc, ev[:,0], W[ev[:,1]])
        np.add.at(nb_acc, ev[:,1], W[ev[:,0]])
        W=0.55*W+0.45*(nb_acc/nb_cnt)
        W*=side_mask
        W/=np.maximum(W.sum(1,keepdims=True),1e-9)
    W[W<0.05]=0.0
    W/=np.maximum(W.sum(1,keepdims=True),1e-9)
    for bi,nm in enumerate(names):
        wv=W[:,bi]; lv=np.where(wv>1e-4)[0]
        if not len(lv): continue
        vg=o.vertex_groups.get(nm) or o.vertex_groups.new(name=nm)
        q=np.round(wv[lv]*63).astype(np.int64)
        for L in np.unique(q):
            if L: vg.add(lv[q==L].tolist(),float(L)/63.0,"REPLACE")
# THE ARM OWNS ITS SLEEVE (2026-09-26). Bone heat on the voxel proxy left the
# upper arm's own vertices part-owned by the clavicle (17% on a scientist's
# left arm) and the deltoid cap owned by the clavicle and chest outright. The
# skeleton hung the arm at 6 degrees; the skin followed to 25 and the
# shoulder cap stayed where the T-pose put it, which reads as arms held out.
# A deterministic pass: every vertex inside the upper arm's own cylinder,
# from a little inboard of the shoulder joint to the elbow, belongs to the
# upper arm, easing in across the shoulder cap so the deltoid turns with the
# arm and the chest does not; the elbow keeps the forearm's share.
def _blend(i, target, k):
    # (1-k) of what bone heat gave, k of the pass, over every group the vertex touches
    v=me.vertices[i]; old={g.group:float(g.weight) for g in v.groups}
    groups=set(old)|set(target)
    for gi in groups:
        w=(1.0-k)*old.get(gi,0.0)+k*target.get(gi,0.0)
        vg=o.vertex_groups[gi]
        if w>1e-3: vg.add([i],w,"REPLACE")
        elif gi in old: vg.remove([i])
_armfix={"L":0,"R":0}
try:
    _segd={n:(h,t) for n,h,t in segs}
    _LSa=LSGN*(SA-smid); _zfa=(Z-zmin)/H
    _vgn={vg.name:vg for vg in o.vertex_groups}
    for s in ("L","R"):
        if "uparm_"+s not in _segd or "clav_"+s not in _vgn: continue
        h,t=_segd["uparm_"+s]; seg=t-h; L2=max(float(seg@seg),1e-9); u=((V-h)@seg)/L2
        proj=h[None,:]+np.clip(u,0,1)[:,None]*seg[None,:]; d=np.linalg.norm(V-proj,axis=1)
        sgn=1.0 if s=="L" else -1.0
        core=(u>0.30)&(u<0.70)&(d<0.12*H)&(sgn*_LSa>0)
        r=max(float(np.percentile(d[core],75)) if int(core.sum())>20 else 0.05*H, 0.03*H)
        sel=np.where((sgn*_LSa>0)&(_zfa>0.55)&(d<1.7*r)&(u>-0.10)&(u<0.85))[0]
        up=_vgn.get("uparm_"+s); cl=_vgn.get("clav_"+s); lo=_vgn.get("lowarm_"+s)
        if up is None or cl is None: continue
        for i in sel.tolist():
            v=me.vertices[i]; ui=float(u[i]); di=float(d[i])
            x=min(max((ui+0.10)/0.40,0.0),1.0); w_up=x*x*(3-2*x)          # 0 just inboard of the joint, 1 from three tenths along the bone: the deltoid cap turns with the arm without a crease (2026-09-28, was a sixth)
            w_lo=0.0
            for g in v.groups:
                if lo and g.group==lo.index and ui>0.70: w_lo=float(g.weight)
            w_up=min(w_up, 1.0-w_lo); w_cl=max(0.0,1.0-w_up-w_lo)
            kd=min(max((1.7*r-di)/(0.45*r),0.0),1.0); kd=kd*kd*(3-2*kd)   # full inside 1.25 r, fading to the heat's own weights at 1.7 r
            target={up.index:w_up, cl.index:w_cl}
            if lo and w_lo>0: target[lo.index]=w_lo
            _blend(i, target, kd)
        _armfix[s]=int(len(sel))
        # the forearm: its weight shared between the bending bone and the twist bone, by the distance from the elbow
        tw=_vgn.get("lowarm_tw_"+s)
        if lo is not None and tw is not None and "lowarm_"+s in _segd:
            h2,t2=_segd["lowarm_"+s]; seg2=t2-h2; L22=max(float(seg2@seg2),1e-9); u2=((V-h2)@seg2)/L22
            proj2=h2[None,:]+np.clip(u2,0,1)[:,None]*seg2[None,:]; d2=np.linalg.norm(V-proj2,axis=1)
            sel2=np.where((sgn*_LSa>0)&(d2<1.7*r)&(u2>0.0)&(u2<1.15))[0]
            for i in sel2.tolist():
                v=me.vertices[i]; wl=0.0
                for g in v.groups:
                    if g.group==lo.index: wl=float(g.weight)
                if wl<=1e-3: continue
                f=min(max((float(u2[i])-0.08)/0.85,0.0),1.0); f=f*f*(3-2*f)
                lo.add([i],wl*(1.0-f),"REPLACE") if wl*(1.0-f)>1e-3 else lo.remove([i])
                if wl*f>1e-3: tw.add([i],wl*f,"REPLACE")
            _armfix[s+"_twist"]=int(len(sel2))
except Exception as _ae:
    _armfix={"error":type(_ae).__name__}
# THE KNEE AND THE ANKLE BLEND (2026-09-27). Inside each leg's cylinder the
# thigh, shin and foot weights follow the height: a smoothstep three
# hundredths of the height either side of the knee, two either side of
# the ankle, blended radially into what the heat gave, as the sleeve is.
_legfix={}
try:
    _vgn={vg.name:vg for vg in o.vertex_groups}
    for s in ("L","R"):
        th_=_vgn.get("upleg_"+s); sh_=_vgn.get("lowleg_"+s); ft_=_vgn.get("foot_"+s); hp_=_vgn.get("hips")
        if not (th_ and sh_ and ft_ and "upleg_"+s in _segd and "lowleg_"+s in _segd): continue
        sgn=1.0 if s=="L" else -1.0
        h,t=_segd["upleg_"+s]; h2,t2=_segd["lowleg_"+s]
        # the leg's axis from hip to ankle, the radius from the thigh's middle
        ax=t2-h; L2=max(float(ax@ax),1e-9); u=((V-h)@ax)/L2
        proj=h[None,:]+np.clip(u,0,1)[:,None]*ax[None,:]; d=np.linalg.norm(V-proj,axis=1)
        core=(u>0.2)&(u<0.5)&(d<0.14*H)&(sgn*_LSa>0)
        r=max(float(np.percentile(d[core],80)) if int(core.sum())>20 else 0.07*H, 0.04*H)
        zk=0.28; za=0.05
        sel=np.where((sgn*_LSa>0)&(_zfa<0.50)&(d<1.6*r))[0]
        def _ss(x): x=min(max(x,0.0),1.0); return x*x*(3-2*x)
        n=0
        for i in sel.tolist():
            zi=float(_zfa[i]); di=float(d[i])
            k_th=_ss((zi-(zk-0.03))/0.06); k_sh=_ss((zi-(za-0.02))/0.04)
            w_th=k_th; w_sh=(1.0-k_th)*k_sh; w_ft=(1.0-k_th)*(1.0-k_sh)
            # the hips keep their share at the very top of the thigh, from the heat
            v=me.vertices[i]; w_hp=0.0
            if hp_ is not None and zi>0.44:
                for g in v.groups:
                    if g.group==hp_.index: w_hp=float(g.weight)
            sc=1.0-w_hp
            target={th_.index:w_th*sc, sh_.index:w_sh*sc, ft_.index:w_ft*sc}
            if w_hp>0: target[hp_.index]=w_hp
            kd=min(max((1.6*r-di)/(0.4*r),0.0),1.0); kd=kd*kd*(3-2*kd)
            _blend(i, target, kd); n+=1
        _legfix[s]=n
except Exception as _le:
    _legfix={"error":type(_le).__name__}
# THE PALM (2026-09-26). A reference holds its hands open to the camera, so
# when the arm hangs the palm faces forward; a person's palms face the
# thigh. The palm is the flat of the hand: the least-variance axis of the
# hand's vertices. Its bind-pose normal is stored on the rig, and the
# retarget turns the forearm and hand each frame so it faces the body.
_palm={}
try:
    for s in ("L","R"):
        if "hand_"+s not in _segd: continue
        h,t=_segd["hand_"+s]; seg=t-h; L2=max(float(seg@seg),1e-9); u=((V-h)@seg)/L2
        proj=h[None,:]+np.clip(u,0,1)[:,None]*seg[None,:]; d=np.linalg.norm(V-proj,axis=1)
        sel=(u>-0.15)&(u<1.35)&(d<0.09*H)
        if int(sel.sum())<40: continue
        P=V[sel]-V[sel].mean(0); w,vec=np.linalg.eigh(P.T@P); n=vec[:,0]
        # sign: the palms of a reference face the camera, which is the body's front (+Y); flat hands face down
        if abs(n[1])>=abs(n[2]): n=n if n[1]>0 else -n
        else: n=n if n[2]<0 else -n
        rig["palm_"+s]=[float(n[0]),float(n[1]),float(n[2])]
        _palm[s]=[round(float(x),3) for x in n]
except Exception as _pe:
    _palm={"error":type(_pe).__name__}
# A HAT IS THE HEAD'S (2026-12-11). With the shoulder joint where the shoulder
# is, an explorer's hat brim came inside the upper arm's reach and a wizard's
# drooping hat tip took a share of the arm from the heat; when the arm hung,
# the brim was drawn out into wings and the tip into a rod. Over the
# shoulders and above the chin, nothing belongs to an arm: what the arm
# chain held there is handed to the head.
_hatfix=0
try:
    _zh=(Z-zmin)/H; _lh=np.abs(SA-smid)
    _hd=o.vertex_groups.get("head")
    _armg=[vg.index for vg in o.vertex_groups if vg.name.split("_")[0] in ("clav","uparm","lowarm","hand")]
    if _hd is not None:
        for _i in np.where((_zh>0.88)&(_lh<_shoff+0.10*H))[0].tolist():
            _mv=0.0; _hw=0.0
            for _g in me.vertices[_i].groups:
                if _g.group in _armg: _mv+=float(_g.weight)
                elif _g.group==_hd.index: _hw=float(_g.weight)
            if _mv>1e-3:
                for _gi in _armg: o.vertex_groups[_gi].remove([_i])
                _hd.add([_i],min(1.0,_hw+_mv),"REPLACE"); _hatfix+=1
except Exception as _he:
    _hatfix=type(_he).__name__
# NO VERTEX IS LEFT WITHOUT A BONE (2026-12-11). The heat, the same-side mask
# and the prune between them left a few hundred vertices with no weight at
# all, mostly at the fingertips. The exporter hangs those on a bone of its own
# that never moves, so they stayed where the reference held its hands while
# the hand they belong to hung at the hip: a spike a metre long from the palm,
# on thirty-seven people. Each takes the weights of the nearest vertex that
# has some.
_orph=0
try:
    _tot=np.zeros(len(me.vertices))
    for _v in me.vertices:
        for _g in _v.groups: _tot[_v.index]+=_g.weight
    _lost=np.where(_tot<0.05)[0]; _have=np.where(_tot>=0.5)[0]
    if len(_lost) and len(_have):
        from mathutils import kdtree as _kdm
        _kt=_kdm.KDTree(len(_have))
        for _n,_i in enumerate(_have.tolist()): _kt.insert(me.vertices[_i].co,_n)
        _kt.balance()
        for _i in _lost.tolist():
            _src=me.vertices[int(_have[_kt.find(me.vertices[_i].co)[1]])]
            for _g in list(me.vertices[_i].groups): o.vertex_groups[_g.group].remove([_i])
            for _g in _src.groups: o.vertex_groups[_g.group].add([_i],float(_g.weight),"REPLACE")
        _orph=int(len(_lost))
except Exception as _oe:
    _orph=type(_oe).__name__
__result__=json.dumps({"ok":True,"H":round(float(H),3),"side":"X" if sx else "Y","bones":len(arm.bones),"skin":skin_mode,"orphans":_orph,"hat":_hatfix,"armfix":_armfix,"legfix":_legfix,"armline":_armline,"facing":facing,"palm":_palm})
'''


# ── BLOCK 2: import BVH, frame-align, retarget (loop to TOTAL), camera, bake.
_RETARGET_CODE = r'''
BVHPATH=r"__BVH__"; TOTAL=__TOTAL__; FPS=__FPS__; TRACK=__TRACK__; WIDE=__WIDE__
LEAN=float("__LEAN__" if "__LEAN__"[0] in "0123456789." else "0.0")        # forward trunk lean, radians, per clip
ELBOW=float("__ELBOW__" if "__ELBOW__"[0] in "0123456789." else "0.35")   # the forearm's bias toward the upper arm
ABDUCT=float("__ABDUCT__" if "__ABDUCT__"[0] in "0123456789." else "0.17")   # the upper arm's outboard lateral cap, sin of the angle; 0 = free
STAND=float("__STAND__" if "__STAND__"[0] in "0123456789." else "0.0")       # how far the legs are drawn toward straight down: an idle stands, a walk keeps its stride
# INPLACE: game-export mode — no root/object translation keyframes (the game's
# physics controller moves the character) and no rest ease-in (clips must loop
# cleanly). False for the video pipeline = behavior unchanged.
INPLACE=__INPLACE__
import bpy, json, math
import numpy as np
from mathutils import Vector, Matrix
rig=bpy.data.objects.get("HeroRig"); o=bpy.data.objects.get("__HERO__")
if rig is None or o is None:
    __result__=json.dumps({"ok":False,"reason":"no rig/hero"})
else:
    pre=set(bpy.data.objects.keys())
    bpy.ops.import_anim.bvh(filepath=BVHPATH, global_scale=1.0, rotate_mode="NATIVE",
                            axis_forward="-Z", axis_up="Y", update_scene_fps=False, update_scene_duration=True)
    src=[bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in pre and bpy.data.objects[k].type=="ARMATURE"][0]
    MAP={"spine":"Spine","chest":"Spine1","neck":"Neck","head":"Head",
     "clav_L":"LeftShoulder","uparm_L":"LeftArm","lowarm_L":"LeftForeArm","hand_L":"LeftHand",
     "clav_R":"RightShoulder","uparm_R":"RightArm","lowarm_R":"RightForeArm","hand_R":"RightHand",
     "upleg_L":"LeftUpLeg","lowleg_L":"LeftLeg","foot_L":"LeftFoot",
     "upleg_R":"RightUpLeg","lowleg_R":"RightLeg","foot_R":"RightFoot"}
    ORDER=["spine","chest","neck","head","clav_L","uparm_L","lowarm_L","hand_L",
     "clav_R","uparm_R","lowarm_R","hand_R","upleg_L","lowleg_L","foot_L","upleg_R","lowleg_R","foot_R"]
    sc=bpy.context.scene
    # CLIP LENGTH (2026-08-05): read the length off the imported ACTION, not off
    # scene.frame_end. reset_scene does not restore the frame range, so the scene
    # still carries the previous bake's range — and a game export rigs several
    # humans in one Blender session, so every character after the first was
    # trimming its clean walk window against the wrong clip length.
    bvh_len=sc.frame_end
    try:
        _act=src.animation_data.action if src.animation_data else None
        if _act is not None: bvh_len=max(2,int(round(_act.frame_range[1])))
    except Exception: pass
    step=max(1,int(round(120.0/FPS)))
    RB={b.name:b.matrix_local.to_3x3() for b in rig.data.bones}
    def swm(n):
        pb=src.pose.bones.get(n); return (src.matrix_world@pb.matrix) if pb else None
    # CLEAN WALK WINDOW: CMU clips open with a calibration/settle pose (feet
    # together, arms out — a near-T-pose) before the walk establishes. Looping
    # the whole clip to fill TOTAL frames re-samples that startup pose and the
    # character goes airborne/legs-together mid-shot. Trim leading calibration +
    # trailing settle and forward-loop ONLY within the clean window.
    # WINDOW (2026-09-04). This used to be a fixed 6%..98% of the source clip
    # and then LOOP inside it, which is exactly right for a walk or a run,
    # because those are cycles — any window of a cycle is the cycle. It is
    # wrong for everything else. A jump looped across its whole trial samples
    # the landing back into the take-off; a 2.7MB standing-idle trial looped
    # end to end wanders through minutes of unrelated motion. One-shot and
    # long clips need to name the slice that holds the motion, so the window
    # is now per-action data (assets/mocap/catalog.json) with the old
    # 6%..98% as the default.
    lo=max(1,int(__LOF__*bvh_len)); hi=max(lo+2, min(bvh_len-1, int(__HIF__*bvh_len))); win=max(1,hi-lo)
    # net forward travel over the clean window (robust frame-align, immune to the loop)
    sc.frame_set(lo); bpy.context.view_layer.update(); hip_lo=swm("Hips").translation.copy()
    _lu=swm("LeftUpLeg"); _ru=swm("RightUpLeg")
    _lat=(Vector(_lu.translation)-Vector(_ru.translation)) if (_lu and _ru) else Vector((0,0,0))
    _lat.z=0
    sc.frame_set(hi); bpy.context.view_layer.update(); hip_hi=swm("Hips").translation.copy()
    samp=[]; lats=[]
    for i in range(TOTAL):
        sc.frame_set(lo+(i*step)%win); bpy.context.view_layer.update()
        dirs={c:((swm(b).to_3x3()@Vector((0,1,0))).normalized() if swm(b) else None) for c,b in MAP.items()}
        samp.append((dirs, swm("Hips").translation.copy()))
        _pl=(swm("LeftUpLeg").translation-swm("RightUpLeg").translation) if (swm("LeftUpLeg") and swm("RightUpLeg")) else None
        _sl=(swm("LeftArm").translation-swm("RightArm").translation) if (swm("LeftArm") and swm("RightArm")) else None
        lats.append((_pl,_sl))
    hip0=samp[0][1]
    slu=swm("LeftUpLeg"); slf=swm("LeftFoot")
    sleg=(Vector(slu.translation)-Vector(slf.translation)).length or 1.0
    hleg=(Vector(rig.pose.bones["upleg_L"].head)-Vector(rig.pose.bones["foot_L"].head)).length or 1.0
    scale=hleg/sleg
    # FRAME-ALIGN by FORWARD — keep the body at the REFERENCE orientation (like
    # the procedural gait / animals / cars) and rotate the MOCAP so the clip's
    # travel maps to the hero's reference forward (the foot-bone direction). The
    # character then walks in the direction it already FACES; we do NOT re-orient
    # the torso (re-orienting it was what flipped the torso vs the legs/feet).
    Rz=Matrix.Identity(3)
    hero_fwd=(RB["foot_L"]@Vector((0,1,0))); hero_fwd.z=0
    # FORWARD OVERRIDE (2026-10-03): the foot bone is the rig's guess at where
    # the toes are; on a boot with a heavy heel it points to the heel and the
    # whole clip walks toward the character's back (the knight, the viking,
    # the wizard). A caller that knows better passes -1 (or a fixed axis).
    _FS=float("__FWDSIGN__" if "__FWDSIGN__"[0] in "-0123456789." else "1")
    hero_fwd=hero_fwd*_FS
    src_tr=(hip_hi-hip_lo).copy(); src_tr.z=0
    # SOURCE FORWARD (2026-08-05, #KNEES): net hip travel only means "forward"
    # for a LOCOMOTION clip. The fight clip is performed in place — measured
    # 0.10 leg-lengths of net travel against 3.9 for walk and 6.4 for run — so
    # its travel vector is noise, and aligning to it yawed the whole retargeted
    # body ~90 deg off. That is what read as backward-bending knees in 'attack'
    # (walk/run were always clean). Below the threshold take forward from the
    # source pelvis, which is well defined no matter how little the clip travels.
    if src_tr.length < 0.75*sleg and _lat.length>1e-6:
        src_tr=_lat.normalized().cross(Vector((0,0,1)))
    if hero_fwd.length>1e-3 and src_tr.length>1e-3:
        hero_fwd.normalize(); src_tr.normalize()
        yaw=math.atan2(src_tr.cross(hero_fwd).z, src_tr.dot(hero_fwd)); Rz=Matrix.Rotation(yaw,3,'Z')
        samp=[({c:(Rz@v if v else None) for c,v in dd.items()}, hip0+Rz@(hp-hip0)) for dd,hp in samp]
    net=Rz@(hip_hi-hip_lo)   # per-cycle forward travel (in aligned space) — keeps
                             # world translation CONTINUOUS across the loop wrap.
    for pb in rig.pose.bones: pb.rotation_mode="QUATERNION"
    sc.frame_start=1; sc.frame_end=TOTAL
    try: bpy.context.preferences.edit.keyframe_new_interpolation_type="LINEAR"
    except Exception: pass
    base=rig.location.copy(); baseo=o.location.copy()
    # THE PELVIS TURNS, THE THORAX ANSWERS, THE HIPS RIDE (2026-09-26).
    # Measured walking (LOCOMOTION.md): the pelvis rotates about the vertical
    # by some four degrees each way, the thorax counter-rotates by three to
    # eight, and the centre of mass rises and falls three to five centimetres
    # twice a stride. The hips were pinned to the rest orientation and, in
    # game clips, to a fixed height, so the legs swung under a frozen pelvis
    # and the feet hovered and slid. From the source: the yaw of the hip line
    # and of the shoulder line about the vertical, each relative to its mean,
    # and the hip height relative to its mean, all in the aligned frame.
    def _yaw_delta(vs):
        vs=[(Rz@v) for v in vs if v is not None]
        if len(vs)<2: return [0.0]*len(lats)
        mv=Vector((sum(v.x for v in vs),sum(v.y for v in vs),0.0))
        if mv.length<1e-6: return [0.0]*len(lats)
        mv.normalize(); out=[]
        for v in vs:
            w=Vector((v.x,v.y,0.0))
            if w.length<1e-6: out.append(0.0); continue
            w.normalize(); out.append(max(-0.21,min(0.21,math.atan2(mv.cross(w).z, mv.dot(w)))))   # twelve degrees at most
        return out
    _pyaw=_yaw_delta([l[0] for l in lats]); _tyaw=_yaw_delta([l[1] for l in lats])
    _hz=[hp.z for _,hp in samp]; _hzm=sum(_hz)/max(len(_hz),1)
    twist=[(_pyaw[i] if i<len(_pyaw) else 0.0, _tyaw[i] if i<len(_tyaw) else 0.0, max(-0.06,min(0.06,(_hz[i]-_hzm)*scale))) for i in range(TOTAL)]
    # CLAVICLE CONE (2026-08-05, #ARMS): the clavicle is the only purely LATERAL
    # bone in the chain and it carries ~7% of the skin weight, so any error in
    # the source-to-hero frame lands on it amplified — a bad frame flips it ~180
    # deg and drags the whole arm across the chest. A real clavicle travels only
    # ~15-25 deg, so clamping to that cone is anatomically free in the healthy
    # case and makes the catastrophic flip unreachable in the degenerate one.
    CONE={"clav_L":0.44,"clav_R":0.44}
    def cone(c, d):
        lim=CONE.get(c)
        if lim is None or d is None: return d
        r=(RB[c]@Vector((0,1,0))).normalized()
        a=r.angle(d, 0.0)
        return d if a<=lim else r.slerp(d, lim/a).normalized()
    def aim(c, dirv):
        pb=rig.pose.bones[c]; head=pb.matrix.translation.copy(); rest=pb.bone.matrix_local
        d0=(rest.to_3x3()@Vector((0,1,0))).normalized()
        basis=(d0.rotation_difference(dirv).to_matrix()@rest.to_3x3())
        pb.matrix=Matrix.Translation(head)@basis.to_4x4(); bpy.context.view_layer.update()
    # the palm turns to the body: the bind-pose palm normal carried through the
    # bone's current basis, then the twist about the bone's own axis that
    # points it at the torso's centre line; the forearm and the hand take the
    # whole twist, the upper arm two fifths so the sleeve does not crease
    _palmW={s:(Vector(rig["palm_"+s]) if rig.get("palm_"+s) else None) for s in ("L","R")}
    def palm_twist(c, dirv, s):
        pw=_palmW.get(s)
        if pw is None: return 0.0
        pb=rig.pose.bones[c]; B=pb.matrix.to_3x3(); rest=RB[c]
        n_now=(B@(rest.inverted()@pw)).normalized(); axis=dirv.normalized()
        tc=rig.pose.bones["hips"].matrix.translation; hp=pb.matrix.translation
        target=Vector((tc.x-hp.x,tc.y-hp.y,0.0)); target=target-axis*target.dot(axis)
        n_perp=n_now-axis*n_now.dot(axis)
        if target.length<1e-4 or n_perp.length<1e-4: return 0.0
        target.normalize(); n_perp.normalize()
        return math.atan2(n_perp.cross(target).dot(axis), n_perp.dot(target))
    def roll(c, angle, dirv):
        if abs(angle)<1e-4: return
        pb=rig.pose.bones[c]; head=pb.matrix.translation.copy()
        pb.matrix=Matrix.Translation(head)@(Matrix.Rotation(angle,3,dirv.normalized())@pb.matrix.to_3x3()).to_4x4(); bpy.context.view_layer.update()
    def aim_full(name, R3, frame):
        pb=rig.pose.bones[name]; head=pb.matrix.translation.copy()
        pb.matrix=Matrix.Translation(head)@R3.to_4x4(); bpy.context.view_layer.update()
        pb.keyframe_insert("rotation_quaternion",frame=frame)
    _fwdv=None; _latv=None; LSGN_W=1.0        # _latv = up x forward is the anatomical left, so left's outboard is +_latv
    if hero_fwd.length>1e-3:
        _fwdv=Vector((hero_fwd.x,hero_fwd.y,0.0)).normalized(); _latv=Vector((0,0,1)).cross(_fwdv).normalized()
    path=[]
    for i in range(TOTAL):
        f=1+i; dirs,hp=samp[i]
        cyc=(i*step)//win   # completed loop cycles -> add net travel so we keep walking forward
        dx=(hp.x-hip0.x+cyc*net.x)*scale; dy=(hp.y-hip0.y+cyc*net.y)*scale; dz=(hp.z-hip0.z)*scale*0.5
        if not INPLACE:
            rig.location=(base.x+dx,base.y+dy,base.z+dz); rig.keyframe_insert("location",frame=f)
            o.location=(baseo.x+dx,baseo.y+dy,baseo.z+dz); o.keyframe_insert("location",frame=f)
        bpy.context.view_layer.update()
        # the hips keep the reference facing (the root rotation is never
        # retargeted, which is what flipped torsos) and take only the small
        # pelvic yaw about the vertical, and in game clips the vertical ride
        _py,_ty,_hzi=twist[i]; _lowdir={}; _twist_arm={}
        _hb=rig.pose.bones["hips"]; _hrest=_hb.bone.matrix_local
        _hhead=_hrest.translation.copy()+(Vector((0,0,_hzi)) if INPLACE else Vector((0,0,0)))
        _hlean=(Matrix.Rotation(LEAN,3,_latv) if (LEAN and _latv is not None) else Matrix.Identity(3))
        _hb.matrix=Matrix.Translation(_hhead)@(_hlean@Matrix.Rotation(_py,3,'Z')@_hrest.to_3x3()).to_4x4(); bpy.context.view_layer.update()
        _hb.keyframe_insert("rotation_quaternion",frame=f)
        if INPLACE: _hb.keyframe_insert("location",frame=f)
        for c in ORDER:
            d=dirs.get(c)
            # ARM STRAIGHTEN: the T-pose->arms-down retarget over-bends the elbow
            # into a stubby 'T-rex' pose. Bias the forearm/hand toward the UPPER
            # arm direction so the arm swings as a natural near-straight line.
            # THE ELBOW BENDS (2026-09-25): at 0.7 toward the upper arm the
            # walk's elbows measured 4 to 18 degrees, a straight arm; a walking
            # human's elbow holds 20 to 40. The bias stays, at a third, so the
            # source's flexion survives and the T-rex fold it was made for does not.
            if c in ("lowarm_L",) and dirs.get("uparm_L") is not None and d is not None:
                d=(dirs["uparm_L"]*ELBOW+d*(1-ELBOW)).normalized(); _lowdir["L"]=d
            elif c in ("lowarm_R",) and dirs.get("uparm_R") is not None and d is not None:
                d=(dirs["uparm_R"]*ELBOW+d*(1-ELBOW)).normalized(); _lowdir["R"]=d
            # A STAND, NOT A STANCE (2026-09-27): the idle clip's actor stood
            # knees bent and feet wide, a ready stance; a person waiting stands
            # nearly straight with the feet under the hips. For the idle the
            # thigh and shin are drawn most of the way toward vertical and the
            # thigh's outboard spread is capped at six degrees.
            if STAND>0 and c in ("upleg_L","upleg_R","lowleg_L","lowleg_R") and d is not None:
                d=(d*(1.0-STAND)+Vector((0,0,-1))*STAND).normalized()
            # and the trunk: the same clip stooped thirty degrees forward; a person waiting stands up
            if STAND>0 and c in ("spine","chest","neck","head") and d is not None:
                d=(d*(1.0-STAND)+Vector((0,0,1))*STAND).normalized()
                if c.startswith("upleg") and _latv is not None:
                    _outb=(1.0 if c.endswith("_L") else -1.0)*LSGN_W; _lat=d.dot(_latv)
                    if _lat*_outb>0.10:
                        _rest=d-_latv*_lat; d=(_rest.normalized()*math.sqrt(1-0.01)+_latv*(0.10*_outb)).normalized()
            # the trunk leans into a run: spine, chest, neck and head tilt forward together
            if LEAN and c in ("spine","chest","neck","head") and d is not None and _latv is not None:
                d=(Matrix.Rotation(LEAN,3,_latv)@d).normalized()
            # THE HAND CONTINUES THE FOREARM (2026-09-26). Aimed at the mocap
            # hand marker the wrist bent 63 to 70 degrees and the hands cocked
            # outward and up; a relaxed walking wrist holds within about
            # fifteen degrees of the forearm. The hand keeps a sixth of its
            # own direction for life and takes the rest from the forearm.
            elif c in ("hand_L","hand_R") and d is not None and _lowdir.get(c[-1]) is not None:
                d=(_lowdir[c[-1]]*0.85+d*0.15).normalized()
            if d is None: continue
            # THE SWING READS (2026-09-26): this clip sweeps the upper arm 13 to
            # 19 degrees fore and aft; a walk at this pace sweeps about 25
            # (LOCOMOTION.md). The upper arm's sagittal angle is scaled 1.4,
            # capped at 32 degrees, the lateral part left alone, so the swing
            # against the opposite leg can be seen and not only measured.
            if c in ("uparm_L","uparm_R") and _fwdv is not None:
                _lat=d.dot(_latv); _fw=d.dot(_fwdv); _up=d.z
                _th=math.atan2(_fw,-_up)*1.4; _th=max(-0.56,min(0.56,_th))
                # ARMS AGAINST THE TORSO (2026-09-27, LOCOMOTION.md): a standing
                # or walking arm abducts ten degrees at most; the idle clip's
                # actor held his twenty-five to thirty-four out. The lateral
                # part is capped at sin(10 deg) on the outboard side (the
                # inboard side is free, an arm may cross); the attack keeps its own.
                _outb=(1.0 if c.endswith("_L") else -1.0)*LSGN_W
                if ABDUCT>0 and _lat*_outb>ABDUCT: _lat=ABDUCT*_outb
                _r=math.sqrt(max(0.0,1.0-_lat*_lat))
                d=(_latv*_lat+_fwdv*(_r*math.sin(_th))+Vector((0,0,-_r*math.cos(_th)))).normalized()
            d=cone(c,d)
            # RELAXED SHOULDERS (2026-09-26): the mocap clavicles tilt 9 to 15
            # degrees upward (a suit's shrug); a relaxed shoulder line is level
            # or drooping, so the clavicle is never aimed above the horizontal
            if c in ("clav_L","clav_R") and d.z>-0.05:
                d=Vector((d.x,d.y,-0.05)).normalized()
            aim(c,d)
            if c in ("lowarm_L","lowarm_R"):
                _tw=palm_twist(c, d, c[-1]); _twist_arm[c[-1]]=_tw
                # the forearm bends only; the twist bone beside it turns, the skin's share
                # ramping from the elbow to the wrist; the upper arm takes a quarter
                _twb=rig.pose.bones.get("lowarm_tw_"+c[-1])
                if _twb is not None:
                    _twb.matrix=rig.pose.bones[c].matrix.copy(); bpy.context.view_layer.update()
                    roll("lowarm_tw_"+c[-1], _tw, d)
                    _twb.keyframe_insert("rotation_quaternion",frame=f)
                else:
                    roll(c,_tw,d)
                _ua=rig.pose.bones["uparm_"+c[-1]]; _uad=(_ua.matrix.to_3x3()@Vector((0,1,0)))
                roll("uparm_"+c[-1], 0.25*_tw, _uad)
            elif c in ("hand_L","hand_R") and _twist_arm.get(c[-1]):
                roll(c,_twist_arm[c[-1]],d)
            if c=="chest" and abs(_ty)>1e-4:      # the thorax counter-rotation, a twist about the chest's own axis
                _cb=rig.pose.bones["chest"]; _ch=_cb.matrix.translation.copy()
                _cb.matrix=Matrix.Translation(_ch)@(Matrix.Rotation(_ty,3,d)@_cb.matrix.to_3x3()).to_4x4(); bpy.context.view_layer.update()
            rig.pose.bones[c].keyframe_insert("rotation_quaternion",frame=f)
        path.append((base.x+dx, base.y+dy, baseo.z))
    # DE-CHOPPER: gaussian-smooth the baked bone curves to kill the small
    # frame-to-frame twist jitter the per-bone aim introduces, so the motion
    # reads smooth/continuous instead of choppy. (Keyframes are continuous
    # quaternions from pb.matrix, so component-wise smoothing is safe.)
    act=rig.animation_data.action if rig.animation_data else None
    if act:
        fcs=[]
        if hasattr(act,"fcurves") and len(getattr(act,"fcurves",[])):
            fcs=list(act.fcurves)
        else:   # Blender 4.4+ slotted actions
            for lay in getattr(act,"layers",[]):
                for st in lay.strips:
                    for cb in getattr(st,"channelbags",[]):
                        fcs+=list(cb.fcurves)
        # group quaternion components per bone so we can fix SIGN CONTINUITY (q and
        # -q are the same rotation; smoothing components across a sign flip would
        # corrupt the pose — this is what threw the arms up). Flip negatives first.
        from collections import defaultdict as _dd
        qgrp=_dd(dict); flat=[]
        for fc in fcs:
            if fc.data_path.endswith("rotation_quaternion"):
                qgrp[fc.data_path][fc.array_index]=fc
            else:
                flat.append(fc)
        for dp,comp in qgrp.items():
            if len(comp)==4:
                f=[comp[0],comp[1],comp[2],comp[3]]; n=len(f[0].keyframe_points)
                for i in range(1,n):
                    dot=sum(f[k].keyframe_points[i].co[1]*f[k].keyframe_points[i-1].co[1] for k in range(4))
                    if dot<0:
                        for k in range(4): f[k].keyframe_points[i].co[1]=-f[k].keyframe_points[i].co[1]
            flat.extend(comp.values())
        ker=(0.06,0.24,0.40,0.24,0.06)
        for fc in flat:
            kp=fc.keyframe_points; n=len(kp)
            if n<5: continue
            v=[p.co[1] for p in kp]
            for i in range(2,n-2):
                kp[i].co[1]=ker[0]*v[i-2]+ker[1]*v[i-1]+ker[2]*v[i]+ker[3]*v[i+1]+ker[4]*v[i+2]
            fc.update()
        # REST EASE-IN: frame 1 starts at the mesh's natural REST pose (identity
        # rotation = the clean A-pose the rig was built in) and eases into the
        # mocap over EASE frames via smoothstep. Kills the frame-1 "pop" into a
        # mid-stride/broken-arm pose. Quaternions only (root translation already
        # starts at base, so the body just accelerates forward as the pose eases).
        from mathutils import Quaternion as _Q
        EASE=0 if INPLACE else min(8, max(2, TOTAL//6))   # looping game clips: no ease
        def _ss(x): return x*x*(3-2*x)
        _qg={}
        for fc in flat:
            if fc.data_path.endswith("rotation_quaternion"):
                _qg.setdefault(fc.data_path,{})[fc.array_index]=fc
        for dp,comp in _qg.items():
            if len(comp)!=4: continue
            f0,f1,f2,f3=comp[0],comp[1],comp[2],comp[3]; n=len(f0.keyframe_points)
            for i in range(min(EASE,n)):
                w=_ss(i/max(EASE-1,1))
                q=_Q((f0.keyframe_points[i].co[1],f1.keyframe_points[i].co[1],
                      f2.keyframe_points[i].co[1],f3.keyframe_points[i].co[1]))
                q.normalize()
                qb=_Q().slerp(q,w)
                f0.keyframe_points[i].co[1]=qb.w; f1.keyframe_points[i].co[1]=qb.x
                f2.keyframe_points[i].co[1]=qb.y; f3.keyframe_points[i].co[1]=qb.z
            for fc in comp.values(): fc.update()
    # FOOT GROUND-PLANT (#119, 2026-07-07): evaluate the baked clip and key the
    # ROOT Z so feet neither sink below the ground nor hover. Penetration is
    # always fully corrected; float is pulled down gently (capped at 3.5% of
    # height) so run flight-phases survive. Root-only correction — bone curves
    # stay untouched, so this can NEVER bend a pose (no new limb bugs by
    # construction; the three historical retarget bugs live in bone space).
    try:
        zmins=[]
        for i in range(TOTAL):
            bpy.context.scene.frame_set(1+i)
            m=None
            for fb in ("foot_L","foot_R"):
                pbf=rig.pose.bones.get(fb)
                if pbf is None: continue
                wz=(rig.matrix_world@pbf.tail).z
                m=wz if m is None else min(m,wz)
            zmins.append(0.0 if m is None else m)
        tolf=0.02*H; capf=0.035*H; fixed=0
        for i in range(TOTAL):
            m=zmins[i]; dzf=0.0
            if m<0.0: dzf=-m
            elif m>tolf: dzf=-min(m-tolf,capf)
            if abs(dzf)>1e-5:
                bpy.context.scene.frame_set(1+i)
                rig.location.z=rig.matrix_world.translation.z+dzf
                rig.keyframe_insert("location",index=2,frame=1+i)
                o.location.z=o.matrix_world.translation.z+dzf
                o.keyframe_insert("location",index=2,frame=1+i)
                fixed+=1
        bpy.context.scene.frame_set(1)
    except Exception:
        pass   # grounding is polish — a failure must never kill the bake
    bpy.data.objects.remove(src, do_unlink=True)
    # ── side-tracking camera following the walk
    cam=sc.camera
    if TRACK and cam is not None and len(path)>1:
        zs=[(o.matrix_world@Vector(c)).z for c in o.bound_box]
        midz=base.z+0.5*(max(zs)-min(zs)); span=max(1.2,(max(zs)-min(zs)))
        p0=Vector(path[0]); p1=Vector(path[-1]); fwd=(p1-p0)
        fwd=fwd.normalized() if fwd.length>1e-3 else Vector((0,1,0))
        side=Vector((-fwd.y,fwd.x,0))
        for i in range(TOTAL):
            f=1+i; hp=Vector(path[i])
            cam.location=hp+side*span*2.4*WIDE+Vector((0,0,midz+span*0.35))
            look=Vector((hp.x,hp.y,midz))-cam.location
            cam.rotation_euler=look.to_track_quat('-Z','Y').to_euler()
            cam.keyframe_insert("location",frame=f); cam.keyframe_insert("rotation_euler",frame=f)
    __result__=json.dumps({"ok":True,"total":TOTAL,"scale":round(float(scale),3),"clip_frames":bvh_len})
'''


def _run(runner, label, code, verbose):
    res = runner.run(label, "execute_python", {"code": code}, critical=False)
    raw = res.get("result") if isinstance(res, dict) else None
    try:
        info = json.loads(raw) if isinstance(raw, str) else (raw if isinstance(raw, dict) else None)
    except Exception:
        info = None
    return info


def build_mocap_motion(runner, hero_name, action, total_frames, fps=24,
                       track_camera=True, wide=1.0, seed=0, verbose=False):
    """Auto-rig the biped hero + retarget a CMU clip for `action`. Returns True
    on success. Falls back (returns False) on any problem so the composer can
    use the procedural gait."""
    if os.environ.get("FS_MOCAP", "1") == "0":
        return False
    action = action if action in MOCAP_ACTIONS else "walk"
    clip = pick_clip(action, seed)
    bvh = MOCAP_DIR / clip
    if not bvh.exists():
        if verbose:
            print(f"[composer] mocap: clip missing ({bvh.name}) — falling back")
        return False
    try:
        a = _run(runner, "mocap_autorig", _AUTORIG_CODE.replace("__HERO__", hero_name), verbose)
        if not (a and a.get("ok")):
            if verbose:
                print(f"[composer] mocap: autorig failed ({a}) — falling back")
            return False
        code = (_RETARGET_CODE
                .replace("__HERO__", hero_name)
                .replace("__BVH__", str(bvh).replace("\\", "/"))
                .replace("__TOTAL__", str(int(total_frames)))
                .replace("__FPS__", str(int(fps)))
                .replace("__TRACK__", "True" if track_camera else "False")
                .replace("__WIDE__", f"{float(wide):.2f}")
                .replace("__INPLACE__", "False"))   # video path: always False
        _lo, _hi = action_window(action)
        code = code.replace("__LOF__", f"{_lo:.4f}").replace("__HIF__", f"{_hi:.4f}")
        r = _run(runner, "mocap_retarget", code, verbose)
        if r and r.get("ok"):
            if verbose:
                print(f"[composer] mocap: '{action}' via {clip} "
                      f"({a.get('bones')} bones, {total_frames}f, scale {r.get('scale')})")
            return True
        if verbose:
            print(f"[composer] mocap: retarget failed ({r}) — falling back")
        return False
    except Exception as e:
        if verbose:
            print(f"[composer] mocap: error ({type(e).__name__}: {e}) — falling back")
        return False
