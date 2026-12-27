// THE GAIT ENGINE (2026-10-02)
// ---------------------------------------------------------------------------
// A layer between the mocap clips and the screen that moves a biped the way a
// motion analyst says people move (LOCOMOTION.md), on any rig that names its
// bones hips / spine / chest / head / uparm_* / lowarm_* / hand_* / upleg_* /
// lowleg_* / foot_*. What it fixes, measured on the knight before it existed:
//
//   ONE WHOLE CYCLE. The bake samples a fixed number of mocap frames, which
//   was 1.7 gait cycles for the walk and the run; the loop wrapped mid-stride
//   and once every loop the leg jumped from behind the body to in front of it.
//   The true period is found by autocorrelating the thighs' swing, and only
//   one whole cycle is ever played.
//
//   ONE PHASE. Walk and run were blended with each clip on its own clock, so
//   a blend mixed one clip's left step with the other's right. Both clips are
//   now driven from one gait phase, aligned on the left foot's contact.
//
//   CADENCE AND STRIDE. Speed was matched by play rate alone: a 1.2 m/s walk
//   cranked to 2.5 m/s and a 2.1 m/s jog to 6 m/s, legs cycling at three
//   hundred steps a minute. Speed is now split, as stride warping does in
//   UE5: play rate takes the square root of the ratio inside human cadence
//   limits, stride length takes the rest, and a two-bone leg IK stretches
//   each foot's reach along the direction of travel so a planted foot holds.
//
//   THE BODY IS THE MOCAP'S (2026-10-03). Arm swing, trunk lean and head
//   carriage come from the clip itself now that the retarget transfers
//   rotations (retarget_rot.py); this layer only adds what a looping clip
//   cannot know, a lean into a change of speed and a bank into a turn.
import * as THREE from 'three';

const _v1 = new THREE.Vector3(), _v2 = new THREE.Vector3(), _v3 = new THREE.Vector3(), _v3w = new THREE.Vector3();
const _q1 = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _q3 = new THREE.Quaternion();
const UP = new THREE.Vector3(0, 1, 0);

// Turn a bone by a WORLD-space rotation, keeping its parent where it is.
function rotateWorld(bone, qWorld) {
  bone.getWorldQuaternion(_q2);
  _q2.premultiply(qWorld);
  if (bone.parent) { bone.parent.getWorldQuaternion(_q3); _q3.invert(); _q2.premultiply(_q3); }
  bone.quaternion.copy(_q2);
  bone.updateMatrixWorld(true);
}
// Aim the segment from bone to its child joint at a world direction.
const _aimW = new THREE.Vector3(), _aimA = new THREE.Vector3(), _aimB = new THREE.Vector3();
function aimSegment(bone, child, dirWorld, k = 1) {
  const want = _aimW.copy(dirWorld).normalize();     // copied first: callers pass scratch vectors
  bone.getWorldPosition(_aimA); child.getWorldPosition(_aimB);
  const cur = _aimB.sub(_aimA).normalize();
  _q1.setFromUnitVectors(cur, want);
  if (k < 1) _q1.slerp(new THREE.Quaternion(), 1 - k);
  rotateWorld(bone, _q1);
}
const wp = (b, out) => b.getWorldPosition(out || new THREE.Vector3());


