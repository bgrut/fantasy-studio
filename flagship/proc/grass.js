// GRASS THAT GROWS LIKE THE FOREST (2026-10-02)
// ------------------------------------------------
// The meadow was 38,000 three-blade tufts scattered once over a 70 m square:
// sparse up close, gone past the square, and nothing like the forest standing
// in it. This is the forest's approach brought down to the ground: every
// blade is drawn on the GPU from one shared shape, in a field that travels
// with the camera, so there is always grass under you and to the edge of
// the near view, and none is spent behind you.
//
// How a blade finds its place: each instance owns a fixed spot in an L x L
// tile; the tile repeats across the world and the vertex shader picks the
// copy nearest the camera. A blade therefore stays put in the world while the
// camera walks (no swimming), and the field never ends. Two such fields run
// at once: a fine one close in (well over a hundred blades a square metre)
// and a coarse one to the far edge; each thins blade by blade with distance,
// so there is no ring where one hands over to the other.
//
// What the ground says goes: a height map lays every blade on the terrain,
// and a mask (density, dryness, height) keeps grass off paths, water,
// floors, rock and sand, and lets it grow in clumps and bare patches.
//
// Lighting is the forest's: both faces of a blade share one normal, bent
// toward the sky the way a lawn reads, and the sun behind a blade lights it
// from within. Wind runs through it in gusts; it parts around the hero.
import * as THREE from 'three';

