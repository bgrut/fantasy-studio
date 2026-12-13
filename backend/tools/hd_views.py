"""Sharp backs and flanks for the library's people (2026-10-08).

scripts/_hd_front.py lays a character's reference photo on its front. The
chase camera mostly sees a hero from behind, and the back and the flanks were
still the coat: smooth, a vertex a few centimetres across. For each person:

1. scripts/_hd_views_render.py renders the coated rest pose straight-on from
   the back and both flanks, orthographic, the camera written to JSON;
2. each render is repainted photographically by SDXL img2img (strength
   ~0.62: real fabric, seams and folds, the silhouette kept), prompted with
   the person's own wardrobe and the side being seen;
3. _hd_front.py projects the reference photo on the front and the repaints on
   the rest (--extra), each through its known camera.

The coated original is kept in renders/_coat_backup_hdfront/.

    python tools/hd_views.py [name ...] [--strength 0.62]
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# A NETWORK BLIP IS NOT A FAILED CHARACTER (2026-10-11): with the internet
# down, diffusers asked huggingface.co whether SDXL had changed and the whole
# painting pass failed, though every model was on disk. When the models this
# tool uses are cached, it runs offline.
def _offline_if_cached():
    import os as _os
    hub = Path(_os.environ.get("HF_HOME") or (Path.home() / ".cache" / "huggingface")) / "hub"
    need = ["models--stabilityai--stable-diffusion-xl-base-1.0", "models--openai--clip-vit-base-patch32"]
    if all((hub / n).exists() for n in need):
        _os.environ.setdefault("HF_HUB_OFFLINE", "1")
        _os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
_offline_if_cached()

# A SECOND ATTEMPT IS ANOTHER ATTEMPT (2026-10-11): the finished-character
# judge (tools/char_qa.py) sends a blotchy result back through this pass;
# FS_HDV_SEED moves every painting seed so the retry is a different painting
SEED_OFF = int(os.environ.get("FS_HDV_SEED", "0") or 0) * 1009
# HEAD ONLY (2026-10-31): the body pass washed some clothes grey (a bandit's duster, a woman's
# sleeves) while the face came out right. FS_HDV_HEADONLY=1 keeps the character's own texture
# (carried into the face-first layout through its old map) and repaints the head alone
HEADONLY = os.environ.get("FS_HDV_HEADONLY") == "1"

BK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BK))
LIB = BK / "assets" / "library"
CACHE = BK / "renders" / "_actor_cache"
BACKUP = BK / "renders" / "_coat_backup_hdfront"
RENDER = BK / "scripts" / "_hd_views_render.py"
FRONT = BK / "scripts" / "_hd_front.py"
VIEWS = {"front": "facing the camera, front view",
         "back": "seen from behind, back view, the back of the head",
         "left": "seen from the side, side view, profile",
         "right": "seen from the side, side view, profile"}
HEAD_VIEWS = {"head_front": "facing the camera, front view",
              "head_left34": "three-quarter view, turned slightly to the side",
              "head_right34": "three-quarter view, turned slightly to the side",
              "head_left": "side profile view",
              "head_right": "side profile view"}
HEAD_STRENGTH = float(os.environ.get("FS_HDHEAD_STRENGTH", "0.45"))
ANIMAL_VIEWS = {"front": "photographed straight on", "back": "photographed straight on", "left": "photographed straight on", "right": "photographed straight on",
                "head_front": "head seen from the front", "head_left34": "head in three-quarter view", "head_right34": "head in three-quarter view",
                "head_left": "head in side profile", "head_right": "head in side profile"}
NEG_ANIMAL = ("cartoon, illustration, painting, 3d render, cgi, plastic, toy, blurry, low detail, deformed, extra legs, extra eyes, "
              "two heads, text, logo, watermark, person, human")
# NO MARKS (2026-10-09): a soccer jersey came back with a sports brand's swoosh
# and a crest, a firefighter's helmet with made-up letters; nothing that ships
# may carry a mark, so the marks lead the negative, where SDXL weighs it most
NEG = ("text, lettering, letters, words, logo, brand logo, swoosh, crest, emblem, badge, trademark, sponsor, "
       "cartoon, illustration, painting, 3d render, cgi, plastic, smooth, blurry, low detail, deformed, extra limbs, "
       "extra arms, face on the back of the head, text, logo, watermark, nude, bare skin, underwear")


def wardrobe(kind: str) -> str:
    """The person's outfit from the reference generator's own table, longest name first."""
    src = (BK / "app" / "asset_gen" / "reference.py").read_text(encoding="utf-8")
    i = src.find("char_hints = {"); j = src.find("\n        }", i)
    table = dict(re.findall(r'^\s+"([a-z][a-z \-]*)":\s*"([^"]+)"', src[i:j], re.M))
    for key in sorted(table, key=len, reverse=True):
        if re.search(r"\b" + re.escape(key) + r"s?\b", kind.lower()):
            return table[key]
    return f"{kind}, fully clothed"


_PIPE = None


_CN = None


def cn_pipe():
    """SDXL with the depth ControlNet: a face painted onto its own geometry."""
    global _CN
    if _CN is None:
        from app.asset_gen.reference import _load_t2i_controlnet_pipeline
        _CN = _load_t2i_controlnet_pipeline()
    return _CN


def pipe():
    global _PIPE
    if _PIPE is None and os.environ.get("FS_HDV_SHARED", "1") == "1":
        # one set of SDXL weights for both: the img2img shares the ControlNet
        # pipeline's (two copies did not fit the card beside TRELLIS's leftovers)
        from diffusers import StableDiffusionXLImg2ImgPipeline
        c = cn_pipe()
        _PIPE = StableDiffusionXLImg2ImgPipeline(vae=c.vae, text_encoder=c.text_encoder, text_encoder_2=c.text_encoder_2,
                                                 tokenizer=c.tokenizer, tokenizer_2=c.tokenizer_2, unet=c.unet, scheduler=c.scheduler)
    if _PIPE is None:
        import torch
        from app.asset_gen.reference import _evict_llms
        _evict_llms()
        from diffusers import StableDiffusionXLImg2ImgPipeline, AutoencoderKL
        vae = AutoencoderKL.from_pretrained("madebyollin/sdxl-vae-fp16-fix", torch_dtype=torch.float16)
        _PIPE = StableDiffusionXLImg2ImgPipeline.from_pretrained(
            "stabilityai/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=torch.float16, variant="fp16",
            use_safetensors=True).to("cuda")
    return _PIPE


def _band_match(src_png: Path, ref_png: Path, mask_png: Path) -> None:
    """Move a body render's colour, band by band down its height, to the same
    bands of the reference photo's figure; calm the variation, never raise it."""
    import numpy as np
    from PIL import Image
    im = np.asarray(Image.open(src_png).convert("RGB")).astype(np.float32) / 255
    rf = np.asarray(Image.open(ref_png).convert("RGB")).astype(np.float32) / 255
    mk = np.asarray(Image.open(mask_png).convert("L").resize((rf.shape[1], rf.shape[0]))) > 127
    corners = np.concatenate([im[:8, :8].reshape(-1, 3), im[:8, -8:].reshape(-1, 3)])
    fm = np.linalg.norm(im - np.median(corners, axis=0), axis=2) > 0.06      # the figure against its backdrop

    def rows(m):
        ys = np.where(m.any(1))[0]
        return (int(ys.min()), int(ys.max())) if len(ys) else None
    ri, rr = rows(fm), rows(mk)
    if not ri or not rr:
        return
    out = im.copy()
    for b0, b1 in ((0.0, 0.14), (0.14, 0.5), (0.5, 0.88), (0.88, 1.0)):    # head, torso, legs, feet
        def band(m, r):
            y0 = int(r[0] + (r[1] - r[0]) * b0); y1 = int(r[0] + (r[1] - r[0]) * b1) + 1
            bm = np.zeros_like(m); bm[y0:y1] = m[y0:y1]; return bm
        bi, br = band(fm, ri), band(mk, rr)
        if bi.sum() < 50 or br.sum() < 50:
            continue
        s, t = im[bi], rf[br]
        k = np.clip((t.std(0) + 1e-3) / (s.std(0) + 1e-3), 0.3, 1.0)
        out[bi] = np.clip((s - s.mean(0)) * k + t.mean(0), 0, 1)
    Image.fromarray((out * 255).astype(np.uint8)).save(src_png)