// ── WHERE A FOOT ACTUALLY IS (2026-10-08) ─────────────────────────────────
// The legs were placed by their joints: a biped's IK held the ankle where the
// clip put it and a quadruped's body stood on its origin. A generated body's
// sole is wherever its mesh says, so the hero walked a few centimetres above
// the ground and a dog's hind feet sank into it (measured: tools/shotgate
// groundprobe). A planter finds each foot's sole once, the lowest vertex
// bound to that foot's bone, kept in the bone's own space, and reports where
// those soles are now. names: the bones, e.g. foot_l/foot_r or shin_FL...
export function makePlanter(root, names) {
  // (2026-10-08, third pass) contact points are real vertices of the body's
  // bottom, skinned the way the renderer skins them: a generated rig can bind
  // an elephant's foot to its thigh, and a point carried by one bone alone, or
  // chosen by the bone it is bound to, missed the ground by a quarter metre
  const meshes = [];
  root.traverse(o => { if (o.isSkinnedMesh && o.skeleton && o.geometry && o.geometry.attributes.position) meshes.push(o); });
  if (!meshes.length) return null;
  const m = meshes.reduce((a, b) => (b.geometry.attributes.position.count > a.geometry.attributes.position.count ? b : a));
  const sk = m.skeleton, pa = m.geometry.attributes.position;
  // each leg's bone, where it stood at bind (in the mesh's bind space)
  const inv = new THREE.Matrix4().copy(m.bindMatrix).invert();
  const legs = [];
  for (const nm of names) {
    const bi = sk.bones.findIndex(b => b.name.toLowerCase() === nm.toLowerCase());
    if (bi < 0) continue;
    const at = new THREE.Vector3().setFromMatrixPosition(new THREE.Matrix4().copy(sk.boneInverses[bi]).invert()).applyMatrix4(inv);
    legs.push({ name: nm, at, idx: [] });
  }
  if (legs.length < 2) return null;
  let y0 = Infinity, y1 = -Infinity;
  for (let i = 0; i < pa.count; i++) { const y = pa.getY(i); if (y < y0) y0 = y; if (y > y1) y1 = y; }
  // how far apart the legs stand: a vertex further than half that from every leg is not a foot
  let spread = Infinity;
  for (let a = 0; a < legs.length; a++) for (let b = a + 1; b < legs.length; b++)
    spread = Math.min(spread, Math.hypot(legs[a].at.x - legs[b].at.x, legs[a].at.z - legs[b].at.z));
  const reach = Math.max(0.05, spread * 0.6);
  const band = [];
  for (let i = 0; i < pa.count; i++) if (pa.getY(i) < y0 + (y1 - y0) * 0.18) band.push(i);
  band.sort((a, b) => pa.getY(a) - pa.getY(b));
  for (const i of band) {
    let best = null, bd = reach;
    for (const L of legs) { const d = Math.hypot(pa.getX(i) - L.at.x, pa.getZ(i) - L.at.z); if (d < bd) { bd = d; best = L; } }
    if (best && best.idx.length < 60) best.idx.push(i);
  }
  for (const L of legs) {                        // twenty of them, spread from the lowest up the band
    const n = L.idx.length, keep = [];
    for (let k = 0; k < Math.min(20, n); k++) keep.push(L.idx[Math.floor(k * n / Math.min(20, n))]);
    L.idx = keep;
  }
  const live = legs.filter(L => L.idx.length);
  if (live.length < 2) return null;
  const outs = live.map(() => new THREE.Vector3()), tmp = new THREE.Vector3();
  return {
    legs: live.map(l => l.name),
    soles() {
      for (let k = 0; k < live.length; k++) {
        let best = Infinity;
        for (const i of live[k].idx) {
          (m.getVertexPosition ? m.getVertexPosition(i, tmp) : m.boneTransform(i, tmp));
          tmp.applyMatrix4(m.matrixWorld);
          if (tmp.y < best) { best = tmp.y; outs[k].copy(tmp); }
        }
      }
      return outs;
    },
  };
}