function bladeGeometry(SEG = 4) {
  // x across the blade (-0.5..0.5), y along it (0 root .. 1 tip); the
  // shader turns, bends and sizes it. Colour darkens toward the root.
  // A BLADE HAS A MIDRIB (2026-10-04): three columns, not two, so the shader
  // can fold the blade along its middle; the two halves then take the light
  // differently, one bright and one in shade, which is what makes a real
  // blade of grass read as a blade and not as a flat green cut-out.
  const pos = [], col = [], idx = [];
  for (let s = 0; s < SEG; s++) {
    const t = s / SEG;
    pos.push(-0.5, t, 0, 0, t, 0, 0.5, t, 0);
    const c = 0.38 + 0.5 * Math.pow(t, 0.8);
    col.push(c, c, c, c, c, c, c, c, c);
  }
  pos.push(0, 1, 0); col.push(0.9, 0.9, 0.9);
  for (let s = 0; s < SEG - 1; s++) {
    const a = s * 3;
    idx.push(a, a + 1, a + 3, a + 1, a + 4, a + 3, a + 1, a + 2, a + 4, a + 2, a + 5, a + 4);
  }
  const a = (SEG - 1) * 3, tip = SEG * 3;
  idx.push(a, a + 1, tip, a + 1, a + 2, tip);
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(new Array(pos.length).fill(0).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  g.setIndex(idx);
  return g;
}

function mulberry(a) {
  return () => {
    a |= 0; a = a + 0x6D2B79F5 | 0;
    let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}

// o: { scene, seed, hAt(x,z), maskAt(x,z) -> [density 0..1, dryness 0..1, height 0..1],
//      center:[x,z], size, colA, colB, colDry (THREE.Color), height (m), quality,
//      wind: {value} (a clock), sunDir: THREE.Vector3, sunCol: THREE.Color }
export function plantGrass(o) {
  const size = o.size, half = size / 2;
  const cx = (o.center || [0, 0])[0], cz = (o.center || [0, 0])[1];
  // the ground's height, as a texture the blades read (half floats filter)
  const HN = 512;
  const hd = new Uint16Array(HN * HN);
  for (let j = 0; j < HN; j++) for (let i = 0; i < HN; i++) {
    const x = cx - half + (i + 0.5) / HN * size, z = cz - half + (j + 0.5) / HN * size;
    hd[j * HN + i] = THREE.DataUtils.toHalfFloat(o.hAt(x, z));
  }
  const hTex = new THREE.DataTexture(hd, HN, HN, THREE.RedFormat, THREE.HalfFloatType);
  hTex.magFilter = hTex.minFilter = THREE.LinearFilter;
  hTex.wrapS = hTex.wrapT = THREE.ClampToEdgeWrapping;
  hTex.needsUpdate = true;
  // where it grows: density, dryness, height
  const MN = o.maskRes || 256;
  const md = new Uint8Array(MN * MN * 4);
  let covered = 0;
  function fillMask(maskAt) {
    covered = 0;
    for (let j = 0; j < MN; j++) for (let i = 0; i < MN; i++) {
      const x = cx - half + (i + 0.5) / MN * size, z = cz - half + (j + 0.5) / MN * size;
      const [d, dry, h, fl] = maskAt(x, z);
      const k = (j * MN + i) * 4;
      md[k] = Math.round(Math.max(0, Math.min(1, d)) * 255);
      md[k + 1] = Math.round(Math.max(0, Math.min(1, dry)) * 255);
      md[k + 2] = Math.round(Math.max(0, Math.min(1, h)) * 255);
      md[k + 3] = Math.round(Math.max(0, Math.min(1, fl || 0)) * 255);      // flowers (2026-10-30)
      covered += d;
    }
  }
  fillMask(o.maskAt);
  const mTex = new THREE.DataTexture(md, MN, MN, THREE.RGBAFormat, THREE.UnsignedByteType);
  mTex.magFilter = mTex.minFilter = THREE.LinearFilter;
  mTex.needsUpdate = true;

  const q = o.quality || 'balanced';
  const layers = o.layers || [
    // the fine field: right around you
    { L: 30, R: 15, n: { ultra: 140000, high: 100000, balanced: 75000, performance: 32000 }[q] ?? 75000, w: 0.065, thin: 0.4 },
    // the coarse field: out to the edge of the near view
    { L: 104, R: 48, n: { ultra: 190000, high: 140000, balanced: 100000, performance: 42000 }[q] ?? 100000, w: 0.1, thin: 0.55 },
  ];
  const camU = { value: new THREE.Vector3() };
  const heroU = { value: new THREE.Vector3(1e6, -1e6, 1e6) };
  const group = new THREE.Group();
  group.name = 'grassField';
  // (2026-11-05) a layer may draw its blades with fewer segments: far off a curve is a waste of vertices
  const _geos = {}, geoOf = (s) => (_geos[s] || (_geos[s] = bladeGeometry(s)));
  const rnd = mulberry((o.seed || 1) >>> 0);
  let blades = 0;
  for (const ly of layers) {
    if (!ly.n) continue;
    const g = geoOf(ly.seg || 4).clone();
    const off = new Float32Array(ly.n * 4);
    for (let i = 0; i < ly.n; i++) {
      off[i * 4] = rnd(); off[i * 4 + 1] = rnd(); off[i * 4 + 2] = rnd(); off[i * 4 + 3] = rnd();
    }
    g.setAttribute('aOff', new THREE.InstancedBufferAttribute(off, 4));
    g.instanceCount = ly.n;
    blades += ly.n;
    const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1.0, metalness: 0,
                                                side: THREE.DoubleSide, envMapIntensity: 0.45 });
    mat.name = 'grassBlade';
    mat.userData.noAutoTex = true;
    const U = {
      uCamG: camU, uHero: heroU, uL: { value: ly.L }, uR: { value: ly.R }, uThin: { value: ly.thin },
      uTime: o.wind || { value: 0 }, uWindK: { value: o.windK ?? 0.35 },
      uH: { value: o.height || 0.42 }, uW: { value: ly.w }, uSeg: { value: ly.seg || 4 }, uFlK: { value: ly.flk ?? 0.5 },
      uHgt: { value: hTex }, uMask: { value: mTex },
      uMap: { value: new THREE.Vector4(cx - half, cz - half, size, 0) },
      uColA: { value: o.colA.clone() }, uColB: { value: o.colB.clone() }, uColDry: { value: o.colDry.clone() },
      uDead: { value: o.dead ?? 0.05 }, uFold: { value: o.fold ?? 0.5 }, uPatch: { value: o.patch ?? 0 },
      uSunDir: { value: (o.sunDir || new THREE.Vector3(0.4, 0.8, 0.3)).clone().normalize() },
      uSunCol: { value: (o.sunCol || new THREE.Color(1, 1, 1)).clone() },
      // FLOWERS IN THE SWARD (2026-10-30): wildflowers painted into a ground sheet as specks
      // blurred into pale and blue smudges under the blades. Where the mask's fourth channel
      // says so, a blade is a flower instead: a thin stem standing a little proud of the grass
      // and a head in one of the field's flower colours, drift by drift. Same draw, same program
      uFlow: { value: Array.from({ length: 5 }, (_, k) => (o.flowers && o.flowers[k % o.flowers.length]) ? o.flowers[k % o.flowers.length].clone() : new THREE.Color(1, 1, 1)) },
      uFlowN: { value: o.flowers ? Math.min(5, o.flowers.length) : 0 },
    };
    mat.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, U);
      sh.vertexShader = `attribute vec4 aOff;
        uniform vec3 uCamG; uniform vec3 uHero; uniform float uL; uniform float uR; uniform float uThin;
        uniform float uTime; uniform float uWindK; uniform float uH; uniform float uW; uniform float uSeg; uniform float uFlK;
        uniform sampler2D uHgt; uniform sampler2D uMask; uniform vec4 uMap;
        uniform vec3 uColA; uniform vec3 uColB; uniform vec3 uColDry; uniform float uDead; uniform float uFold;
        uniform vec3 uFlow[5]; uniform float uFlowN; uniform float uPatch;
        varying vec3 vGW; varying float vGT; varying float vGF; varying float vGX; varying float vGS;
        float gHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float gNoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
          return mix(mix(gHash(i), gHash(i + vec2(1.0, 0.0)), f.x), mix(gHash(i + vec2(0.0, 1.0)), gHash(i + vec2(1.0, 1.0)), f.x), f.y); }
        ` + sh.vertexShader
        .replace('#include <color_vertex>', `#include <color_vertex>
          // the copy of this blade's spot nearest the camera
          vec2 gO = aOff.xy * uL;
          vec2 gW = uCamG.xz + mod(gO - uCamG.xz + 0.5 * uL, uL) - 0.5 * uL;
          vec2 gM = (gW - uMap.xy) / uMap.z;
          float gIn = step(0.0, gM.x) * step(gM.x, 1.0) * step(0.0, gM.y) * step(gM.y, 1.0);
          vec4 gK = texture2D(uMask, gM);
          float gD = length(gW - uCamG.xz);
          float gFar = clamp(gD / uR, 0.0, 1.0);
          float gR1 = fract(aOff.w * 7.713);
          float gR2 = fract(aOff.w * 13.37);
          // thinned blade by blade with distance, then gone at the edge
          float gKeep = gIn * step(aOff.z, gK.r) * step(smoothstep(uThin, 1.0, gFar), gR1);
          float gY = texture2D(uHgt, gM).r;
          float gA = fract(aOff.w * 91.7) * 6.2832;
          vec2 gDir = vec2(cos(gA), sin(gA));
          float gWind = sin(uTime * 1.6 + gW.x * 0.31 + gW.y * 0.23) * 0.6
                      + sin(uTime * 3.1 + gW.x * 1.3 - gW.y * 0.9) * 0.25 + 0.35;
          vec2 gLean = vec2(cos(gA * 2.3), sin(gA * 2.3)) * (0.10 + 0.32 * gR2)
                     + vec2(0.8, 0.45) * gWind * uWindK;
          // parted by the hero's legs
          vec2 gAway = gW - uHero.xz; float gHd = length(gAway);
          gLean += (gHd > 1e-3 ? gAway / gHd : vec2(0.0)) * 1.2
                 * (1.0 - smoothstep(0.3, 1.0, gHd)) * step(abs(uHero.y - gY), 2.5);
          float gH = uH * (0.55 + 0.9 * aOff.w) * (0.35 + 0.65 * gK.b) * gKeep;
          // A MEADOW GROWS IN PATCHES (2026-12-25): every square metre stood the same height in the same green, a
          // carpet. Rank tussocks and grazed lawns a few metres across, darker where it is lush, strawed where it is thin
          float gPat = gNoise(gW * 0.11) * 0.62 + gNoise(gW * 0.37 + 19.0) * 0.38;
          float gLush = gNoise(gW * 0.045 + 7.0), gThin = smoothstep(0.56, 0.84, gNoise(gW * 0.13 + 31.0));
          gH *= mix(1.0, 0.62 + 0.8 * gPat, uPatch);
          float gWid = uW * (0.75 + 0.5 * gR2) * (1.0 + gFar * 0.8);
          float gT = position.y;
          // a flower: up to a third of the blades in a dense drift, a stem then a head
          float gFl = step(0.5, uFlowN) * step(fract(aOff.w * 41.31), gK.a * uFlK);
          // (2026-11-05) a plain far blade has no joints for a stem and a head: it is a fleck of the colour
          float gSpeck = gFl * step(uSeg, 3.5);
          gH = mix(gH, uH * (1.05 + 0.35 * gR2) * gKeep, gFl);
          gLean *= 1.0 - 0.6 * gFl;
          gWid *= mix(1.0, gT < 0.7 ? 0.16 : 4.0, gFl);
          // the stem takes four fifths of the height, the head the last fifth
          float gTy = gFl > 0.5 ? (gT <= 0.5 ? gT * 1.6 : 0.8 + (gT - 0.5) * 0.4) : gT;
          vec3 gSide = vec3(-gDir.y, 0.0, gDir.x);
          // A BLADE IS NOT A CONE (2026-11-05): it was widest at the root and straight to the tip, so a field
          // of them read as green spikes. It springs narrow from the ground, swells a third of the way up, and
          // draws out to a long point. (A plain far blade keeps the old wedge: it is all the shape it has.)
          float gProf = uSeg > 3.5 ? (0.5 + 1.25 * min(gT * 2.6, 1.0)) * pow(max(1.0 - gT, 0.0), 0.72) * 0.72 : (1.0 - 0.85 * gT);
          if (gFl > 0.5) gProf = 1.0 - 0.85 * gT;
          // so a plain blade's flower is a small kite (two joints), or further off a fleck held up at the sward's top
          if (gSpeck > 0.5) {
            gProf = 1.0;
            // (no thread after all: from a root to a head in one joint is a quill) a head alone, in the sward's top
            if (uSeg > 1.5) { gWid = gT < 0.25 ? 0.0 : gT < 0.75 ? 0.085 + 0.03 * gR2 : 0.0; gTy = gT < 0.25 ? 0.76 : gT < 0.75 ? 0.86 : 0.98; }
            else { gWid = 0.085 * (1.0 + gFar * 0.8); gTy = 0.86 + 0.14 * gT; }
          }
          vec3 gP = vec3(gW.x, gY - 0.02, gW.y) + gSide * position.x * gWid * gProf;
          float gLL = min(length(gLean), 1.1);
          gP.xz += gLean * gH * gTy * gTy;
          gP.y += gH * gTy * (1.0 - 0.38 * gLL * gTy);
          // and the head turns its face up: its tip leans out, so from above it is a petal, not a line
          if (gFl > 0.5 && gT > 0.9) { gP.xz += gDir * gH * 0.16; gP.y -= gH * 0.08; }
          vec3 gTan = normalize(vec3(gLean.x * gH * 2.0 * gT, gH * (1.0 - 0.76 * gLL * gT) + 1e-4, gLean.y * gH * 2.0 * gT));
          vec3 gN = normalize(cross(gSide, gTan));
          if (gN.y < 0.0) gN = -gN;
          // the fold along the midrib: the middle stands proud of the edges
          // and each half's normal turns away from the other
          float gSx = position.x * 2.0;
          gP += gN * (1.0 - abs(gSx)) * gWid * 0.22 * uFold * (1.0 - gT);
          gN = normalize(gN + gSide * gSx * 0.9 * uFold);
          gN = normalize(mix(gN, vec3(0.0, 1.0, 0.0), 0.4));
          // NOTHING WHERE NOTHING GROWS (2026-10-31): a blade kept off (past a worldlet face's edge,
          // a bare patch, thinned out) had no height but kept its width and the midrib's fold, a
          // sliver; past the cube's edge they hung in space as a field of coloured dashes
          if (gH < 1e-4) gP = vec3(gW.x, gY - 0.02, gW.y);
          vGF = gFl * (1.0 - gSpeck); vGX = position.x; vGS = gSpeck * step(1.5, uSeg);
          vec3 gTint = mix(uColA, uColB, fract(aOff.w * 5.71));
          gTint = mix(gTint, uColDry, gK.g * (0.35 + 0.65 * fract(aOff.w * 3.31)));
          // a few blades are last year's, straw from root to tip; many more
          // are browning at the tip
          gTint *= mix(1.0, 0.8 + 0.36 * gLush, uPatch);
          gTint = mix(gTint, uColDry, 0.3 * gThin * uPatch);
          gTint = mix(gTint, uColDry * 0.92, step(fract(aOff.w * 29.17), uDead));
          gTint = mix(gTint, uColDry, smoothstep(0.62, 1.0, gT) * step(0.55, fract(aOff.w * 17.3)) * 0.55);
          if (gFl > 0.5) {
            // the drift's colour: one per patch of a few metres, so a drift is white or gold, not confetti
            vec2 gCe = floor(gW * 0.3);
            float gHc = fract(sin(dot(gCe, vec2(12.9898, 78.233))) * 43758.5453);
            int gI = int(min(gHc * uFlowN, uFlowN - 1.0));
            vec3 gFc = uFlow[0];
            if (gI == 1) gFc = uFlow[1]; else if (gI == 2) gFc = uFlow[2]; else if (gI == 3) gFc = uFlow[3]; else if (gI == 4) gFc = uFlow[4];
            gTint = mix(uColA * 0.9, gFc * (0.85 + 0.3 * gR2), gSpeck > 0.5 ? 1.0 : step(0.7, gT));
          }
          #ifdef USE_COLOR
            vColor *= gTint;
          #endif
          vGW = (modelMatrix * vec4(gP, 1.0)).xyz; vGT = gT;`)
        .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = gN;')
        .replace('#include <begin_vertex>', 'vec3 transformed = gP;');
      sh.fragmentShader = `uniform vec3 uSunDir; uniform vec3 uSunCol; uniform vec3 uColA;
        varying vec3 vGW; varying float vGT; varying float vGF; varying float vGX; varying float vGS;
        ` + sh.fragmentShader
        .replace('#include <color_fragment>', `#include <color_fragment>
          // A FLOWER, NOT A SCRAP (2026-10-31): the head was one flat triangle of colour and the
          // drifts read as torn blue paper. Five petals round a gold eye, the gaps between them the
          // sward's own green; the pattern fades to the head's mean colour once it is under a pixel
          // (2026-11-05) a head with no joints is still a flower: a rosette cut from its kite, not a scrap of confetti
          if (vGS > 0.5) {
            vec2 fq2 = vec2(vGX * 2.0, vGT * 2.0 - 1.0);
            float fr2 = length(fq2), fth2 = atan(fq2.y, abs(fq2.x) < 1e-5 ? 1e-5 : fq2.x), fw2 = max(fwidth(fr2), 1e-3);
            float fp2 = 0.48 + 0.2 * cos(fth2 * 5.0 + vGW.x * 7.0);
            if (fw2 < 0.45 && fr2 > fp2) discard;
            float fe2 = smoothstep(0.15 + fw2, 0.15 - fw2, fr2);
            diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.5, 0.33, 0.05), fe2 * step(diffuseColor.r - diffuseColor.b, 0.35));
          }
          if (vGF > 0.5 && vGT > 0.72) {
            float fa = (vGT - 0.75) / 0.25;
            vec2 fq = vec2(vGX * 2.2, (fa - 0.36) * 2.4);
            // atan(0, 0) is undefined: one NaN pixel at a head's centre grew through the bloom into a black box
            float fr = length(fq), fth = atan(fq.y, abs(fq.x) < 1e-5 ? 1e-5 : fq.x);
            float fw = max(fwidth(fr), 1e-3);
            float fpet = 0.62 + 0.38 * cos(fth * 5.0 + vGW.x * 7.0);
            float fin = smoothstep(fpet + fw, fpet - fw, fr);
            float feye = smoothstep(0.22 + fw, 0.22 - fw, fr);
            vec3 fpc = diffuseColor.rgb * (0.82 + 0.3 * fr);
            vec3 fc = mix(uColA * 0.75, fpc, fin);
            fc = mix(fc, vec3(0.62, 0.42, 0.06), feye * step(diffuseColor.r - diffuseColor.b, 0.35));
            fc = mix(fc, vec3(0.30, 0.20, 0.05), feye * step(0.35, diffuseColor.r - diffuseColor.b));
            diffuseColor.rgb = mix(fc, mix(uColA * 0.75, diffuseColor.rgb, 0.7), smoothstep(0.35, 0.9, fw));
            // (2026-10-31) and close to, the gaps are gaps: painted green they read as a green
            // triangle with a flower printed on it. Cut only where a petal is bigger than a pixel
            if (fw < 0.3 && fin < 0.5) discard;
          }`)
        .replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>
          normal = normalize(vNormal);          // both faces of a blade face the sky
          nonPerturbedNormal = normal;`)
        .replace('#include <opaque_fragment>', `{
            // the sun behind a blade lights it from within
            vec3 Vw = normalize(cameraPosition - vGW);
            float bl = pow(max(dot(-Vw, uSunDir), 0.0), 2.5) * (0.35 + 0.65 * vGT);
            outgoingLight += diffuseColor.rgb * uSunCol * bl * 0.4;
          }
          #include <opaque_fragment>`);
    };
    mat.customProgramCacheKey = () => 'grassField';
    const mesh = new THREE.Mesh(g, mat);
    mesh.frustumCulled = false;
    mesh.receiveShadow = true;
    mesh.castShadow = false;
    group.add(mesh);
  }
  o.scene.add(group);
  // THE FIELD HAS ITS OWN FRAME (2026-10-03): a blade is built in the
  // field's local space, so a field laid on any plane (the worldlet's six
  // faces each have their own up) is given the camera and the hero in that
  // plane's coordinates. In a world whose field is not turned, this is the
  // camera's own position, as before.
  return {
    group, blades,
    get coverage() { return covered / (MN * MN); },
    update(camera, hero) {
      group.updateWorldMatrix(true, false);
      group.worldToLocal(camU.value.copy(camera.position));
      if (hero) group.worldToLocal(heroU.value.copy(hero));
    },
    /** where it grows changed (something was built on it): read the mask again */
    setMask(maskAt) { fillMask(maskAt); mTex.needsUpdate = true; },
    /** what the mask holds at a world point: [density, dryness, height], 0..255 (for probes) */
    sample(x, z) { const i = Math.floor((x - (cx - half)) / size * MN), j = Math.floor((z - (cz - half)) / size * MN);
      if (i < 0 || j < 0 || i >= MN || j >= MN) return null; const k = (j * MN + i) * 4; return [md[k], md[k + 1], md[k + 2]]; },
    /** (2026-10-20) read it again only in a world rectangle: a trail laid through the
     *  grass changed a strip, and the whole field cost a hundred milliseconds */
    setMaskRect(maskAt, x0, z0, x1, z1) {
      const i0 = Math.max(0, Math.floor((Math.min(x0, x1) - (cx - half)) / size * MN) - 1), i1 = Math.min(MN - 1, Math.ceil((Math.max(x0, x1) - (cx - half)) / size * MN) + 1);
      const j0 = Math.max(0, Math.floor((Math.min(z0, z1) - (cz - half)) / size * MN) - 1), j1 = Math.min(MN - 1, Math.ceil((Math.max(z0, z1) - (cz - half)) / size * MN) + 1);
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
        const x = cx - half + (i + 0.5) / MN * size, z = cz - half + (j + 0.5) / MN * size;
        const [d, dry, h, fl] = maskAt(x, z), k = (j * MN + i) * 4;
        md[k] = Math.round(Math.max(0, Math.min(1, d)) * 255);
        md[k + 1] = Math.round(Math.max(0, Math.min(1, dry)) * 255);
        md[k + 2] = Math.round(Math.max(0, Math.min(1, h)) * 255);
        md[k + 3] = Math.round(Math.max(0, Math.min(1, fl || 0)) * 255);
      }
      mTex.needsUpdate = true;
    },
  };
}