def repaint(src: Path, dst: Path, prompt: str, strength: float, seed: int = 42, neg: str = None):
    import torch
    from PIL import Image
    img = Image.open(src).convert("RGB").resize((1024, 1024))
    g = torch.Generator("cuda").manual_seed(seed + SEED_OFF)
    from app.asset_gen.reference import _long_prompt_kwargs       # the whole negative, not its first 77 tokens
    _p = pipe()
    out = _p(**_long_prompt_kwargs(_p, prompt, neg or NEG), image=img, strength=strength, guidance_scale=6.5,
                 num_inference_steps=36, generator=g).images[0]
    out.save(dst)


def head_hr(ref: Path, outfit: str, dst: Path, strength: float = 0.5):
    """THE FACE AT ITS OWN SIZE (2026-10-08, the user: close-ups of the
    characters were blurry). In a full-length reference the head is forty or
    fifty pixels across, so the front's projection had nothing finer to give
    the face than that. The head is found at the top of the photo's figure,
    cropped square, enlarged to 1024 and repainted at half strength as a
    close-up portrait: the same face, pose and colouring, with skin, eyes and
    hair at the size a close-up needs. Its colour is matched back to the crop's
    so it lands at the photo's tone. Returns the box in reference pixels."""
    import numpy as np
    from PIL import Image
    im = Image.open(ref).convert("RGB"); W, H = im.size
    R = np.asarray(im, dtype=np.float32) / 255.0
    E = max(24, W // 16)
    bg = np.median(np.concatenate([R[:, :E], R[:, -E:]], axis=1), axis=1)
    fig = np.linalg.norm(R - bg[:, None, :], axis=2) > 0.11
    fig &= (fig.sum(1, keepdims=True) > 3) & (fig.sum(0, keepdims=True) > 3)
    ys = np.where(fig.any(1))[0]
    if len(ys) < 50:
        return None
    top, bot = int(ys[0]), int(ys[-1]); Hf = bot - top
    band = fig[top:top + int(0.12 * Hf)]
    bx = np.where(band)[1]
    if len(bx) < 50 or Hf < 200:
        return None
    cx = float(np.median(bx)); cy = top + 0.075 * Hf; s = 0.17 * Hf
    box = (int(round(cx - s / 2)), int(round(cy - s / 2)), int(round(cx + s / 2)), int(round(cy + s / 2)))
    if box[0] < 0 or box[1] < 0 or box[2] > W or box[3] > H:
        return None
    crop = im.crop(box).resize((1024, 1024), Image.LANCZOS)
    import torch
    g = torch.Generator("cuda").manual_seed(7 + SEED_OFF)
    prompt = (f"close-up portrait photograph of the face of a {outfit}, eyes open looking straight at the camera, natural skin texture, "
              f"detailed eyes, sharp focus, DSLR, 85mm, soft studio light, plain grey backdrop")
    # the photo's head is a few dozen pixels across, and enlarged it was read as
    # shut eyes as often as open ones (the customer, 2026-10-11)
    out = pipe()(prompt=prompt, negative_prompt="closed eyes, eyes closed, sleeping, looking down, painting, illustration, drawing, " + NEG, image=crop, strength=strength,
                 guidance_scale=6.0, num_inference_steps=40, generator=g).images[0]
    a = np.asarray(out, dtype=np.float32); b = np.asarray(crop, dtype=np.float32)
    a = (a - a.mean((0, 1))) / (a.std((0, 1)) + 1e-3) * b.std((0, 1)) + b.mean((0, 1))
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(dst)
    return box


def depth_face(depth_png: Path, dst: Path, prompt: str, neg: str, colour_ref=None, seed: int = 42, skin_wanted: bool = True, style: str = "photo",
               cn_scale: float = 0.7, hair_rgb=None):
    """THE FACE ON ITS OWN GEOMETRY (2026-10-08). The front of the head is
    painted by SDXL against the head's depth: every feature lands where the
    geometry has it (eyes in the sockets, nose on the nose), sharp, whatever
    the coat or the photo got wrong. The depth is stretched over its own
    silhouette so the face's relief reads; the result is matched in colour to
    colour_ref (the photo's head, or the coat's) inside the silhouette."""
    import numpy as np
    import torch
    from PIL import Image
    d = np.asarray(Image.open(depth_png).convert("L"), dtype=np.float32) / 255.0
    m = d > 0.02
    if m.sum() < 1000:
        return False
    lo, hi = np.percentile(d[m], 2), np.percentile(d[m], 99.5)
    d2 = np.where(m, 0.25 + 0.75 * np.clip((d - lo) / max(hi - lo, 1e-3), 0, 1) ** 0.9, 0.0)
    dimg = Image.fromarray((d2 * 255).astype(np.uint8)).convert("RGB").resize((1024, 1024))
    # a depth map alone pulled the engineer and the dog into line drawings: the
    # medium leads, the negative opens against drawing, and both prompts are
    # read whole (reference._long_prompt_kwargs), not cut at 77 tokens
    from app.asset_gen.reference import _long_prompt_kwargs
    c = cn_pipe()
    if style == "anime":
        # a drawn hero keeps its drawing: the face is drawn, onto its own geometry
        neg2 = ("photo, photograph, photorealistic, realistic skin, 3d render, black and white, monochrome, "
                "text, letters, logo, " + neg)
        kw = _long_prompt_kwargs(c, prompt, neg2)
    else:
        # (2026-11-17) a costume of another century pulled five draws in six to an oil portrait, the
        # sixth to a hand-tinted Victorian photograph: the picture is asked for as today's, of an actor
        neg2 = ("black and white, monochrome, grayscale, sepia, desaturated, oil painting, portrait painting, old master, "
                "vintage photograph, antique photo, hand-tinted, daguerreotype, faded, "
                "illustration, drawing, line art, sketch, cartoon, anime, painting, vector art, flat colours, 3d render, cgi, "
                "low poly, polygonal, faceted, geometric shapes, triangles, wireframe, stained glass, mosaic, outlines, "
                "construction lines, guide lines, concentric lines, contour lines, signature, watermark, "
                "text, letters, lettering, words, logo, badge text, "
                "doll, mannequin, " + neg)
        kw = _long_prompt_kwargs(c, "RAW modern digital colour photo, film still of an actor in costume, " + prompt + ", photorealistic, real skin, natural colour", neg2)
    mm = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize((1024, 1024))) > 127

    def _skin_share(arr):
        hp_ = arr[mm]
        r_, g_, b_ = hp_[:, 0], hp_[:, 1], hp_[:, 2]
        return float(((r_ > g_) & (g_ >= b_ * 0.9) & (r_ - b_ > 12) & (r_ - b_ < 120) & (r_ > 50)).mean())
    # A COLOUR FACE (2026-10-09): a scientist in a white coat with greying hair came
    # out a black-and-white photograph, and colour matching cannot add colour that
    # is not there. Up to three draws; the one with the most real skin is kept.
    # FUR, NOT FACETS (2026-10-09): a grizzly's head came out low-poly art, flat
    # panels edged in lines, and was painted on as it was. Pixel statistics
    # could not tell it from fur; CLIP can. Where no skin is wanted each draw
    # is asked whether it is a photograph or drawn, faceted art.
    def _fine(arr):
        from transformers import CLIPModel, CLIPProcessor
        global _CLIPF
        if "_CLIPF" not in globals():
            _CLIPF = (CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to("cuda").eval(),
                      CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32"))
        cm, cp = _CLIPF
        texts = ["a close-up photograph of a real animal's head with fur",
                 "low poly geometric polygon art", "an illustration or drawing with outlines"]
        with torch.no_grad():
            inp = cp(text=texts, images=[Image.fromarray(arr.astype(np.uint8))], return_tensors="pt", padding=True).to("cuda")
            return float(cm(**inp).logits_per_image.softmax(-1)[0, 0])
    best_a, best_s = None, -1.0
    # HER OWN HAIR (2026-10-10): a drawn head given "black hair" still came back
    # silver; with the hair's colour known, the draw whose crown is nearest it wins
    def _hair_score(arr):
        c = _crown_rgb(arr)
        return 0.0 if c is None else float(max(0.0, 1.0 - np.linalg.norm(c - np.asarray(hair_rgb)) / 160.0))
    # EYES THE GEOMETRY CLOSED (2026-10-11): the depth guide follows the head,
    # and a mesh with smooth lids where its eyes are drew the customer with
    # her eyes shut at every seed, scored 0.96 on skin alone. A person's draw
    # is also asked, by CLIP, whether its eyes are open; the open one wins and
    # up to five draws are tried for it.
    def _open(arr):
        from transformers import CLIPModel, CLIPProcessor
        global _CLIPF
        if "_CLIPF" not in globals():
            _CLIPF = (CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to("cuda").eval(),
                      CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32"))
        cm, cp = _CLIPF
        texts = ["a portrait photograph of a person with their eyes wide open", "a portrait photograph of a person with their eyes closed"]
        with torch.no_grad():
            inp = cp(text=texts, images=[Image.fromarray(arr.astype(np.uint8))], return_tensors="pt", padding=True).to("cuda")
            return float(cm(**inp).logits_per_image.softmax(-1)[0, 0])
    # A PHOTOGRAPH, NOT A PORTRAIT IN OILS (2026-11-17): the pirate captain's
    # face came back an old oil painting, grey-green and soft, and scored on
    # skin and open eyes like any photo; every later view was painted from it
    # and the hero walked about with a stone-grey face. Each person's draw is
    # also asked whether it is a real colour photograph.
    def _photo(arr):
        from transformers import CLIPModel, CLIPProcessor
        global _CLIPF
        if "_CLIPF" not in globals():
            _CLIPF = (CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to("cuda").eval(),
                      CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32"))
        cm, cp = _CLIPF
        texts = ["a sharp colour photograph of a real person's face with natural skin",
                 "an oil painting portrait", "a faded grey black and white photograph", "a grey marble statue head"]
        with torch.no_grad():
            inp = cp(text=texts, images=[Image.fromarray(arr.astype(np.uint8))], return_tensors="pt", padding=True).to("cuda")
            return float(cm(**inp).logits_per_image.softmax(-1)[0, 0])
    _person = skin_wanted and style != "anime"
    for _t in range(6 if _person else 3 if (colour_ref is not None or skin_wanted or hair_rgb is not None) else 1):
        g = torch.Generator("cuda").manual_seed(seed + 977 * _t + SEED_OFF)
        out = c(**kw, image=dimg, controlnet_conditioning_scale=cn_scale,
                guidance_scale=6.0, num_inference_steps=34, generator=g, width=1024, height=1024).images[0]
        _a = np.asarray(out, dtype=np.float32)
        _s = (_skin_share(_a) if skin_wanted else (_fine(_a) if style != "anime" else
              (_hair_score(_a) if hair_rgb is not None else 1.0)))
        _po = _open(_a) if _person else 1.0
        _pp = _photo(_a) if _person else 1.0
        if _person:
            _s = _s * (0.25 + 0.75 * _po) * (0.2 + 0.8 * _pp)
        print("DEPTHFACE draw %d score %.3f open %.2f photo %.2f" % (_t, _s, _po, _pp), flush=True)
        if _s > best_s:
            best_a, best_s = _a, _s
        if _s >= (0.35 if skin_wanted else 0.8) * (0.6 if _person else 1.0) and _po >= 0.6 and _pp >= 0.55:
            break
    a = best_a
    if colour_ref is not None and mm.sum() > 1000:
        ref_mu, ref_sd = colour_ref
        hp = a[mm]
        # measured on the generated face's own skin (the reference is skin only),
        # applied to the whole head
        r_, g_, b_ = hp[:, 0], hp[:, 1], hp[:, 2]
        sk = (r_ > g_) & (g_ >= b_ * 0.9) & (r_ - b_ > 12) & (r_ - b_ < 120) & (r_ > 50) & ((r_ - g_) < 70)
        src = hp[sk] if sk.sum() > 500 else hp
        mu, sd = src.mean(0), src.std(0) + 1e-3
        k = 0.8                                           # most of the way to the reference's colouring
        a[mm] = (a[mm] - mu) / sd * (sd + (ref_sd - sd) * k) + (mu + (ref_mu - mu) * k)
        if _person:
            a = _skin_lock(a, mm, ref_mu)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(dst)
    return True


def _skin_lock(a, mm, ref_mu, tol=13.0, pull=0.8):
    """THE PHOTO'S SKIN, NOT A BLUSH (2026-11-17). A whole-head colour match
    moves the mean, and the botanist's hot magenta cheeks went through it
    untouched (then a later hue fix ringed them green). In Lab, every warm
    texel of the head whose a*b* lies further than tol from the photo's skin
    is pulled most of the way back; lips (a little redder) stay inside tol,
    grey eyes and dark hair (little chroma, low L) are not skin and are left."""
    import numpy as np
    from skimage import color
    ref = color.rgb2lab(np.clip(np.asarray(ref_mu, np.float32) / 255.0, 0, 1)[None, None, :])[0, 0]
    lab = color.rgb2lab(np.clip(a / 255.0, 0, 1))
    ab = lab[..., 1:]
    d = ab - ref[1:]
    dist = np.linalg.norm(d, axis=-1)
    chroma = np.linalg.norm(ab, axis=-1)
    ang = np.degrees(np.arctan2(ab[..., 1], ab[..., 0]))
    rang = float(np.degrees(np.arctan2(ref[2], ref[1])))
    dang = np.abs((ang - rang + 180.0) % 360.0 - 180.0)
    sk = mm & (chroma > 6.0) & (dang < 75.0) & (lab[..., 0] > 32.0) & (dist > tol)
    if sk.sum() < 50:
        return a
    over = (dist - tol) / np.maximum(dist, 1e-3)
    from PIL import Image, ImageFilter
    w = np.asarray(Image.fromarray((sk * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255.0
    w = np.where(mm, w, 0.0) * pull
    lab2 = lab.copy()
    lab2[..., 1:] = ab - d * (over * w)[..., None]
    out = color.lab2rgb(lab2) * 255.0
    print("SKINLOCK %d texels pulled to the photo's skin" % int(sk.sum()), flush=True)
    return out.astype(np.float32)


def _np_load(png: Path):
    import numpy as np
    from PIL import Image
    return np.asarray(Image.open(png).convert("RGB"), dtype=np.float32)


def _crown_rgb(a):
    """Median colour of the crown (the top fifth of the head, above the face) of
    an RGB array (0-255) on a studio backdrop, or None."""
    import numpy as np
    m, _ = _figure_mask(a / 255.0)                    # the backdrop is vignetted, not one grey
    ys = np.nonzero(m.any(1))[0]
    if len(ys) < 20:
        return None
    y0 = _figure_top(m)
    y0 = int(ys[0]) if y0 is None else int(y0)
    y1 = y0 + int(0.18 * (ys[-1] - y0))
    px = a[y0:y1][m[y0:y1]]
    return np.median(px, axis=0) if len(px) >= 200 else None


def _hair_name(head_png: Path) -> str:
    """A name for the hair colour at the top of a head render (the crown, above
    the face), for a prompt: black, dark brown, brown, auburn, blonde, grey..."""
    import colorsys
    import numpy as np
    from PIL import Image
    c = _crown_rgb(np.asarray(Image.open(head_png).convert("RGB"), dtype=np.float32))
    if c is None:
        return ""
    r, g, b = c / 255.0
    h, sat, val = colorsys.rgb_to_hsv(r, g, b)
    h *= 360
    if val < 0.22:
        return "black"
    if sat < 0.18:
        return "white" if val > 0.8 else ("silver grey" if val > 0.55 else "dark grey")
    if h < 45 or h > 330:
        if val < 0.42:
            return "dark brown"
        return "auburn" if (sat > 0.55 and h < 25) else ("blonde" if val > 0.7 and h > 30 else "brown")
    if h < 70:
        return "blonde"
    return {True: "green"}.get(h < 170, "blue" if h < 260 else "purple")


def photo_head_colour(ref: Path):
    """Mean and spread of the reference photo's head (top of the figure), for depth_face."""
    import numpy as np
    from PIL import Image
    im = Image.open(ref).convert("RGB"); R = np.asarray(im, dtype=np.float32) / 255.0
    fig, _B = _figure_mask(R, ref)
    ys = np.where(fig.any(1))[0]
    if len(ys) < 50:
        return None
    top, bot = int(ys[0]), int(ys[-1])
    _t = _figure_top(fig)
    if _t is not None:
        top = _t
    Hf = bot - top
    band = fig[top:top + int(0.13 * Hf)]
    px = (R[top:top + int(0.13 * Hf)][band] * 255.0)
    # SKIN ONLY (2026-10-09): the head's band holds the hat too, and a red
    # helmet turned a firefighter's face red. Skin is warm (red over green over
    # blue) and not grey; matched on that, or not matched at all.
    r_, g_, b_ = px[:, 0], px[:, 1], px[:, 2]
    skin = (r_ > g_) & (g_ >= b_ * 0.9) & (r_ - b_ > 12) & (r_ - b_ < 120) & (r_ > 50) & ((r_ - g_) < 70)
    # and never the wall: a warm grey backdrop passes every test above
    _Bg = _B[top:top + int(0.13 * Hf)][band] * 255.0
    skin &= np.linalg.norm(px - _Bg, axis=1) > 0.12 * 255.0
    px = px[skin]
    if len(px) < 200:
        return None
    return px.mean(0), px.std(0)


def _figure_mask(R, ref=None):
    """The figure against a studio backdrop that is lit brighter in the middle
    than at its edges (2026-10-09): each row's level from its margins plus a
    horizontal profile from the empty strip along the top of the frame.

    THE CUT-OUT WHEN THERE IS ONE (2026-11-17): the pirate captain's photo has a
    dark line along its top edge; the backdrop model called it figure, the crown
    was put at the frame's top, and the "head" read for his skin was the warm
    grey wall (131,120,107, spread 10). Every painting of his face was matched
    to the wall. rembg's mask of the photo (<ref>_mask.png) is the figure."""
    import numpy as np
    H, W = R.shape[:2]; E = max(24, W // 16)
    row = np.median(np.concatenate([R[:, :E], R[:, -E:]], axis=1), axis=1)          # (H, 3)
    t = max(8, H // 40)
    prof = np.median(R[:t], axis=0) - row[:t].mean(0)                                 # (W, 3)
    B = row[:, None, :] + prof[None, :, :]
    if ref is not None:
        mp = Path(ref).with_name(Path(ref).stem + "_mask.png")
        if mp.exists():
            try:
                from PIL import Image as _MI
                M = np.asarray(_MI.open(mp).convert("L").resize((W, H))) > 127
                if M.sum() > 0.01 * H * W:
                    return M, B
            except Exception:
                pass
    fig = np.linalg.norm(R - B, axis=2) > 0.11
    fig &= (fig.sum(1, keepdims=True) > 3) & (fig.sum(0, keepdims=True) > 3)
    return fig, B


def _figure_top(fig):
    """The crown of the figure: the first row whose central strip holds figure,
    followed by a run of rows that also do. A vignetted backdrop marked the
    wall's top rows as figure, and a scientist's hair was read off the wall
    (2026-10-09)."""
    import numpy as np
    H, W = fig.shape
    strip = fig[:, int(W * 0.35):int(W * 0.65)].mean(1)
    for y in range(H - 25):
        if strip[y] > 0.04 and (strip[y:y + 25] > 0.02).all():
            return y
    return None


def photo_hat(ref: Path):
    """Whether the reference photo's figure wears a hat (CLIP on the head's crop); None if unsure."""
    import numpy as np
    import torch
    from PIL import Image
    try:
        im = Image.open(ref).convert("RGB"); R = np.asarray(im, dtype=np.float32) / 255.0
        fig, _ = _figure_mask(R, ref)
        ys = np.where(fig.any(1))[0]
        top, bot = int(ys[0]), int(ys[-1])
        _t = _figure_top(fig)
        if _t is not None:
            top = _t
        Hf = bot - top
        band = fig[top:top + int(0.16 * Hf)]
        xs = np.where(band.any(0))[0]
        cx, s = int((xs.min() + xs.max()) / 2), int(0.11 * Hf)
        crop = im.crop((max(0, cx - s), max(0, top - s // 4), cx + s, top + 2 * s))
        from transformers import CLIPModel, CLIPProcessor
        global _CLIPF
        if "_CLIPF" not in globals():
            _CLIPF = (CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to("cuda").eval(),
                      CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32"))
        cm, cp = _CLIPF
        with torch.no_grad():
            inp = cp(text=["a photo of a person wearing a hat", "a photo of a person's bare head with their hair showing"],
                     images=[crop], return_tensors="pt", padding=True).to("cuda")
            p = float(cm(**inp).logits_per_image.softmax(-1)[0, 0])
        print("PHOTOHAT %.2f" % p, flush=True)
        return True if p > 0.55 else (False if p < 0.45 else None)
    except Exception as e:
        print(f"[hdv] photo hat unsure: {type(e).__name__}: {e}")
        return None


def photo_hair(ref: Path) -> str:
    """The hair's tone from the top of the photo's figure, for the face prompt:
    a freely painted face gave a woman with a black bun a pale hairline (2026-10-08)."""
    import numpy as np
    from PIL import Image
    try:
        im = Image.open(ref).convert("RGB"); R = np.asarray(im, dtype=np.float32) / 255.0
        W, H = im.size; E = max(24, W // 16)
        fig, Bg = _figure_mask(R, ref)
        ys = np.where(fig.any(1))[0]
        top, bot = int(ys[0]), int(ys[-1])
        _t = _figure_top(fig)
        if _t is not None:
            top = _t
        Hf = bot - top
        # inside the hair: a band a little below the crown, the middle of the head's
        # width, and nothing near the backdrop's own colour (the anti-aliased rim
        # of a brown-haired scientist against a pale wall read as grey hair)
        y0, y1 = top + max(2, int(0.012 * Hf)), top + max(6, int(0.05 * Hf))
        sub, msk = R[y0:y1], fig[y0:y1]
        xs = np.where(msk.any(0))[0]
        if len(xs) < 4:
            return ""
        cx_, hw_ = (xs.min() + xs.max()) / 2, (xs.max() - xs.min()) / 2
        cols = np.abs(np.arange(sub.shape[1]) - cx_) < 0.45 * hw_
        far = np.linalg.norm(sub - Bg[y0:y1], axis=2) > 0.18
        band = sub[msk & cols[None, :] & far]
        if len(band) < 50:
            return ""
        l = float((band @ np.array([0.299, 0.587, 0.114])).mean())
        sat = float((band.max(1) - band.min(1)).mean())
        if l < 0.22:
            return "black hair"
        if l < 0.36:
            return "dark brown hair"
        if l > 0.62 and sat < 0.25:
            return "blonde hair" if band[:, 0].mean() > band[:, 2].mean() + 0.03 else "grey hair"
        return "brown hair"
    except Exception:
        return ""


def upgrade(anim: Path, strength=0.62, verbose=True) -> str:
    from app.game_export.generate import BLENDER_EXE
    kind = anim.stem[:-len("_anim")].replace("_", " ")
    ref = CACHE / (hashlib.md5(kind.lower().encode("utf-8")).hexdigest()[:12] + "_ref.png")
    from app.game_export.generate import guess_pattern as _gp
    noref = not ref.exists()
    if noref:
        # NO PHOTO, STILL A FACE (2026-10-09): an older person made before the
        # references were kept (a knight, a viking, a wizard) is painted like an
        # animal, from its own views and its own depth, its colour from its coat
        ref = Path(__file__).resolve().parents[1] / "scripts" / "_hd_noref.png"
        if not ref.exists():
            from PIL import Image as _I
            _I.new("RGB", (64, 64), (110, 110, 112)).save(ref)
    # a drawn hero stays drawn: the repaint asks for a photograph. AN ANIME HERO
    # STILL HAS A FACE (2026-10-09): the anime schoolgirl and explorer shipped
    # with blank faces. Their heads are drawn onto their own geometry in the
    # anime style, and their bodies repainted as anime too (below).
    anime = kind.split()[0] == "anime"
    if kind.split()[0] in ("toon", "clay", "blocky"):
        return "stylised, left as it is"
    # NO SKIN TO PAINT (2026-10-31): the skeleton was asked for "a real skeleton ... blonde hair,
    # natural skin texture, pores" and came back with a smeared face on its skull; and an
    # astronaut's closed visor came back with a web of lines painted across the glass
    if re.search(r"\b(skeleton|skull|robot|android|astronaut|spaceman|diver)\b", kind):
        return "no face to paint, left as it is"
    from app.game_export.generate import guess_pattern
    animal = guess_pattern(kind) == "quadruped"
    # the coated original, unless the character was made again since (a stale backup is another body)
    static = LIB / (anim.stem[:-len("_anim")] + ".glb")
    bk = BACKUP / anim.name
    fresh = bk.exists() and not (static.exists() and static.stat().st_mtime > bk.stat().st_mtime)
    coated = anim if HEADONLY else (bk if fresh else anim)
    if not fresh and bk.exists() and not HEADONLY:
        bk.unlink()
    tmp = Path(tempfile.mkdtemp(prefix="hdv_"))
    try:
        def render(src, prefix, views, flat=False):
            subprocess.run([str(BLENDER_EXE), "--background", "--python", str(RENDER), "--", str(src), str(tmp / prefix),
                            ",".join(views)] + (["flat"] if flat else []) + (["animal"] if animal else ["person"]),
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
            return (tmp / (prefix + ".json")).exists()

        plated = any(w in kind for w in ("robot", "knight", "astronaut", "android", "cyborg", "armor", "armour", "mech"))

        # the photo's figure (2026-10-13): a blotchy coat rejects its photo by
        # colour, so _hd_front.py fits the body to this outline instead; the
        # views pass ran without it and put the four rescued people back to
        # views-only paint
        _mask = ref.with_name(ref.stem + "_mask.png")
        if not noref and not animal and not _mask.exists():
            try:
                from PIL import Image as _MI
                from rembg import remove as _rm
                _rm(_MI.open(ref).convert("RGB")).split()[-1].point(lambda a: 255 if a > 128 else 0).convert("RGB").save(_mask)
            except Exception as _me:
                print(f"[hdv] no mask for {kind}: {type(_me).__name__}: {_me}")

        def project(src, dst, extras):
            extras = extras + ([] if (animal or plated) else ["--matte"]) + (["--mask", str(_mask)] if (not noref and not animal and _mask.exists()) else [])
            r = subprocess.run([str(BLENDER_EXE), "--background", "--python", str(FRONT), "--", str(src), str(ref), str(dst)] + extras,
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
            line = next((l for l in (r.stdout or "").splitlines() if l.startswith(("HDF ", "HDFAIL"))), None)
            if line is None:      # (2026-12-12) say why: "no result" hid a script that had died in Blender
                _why = [l for l in ((r.stderr or "") + "\n" + (r.stdout or "")).splitlines() if l.strip() and ("Error" in l or "error" in l or "Traceback" in l or "File " in l)]
                line = "HDFAIL no result" + ((": " + " | ".join(_why[-4:])[:400]) if _why else "")
            return line if (line.startswith("HDF ") and dst.exists()) else (line if not line.startswith("HDF ") else "HDFAIL no output")

        outfit = wardrobe(kind) if not animal else f"real {kind}"
        # EYES OPEN (2026-10-11): the keeper and the customer came out with
        # their eyes shut, as if asleep; it leads the negative, where it weighs
        neg_head = ("" if animal else "closed eyes, eyes closed, sleeping, looking down, ") +             (NEG_ANIMAL if animal else NEG) + ", deformed face, asymmetric eyes, extra eyes, two noses, double face"
        if anime:
            neg_head = ("photo, photograph, photorealistic, realistic skin, 3d render, text, letters, logo, blurry, "
                        "deformed face, asymmetric eyes, extra eyes, two noses, double face, blank face")
        # 1. the body: the photo on the front (a person's), repaints on every side,
        #    and nothing of the photo on the head, which is painted next
        if not HEADONLY and not render(coated, "v", list(VIEWS)):
            return "render failed"
        extras = []
        # AN ANIME BODY IS DRAWN SHARP (2026-10-10): left as it was made, the
        # schoolgirl's sailor tie was a pink glow on a blurred blouse. The body
        # is repainted too, as an anime illustration, lighter, so the design holds.
        for v, phrase in ({} if HEADONLY else VIEWS).items():
            if anime:
                prompt = (f"anime style full body character illustration of {outfit}, {phrase}, standing with arms out, "
                          f"clean cel shading, crisp line art, sharp clothing details, high quality anime illustration, plain grey backdrop")
                repaint(tmp / f"v_{v}.png", tmp / f"r_{v}.png", prompt, min(strength, 0.45),
                        neg="photo, photograph, photorealistic, realistic skin, 3d render, text, letters, logo, blurry, smudge, "
                            "smeared, glow, watercolour, extra limbs, extra arms, nude")
                extras += ["--extra", f"{tmp / f'r_{v}.png'}|{tmp / 'v.json'}|{v}"]
                continue
            if animal:
                prompt = (f"raw photograph, DSLR, of a {outfit}, {ANIMAL_VIEWS.get(v, phrase)}, whole animal standing, "
                          f"natural light, plain grey backdrop, sharp focus, detailed fur, natural colouring")
            else:
                prompt = (f"raw photograph, DSLR, of a real {outfit}, {phrase}, full body, standing with arms out, "
                          f"soft studio light, plain grey backdrop, sharp focus, detailed fabric texture, seams and folds")
                # THE BACK WEARS WHAT THE FRONT WEARS (2026-10-13): the repaint
                # keeps ~40% of what it is given, and a blotchy coat's back went
                # through as an orange-and-blue patchwork behind a clean photo
                # front. Each band of the render (head, torso, legs, feet) is
                # first moved to the colour of the same band of the photo's
                # figure, its variation calmed, never raised.
                if not noref and _mask.exists():
                    try:
                        _band_match(tmp / f"v_{v}.png", ref, _mask)
                    except Exception as _be:
                        print(f"[hdv] band match skipped ({type(_be).__name__}: {_be})")
            repaint(tmp / f"v_{v}.png", tmp / f"r_{v}.png", prompt, strength, neg=NEG_ANIMAL if animal else NEG)
            extras += ["--extra", f"{tmp / f'r_{v}.png'}|{tmp / 'v.json'}|{v}"]
        stage = tmp / "s0.glb"
        _trust = ["--trustviews"] if (not animal and not anime and not noref and _mask.exists()) else []
        line = project(coated, stage, ["--nophoto", "--nohead", "--fromtex"]) if HEADONLY else project(coated, stage, extras + _trust + (["--nophoto"] if (animal or noref or anime) else ["--nohead"])
                       + (["--bodyreplace"] if anime else []))
        if not line.startswith("HDF "):
            return line
        # 2. THE HEAD IN STEPS, EACH FROM THE LAST (2026-10-08). Repainted
        #    independently, the five head views came back as five slightly
        #    different people (a cap in one, another skin in the next), and
        #    blended they were mush. The front is painted first; the three-
        #    quarters are rendered from the front's result, so they already
        #    show this face and only their cheeks are new; the profiles last.
        #    Rendered flat, so no light is painted in once per step.
        steps = [(["head_front"], HEAD_STRENGTH), (["head_left34", "head_right34"], 0.36), (["head_left", "head_right"], 0.36)]
        # THE HAIR IS ASKED FOR ON EVERY SIDE, AND NEVER UNDER A HAT (2026-10-31). The eye review
        # of the library repaint: the colour read off the photo's crown is the hat's on a hat-wearer
        # (the sheriff, the wizard, the outlaw all "black hair"), and the brim came back painted as
        # hair; and the side views never named the hair, so the archer's came back bald
        _hat_on = bool(re.search(r"\b(hat|cap|helmet|hood|turban|bandana|beanie|visor|beret|bonnet|tricorn|tricorne)s?\b", outfit.lower()))
        # THE PHOTO DECIDES (2026-11-17): the pirate captain's wardrobe names a tricorn,
        # his photo came back bareheaded with black hair, and with no hair asked for
        # his side views painted it grey
        if _hat_on and not (animal or noref or anime) and photo_hat(ref) is False:
            _hat_on = False
        hair = "" if (animal or noref or anime or _hat_on) else photo_hair(ref)
        for si, (views, st) in enumerate(steps):
            pre = f"h{si}"
            if not render(stage, pre, views + ([v + "_depth" for v in views] if si == 0 else []), flat=(si > 0)):
                break
            ex = []
            if si == 0 and os.environ.get("FS_HDV_DEPTHFACE", "1") == "1":
                v = views[0]
                if animal:
                    prompt = (f"close-up photograph of the head of a {outfit}, head seen from the front, detailed fur, "
                              f"clear bright eyes, sharp focus, natural light, plain grey backdrop")
                    import numpy as _np
                    from PIL import Image as _I
                    _a = _np.asarray(_I.open(tmp / f"{pre}_{v}.png").convert("RGB"), dtype=_np.float32)
                    _m, _ = _figure_mask(_a / 255.0)       # the backdrop is vignetted, not one grey
                    cref = (_a[_m].mean(0), _a[_m].std(0)) if _m.sum() > 1000 else None
                else:
                    prompt = (f"close-up portrait photograph of a real {outfit}, eyes open looking straight at the camera, {hair + ', ' if hair else ''}natural skin texture, pores, "
                              f"clear detailed eyes, sharp focus, 85mm, soft even studio light, plain grey backdrop")
                    if anime:
                        # HER OWN HAIR (2026-10-10): matched to skin, a dark-haired
                        # schoolgirl's head came back grey-haired with magenta streaks.
                        # The hair colour is read off her own head and asked for; the
                        # drawing keeps its own palette, unmatched.
                        _hat = any(w in outfit.lower() for w in ("hat", "cap", "helmet", "hood", "turban", "bandana", "beanie"))
                        hc = "" if _hat else _hair_name(tmp / f"{pre}_{v}.png")      # a hat's crown is not hair
                        hair_rgb = None if _hat else _crown_rgb(_np_load(tmp / f"{pre}_{v}.png"))
                        if hc in ("black", "dark brown", "brown", "dark grey", "auburn"):
                            neg_head = neg_head + ", white hair, silver hair, grey hair, light hair, purple tint, pink tint"
                        prompt = (f"anime style character portrait of {outfit}, {hc + ' hair, ' if hc else ''}facing the camera, "
                                  f"big expressive detailed eyes, small nose, clean cel shading, crisp line art, "
                                  f"high quality anime illustration, plain grey backdrop")
                    if anime:
                        cref = None
                    elif noref:
                        import numpy as _np
                        from PIL import Image as _I
                        _a = _np.asarray(_I.open(tmp / f"{pre}_{v}.png").convert("RGB"), dtype=_np.float32).reshape(-1, 3)
                        r_, g_, b_ = _a[:, 0], _a[:, 1], _a[:, 2]
                        _sk = (r_ > g_) & (g_ >= b_ * 0.9) & (r_ - b_ > 12) & (r_ - b_ < 120) & (r_ > 50) & ((r_ - g_) < 70)
                        cref = (_a[_sk].mean(0), _a[_sk].std(0)) if _sk.sum() > 800 else None
                    else:
                        cref = photo_head_colour(ref)
                if depth_face(tmp / f"{pre}_{v}_depth.png", tmp / f"r_{v}.png", prompt, neg_head, cref,
                              skin_wanted=not (animal or anime), style="anime" if anime else "photo",
                              # an animal's round, flat-faced head read as a drawing's guide
                              # circles at 0.7 (a grizzly, 2026-10-09); at 0.5 it is fur
                              cn_scale=0.5 if animal else 0.7,
                              hair_rgb=hair_rgb if anime else None):
                    ex += ["--extra", f"{tmp / f'r_{v}.png'}|{tmp / (pre + '.json')}|{v}"]
                nxt = tmp / f"s{si + 1}.glb"
                if ex and project(stage, nxt, ex + ["--keepuv", "--nophoto"]).startswith("HDF "):
                    stage = nxt
                continue
            for v in views:
                phrase = HEAD_VIEWS[v]
                if animal:
                    prompt = (f"close-up photograph of the head of a {outfit}, {ANIMAL_VIEWS.get(v, phrase)}, detailed fur, "
                              f"clear bright eyes, sharp focus, natural light, plain grey backdrop")
                elif anime:
                    prompt = (f"anime style character portrait of {outfit}, {phrase}, expressive detailed eyes, clean cel shading, "
                              f"crisp line art, high quality anime illustration, plain grey backdrop")
                else:
                    prompt = (f"close-up portrait photograph of a real {outfit}, {phrase}, {hair + ', ' if hair else ''}natural skin texture, pores, "
                              f"clear detailed eyes, sharp focus, 85mm, soft even studio light, plain grey backdrop")
                repaint(tmp / f"{pre}_{v}.png", tmp / f"r_{v}.png", prompt, st, neg=neg_head)
                ex += ["--extra", f"{tmp / f'r_{v}.png'}|{tmp / (pre + '.json')}|{v}"]
            nxt = tmp / f"s{si + 1}.glb"
            fd = []
            try:
                fdir = json.loads((tmp / "h0.json").read_text())["views"]["head_front"]["dir"]
                fd = ["--frontdir", ",".join("%.6f" % x for x in fdir)]
            except Exception:
                pass
            if project(stage, nxt, ex + ["--keepuv", "--nophoto"] + fd).startswith("HDF "):
                stage = nxt
        out = anim.with_name(anim.stem + "_hdvtmp.glb")
        shutil.copy2(str(stage), str(out))
        BACKUP.mkdir(parents=True, exist_ok=True)
        if not (BACKUP / anim.name).exists():
            shutil.copy2(anim, BACKUP / anim.name)
        shutil.move(str(out), str(anim))
        # A HOLE IS NOT PAINT (2026-12-09): the botanist's olive cheek and brow survived every repaint
        # because the head's shell was punctured there and the patch was the inside of the back of
        # his skull. Whatever was painted, the face is closed before it ships (tools/face_plug.py).
        if os.environ.get("FS_FACE_PLUG", "1") != "0":
            try:
                if str(Path(__file__).resolve().parent) not in sys.path:
                    sys.path.insert(0, str(Path(__file__).resolve().parent))
                import face_plug as _fpl
                if _fpl.plug(anim, verbose=False):
                    line += " +plugged"
            except Exception as e:
                print(f"[hdv] face plug skipped: {type(e).__name__}: {e}", flush=True)
        keep = BK / "renders" / "_hd_views" / anim.stem
        keep.mkdir(parents=True, exist_ok=True)
        for f in tmp.glob("r_*.png"):
            shutil.copy2(f, keep / f.name)
        return line + " +views"
    finally:
        if os.environ.get("FS_HDV_KEEP") == "1":
            print("HDV kept", tmp, flush=True)
        else:
            shutil.rmtree(tmp, ignore_errors=True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    st = float(sys.argv[sys.argv.index("--strength") + 1]) if "--strength" in sys.argv else 0.62
    if "--strength" in sys.argv:
        args = [a for a in args if a != sys.argv[sys.argv.index("--strength") + 1]]
    files = [LIB / f"{a.replace(' ', '_')}_anim.glb" for a in args] if args else sorted(
        f for f in LIB.glob("*_anim.glb") if (BACKUP / f.name).exists())
    for f in files:
        if not f.exists():
            print(f"{f.name}: missing", flush=True); continue
        try:
            print(f"{f.name}: {upgrade(f, st)}", flush=True)
        except Exception as e:
            print(f"{f.name}: error {type(e).__name__}: {e}", flush=True)


if __name__ == "__main__":
    main()