export function createGait({ root, actions, mixer, rates }) {
  let sk = null;
  root.traverse(o => { if (!sk && o.isSkinnedMesh && o.skeleton) sk = o.skeleton; });
  if (!sk) return null;
  const B = {};
  for (const b of sk.bones) B[b.name.toLowerCase()] = b;
  const need = ['hips', 'spine', 'upleg_l', 'lowleg_l', 'foot_l', 'upleg_r', 'lowleg_r', 'foot_r'];
  if (!need.every(n => B[n])) return null;
  const hasArms = ['uparm_l', 'lowarm_l', 'hand_l', 'uparm_r', 'lowarm_r', 'hand_r'].every(n => B[n]);
  const planter = makePlanter(root, ['foot_l', 'foot_r']);

  // ── the clip's own cycle ────────────────────────────────────────────────
  // With the body still, sample a clip; the left thigh's fore-aft swing (in
  // the hips' frame) is the signal. Its autocorrelation peak past the first
  // half-cycle is the period; the left ankle's lowest point in the first
  // period is foot contact.
  const solo = (act) => {
    const muted = [];
    for (const k of Object.keys(actions)) {
      const a2 = actions[k];
      if (!a2 || a2 === act || typeof a2.getEffectiveWeight !== 'function') continue;
      muted.push([a2, a2.getEffectiveWeight(), a2.enabled]); a2.setEffectiveWeight(0);
    }
    return () => { for (const [a2, w, en] of muted) { a2.setEffectiveWeight(w); a2.enabled = en; } };
  };
  function analyse(act) {
    const clip = act.getClip(), dur = clip.duration;
    const back = solo(act);
    const wasT = act.time, wasS = act.timeScale, wasW = act.getEffectiveWeight();
    act.play(); act.setEffectiveWeight(1); act.timeScale = 1;
    const N = 96, sig = [], ank = [], rel = [];
    const hipQ = new THREE.Quaternion();
    for (let i = 0; i < N; i++) {
      act.time = (i / N) * dur; mixer.update(0); root.updateMatrixWorld(true);
      B.hips.getWorldQuaternion(hipQ); hipQ.invert();
      const th = wp(B.lowleg_l).sub(wp(B.upleg_l)).applyQuaternion(hipQ);
      const tr = wp(B.lowleg_r).sub(wp(B.upleg_r)).applyQuaternion(hipQ);
      sig.push([th.x, th.z, tr.x, tr.z]);
      ank.push(wp(B.foot_l).y - wp(B.hips).y);
      // the left ankle relative to the hips, in the model's own frame
      rel.push(root.worldToLocal(wp(B.foot_l)).sub(root.worldToLocal(wp(B.hips))));
    }
    // THE LEGS SAY WHERE FORWARD IS: a planted foot moves backward under the
    // body, so the clip's forward, in the model's frame, is against the mean
    // motion of the ankle while it is low
    const yLo = Math.min(...ank), yHi = Math.max(...ank);
    const fwd = new THREE.Vector3();
    for (let i = 1; i < N; i++) {
      if (ank[i] > yLo + (yHi - yLo) * 0.2 || ank[i - 1] > yLo + (yHi - yLo) * 0.2) continue;
      fwd.add(rel[i - 1].clone().sub(rel[i]));
    }
    fwd.y = 0; if (fwd.lengthSq() > 1e-10) fwd.normalize();
    act.time = wasT; act.timeScale = wasS; act.setEffectiveWeight(wasW); back();
    // the swing axis: whichever horizontal axis the thighs move along most
    const varOf = (c) => { const m = sig.reduce((s, r) => s + r[c], 0) / N; return sig.reduce((s, r) => s + (r[c] - m) ** 2, 0); };
    const ax = varOf(0) > varOf(1) ? 0 : 1;
    const x = sig.map(r => r[ax] - r[ax + 2]);           // left minus right: one clean wave per cycle
    const m = x.reduce((s, v) => s + v, 0) / N;
    const xs = x.map(v => v - m);
    let bestLag = N, best = -Infinity;
    for (let lag = Math.floor(N * 0.3); lag < N - 2; lag++) {
      let c = 0;
      for (let i = 0; i + lag < N; i++) c += xs[i] * xs[i + lag];
      c /= (N - lag);
      if (c > best) { best = c; bestLag = lag; }
    }
    // a clip that is already one whole cycle autocorrelates best at N itself
    let c0 = 0; for (let i = 0; i < N; i++) c0 += xs[i] * xs[(i + N - 1) % N]; c0 /= N;
    const whole = best < c0 * 0.6;
    const period = whole ? dur : (bestLag / N) * dur;
    const pN = Math.max(4, Math.round(period / dur * N));
    let lo = 0;
    for (let i = 1; i < Math.min(pN, N); i++) if (ank[i] < ank[lo]) lo = i;
    return { dur, period, contact: (lo / N) * dur, whole, fwd };
  }
  const C = {};
  for (const k of ['walk', 'run']) {
    const a = actions['__' + k];
    if (!a) continue;
    try { C[k] = analyse(a); C[k].v = rates.get(a) || 0; } catch (e) { /* the clip keeps its own clock */ }
  }
  if (!C.walk && !C.run) return null;
  // A HAND THAT HOLDS SOMETHING SWINGS LESS: a weapon or a torch on a hand
  // is carried, close and steady, not pumped overhead. Weapons are attached
  // after the engine starts and change with the loadout, so the hands are
  // looked at again every half second for a visible held mesh.
  const armed = { l: false, r: false }, armedLong = { l: false, r: false }, heldMesh = { l: null, r: null };
  const _hb = new THREE.Box3(), _hs = new THREE.Vector3();
  let _armedT = 0;
  function checkArmed(dt) {
    _armedT -= dt;
    if (_armedT > 0) return;
    _armedT = 0.5;
    for (const s of ['l', 'r']) {
      const h = B['hand_' + s];
      let held = false;
      let long = false;
      if (h) h.traverse(o => { if (o !== h && o.isMesh && !o.isSkinnedMesh) { let v = true, q = o; while (q && q !== h) { if (!q.visible) { v = false; break; } q = q.parent; }
        // ITS OWN LENGTH, NOT ITS SHADOW ON THE AXES (2026-10-12): the world
        // box of a 0.8 m blade held on the diagonal is 0.46 m on its longest
        // side, so the knight's sword was "long" one half-second and a pistol
        // the next, and the arm flipped between the low carry and the pistol
        // carry as it swung (the "inverted arms and hands"). The blade is
        // measured in its own frame, at its world scale.
        if (v) { held = true; const g = o.geometry; if (g) { if (!g.boundingBox) g.computeBoundingBox(); g.boundingBox.getSize(_hs).multiply(o.getWorldScale(_v3w)); }
          if (Math.max(Math.abs(_hs.x), Math.abs(_hs.y), Math.abs(_hs.z)) > 0.55) { long = true; heldMesh[s] = o; } } } });
      armed[s] = held; armedLong[s] = long; if (!long) heldMesh[s] = null;
    }
  }
  mixer.update(0);

  // leg lengths for the IK
  root.updateMatrixWorld(true);
  const legLen = {};
  for (const s of ['l', 'r']) {
    legLen[s] = [wp(B['upleg_' + s]).distanceTo(wp(B['lowleg_' + s])), wp(B['lowleg_' + s]).distanceTo(wp(B['foot_' + s]))];
  }

  let phase = 0;            // 0..1 of one gait cycle; 0 = left foot contact
  const st = { rate: 1, warp: 1, lean: 0, swing: 0, runK: 0, cadence: 0 };

  // ── the clock ───────────────────────────────────────────────────────────
  // called in place of per-clip timeScale: w = { walk, run } blend weights
  function drive(dt, speed, w) {
    const mv = (w.walk || 0) + (w.run || 0);
    if (mv < 1e-3) return;
    const rk = (w.run || 0) / mv;
    st.runK = rk;
    const per = (C.walk ? C.walk.period : C.run.period) * (1 - rk) + (C.run ? C.run.period : C.walk.period) * rk;
    const vn = Math.max(0.3, ((C.walk && C.walk.v) || 1.2) * (1 - rk) + ((C.run && C.run.v) || 2.2) * rk);
    // cadence: the square root of the speed ratio, inside a human's range
    // (a walk 0.75-1.35 of its clip, a run up to 1.45), stride takes the rest
    const ratio = speed / vn;
    // STRIDE WARP STAYS SMALL (2026-10-03): past about 0.8-1.4 of the clip's
    // own stride a warped leg reads as a different, wrong gait (the research
    // ranges UE5 ships use); cadence carries more of the change instead, and
    // past both the planted foot's lock holds it while the body travels on
    const rate = THREE.MathUtils.clamp(Math.sqrt(Math.max(ratio, 0.01)), 0.72, 1.35 + 0.15 * rk);
    st.rate = rate;
    st.warp = THREE.MathUtils.clamp(ratio / rate, 0.8, 1.4);
    st.cadence = 2 * 60 * rate / per;              // steps a minute, for the facts
    phase = (phase + dt * rate / per) % 1;
    for (const k of ['walk', 'run']) {
      const a = actions['__' + k], c = C[k];
      if (!a || !c) continue;
      a.timeScale = 0;
      a.time = (c.contact + phase * c.period) % c.period;
    }
  }

  // ── the biomechanics, after the mixer has posed the clip ────────────────
  const _fw = new THREE.Vector3(), _lat = new THREE.Vector3();
  const _H = new THREE.Vector3(), _K = new THREE.Vector3(), _A = new THREE.Vector3(), _T = new THREE.Vector3();
  const _p = new THREE.Vector3(), _u = new THREE.Vector3(), _Kn = new THREE.Vector3(), _kf = new THREE.Vector3(), _fq = new THREE.Quaternion();
  function legIK(s, target) {
    const up = B['upleg_' + s], lo = B['lowleg_' + s], ft = B['foot_' + s];
    ft.getWorldQuaternion(_fq);                          // the foot keeps its own angle
    wp(up, _H); wp(lo, _K); wp(ft, _A);
    const [L1, L2] = legLen[s];
    const d = _T.copy(target).sub(_H);
    const D = THREE.MathUtils.clamp(d.length(), Math.abs(L1 - L2) + 1e-3, (L1 + L2) * 0.995);
    _u.copy(d).normalize();
    // the knee bends in the plane it already bends in
    _p.copy(_K).sub(_H); _p.addScaledVector(_u, -_p.dot(_u));
    if (_p.lengthSq() < 1e-8) _p.copy(_fw); _p.normalize();
    // A KNEE BENDS FORWARD (2026-12-28). The plane was taken from the clip's own knee, measured off the line from hip
    // to where the foot is being put. A foot held somewhere the clip never had it (pinned to the ground while the body
    // is stopped by a wall, or reached far along a stride) swings that line past the clip's knee, and the knee came out
    // on the wrong side of it: a leg bent backwards like a bird's. The knee is now kept on the pelvis's own front side
    // of the line, by a margin, and comes there smoothly.
    if (!((typeof window !== 'undefined' && window.__gaitOff) || {}).knee) {
      const ol = B['upleg_' + (s === 'l' ? 'r' : 'l')];
      if (ol) { wp(ol, _kf); _kf.sub(_H); if (s === 'l') _kf.negate();        // the body's left, from hip to hip
        _kf.setY(0); if (_kf.lengthSq() > 1e-8) { _kf.normalize().cross(UP);   // left x up: the pelvis's front
          _kf.addScaledVector(_u, -_kf.dot(_u));
          if (_kf.lengthSq() > 1e-6) { _kf.normalize(); const m = _p.dot(_kf); if (m < 0.35) { _p.addScaledVector(_kf, 0.35 - m); _p.addScaledVector(_u, -_p.dot(_u)).normalize(); } } } }
    }
    const ca = THREE.MathUtils.clamp((L1 * L1 + D * D - L2 * L2) / (2 * L1 * D), -1, 1);
    _Kn.copy(_H).addScaledVector(_u, L1 * ca).addScaledVector(_p, L1 * Math.sqrt(1 - ca * ca));
    aimSegment(up, lo, _v1.copy(_Kn).sub(_H));
    wp(lo, _K);
    aimSegment(lo, ft, _v2.copy(_H).addScaledVector(_u, D).sub(_K));
    // restore the foot's world angle
    if (ft.parent) { ft.parent.getWorldQuaternion(_q3); _q3.invert(); ft.quaternion.copy(_q3.multiply(_fq)); ft.updateMatrixWorld(true); }
  }

  function post(dt, o) {
    // o: { speed, forward (world unit), moving 0..1, grounded, accel }
    const OFF = (typeof window !== 'undefined' && window.__gaitOff) || {};
    checkArmed(dt);
    const mvK = THREE.MathUtils.clamp(o.moving, 0, 1);
    _fw.copy(o.forward).setY(0).normalize();
    _lat.crossVectors(UP, _fw).normalize();             // anatomical left
    root.updateMatrixWorld(true);

    // THE MOCAP CARRIES THE BODY (2026-10-03). This used to correct the
    // trunk toward a target lean, level the head and drive the arms from the
    // legs, because the old aim retarget lost the source's own posture and
    // swing. The rotation-transfer retarget keeps them, so the overrides only
    // fought real motion ('too much lean', 'too robotic'). What is added now is
    // what a looping clip cannot know: the body leaning into a change of speed
    // and banking into a turn, each k*atan(a/g) with k 0.4 and a few degrees
    // at most, as the motion-matching references do it.
    const rk = st.runK;
    const g = 9.81;
    const aFwd = THREE.MathUtils.clamp(o.accel || 0, -12, 12);
    if (st.prevFw) {
      const turn = Math.atan2(st.prevFw.clone().cross(_fw).y, st.prevFw.dot(_fw));
      const yawRate = turn / Math.max(dt, 1e-3);
      st.aLat = THREE.MathUtils.damp(st.aLat || 0, THREE.MathUtils.clamp((o.speed || 0) * yawRate, -15, 15), 8, dt);
    } else st.aLat = 0;
    st.prevFw = (st.prevFw || new THREE.Vector3()).copy(_fw);
    const pitchT = THREE.MathUtils.clamp(0.4 * Math.atan(aFwd / g), -0.07, 0.1) * mvK;
    const rollT = THREE.MathUtils.clamp(0.4 * Math.atan(st.aLat / g), -0.1, 0.1) * mvK;
    st.lean = THREE.MathUtils.damp(st.lean, (typeof window !== 'undefined' && window.__gaitLean != null) ? window.__gaitLean : pitchT, 5, dt);
    st.bank = THREE.MathUtils.damp(st.bank || 0, rollT, 5, dt);
    if (!OFF.lean && !o.noLean && (Math.abs(st.lean) > 1e-4 || Math.abs(st.bank) > 1e-4)) {
      // pitch about the body's left axis, roll about its forward axis (into
      // the turn: a left turn tips the body left)
      _q1.setFromAxisAngle(_lat, st.lean);
      _q3.setFromAxisAngle(_fw, -st.bank);
      _q1.multiply(_q3);
      rotateWorld(B.spine, _q1);
    }
    const top = B.chest || B.neck || B.head;
    if (top) {
      const tr = wp(top).sub(wp(B.hips));
      const cur = Math.atan2(tr.dot(_fw), tr.y);
      st.trunkAvg = st.trunkAvg === undefined ? cur : THREE.MathUtils.damp(st.trunkAvg, cur, 2.5, dt);
    }

    // THE LEGS (2026-10-02, second pass): one IK target per foot, built from
    //   stride warping - the foot's reach along travel scaled by the warp;
    //   the ground     - each foot reaches the terrain under it, and the
    //                    pelvis lowers so the downhill foot can (slopes);
    //   foot locking   - a planted foot is pinned where it landed until the
    //                    gait lifts it; standing or turning on the spot, a
    //                    pinned foot that falls too far behind where the body
    //                    wants it releases and takes a small lifted step
    //                    (stops and turns no longer slide or twist the feet)
    if (!OFF.ik && o.grounded !== false) {
      const w = OFF.warp ? 1 : 1 + (st.warp - 1) * mvK;
      const g0 = o.groundY !== undefined ? o.groundY : 0;
      const ga = (typeof o.groundAt === 'function') ? o.groundAt : null;
      // the terrain is only trusted where the body stands on it (not a floor,
      // a platform or a deck above it)
      const onTerrain = ga && Math.abs(ga(wp(B.hips).x, wp(B.hips).z) - g0) < 0.2;
      const T = {}, off = {}, stance = {};
      for (const s of ['l', 'r']) {
        wp(B['upleg_' + s], _H); wp(B['foot_' + s], _A);
        const along = _v3.copy(_A).sub(_H).dot(_fw);
        const t = _A.clone().addScaledVector(_fw, along * (w - 1));
        // A WALK IS NOT A STRADDLE (2026-10-12): an armoured rig's hips sit
        // wide under its skirt, and the captured legs, copied by rotation,
        // set its feet 21-25 cm apart where a person walks on 10-16: the
        // knight waddled from foot to foot. While moving, a foot set wider than
        // about 9% of the leg from the body's line is drawn back toward it.
        {
          const hp = wp(B.hips, _v2), lat = _v1.copy(t).sub(hp).dot(_lat), half = 0.09 * (legLen[s][0] + legLen[s][1]);
          if (Math.abs(lat) > half && mvK > 0.01) t.addScaledVector(_lat, -Math.sign(lat) * (Math.abs(lat) - half) * 0.85 * mvK);
        }
        off[s] = onTerrain ? THREE.MathUtils.clamp(ga(t.x, t.z) - g0, -0.5, 0.5) : 0;
        t.y += off[s];
        T[s] = t;
        // stance: the foot near its lowest height over the ground this gait
        const fh = _A.y - g0;
        const fk = 'fmin_' + s;
        st[fk] = st[fk] === undefined ? fh : Math.min(fh, st[fk] + 0.05 * dt);
        stance[s] = fh < st[fk] + 0.04;
      }
      // THE SOLE, NOT THE ANKLE (2026-10-08): the clip's ankle height is the
      // actor's, not this body's, and the hero walked a few centimetres up in
      // the air. Over the last stride, the lower sole's closest approach to
      // the ground under it is how far the whole body is off; it comes down
      // (or up) by that, slowly enough never to bob with the step.
      const cNow = {};
      if (planter) {
        root.updateMatrixWorld(true);
        const ps = planter.soles();
        let mn = 1e9;
        for (let k = 0; k < ps.length; k++) {
          const gy = onTerrain ? ga(ps[k].x, ps[k].z) : g0;
          const c = ps[k].y - gy, key = 'smin' + k;
          cNow[k === 0 ? 'l' : 'r'] = c;
          st[key] = st[key] === undefined ? c : Math.min(c, st[key] + 0.6 * dt);   // this stride's low, not an old dip
          mn = Math.min(mn, st[key]);
        }
        if (mn < 1e8) st.sole = THREE.MathUtils.damp(st.sole || 0, THREE.MathUtils.clamp(-mn + 0.015, -0.2, 0.15), 3, dt);   // a sole rests on the ground, a hair above it
      }
      const soleK = OFF.sole ? 0 : (st.sole || 0);
      if (typeof window !== 'undefined') window.__gaitSt = st;
      for (const s of ['l', 'r']) {
        T[s].y += soleK;
        // and a foot on the ground puts its sole on it, exactly: what the body's
        // move leaves over (a heel strike's dip, a toe-off's lift) the leg takes up
        const ff = 'ff_' + s;
        const want = (stance[s] && cNow[s] !== undefined) ? THREE.MathUtils.clamp(0.012 - (cNow[s] + soleK), -0.06, 0.06) : 0;
        st[ff] = THREE.MathUtils.damp(st[ff] || 0, want, stance[s] ? 18 : 10, dt);
        T[s].y += st[ff];
      }
      // the pelvis lowers by the deeper foot's drop, smoothly
      const drop = THREE.MathUtils.clamp(Math.min(0, off.l, off.r), -0.4, 0) + soleK;
      st.pelvis = THREE.MathUtils.damp(st.pelvis || 0, drop, 10, dt);
      if (Math.abs(st.pelvis) > 1e-3 && B.hips.parent) {
        const hw = wp(B.hips); hw.y += st.pelvis;
        B.hips.parent.worldToLocal(hw);
        B.hips.position.copy(hw);
        B.hips.updateMatrixWorld(true);
      }
      // THE PELVIS RIDES THE LINE (2026-10-12): the knight's hips swung 5 cm
      // side to side on the same captured walk that moves the keeper's 0.7, a
      // rig whose pivot sits off its line under the armour, and with the chest
      // over it the walk read as a waddle. While moving, the swing about its
      // own running mean is taken down by 60%; the legs' IK below keeps the
      // feet where they were.
      if (mvK > 0.01 && B.hips.parent) {
        const hw = wp(B.hips), base = (o.pos && o.pos.isVector3) ? o.pos : null;
        const lat = base ? _v1.copy(hw).sub(base).dot(_lat) : null;
        if (lat !== null) {
          st.hipLat = st.hipLat === undefined ? lat : THREE.MathUtils.damp(st.hipLat, lat, 1.5, dt);
          const dev = lat - st.hipLat;
          hw.addScaledVector(_lat, -dev * 0.6 * mvK);
          B.hips.parent.worldToLocal(hw);
          B.hips.position.copy(hw);
          B.hips.updateMatrixWorld(true);
        }
      }
      const still = (o.speed || 0) < 0.35;
      for (const s of ['l', 'r']) {
        const L = st['lock_' + s] || (st['lock_' + s] = { pos: null, w: 0, rel: false });
        const t = T[s];
        // A WALK IS NOT PINNED (2026-12-28). A foot was pinned where it landed while the body walked on, to stop it
        // sliding. The captured stride never matches the body's pace exactly, so the pin caught each foot early and
        // held it late: the step in front shrank from 33 cm to 20, the leg behind was dragged out to 51, and both
        // knees stayed bent: a crouched shuffle. Moving, the legs are now the captured stride's own; a foot is pinned
        // only standing or turning on the spot, where it stops the feet twisting.
        const pin = still || OFF.walkpin;
        if (stance[s] && !L.pos && !L.rel && !OFF.lock && pin) { L.pos = t.clone(); L.w = 0; }
        if (L.pos) {
          const d = Math.hypot(t.x - L.pos.x, t.z - L.pos.z);
          if (!L.rel && (!stance[s] || !pin || d > (still ? 0.13 : 0.45))) L.rel = true;
          L.w = THREE.MathUtils.damp(L.w, L.rel ? 0 : 1, L.rel ? (still ? 9 : 16) : 28, dt);
          t.x = THREE.MathUtils.lerp(t.x, L.pos.x, L.w);
          t.z = THREE.MathUtils.lerp(t.z, L.pos.z, L.w);
          // a recovery step lifts the foot on its way to the new spot
          if (L.rel && still) t.y += Math.sin(Math.min(1, L.w) * Math.PI) * 0.07;
          if (L.rel && L.w < 0.03) { L.pos = null; L.rel = false; }
        } else if (L.rel) { L.rel = false; }
        legIK(s, t);
      }
    }

    // A HAND THAT HOLDS SOMETHING CARRIES IT (2026-10-03). Captured runs pump
    // the arms 60-70 degrees, and a pistol pumped like a fist reads wrong; a
    // shooter's upper-body layer holds the weapon arm in a carry instead:
    // upper arm near the body and a little forward, elbow bent about 80
    // degrees, forearm forward and in. A quarter of the captured motion is
    // kept so the arm still moves with the body.
    if (!OFF.carry && hasArms) {
      for (const s of ['l', 'r']) {
        const key = 'carry_' + s;
        st[key] = THREE.MathUtils.damp(st[key] || 0, armed[s] ? 1 : 0, 6, dt);
        const k = st[key];
        if (k < 0.01) continue;
        const out = _v1.copy(_lat).multiplyScalar(s === 'l' ? 1 : -1);          // outboard
        const up = B['uparm_' + s], lo = B['lowarm_' + s], hd = B['hand_' + s];
        const cur = wp(lo).sub(wp(up)).normalize();
        // A BLADE IS CARRIED LOW (2026-10-11): the pistol carry (elbow 80
        // degrees, forearm level) stood a gladiator's sword upright before
        // his face for the whole walk. A sword, an axe or a spear is carried
        // at the side: the arm hangs, the elbow eases a little, the weapon
        // slopes forward and down, and half the captured swing is kept.
        const lw = armedLong[s], keep = lw ? 0.5 : 0.25;
        const carry = lw ? _v2.copy(UP).multiplyScalar(-0.97).addScaledVector(_fw, 0.12).addScaledVector(out, 0.14).normalize()
                         : _v2.copy(UP).multiplyScalar(-0.93).addScaledVector(_fw, 0.3).addScaledVector(out, 0.12).normalize();
        aimSegment(up, lo, carry.multiplyScalar(1 - keep).addScaledVector(cur, keep).normalize(), k);
        const cf = wp(hd).sub(wp(lo)).normalize();
        const fore = lw ? _v2.copy(_fw).multiplyScalar(0.45).addScaledVector(UP, -0.88).addScaledVector(out, 0.05).normalize()
                        : _v2.copy(_fw).multiplyScalar(0.85).addScaledVector(UP, -0.35).addScaledVector(out, -0.25).normalize();
        aimSegment(lo, hd, fore.multiplyScalar(1 - keep).addScaledVector(cf, keep).normalize(), k);
        // and the wrist turns the blade itself forward and down: its long axis,
        // from the fist to the middle of the weapon, is aimed by the hand
        const hm = lw && heldMesh[s];
        if (hm) {
          hd.updateMatrixWorld(true);
          const hp = wp(hd), bc = _hb.setFromObject(hm).getCenter(_hs).sub(hp);
          if (bc.lengthSq() > 1e-4) {
            // the reach of the weapon from the fist (its middle is half way), and
            // the fist's height over the feet: the slope keeps the tip 18 cm up
            const reach = bc.length() * 2, handH = hp.y - root.getWorldPosition(_v3).y;
            const sinD = THREE.MathUtils.clamp((handH - 0.18) / Math.max(reach, 0.1), 0.2, 0.8), cosD = Math.sqrt(1 - sinD * sinD);
            bc.normalize();
            const tgt = _v2.copy(_fw).multiplyScalar(cosD).addScaledVector(UP, -sinD).addScaledVector(out, 0.1).normalize();
            const turn = new THREE.Quaternion().setFromUnitVectors(bc, tgt);
            turn.slerp(new THREE.Quaternion(), 1 - k);
            const hw = hd.getWorldQuaternion(new THREE.Quaternion()), pw = hd.parent.getWorldQuaternion(new THREE.Quaternion());
            hd.quaternion.copy(pw.invert().multiply(turn.multiply(hw)));
            hd.updateMatrixWorld(true);
          }
        }
      }
    }
  }

  const _clipFwdLocal = (C.walk && C.walk.fwd.lengthSq() > 0.5) ? C.walk.fwd : (C.run ? C.run.fwd : null);
  const _rq = new THREE.Quaternion();
  return {
    drive, post, cycles: C,
    /** where the clips walk, in world space, given the model's current turn */
    clipForward(out) {
      if (!_clipFwdLocal) return null;
      root.getWorldQuaternion(_rq);
      return out.copy(_clipFwdLocal).applyQuaternion(_rq).setY(0).normalize();
    },
    facts: () => ({ phase: +phase.toFixed(3), rate: +st.rate.toFixed(2), warp: +st.warp.toFixed(2), lean_deg: +THREE.MathUtils.radToDeg(st.lean).toFixed(1), bank_deg: +THREE.MathUtils.radToDeg(st.bank || 0).toFixed(1), pelvis: +(st.pelvis || 0).toFixed(3), sole: +(st.sole || 0).toFixed(3), planter: planter ? planter.legs.length : 0, smin: [st.smin0, st.smin1].map(x => x === undefined ? null : +x.toFixed(3)), solesY: planter ? planter.soles().map(v => +v.y.toFixed(3)) : null, locks: [!!(st.lock_l && st.lock_l.pos), !!(st.lock_r && st.lock_r.pos)], trunk_deg: st.trunkAvg === undefined ? null : +THREE.MathUtils.radToDeg(st.trunkAvg).toFixed(1),
                    cadence_spm: Math.round(st.cadence), armed, armedLong,
                    walk_period: C.walk ? +C.walk.period.toFixed(3) : null, run_period: C.run ? +C.run.period.toFixed(3) : null }),
  };
}
