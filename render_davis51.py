# -*- coding: utf-8 -*-
"""Style « 3D ép. 12 » (17/11/2026, Azzedine Ounahi) — retour au moteur 3D plein écran (décor + caméra), personnage SILHOUETTE LUMINEUSE.
Ancien en-tête : Style « essai » (12/11/2026, Antoine Semenyo — épisode 9) : parking de centre d entraînement sous la pluie, voiture du père, rue de briques,
campagne dans la brume, route des prêts, stades génériques + moteur 3D (render_3d.py). Aucun nom de club, logo, écusson, drapeau ni trophée réel à l écran.
Usage : python3 render_essai.py timing_voix.json video_brut.mp4 [t_from t_to every]"""

JT = {}
import json, math, subprocess, sys, time
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
BOLD = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
BG = (5, 11, 18); NIGHT = (9, 20, 34); PITCH = (12, 52, 34); PITCH2 = (15, 62, 40); LINE = (205, 230, 215)
ORANGE = (255, 138, 22); GREEN = (0, 178, 104); WHITE = (246, 246, 240); RED = (232, 52, 44); GOLD = (246, 192, 60)
GREY = (120, 134, 142); DARK = (32, 44, 54); BLUE = (40, 110, 230); SIL = (10, 12, 16)

TJ = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "timing_voix.json"))
K = TJ["K"]; MK = TJ.get("marks", {}); SCN = TJ["scenes"]
SC = {s["type"]: s["start"] for s in SCN}
END = TJ["duration"]

_F = {}
def F(path, size):
    k = (path, int(size))
    if k not in _F: _F[k] = ImageFont.truetype(path, int(size))
    return _F[k]

def ease(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def eout(x): x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3
def lerp(a, b, u): return a + (b - a) * u
def mix(c1, c2, u): return tuple(int(lerp(a, b, u)) for a, b in zip(c1, c2))

def text(d, xy, s, size, col, font=BOLD, anchor="mm", stroke=0, scol=(0, 0, 0)):
    d.text(xy, s, font=F(font, size), fill=col, anchor=anchor, stroke_width=stroke, stroke_fill=scol)

def fit(s, size, maxw, font=BOLD):
    d = ImageDraw.Draw(Image.new("L", (4, 4)))
    while size > 20 and d.textlength(s, font=F(font, size)) > maxw: size -= 2
    return size

def typew(s, k, cps=26):
    if k <= 0: return ""
    return s[:int(k * cps) + 1]

def stamp(img, s, center, size, angle, k, col=RED, dur=0.14, box=True, font=BOLD):
    if k <= 0: return 0.0
    size = fit(s, size, 900, font)
    f = F(font, size)
    dd = ImageDraw.Draw(Image.new("L", (4, 4)))
    l, t, r, b = dd.textbbox((0, 0), s, font=f)
    pad = int(size * 0.28); w, h = r - l + 2 * pad, b - t + 2 * pad
    L = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    if box: d.rounded_rectangle((10, 10, 10 + w, 10 + h), int(size * 0.12), outline=col + (255,), width=max(4, size // 14))
    d.text((10 + pad - l, 10 + pad - t), s, font=f, fill=col + (255,))
    a = np.asarray(L).copy()
    rng = np.random.default_rng(len(s) * 31 + size)
    a[..., 3] = (a[..., 3] * (rng.random(a.shape[:2]) > 0.1)).astype(np.uint8)
    L = Image.fromarray(a).rotate(angle, resample=Image.BICUBIC, expand=True)
    sc = 1.0 + 0.8 * (1 - eout(k / dur)); al = min(1.0, k / (dur * 0.6))
    if sc != 1.0: L = L.resize((int(L.width * sc), int(L.height * sc)), Image.BICUBIC)
    if al < 1:
        a = np.asarray(L).copy(); a[..., 3] = (a[..., 3] * al).astype(np.uint8); L = Image.fromarray(a)
    img.alpha_composite(L, (int(center[0] - L.width / 2), int(center[1] - L.height / 2)))
    return max(0.0, 1 - k / 0.25)

def _dir(a): a = math.radians(a); return (math.sin(a), math.cos(a))

POSES = {
    "stand": dict(t=0, la=(-12, 6), ra=(12, -6), ll=(-5, 0), rl=(5, 0)),
    "up":    dict(t=0, la=(-160, 10), ra=(160, -10), ll=(-8, 0), rl=(8, 0)),
    "kneel": dict(t=12, la=(-20, 40), ra=(30, -50), ll=(-80, 95), rl=(15, -10)),
    "lie":   dict(t=0, la=(-30, 20), ra=(40, -60), ll=(-8, 30), rl=(10, -70)),
    "kick":  dict(t=-10, la=(-70, 10), ra=(60, -10), ll=(-10, 5), rl=(70, -25)),
    "head":  dict(t=-25, la=(-60, -40), ra=(60, 40), ll=(-15, 30), rl=(20, -20)),
}
def run_pose(ph):
    s = math.sin(ph)
    return dict(t=8, la=(-35 * s, 60), ra=(35 * s, -60), ll=(30 * s, max(0, -50 * s)), rl=(-30 * s, max(0, 50 * s)))

def blend_pose(a, b, u):
    out = {}
    for k in a:
        if k == "t": out[k] = lerp(a[k], b[k], u)
        else: out[k] = (lerp(a[k][0], b[k][0], u), lerp(a[k][1], b[k][1], u))
    return out

def ball(d, x, y, r, col=WHITE, rot=0.0, w=None):
    w = w or max(3, int(r / 7))
    d.ellipse((x - r, y - r, x + r, y + r), fill=(20, 24, 28), outline=col, width=w)
    pts = [(x + 0.42 * r * math.cos(rot + i * 2 * math.pi / 5), y + 0.42 * r * math.sin(rot + i * 2 * math.pi / 5)) for i in range(5)]
    d.polygon(pts, fill=col)
    for px, py in pts:
        ang = math.atan2(py - y, px - x)
        d.line((px, py, x + r * math.cos(ang), y + r * math.sin(ang)), fill=col, width=max(2, w - 1))

def burst(d, x, y, k, n=16, r=160, col=ORANGE, seed=0, w=7):
    if k <= 0 or k > 0.7: return
    rng = np.random.default_rng(seed); e = eout(k / 0.5); a = 1 - k / 0.7
    for i in range(n):
        ang = 2 * math.pi * i / n + rng.uniform(-0.2, 0.2)
        r0, r1 = r * 0.3 * e, r * (0.6 + 0.6 * rng.random()) * e
        d.line((x + r0 * math.cos(ang), y + r0 * math.sin(ang), x + r1 * math.cos(ang), y + r1 * math.sin(ang)), fill=mix(BG, col, a), width=w)

def badge(d, x, y, s, k, col=ORANGE, r=110, tcol=BG):
    if k <= 0: return
    sc = 1 + 0.5 * (1 - eout(k / 0.18)); rr = r * sc
    d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=col)
    text(d, (x, y), s, fit(s, int(0.62 * rr), 1.7 * rr), tcol, BOLD)

def label(d, y, s, k, size=78, col=WHITE, sub=None, subcol=ORANGE):
    if k <= 0: return
    yy = y - 30 * (1 - eout(k / 0.3))
    text(d, (W / 2, yy), typew(s, k, 30), fit(s, size, 980), col, BOLD, stroke=5, scol=BG)
    if sub and k > 0.25: text(d, (W / 2, yy + size * 0.95), sub, fit(sub, 40, 960, MONO), subcol, MONO)

def M(name, default=None):
    return MK.get(name, default)

# --------------------------------------------------------------- personnage « athlète » (dessin détaillé, sans visage, générique)
SKIN = (112, 72, 50); SKIN_D = (84, 52, 36); HAIR = (18, 14, 12); BOOT = (24, 24, 30); RIM = (225, 238, 255)
SS = 2  # sur-échantillonnage (anti-crénelage)

def _tap(d, p, q, w1, w2, col, caps=True):
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    d.polygon([(p[0] + nx * w1 / 2, p[1] + ny * w1 / 2), (q[0] + nx * w2 / 2, q[1] + ny * w2 / 2),
               (q[0] - nx * w2 / 2, q[1] - ny * w2 / 2), (p[0] - nx * w1 / 2, p[1] - ny * w1 / 2)], fill=col)
    if caps:
        d.ellipse((p[0] - w1 / 2, p[1] - w1 / 2, p[0] + w1 / 2, p[1] + w1 / 2), fill=col)
        d.ellipse((q[0] - w2 / 2, q[1] - w2 / 2, q[0] + w2 / 2, q[1] + w2 / 2), fill=col)

def _pt(a, b, u): return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)

def player(img, x, y, s, pose, rot=0.0, alpha=1.0, num="", jersey=(20, 170, 110), glow=1.0, shorts=None, sock=None, facing=1, legs=None, sleeves=None, beanie=None, **kw):
    """Athlète stylisé détaillé (membres effilés, maillot ombré, short, chaussettes, crampons, cheveux), sans visage.
    (x, y) = pieds au sol ; hauteur ≈ 1.45·s."""
    if isinstance(pose, str): pose = POSES[pose]
    shorts = shorts or (236, 236, 240); sock = sock or jersey
    S = s * SS
    L = Image.new("RGBA", (int(3.2 * S), int(3.4 * S)), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    ox, oy = 1.6 * S, 1.75 * S
    hip = (ox, oy)
    td = _dir(180 + pose["t"]); neck = (hip[0] + td[0] * 0.5 * S, hip[1] + td[1] * 0.5 * S)
    head = (neck[0] + td[0] * 0.17 * S, neck[1] + td[1] * 0.17 * S)
    def limb(root, a1, a2, l1, l2):
        d1 = _dir(a1 + pose["t"] * 0.3); j = (root[0] + d1[0] * l1 * S, root[1] + d1[1] * l1 * S)
        d2 = _dir(a1 + a2 + pose["t"] * 0.3); e = (j[0] + d2[0] * l2 * S, j[1] + d2[1] * l2 * S)
        return j, e
    sh = (neck[0] - td[0] * 0.03 * S, neck[1] - td[1] * 0.03 * S)
    perp = (-td[1], td[0])
    shL = (sh[0] - perp[0] * 0.12 * S, sh[1] - perp[1] * 0.12 * S); shR = (sh[0] + perp[0] * 0.12 * S, sh[1] + perp[1] * 0.12 * S)
    hpL = (hip[0] - perp[0] * 0.07 * S, hip[1] - perp[1] * 0.07 * S); hpR = (hip[0] + perp[0] * 0.07 * S, hip[1] + perp[1] * 0.07 * S)
    la = limb(shL, *pose["la"], 0.26, 0.25); ra = limb(shR, *pose["ra"], 0.26, 0.25)
    ll = limb(hpL, *pose["ll"], 0.37, 0.36); rl = limb(hpR, *pose["rl"], 0.37, 0.36)
    jd = mix(jersey, (0, 0, 0), 0.32); jl = mix(jersey, (255, 255, 255), 0.18)
    def leg(root, lg, back):
        k, f = lg; sk = (mix(legs, (0, 0, 0), 0.3) if back else legs) if legs else (SKIN_D if back else SKIN)
        _tap(d, root, k, 0.15 * S, 0.11 * S, sk)
        _tap(d, k, f, 0.11 * S, 0.07 * S, sk)
        _tap(d, _pt(k, f, 0.35), f, 0.105 * S, 0.08 * S, mix(sock, (0, 0, 0), 0.25) if back else sock)
        dd = _pt(k, f, 0.5); d.line((dd[0] - 0.05 * S, dd[1], dd[0] + 0.05 * S, dd[1]), fill=(250, 250, 250), width=max(2, int(0.018 * S)))
        cx, cy = f[0] - k[0], f[1] - k[1]; Lc = math.hypot(cx, cy) or 1
        fx, fy = (-cy / Lc * facing, cx / Lc * facing)   # direction du pied
        if fy > 0.5: fx, fy = facing, 0.0
        toe = (f[0] + fx * 0.16 * S, f[1] + fy * 0.16 * S + 0.02 * S)
        _tap(d, (f[0] - fx * 0.03 * S, f[1] + 0.01 * S), toe, 0.085 * S, 0.06 * S, BOOT)
        d.line((f[0] - fx * 0.02 * S, f[1] + 0.045 * S, toe[0], toe[1] + 0.02 * S), fill=(200, 200, 205), width=max(2, int(0.012 * S)))
    def arm(root, am, back):
        e, h = am; sk0 = SKIN_D if back else SKIN; sk = (mix(sleeves, (0, 0, 0), 0.3) if back else sleeves) if sleeves else sk0
        _tap(d, root, e, 0.095 * S, 0.075 * S, sk)
        _tap(d, e, h, 0.075 * S, 0.06 * S, sk)
        gc = globals().get('GLOVE'); gr = 0.065 if gc else 0.045
        d.ellipse((h[0] - gr * S, h[1] - gr * S, h[0] + gr * S, h[1] + gr * S), fill=gc or sk0)
        _tap(d, _pt(root, e, -0.12), _pt(root, e, 0.45), 0.115 * S, 0.1 * S, jd if back else jersey, caps=False)
    # arrière-plan : bras et jambe du fond
    arm(shR, ra, True); leg(hpR, rl, True)
    # short (haut des cuisses + bassin)
    for root, lg in ((hpR, rl), (hpL, ll)):
        _tap(d, root, _pt(root, lg[0], 0.42), 0.19 * S, 0.165 * S, shorts if lg is ll else mix(shorts, (0, 0, 0), 0.18))
    d.ellipse((hip[0] - 0.15 * S, hip[1] - 0.08 * S, hip[0] + 0.15 * S, hip[1] + 0.08 * S), fill=shorts)
    leg(hpL, ll, False)
    for root, lg in ((hpL, ll),):
        _tap(d, root, _pt(root, lg[0], 0.42), 0.19 * S, 0.165 * S, shorts)
    # torse (maillot ombré)
    w1, w2 = 0.14 * S, 0.17 * S
    A = (hip[0] + perp[0] * w1, hip[1] + perp[1] * w1); B = (hip[0] - perp[0] * w1, hip[1] - perp[1] * w1)
    C = (sh[0] - perp[0] * w2, sh[1] - perp[1] * w2); D = (sh[0] + perp[0] * w2, sh[1] + perp[1] * w2)
    d.polygon([A, B, C, D], fill=jersey)
    mid_h = hip; mid_s = sh
    d.polygon([mid_h, B, C, mid_s], fill=jd)
    d.polygon([_pt(A, D, 0.15), _pt(mid_h, mid_s, 0.15), _pt(mid_h, mid_s, 0.85), _pt(A, D, 0.85)], fill=jl)
    d.line((A, B), fill=jd, width=max(2, int(0.03 * S)))
    # cou, tête, cheveux
    _tap(d, neck, _pt(neck, head, 0.6), 0.075 * S, 0.07 * S, SKIN_D)
    cv = _pt(sh, neck, 0.2); d.polygon([(cv[0] + perp[0] * 0.07 * S, cv[1] + perp[1] * 0.07 * S), (cv[0] - perp[0] * 0.07 * S, cv[1] - perp[1] * 0.07 * S),
                                         (cv[0] - td[0] * 0.07 * S, cv[1] - td[1] * 0.07 * S)], fill=jd)
    rx, ry = 0.095 * S, 0.115 * S
    d.ellipse((head[0] - rx, head[1] - ry, head[0] + rx, head[1] + ry), fill=SKIN)
    d.pieslice((head[0] - rx * 1.04, head[1] - ry * 1.08, head[0] + rx * 1.04, head[1] + ry * 0.7), 180 + pose["t"] - 15, 360 + pose["t"] + 15, fill=HAIR)
    if beanie:
        d.ellipse((head[0] - rx, head[1] - ry, head[0] + rx, head[1] + ry), fill=SKIN)
        hc = (head[0] + td[0] * ry * 0.42, head[1] + td[1] * ry * 0.42)
        d.pieslice((hc[0] - rx * 1.2, hc[1] - ry * 0.95, hc[0] + rx * 1.2, hc[1] + ry * 0.95), 180 + pose["t"], 360 + pose["t"], fill=beanie)
        _tap(d, (hc[0] - perp[0] * rx * 1.14, hc[1] - perp[1] * rx * 1.14), (hc[0] + perp[0] * rx * 1.14, hc[1] + perp[1] * rx * 1.14), 0.05 * S, 0.05 * S, mix(beanie, (255, 255, 255), 0.6))
        pc = (head[0] + td[0] * ry * 1.42, head[1] + td[1] * ry * 1.42)
        d.ellipse((pc[0] - 0.042 * S, pc[1] - 0.042 * S, pc[0] + 0.042 * S, pc[1] + 0.042 * S), fill=(250, 250, 250))
    d.ellipse((head[0] - rx * 0.2 + facing * rx * 0.55, head[1] - ry * 0.05, head[0] + rx * 0.2 + facing * rx * 0.55, head[1] + ry * 0.35), fill=SKIN_D)
    # bras de devant
    arm(shL, la, False)
    # réduction + liseré lumineux
    L = L.resize((L.width // SS, L.height // SS), Image.LANCZOS)
    ox, oy = ox / SS, oy / SS
    if glow > 0:
        a = L.getchannel("A").filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.5))
        R = Image.new("RGBA", L.size, RIM + (0,)); R.putalpha(a.point(lambda v: int(v * 0.85 * min(1, glow))))
        R.alpha_composite(L); L = R
    if rot: L = L.rotate(rot, resample=Image.BICUBIC, center=(ox, oy))
    if alpha < 1:
        aa = np.asarray(L).copy(); aa[..., 3] = (aa[..., 3] * alpha).astype(np.uint8); L = Image.fromarray(aa)
    drop = 0.6 * s * abs(math.sin(math.radians(rot)))
    JT.clear(); JT.update({kk: (x - ox + p[0] / SS, y - oy - 0.73 * s + drop + p[1] / SS) for kk, p in (("head", head), ("lh", la[1]), ("rh", ra[1]), ("le", la[0]), ("ls", shL), ("hip", hip))})
    img.alpha_composite(L, (int(x - ox), int(y - oy - 0.73 * s + drop)))









# =============================================================== style « cage » (11/11/2026, Nicolas Pépé — épisode 8, moteur 3D)
# Terrain synthétique de quartier à Paris sous un MÉTRO AÉRIEN générique (viaduc en fer, rame claire sans logo), immeubles en pierre
# avec balcons, toits en zinc ; crépuscule / nuit / aube dorée. Héros « athlète » : d'abord GARDIEN (maillot citron, gants) dans la cage,
# plonge, retire ses gants, sort de la cage et sprinte en profondeur. Stades génériques (amateur, nuit, grand stade, Afrique au couchant).
# Aucun nom de club, logo, écusson, drapeau, monument ni trophée réel à l'écran.
BG = (10, 12, 28)
ORANGE = (255, 150, 30); ACC = ORANGE; ICE = (176, 212, 255); AMBER = (255, 200, 110)
HOR = 880; FEET = 1440
JER = (40, 110, 230); NAVY = (236, 238, 244); GKJ = (206, 232, 54); GLOVE = None
SNOW_SH = (36, 92, 52)
GSH = (34, 92, 48)
GZ = 2.2; GOALY = HOR + (FEET - HOR) / GZ    # profondeur de la cage du quartier

POSES["shy"] = dict(t=-14, la=(-6, 18), ra=(6, -18), ll=(-4, 0), rl=(4, 0))
POSES["sad"] = dict(t=-26, la=(-14, 30), ra=(14, -30), ll=(-6, 4), rl=(6, -4))
POSES["wide"] = dict(t=0, la=(-100, -10), ra=(100, 10), ll=(-20, 6), rl=(20, -6))
POSES["point"] = dict(t=4, la=(-150, -10), ra=(30, -40), ll=(-12, 4), rl=(12, -4))
POSES["fist"] = dict(t=-4, la=(-172, -6), ra=(25, -70), ll=(-14, 4), rl=(14, -4))
POSES["shout"] = dict(t=9, la=(-118, -22), ra=(118, 22), ll=(-24, 6), rl=(24, -6))
POSES["ready"] = dict(t=14, la=(-62, 34), ra=(62, -34), ll=(-22, 16), rl=(22, -16))
POSES["glovesoff"] = dict(t=6, la=(-40, 110), ra=(40, -110), ll=(-6, 0), rl=(6, 0))
POSES["sprint"] = dict(t=22, la=(-60, 80), ra=(60, -80), ll=(-50, 70), rl=(45, -10))

def P(img, x, y, s, pose, winter=False, gk=False, **kw):
    global GLOVE
    kw.setdefault("num", "")
    if gk:
        kw.setdefault("jersey", GKJ); kw.setdefault("shorts", (30, 34, 44)); kw.setdefault("sock", GKJ); kw.setdefault("sleeves", GKJ)
        GLOVE = (246, 246, 246)
    else:
        kw.setdefault("jersey", JER); kw.setdefault("shorts", NAVY); kw.setdefault("sock", JER)
    try:
        player(img, x, y, s * 1.25, pose, **kw)
    finally:
        GLOVE = None

def shadow(d, x, y, s, col=GSH):
    s = s * 1.25; d.ellipse((x - 0.36 * s, y - 0.05 * s, x + 0.36 * s, y + 0.06 * s), fill=col)

def pop(k, base, amp=0.3, dur=0.2): return int(base * (1 + amp * (1 - eout(max(0, k) / dur))))
def kM(tg, name): return tg - M(name, 99) + 0.1

def TX(d, y, s, size, col, k=None, amp=0.14, maxw=940, stroke=7, x=None):
    sz = fit(s, size, maxw)
    if k is not None:
        if k <= 0: return
        sz = pop(k, sz, amp)
    text(d, (W / 2 if x is None else x, y), s, sz, col, BOLD, stroke=stroke, scol=BG)

def _grad(d, y0, y1, c0, c1, p=1.0):
    for y in range(y0, y1):
        d.line((0, y, W, y), fill=mix(c0, c1, ((y - y0) / max(1, y1 - y0 - 1)) ** p))

def proj(xw, z): return (W / 2 + (xw - W / 2) / z, HOR + (FEET - HOR) / z)

def goal(d, cx, by, s=1.0, col=(246, 246, 246)):
    w, h = 820 * s, 330 * s
    for i in range(0, 15):
        x = cx - w / 2 + i * w / 14; d.line((x, by - h, x + (x - cx) * 0.08, by - 20 * s), fill=(200, 206, 214), width=2)
    for j in range(0, 8):
        y = by - h + j * h / 7; d.line((cx - w / 2, y, cx + w / 2, y), fill=(200, 206, 214), width=2)
    t = max(6, int(14 * s))
    d.line((cx - w / 2, by, cx - w / 2, by - h, cx + w / 2, by - h, cx + w / 2, by), fill=col, width=t)

PPAL = {
    "dusk":  dict(sky0=(44, 38, 96), sky1=(255, 142, 96), roof=(66, 62, 96), stone=(196, 164, 150), win=(255, 196, 110), lit=0.55,
                  iron=(36, 32, 52), t0=(52, 128, 66), t1=(28, 86, 46), light=0.0),
    "night": dict(sky0=(6, 10, 28), sky1=(34, 46, 92), roof=(22, 28, 52), stone=(84, 88, 118), win=(255, 206, 120), lit=0.75,
                  iron=(16, 18, 30), t0=(30, 92, 52), t1=(14, 54, 32), light=0.0),
    "gold":  dict(sky0=(70, 84, 168), sky1=(255, 206, 126), roof=(128, 106, 128), stone=(236, 206, 170), win=(255, 226, 170), lit=0.3,
                  iron=(70, 54, 64), t0=(92, 166, 70), t1=(44, 110, 50), light=1.0),
}

def make_paris(mode, pitch=True):
    p = PPAL[mode]
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR + 1, p["sky0"], p["sky1"], 1.25)
    rng = np.random.default_rng(42)
    if mode == "night":
        for _ in range(70):
            x, y, r = rng.uniform(0, W), rng.uniform(0, 420), rng.uniform(1, 2.6); d.ellipse((x - r, y - r, x + r, y + r), fill=(220, 226, 255))
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
    if mode != "night":
        cy = 560 if mode == "dusk" else 600
        dl.ellipse((W / 2 - 260, cy - 260, W / 2 + 260, cy + 260), fill=(255, 214, 150, 150))
        img.alpha_composite(L.filter(ImageFilter.GaussianBlur(60))); d = ImageDraw.Draw(img)
        d.ellipse((W / 2 - 80, cy - 80, W / 2 + 80, cy + 80), fill=(255, 226, 170) if mode == "gold" else (255, 190, 120))
    # toits lointains en zinc (mansardes, cheminées)
    x = -20
    while x < W:
        w = rng.uniform(90, 170); top = rng.uniform(560, 650)
        d.polygon([(x, 760), (x, top + 20), (x + 14, top), (x + w - 14, top), (x + w, top + 20), (x + w, 760)], fill=p["roof"])
        for cx in np.arange(x + 16, x + w - 20, 34):
            d.rectangle((cx, top - 22, cx + 12, top), fill=mix(p["roof"], (0, 0, 0), 0.25))
            if rng.random() < p["lit"]: d.rectangle((cx - 2, top + 26, cx + 12, top + 40), fill=p["win"])
        x += w + rng.uniform(-6, 10)
    # immeubles en pierre (gauche et droite) : balcons filants, fenêtres, toit en zinc
    for (x0, x1, top) in ((-30, 250, 150), (830, 1110, 190)):
        stone = p["stone"]
        d.rectangle((x0, top, x1, HOR + 30), fill=stone)
        d.polygon([(x0 - 10, top), (x0 + 20, top - 90), (x1 - 20, top - 90), (x1 + 10, top)], fill=p["roof"])
        for fx in np.arange(x0 + 40, x1 - 40, 70):
            d.rectangle((fx, top - 70, fx + 30, top - 20), fill=mix(p["roof"], (255, 255, 255), 0.15))
        for row, fy in enumerate(range(top + 40, HOR - 40, 120)):
            for fx in np.arange(x0 + 30, x1 - 40, 70):
                on = rng.random() < p["lit"]
                d.rectangle((fx, fy, fx + 38, fy + 74), fill=p["win"] if on else mix(stone, (20, 24, 40), 0.6))
                d.line((fx + 19, fy, fx + 19, fy + 74), fill=mix(stone, (0, 0, 0), 0.3), width=2)
            if row in (1, 4):   # balcon filant en fer
                by = fy + 78
                d.rectangle((x0, by, x1, by + 6), fill=mix(stone, (0, 0, 0), 0.35))
                d.line((x0, by - 26, x1, by - 26), fill=(20, 20, 26), width=4)
                for bx in range(int(x0), int(x1), 12): d.line((bx, by - 26, bx, by), fill=(20, 20, 26), width=2)
            d.line((x0, fy + 98, x1, fy + 98), fill=mix(stone, (255, 255, 255), 0.18), width=3)
    # viaduc du métro aérien (fer riveté, piliers, arches)
    iron = p["iron"]
    d.rectangle((0, 640, W, 684), fill=iron); d.line((0, 640, W, 640), fill=mix(iron, (255, 255, 255), 0.25), width=4)
    for rx in range(0, W, 26): d.ellipse((rx + 8, 658, rx + 14, 664), fill=mix(iron, (255, 255, 255), 0.2))
    for px in range(60, W + 1, 320):
        d.rectangle((px - 18, 684, px + 18, HOR - 6), fill=iron)
        d.rectangle((px - 28, HOR - 26, px + 28, HOR - 6), fill=mix(iron, (0, 0, 0), 0.2))
    for px in range(60, W - 1, 320):
        d.arc((px + 18, 650, px + 302, 860), 180, 360, fill=iron, width=14)
    # grillage haut derrière le terrain
    if pitch:
        for x in range(-10, W + 10, 22): d.line((x, 742, x + 10, HOR), fill=mix(iron, (180, 190, 200), 0.35), width=1)
        for y in range(742, HOR, 22): d.line((0, y, W, y), fill=mix(iron, (180, 190, 200), 0.3), width=1)
        for x in range(0, W + 1, 180): d.rectangle((x - 5, 730, x + 5, HOR), fill=mix(iron, (200, 200, 210), 0.4))
        # pelouse synthétique en bandes + lignes en perspective
        y = HOR; bh = 36.0; j = 0
        while y < H:
            u = (y - HOR) / (H - HOR); c = mix(p["t0"], p["t1"], u)
            d.rectangle((0, y, W, y + bh + 1), fill=mix(c, (0, 0, 0), 0.08 * (j % 2))); y += bh; bh *= 1.2; j += 1
        LC = (236, 242, 236)
        d.line((0, GOALY, W, GOALY), fill=LC, width=4)
        a, b, c_, e = proj(W / 2 - 520, GZ), proj(W / 2 + 520, GZ), proj(W / 2 + 520, 1.65), proj(W / 2 - 520, 1.65)
        d.line((a, e, c_, b), fill=LC, width=5)
        a, b, c_, e = proj(W / 2 - 1250, GZ), proj(W / 2 + 1250, GZ), proj(W / 2 + 1250, 1.12), proj(W / 2 - 1250, 1.12)
        d.line((a, e, c_, b), fill=LC, width=7)
        sp = proj(W / 2, 1.32); d.ellipse((sp[0] - 12, sp[1] - 6, sp[0] + 12, sp[1] + 6), fill=LC)
        goal(d, W / 2, GOALY, 0.95)
    else:
        # trottoir pavé + chaussée
        _grad(d, HOR, H, mix(p["roof"], (120, 120, 130), 0.4), mix(p["roof"], (40, 40, 50), 0.3), 0.9)
        for zz in np.arange(1.0, 4.0, 0.12):
            yy = HOR + (FEET - HOR) / zz; d.line((0, yy, W, yy), fill=mix(p["roof"], (0, 0, 0), 0.25), width=2)
        for xw in range(-2400, 3600, 110):
            d.line((proj(xw, 4.0), proj(xw, 0.55)), fill=mix(p["roof"], (0, 0, 0), 0.25), width=2)
        d.line((0, HOR + 8, W, HOR + 8), fill=mix(p["stone"], (255, 255, 255), 0.2), width=10)
        for lx in (330, 760):   # réverbères
            d.rectangle((lx - 6, 470, lx + 6, HOR), fill=(20, 22, 30)); d.polygon([(lx - 26, 470), (lx + 26, 470), (lx + 16, 430), (lx - 16, 430)], fill=(20, 22, 30))
            d.rectangle((lx - 18, 436, lx + 18, 466), fill=(255, 214, 140))
    return img

def make_stadium(mode):
    """stade générique : tribune à points de couleur, toit, pylônes ; aucun logo, aucune inscription"""
    pal = {"amat": ((96, 104, 120), (170, 176, 188), (70, 128, 70), (40, 92, 50), 0.6, 0.18, 690),
           "fr":   ((14, 22, 52), (52, 70, 130), (40, 120, 64), (22, 76, 42), 0.85, 0.85, 470),
           "eng":  ((10, 14, 34), (40, 52, 104), (44, 132, 70), (24, 84, 46), 1.0, 1.0, 400),
           "afr":  ((44, 30, 84), (255, 150, 70), (70, 140, 66), (30, 80, 44), 0.8, 1.0, 470)}[mode]
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, 640, pal[0], pal[1], 1.2)
    rng = np.random.default_rng(33)
    if mode == "afr":
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
        dl.ellipse((300, 180, 780, 660), fill=(255, 190, 110, 150)); img.alpha_composite(L.filter(ImageFilter.GaussianBlur(50))); d = ImageDraw.Draw(img)
        d.ellipse((430, 300, 650, 520), fill=(255, 214, 140))
        for px, ph in ((60, 300), (200, 240), (900, 280), (1030, 330)):
            top = (px + 16, 500 - ph)
            d.line((px, 520, px + 8, 500 - ph * 0.5, top[0], top[1]), fill=(26, 16, 34), width=12)
            for a in range(-160, -10, 25):
                ex, ey = top[0] + 110 * math.cos(math.radians(a)), top[1] + 70 * math.sin(math.radians(a)) + 50
                d.line((top[0], top[1], (top[0] + ex) / 2, min(top[1], ey) - 26, ex, ey), fill=(26, 16, 34), width=9, joint="curve")
    T0 = pal[6]
    top = lambda x: T0 + 46 * ((x - W / 2) / (W / 2)) ** 2
    d.polygon([(0, 930)] + [(x, top(x)) for x in range(0, W + 1, 30)] + [(W, 930)], fill=(34, 36, 52))
    cols = [(236, 232, 224), (214, 170, 120), (90, 130, 200), (240, 200, 90), (120, 120, 136), (70, 160, 150), (180, 110, 170), (150, 190, 120)]
    for y in range(int(T0) + 50, 900, 15):
        for x in range(6, W, 13):
            if y < top(x) + 46 or rng.random() > pal[5]: continue
            c = cols[int(rng.integers(0, len(cols)))]
            c = mix((34, 36, 52), c, pal[4] * rng.uniform(0.45, 0.95))
            xx_ = x + rng.uniform(-3, 3); d.ellipse((xx_ - 4.5, y - 5, xx_ + 4.5, y + 5), fill=c)
    d.polygon([(x, top(x) - 34) for x in range(0, W + 1, 30)] + [(x, top(x) + 30) for x in range(W, -1, -30)], fill=(52, 56, 76))
    d.line([(x, top(x) + 30) for x in range(0, W + 1, 30)], fill=(150, 156, 176), width=5)
    for px in (96, W - 96):
        d.rectangle((px - 9, 150, px + 9, T0 + 50), fill=(60, 64, 80))
        d.rounded_rectangle((px - 80, 96, px + 80, 196), 10, fill=(44, 48, 62))
        for i in range(5):
            for j in range(3):
                d.ellipse((px - 68 + i * 30, 106 + j * 30, px - 46 + i * 30, 128 + j * 30), fill=(255, 250, 220) if mode != "amat" else (210, 214, 222))
    if mode != "amat":
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
        for px in (96, W - 96): dl.ellipse((px - 170, 20, px + 170, 280), fill=(255, 244, 200, 130 if mode in ("afr", "eng") else 90))
        img.alpha_composite(L.filter(ImageFilter.GaussianBlur(40))); d = ImageDraw.Draw(img)
    for i, x in enumerate(range(0, W, 180)):
        d.rectangle((x, 900, x + 176, 946), fill=[(40, 44, 66), (58, 50, 74), (36, 56, 70)][i % 3])
    y = 946; bh = 34.0; j = 0
    while y < H:
        u = (y - 946) / (H - 946); c = mix(pal[2], pal[3], u)
        d.rectangle((0, y, W, y + bh + 1), fill=mix(c, (0, 0, 0), 0.08 * (j % 2))); y += bh; bh *= 1.2; j += 1
    d.line((0, 1010, W, 1010), fill=(236, 242, 236), width=6)
    return img

PARIS_DUSK = make_paris("dusk"); PARIS_NIGHT = make_paris("night"); PARIS_GOLD = make_paris("gold"); STREET = make_paris("night", pitch=False)
STAD_AMAT = make_stadium("amat"); STAD_FR = make_stadium("fr"); STAD_ENG = make_stadium("eng"); STAD_AFR = make_stadium("afr")
NIGHT_ARR = np.asarray(PARIS_NIGHT.convert("RGB")).astype(np.float32); GOLD_ARR = np.asarray(PARIS_GOLD.convert("RGB")).astype(np.float32)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

def reveal(A, B, c, r, soft=70, edge=0.9):
    if r <= 0: return Image.fromarray(A.astype(np.uint8)).convert("RGBA")
    dist = np.hypot(XX - c[0], YY - c[1])
    m = np.clip((r - dist) / soft, 0, 1)[..., None]
    out = A * (1 - m) + B * m
    if edge > 0: out = out + (np.clip(1 - np.abs(dist - r) / 46, 0, 1) * 255 * edge)[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")

_t = Image.new("L", (1, H), 0)
for _y in range(820): _t.putpixel((0, _y), int(120 * (1 - _y / 820) ** 1.2))
TOPSH = Image.new("RGBA", (W, H), BG + (0,)); TOPSH.putalpha(_t.resize((W, H)))
def topsh(img, a=1.0):
    if a >= 1: img.alpha_composite(TOPSH)
    else:
        L = TOPSH.copy(); L.putalpha(L.getchannel("A").point(lambda v: int(v * a))); img.alpha_composite(L)

RAYS = Image.new("RGBA", (W, H), (0, 0, 0, 0)); _dr = ImageDraw.Draw(RAYS)
for _i in range(9):
    _a = math.radians(70 + _i * 5 + _i * 4); _b = _a + math.radians(4)
    _dr.polygon([(W / 2, 600), (W / 2 + 2400 * math.cos(_a), 600 + 2400 * math.sin(_a)), (W / 2 + 2400 * math.cos(_b), 600 + 2400 * math.sin(_b))], fill=(255, 236, 180, 44))
RAYS = RAYS.filter(ImageFilter.GaussianBlur(12)); EMPTY = Image.new("RGBA", (W, H), (0, 0, 0, 0))
def rays(img, a):
    if a > 0: img.alpha_composite(Image.blend(EMPTY, RAYS, min(1, a)))

def dim(img, a, col=BG):
    if a > 0: img.alpha_composite(Image.new("RGBA", (W, H), col + (int(255 * min(1, a)),)))

def rings(img, c, kk, n=5, col=GOLD, span=900, w=14, gap=0.16, rate=1.3):
    if kk <= 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
    for i in range(n):
        kr = kk * rate - i * gap
        if 0 < kr < 1:
            r = 70 + kr * span
            dl.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline=col + (int(255 * (1 - kr) ** 1.2),), width=w)
    img.alpha_composite(L)

def train(d, tg, speed=520, period=5.5, ofs=0.0, mode="dusk"):
    """rame de métro générique (aucun logo) qui passe sur le viaduc"""
    ph = ((tg + ofs) % period) / period
    x0 = lerp(W + 60, -1500, ph)
    body = (214, 222, 216) if mode != "night" else (150, 160, 170)
    for c in range(4):
        cx = x0 + c * 360
        if cx > W + 20 or cx + 350 < -20: continue
        d.rounded_rectangle((cx, 570, cx + 350, 640), 14, fill=body)
        d.rectangle((cx, 612, cx + 350, 622), fill=(70, 110, 150))
        for wx in range(int(cx + 24), int(cx + 330), 52):
            d.rectangle((wx, 584, wx + 34, 606), fill=(255, 226, 150) if mode != "gold" else (240, 236, 210))
        d.rectangle((cx + 160, 580, cx + 190, 636), fill=mix(body, (0, 0, 0), 0.25))

def rain(d, tg, amt=1.0):
    rr = np.random.default_rng(9)
    for i in range(int(150 * amt)):
        x0, y0, z = rr.uniform(0, W), rr.uniform(0, H), rr.uniform(0.4, 1)
        y = (y0 + tg * 1600 * z) % H; x = (x0 - tg * 200 * z) % W
        d.line((x, y, x - 8 * z, y + 34 * z), fill=(190, 200, 220), width=2)

def glove_sprite(s, rot):
    w = int(0.3 * s); L = Image.new("RGBA", (w * 2, w * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle((w * 0.55, w * 0.5, w * 1.45, w * 1.6), int(w * 0.3), fill=(246, 246, 246), outline=(140, 150, 160), width=max(2, w // 12))
    d.rounded_rectangle((w * 0.3, w * 0.95, w * 0.62, w * 1.35), int(w * 0.14), fill=(246, 246, 246), outline=(140, 150, 160), width=max(2, w // 14))
    d.rectangle((w * 0.55, w * 1.42, w * 1.45, w * 1.6), fill=GKJ)
    return L.rotate(rot, resample=Image.BICUBIC)

def band_on_arm(d, s, k=1.0): return
def trophy(d, cx, cy, s=1.0, col=GOLD):
    """coupe générique à deux anses (ne reproduit aucun trophée réel)"""
    q = lambda px, py: (cx + px * s, cy + py * s)
    d.arc((cx - 190 * s, cy - 230 * s, cx - 70 * s, cy - 90 * s), 90, 270, fill=mix(col, (0, 0, 0), 0.2), width=max(3, int(14 * s)))
    d.arc((cx + 70 * s, cy - 230 * s, cx + 190 * s, cy - 90 * s), 270, 90, fill=mix(col, (0, 0, 0), 0.2), width=max(3, int(14 * s)))
    d.polygon([q(-120, -230), q(120, -230), q(80, -60), q(25, -20), q(25, 50), q(80, 90), q(-80, 90), q(-25, 50), q(-25, -20), q(-80, -60)], fill=col)
    d.polygon([q(-120, -230), q(-60, -230), q(-40, -60), q(-80, -60)], fill=mix(col, (255, 255, 255), 0.45))

CONF = [(np.random.default_rng(i).uniform(0, W), np.random.default_rng(i + 99).uniform(-500, 0), i % 3) for i in range(80)]
def confetti(d, kv, amt=1.0):
    for x0, y0, c in CONF[:int(len(CONF) * amt)]:
        y = y0 + kv * 620; x = x0 + 30 * math.sin(kv * 4 + x0)
        if 0 < y < 1480: d.rectangle((x, y, x + 14, y + 24), fill=[ORANGE, WHITE, GOLD][c])

def crowd(d, tg, n=14, up_all=False, rise=1.0):
    for i in range(n):
        x = 40 + i * (W - 80) / (n - 1); h = (200 + 50 * ((i * 37) % 5) / 4) * rise
        up = up_all or math.sin(tg * 5 + i) > 0
        c = (18, 16, 30); y0 = H - 40
        d.rounded_rectangle((x - 34, y0 - h, x + 34, y0 + 40), 26, fill=c); d.ellipse((x - 26, y0 - h - 58, x + 26, y0 - h - 6), fill=c)
        if up:
            d.line((x + 24, y0 - h + 20, x + 50 + 10 * math.sin(tg * 6 + i), y0 - h - 110), fill=c, width=16)
            d.line((x - 24, y0 - h + 20, x - 50 - 10 * math.sin(tg * 6 + i + 1), y0 - h - 110), fill=c, width=16)

def series_banner(d, tg):
    if tg > 3.6 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 3.25) / 0.35)
    y = -150 + 220 * e - 260 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 8", 40, GOLD, MONO)

def burst(d, x, y, k, n=16, r=160, col=ORANGE, seed=0, w=7):
    if k <= 0 or k > 0.7: return
    rng = np.random.default_rng(seed); e = eout(k / 0.5); a = 1 - k / 0.7
    for i in range(n):
        ang = 2 * math.pi * i / n + rng.uniform(-0.2, 0.2)
        r0, r1 = r * (0.3 + 0.5 * (1 - a)) * e, r * (0.6 + 0.6 * rng.random()) * e
        if r1 > r0: d.line((x + r0 * math.cos(ang), y + r0 * math.sin(ang), x + r1 * math.cos(ang), y + r1 * math.sin(ang)), fill=col, width=max(2, int(w * a)))

def paper(img, cx, cy, ks):
    L = Image.new("RGBA", (300, 380), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle((10, 10, 290, 370), 10, fill=(250, 248, 240, 255), outline=(120, 110, 96, 255), width=4)
    d.rectangle((40, 40, 200, 62), fill=(60, 66, 90, 255))
    for i in range(6): d.rectangle((40, 96 + i * 30, 260 - (i % 3) * 30, 106 + i * 30), fill=(176, 176, 184, 255))
    pts = [(60 + i * 5, 320 - 26 * math.sin(i * 0.55) * (1 - i / 60) - i * 0.3) for i in range(int(40 * min(1, ks / 0.5)))]
    if len(pts) > 1: d.line(pts, fill=(30, 50, 150, 255), width=6, joint="curve")
    d.line((50, 340, 250, 340), fill=(120, 110, 96, 255), width=3)
    sc = 1 + 0.4 * (1 - eout(ks / 0.2))
    L = L.rotate(7, resample=Image.BICUBIC, expand=True)
    if sc != 1: L = L.resize((int(L.width * sc), int(L.height * sc)), Image.BICUBIC)
    img.alpha_composite(L, (int(cx - L.width / 2), int(cy - L.height / 2)))

def counter(d, y, v0, v1, k, dur, size, col, fmt="{}", suffix=""):
    if k <= 0: return
    v = int(lerp(v0, v1, eout(min(1, k / dur))))
    s = fmt.format(v) + suffix
    text(d, (W / 2, y), s, pop(k, fit(s, size, 980), 0.15), col, BOLD, stroke=9, scol=BG)

def clock(d, cx, cy, r, ang, col=WHITE):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(20, 24, 40), outline=col, width=max(4, int(r / 12)))
    for i in range(12):
        a = i * math.pi / 6; d.line((cx + 0.82 * r * math.sin(a), cy - 0.82 * r * math.cos(a), cx + 0.94 * r * math.sin(a), cy - 0.94 * r * math.cos(a)), fill=col, width=max(3, int(r / 18)))
    d.line((cx, cy, cx + 0.75 * r * math.sin(ang), cy - 0.75 * r * math.cos(ang)), fill=ORANGE, width=max(4, int(r / 10)))
    d.line((cx, cy, cx + 0.5 * r * math.sin(ang / 12), cy - 0.5 * r * math.cos(ang / 12)), fill=col, width=max(5, int(r / 8)))
    d.ellipse((cx - r * 0.08, cy - r * 0.08, cx + r * 0.08, cy + r * 0.08), fill=col)

def speed_lines(d, c, k, n=40, col=(255, 240, 200), seed=3):
    if k <= 0: return
    rng = np.random.default_rng(seed)
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi); r0 = rng.uniform(260, 600); ln = rng.uniform(200, 600) * (0.6 + 0.4 * math.sin(k * 20 + i))
        d.line((c[0] + r0 * math.cos(a), c[1] + r0 * math.sin(a), c[0] + (r0 + ln) * math.cos(a), c[1] + (r0 + ln) * math.sin(a)), fill=col, width=int(rng.uniform(3, 8)))

def arrow_up(d, cx, cy, s, col=(40, 230, 130)):
    d.polygon([(cx, cy - 120 * s), (cx + 90 * s, cy), (cx + 38 * s, cy), (cx + 38 * s, cy + 110 * s), (cx - 38 * s, cy + 110 * s), (cx - 38 * s, cy), (cx - 90 * s, cy)], fill=col)

# jeunes en survêtement de centre de formation (génériques) loin devant
def others(img, tg, z0=3.2, run=True):
    for i, (dx, zz, c) in enumerate(((-260, 0.0, (150, 60, 70)), (40, 0.25, (60, 90, 160)), (300, -0.15, (80, 150, 120)), (-60, 0.55, (180, 140, 60)))):
        z = z0 + zz; x, y = proj(W / 2 + dx, z)
        dd = ImageDraw.Draw(img); _sh = 250 / z * 1.25; dd.ellipse((x - 0.36 * _sh, y - 0.05 * _sh, x + 0.36 * _sh, y + 0.06 * _sh), fill=GSH)
        player(img, x, y, 250 / z * 1.25, run_pose(tg * 8 + i * 1.7) if run else "stand", jersey=c, shorts=(30, 32, 40), sock=c, glow=0.5)


# =============================================================== style « essai » (12/11/2026, Antoine Semenyo — épisode 9, moteur 3D)
# PARKING d'un centre d'entraînement la nuit sous la pluie (grillage, portail, projecteurs, flaques, VOITURE du père), rue de maisons
# en briques mitoyennes (générique), campagne au petit matin dans la brume (collines, haies, petit terrain), route avec panneaux de
# divisions, stades génériques. Héros « athlète » maillot vert sans numéro ; sweat à capuche pendant l'année sans foot.
# Animations NOUVELLES : portails qui se ferment devant lui, assis dans la voiture tête basse (essuie-glaces, pluie sur la vitre),
# calendrier dont les pages s'envolent, crampons qui volent jusqu'à lui au cri, course en montée dans la brume, panneaux qui défilent.
# Aucun nom de club, logo, écusson, drapeau, monument ni trophée réel à l'écran.
JER = (46, 168, 92); NAVY = (240, 242, 246); HOOD = (92, 96, 112); JEANS = (44, 58, 92)
ACC = ORANGE; GKJ = (206, 232, 54)
WET = (20, 26, 40)
SNOW_SH = (14, 18, 28); GSH = (14, 18, 28)

def P(img, x, y, s, pose, winter=False, hood=False, **kw):
    kw.setdefault("num", "")
    if hood:
        kw.setdefault("jersey", HOOD); kw.setdefault("sleeves", HOOD); kw.setdefault("shorts", JEANS); kw.setdefault("legs", JEANS); kw.setdefault("sock", JEANS)
    else:
        kw.setdefault("jersey", JER); kw.setdefault("shorts", NAVY); kw.setdefault("sock", JER)
    player(img, x, y, s * 1.25, pose, **kw)

def shadow(d, x, y, s, col=GSH):
    s = s * 1.25; d.ellipse((x - 0.36 * s, y - 0.05 * s, x + 0.36 * s, y + 0.06 * s), fill=col)

CPAL = {
    "night": dict(sky0=(6, 8, 22), sky1=(30, 38, 70), tree=(10, 14, 22), asph=(34, 38, 52), asph2=(18, 20, 30), lamp=1.0, fence=(90, 100, 120), grass=(24, 70, 40)),
    "dusk":  dict(sky0=(40, 36, 90), sky1=(250, 140, 100), tree=(30, 22, 44), asph=(80, 72, 92), asph2=(40, 36, 52), lamp=0.5, fence=(120, 110, 130), grass=(50, 110, 60)),
    "gold":  dict(sky0=(80, 96, 180), sky1=(255, 210, 130), tree=(70, 60, 70), asph=(150, 130, 120), asph2=(90, 80, 84), lamp=0.0, fence=(170, 150, 140), grass=(90, 160, 70)),
}

def make_carpark(mode):
    p = CPAL[mode]
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR + 1, p["sky0"], p["sky1"], 1.3)
    rng = np.random.default_rng(7)
    if mode == "gold":
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
        dl.ellipse((W / 2 - 280, 470, W / 2 + 280, 1030), fill=(255, 220, 150, 160)); img.alpha_composite(L.filter(ImageFilter.GaussianBlur(60))); d = ImageDraw.Draw(img)
        d.ellipse((W / 2 - 85, 665, W / 2 + 85, 835), fill=(255, 230, 170))
    # rangée d'arbres lointains
    for x in range(-40, W + 40, 46):
        h = rng.uniform(90, 170); d.ellipse((x - 50, 760 - h, x + 50, 790), fill=p["tree"])
    # terrain d'entraînement derrière le grillage + mâts de projecteurs
    d.rectangle((0, 780, W, HOR), fill=p["grass"])
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
    for px in (120, 540, 960):
        d.rectangle((px - 7, 330, px + 7, HOR), fill=(40, 44, 58))
        d.rounded_rectangle((px - 70, 290, px + 70, 350), 8, fill=(50, 54, 70))
        if p["lamp"] > 0:
            for i in range(4): d.ellipse((px - 60 + i * 32, 302, px - 36 + i * 32, 338), fill=(255, 250, 225))
            dl.ellipse((px - 220, 160, px + 220, 480), fill=(255, 244, 210, int(110 * p["lamp"])))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(45))); d = ImageDraw.Draw(img)
    # grillage haut (avec ouverture au centre pour le portail)
    fc = p["fence"]
    for x in range(-10, W + 10, 20):
        if 400 < x < 680: continue
        d.line((x, 600, x + 10, HOR), fill=mix(fc, p["sky1"], 0.3), width=1)
    for y in range(600, HOR, 20):
        d.line((0, y, 400, y), fill=mix(fc, p["sky1"], 0.3), width=1); d.line((680, y, W, y), fill=mix(fc, p["sky1"], 0.3), width=1)
    for x in (0, 200, 400, 680, 880, W):
        d.rectangle((x - 6, 590, x + 6, HOR), fill=fc)
    d.line((0, 600, 400, 600), fill=fc, width=5); d.line((680, 600, W, 600), fill=fc, width=5)
    # parking en perspective : asphalte, places, flaques
    _grad(d, HOR, H, p["asph"], p["asph2"], 0.8)
    for xw in range(-2600, 3800, 330):
        d.line((proj(xw, 3.2), proj(xw, 1.6)), fill=(220, 220, 210), width=3)
    d.line((proj(-2600, 1.6), proj(3800, 1.6)), fill=(220, 220, 210), width=4)
    if mode != "gold":
        for (xw, z, r) in ((-200, 1.3, 230), (900, 1.15, 190), (300, 2.4, 160), (1500, 2.0, 140)):
            cx, cy = proj(xw, z); rw = r / z * 1.6
            d.ellipse((cx - rw, cy - rw * 0.16, cx + rw, cy + rw * 0.16), fill=mix(p["asph"], (200, 210, 240), 0.35))
    return img

def gate(d, k_close, col=(150, 160, 180)):
    """portail à deux battants dans l'ouverture du grillage ; k_close 0 = ouvert, 1 = fermé"""
    c = ease(k_close)
    for side in (-1, 1):
        x0 = 540 + side * 140; x1 = lerp(x0, 540, c)
        a, b = min(x0, x1), max(x0, x1)
        if b - a < 4: d.line((x0, 600, x0, HOR), fill=col, width=8); continue
        d.rectangle((a, 610, b, HOR - 4), outline=col, width=8)
        for x in np.arange(a + 14, b, 18): d.line((x, 614, x, HOR - 8), fill=col, width=3)
        d.line((a, 745, b, 745), fill=col, width=5)

TPAL = {
    "dusk":  dict(sky0=(36, 40, 92), sky1=(236, 140, 110), brick=(140, 70, 54), brick2=(112, 56, 46), roof=(52, 46, 62), win=(255, 200, 120), lit=0.4, road=(60, 58, 72)),
    "night": dict(sky0=(6, 10, 26), sky1=(30, 40, 80), brick=(70, 40, 40), brick2=(54, 32, 34), roof=(20, 22, 34), win=(255, 206, 120), lit=0.7, road=(30, 32, 44)),
}
def make_terrace(mode):
    p = TPAL[mode]
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR + 1, p["sky0"], p["sky1"], 1.3)
    rng = np.random.default_rng(11)
    if mode == "night":
        for _ in range(60):
            x, y, r = rng.uniform(0, W), rng.uniform(0, 380), rng.uniform(1, 2.4); d.ellipse((x - r, y - r, x + r, y + r), fill=(220, 226, 255))
    # rangée de maisons mitoyennes en briques (génériques), fenêtres en saillie, cheminées
    x = -60
    while x < W + 60:
        w = 210; top = 470 + rng.uniform(-10, 10)
        br = p["brick"] if int(x / w) % 2 else p["brick2"]
        d.polygon([(x, top), (x + w / 2, top - 90), (x + w, top)], fill=p["roof"])
        d.rectangle((x + w * 0.7, top - 120, x + w * 0.7 + 26, top - 40), fill=mix(br, (0, 0, 0), 0.2))
        d.rectangle((x, top, x + w, HOR), fill=br)
        for by in range(int(top) + 8, HOR, 16):
            d.line((x, by, x + w, by), fill=mix(br, (0, 0, 0), 0.18), width=1)
        for fy in (top + 60, top + 230):
            on = rng.random() < p["lit"]
            d.rectangle((x + 30, fy, x + 110, fy + 110), fill=p["win"] if on else mix(br, (20, 24, 40), 0.65), outline=(230, 226, 220), width=5)
            d.line((x + 70, fy, x + 70, fy + 110), fill=(230, 226, 220), width=4)
        d.rectangle((x + 140, top + 250, x + 190, HOR - 4), fill=[(40, 60, 110), (120, 30, 40), (30, 80, 60)][int(x / w) % 3])
        d.rectangle((x + 140, top + 230, x + 190, top + 246), fill=(230, 226, 220))
        x += w
    d.rectangle((0, HOR - 40, W, HOR), fill=mix(p["brick2"], (0, 0, 0), 0.2))
    # trottoir + chaussée en perspective
    _grad(d, HOR, H, mix(p["road"], (150, 150, 160), 0.3), p["road"], 0.9)
    for zz in np.arange(1.0, 4.0, 0.15):
        yy = HOR + (FEET - HOR) / zz; d.line((0, yy, W, yy), fill=mix(p["road"], (0, 0, 0), 0.25), width=2)
    d.line((0, HOR + 30, W, HOR + 30), fill=mix(p["road"], (255, 255, 255), 0.35), width=8)
    for lx in (240, 840):
        d.rectangle((lx - 6, 420, lx + 6, HOR + 20), fill=(20, 22, 30)); d.polygon([(lx - 26, 420), (lx + 26, 420), (lx + 16, 384), (lx - 16, 384)], fill=(20, 22, 30))
        d.rectangle((lx - 18, 390, lx + 18, 416), fill=(255, 214, 140))
    return img

def make_country(mode):
    """campagne au petit matin : collines, haies, brume, petit terrain avec buts blancs"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR + 1, (120, 150, 200) if gold else (150, 168, 190), (255, 214, 150) if gold else (226, 230, 232), 1.2)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
    dl.ellipse((W / 2 - 300, 420, W / 2 + 300, 1020), fill=(255, 226, 160, 170 if gold else 90)); img.alpha_composite(L.filter(ImageFilter.GaussianBlur(70))); d = ImageDraw.Draw(img)
    d.ellipse((W / 2 + 120, 610, W / 2 + 250, 740), fill=(255, 236, 190) if gold else (250, 246, 236))
    for i, (base, amp, col) in enumerate(((700, 70, (120, 150, 130)), (770, 60, (88, 130, 92)), (830, 50, (64, 116, 70)))):
        pts = [(x, base - amp * math.sin(x / 260 + i * 1.7) - 30 * math.sin(x / 90 + i)) for x in range(0, W + 1, 20)]
        c = mix(col, (255, 220, 160), 0.18) if gold else col
        d.polygon([(0, HOR + 10)] + pts + [(W, HOR + 10)], fill=c)
        for x, y in pts[::5]:
            d.ellipse((x - 16, y - 22, x + 16, y + 6), fill=mix(c, (0, 0, 0), 0.25))   # haies / arbres isolés
    # brume en bandes
    F_ = Image.new("RGBA", (W, H), (0, 0, 0, 0)); df = ImageDraw.Draw(F_)
    for y in (720, 800, 860):
        df.rectangle((0, y - 20, W, y + 20), fill=(255, 250, 240, 60 if gold else 110))
    img.alpha_composite(F_.filter(ImageFilter.GaussianBlur(18))); d = ImageDraw.Draw(img)
    y = HOR; bh = 36.0; j = 0
    t0, t1 = ((96, 170, 74), (46, 112, 50)) if gold else ((70, 132, 76), (36, 90, 48))
    while y < H:
        u = (y - HOR) / (H - HOR); c = mix(t0, t1, u)
        d.rectangle((0, y, W, y + bh + 1), fill=mix(c, (0, 0, 0), 0.07 * (j % 2))); y += bh; bh *= 1.2; j += 1
    LC = (236, 242, 236)
    gy = HOR + (FEET - HOR) / 3.0
    d.line((0, gy, W, gy), fill=LC, width=3)
    goal(d, W / 2, gy, 0.55)
    return img

def make_road():
    """route de campagne au crépuscule vers l'horizon (les panneaux sont dessinés dans la scène)"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR + 1, (40, 40, 96), (255, 150, 100), 1.3)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
    dl.ellipse((W / 2 - 260, 600, W / 2 + 260, 1100), fill=(255, 190, 120, 150)); img.alpha_composite(L.filter(ImageFilter.GaussianBlur(60))); d = ImageDraw.Draw(img)
    d.ellipse((W / 2 - 70, HOR - 140, W / 2 + 70, HOR), fill=(255, 200, 130))
    for x in range(-40, W + 40, 60):
        h = 40 + 30 * math.sin(x * 0.05); d.ellipse((x - 40, HOR - h, x + 40, HOR + 10), fill=(40, 30, 50))
    _grad(d, HOR, H, (80, 70, 70), (40, 50, 40), 0.9)
    d.polygon([proj(W / 2 - 300, 40), proj(W / 2 + 300, 40), proj(W / 2 + 300, 0.55), proj(W / 2 - 300, 0.55)], fill=(52, 52, 64))
    for z in np.arange(0.8, 12, 0.9):
        a, b = proj(W / 2, z), proj(W / 2, z + 0.4); d.line((a, b), fill=(240, 230, 200), width=max(2, int(10 / z)))
    return img

CAR_NIGHT = make_carpark("night"); CAR_DUSK = make_carpark("dusk"); CAR_GOLD = make_carpark("gold")
TER_DUSK = make_terrace("dusk"); TER_NIGHT = make_terrace("night")
CTRY = make_country("fog"); CTRY_GOLD = make_country("gold"); ROAD = make_road()
STAD_AMAT = make_stadium("amat"); STAD_FR = make_stadium("fr"); STAD_ENG = make_stadium("eng")
NIGHT_ARR = np.asarray(CAR_NIGHT.convert("RGB")).astype(np.float32); GOLD_ARR = np.asarray(CTRY_GOLD.convert("RGB")).astype(np.float32)

def series_banner(d, tg):
    if tg > 3.6 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 3.25) / 0.35)
    y = -150 + 220 * e - 260 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 14", 40, GOLD, MONO)

def bag(d, x, y, s, col=(30, 34, 46)):
    d.rounded_rectangle((x - 0.32 * s, y - 0.22 * s, x + 0.32 * s, y), int(0.08 * s), fill=col)
    d.arc((x - 0.18 * s, y - 0.36 * s, x + 0.18 * s, y - 0.12 * s), 180, 360, fill=col, width=max(3, int(0.04 * s)))
    d.line((x - 0.3 * s, y - 0.12 * s, x + 0.3 * s, y - 0.12 * s), fill=JER, width=max(2, int(0.03 * s)))

def boot(d, x, y, s, rot=0.0, col=(24, 24, 30)):
    """crampon (chaussure) générique, sans marque"""
    L = Image.new("RGBA", (int(s * 1.4), int(s * 0.9)), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
    w, h = L.size
    dl.polygon([(w * 0.1, h * 0.25), (w * 0.45, h * 0.15), (w * 0.62, h * 0.45), (w * 0.95, h * 0.55), (w * 0.95, h * 0.72), (w * 0.1, h * 0.72)], fill=col + (255,))
    dl.line((w * 0.12, h * 0.62, w * 0.9, h * 0.62), fill=(240, 240, 240, 255), width=max(2, int(s * 0.05)))
    for i in range(5): dl.rectangle((w * (0.18 + i * 0.16), h * 0.72, w * (0.24 + i * 0.16), h * 0.86), fill=(200, 200, 205, 255))
    for i in range(3): dl.line((w * (0.3 + i * 0.08), h * 0.3, w * (0.36 + i * 0.08), h * 0.42), fill=(240, 240, 240, 255), width=max(2, int(s * 0.03)))
    L = L.rotate(rot, resample=Image.BICUBIC, expand=True)
    return L

def car(img, x, y, s, k, wipers=True, kid=True, head_down=1.0, rain_on=True, tg=0.0):
    """voiture générique vue de côté (berline sombre), enfant assis côté passager, tête basse ; pluie sur la vitre"""
    L = Image.new("RGBA", (int(4.4 * s), int(1.8 * s)), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    w, h = L.size; body = (40, 48, 70); hl = (90, 104, 140)
    d.rounded_rectangle((w * 0.02, h * 0.45, w * 0.98, h * 0.82), int(0.18 * s), fill=body)
    d.polygon([(w * 0.22, h * 0.47), (w * 0.34, h * 0.1), (w * 0.7, h * 0.1), (w * 0.84, h * 0.47)], fill=body)
    win = [(w * 0.26, h * 0.45), (w * 0.36, h * 0.16), (w * 0.68, h * 0.16), (w * 0.79, h * 0.45)]
    d.polygon(win, fill=(30, 40, 66))
    if kid:   # silhouette assise, tête basse (dessinée DANS la vitre)
        hx, hy = w * 0.58, h * (0.27 + 0.05 * head_down)
        d.ellipse((hx - 0.13 * s, hy - 0.15 * s, hx + 0.13 * s, hy + 0.15 * s), fill=(12, 14, 22))
        d.rounded_rectangle((hx - 0.28 * s, hy + 0.1 * s, hx + 0.24 * s, h * 0.5), int(0.1 * s), fill=(12, 14, 22))
        d.ellipse((w * 0.4 - 0.12 * s, h * 0.24 - 0.14 * s, w * 0.4 + 0.12 * s, h * 0.24 + 0.14 * s), fill=(18, 20, 30))   # le père
    d.line((w * 0.52, h * 0.16, w * 0.52, h * 0.47), fill=body, width=max(3, int(0.06 * s)))
    if rain_on:
        rr = np.random.default_rng(int(tg * 6) % 9)
        for _ in range(26):
            px, py = rr.uniform(w * 0.3, w * 0.76), rr.uniform(h * 0.18, h * 0.44)
            d.line((px, py, px - 2, py + rr.uniform(6, 18)), fill=(170, 190, 230, 200), width=2)
    d.line((w * 0.05, h * 0.6, w * 0.95, h * 0.6), fill=hl, width=max(2, int(0.025 * s)))
    for wx in (0.22, 0.78):
        d.ellipse((w * wx - 0.36 * s, h * 0.6, w * wx + 0.36 * s, h * 0.6 + 0.72 * s), fill=(14, 14, 18))
        d.ellipse((w * wx - 0.18 * s, h * 0.6 + 0.18 * s, w * wx + 0.18 * s, h * 0.6 + 0.54 * s), fill=(110, 116, 130))
    d.rounded_rectangle((w * 0.93, h * 0.5, w * 0.985, h * 0.6), 6, fill=(255, 240, 200))
    d.rounded_rectangle((w * 0.015, h * 0.5, w * 0.06, h * 0.6), 6, fill=(220, 40, 40))
    img.alpha_composite(L, (int(x - w / 2), int(y - h * 0.97)))
    G = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dg = ImageDraw.Draw(G)   # faisceau des phares
    hx0 = x + w * 0.46; hy0 = y - h * 0.42
    dg.polygon([(hx0, hy0), (hx0 + 900, hy0 - 160), (hx0 + 900, hy0 + 200)], fill=(255, 240, 200, 50))
    img.alpha_composite(G.filter(ImageFilter.GaussianBlur(20)))

def calendar(img, cx, cy, s, n, k_flip):
    """bloc-calendrier : page « n » ; la page du dessus s'arrache et s'envole (k_flip 0..1)"""
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((cx - 1.0 * s, cy - 1.1 * s, cx + 1.0 * s, cy + 1.1 * s), int(0.1 * s), fill=(244, 240, 230), outline=(80, 80, 90), width=5)
    d.rectangle((cx - 1.0 * s, cy - 1.1 * s, cx + 1.0 * s, cy - 0.6 * s), fill=RED)
    for i in range(4): d.ellipse((cx - 0.7 * s + i * 0.46 * s - 12, cy - 1.18 * s, cx - 0.7 * s + i * 0.46 * s + 12, cy - 1.02 * s), fill=(60, 60, 70))
    text(d, (cx, cy - 0.85 * s), "MOIS", int(0.3 * s), WHITE, BOLD)
    text(d, (cx, cy + 0.3 * s), str(n), int(1.0 * s), (30, 34, 46), BOLD)
    if 0 < k_flip < 1:
        u = eout(k_flip)
        L = Image.new("RGBA", (int(2 * s), int(1.7 * s)), (244, 240, 230, int(255 * (1 - u))))
        dl = ImageDraw.Draw(L); text(dl, (s, 0.9 * s), str(n - 1), int(1.0 * s), (30, 34, 46, int(255 * (1 - u))), BOLD)
        L = L.rotate(-40 * u, resample=Image.BICUBIC, expand=True)
        img.alpha_composite(L, (int(cx - s + 500 * u), int(cy - 0.6 * s - 700 * u)))

def signpost(d, xw, z, label_, col=(250, 250, 250), bg=(30, 110, 60)):
    x, y = proj(xw, z); s = 1.0 / z
    if s < 0.05: return
    d.rectangle((x - 8 * s, y - 520 * s, x + 8 * s, y), fill=(70, 70, 80))
    bw, bh = 340 * s, 140 * s
    d.rounded_rectangle((x - bw / 2, y - 520 * s - bh, x + bw / 2, y - 520 * s), int(14 * s), fill=bg, outline=col, width=max(2, int(8 * s)))
    if s > 0.12: text(d, (x, y - 520 * s - bh / 2), label_, max(10, int(70 * s)), col, BOLD)

def scoreboard(d, cx, cy, a, b, k):
    if k <= 0: return
    sc = pop(k, 100, 0.3) / 100
    w, h = 420 * sc, 150 * sc
    d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), int(20 * sc), fill=(12, 14, 24), outline=GOLD, width=6)
    text(d, (cx, cy), f"{a}  -  {b}", int(100 * sc), (255, 230, 120), MONO)


# =============================================================== ép. 12 : personnage SILHOUETTE LUMINEUSE (crème, sans visage, halo chaud)
CREAM = (246, 240, 226); CREAM_D = (214, 206, 192)
SKIN = CREAM; SKIN_D = CREAM_D; HAIR = CREAM; BOOT = CREAM_D; RIM = (255, 214, 150)
JER = CREAM; NAVY = CREAM
_PLAYER0 = player
def player(img, x, y, s, pose, *a, **kw):
    """dessine la silhouette sur un calque, puis ajoute un halo chaud (glow)"""
    L = Image.new("RGBA", img.size, (0, 0, 0, 0))
    kw["jersey"] = CREAM; kw["shorts"] = CREAM; kw["sock"] = CREAM; kw["glow"] = 0
    kw.pop("legs", None); kw.pop("sleeves", None); kw.pop("beanie", None)
    _PLAYER0(L, x, y, s, pose, *a, **kw)
    al = L.getchannel("A"); bb = al.getbbox()
    if not bb: return
    A = np.asarray(L).astype(np.float32); A[..., :3] = A[..., :3] * 0.12 + np.array(CREAM, np.float32) * 0.88
    L = Image.fromarray(A.astype(np.uint8))
    pad = 70; box = (max(0, bb[0] - pad), max(0, bb[1] - pad), min(W, bb[2] + pad), min(H, bb[3] + pad))
    sub = al.crop(box)
    g = Image.new("RGBA", sub.size, (255, 214, 150, 0)); g.putalpha(sub.filter(ImageFilter.GaussianBlur(26)))
    g2 = Image.new("RGBA", sub.size, (255, 240, 210, 0)); g2.putalpha(sub.filter(ImageFilter.GaussianBlur(7)))
    img.alpha_composite(g, box[:2]); img.alpha_composite(g, box[:2]); img.alpha_composite(g2, box[:2])
    img.alpha_composite(L)

STAD_AFR = make_stadium("afr")
SNOWP = [(np.random.default_rng(i).uniform(0, W), np.random.default_rng(i + 50).uniform(0, H), np.random.default_rng(i + 9).uniform(0.4, 1)) for i in range(140)]
def snow(d, tg, amt=1.0):
    for x0, y0, sp in SNOWP:
        y = (y0 + tg * 90 * sp) % H; x = (x0 + 30 * math.sin(tg * 0.9 + y0)) % W; r = 3 + 4 * sp
        d.ellipse((x - r, y - r, x + r, y + r), fill=mix((40, 50, 70), (240, 244, 255), amt))
def goal_ball(d, tg, k, sx, sy, gx, gy):
    v = min(1, max(0, k) / 0.35)
    bx = lerp(sx, gx, eout(v)); by = lerp(sy, gy, eout(v)) - 70 * math.sin(math.pi * v)
    ball(d, bx, by, 28 - 10 * v, WHITE, tg * 12)
    return v

# --------------------------------------------------------------- scènes (ép. 12 : Azzedine Ounahi)
def s_hook(img, d, tg, k):
    img.paste(STAD_AMAT); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 250); P(img, W / 2, FEET, 250, "sad"); d = ImageDraw.Draw(img)
    snow(d, tg, 1.0)
    topsh(img); d = ImageDraw.Draw(img)
    series_banner(d, tg)
    sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
    text(d, (W / 2, 380), "BLOQUÉ EN", int(fit("BLOQUÉ EN", 120, 1000) * sc), WHITE, BOLD, stroke=8, scol=BG)
    kk = tg - K["hook"] + 0.1; hit = 0.0
    if kk > 0:
        text(d, (W / 2, 540), "RÉSERVE ?", pop(kk, fit("RÉSERVE ?", 170, 1000), 0.25, 0.2), ORANGE, BOLD, stroke=10, scol=BG); hit = max(0, 1 - kk / 0.3)
    badge(d, 260, 720, "20 ANS", kM(tg, "a20"), GOLD, 105)
    k5 = kM(tg, "d5")
    if k5 > 0: hit = max(hit, stamp(img, "5e DIVISION", (W / 2 + 160, 720), 96, -6, k5, ICE))
    return dict(hit=hit)

def s_intro(img, d, tg, k):
    img.paste(STAD_AFR); rays(img, 0.4); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 240, (90, 60, 40)); P(img, W / 2, FEET, 240, "stand"); d = ImageDraw.Draw(img)
    hp = JT.get("rh", (W / 2, FEET - 300)); ball(d, hp[0] + 6, hp[1] + 10, 30 / ZF + 6, WHITE, tg * 2)
    topsh(img); d = ImageDraw.Draw(img)
    TX(d, 290, "L'HISTOIRE VRAIE", 100, WHITE, k)
    TX(d, 400, "D'UN JOUEUR DE RÉSERVE", 76, AMBER, k - 0.25)
    TX(d, 560, "CASABLANCA, MAROC", 84, ORANGE, kM(tg, "casa"))
    return dict(hit=0.0)

def s_academie(img, d, tg, k):
    img.paste(CTRY_GOLD); rays(img, 0.4); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 240, (40, 90, 44)); P(img, W / 2, FEET, 240, run_pose(k * 8)); d = ImageDraw.Draw(img)
    topsh(img, 0.7); d = ImageDraw.Draw(img)
    badge(d, 180, 330, "15 ANS", kM(tg, "a15"), GOLD, 110)
    TX(d, 520, "LA GRANDE ACADÉMIE", 90, WHITE, kM(tg, "academie"))
    TX(d, 630, "DU PAYS", 80, AMBER, kM(tg, "academie") - 0.2)
    return dict(hit=0.0)

def s_strasbourg(img, d, tg, k):
    img.paste(STAD_AMAT); d = ImageDraw.Draw(img)
    kr = kM(tg, "reserve2"); hit = 0.0
    shadow(d, W / 2, FEET, 240); P(img, W / 2, FEET, 240, run_pose(k * 6) if kr <= 0 else "sad"); d = ImageDraw.Draw(img)
    hp = JT.get("rh", (W / 2, FEET - 200))
    if kr <= 0: bag(d, hp[0], hp[1] + 50 / ZF, 120 / ZF)
    snow(d, tg, 1.0)
    topsh(img); d = ImageDraw.Draw(img)
    badge(d, 180, 330, "18 ANS", kM(tg, "a18"), GOLD, 110)
    TX(d, 300, "DIRECTION LA FRANCE", 84, ICE, kM(tg, "strasbourg"), x=W / 2 + 90, maxw=760)
    if kr > 0: hit = stamp(img, "ÉQUIPE RÉSERVE", (W / 2, 520), 104, -5, kr, (255, 70, 60))
    TX(d, 680, "2 SAISONS · 1 BUT", 84, WHITE, kM(tg, "seul"))
    ka = kM(tg, "aucun")
    if ka > 0: hit = max(hit, stamp(img, "0 MATCH PRO", (W / 2, 830), 120, -4, ka, ICE))
    return dict(hit=hit)

def s_avranches(img, d, tg, k):
    img.paste(ROAD); d = ImageDraw.Draw(img)
    k3 = kM(tg, "d3"); travel = max(0, k) * 1.0
    for i, (lab, bgc) in enumerate((("5e DIV.", (60, 70, 110)), ("3e DIV.", (30, 120, 70)))):
        z = 2.4 + i * 2.4 - travel
        if z > 0.6: signpost(d, W / 2 + (420 if i == 0 else -420), z, lab, bg=bgc)
    shadow(d, W / 2, FEET, 240, (30, 30, 40)); P(img, W / 2, FEET, 240, run_pose(tg * 5)); d = ImageDraw.Draw(img)
    hp = JT.get("rh", (W / 2, FEET - 200)); bag(d, hp[0], hp[1] + 50 / ZF, 120 / ZF)
    rain(d, tg, 0.6)
    topsh(img, 0.8); d = ImageDraw.Draw(img)
    TX(d, 280, "POUR JOUER…", 100, WHITE, k)
    TX(d, 410, "IL PART EN 3e DIVISION", 80, AMBER, k3)
    TX(d, 520, "UN PETIT CLUB DE NORMANDIE", 62, ICE, kM(tg, "avranches"))
    return dict(hit=0.0)

def s_doute(img, d, tg, k):
    img.paste(TER_NIGHT); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 240); P(img, W / 2, FEET, 240, "shy"); d = ImageDraw.Draw(img)
    rain(d, tg, 1.0)
    topsh(img); d = ImageDraw.Draw(img)
    TX(d, 330, "UN PAS", 130, WHITE, k)
    TX(d, 480, "EN ARRIÈRE ?", 120, ICE, kM(tg, "arriere"))
    return dict(hit=0.0)

def s_cri(img, d, tg, k):
    kb = tg - K["boom"]; kk = max(0.0, kb + 0.06); kr = kM(tg, "remonter")
    c = (W / 2, 900)
    r = eout(max(0, kr) / 1.2) * 2300 if kr > 0 else 0
    img.paste(reveal(NIGHT_ARR, GOLD_ARR, c, r)); d = ImageDraw.Draw(img)
    rays(img, min(1, max(0, kr - 0.2) / 0.5)); d = ImageDraw.Draw(img)
    speed_lines(d, c, kr, 44)
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.14, 1.25); d = ImageDraw.Draw(img)
    burst(d, c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    shadow(d, W / 2, FEET, 270)
    pose = POSES["shy"] if kb < 0 else (POSES["shout"] if kr < 0.3 else dict(run_pose(tg * 11), t=20))
    P(img, W / 2, FEET, 270, pose); d = ImageDraw.Draw(img)
    topsh(img, 0.7); d = ImageDraw.Draw(img)
    hit = max(0, 1 - kk / 0.3) if kk > 0 else 0
    e = eout(kk / 0.22) if kk > 0 else 0
    x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr) / 0.22))
    f1 = fit("IL DESCEND…", 130, 900); f2 = pop(kr, fit("POUR MIEUX REMONTER !", 104, 900), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0)
        if kb > 0: text(d, (x1 + o, 420), "IL DESCEND…", f1, cc, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
        if kr > 0: text(d, (x2 - o, 570), "POUR MIEUX REMONTER !", f2, cc if cc != WHITE else GOLD, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_angers(img, d, tg, k):
    ka = kM(tg, "angers"); km = kM(tg, "marque"); hit = 0.0
    if ka <= 0:
        img.paste(STAD_AMAT); d = ImageDraw.Draw(img)
        shadow(d, W / 2, FEET, 250); P(img, W / 2, FEET, 250, run_pose(k * 8)); d = ImageDraw.Draw(img)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        TX(d, 280, "UNE SAISON PLEINE", 92, WHITE, k)
        counter(d, 450, 0, 27, kM(tg, "m27"), 0.9, 170, GOLD); TX(d, 570, "MATCHS", 70, WHITE, kM(tg, "m27") - 0.1)
        counter(d, 720, 0, 5, kM(tg, "b5"), 0.5, 150, GOLD); TX(d, 830, "BUTS", 70, WHITE, kM(tg, "b5") - 0.1)
        return dict(hit=0.0)
    img.paste(STAD_FR); d = ImageDraw.Draw(img)
    gx, gy = W / 2 + 140, 1130; goal(d, gx, gy, 0.7)
    shadow(d, W / 2 - 100, FEET, 260)
    pose = ("kick" if km < 0.4 else "up") if km > -0.1 else run_pose(k * 9)
    P(img, W / 2 - 100, FEET, 260, pose); d = ImageDraw.Draw(img)
    if km > -0.1:
        s0 = Q(W / 2 - 20, FEET); v = goal_ball(d, tg, km + 0.1, s0[0], s0[1], gx - 160, gy - 180)
        if v >= 1: burst(d, gx - 160, gy - 180, km - 0.25, 16, 240, WHITE, 2, 8)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 270, "L'ÉLITE L'APPELLE", 92, WHITE, ka)
    badge(d, 180, 420, "21 ANS", kM(tg, "a21"), GOLD, 105)
    TX(d, 430, "1er MATCH PRO…", 80, ICE, kM(tg, "a21"), x=W / 2 + 110, maxw=700)
    if km > 0: hit = stamp(img, "IL MARQUE !", (W / 2, 620), 140, -6, km, (40, 220, 120))
    return dict(hit=hit)

def s_mondial(img, d, tg, k):
    kd = kM(tg, "demi"); ke = kM(tg, "espagne"); hit = 0.0
    img.paste(STAD_ENG); d = ImageDraw.Draw(img)
    fl = np.random.default_rng(int(tg * 10))
    for _ in range(14):
        fx, fy = fl.uniform(0, W), fl.uniform(480, 890); d.ellipse((fx - 6, fy - 6, fx + 6, fy + 6), fill=(255, 255, 255))
    shadow(d, W / 2, FEET, 262)
    P(img, W / 2, FEET - (20 * abs(math.sin(k * 6)) if kd > 0 else 0), 262, ("up" if kd > 0 else run_pose(k * 8))); d = ImageDraw.Draw(img)
    if kd > 0: confetti(d, kd * 0.9, 0.8); crowd(d, tg, up_all=True, rise=0.6)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 270, "LA COUPE DU MONDE", 96, WHITE, kM(tg, "coupe"))
    TX(d, 390, "LE MONDE LE DÉCOUVRE", 76, ICE, ke)
    if kd > 0:
        hit = stamp(img, "1re ÉQUIPE AFRICAINE", (W / 2, 560), 96, -4, kd, GOLD)
        TX(d, 700, "EN DEMI-FINALE", 96, GOLD, kd - 0.2)
    return dict(hit=hit, flash=0.3 * max(0, 1 - kd / 0.3) if kd > 0 else 0)

def s_marseille(img, d, tg, k):
    kj = kM(tg, "juin"); kb = kM(tg, "deuxbuts"); hit = 0.0
    img.paste(STAD_FR if kj <= 0 else STAD_ENG); d = ImageDraw.Draw(img)
    gx, gy = W / 2 + 140, 1130
    if kj > 0: goal(d, gx, gy, 0.7)
    shadow(d, W / 2 - 100, FEET, 260)
    pose = ("kick" if (kb % 1.2) < 0.35 else "up") if kb > 0 else run_pose(k * 8)
    P(img, W / 2 - 100, FEET, 260, pose); d = ImageDraw.Draw(img)
    if kb > 0:
        s0 = Q(W / 2 - 20, FEET); goal_ball(d, tg, kb % 1.2, s0[0], s0[1], gx - 160, gy - 180)
        confetti(d, kb * 0.9, 0.6)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 270, "UN GRAND CLUB LE RECRUTE", 80, WHITE, k)
    if kj > 0: TX(d, 410, "JUILLET 2026", 120, GOLD, kj, amp=0.3)
    if kb > 0: hit = stamp(img, "2 BUTS EN COUPE DU MONDE", (W / 2, 590), 86, -4, kb, GOLD)
    return dict(hit=hit)

def s_regard(img, d, tg, k):
    kf = kM(tg, "fierte"); hit = 0.0
    img.paste(STAD_AFR); rays(img, 0.7); d = ImageDraw.Draw(img)
    if kf > 0: confetti(d, kf)
    shadow(d, W / 2, FEET + 20, 260, (90, 60, 40))
    P(img, W / 2, FEET + 20 - (18 * abs(math.sin(tg * 7)) if kf > 0 else 0), 260, "up" if kf > 0 else "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 250, "LE JOUEUR DE LA RÉSERVE…", 84, WHITE, k)
    if kf > 0: hit = stamp(img, "LA FIERTÉ D'UN PAYS", (W / 2, 420), 110, -4, kf, GOLD)
    return dict(hit=hit, flash=0.4 * max(0, 1 - kf / 0.25) if kf > 0 else 0)

def duo(img, tg, kc, ka):
    """deux panneaux de choix : CACHE (froid) / ASSUME (doré), celui qu'on prononce s'allume"""
    for x, s_, kk, col in ((318, "CACHE", kc, ICE), (762, "ASSUME", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 200 * p, 88 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(96 * p), 335 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "cache1"); ka = kM(tg, "assume1"); ke = kM(tg, "ecris"); hit = 0.0
    img.paste(CAST); J = _H(img, "choix", k, tg)
    if kc > 0: voice(img, J["head"][0], J["head"][1], tg, 1.0 if ka <= 0 else 0.0)
    topsh(img, 0.9); duo(img, tg, kc, ka); d = ImageDraw.Draw(img)
    text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    kq = kM(tg, "accentq")
    if kq > 0: TX(d, 410, "TON ACCENT, TU LE…", 88, WHITE, kq)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_question(img, d, tg, k):
    img.paste(BOUL); dim(img, 0.6); d = ImageDraw.Draw(img)
    MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0); gx, gy = proj(C + 330, 1.5); PIC(img, gx, gy, HREF / 1.5, 180, "fist", 0, tg)
    return dict(hit=0.0)

def s_you(img, d, tg, k):
    kv = kM(tg, "attendant"); hit = 0.0
    img.paste(STAD_AMAT); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 262)
    P(img, W / 2, FEET, 262, blend_pose(POSES["stand"], POSES["point"], eout(max(0, k) / 0.4)))
    dim(img, 0.25); topsh(img); d = ImageDraw.Draw(img)
    text(d, (W / 2, 300), "ET TOI ?", int(150 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    TX(d, 470, "TU VAS RESTER SUR LE BANC", 76, WHITE, kM(tg, "attendant") - 0.6)
    if kv > 0: hit = stamp(img, "EN ATTENDANT QU'ON T'APPELLE ?", (W / 2, 620), 74, -4, kv, GOLD)
    return dict(hit=hit)

def s_abonne(img, d, tg, k):
    img.paste(STAD_AMAT); d = ImageDraw.Draw(img)
    dim(img, 0.6); d = ImageDraw.Draw(img)
    hit = 0.0
    P(img, 200, FEET + 20, 215, "point", fixed=True); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8)
    bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 420 - bh / 2, W / 2 + bw / 2, 420 + bh / 2), int(40 * sc), fill=RED)
    text(d, (W / 2 - bw / 2 + 90 * sc, 420), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 420), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 660, "DEMAIN · ÉPISODE 15", 74, GOLD, kd)
        text(d, (W / 2, 770), typew("UNE AUTRE HISTOIRE VRAIE…", kd, 30), fit("UNE AUTRE HISTOIRE VRAIE…", 70, 940), WHITE, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

NUMS = [(np.random.default_rng(i).uniform(140, W - 140), np.random.default_rng(i + 7).uniform(0, 700), s, np.random.default_rng(i + 3).uniform(0.3, 0.7))
        for i, s in enumerate(["8/10", "10/10", "6/10", "9/10", "7/10", "5/10", "10/10", "8/10", "9/10", "7/10"])]
def s_question(img, d, tg, k):
    img.paste(STAD_AMAT); d = ImageDraw.Draw(img)
    dim(img, 0.72); d = ImageDraw.Draw(img)
    pulse = 0.0
    a = 1.0; de = tg - K["q_end"]
    if de > 0: a = max(0.0, 1 - de / 0.8)
    for x, y, s, sp in NUMS:
        yy_ = (y - tg * 50 * sp) % 700 + 720
        text(d, (x, yy_), s, 56, mix((30, 38, 56), (200, 150, 60), a), BOLD)
    text(d, (W / 2, 1000), "?", 600, mix((30, 38, 56), (120, 60, 30), a), BOLD)
    return dict(hit=0.0)

def s_logo(img, d, tg, k):
    img.paste(STAD_AMAT); dim(img, 0.9); d = ImageDraw.Draw(img)
    fade = 1 - ease((tg - (END - 0.7)) / 0.7)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
    sc = 1 + 0.15 * (1 - eout(k / 0.5)); g = tuple(int(c * fade) for c in GOLD)
    text(dl, (W / 2, 690), "MINDSET", int(150 * sc), g + (255,), BOLD)
    text(dl, (W / 2, 900), "24", int(300 * sc), g + (255,), BOLD)
    glow = L.filter(ImageFilter.GaussianBlur(26))
    img.alpha_composite(glow); img.alpha_composite(glow); img.alpha_composite(L)
    d = ImageDraw.Draw(img)
    d.line((W / 2 - 300 * eout(k / 0.6), 1080, W / 2 + 300 * eout(k / 0.6), 1080), fill=g, width=4)
    if fade < 1: dim(img, 1 - fade, (0, 0, 0))
    return dict(fade=fade)


# =============================================================== ép. 13 v2 (19/11/2026) — NOUVEAUX PAYSAGES (retour utilisateur : « changer de scénario, de paysage »)
# Plus de stades partout : canal d'hiver aux maisons à colombages (France de l'Est), ville blanche de Casablanca au bord de l'océan,
# plage au lever du soleil, baie à marée basse avec un rocher-village au loin (Normandie), désert de nuit avec un stade lumineux à l'horizon,
# port au coucher du soleil, toits de la ville blanche la nuit avec feux d'artifice. Lieux génériques, aucun logo/drapeau/écusson.

def _glow(img, box, col, a, blur):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(L).ellipse(box, fill=col + (a,))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(blur)))

def _stars(d, n, y1, seed=4, col=(230, 236, 255)):
    r = np.random.default_rng(seed)
    for _ in range(n):
        x, y, s = r.uniform(0, W), r.uniform(0, y1), r.uniform(1, 3.2); d.ellipse((x - s, y - s, x + s, y + s), fill=col)

def _ground(d, c0, c1, stripe=0.06):
    y = HOR; bh = 30.0; j = 0
    while y < H:
        u = (y - HOR) / (H - HOR); c = mix(c0, c1, u)
        d.rectangle((0, y, W, y + bh + 1), fill=mix(c, (0, 0, 0), stripe * (j % 2))); y += bh; bh *= 1.18; j += 1

def make_canal(mode="night"):
    """canal d'hiver : maisons à colombages aux toits pentus enneigés, fenêtres allumées, reflets dans l'eau, quai pavé enneigé"""
    night = mode == "night"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR - 60, (8, 12, 34) if night else (60, 70, 120), (44, 58, 110) if night else (200, 160, 170), 1.2)
    if night: _stars(d, 80, 500)
    _glow(img, (W - 330, 170, W - 170, 330), (230, 236, 255), 200 if night else 90, 30); d = ImageDraw.Draw(img)
    d.ellipse((W - 290, 210, W - 210, 290), fill=(240, 244, 255))
    rng = np.random.default_rng(13)
    WALLS = [(222, 196, 160), (196, 120, 96), (236, 222, 190), (170, 150, 120), (214, 170, 120), (200, 210, 214)]
    x = -60; base = HOR - 60
    while x < W + 40:
        w_ = rng.uniform(150, 230); h_ = rng.uniform(260, 380); wall = WALLS[int(rng.integers(len(WALLS)))]
        if night: wall = mix(wall, (30, 34, 60), 0.55)
        top = base - h_
        d.rectangle((x, top, x + w_, base), fill=wall)
        beam = (70, 46, 34) if not night else (34, 24, 26)
        for yy_ in np.arange(top, base, 85): d.line((x, yy_, x + w_, yy_), fill=beam, width=7)
        for xx_ in np.arange(x, x + w_ + 1, w_ / 3): d.line((xx_, top, xx_, base), fill=beam, width=7)
        for xx_ in np.arange(x, x + w_ - 10, w_ / 3):
            d.line((xx_, top, xx_ + w_ / 3, top + 85), fill=beam, width=5)
        rh = rng.uniform(150, 220)
        d.polygon([(x - 14, top), (x + w_ / 2, top - rh), (x + w_ + 14, top)], fill=(120, 60, 50) if not night else (46, 30, 40))
        d.polygon([(x - 14, top), (x + w_ / 2, top - rh), (x + w_ / 2, top - rh + 24), (x + 8, top + 2)], fill=(236, 240, 250) if night else (250, 250, 252))
        d.polygon([(x + w_ + 14, top), (x + w_ / 2, top - rh), (x + w_ / 2, top - rh + 24), (x + w_ - 8, top + 2)], fill=(206, 214, 236) if night else (230, 234, 244))
        for wy in np.arange(top + 22, base - 50, 85):
            for wx in np.arange(x + 22, x + w_ - 40, w_ / 3):
                lit = rng.random() < (0.7 if night else 0.2)
                d.rectangle((wx, wy, wx + 34, wy + 44), fill=(255, 204, 120) if lit else mix(wall, (0, 0, 0), 0.5))
        x += w_ + rng.uniform(4, 20)
    # eau du canal + reflets
    wy0, wy1 = HOR - 60, HOR + 40
    refl = img.crop((0, wy0 - (wy1 - wy0) * 3, W, wy0)).transpose(Image.FLIP_TOP_BOTTOM).resize((W, wy1 - wy0))
    refl = Image.blend(refl.convert("RGB"), Image.new("RGB", (W, wy1 - wy0), (14, 26, 52) if night else (70, 90, 120)), 0.55).filter(ImageFilter.GaussianBlur(3))
    img.paste(refl, (0, wy0)); d = ImageDraw.Draw(img)
    for yy_ in range(wy0 + 6, wy1, 9): d.line((rng.uniform(0, W), yy_, rng.uniform(0, W), yy_), fill=(255, 214, 150, 120) if night else (230, 236, 250), width=2)
    d.rectangle((0, wy1 - 6, W, wy1 + 8), fill=(120, 126, 150) if night else (170, 170, 180))   # bord du quai
    # quai pavé enneigé
    _ground(d, (150, 160, 190) if night else (232, 236, 244), (90, 98, 130) if night else (196, 202, 220), 0.04)
    for z in np.arange(0.7, 5, 0.25):
        a, b = proj(-400, z), proj(W + 400, z); d.line((a, b), fill=(120, 128, 160) if night else (200, 204, 220), width=2)
    # lampadaires
    for xw in (-120, W + 120):
        for z in (1.4, 2.6):
            p = proj(xw, z); hh_ = 620 / z
            d.line((p[0], p[1], p[0], p[1] - hh_), fill=(30, 30, 40), width=max(3, int(12 / z)))
            _glow(img, (p[0] - 90 / z, p[1] - hh_ - 90 / z, p[0] + 90 / z, p[1] - hh_ + 90 / z), (255, 200, 120), 200, 20); d = ImageDraw.Draw(img)
            d.ellipse((p[0] - 18 / z, p[1] - hh_ - 18 / z, p[0] + 18 / z, p[1] - hh_ + 18 / z), fill=(255, 230, 170))
    return img

def make_medina(mode="gold"):
    """Casablanca : ville blanche en terrasses au bord de l'océan, palmiers ; premier plan = terrasse sur un toit"""
    night = mode == "night"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR - 120, (10, 14, 44) if night else (70, 110, 190), (60, 50, 110) if night else (255, 196, 130), 1.3)
    if night: _stars(d, 90, 480, 7)
    else:
        _glow(img, (120, 420, 520, 820), (255, 200, 120), 200, 60); d = ImageDraw.Draw(img)
        d.ellipse((250, 560, 390, 700), fill=(255, 226, 160))
    # océan à gauche
    d.rectangle((0, 700, W, HOR - 120), fill=(30, 50, 90) if night else (60, 120, 170))
    for yy_ in range(706, HOR - 120, 12): d.line((0, yy_, 520, yy_), fill=(80, 110, 160) if night else (255, 220, 170), width=1)
    # maisons blanches en escalier vers la droite
    rng = np.random.default_rng(21)
    for row in range(6):
        y0 = 640 + row * 50 - 0
        x = 380 - row * 70
        while x < W + 60:
            w_ = rng.uniform(70, 150); h_ = rng.uniform(70, 150)
            c = (236, 232, 220) if not night else (70, 74, 104)
            c = mix(c, (255, 200, 150), 0.12 * row / 5) if not night else c
            tp = 560 + row * 45 - h_ * 0.5
            d.rectangle((x, tp, x + w_, HOR - 110), fill=c)
            d.rectangle((x, tp, x + w_ * 0.25, HOR - 110), fill=mix(c, (0, 0, 0), 0.12))
            for k_ in range(int(rng.integers(1, 4))):
                wx, wy = x + rng.uniform(15, w_ - 30), tp + 18 + rng.uniform(0, 30)
                d.rectangle((wx, wy, wx + 16, wy + 22), fill=(255, 206, 120) if (night and rng.random() < 0.7) else (60, 110, 170))
            x += w_ + rng.uniform(-6, 10)
    for px, ph in ((140, 300), (930, 360), (1010, 260)):
        d.line((px, HOR - 100, px + 20, HOR - 100 - ph), fill=(60, 44, 34) if not night else (20, 18, 30), width=12)
        for a in range(0, 360, 45):
            ex = px + 20 + 120 * math.cos(math.radians(a)); ey = HOR - 100 - ph + 50 * math.sin(math.radians(a)) + 30
            d.line((px + 20, HOR - 100 - ph, ex, ey), fill=(40, 100, 60) if not night else (16, 30, 30), width=14)
    # terrasse : sol carrelé + muret
    d.rectangle((0, HOR - 120, W, HOR + 10), fill=(226, 214, 196) if not night else (64, 60, 84))
    d.rectangle((0, HOR - 120, W, HOR - 100), fill=(250, 244, 232) if not night else (90, 86, 116))
    _ground(d, (214, 150, 110) if not night else (84, 60, 70), (170, 104, 76) if not night else (50, 36, 50), 0.05)
    for xw in np.arange(-1000, W + 1100, 160):
        d.line((proj(xw, 0.55), proj(xw, 8)), fill=(190, 130, 96) if not night else (60, 44, 58), width=2)
    if night:   # guirlande lumineuse
        for i in range(40):
            xx = i * W / 39; yy = 260 + 60 * math.sin(i / 39 * math.pi)
            _glow(img, (xx - 26, yy - 26, xx + 26, yy + 26), (255, 196, 110), 180, 10)
        d = ImageDraw.Draw(img)
        for i in range(40):
            xx = i * W / 39; yy = 260 + 60 * math.sin(i / 39 * math.pi); d.ellipse((xx - 7, yy - 7, xx + 7, yy + 7), fill=(255, 236, 180))
    return img

def make_beach():
    """plage de l'Atlantique au lever du soleil, vagues, sable mouillé qui brille, deux piquets comme buts"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR - 40, (90, 110, 190), (255, 178, 120), 1.4)
    _glow(img, (W / 2 - 360, HOR - 400, W / 2 + 360, HOR + 200), (255, 200, 130), 220, 70); d = ImageDraw.Draw(img)
    d.ellipse((W / 2 - 90, HOR - 220, W / 2 + 90, HOR - 40), fill=(255, 230, 170))
    d.rectangle((0, HOR - 120, W, HOR - 40), fill=(80, 120, 170))
    for i, yy_ in enumerate(range(HOR - 116, HOR - 40, 10)):
        d.line((W / 2 - 60 - i * 14, yy_, W / 2 + 60 + i * 14, yy_), fill=(255, 220, 160), width=3)
    _grad(d, HOR - 40, HOR + 30, (250, 250, 255), (150, 190, 210), 1.0)   # écume
    _ground(d, (232, 196, 150), (196, 150, 104), 0.03)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
    dl.polygon([(W / 2 - 60, HOR + 30), (W / 2 + 60, HOR + 30), (W / 2 + 300, H), (W / 2 - 300, H)], fill=(255, 226, 170, 90))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(30))); d = ImageDraw.Draw(img)
    for xw in (W / 2 - 300, W / 2 + 300):
        a = proj(xw, 3.0); d.line((a[0], a[1], a[0], a[1] - 110), fill=(80, 60, 50), width=6)
    return img

def make_bay(mode="grey"):
    """baie à marée basse, rocher-village au loin, bancs de sable et chenaux ; premier plan = pré d'un petit club avec barrière en bois"""
    gold = mode == "gold"; night = mode == "night"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    s0, s1 = ((60, 80, 150), (255, 200, 140)) if gold else (((10, 14, 30), (40, 50, 80)) if night else ((120, 130, 150), (200, 204, 210)))
    _grad(d, 0, HOR - 40, s0, s1, 1.3)
    if night: _stars(d, 40, 400, 9)
    if gold: _glow(img, (W / 2 + 40, 420, W / 2 + 460, 840), (255, 210, 140), 220, 60); d = ImageDraw.Draw(img)
    # nuages
    rng = np.random.default_rng(31)
    C = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dc = ImageDraw.Draw(C)
    for _ in range(14):
        cx, cy = rng.uniform(-100, W + 100), rng.uniform(120, 560); rw = rng.uniform(140, 300)
        dc.ellipse((cx - rw, cy - rw * 0.3, cx + rw, cy + rw * 0.3), fill=((255, 220, 180, 120) if gold else ((40, 46, 70, 150) if night else (236, 238, 242, 150))))
    img.alpha_composite(C.filter(ImageFilter.GaussianBlur(20))); d = ImageDraw.Draw(img)
    # rocher-village au loin
    rx, ry = W / 2 - 180, HOR - 70
    rock = (70, 70, 84) if not gold else (120, 96, 100)
    if night: rock = (24, 26, 40)
    d.polygon([(rx - 170, ry), (rx - 110, ry - 70), (rx - 40, ry - 110), (rx + 40, ry - 116), (rx + 110, ry - 60), (rx + 180, ry)], fill=rock)
    for i in range(9):
        hx = rx - 120 + i * 28; d.rectangle((hx, ry - 60 - 40 * math.sin(i / 8 * math.pi), hx + 22, ry - 20), fill=mix(rock, (220, 210, 200), 0.35 if not night else 0.1))
        if night: d.rectangle((hx + 6, ry - 50 - 40 * math.sin(i / 8 * math.pi), hx + 14, ry - 40 - 40 * math.sin(i / 8 * math.pi)), fill=(255, 200, 120))
    d.polygon([(rx - 40, ry - 110), (rx + 6, ry - 290), (rx + 50, ry - 112)], fill=mix(rock, (0, 0, 0), 0.15))
    d.line((rx + 6, ry - 290, rx + 6, ry - 330), fill=mix(rock, (0, 0, 0), 0.15), width=5)
    # sable mouillé + chenaux
    _grad(d, HOR - 70, HOR + 20, (190, 176, 150) if not night else (40, 44, 66), (150, 140, 120) if not night else (30, 34, 52), 1.0)
    for i in range(6):
        y = HOR - 60 + i * 14
        d.line((rng.uniform(0, 300), y, rng.uniform(500, W), y + rng.uniform(-6, 6)), fill=(220, 220, 230) if not night else (90, 100, 140), width=3)
    # pré + barrière
    t0, t1 = ((96, 160, 76), (40, 100, 46)) if gold else (((30, 52, 40), (16, 30, 24)) if night else ((84, 132, 82), (40, 86, 50)))
    _ground(d, t0, t1, 0.06)
    for xw in np.arange(-900, W + 900, 130):
        a = proj(xw, 3.2); d.line((a[0], a[1], a[0], a[1] - 50), fill=(110, 80, 60) if not night else (40, 32, 30), width=5)
    a, b = proj(-900, 3.2), proj(W + 900, 3.2)
    d.line((a[0], a[1] - 40, b[0], b[1] - 40), fill=(130, 96, 70) if not night else (46, 36, 34), width=5)
    d.line((a[0], a[1] - 20, b[0], b[1] - 20), fill=(130, 96, 70) if not night else (46, 36, 34), width=5)
    goal(d, W / 2 + 260, proj(0, 3.6)[1], 0.3)
    return img

def make_desert():
    """désert de nuit : dunes sous les étoiles, un stade moderne illuminé à l'horizon avec faisceaux"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (6, 8, 26), (60, 40, 90), 1.4)
    _stars(d, 160, 650, 3)
    cx, cy = W / 2 + 150, HOR - 70
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
    for a in (-0.5, -0.2, 0.2, 0.5):
        dl.polygon([(cx, cy - 60), (cx + 900 * math.sin(a) - 40, 0), (cx + 900 * math.sin(a) + 40, 0)], fill=(255, 230, 190, 60))
    dl.ellipse((cx - 420, cy - 260, cx + 420, cy + 120), fill=(255, 200, 120, 150))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(40))); d = ImageDraw.Draw(img)
    d.ellipse((cx - 260, cy - 110, cx + 260, cy + 30), fill=(250, 236, 210))
    d.ellipse((cx - 230, cy - 96, cx + 230, cy + 10), fill=(210, 150, 90))
    for i in range(24):
        a = i / 24 * 2 * math.pi; d.line((cx + 255 * math.cos(a), cy - 40 + 70 * math.sin(a), cx + 225 * math.cos(a), cy - 40 + 52 * math.sin(a)), fill=(120, 80, 60), width=3)
    for i, (base, amp, col) in enumerate(((HOR - 20, 60, (70, 50, 70)), (HOR + 10, 50, (96, 66, 70)))):
        pts = [(x, base - amp * math.sin(x / 300 + i * 2.1)) for x in range(0, W + 1, 20)]
        d.polygon([(0, HOR + 60)] + pts + [(W, HOR + 60)], fill=col)
    _ground(d, (150, 104, 80), (84, 56, 54), 0.04)
    for z in np.arange(0.8, 6, 0.5):
        pts = [proj(xw, z + 0.08 * math.sin(xw / 200)) for xw in range(-800, W + 800, 80)]
        d.line(pts, fill=(176, 126, 96), width=2)
    return img

def make_harbor():
    """port au coucher du soleil : mâts de voiliers, collines couvertes de maisons, quai en pierre"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR - 100, (50, 50, 120), (255, 150, 90), 1.3)
    _glow(img, (W / 2 - 300, 420, W / 2 + 300, 900), (255, 180, 110), 200, 60); d = ImageDraw.Draw(img)
    rng = np.random.default_rng(41)
    pts = [(x, 560 + 90 * math.sin(x / 260) + 40 * math.sin(x / 70)) for x in range(0, W + 1, 20)]
    d.polygon([(0, HOR - 100)] + pts + [(W, HOR - 100)], fill=(150, 104, 110))
    for _ in range(170):
        x = rng.uniform(0, W); y = rng.uniform(600 + 60 * math.sin(x / 260), HOR - 110)
        c = mix((250, 220, 190), (200, 140, 120), rng.random()); d.rectangle((x, y, x + 18, y + 14), fill=c)
    d.rectangle((0, HOR - 100, W, HOR + 30), fill=(60, 80, 130))
    for yy_ in range(HOR - 94, HOR + 30, 10): d.line((W / 2 - 300, yy_, W / 2 + 300, yy_), fill=(255, 180, 110), width=2)
    for i in range(11):
        bx = 40 + i * 98 + rng.uniform(-10, 10); by = HOR + 10
        d.polygon([(bx - 34, by - 18), (bx + 34, by - 18), (bx + 24, by), (bx - 24, by)], fill=(240, 240, 240))
        d.line((bx, by - 18, bx, by - 220 - rng.uniform(0, 60)), fill=(40, 34, 40), width=3)
    _ground(d, (196, 170, 140), (130, 110, 96), 0.05)
    for z in np.arange(0.6, 5, 0.35):
        d.line((proj(-800, z), proj(W + 800, z)), fill=(160, 136, 112), width=2)
    return img

CANAL_N = make_canal("night"); MEDINA_G = make_medina("gold"); MEDINA_N = make_medina("night"); BEACH = make_beach()
BAY_GREY = make_bay("grey"); BAY_N = make_bay("night"); BAY_G = make_bay("gold"); DESERT = make_desert(); HARBOR = make_harbor()
BAYN_ARR = np.asarray(BAY_N.convert("RGB")).astype(np.float32); BAYG_ARR = np.asarray(BAY_G.convert("RGB")).astype(np.float32)

def fireworks(d, tg, amt=1.0):
    for i in range(6):
        ph = (tg * 0.7 + i * 0.37) % 1.6
        if ph > 1.0: continue
        r_ = np.random.default_rng(i * 7 + int((tg * 0.7 + i * 0.37) / 1.6))
        cx, cy = r_.uniform(140, W - 140), r_.uniform(200, 620); col = [(255, 200, 80), (255, 90, 90), (120, 220, 255), (140, 255, 160)][i % 4]
        rad = 40 + 220 * eout(ph)
        c2 = mix((10, 10, 20), col, amt * (1 - ph * 0.8))
        for a in range(0, 360, 20):
            x2 = cx + rad * math.cos(math.radians(a)); y2 = cy + rad * math.sin(math.radians(a)) + 40 * ph * ph
            d.ellipse((x2 - 5, y2 - 5, x2 + 5, y2 + 5), fill=c2)

def train(img, d, tg, k):
    """train qui file sur le pont au fond (départ pour la France)"""
    x0 = lerp(W + 100, -1400, ease(k / 3.0)); y = HOR - 150
    for i in range(5):
        x = x0 + i * 260
        d.rounded_rectangle((x, y - 90, x + 250, y), 16, fill=(220, 226, 236))
        for j in range(4): d.rectangle((x + 20 + j * 56, y - 74, x + 60 + j * 56, y - 44), fill=(255, 210, 130))
        d.rectangle((x, y - 22, x + 250, y - 12), fill=(232, 120, 40))

# --------------------------------------------------------------- scènes v2 (mêmes moments, nouveaux décors)
def s_hook(img, d, tg, k):
    img.paste(CANAL_N); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 250); P(img, W / 2, FEET, 250, "sad"); d = ImageDraw.Draw(img)
    hp = JT.get("rh", (W / 2, FEET - 200)); bag(d, hp[0] + 40 / ZF, hp[1] + 60 / ZF, 120 / ZF)
    snow(d, tg, 1.0)
    topsh(img); d = ImageDraw.Draw(img)
    series_banner(d, tg)
    sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
    text(d, (W / 2, 380), "BLOQUÉ EN", int(fit("BLOQUÉ EN", 120, 1000) * sc), WHITE, BOLD, stroke=8, scol=BG)
    kk = tg - K["hook"] + 0.1; hit = 0.0
    if kk > 0:
        text(d, (W / 2, 540), "RÉSERVE ?", pop(kk, fit("RÉSERVE ?", 170, 1000), 0.25, 0.2), ORANGE, BOLD, stroke=10, scol=BG); hit = max(0, 1 - kk / 0.3)
    badge(d, 260, 720, "20 ANS", kM(tg, "a20"), GOLD, 105)
    k5 = kM(tg, "d5")
    if k5 > 0: hit = max(hit, stamp(img, "5e DIVISION", (W / 2 + 160, 720), 96, -6, k5, ICE))
    return dict(hit=hit)

def s_intro(img, d, tg, k):
    img.paste(MEDINA_G); rays(img, 0.35); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 240, (150, 96, 70)); P(img, W / 2, FEET, 240, run_pose(tg * 6) if WALK else "stand"); d = ImageDraw.Draw(img)
    topsh(img); d = ImageDraw.Draw(img)
    TX(d, 290, "L'HISTOIRE VRAIE", 100, WHITE, k)
    TX(d, 400, "D'UN JOUEUR DE RÉSERVE", 76, AMBER, k - 0.25)
    TX(d, 560, "CASABLANCA, MAROC", 84, ORANGE, kM(tg, "casa"))
    return dict(hit=0.0)

def s_academie(img, d, tg, k):
    img.paste(BEACH); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 240, (170, 120, 80)); P(img, W / 2, FEET, 240, run_pose(k * 8)); d = ImageDraw.Draw(img)
    hp = JT.get("rh", (W / 2, FEET - 200)); ball(d, Q(W / 2 + 70, FEET)[0], Q(W / 2 + 70, FEET)[1] - 20 / ZF, 30 / ZF + 4, WHITE, tg * 9)
    topsh(img, 0.7); d = ImageDraw.Draw(img)
    badge(d, 180, 330, "15 ANS", kM(tg, "a15"), GOLD, 110)
    TX(d, 520, "LA GRANDE ACADÉMIE", 90, WHITE, kM(tg, "academie"))
    TX(d, 630, "DU PAYS", 80, AMBER, kM(tg, "academie") - 0.2)
    return dict(hit=0.0)

def s_strasbourg(img, d, tg, k):
    img.paste(CANAL_N); d = ImageDraw.Draw(img)
    train(img, d, tg, k); d = ImageDraw.Draw(img)
    kr = kM(tg, "reserve2"); hit = 0.0
    shadow(d, W / 2, FEET, 240); P(img, W / 2, FEET, 240, run_pose(k * 6) if kr <= 0 else "sad", winter=True); d = ImageDraw.Draw(img)
    hp = JT.get("rh", (W / 2, FEET - 200))
    if kr <= 0: bag(d, hp[0], hp[1] + 50 / ZF, 120 / ZF)
    snow(d, tg, 1.0)
    topsh(img); d = ImageDraw.Draw(img)
    badge(d, 180, 330, "18 ANS", kM(tg, "a18"), GOLD, 110)
    TX(d, 300, "DIRECTION LA FRANCE", 84, ICE, kM(tg, "strasbourg"), x=W / 2 + 90, maxw=760)
    if kr > 0: hit = stamp(img, "ÉQUIPE RÉSERVE", (W / 2, 520), 104, -5, kr, (255, 70, 60))
    TX(d, 680, "2 SAISONS · 1 BUT", 84, WHITE, kM(tg, "seul"))
    ka = kM(tg, "aucun")
    if ka > 0: hit = max(hit, stamp(img, "0 MATCH PRO", (W / 2, 830), 120, -4, ka, ICE))
    return dict(hit=hit)

def s_avranches(img, d, tg, k):
    img.paste(BAY_GREY); d = ImageDraw.Draw(img)
    k3 = kM(tg, "d3")
    shadow(d, W / 2, FEET, 240, (30, 50, 30)); P(img, W / 2, FEET, 240, run_pose(tg * 5)); d = ImageDraw.Draw(img)
    hp = JT.get("rh", (W / 2, FEET - 200)); bag(d, hp[0], hp[1] + 50 / ZF, 120 / ZF)
    rain(d, tg, 0.5)
    topsh(img, 0.8); d = ImageDraw.Draw(img)
    TX(d, 280, "POUR JOUER…", 100, WHITE, k)
    TX(d, 410, "IL PART EN 3e DIVISION", 80, AMBER, k3)
    TX(d, 520, "UN PETIT CLUB DE NORMANDIE", 62, ICE, kM(tg, "avranches"))
    return dict(hit=0.0)

def s_doute(img, d, tg, k):
    img.paste(BAY_N); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 240); P(img, W / 2, FEET, 240, "shy"); d = ImageDraw.Draw(img)
    rain(d, tg, 1.0)
    topsh(img); d = ImageDraw.Draw(img)
    TX(d, 330, "UN PAS", 130, WHITE, k)
    TX(d, 480, "EN ARRIÈRE ?", 120, ICE, kM(tg, "arriere"))
    return dict(hit=0.0)

def s_cri(img, d, tg, k):
    kb = tg - K["boom"]; kk = max(0.0, kb + 0.06); kr = kM(tg, "remonter")
    c = (W / 2, 900)
    r = eout(max(0, kr) / 1.2) * 2300 if kr > 0 else 0
    img.paste(reveal(BAYN_ARR, BAYG_ARR, c, r)); d = ImageDraw.Draw(img)
    rays(img, min(1, max(0, kr - 0.2) / 0.5)); d = ImageDraw.Draw(img)
    speed_lines(d, c, kr, 44)
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.14, 1.25); d = ImageDraw.Draw(img)
    burst(d, c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    shadow(d, W / 2, FEET, 270)
    pose = POSES["shy"] if kb < 0 else (POSES["shout"] if kr < 0.3 else dict(run_pose(tg * 11), t=20))
    P(img, W / 2, FEET, 270, pose); d = ImageDraw.Draw(img)
    topsh(img, 0.7); d = ImageDraw.Draw(img)
    hit = max(0, 1 - kk / 0.3) if kk > 0 else 0
    e = eout(kk / 0.22) if kk > 0 else 0
    x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr) / 0.22))
    f1 = fit("IL DESCEND…", 130, 900); f2 = pop(kr, fit("POUR MIEUX REMONTER !", 104, 900), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0)
        if kb > 0: text(d, (x1 + o, 420), "IL DESCEND…", f1, cc, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
        if kr > 0: text(d, (x2 - o, 570), "POUR MIEUX REMONTER !", f2, cc if cc != WHITE else GOLD, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

_old_angers = s_angers
def s_angers(img, d, tg, k):
    if kM(tg, "angers") <= 0:
        img.paste(BAY_G); d = ImageDraw.Draw(img)
        shadow(d, W / 2, FEET, 250, (40, 90, 40)); P(img, W / 2, FEET, 250, run_pose(k * 8)); d = ImageDraw.Draw(img)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        TX(d, 280, "UNE SAISON PLEINE", 92, WHITE, k)
        counter(d, 450, 0, 27, kM(tg, "m27"), 0.9, 170, GOLD); TX(d, 570, "MATCHS", 70, WHITE, kM(tg, "m27") - 0.1)
        counter(d, 720, 0, 5, kM(tg, "b5"), 0.5, 150, GOLD); TX(d, 830, "BUTS", 70, WHITE, kM(tg, "b5") - 0.1)
        return dict(hit=0.0)
    return _old_angers(img, d, tg, k)

def s_mondial(img, d, tg, k):
    kd = kM(tg, "demi"); ke = kM(tg, "espagne"); hit = 0.0
    img.paste(DESERT); d = ImageDraw.Draw(img)
    fl = np.random.default_rng(int(tg * 10))
    for _ in range(10):
        fx, fy = fl.uniform(W / 2 - 100, W / 2 + 400), fl.uniform(HOR - 180, HOR - 40); d.ellipse((fx - 5, fy - 5, fx + 5, fy + 5), fill=(255, 255, 255))
    shadow(d, W / 2, FEET, 262, (70, 44, 40))
    P(img, W / 2, FEET - (20 * abs(math.sin(k * 6)) if kd > 0 else 0), 262, ("up" if kd > 0 else run_pose(k * 8))); d = ImageDraw.Draw(img)
    if kd > 0: confetti(d, kd * 0.9, 0.8)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 270, "LA COUPE DU MONDE", 96, WHITE, kM(tg, "coupe"))
    TX(d, 390, "LE MONDE LE DÉCOUVRE", 76, ICE, ke)
    if kd > 0:
        hit = stamp(img, "1re ÉQUIPE AFRICAINE", (W / 2, 560), 96, -4, kd, GOLD)
        TX(d, 700, "EN DEMI-FINALE", 96, GOLD, kd - 0.2)
    return dict(hit=hit, flash=0.3 * max(0, 1 - kd / 0.3) if kd > 0 else 0)

def s_marseille(img, d, tg, k):
    kj = kM(tg, "juin"); kb = kM(tg, "deuxbuts"); hit = 0.0
    img.paste(HARBOR if kj <= 0 else STAD_ENG); d = ImageDraw.Draw(img)
    gx, gy = W / 2 + 140, 1130
    if kj > 0: goal(d, gx, gy, 0.7)
    shadow(d, W / 2 - 100, FEET, 260)
    pose = ("kick" if (kb % 1.2) < 0.35 else "up") if kb > 0 else run_pose(k * 8)
    P(img, W / 2 - 100, FEET, 260, pose); d = ImageDraw.Draw(img)
    if kb > 0:
        s0 = Q(W / 2 - 20, FEET); goal_ball(d, tg, kb % 1.2, s0[0], s0[1], gx - 160, gy - 180)
        confetti(d, kb * 0.9, 0.6)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 270, "UN GRAND CLUB LE RECRUTE", 80, WHITE, k)
    if kj > 0: TX(d, 410, "JUILLET 2026", 120, GOLD, kj, amp=0.3)
    if kb > 0: hit = stamp(img, "2 BUTS EN COUPE DU MONDE", (W / 2, 590), 86, -4, kb, GOLD)
    return dict(hit=hit)

def s_regard(img, d, tg, k):
    kf = kM(tg, "fierte"); hit = 0.0
    img.paste(MEDINA_N); d = ImageDraw.Draw(img)
    fireworks(d, tg, 1.0 if kf > 0 else 0.5)
    shadow(d, W / 2, FEET + 20, 260, (40, 30, 40))
    P(img, W / 2, FEET + 20 - (18 * abs(math.sin(tg * 7)) if kf > 0 else 0), 260, "up" if kf > 0 else "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 250, "LE JOUEUR DE LA RÉSERVE…", 84, WHITE, k)
    if kf > 0: hit = stamp(img, "LA FIERTÉ D'UN PAYS", (W / 2, 420), 110, -4, kf, GOLD)
    return dict(hit=hit, flash=0.4 * max(0, 1 - kf / 0.25) if kf > 0 else 0)

def duo(img, tg, kc, ka):
    """deux panneaux de choix : CACHE (froid) / ASSUME (doré), celui qu'on prononce s'allume"""
    for x, s_, kk, col in ((318, "CACHE", kc, ICE), (762, "ASSUME", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 200 * p, 88 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(96 * p), 335 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "cache1"); ka = kM(tg, "assume1"); ke = kM(tg, "ecris"); hit = 0.0
    img.paste(CAST); J = _H(img, "choix", k, tg)
    if kc > 0: voice(img, J["head"][0], J["head"][1], tg, 1.0 if ka <= 0 else 0.0)
    topsh(img, 0.9); duo(img, tg, kc, ka); d = ImageDraw.Draw(img)
    text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    kq = kM(tg, "accentq")
    if kq > 0: TX(d, 410, "TON ACCENT, TU LE…", 88, WHITE, kq)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_question(img, d, tg, k):
    img.paste(BOUL); dim(img, 0.6); d = ImageDraw.Draw(img)
    MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0); gx, gy = proj(C + 330, 1.5); PIC(img, gx, gy, HREF / 1.5, 180, "fist", 0, tg)
    return dict(hit=0.0)

def s_you(img, d, tg, k):
    kv = kM(tg, "attendant"); hit = 0.0
    img.paste(CANAL_N); d = ImageDraw.Draw(img)
    snow(d, tg, 0.7)
    shadow(d, W / 2, FEET, 262)
    P(img, W / 2, FEET, 262, blend_pose(POSES["stand"], POSES["point"], eout(max(0, k) / 0.4)))
    dim(img, 0.25); topsh(img); d = ImageDraw.Draw(img)
    text(d, (W / 2, 300), "ET TOI ?", int(150 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    TX(d, 470, "TU VAS RESTER SUR LE BANC", 76, WHITE, kM(tg, "attendant") - 0.6)
    if kv > 0: hit = stamp(img, "EN ATTENDANT QU'ON T'APPELLE ?", (W / 2, 620), 74, -4, kv, GOLD)
    return dict(hit=hit)

STAD_AMAT = MEDINA_N   # fonds des scènes abonne / question / logo : toits de la ville la nuit (au lieu du stade)

SCENES = {"hook": s_hook, "intro": s_intro, "academie": s_academie, "strasbourg": s_strasbourg, "avranches": s_avranches, "doute": s_doute, "cri": s_cri,
          "angers": s_angers, "mondial": s_mondial, "marseille": s_marseille, "regard": s_regard, "abonne": s_abonne, "question": s_question, "logo": s_logo}
BGLEVEL = {}
def scenery(level): return Image.new("RGBA", (W, H), BG + (255,))

# --------------------------------------------------------------- textes
def _core(wd): return "".join(ch for ch in wd.lower() if ch.isalnum() or ch in "éèàùêâîôûç")
KEYW = {_core(w) for w in TJ["keywords"]}

def sub_img(txt, size=54, stroke=7, maxw=960):
    font = F(BOLD, size); d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    lines = [[]]
    for wd in txt.split():
        if d.textlength(" ".join(lines[-1] + [wd]).upper(), font=font) > maxw and lines[-1]: lines.append([wd])
        else: lines[-1].append(wd)
    lh = int(size * 1.28)
    im = Image.new("RGBA", (W, lh * len(lines) + stroke * 4), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    sp = d.textlength(" ", font=font)
    for kk, ln in enumerate(lines):
        words = [(w.upper() if _core(w) in KEYW else w, _core(w) in KEYW) for w in ln]
        tw = sum(d.textlength(w, font=font) for w, _ in words) + sp * (len(words) - 1)
        x = (W - tw) / 2; y = stroke * 2 + kk * lh
        for w, kw in words:
            dr.text((x, y), w, font=font, fill=(ORANGE if kw else (255, 255, 255)) + (255,), stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
            x += d.textlength(w, font=font) + sp
    return im

def headline(lines, size=96, stroke=8):
    size = min(fit(t, size, 860) for t, _ in lines)
    font = F(BOLD, size); lh = int(size * 1.12)
    im = Image.new("RGBA", (W, lh * len(lines) + stroke * 4), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    for kk, (txt, col) in enumerate(lines):
        dr.text((W / 2, stroke * 2 + kk * lh + lh / 2), txt, font=font, fill=col + (255,), anchor="mm", stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
    return im

def cta_img():
    font = F(BOLD, 56); txt = TJ["question"].get("cta", "ÉCRIS-LE EN COMMENTAIRE")
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10))); tw = d.textlength(txt, font=font)
    im = Image.new("RGBA", (W, 230), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.rounded_rectangle(((W - tw) / 2 - 34, 10, (W + tw) / 2 + 34, 104), 26, fill=ORANGE + (255,))
    dr.text((W / 2, 57), txt, font=font, fill=(0, 0, 0, 255), anchor="mm")
    cx = W / 2; dr.polygon([(cx - 46, 130), (cx + 46, 130), (cx, 205)], fill=ORANGE + (255,))
    return im

def paste(img, L, cy, alpha=1.0, scale=1.0):
    if alpha <= 0: return
    if scale != 1.0: L = L.resize((int(L.width * scale), int(L.height * scale)), Image.BILINEAR)
    if alpha < 1:
        a = np.asarray(L).copy(); a[..., 3] = (a[..., 3] * alpha).astype(np.uint8); L = Image.fromarray(a)
    img.alpha_composite(L, (int((W - L.width) / 2), int(cy - L.height / 2)))

# --------------------------------------------------------------- post-traitement
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIGN = (1 - 0.5 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)).clip(0.4, 1)[..., None]
GR = np.random.default_rng(1)

def punch(tg):
    p = 0.0
    for tk in TJ["punches"]:
        dd = tg - tk
        if 0 <= dd < 0.5: p = max(p, math.exp(-dd * 8))
    return p

def post(arr, tg, zoom, shake, flash, shot=0, cur=0):
    a = arr.astype(np.float32)
    # étalonnage ciné : ombres sarcelle, hautes lumières orangées, contraste
    lum = a.mean(axis=2, keepdims=True) / 255.0
    a = a * (1 - 0.18 * (1 - lum) * np.array([0.6, 0.0, -0.5], np.float32)) * (1 + 0.12 * lum * np.array([0.5, 0.15, -0.35], np.float32))
    a = (a - 128) * 1.12 + 128
    # léger flou de profondeur sur le haut de l'image en plan serré
    if shot:
        b = cv2.GaussianBlur(a, (0, 0), 4)
        m = np.clip((H * 0.42 - yy) / (H * 0.25), 0, 1)[..., None]
        a = a * (1 - 0.7 * m) + b * 0.7 * m
    # fuite de lumière chaude qui balaie
    lx = W * (0.5 + 0.6 * math.sin(tg * 0.35 + cur))
    leak = np.exp(-(((xx - lx) / (W * 0.35)) ** 2 + ((yy - H * 0.2) / (H * 0.35)) ** 2))[..., None]
    a = a + 38 * leak * np.array([1.0, 0.55, 0.15], np.float32)
    if zoom != 1.0 or shake > 0:
        dx = shake * 18 * math.sin(tg * 63); dy = shake * 18 * math.sin(tg * 51 + 1)
        Mx = cv2.getRotationMatrix2D((W / 2, H / 2), shake * 0.8 * math.sin(tg * 40), zoom)
        Mx[0, 2] += dx; Mx[1, 2] += dy
        a = cv2.warpAffine(a, Mx, (W, H), borderMode=cv2.BORDER_REFLECT)
    if flash > 0: a = a + flash * 255 * np.array([1.0, 0.95, 0.85], np.float32)
    a = a * VIGN
    g = GR.normal(0, 5, (H // 2, W // 2)).astype(np.float32)
    a = a + cv2.resize(g, (W, H), interpolation=cv2.INTER_NEAREST)[..., None]
    return np.clip(a, 0, 255).astype(np.uint8)

def render_scene(tg, i):
    s = SCN[i]
    lvl = BGLEVEL.get(s["type"], 0.5)
    img = scenery(lvl); d = ImageDraw.Draw(img)
    R = SCENES[s["type"]](img, d, tg, tg - s["start"]) or {}
    if "bg" in R and abs(R["bg"] - lvl) > 0.04:
        img2 = scenery(R["bg"]); d2 = ImageDraw.Draw(img2); R = SCENES[s["type"]](img2, d2, tg, tg - s["start"]) or {}; img = img2
    return img, R

WORDS = json.load(open("words.json"))["words"]
KAR_PENDING = []
def SC_TYPE(i): return SCN[i]["type"]
CHUNKS = []
_cur = []
for w in WORDS:
    _cur.append(w)
    if len(_cur) == 3 or w["text"][-1] in ".?!,:…":
        CHUNKS.append(_cur); _cur = []
if _cur: CHUNKS.append(_cur)
YEL = (255, 214, 10)
def karaoke(tg):
    for ch in CHUNKS:
        if ch[0]["start"] - 0.02 <= tg < ch[-1]["end"] + 0.12:
            break
    else:
        return None
    size = 92; font = F(BOLD, size); d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    ws = [w["text"].upper() for w in ch]
    while sum(d.textlength(x, font=font) for x in ws) + 30 * (len(ws) - 1) > 980 and size > 50:
        size -= 6; font = F(BOLD, size)
    tw = sum(d.textlength(x, font=font) for x in ws) + 30 * (len(ws) - 1)
    im = Image.new("RGBA", (W, int(size * 1.6)), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    x = (W - tw) / 2; act = None
    for w, txt in zip(ch, ws):
        on = w["start"] <= tg < (w["end"] + 0.05)
        col = YEL if on else (255, 255, 255)
        if on: act = w
        dr.text((x, size * 0.2), txt, font=font, fill=col + (255,), stroke_width=10, stroke_fill=(0, 0, 0, 255))
        x += d.textlength(txt, font=font) + 30
    sc = 1.0
    if act is not None: sc = 1.0 + 0.08 * math.exp(-(tg - act["start"]) * 14)
    return (im, H * 0.70, sc)

def main(timing, out, t_from=0.0, t_to=None, every=1):
    subs = TJ["subs"]; simgs = [sub_img(s["text"]) for s in subs]
    Q = TJ["question"]
    H1 = headline([(l, (255, 255, 255)) for l in Q["lines"]]); H2 = headline([(Q["highlight"], ORANGE)], 120)
    CTA = cta_img()
    slog1 = headline([("Change ton mental.", (255, 255, 255))], 66, 6); slog2 = headline([("Change ta vie.", (255, 255, 255))], 66, 6)
    t_to = END if t_to is None else t_to
    ff = None
    if out.endswith(".mp4"):
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                               "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    XF = 0.22; t0 = time.time()
    for n, fi in enumerate(range(int(t_from * FPS), int(math.ceil(t_to * FPS)), every)):
        tg = fi / FPS
        cur = max(i for i, s in enumerate(SCN) if s["start"] <= tg + 1e-6)
        img, R = render_scene(tg, cur)
        lt = tg - SCN[cur]["start"]
        if cur > 0 and lt < XF:
            prev, _ = render_scene(tg, cur - 1)
            img = Image.blend(prev, img, ease(lt / XF))
        hit = R.get("hit", 0.0); shake = R.get("shake", 0.0) * 0.6 + 0.25 * hit
        zoom = 1.0 + 0.035 * min(1.0, lt / 4.0) + 0.03 * max(hit, punch(tg))
        if K["q_line1"] - 0.05 <= tg < SC["logo"]:
            k1 = tg - K["q_line1"]
            paste(img, H1, H * 0.15, min(1, k1 / 0.12), 1.0 + 0.12 * math.exp(-k1 * 9))
            if tg >= K["q_line2"]:
                k2 = tg - K["q_line2"]; paste(img, H2, H * 0.265, min(1, k2 / 0.1), 1.0 + 0.2 * math.exp(-k2 * 9))
            if tg >= K["q_cta"] - 0.25:
                k3 = tg - (K["q_cta"] - 0.25); paste(img, CTA, H * 0.62 + 10 * math.sin(tg * 9), min(1, k3 / 0.12), 1.0 + 0.1 * math.exp(-k3 * 8))
        if tg >= SC["logo"]:
            fade = R.get("fade", 1.0)
            paste(img, slog1, H * 0.62, ease((tg - K["slogan1"] + 0.1) / 0.3) * fade)
            paste(img, slog2, H * 0.67, ease((tg - K["slogan2"] + 0.1) / 0.3) * fade)
        else:
            if not (K["q_line1"] - 0.05 <= tg < K["q_cta"] - 0.3):
                kar = karaoke(tg)
                if kar is not None: KAR_PENDING.append(kar)
        # coupes rapides : recadrage serré / large qui alterne toutes les ~1,8 s dans une même scène
        shot = int(lt / 1.8) % 2 if SC_TYPE(cur) not in ("question", "logo", "abonne") else 0
        zoom *= 1.0 + 0.08 * shot
        arr = post(np.asarray(img.convert("RGB")), tg, zoom, shake, R.get("flash", 0.0), shot, cur)
        if KAR_PENDING:
            im2 = Image.fromarray(arr).convert("RGBA")
            for L, cy, sc in KAR_PENDING: paste(im2, L, cy, 1.0, sc)
            KAR_PENDING.clear(); arr = np.asarray(im2.convert("RGB"))
        if ff: ff.stdin.write(arr.tobytes())
        else: cv2.imwrite(f"{out}/f_{fi:04d}.png", cv2.cvtColor(arr, cv2.COLOR_RGB2BGR))
        if n % 60 == 0: print(f"frame {fi} t={tg:.2f}s  {time.time() - t0:.0f}s écoulées", flush=True)
    if ff: ff.stdin.close(); ff.wait()

# =============================================================== MISE EN SCÈNE 3D (10/11/2026, demande utilisateur : « vraie animation 3D, il se déplace dans tous les sens »)
# 1) Le héros vit sur un sol en PERSPECTIVE : profondeur ZF (1 = plan de référence, > 1 = plus loin, < 1 = plus près de la caméra),
#    décalage latéral DX (monde) et saut JMP ; taille, position et ombre sont projetées (point de fuite = horizon HOR).
# 2) La CAMÉRA bouge sur le monde (avant les textes) : travelling avant/arrière, panoramique, orbite (yaw), plongée/contre-plongée (pitch),
#    roulis et caméra à l'épaule, via une homographie (cv2.warpPerspective).
ZF = 1.0; DX = 0.0; JMP = 0.0; WALK = False; TG = 0.0; CAM = None
def Q(x, y):
    return (W / 2 + (x + DX - W / 2) / ZF, HOR + (y - HOR) / ZF - JMP)
_P2 = P; _SH2 = shadow; _BA2 = band_on_arm; _TR2 = trophy; _TOP2 = topsh
def P(img, x, y, s, pose, winter=False, fixed=False, **kw):
    if not fixed:
        x, y = Q(x, y); s = s / ZF
        if WALK: pose = run_pose(TG * 7.5)
    _P2(img, x, y, s, pose, winter=winter, **kw)
def shadow(d, x, y, s, col=SNOW_SH, fixed=False):
    if not fixed:
        x, y = Q(x, y); y += JMP; s = s / ZF * (1 - min(0.5, JMP / 400))
    _SH2(d, x, y, s, col)
def band_on_arm(d, s, k=1.0): _BA2(d, s / ZF, k)
def trophy(d, cx, cy, s=1.0, col=GOLD): _TR2(d, cx, cy, s / ZF, col)
def footprints(d, xa, xb, y, col=(170, 186, 214), step=44): return   # remplacées : la trace suivrait le héros en profondeur

def _seg(k, pts):
    """interpolation lissée d'une trajectoire [(t, zf, dx, jmp), ...] ; renvoie zf, dx, jmp, vitesse"""
    if k <= pts[0][0]: a = pts[0]; return a[1], a[2], a[3], 0.0
    for a, b in zip(pts, pts[1:]):
        if k <= b[0]:
            u = ease((k - a[0]) / max(1e-3, b[0] - a[0]))
            sp = abs(b[1] - a[1]) * 40 + abs(b[2] - a[2]) / 10
            return lerp(a[1], b[1], u), lerp(a[2], b[2], u), lerp(a[3], b[3], u), sp if 0 < u < 1 else 0.0
    b = pts[-1]; return b[1], b[2], b[3], 0.0

def MK_(n, d=0.0): return M(n, 99) - d
def PATH(typ, k, tg):
    st = SC[typ]
    if typ == "hook":       return _seg(k, [(0, 1.05, 0, 0), (3.5, 1.35, 0, 0)]) + (False,)
    if typ == "intro":      return _seg(k, [(0, 2.6, -250, 0), (2.4, 1.05, 100, 0)]) + (k < 2.4,)
    if typ == "academie":   return _seg(k, [(0, 0.95, 280, 0), (2.6, 2.2, -200, 0)]) + (False,)
    if typ == "strasbourg":
        r = MK_("reserve2") - st
        if k < r: return _seg(k, [(0, 2.8, -200, 0), (r, 1.2, 80, 0)]) + (False,)
        return _seg(k, [(r, 1.2, 80, 0), (r + 2, 1.5, 80, 0)]) + (False,)
    if typ == "avranches":  return (1.05 + 0.08 * math.sin(k * 2), 0.0, 0.0, 0.0, False)
    if typ == "doute":      return _seg(k, [(0, 1.0, 0, 0), (2.0, 1.4, 0, 0)]) + (False,)
    if typ == "cri":
        r = MK_("remonter") - st
        return _seg(k, [(0, 1.8, 0, 0), (r, 1.8, 0, 0), (r + 1.1, 0.85, 0, 0)]) + (False,)
    if typ == "angers":
        a = MK_("angers") - st
        if k < a: return _seg(k, [(0, 2.4, -260, 0), (a, 1.1, 120, 0)]) + (False,)
        m = MK_("marque") - st
        return _seg(k, [(a, 2.6, 300, 0), (m - 0.1, 1.1, 0, 0)]) + (False,)
    if typ == "mondial":    return _seg(k, [(0, 2.6, -200, 0), (3.0, 1.0, 0, 0)]) + (False,)
    if typ == "marseille":  return _seg(k, [(0, 2.4, 260, 0), (2.5, 1.1, 0, 0)]) + (False,)
    if typ == "regard":     return _seg(k, [(0, 2.0, 0, 0), (2.4, 1.0, 0, 0)]) + (k < 2.4,)
    if typ == "you":        return _seg(k, [(0, 1.35, -150, 0), (2.0, 0.88, 60, 0)]) + (False,)
    return (1.0, 0.0, 0.0, 0.0, False)

def CAMF(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1))
    dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "hook":       return (lerp(1.3, 1.1, u), lerp(60, -40, u) + hh[0], lerp(60, 0, u) + hh[1], lerp(0.07, -0.03, u), -0.02, lerp(-1.5, 0, u))
    if typ == "intro":      return (lerp(1.08, 1.18, u), lerp(-90, 60, u), hh[1], lerp(0.08, -0.04, u), -0.04, 0.0)
    if typ == "academie":   return (lerp(1.06, 1.2, u), lerp(70, -70, u) + hh[0], lerp(40, -20, u), lerp(-0.07, 0.07, u), 0.06, 0.0)
    if typ == "strasbourg": return (lerp(1.06, 1.2, u), hh[0] * 2, lerp(0, -40, u), lerp(-0.06, 0.06, u), 0.0, 1.0 * math.sin(tg * 2))
    if typ == "avranches":  return (1.1, hh[0], hh[1] + lerp(0, 40, u), 0.05 * math.sin(k * 0.7), -0.04, 0.0)
    if typ == "doute":      return (lerp(1.22, 1.08, u), lerp(80, -60, u) + hh[0], hh[1], lerp(-0.08, 0.06, u), -0.05, lerp(1.5, 0, u))
    if typ == "cri":
        kb = max(0.0, tg - M("remonter", 99))
        orb = math.sin(min(1, kb / 1.8) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    if typ == "angers":
        m = tg - M("marque", 99)
        if m > 0: return (lerp(1.08, 1.22, ease(m / 2.5)), hh[0], lerp(0, 70, ease(m / 2.5)), 0.08 * math.sin(m), 0.08, 0.0)
        return (lerp(1.2, 1.08, u), lerp(-80, 40, u) + hh[0], hh[1], lerp(-0.08, 0.04, u), 0.0, 1.2 * math.sin(tg * 3))
    if typ == "mondial":    return (lerp(1.08, 1.2, u), lerp(100, -80, u) + hh[0], hh[1], lerp(0.07, -0.07, u), 0.0, 0.0)
    if typ == "marseille":  return (lerp(1.2, 1.08, u), lerp(-80, 40, u) + hh[0], hh[1], lerp(-0.08, 0.04, u), 0.04, 0.0)
    if typ == "regard":     return (lerp(1.18, 1.06, u), hh[0], lerp(-40, 30, u), lerp(0.08, -0.06, u), 0.05, 0.0)
    if typ == "you":        return (lerp(1.06, 1.16, u), lerp(-60, 30, u) + hh[0], hh[1], lerp(0.06, -0.04, u), 0.0, 0.0)
    return None

def _cam_warp(img):
    if CAM is None: return
    z, px, py, yaw, pitch, roll = CAM
    z = max(z, 1.0 + 1.6 * abs(yaw) + 1.4 * abs(pitch) + 0.02 + (abs(px) / (W * 0.5)) * 0.5 + (abs(py) / (H * 0.5)) * 0.5)
    src = np.float32([[0, 0], [W, 0], [W, H], [0, H]])
    cx, cy = W / 2, H / 2
    # trapèze : orbite (yaw) = côtés gauche/droit de hauteurs différentes ; pitch = haut/bas de largeurs différentes
    pts = []
    for (x, y) in src:
        nx, ny = (x - cx) / (W / 2), (y - cy) / (H / 2)
        sy = 1 + yaw * nx; sx = 1 + pitch * ny
        pts.append((nx * sx, ny * sy))
    a = math.radians(roll); ca, sa = math.cos(a), math.sin(a)
    dst = np.float32([[cx + z * (W / 2) * (ca * X - sa * Y * H / W) + px, cy + z * (H / 2) * (sa * X * W / H + ca * Y) + py] for X, Y in pts])
    Hm = cv2.getPerspectiveTransform(src, dst)
    arr = np.asarray(img)
    out = cv2.warpPerspective(arr, Hm, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    img.paste(Image.fromarray(out))

def topsh(img, a=1.0):
    """frontière monde / textes : la caméra 3D s'applique au monde, puis l'ombre du haut"""
    _cam_warp(img); _TOP2(img, a)

_RS2 = render_scene
def render_scene(tg, i):
    global ZF, DX, JMP, WALK, TG, CAM
    s = SCN[i]; k = tg - s["start"]; TG = tg
    zf, dx, jm, sp, wk = PATH(s["type"], k, tg)
    ZF, DX, JMP, WALK = zf, dx, jm, bool(wk)
    CAM = CAMF(s["type"], k, tg)
    try:
        return _RS2(tg, i)
    finally:
        ZF, DX, JMP, WALK, CAM = 1.0, 0.0, 0.0, False, None


# =============================================================== ép. 18 (25/11/2026) — Eliud Kipchoge « Pas sélectionné ? » (athlétisme, hors football)
# Décors NOUVEAUX : hauts plateaux du Kenya (collines vertes, rangs de thé, piste de terre rouge, acacias, toits de tôle) aube / nuit / doré,
# STADE D'ATHLÉTISME (piste rouge en perspective, couloirs, projecteurs) nuit / pluie / doré, grande AVENUE DE MARATHON (immeubles, barrières,
# bornes kilométriques, arche d'arrivée générique) aube / doré. Aucun logo, drapeau, nom de marque ni de course à l'écran.
RED2 = (255, 70, 60)
SILVER = (214, 220, 230); BRONZE = (205, 127, 50)
RAINP = [(np.random.default_rng(i).uniform(0, W), np.random.default_rng(i + 77).uniform(0, H), np.random.default_rng(i + 5).uniform(0.5, 1)) for i in range(170)]

def rainfall(d, tg, amt=1.0):
    for x0, y0, sp in RAINP:
        y = (y0 + tg * 1500 * sp) % H; x = (x0 - (y - y0) * 0.12) % W
        d.line((x, y, x - 8, y + 46 * sp), fill=mix((40, 50, 70), (190, 205, 235), amt * sp), width=2)

def acacia(d, x, by, s, c):
    d.line((x, by, x + 10 * s, by - 160 * s), fill=c, width=max(2, int(12 * s)))
    d.line((x + 10 * s, by - 150 * s, x - 60 * s, by - 210 * s), fill=c, width=max(2, int(8 * s)))
    d.line((x + 10 * s, by - 150 * s, x + 80 * s, by - 215 * s), fill=c, width=max(2, int(8 * s)))
    d.ellipse((x - 170 * s, by - 275 * s, x + 190 * s, by - 190 * s), fill=c)

def make_highlands(mode="dawn"):
    """hauts plateaux du Kenya : collines en couches, rangs de thé, maisons à toit de tôle, acacias, piste de terre rouge vers l'horizon"""
    night = mode == "night"; gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    top = (16, 18, 52) if night else ((120, 70, 120) if gold else (70, 90, 160))
    bot = (50, 40, 90) if night else ((255, 190, 110) if gold else (255, 176, 120))
    _grad(d, 0, HOR, top, bot, 1.1)
    if night: _stars(d, 120, 560, 31)
    else:
        _glow(img, (W / 2 - 300, HOR - 520, W / 2 + 300, HOR + 60), (255, 200, 130), 220, 80); d = ImageDraw.Draw(img)
        d.ellipse((W / 2 - 95, HOR - 300, W / 2 + 95, HOR - 110), fill=(255, 226, 160))
    rng = np.random.default_rng(3)
    layers = [((70, 90, 120), (24, 30, 60), (150, 110, 120), 160), ((50, 90, 80), (16, 28, 40), (120, 110, 70), 90), ((40, 110, 60), (12, 30, 30), (110, 130, 50), 30)]
    for li, (cd, cn, cg, base) in enumerate(layers):
        c = cn if night else (cg if gold else cd)
        pts = [(0, H)]
        for x in range(0, W + 41, 40):
            pts.append((x, HOR - base + 50 * math.sin(x / (170 + 60 * li) + li * 2) + 22 * math.sin(x / 61 + li)))
        pts.append((W, H)); d.polygon(pts, fill=c)
        if li == 1:   # maisons à toit de tôle sur la colline du milieu
            for hx in (180, 300, 760, 880):
                hy = HOR - base + 50 * math.sin(hx / 230 + 2) + 22 * math.sin(hx / 61 + 1) + 6
                d.rectangle((hx - 34, hy - 40, hx + 34, hy), fill=(70, 50, 40) if not night else (30, 26, 30))
                d.polygon([(hx - 44, hy - 38), (hx, hy - 66), (hx + 44, hy - 38)], fill=(170, 176, 186) if not night else (60, 64, 80))
                if night: d.rectangle((hx - 8, hy - 28, hx + 6, hy - 12), fill=(255, 200, 110))
    # sol : champs de thé (rangs verts) de part et d'autre d'une piste de terre rouge
    _ground(d, (60, 120, 60) if not night else (18, 36, 30), (30, 80, 40) if not night else (8, 20, 18), 0.0)
    if gold: _ground(d, (150, 140, 60), (90, 90, 40), 0.0)
    rowc = (40, 96, 46) if not night else (12, 28, 22)
    for xw in np.arange(-2400, W + 2500, 150):
        d.line((proj(xw, 0.55), proj(xw, 12)), fill=rowc, width=6)
    road = (196, 96, 56) if not night else (70, 40, 34)
    if gold: road = (230, 130, 70)
    d.polygon([proj(W / 2 - 230, 0.5), proj(W / 2 + 230, 0.5), proj(W / 2 + 230, 14), proj(W / 2 - 230, 14)], fill=road)
    for z in np.arange(0.7, 12, 0.5):   # ornières
        a = proj(W / 2 - 90, z); b = proj(W / 2 - 90, z + 0.25); d.line((a, b), fill=mix(road, (0, 0, 0), 0.18), width=max(1, int(6 / z)))
        a = proj(W / 2 + 90, z); b = proj(W / 2 + 90, z + 0.25); d.line((a, b), fill=mix(road, (0, 0, 0), 0.18), width=max(1, int(6 / z)))
    tc = (30, 40, 30) if not night else (8, 10, 18)
    if gold: tc = (70, 50, 40)
    for xw, z in ((-420, 1.5), (W + 380, 2.0), (-200, 4.0), (W + 160, 5.5)):
        q = proj(xw, z); acacia(d, q[0], q[1], 1.6 / z, tc)
    if not night:   # brume du matin
        _glow(img, (-100, HOR - 120, W + 100, HOR + 120), (255, 236, 220), 70, 40)
    return img

def make_track(mode="night"):
    """stade d'athlétisme : piste rouge en perspective (couloirs blancs), pelouse intérieure, tribunes à points, projecteurs"""
    gold = mode == "gold"; rainy = mode == "rain"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (8, 10, 26) if not gold else (90, 60, 110), (26, 30, 60) if not gold else (255, 170, 100), 1.1)
    if gold:
        _glow(img, (W / 2 - 260, HOR - 420, W / 2 + 260, HOR + 40), (255, 214, 150), 220, 70); d = ImageDraw.Draw(img)
    rng = np.random.default_rng(5)
    for row in range(10):   # tribunes
        y = HOR - 330 + row * 28
        for xx in np.arange(rng.uniform(0, 18), W, 20):
            if gold or rng.random() < (0.25 if rainy else 0.45):
                c = mix((255, 220, 160), (210, 90, 70), rng.random()) if gold else (44, 50, 78)
                d.ellipse((xx, y, xx + 9, y + 11), fill=c)
    d.rectangle((0, HOR - 50, W, HOR), fill=(30, 34, 56) if not gold else (120, 70, 60))
    for xx, hh in ((110, 560), (W - 110, 560)):   # pylônes
        d.line((xx, HOR - 50, xx, HOR - hh), fill=(40, 44, 60), width=12)
        d.rectangle((xx - 70, HOR - hh - 60, xx + 70, HOR - hh), fill=(50, 54, 70))
        on = not rainy or True
        _glow(img, (xx - 170, HOR - hh - 160, xx + 170, HOR - hh + 90), (255, 250, 230) if not gold else (255, 230, 180), 200 if not rainy else 120, 30); d = ImageDraw.Draw(img)
        for i in range(3): d.rectangle((xx - 60 + i * 42, HOR - hh - 50, xx - 26 + i * 42, HOR - hh - 10), fill=(255, 252, 235))
    # sol : pelouse intérieure loin, piste rouge au premier plan
    _ground(d, (30, 90, 50) if not gold else (110, 150, 60), (14, 50, 30) if not gold else (70, 110, 40), 0.05)
    tr = (178, 58, 44) if not gold else (230, 96, 60)
    if rainy: tr = (120, 40, 36)
    d.polygon([proj(-2600, 0.5), proj(W + 2600, 0.5), proj(W + 2600, 3.2), proj(-2600, 3.2)], fill=tr)
    lc = (240, 240, 236) if not gold else (255, 244, 220)
    for z in (0.62, 0.8, 1.05, 1.4, 1.9, 2.6, 3.2):   # couloirs (lignes horizontales en perspective)
        d.line((proj(-2600, z), proj(W + 2600, z)), fill=lc, width=max(2, int(7 / z)))
    a = proj(W / 2 + 140, 0.5); b = proj(W / 2 + 140, 3.2); d.line((a, b), fill=lc, width=8)   # ligne d'arrivée
    if rainy:   # reflets des projecteurs sur la piste mouillée
        for xx in (110, W - 110):
            _glow(img, (xx - 60, HOR + 60, xx + 60, H - 200), (255, 240, 220), 40, 30)
    return img

def make_avenue(mode="dawn"):
    """grande avenue de marathon : immeubles des deux côtés, barrières, spectateurs, arche d'arrivée générique au loin"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (70, 90, 160) if not gold else (110, 70, 120), (255, 190, 140) if not gold else (255, 200, 120), 1.1)
    _glow(img, (W / 2 - 220, HOR - 380, W / 2 + 220, HOR + 20), (255, 224, 170), 200, 60); d = ImageDraw.Draw(img)
    rng = np.random.default_rng(14)
    for side in (-1, 1):   # immeubles en perspective
        for i, z in enumerate(np.arange(1.0, 9.0, 0.9)):
            z2 = z + 0.8
            xin = W / 2 + side * 330; xout = W / 2 + side * 1500
            a = proj(xin, z); b = proj(xin, z2); hb = 900 + 300 * rng.random()
            c = mix((70, 64, 90), (200, 150, 140), 0.55 if gold else 0.35) if i % 2 else mix((60, 60, 84), (190, 140, 130), 0.5 if gold else 0.3)
            ta = (a[0], HOR - (HOR - a[1]) * 0 - hb / z); tb = (b[0], HOR - hb / z2)
            d.polygon([a, b, tb, ta], fill=c)
            for f in np.arange(0.15, 0.95, 0.12):   # fenêtres
                ya = lerp(a[1], ta[1], f); yb = lerp(b[1], tb[1], f)
                d.line(((a[0] * 0.8 + b[0] * 0.2), ya * 0.8 + yb * 0.2, (a[0] * 0.3 + b[0] * 0.7), ya * 0.3 + yb * 0.7), fill=(255, 220, 160) if gold else (220, 210, 200), width=max(1, int(8 / z)))
    _ground(d, (84, 86, 100) if not gold else (170, 130, 110), (50, 52, 64) if not gold else (120, 90, 80), 0.0)
    d.polygon([proj(W / 2 - 320, 0.5), proj(W / 2 + 320, 0.5), proj(W / 2 + 320, 12), proj(W / 2 - 320, 12)], fill=(64, 66, 80) if not gold else (150, 110, 96))
    for z in np.arange(0.6, 12, 0.7):   # ligne bleue centrale (tracé) en pointillés
        d.line((proj(W / 2, z), proj(W / 2, z + 0.35)), fill=(90, 170, 255), width=max(2, int(10 / z)))
    for side in (-1, 1):   # barrières + spectateurs
        for z in np.arange(0.7, 9, 0.35):
            q = proj(W / 2 + side * 330, z); h_ = 70 / z
            d.line((q[0], q[1], q[0], q[1] - h_), fill=(200, 200, 210), width=max(1, int(4 / z)))
            for j in range(2):
                cc = mix((255, 200, 140), (60, 70, 120), rng.random()) if gold else mix((40, 44, 70), (150, 120, 140), rng.random())
                hx = q[0] + side * (20 + 30 * j) / z
                d.ellipse((hx - 14 / z, q[1] - h_ - 60 / z, hx + 14 / z, q[1] - h_ - 32 / z), fill=cc)
                d.rectangle((hx - 16 / z, q[1] - h_ - 32 / z, hx + 16 / z, q[1] - h_ + 10 / z), fill=cc)
        a = proj(W / 2 + side * 330, 0.7); b = proj(W / 2 + side * 330, 9); d.line((a[0], a[1] - 70 / 0.7, b[0], b[1] - 70 / 9), fill=(220, 220, 230), width=3)
    # arche d'arrivée générique (sans texte de marque)
    a = proj(W / 2 - 360, 7.5); b = proj(W / 2 + 360, 7.5); hh = 420 / 7.5
    d.rectangle((a[0] - 14, a[1] - hh, a[0], a[1]), fill=(230, 230, 236)); d.rectangle((b[0], b[1] - hh, b[0] + 14, b[1]), fill=(230, 230, 236))
    d.rectangle((a[0] - 14, a[1] - hh - 18, b[0] + 14, a[1] - hh), fill=(240, 150, 30))
    return img

HIGH_D = make_highlands("dawn"); HIGH_N = make_highlands("night"); HIGH_G = make_highlands("gold")
TRACK_N = make_track("night"); TRACK_R = make_track("rain"); TRACK_G = make_track("gold")
AVE_D = make_avenue("dawn"); AVE_G = make_avenue("gold")
TRR_ARR = np.asarray(TRACK_R.convert("RGB")).astype(np.float32); AVG_ARR = np.asarray(AVE_G.convert("RGB")).astype(np.float32)

def series_banner(d, tg):
    if tg > 4.0 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 3.65) / 0.35)
    y = -150 + 220 * e - 260 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 18", 40, GOLD, MONO)

def medal(d, cx, cy, r, col, k=1.0):
    """médaille générique : ruban en V + disque (sans inscription)"""
    if k <= 0: return
    s = eout(min(1, k / 0.25)); r = r * (0.4 + 0.6 * s)
    d.polygon([(cx - r * 0.7, cy - r * 2.4), (cx - r * 0.15, cy - r * 2.4), (cx + r * 0.25, cy - r * 0.6), (cx - r * 0.2, cy - r * 0.6)], fill=(40, 110, 200))
    d.polygon([(cx + r * 0.7, cy - r * 2.4), (cx + r * 0.15, cy - r * 2.4), (cx - r * 0.25, cy - r * 0.6), (cx + r * 0.2, cy - r * 0.6)], fill=(220, 60, 60))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col, outline=mix(col, (0, 0, 0), 0.35), width=max(2, int(r / 8)))
    d.ellipse((cx - r * 0.62, cy - r * 0.62, cx + r * 0.62, cy + r * 0.62), outline=mix(col, (255, 255, 255), 0.4), width=max(2, int(r / 12)))

def board(img, d, cx, cy, k, hl_k):
    """tableau de résultats générique : 8 lignes sans nom, la 7e s'allume en rouge"""
    if k <= 0: return 0.0
    a = eout(min(1, k / 0.3)); w, h = 760, 520
    y0 = cy - h / 2 + 60 * (1 - a)
    d.rounded_rectangle((cx - w / 2, y0, cx + w / 2, y0 + h), 26, fill=(14, 18, 30), outline=(120, 130, 160), width=4)
    text(d, (cx, y0 + 46), "RÉSULTATS", 50, WHITE, MONO)
    hit = 0.0
    for i in range(8):
        yy = y0 + 100 + i * 50
        on = i == 6 and hl_k > 0
        if on:
            d.rectangle((cx - w / 2 + 14, yy - 22, cx + w / 2 - 14, yy + 22), fill=(170, 30, 30)); hit = max(0, 1 - hl_k / 0.3)
        text(d, (cx - w / 2 + 70, yy), f"{i + 1}", 38, GOLD if i < 3 else (WHITE if on else GREY), MONO)
        d.rounded_rectangle((cx - w / 2 + 130, yy - 9, cx - w / 2 + 130 + (420 if not on else 300), yy + 9), 9, fill=(255, 255, 255) if on else (60, 66, 90))
        if i < 3: d.ellipse((cx + w / 2 - 96, yy - 14, cx + w / 2 - 68, yy + 14), fill=(60, 220, 120))
        if on: text(d, (cx + w / 2 - 110, yy), "NON", 34, WHITE, BOLD)
    return hit

def bigclock(d, cx, cy, s, k, size, col, glow=None):
    if k <= 0: return
    sz = pop(k, size, 0.2, 0.25)
    d.rounded_rectangle((cx - 470, cy - sz * 0.62, cx + 470, cy + sz * 0.62), 30, fill=(10, 12, 22), outline=col, width=6)
    text(d, (cx, cy), s, fit(s, sz, 880, MONO), col, MONO)

def kmpost(d, xw, z, label_):
    q = proj(xw, z); s = 1 / z
    d.line((q[0], q[1], q[0], q[1] - 260 * s), fill=(220, 220, 230), width=max(2, int(10 * s)))
    d.rounded_rectangle((q[0] - 120 * s, q[1] - 380 * s, q[0] + 120 * s, q[1] - 250 * s), int(18 * s), fill=(240, 150, 30))
    text(d, (q[0], q[1] - 315 * s), label_, max(8, int(80 * s)), BG, BOLD)

def s_hook(img, d, tg, k):
    img.paste(TRACK_R); d = ImageDraw.Draw(img); rainfall(d, tg, 0.8)
    shadow(d, W / 2, FEET, 250); P(img, W / 2, FEET, 250, "sad"); d = ImageDraw.Draw(img)
    topsh(img); d = ImageDraw.Draw(img)
    series_banner(d, tg)
    sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
    text(d, (W / 2, 420), "PAS", int(150 * sc), WHITE, BOLD, stroke=8, scol=BG)
    kk = kM(tg, "sel1"); hit = 0.0
    text(d, (W / 2, 580), "SÉLECTIONNÉ ?", pop(max(kk, 0.01), fit("SÉLECTIONNÉ ?", 150, 1000), 0.25, 0.2), ORANGE, BOLD, stroke=10, scol=BG)
    hit = max(0, 1 - max(0, tg) / 0.3)
    k27 = kM(tg, "a27")
    if k27 > 0: TX(d, 740, "À 27 ANS", 100, ICE, k27)
    kj = kM(tg, "jeux1")
    if kj > 0: hit = max(hit, stamp(img, "PAS DE JEUX OLYMPIQUES", (W / 2, 900), 90, -6, kj, RED2))
    return dict(hit=hit)

def s_intro(img, d, tg, k):
    kv = kM(tg, "village"); ke = kM(tg, "trois"); hit = 0.0
    img.paste(HIGH_D); rays(img, 0.3); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 240, (120, 60, 40))
    P(img, W / 2, FEET, 240, run_pose(tg * 7) if ke > -0.5 else "stand"); d = ImageDraw.Draw(img)
    if ke > -0.5:   # sac d'école sur le dos : petit rectangle qui suit
        hp = JT.get("rh", None)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 290, "L'HISTOIRE VRAIE", 100, WHITE, k)
    kk = kM(tg, "kenya")
    if kk > 0: TX(d, 420, "KENYA", 140, ORANGE, kk)
    if kv > 0 and ke <= 0: TX(d, 560, "UN PETIT VILLAGE", 84, AMBER, kv)
    if ke > 0:
        counter(d, 600, 0, 3, ke, 1.2, 190, GOLD, "{} KM")
        TX(d, 740, "POUR ALLER À L'ÉCOLE", 76, WHITE, kM(tg, "ecole"))
        TX(d, 840, "CHAQUE JOUR", 70, ICE, kM(tg, "ecole") - 0.2)
    return dict(hit=hit)

def s_coach(img, d, tg, k):
    hit = 0.0
    img.paste(TRACK_N); d = ImageDraw.Draw(img)
    # l'entraîneur (silhouette plus grande, immobile, chrono à la main) regarde le jeune courir en rond
    q = Q(W / 2 - 260, FEET); P(img, q[0], q[1], 255 / ZF, "point", fixed=True); d = ImageDraw.Draw(img)
    cx_, cy_ = q[0] + 60 / ZF, q[1] - 560 / ZF
    clock(d, cx_ + 90 / ZF, cy_ + 40 / ZF, 34 / ZF + 8, tg * 6, WHITE)
    ph = k * 1.3
    xr = W / 2 + 220 + 160 * math.sin(ph); zr = 1.0 + 0.6 * (1 + math.cos(ph))
    x2 = W / 2 + (xr - W / 2) / zr; y2 = HOR + (FEET - HOR) / zr; s2 = 220 / zr
    shadow(d, x2, y2, s2, fixed=True); P(img, x2, y2, s2, run_pose(tg * 9), facing=1 if math.cos(ph) > 0 else -1, fixed=True); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    badge(d, 180, 330, "16 ANS", kM(tg, "a16"), GOLD, 110)
    TX(d, 300, "SON ENTRAÎNEUR", 84, WHITE, kM(tg, "entraineur"), x=W / 2 + 100, maxw=720)
    km = kM(tg, "medaille")
    if km > 0: TX(d, 420, "ANCIEN MÉDAILLÉ OLYMPIQUE", 60, ICE, km, x=W / 2 + 100, maxw=720)
    return dict(hit=hit)

def s_monde(img, d, tg, k):
    kc = kM(tg, "champion1"); km = kM(tg, "medailles"); hit = 0.0
    img.paste(TRACK_G if kc > 0 else TRACK_N); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 262)
    P(img, W / 2, FEET, 262, "up" if kc > 0 else run_pose(tg * 9)); d = ImageDraw.Draw(img)
    if kc > 0: confetti(d, kc * 0.9, 0.6)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    badge(d, 180, 330, "18 ANS", kM(tg, "a18"), GOLD, 110)
    if kc > 0 and km <= 0:
        hit = stamp(img, "CHAMPION DU MONDE", (W / 2, 500), 96, -5, kc, GOLD)
        TX(d, 660, "5 000 MÈTRES", 110, WHITE, kM(tg, "metres1"))
        medal(d, W / 2, 960, 80, GOLD, kc - 0.2)
    if km > 0:
        TX(d, 470, "+ 2 MÉDAILLES", 110, WHITE, km)
        TX(d, 590, "AUX JEUX OLYMPIQUES", 76, ICE, km - 0.2)
        medal(d, W / 2 - 150, 900, 85, BRONZE, km - 0.1); medal(d, W / 2 + 150, 900, 85, SILVER, km - 0.35)
    return dict(hit=hit)

def s_selection(img, d, tg, k):
    k7 = kM(tg, "septieme"); k10 = kM(tg, "dixk"); k5 = kM(tg, "cinqk"); kl = kM(tg, "londres"); hit = 0.0
    img.paste(TRACK_R); d = ImageDraw.Draw(img); rainfall(d, tg, 1.0)
    shadow(d, W / 2 + 200, FEET, 240)
    P(img, W / 2 + 200, FEET, 240, "sad" if k7 > 0 else run_pose(tg * 9)); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 250, "2012", 130, WHITE, kM(tg, "y2012"))
    TX(d, 360, "SÉLECTIONS DU KENYA", 76, AMBER, kM(tg, "selections"))
    if kl > 0:
        hit = stamp(img, "PAS DE JEUX DE LONDRES", (W / 2, 620), 92, -5, kl, RED2)
        return dict(hit=hit)
    hb = board(img, d, W / 2, 720, kM(tg, "selections") - 0.3, k7)
    if k7 > 0 and k10 <= 0: hit = max(hb, stamp(img, "7e", (W / 2 + 330, 520), 150, 8, k7, RED2))
    if k10 > 0: TX(d, 1020, "10 000 M : 7e", 80, RED2, k10)
    if k5 > 0: TX(d, 1120, "5 000 M : 7e", 80, RED2, k5)
    return dict(hit=max(hit, hb))

def s_doute(img, d, tg, k):
    kf = kM(tg, "fini2"); hit = 0.0
    img.paste(TRACK_R); d = ImageDraw.Draw(img); rainfall(d, tg, 1.0)
    shadow(d, W / 2, FEET, 250)
    P(img, W / 2, FEET - 90 / ZF, 250, "kneel"); d = ImageDraw.Draw(img)
    dim(img, 0.25); topsh(img); d = ImageDraw.Draw(img)
    TX(d, 280, "IL AURAIT PU SE DIRE…", 84, WHITE, kM(tg, "aurait"))
    if kf > 0: hit = stamp(img, "« C'EST FINI »", (W / 2, 520), 140, -6, kf, RED2)
    return dict(hit=hit)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); kr = kM(tg, "course")
    c = (W / 2, 820)
    r = eout(max(0, kr) / 1.2) * 2300 if kr > 0 else 0
    img.paste(reveal(TRR_ARR, AVG_ARR, c, r)); d = ImageDraw.Draw(img)
    if kr < 0.6: rainfall(d, tg, max(0, 1 - kr / 0.6))
    rays(img, min(1, max(0, kr - 0.2) / 0.5)); d = ImageDraw.Draw(img)
    speed_lines(d, c, kr, 44)
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.14, 1.25); d = ImageDraw.Draw(img)
    burst(d, c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    shadow(d, W / 2, FEET, 270)
    if kr > 0: P(img, W / 2, FEET, 270, dict(run_pose(tg * 12), t=20)); d = ImageDraw.Draw(img)
    else: P(img, W / 2, FEET, 270, POSES["sad"] if kb_ < 0 else POSES["shout"]); d = ImageDraw.Draw(img)
    topsh(img, 0.7); d = ImageDraw.Draw(img)
    hit = max(0, 1 - kk / 0.3) if kk > 0 else 0
    e = eout(kk / 0.22) if kk > 0 else 0
    x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr) / 0.22))
    f1 = fit("IL VA CHANGER", 140, 960); f2 = pop(kr, fit("DE COURSE !", 150, 960), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0)
        if kb_ > 0: text(d, (x1 + o, 420), "IL VA CHANGER", f1, cc, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
        if kr > 0: text(d, (x2 - o, 590), "DE COURSE !", f2, cc if cc != WHITE else GOLD, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
    km = kM(tg, "marathon1")
    if km > 0: TX(d, 760, "LE MARATHON", 104, WHITE, km)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_marathon(img, d, tg, k):
    k42 = kM(tg, "k42"); kp = kM(tg, "premier1"); kg = kM(tg, "gagne"); hit = 0.0
    img.paste(AVE_D if kg <= 0 else AVE_G); d = ImageDraw.Draw(img)
    for i, z in enumerate((2.0, 5.0, 8.0)):   # bornes kilométriques qui défilent vers la caméra
        zz = z - (k * 1.6) % 3.0
        if zz > 0.6: kmpost(d, W / 2 + 280, zz, ["10", "21", "30", "42"][(i + int(k * 1.6 / 3)) % 4] if kg <= 0 else "42")
    shadow(d, W / 2, FEET, 262)
    P(img, W / 2, FEET, 262, run_pose(tg * 9) if kg <= 0 else "up"); d = ImageDraw.Draw(img)
    if kg > 0:   # ruban d'arrivée qui se casse
        q = Q(W / 2, FEET); y = q[1] - 520 / ZF; u = eout(min(1, kg / 0.4))
        d.line((0, y + 30 * u, W / 2 - 40 - 300 * u, y + 200 * u), fill=(255, 255, 255), width=10)
        d.line((W, y + 30 * u, W / 2 + 40 + 300 * u, y + 200 * u), fill=(255, 255, 255), width=10)
        confetti(d, kg * 0.9, 0.8)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    if k42 > 0 and kp <= 0: counter(d, 360, 0, 42, k42, 1.0, 200, ORANGE, "{} KM")
    if kp > 0:
        TX(d, 260, "2013", 120, WHITE, kM(tg, "y2013"))
        TX(d, 380, "SON 1er MARATHON", 90, AMBER, kp)
    if kg > 0: hit = stamp(img, "GAGNÉ !", (W / 2, 560), 170, -6, kg, GOLD)
    return dict(hit=hit, flash=0.35 * max(0, 1 - kg / 0.25) if 0 < kg < 0.25 else 0)

def s_jo(img, d, tg, k):
    kc = kM(tg, "olymp2"); k2 = kM(tg, "encore"); hit = 0.0
    img.paste(AVE_G); d = ImageDraw.Draw(img); fireworks(d, tg, 0.6)
    shadow(d, W / 2, FEET, 262)
    P(img, W / 2, FEET - (16 * abs(math.sin(k * 6)) if kc > 0 else 0), 262, "up" if kc > 0 else run_pose(tg * 9)); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    if k2 > 0:
        TX(d, 260, "5 ANS PLUS TARD…", 92, WHITE, kM(tg, "cinq"))
        hit = stamp(img, "ENCORE !", (W / 2, 430), 140, -5, k2, GOLD)
        medal(d, W / 2 - 150, 840, 90, GOLD, 1.0); medal(d, W / 2 + 150, 840, 90, GOLD, k2 - 0.2)
        if k2 > 0.2: TX(d, 1020, "× 2", 150, GOLD, k2 - 0.2)
        return dict(hit=hit, flash=0.35 * max(0, 1 - k2 / 0.25) if k2 < 0.25 else 0)
    TX(d, 250, "2016", 130, WHITE, kM(tg, "y2016"))
    if kc > 0:
        hit = stamp(img, "CHAMPION OLYMPIQUE", (W / 2, 420), 100, -5, kc, GOLD)
        TX(d, 560, "DU MARATHON", 90, ICE, kc - 0.3)
        medal(d, W / 2, 940, 100, GOLD, kc - 0.2)
    return dict(hit=hit, flash=0.35 * max(0, 1 - kc / 0.25) if 0 < kc < 0.25 else 0)

def s_record(img, d, tg, k):
    kr = kM(tg, "record"); k19 = kM(tg, "y2019"); kh = kM(tg, "humain"); kt = kM(tg, "heures"); hit = 0.0
    img.paste(AVE_G if k19 <= 0 else HIGH_G); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 262)
    P(img, W / 2, FEET, 262, run_pose(tg * 10)); d = ImageDraw.Draw(img)
    speed_lines(d, (W / 2, 700), 0.5 + 0.2 * math.sin(tg * 3), 30)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    if k19 <= 0:
        TX(d, 250, "2018", 130, WHITE, kM(tg, "y2018"))
        if kr > 0:
            hit = stamp(img, "RECORD DU MONDE", (W / 2, 420), 110, -5, kr, GOLD)
            bigclock(d, W / 2, 620, "2:01:39", kr - 0.2, 170, GOLD)
        return dict(hit=hit)
    TX(d, 230, "2019", 120, WHITE, k19)
    ks = kM(tg, "speciale")
    if ks > 0: TX(d, 340, "(COURSE SPÉCIALE, NON OFFICIELLE)", 46, ICE, ks)
    if kh > 0: TX(d, 450, "1er HUMAIN", 110, ORANGE, kh)
    if kt > 0:
        hit = stamp(img, "MOINS DE 2 HEURES", (W / 2, 630), 96, -4, kt, GOLD)
        bigclock(d, W / 2, 830, "1:59:40", kt - 0.1, 170, GOLD)
    else:
        u = min(1, max(0, kM(tg, "humain")) / 1.6)
        s = int(lerp(2 * 3600 + 30, 7180, u))
        if kh > 0: bigclock(d, W / 2, 830, f"{s // 3600}:{(s % 3600) // 60:02d}:{s % 60:02d}", 1.0, 170, WHITE)
    return dict(hit=hit, flash=0.35 * max(0, 1 - kt / 0.25) if 0 < kt < 0.25 else 0)

def s_regard(img, d, tg, k):
    kl = kM(tg, "legende"); hit = 0.0
    img.paste(HIGH_N); d = ImageDraw.Draw(img)
    fireworks(d, tg, 1.0 if kl > 0 else 0.4)
    shadow(d, W / 2, FEET + 20, 260, (40, 30, 40))
    P(img, W / 2, FEET + 20 - (18 * abs(math.sin(tg * 7)) if kl > 0 else 0), 260, "up" if kl > 0 else "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 250, "L'HOMME QU'ON N'AVAIT", 84, WHITE, kM(tg, "homme"))
    TX(d, 350, "PAS SÉLECTIONNÉ…", 92, ICE, kM(tg, "homme") - 0.3)
    if kl > 0: hit = stamp(img, "UNE LÉGENDE", (W / 2, 540), 140, -4, kl, GOLD)
    return dict(hit=hit, flash=0.4 * max(0, 1 - kl / 0.25) if kl > 0 else 0)

def duo(img, tg, kc, ka):
    """deux panneaux de choix : CACHE (froid) / ASSUME (doré), celui qu'on prononce s'allume"""
    for x, s_, kk, col in ((318, "CACHE", kc, ICE), (762, "ASSUME", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 200 * p, 88 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(96 * p), 335 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "cache1"); ka = kM(tg, "assume1"); ke = kM(tg, "ecris"); hit = 0.0
    img.paste(CAST); J = _H(img, "choix", k, tg)
    if kc > 0: voice(img, J["head"][0], J["head"][1], tg, 1.0 if ka <= 0 else 0.0)
    topsh(img, 0.9); duo(img, tg, kc, ka); d = ImageDraw.Draw(img)
    text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    kq = kM(tg, "accentq")
    if kq > 0: TX(d, 410, "TON ACCENT, TU LE…", 88, WHITE, kq)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_question(img, d, tg, k):
    img.paste(BOUL); dim(img, 0.6); d = ImageDraw.Draw(img)
    MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0); gx, gy = proj(C + 330, 1.5); PIC(img, gx, gy, HREF / 1.5, 180, "fist", 0, tg)
    return dict(hit=0.0)

def s_you(img, d, tg, k):
    kn = kM(tg, "non"); hit = 0.0
    img.paste(HIGH_D); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 262, (120, 60, 40))
    P(img, W / 2, FEET, 262, blend_pose(POSES["stand"], POSES["point"], eout(max(0, k) / 0.4)))
    dim(img, 0.25); topsh(img); d = ImageDraw.Draw(img)
    text(d, (W / 2, 300), "ET TOI ?", int(150 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    TX(d, 470, "UN SEUL « NON »", 100, WHITE, kn)
    if kn > 0: hit = stamp(img, "VA T'ARRÊTER ?", (W / 2, 630), 110, -4, kn + 0.4, GOLD)
    return dict(hit=hit)

STAD_AMAT = HIGH_N   # fonds abonne / question / logo

def s_abonne(img, d, tg, k):
    img.paste(STAD_AMAT); d = ImageDraw.Draw(img)
    dim(img, 0.6); d = ImageDraw.Draw(img)
    hit = 0.0
    P(img, 200, FEET + 20, 215, "point", fixed=True); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8)
    bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 420 - bh / 2, W / 2 + bw / 2, 420 + bh / 2), int(40 * sc), fill=RED)
    text(d, (W / 2 - bw / 2 + 90 * sc, 420), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 420), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 660, "DEMAIN · ÉPISODE 19", 74, GOLD, kd)
        kc = kM(tg, "vendeuse")
        if kc > 0:
            text(d, (W / 2, 770), typew("LA VENDEUSE À QUI ON", kc, 30), fit("LA VENDEUSE À QUI ON", 68, 960), WHITE, BOLD, stroke=6, scol=BG)
            text(d, (W / 2, 860), typew("CLAQUAIT LA PORTE AU NEZ…", kc - 0.6, 30), fit("CLAQUAIT LA PORTE AU NEZ…", 68, 960), WHITE, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

SCENES = {"hook": s_hook, "intro": s_intro, "coach": s_coach, "monde": s_monde, "selection": s_selection, "doute": s_doute, "cri": s_cri,
          "marathon": s_marathon, "jo": s_jo, "record": s_record, "regard": s_regard, "you": s_you,
          "abonne": s_abonne, "question": s_question, "logo": s_logo}

def PATH(typ, k, tg):
    st = SC[typ]
    if typ == "hook":      return _seg(k, [(0, 1.0, 0, 0), (4.0, 1.15, 0, 0)]) + (False,)
    if typ == "intro":     return _seg(k, [(0, 3.0, 0, 0), (5.0, 1.0, 0, 0)]) + (False,)   # il court vers la caméra sur la piste de terre
    if typ == "coach":     return _seg(k, [(0, 1.3, 0, 0), (3.0, 1.05, 0, 0)]) + (False,)
    if typ == "monde":     return _seg(k, [(0, 2.6, -260, 0), (2.0, 1.05, 0, 0)]) + (False,)
    if typ == "selection": return _seg(k, [(0, 2.4, 200, 0), (2.4, 1.1, 0, 0)]) + (False,)
    if typ == "doute":     return _seg(k, [(0, 1.5, 0, 0), (2.0, 1.0, 0, 0)]) + (False,)
    if typ == "cri":
        r = MK_("course") - st
        return _seg(k, [(0, 1.6, 0, 0), (r, 1.6, 0, 0), (r + 1.5, 0.95, 0, 0)]) + (False,)
    if typ == "marathon":  return (1.0 + 0.06 * math.sin(k * 2), 40 * math.sin(k * 0.8), 0.0, 0.0, False)
    if typ == "jo":        return _seg(k, [(0, 2.4, 220, 0), (1.6, 1.05, 0, 0)]) + (False,)
    if typ == "record":    return (1.0 + 0.05 * math.sin(k * 1.5), 60 * math.sin(k * 0.6), 0.0, 0.0, False)
    if typ == "regard":    return _seg(k, [(0, 2.0, 0, 0), (2.4, 1.0, 0, 0)]) + (False,)
    if typ == "you":       return _seg(k, [(0, 1.35, -150, 0), (2.0, 0.9, 60, 0)]) + (False,)
    return (1.0, 0.0, 0.0, 0.0, False)

def CAMF(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1))
    dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "hook":      return (lerp(1.25, 1.08, u), lerp(40, -30, u) + hh[0], lerp(50, 0, u) + hh[1], lerp(0.06, -0.03, u), -0.03, lerp(-1.5, 0, u))
    if typ == "intro":     return (lerp(1.1, 1.18, u), lerp(-60, 60, u), hh[1], lerp(0.08, -0.05, u), 0.05, 0.0)
    if typ == "coach":     return (lerp(1.18, 1.06, u), lerp(70, -50, u) + hh[0], hh[1], lerp(-0.07, 0.07, u), 0.04, 0.0)
    if typ == "monde":     return (lerp(1.06, 1.2, u), hh[0], lerp(30, -30, u), lerp(0.06, -0.06, u), -0.05, 0.0)
    if typ == "selection": return (lerp(1.2, 1.06, u), hh[0] * 1.5, lerp(-30, 30, u), lerp(-0.07, 0.05, u), -0.04, 1.0 * math.sin(tg * 2))
    if typ == "doute":     return (lerp(1.06, 1.22, u), hh[0], lerp(0, -40, u), 0.0, 0.06, 0.0)
    if typ == "cri":
        kb = max(0.0, tg - M("course", 99))
        orb = math.sin(min(1, kb / 1.8) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    if typ == "marathon":  return (1.1 + 0.03 * math.sin(tg * 9), hh[0] * 2.5, hh[1] * 2 + 8 * math.sin(tg * 9), lerp(0.08, -0.08, u), 0.04, 1.2 * math.sin(tg * 4.5))
    if typ == "jo":        return (lerp(1.08, 1.2, u), lerp(-80, 60, u) + hh[0], hh[1], lerp(-0.07, 0.07, u), 0.0, 0.0)
    if typ == "record":    return (lerp(1.06, 1.18, u), hh[0] * 2, hh[1], lerp(0.09, -0.09, u), 0.05, 1.0 * math.sin(tg * 3))
    if typ == "regard":    return (lerp(1.18, 1.06, u), hh[0], lerp(-40, 30, u), lerp(0.08, -0.06, u), 0.05, 0.0)
    if typ == "you":       return (lerp(1.06, 1.16, u), lerp(-60, 30, u) + hh[0], hh[1], lerp(0.06, -0.04, u), 0.0, 0.0)
    return None


# =============================================================== ép. 19 (26/11/2026) — Sara Blakely « On t'a claqué la porte au nez ? » (1re histoire BUSINESS)
# Décors NOUVEAUX : COULOIR DE BUREAUX en perspective (portes des deux côtés qui CLAQUENT, néons) nuit / doré, SALLE D'EXAMEN (rangées de tables),
# PETIT APPARTEMENT le soir (fenêtre sur la ville, lampe, table : collant + ciseaux), USINES DE BRIQUES sous la pluie (cheminées, portails) nuit / doré,
# GRAND MAGASIN (colonnes, lustres, sol de marbre, vitrines). Héroïne = silhouette lumineuse avec QUEUE DE CHEVAL. Aucun logo, marque ni nom à l'écran.
RED2 = (255, 70, 60); PINK = (255, 120, 150)

_PL_ORIG = _PLAYER0
def _PLAYER0(L, x, y, s, pose, *a, **kw):
    """silhouette + queue de cheval (dessinée sur le même calque, donc lumineuse elle aussi)"""
    _PL_ORIG(L, x, y, s, pose, *a, **kw)
    if "head" not in JT: return
    cx, hy = JT["head"]; hw = 0.1 * s; top = hy - hw
    f = kw.get("facing", 1)
    d = ImageDraw.Draw(L); c = SKIN + (255,)
    bx = cx - f * hw * 1.0; by = top + hw * 0.5
    d.ellipse((bx - hw * 0.42, by - hw * 0.42, bx + hw * 0.42, by + hw * 0.42), fill=c)          # attache
    pts = [(bx - f * hw * 0.1, by), (bx - f * hw * 0.55, by + hw * 0.9), (bx - f * hw * 0.35, by + hw * 1.7), (bx - f * hw * 0.05, by + hw * 2.1)]
    for i in range(len(pts) - 1):
        r = hw * (0.48 - i * 0.1)
        for u in np.linspace(0, 1, 6):
            px = lerp(pts[i][0], pts[i + 1][0], u); py = lerp(pts[i][1], pts[i + 1][1], u)
            d.ellipse((px - r, py - r, px + r, py + r), fill=c)

# ---------------------------------------------------------------- décors
def make_corridor(mode="night"):
    """couloir de bureaux : murs latéraux en perspective, portes fermées, néons au plafond, sol en dalles"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    wallc = (48, 56, 80) if not gold else (150, 110, 90); ceil = (30, 34, 50) if not gold else (120, 86, 70)
    floor0 = (70, 76, 96) if not gold else (190, 150, 110); floor1 = (36, 40, 56) if not gold else (120, 90, 70)
    XL, XR, HW = W / 2 - 430, W / 2 + 430, 1150
    d.rectangle((0, 0, W, H), fill=ceil)
    # fond du couloir (fenêtre lumineuse au bout)
    zb = 14.0; a = proj(XL, zb); b = proj(XR, zb)
    d.rectangle((a[0], a[1] - HW / zb, b[0], b[1]), fill=(150, 170, 210) if not gold else (255, 210, 140))
    _glow(img, (a[0] - 160, a[1] - HW / zb - 160, b[0] + 160, b[1] + 160), (200, 220, 255) if not gold else (255, 220, 160), 170, 50); d = ImageDraw.Draw(img)
    for side, X in ((-1, XL), (1, XR)):   # murs
        p0 = proj(X, 0.45); p1 = proj(X, zb)
        d.polygon([(p0[0], p0[1]), (p1[0], p1[1]), (p1[0], p1[1] - HW / zb), (p0[0], p0[1] - HW / 0.45)], fill=mix(wallc, (0, 0, 0), 0.12 if side < 0 else 0.0))
        for z in np.arange(1.0, 13, 0.9):   # plinthe + joints
            q = proj(X, z); d.line((q[0], q[1], q[0], q[1] - HW / z), fill=mix(wallc, (0, 0, 0), 0.25), width=max(1, int(4 / z)))
    # sol en dalles
    d.polygon([proj(XL, 0.45), proj(XR, 0.45), proj(XR, zb), proj(XL, zb)], fill=floor0)
    for z in np.arange(0.6, zb, 0.5):
        d.line((proj(XL, z), proj(XR, z)), fill=floor1, width=max(1, int(5 / z)))
    for xw in np.linspace(XL, XR, 7):
        d.line((proj(xw, 0.45), proj(xw, zb)), fill=floor1, width=3)
    # néons
    for z in (1.3, 2.3, 3.6, 5.2, 7.5, 10.5):
        a = proj(W / 2 - 150, z); b = proj(W / 2 + 150, z); y = HOR - HW / z + 20 / z
        d.rectangle((a[0], y, b[0], y + 26 / z), fill=(240, 248, 255) if not gold else (255, 236, 200))
        _glow(img, (a[0] - 60 / z, y - 40 / z, b[0] + 60 / z, y + 120 / z), (220, 236, 255) if not gold else (255, 220, 160), 90, 18); d = ImageDraw.Draw(img)
    for side, X in ((-1, XL), (1, XR)):   # portes fermées peintes sur les murs
        for z in DOORZ: _door_closed(d, X, z, gold)
    if not gold:   # reflets froids au sol
        _glow(img, (W / 2 - 300, HOR + 80, W / 2 + 300, H - 300), (120, 150, 220), 40, 60)
    return img

DOORZ = (1.15, 1.9, 3.0, 4.6, 7.0)
DOOR_H = 760; DOOR_D = 0.42
def _door_closed(d, X, z, gold=False, col=None):
    col = col or ((150, 96, 64) if not gold else (190, 130, 80))
    z2 = z + DOOR_D; a = proj(X, z); b = proj(X, z2)
    d.polygon([(a[0], a[1]), (b[0], b[1]), (b[0], b[1] - DOOR_H / z2), (a[0], a[1] - DOOR_H / z)], fill=col, outline=mix(col, (0, 0, 0), 0.4))
    m = proj(X, z + DOOR_D * 0.82); d.ellipse((m[0] - 7 / z, m[1] - 380 / z - 7 / z, m[0] + 7 / z, m[1] - 380 / z + 7 / z), fill=(230, 210, 140))

def door_swing(d, side, z, open_):
    """porte qui pivote sur sa charnière (côté proche) : open_=1 grande ouverte vers le couloir, 0 = fermée contre le mur"""
    X = W / 2 + side * 430
    th = open_ * math.radians(70)
    xw = X - side * 300 * math.sin(th); zf = z + DOOR_D * math.cos(th)
    zf = max(0.5, zf)
    a = proj(X, z); b = proj(xw, zf)
    col = (170, 110, 72)
    d.polygon([(a[0], a[1]), (b[0], b[1]), (b[0], b[1] - DOOR_H / zf), (a[0], a[1] - DOOR_H / z)], fill=col, outline=(60, 40, 30))
    # lumière de la pièce derrière
    if open_ > 0.05:
        c = proj(X, z + DOOR_D)
        d.polygon([(a[0], a[1]), (c[0], c[1]), (c[0], c[1] - DOOR_H / (z + DOOR_D)), (a[0], a[1] - DOOR_H / z)], fill=mix((40, 44, 60), (255, 230, 170), open_))

def make_exam():
    """salle d'examen : parquet, rangées de tables en perspective, grandes fenêtres, horloge"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (60, 66, 90), (110, 110, 130), 1.0)
    for i in range(4):   # fenêtres hautes
        x0 = 90 + i * 240
        d.rectangle((x0, 260, x0 + 170, 760), fill=(170, 196, 230)); d.line((x0 + 85, 260, x0 + 85, 760), fill=(80, 86, 110), width=8)
        d.line((x0, 510, x0 + 170, 510), fill=(80, 86, 110), width=8)
    _glow(img, (0, 200, W, 820), (200, 220, 255), 60, 50); d = ImageDraw.Draw(img)
    d.ellipse((W / 2 - 60, 120, W / 2 + 60, 240), fill=(240, 240, 236), outline=(40, 40, 50), width=8)
    d.line((W / 2, 180, W / 2, 140), fill=(30, 30, 40), width=6); d.line((W / 2, 180, W / 2 + 32, 190), fill=(30, 30, 40), width=6)
    _ground(d, (150, 110, 70), (90, 60, 40), 0.07)
    for z in np.arange(1.4, 9, 1.1):   # tables
        for xw in (-700, -200, W / 2 - 380, W / 2 + 380, W + 200, W + 700):
            a = proj(xw - 170, z); b = proj(xw + 170, z); hh = 230 / z
            d.rectangle((a[0], a[1] - hh, b[0], a[1] - hh + 22 / z), fill=(200, 170, 120))
            d.line((a[0] + 10 / z, a[1] - hh, a[0] + 10 / z, a[1]), fill=(70, 60, 50), width=max(1, int(6 / z)))
            d.line((b[0] - 10 / z, a[1] - hh, b[0] - 10 / z, a[1]), fill=(70, 60, 50), width=max(1, int(6 / z)))
            d.rectangle((lerp(a[0], b[0], 0.35), a[1] - hh - 4 / z, lerp(a[0], b[0], 0.6), a[1] - hh + 4 / z), fill=(250, 250, 245))
    return img

def make_flat():
    """petit appartement le soir : mur, fenêtre sur la ville la nuit, lampe chaude, parquet"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (40, 34, 52), (70, 56, 66), 1.0)
    d.rectangle((150, 200, W - 150, 760), fill=(14, 20, 46))
    _stars(d, 40, 400, 9)
    rng = np.random.default_rng(21)
    x = 150
    while x < W - 150:   # immeubles par la fenêtre
        w_ = rng.uniform(60, 130); h_ = rng.uniform(150, 440)
        d.rectangle((x, 760 - h_, min(W - 150, x + w_), 760), fill=(26, 30, 56))
        for yy in np.arange(760 - h_ + 18, 750, 30):
            for xx in np.arange(x + 10, min(W - 160, x + w_ - 10), 22):
                if rng.random() < 0.4: d.rectangle((xx, yy, xx + 10, yy + 14), fill=(255, 210, 120))
        x += w_ + 6
    d.rectangle((140, 190, W - 140, 770), outline=(90, 70, 60), width=18); d.line((W / 2, 190, W / 2, 770), fill=(90, 70, 60), width=14)
    _ground(d, (120, 80, 56), (70, 44, 32), 0.08)
    # lampe à gauche
    d.line((120, HOR + 40, 120, 520), fill=(30, 26, 26), width=10)
    d.polygon([(60, 520), (180, 520), (150, 430), (90, 430)], fill=(255, 210, 140))
    _glow(img, (-200, 300, 450, 900), (255, 200, 120), 150, 70)
    return img

def make_factory(mode="rain"):
    """usines de briques : toits en dents de scie, cheminées, grillage + portail fermé, route mouillée"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (16, 20, 36) if not gold else (110, 80, 120), (50, 56, 80) if not gold else (255, 190, 120), 1.1)
    if gold:
        _glow(img, (W / 2 - 280, HOR - 420, W / 2 + 280, HOR + 40), (255, 214, 150), 220, 70); d = ImageDraw.Draw(img)
    brick = (110, 50, 40) if not gold else (190, 96, 66); dk = mix(brick, (0, 0, 0), 0.35)
    for i, (x0, x1, h_) in enumerate(((-40, 420, 330), (640, 1120, 380))):
        y0 = HOR - h_
        d.rectangle((x0, y0, x1, HOR), fill=brick)
        for xx in np.arange(x0, x1, 80):   # dents de scie
            d.polygon([(xx, y0), (xx + 80, y0), (xx + 80, y0 - 60)], fill=dk)
        for yy in np.arange(y0 + 40, HOR - 20, 70):   # fenêtres
            for xx in np.arange(x0 + 30, x1 - 40, 70):
                d.rectangle((xx, yy, xx + 40, yy + 40), fill=(255, 210, 130) if (gold or (int(xx + yy) % 3 == 0)) else (30, 30, 44))
        for yy in np.arange(y0, HOR, 16): d.line((x0, yy, x1, yy), fill=dk, width=1)
    for cx, h_ in ((300, 560), (820, 620)):   # cheminées
        d.rectangle((cx - 30, HOR - h_, cx + 30, HOR - 300), fill=dk)
        for j in range(4):
            r = 40 + j * 22
            d.ellipse((cx - r + j * 30, HOR - h_ - 60 - j * 70 - r, cx + r + j * 30, HOR - h_ - 60 - j * 70 + r), fill=(90, 94, 110) if not gold else (230, 200, 190))
    _ground(d, (60, 64, 76) if not gold else (170, 140, 110), (30, 32, 40) if not gold else (110, 86, 70), 0.0)
    d.polygon([proj(W / 2 - 260, 0.5), proj(W / 2 + 260, 0.5), proj(W / 2 + 260, 6), proj(W / 2 - 260, 6)], fill=(40, 42, 52) if not gold else (140, 110, 90))
    # grillage + portail fermé au loin
    gz = 3.2
    a = proj(-2000, gz); b = proj(W + 2000, gz); hh = 300 / gz
    for xx in np.arange(a[0], b[0], 14): d.line((xx, a[1], xx + 8, a[1] - hh), fill=(120, 126, 140), width=1)
    d.line((a[0], a[1] - hh, b[0], b[1] - hh), fill=(150, 156, 170), width=4)
    ga = proj(W / 2 - 300, gz); gb = proj(W / 2 + 300, gz)
    d.rectangle((ga[0], ga[1] - hh * 1.2, gb[0], ga[1]), outline=(200, 200, 210), width=5)
    for xx in np.arange(ga[0], gb[0], 18): d.line((xx, ga[1] - hh * 1.2, xx, ga[1]), fill=(190, 190, 200), width=3)
    if not gold:
        for xx in (W / 2 - 120, W / 2 + 160):
            _glow(img, (xx - 60, HOR + 100, xx + 60, H - 300), (255, 220, 160), 40, 30)
    return img

def make_store():
    """grand magasin : sol de marbre brillant, colonnes, lustres, vitrines éclairées (sans enseigne)"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (60, 40, 50), (150, 110, 90), 1.0)
    for i, x0 in enumerate(np.arange(60, W, 250)):   # vitrines du fond
        d.rectangle((x0, HOR - 340, x0 + 190, HOR - 40), fill=(255, 226, 180))
        d.rectangle((x0 + 20, HOR - 300, x0 + 170, HOR - 220), fill=(230, 180, 150))
        d.rectangle((x0 + 40, HOR - 200, x0 + 150, HOR - 60), fill=(240, 200, 170))
    _glow(img, (0, HOR - 420, W, HOR + 40), (255, 220, 170), 90, 50); d = ImageDraw.Draw(img)
    _ground(d, (226, 214, 200), (170, 150, 136), 0.04)
    for z in np.arange(0.6, 10, 0.8):
        d.line((proj(-3000, z), proj(W + 3000, z)), fill=(200, 186, 170), width=max(1, int(4 / z)))
    for xw in np.arange(-2400, W + 2500, 300): d.line((proj(xw, 0.55), proj(xw, 10)), fill=(200, 186, 170), width=2)
    for side in (-1, 1):   # colonnes
        for z in (1.2, 2.0, 3.2, 5.0, 7.5):
            q = proj(W / 2 + side * 640, z); w_ = 60 / z
            d.rectangle((q[0] - w_, 0, q[0] + w_, q[1]), fill=(236, 226, 214))
            d.rectangle((q[0] - w_ * 0.4, 0, q[0] - w_ * 0.1, q[1]), fill=(255, 250, 240))
            d.rectangle((q[0] - w_ * 1.3, q[1] - 30 / z, q[0] + w_ * 1.3, q[1]), fill=(200, 186, 170))
    for cx, cy, r in ((W / 2, 140, 120), (W / 2 - 330, 300, 70), (W / 2 + 330, 300, 70)):   # lustres
        _glow(img, (cx - r * 2.4, cy - r * 2, cx + r * 2.4, cy + r * 2.4), (255, 230, 170), 170, 40); d = ImageDraw.Draw(img)
        d.polygon([(cx - r, cy), (cx + r, cy), (cx, cy + r * 1.3)], fill=(255, 240, 200))
        for j in range(7): d.ellipse((cx - r + j * r / 3 - 6, cy + 4, cx - r + j * r / 3 + 6, cy + 16), fill=(255, 255, 240))
    return img

COR_N = make_corridor("night"); COR_G = make_corridor("gold")
EXAM = make_exam(); FLAT = make_flat(); FAC_R = make_factory("rain"); FAC_G = make_factory("gold"); STORE = make_store()
FACR_ARR = np.asarray(FAC_R.convert("RGB")).astype(np.float32); CORG_ARR = np.asarray(COR_G.convert("RGB")).astype(np.float32)

# ---------------------------------------------------------------- objets
def series_banner(d, tg):
    if tg > 4.6 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 4.25) / 0.35)
    y = -150 + 220 * e - 260 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 19", 40, GOLD, MONO)

def card_tear(img, cx, cy, k):
    """carte de visite déchirée en deux, les moitiés s'écartent et tombent"""
    if k <= 0: return
    u = eout(min(1, k / 0.5)); fall = max(0, k - 0.8) ** 2 * 400
    for side in (-1, 1):
        L = Image.new("RGBA", (220, 260), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
        dl.rectangle((10, 10, 210, 250), fill=(250, 248, 240, 255))
        dl.rectangle((30, 40, 170, 60), fill=(60, 66, 90, 255)); dl.rectangle((30, 90, 140, 102), fill=(170, 170, 180, 255)); dl.rectangle((30, 120, 160, 132), fill=(170, 170, 180, 255))
        pts = [(210 if side < 0 else 10, 10)] + [((200 if side < 0 else 20) + 12 * math.sin(i * 1.7), 10 + i * 30) for i in range(9)]
        if side > 0: L = L.transpose(Image.FLIP_LEFT_RIGHT)
        L = L.rotate(-side * 25 * u, resample=Image.BICUBIC, expand=True)
        img.alpha_composite(L, (int(cx - L.width / 2 + side * (130 + 160 * u)), int(cy - L.height / 2 + fall)))

def scissors(d, cx, cy, s, op):
    """ciseaux : deux lames qui s'ouvrent (op 0..1)"""
    a = math.radians(8 + 22 * op)
    for sg in (-1, 1):
        ang = math.pi + sg * a
        x2 = cx + 260 * s * math.cos(ang); y2 = cy + 260 * s * math.sin(ang)
        d.line((cx, cy, x2, y2), fill=(220, 226, 236), width=int(18 * s))
        xh = cx - 110 * s * math.cos(ang); yh = cy - 110 * s * math.sin(ang)
        d.ellipse((xh - 50 * s, yh - 34 * s, xh + 50 * s, yh + 34 * s), outline=(255, 120, 60), width=int(16 * s))
    d.ellipse((cx - 12 * s, cy - 12 * s, cx + 12 * s, cy + 12 * s), fill=(90, 96, 110))

def tights(d, cx, cy, s, cut):
    """collant posé à plat : deux jambes ; à la coupe, les pieds s'en vont"""
    col = (40, 40, 48); ol = (120, 120, 140)
    d.rounded_rectangle((cx - 120 * s, cy - 220 * s, cx + 120 * s, cy - 120 * s), int(30 * s), fill=col, outline=ol, width=3)
    for sg in (-1, 1):
        d.rounded_rectangle((cx + sg * 70 * s - 48 * s, cy - 150 * s, cx + sg * 70 * s + 48 * s, cy + 200 * s), int(40 * s), fill=col, outline=ol, width=3)
        fy = cy + 200 * s + cut * 220 * s; fx = cx + sg * (70 + cut * 80) * s
        d.rounded_rectangle((fx - 48 * s, fy, fx + 48 * s, fy + 90 * s), int(40 * s), fill=col, outline=ol, width=3)
    if cut > 0: d.line((cx - 160 * s, cy + 200 * s, cx + 160 * s, cy + 200 * s), fill=(255, 200, 120), width=4)

def jar(d, cx, cy, s, empty=0.0):
    d.rounded_rectangle((cx - 90 * s, cy - 120 * s, cx + 90 * s, cy + 120 * s), int(30 * s), outline=(200, 220, 240), width=6)
    lvl = (1 - empty) * 200 * s
    if lvl > 4: d.rounded_rectangle((cx - 80 * s, cy + 110 * s - lvl, cx + 80 * s, cy + 110 * s), int(24 * s), fill=GOLD)
    d.rectangle((cx - 70 * s, cy - 140 * s, cx + 70 * s, cy - 118 * s), fill=(160, 170, 190))

def phone(d, cx, cy, s, k):
    if k <= 0: return
    sh = 10 * math.sin(k * 60) * max(0, 1 - k / 1.2)
    d.rounded_rectangle((cx - 80 * s + sh, cy - 150 * s, cx + 80 * s + sh, cy + 150 * s), int(24 * s), fill=(24, 26, 36), outline=WHITE, width=5)
    d.rounded_rectangle((cx - 64 * s + sh, cy - 120 * s, cx + 64 * s + sh, cy + 110 * s), int(10 * s), fill=(60, 200, 120))
    text(d, (cx + sh, cy - 10 * s), "OUI ?", int(44 * s), WHITE, BOLD)
    for i in range(3):
        r = (60 + i * 40 + (k * 120) % 40) * s
        d.arc((cx + 70 * s - r, cy - 150 * s - r, cx + 70 * s + r, cy - 150 * s + r), 300, 360, fill=(120, 255, 170), width=5)

def heart(d, cx, cy, r, col, k=1.0):
    if k <= 0: return
    r = r * pop(k, 100, 0.3, 0.25) / 100
    d.ellipse((cx - r, cy - r * 0.8, cx, cy + r * 0.2), fill=col); d.ellipse((cx, cy - r * 0.8, cx + r, cy + r * 0.2), fill=col)
    d.polygon([(cx - r * 0.98, cy - r * 0.15), (cx + r * 0.98, cy - r * 0.15), (cx, cy + r * 1.1)], fill=col)

def globe(d, cx, cy, r, k, col=ICE):
    if k <= 0: return
    a = eout(min(1, k / 0.4)); r *= a
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col, width=6)
    for i in range(1, 4):
        w_ = r * abs(math.cos(k * 1.5 + i * 0.8)); d.ellipse((cx - w_, cy - r, cx + w_, cy + r), outline=col, width=3)
    for f in (-0.5, 0, 0.5):
        y = cy + f * r; hw = r * math.sqrt(1 - f * f); d.line((cx - hw, y, cx + hw, y), fill=col, width=3)

def light_door(img, cx, by, w, h, op, a=1.0):
    """porte de lumière qui s'ouvre au centre (cri / regard)"""
    if a <= 0: return
    _glow(img, (cx - w * 1.6, by - h * 1.3, cx + w * 1.6, by + h * 0.3), (255, 220, 150), int(200 * a), 60)
    d = ImageDraw.Draw(img)
    d.rectangle((cx - w / 2, by - h, cx + w / 2, by), fill=mix((40, 30, 30), (255, 244, 210), a))
    pw = w * (1 - op)
    if pw > 4: d.polygon([(cx - w / 2, by - h), (cx - w / 2 + pw, by - h - 30 * op), (cx - w / 2 + pw, by + 30 * op), (cx - w / 2, by)], fill=(150, 96, 64), outline=(60, 40, 30))

# ---------------------------------------------------------------- scènes
def _doors_slam(d, tg, t0, n=5, every=0.35):
    """portes qui claquent les unes après les autres à partir de t0 (ouvertes avant)"""
    for i, z in enumerate(DOORZ[:n]):
        for side in (-1, 1):
            tc = t0 + (i * 2 + (side > 0)) * every * 0.5
            op = 1.0 if tg < tc else max(0.0, 1 - ((tg - tc) / 0.12)) 
            if op > 0.01: door_swing(d, side, z, op)

def s_hook(img, d, tg, k):
    img.paste(COR_N); d = ImageDraw.Draw(img)
    _doors_slam(d, tg, M("porte1", 0.5) + 0.25, 5, 0.32)
    shadow(d, W / 2, FEET, 250); P(img, W / 2, FEET, 250, "sad" if tg > M("fermes", 99) else "stand"); d = ImageDraw.Draw(img)
    topsh(img); d = ImageDraw.Draw(img)
    series_banner(d, tg)
    hit = 0.0
    sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
    text(d, (W / 2, 400), "ON T'A CLAQUÉ", fit("ON T'A CLAQUÉ", int(130 * sc), 900), WHITE, BOLD, stroke=8, scol=BG)
    kp = kM(tg, "porte1")
    text(d, (W / 2, 550), "LA PORTE AU NEZ ?", pop(max(kp, 0.01), fit("LA PORTE AU NEZ ?", 120, 900), 0.25, 0.2), ORANGE, BOLD, stroke=10, scol=BG)
    if 0 < kp < 2.5:   # BAM des portes
        hit = max(0, 1 - (kp - 0.25) / 0.3) if kp > 0.25 else 0
    kn = kM(tg, "non1")
    if kn > 0 and kM(tg, "sept1") <= 0: hit = max(hit, stamp(img, "NON", (W / 2, 760), 150, -8, kn, RED2))
    ks = kM(tg, "sept1")
    if ks > 0: badge(d, W / 2, 720, "7 ANS", ks, GOLD, 110)
    kf = kM(tg, "fermes")
    if kf > 0: hit = max(hit, stamp(img, "PORTES FERMÉES", (W / 2, 950), 88, -5, kf, RED2))
    return dict(hit=hit, shake=hit * 0.8)

def s_intro(img, d, tg, k):
    img.paste(COR_N); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 240); P(img, W / 2, FEET, 240, "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 300, "L'HISTOIRE VRAIE", 100, WHITE, k)
    TX(d, 430, "D'UNE VENDEUSE", 110, ORANGE, k - 0.5)
    TX(d, 560, "DEVENUE ENTREPRENEUSE", 70, AMBER, k - 0.9)
    return dict(hit=0.0)

def s_droit(img, d, tg, k):
    img.paste(EXAM); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 245, (60, 40, 30))
    kr = kM(tg, "rate"); kp = kM(tg, "pire")
    P(img, W / 2, FEET, 245, "sad" if kp > 0 else ("shy" if kr > 0 else "stand")); d = ImageDraw.Draw(img)
    topsh(img, 0.8); d = ImageDraw.Draw(img)
    TX(d, 270, "ELLE VEUT DEVENIR", 80, WHITE, k)
    TX(d, 380, "AVOCATE", 140, ICE, kM(tg, "avocate"))
    hit = 0.0
    if kr > 0:
        paper(img, W / 2 - 190, 760, kr); d = ImageDraw.Draw(img)
        hit = stamp(img, "RATÉ", (W / 2 - 190, 760), 110, -10, kr + 0.3, RED2)
    krp = kM(tg, "repasse")
    if krp > 0:
        paper(img, W / 2 + 200, 790, krp); d = ImageDraw.Draw(img)
    if kp > 0: hit = max(hit, stamp(img, "ENCORE PIRE", (W / 2 + 200, 790), 92, 8, kp, RED2))
    return dict(hit=hit)

def s_fax(img, d, tg, k):
    img.paste(COR_N); d = ImageDraw.Draw(img)
    kc = kM(tg, "claquent")
    _doors_slam(d, tg, M("claquent", 99) + 0.05, 5, 0.22)
    shadow(d, W / 2, FEET, 245); P(img, W / 2, FEET, 245, "sad" if kM(tg, "sortir") > 0 else run_pose(tg * 6)); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    hit = 0.0
    TX(d, 270, "VENDEUSE DE FAX", 100, WHITE, kM(tg, "fax"))
    TX(d, 390, "AU PORTE-À-PORTE", 90, AMBER, kM(tg, "pap"))
    ks = kM(tg, "sept2")
    if ks > 0 and kc <= 0: counter(d, 560, 1, 7, ks, 0.5, 170, GOLD, "{} ANS")
    if 0 < kc < 0.9: hit = stamp(img, "BAM !", (W / 2, 600), 160, -8, kc, RED2)
    kd = kM(tg, "dechire")
    if kd > 0 and kM(tg, "sortir") <= 0: card_tear(img, W / 2, 680, kd); d = ImageDraw.Draw(img)
    ko = kM(tg, "sortir")
    if ko > 0: hit = max(hit, stamp(img, "DEHORS !", (W / 2, 620), 150, -6, ko, RED2))
    return dict(hit=hit, shake=hit * 0.7)

def s_idee(img, d, tg, k):
    ku = kM(tg, "usines")
    hit = 0.0
    if ku <= 0:
        img.paste(FLAT); d = ImageDraw.Draw(img)
        shadow(d, W / 2 + 240, FEET, 235, (50, 30, 20)); P(img, W / 2 + 240, FEET, 235, "stand", facing=-1); d = ImageDraw.Draw(img)
        topsh(img, 0.8); d = ImageDraw.Draw(img)
        badge(d, 180, 330, "27 ANS", kM(tg, "a27"), GOLD, 110)
        TX(d, 300, "UN SOIR…", 90, WHITE, kM(tg, "a27") + 0.3, x=W / 2 + 90, maxw=700)
        kc = kM(tg, "coupe"); ki = kM(tg, "idee"); ke = kM(tg, "economies")
        if ke > 0:
            TX(d, 430, "TOUTES SES ÉCONOMIES", 80, GOLD, ke)
            jar(d, W / 2, 780, 1.3, min(1, ke / 0.9)); return dict(hit=0.0)
        if kc > -0.3:
            cut = eout(max(0, kc - 0.6) / 0.6)
            tights(d, W / 2 - 80, 820, 1.15, cut)
            op = abs(math.sin(max(0, kc) * 7)) if kc < 1.2 else 0.2
            scissors(d, W / 2 + 120, 1050, 0.9, op)
        if ki > 0:
            TX(d, 430, "UNE IDÉE QUI", 84, ORANGE, ki)
            TX(d, 540, "N'EXISTE PAS ENCORE", 76, WHITE, ki - 0.2)
        return dict(hit=0.0)
    img.paste(FAC_R); d = ImageDraw.Draw(img); rainfall(d, tg, 0.9)
    shadow(d, W / 2, FEET, 245); P(img, W / 2, FEET, 245, run_pose(tg * 6) if kM(tg, "toutes") <= 0 else "sad"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 280, "LES USINES", 120, WHITE, ku)
    kt = kM(tg, "toutes")
    for i in range(3):
        if kt - i * 0.22 > 0: hit = max(hit, stamp(img, "NON", (W / 2 + (i - 1) * 300, 520 + (i % 2) * 120), 120, (-10, 6, -4)[i], kt - i * 0.22, RED2))
    if kt > 0.7: TX(d, 800, "TOUTES", 130, RED2, kt - 0.7)
    return dict(hit=hit, shake=hit * 0.6)

def s_doute(img, d, tg, k):
    kf = kM(tg, "pour_moi"); hit = 0.0
    img.paste(FAC_R); d = ImageDraw.Draw(img); rainfall(d, tg, 1.0)
    shadow(d, W / 2, FEET, 250)
    P(img, W / 2, FEET - 90 / ZF, 250, "kneel"); d = ImageDraw.Draw(img)
    dim(img, 0.25); topsh(img); d = ImageDraw.Draw(img)
    TX(d, 280, "ELLE AURAIT PU SE DIRE…", 80, WHITE, kM(tg, "aurait"))
    if kf > 0: hit = stamp(img, "« PAS POUR MOI »", (W / 2, 520), 120, -6, kf, RED2)
    return dict(hit=hit)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); kr = kM(tg, "porte_cri")
    c = (W / 2, 820)
    r = eout(max(0, kr) / 1.0) * 2300 if kr > 0 else 0
    img.paste(reveal(FACR_ARR, CORG_ARR, c, r)); d = ImageDraw.Draw(img)
    if kr < 0.6: rainfall(d, tg, max(0, 1 - max(0, kr) / 0.6))
    op = eout(max(0, kk) / (max(0.3, M("porte_cri", 99) - K["boom"]) + 0.2))
    light_door(img, W / 2, FEET - 40, 420, 820, op, min(1, kk / 0.3)); d = ImageDraw.Draw(img)
    rays(img, min(1, max(0, kr) / 0.5)); d = ImageDraw.Draw(img)
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.14, 1.25); d = ImageDraw.Draw(img)
    burst(d, c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    shadow(d, W / 2, FEET, 270)
    P(img, W / 2, FEET, 270, POSES["sad"] if kb_ < 0 else (POSES["up"] if kr > 0 else POSES["shout"])); d = ImageDraw.Draw(img)
    topsh(img, 0.7); d = ImageDraw.Draw(img)
    hit = max(0, 1 - kk / 0.3) if kk > 0 else 0
    e = eout(kk / 0.22) if kk > 0 else 0
    x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr) / 0.22))
    f1 = fit("ELLE VA OUVRIR", 130, 960); f2 = pop(kr, fit("SA PROPRE PORTE !", 120, 980), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0)
        if kb_ > 0: text(d, (x1 + o, 400), "ELLE VA OUVRIR", f1, cc, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
        if kr > 0: text(d, (x2 - o, 560), "SA PROPRE PORTE !", f2, cc if cc != WHITE else GOLD, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_usine(img, d, tg, k):
    kr = kM(tg, "rappelle"); kt = kM(tg, "trois"); kc = kM(tg, "convaincu"); hit = 0.0
    img.paste(FAC_G); d = ImageDraw.Draw(img)
    shadow(d, W / 2 + 200, FEET, 245); P(img, W / 2 + 200, FEET, 245, "up" if kc > 0 else "stand", facing=-1); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 260, "2 SEMAINES PLUS TARD…", 84, WHITE, k)
    if kr > 0 and kt <= 0: phone(d, W / 2 - 200, 700, 1.3, kr)
    if kt > 0:
        TX(d, 420, "SES 3 FILLES", 120, ORANGE, kt)
        for i in range(3):   # trois petites silhouettes
            P(img, W / 2 - 300 + i * 150, 1000, 110 + i * 8, "up" if kc > 0 else "stand", fixed=True)
        d = ImageDraw.Draw(img)
        TX(d, 560, "L'ONT CONVAINCU", 84, WHITE, kt + 0.4)
    if kc > 0: hit = stamp(img, "OUI !", (W / 2 + 230, 780), 130, -6, kc + 0.25, (60, 200, 120))
    return dict(hit=hit, flash=0.3 * max(0, 1 - kc / 0.25) if 0 < kc < 0.25 else 0)

def s_magasin(img, d, tg, k):
    kt = kM(tg, "toilettes"); kv = kM(tg, "vendu"); hit = 0.0
    img.paste(STORE); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 250, (150, 130, 110)); P(img, W / 2, FEET, 250, "point" if kt > 0 and kv <= 0 else ("up" if kv > 0 else run_pose(tg * 6))); d = ImageDraw.Draw(img)
    topsh(img, 0.8); d = ImageDraw.Draw(img)
    TX(d, 260, "UN GRAND MAGASIN", 100, WHITE, kM(tg, "magasin"))
    TX(d, 380, "RENDEZ-VOUS", 90, GOLD, kM(tg, "magasin") + 0.6)
    if kt > 0 and kv <= 0:
        TX(d, 540, "ELLE LE MONTRE", 90, ORANGE, kt)
        TX(d, 650, "ELLE-MÊME", 110, WHITE, kt + 0.3)
    if kv > 0:
        hit = stamp(img, "VENDU !", (W / 2, 560), 160, -6, kv, GOLD)
        counter(d, 780, 1, 7, kM(tg, "sept3"), 0.6, 150, WHITE, "{} MAGASINS")
    return dict(hit=hit, flash=0.3 * max(0, 1 - kv / 0.25) if 0 < kv < 0.25 else 0)

def s_succes(img, d, tg, k):
    kc = kM(tg, "coeur"); ke = kM(tg, "entreprise"); hit = 0.0
    img.paste(STORE); d = ImageDraw.Draw(img); confetti(d, max(0, kc) * 0.6, 0.7 if kc > 0 else 0)
    shadow(d, W / 2, FEET, 255, (150, 130, 110)); P(img, W / 2, FEET - (14 * abs(math.sin(k * 6)) if kc > 0 else 0), 255, "up" if kc > 0 else "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.8); d = ImageDraw.Draw(img)
    if ke <= 0:
        TX(d, 260, "2000", 130, WHITE, kM(tg, "y2000"))
        TX(d, 390, "UNE CÉLÈBRE PRÉSENTATRICE", 64, ICE, kM(tg, "y2000") + 0.4)
        if kc > 0:
            heart(d, W / 2, 760, 150, PINK, kc)
            hit = stamp(img, "COUP DE CŒUR", (W / 2, 560), 110, -5, kc, GOLD)
        return dict(hit=hit)
    TX(d, 270, "SON ENTREPRISE", 100, WHITE, ke)
    globe(d, W / 2, 720, 210, ke, ICE)
    km = kM(tg, "monde")
    if km > 0: hit = stamp(img, "DANS LE MONDE ENTIER", (W / 2, 450), 84, -4, km, GOLD)
    return dict(hit=hit)

def s_regard(img, d, tg, k):
    ks = kM(tg, "sienne"); hit = 0.0
    img.paste(COR_G); d = ImageDraw.Draw(img)
    light_door(img, W / 2, HOR + (FEET - HOR) / 3.0, 300 / 3.0 * 3, 760 / 3.0 * 1.6, eout(max(0, ks) / 0.6), 1.0 if ks > 0 else 0.35); d = ImageDraw.Draw(img)
    rays(img, 0.4 + 0.5 * min(1, max(0, ks) / 0.5)); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 255, (120, 90, 70)); P(img, W / 2, FEET, 255, "up" if ks > 0 else "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 250, "ON LUI FERMAIT", 96, WHITE, kM(tg, "femme"))
    TX(d, 360, "TOUTES LES PORTES…", 92, ICE, kM(tg, "portes"))
    if ks > 0: hit = stamp(img, "ELLE A OUVERT LA SIENNE", (W / 2, 540), 84, -4, ks, GOLD)
    return dict(hit=hit, flash=0.4 * max(0, 1 - ks / 0.25) if ks > 0 else 0)

def duo(img, tg, kc, ka):
    """deux panneaux de choix : CACHE (froid) / ASSUME (doré), celui qu'on prononce s'allume"""
    for x, s_, kk, col in ((318, "CACHE", kc, ICE), (762, "ASSUME", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 200 * p, 88 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(96 * p), 335 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "cache1"); ka = kM(tg, "assume1"); ke = kM(tg, "ecris"); hit = 0.0
    img.paste(CAST); J = _H(img, "choix", k, tg)
    if kc > 0: voice(img, J["head"][0], J["head"][1], tg, 1.0 if ka <= 0 else 0.0)
    topsh(img, 0.9); duo(img, tg, kc, ka); d = ImageDraw.Draw(img)
    text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    kq = kM(tg, "accentq")
    if kq > 0: TX(d, 410, "TON ACCENT, TU LE…", 88, WHITE, kq)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_question(img, d, tg, k):
    img.paste(BOUL); dim(img, 0.6); d = ImageDraw.Draw(img)
    MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0); gx, gy = proj(C + 330, 1.5); PIC(img, gx, gy, HREF / 1.5, 180, "fist", 0, tg)
    return dict(hit=0.0)

def s_you(img, d, tg, k):
    kf = kM(tg, "fermee"); kv = kM(tg, "vie"); hit = 0.0
    img.paste(COR_N); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 262)
    P(img, W / 2, FEET, 262, blend_pose(POSES["stand"], POSES["point"], eout(max(0, k) / 0.4)))
    dim(img, 0.25); topsh(img); d = ImageDraw.Draw(img)
    text(d, (W / 2, 300), "ET TOI ?", int(150 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    TX(d, 470, "UNE PORTE FERMÉE", 100, WHITE, kf)
    if kv > 0: hit = stamp(img, "VA DÉCIDER DE TA VIE ?", (W / 2, 630), 90, -4, kv, GOLD)
    return dict(hit=hit)

STAD_AMAT = COR_N

def s_abonne(img, d, tg, k):
    img.paste(STAD_AMAT); d = ImageDraw.Draw(img)
    dim(img, 0.6); d = ImageDraw.Draw(img)
    hit = 0.0
    P(img, 200, FEET + 20, 215, "point", fixed=True); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8)
    bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 420 - bh / 2, W / 2 + bw / 2, 420 + bh / 2), int(40 * sc), fill=RED)
    text(d, (W / 2 - bw / 2 + 90 * sc, 420), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 420), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 660, "DEMAIN · ÉPISODE 20", 74, GOLD, kd)
        kc = kM(tg, "mecanicien")
        if kc > 0:
            text(d, (W / 2, 770), typew("LE MÉCANICIEN DONT", kc, 30), fit("LE MÉCANICIEN DONT", 68, 960), WHITE, BOLD, stroke=6, scol=BG)
            text(d, (W / 2, 860), typew("L'USINE A ÉTÉ DÉTRUITE…", kc - 0.6, 30), fit("L'USINE A ÉTÉ DÉTRUITE…", 68, 960), WHITE, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

SCENES = {"hook": s_hook, "intro": s_intro, "droit": s_droit, "fax": s_fax, "idee": s_idee, "doute": s_doute, "cri": s_cri,
          "usine": s_usine, "magasin": s_magasin, "succes": s_succes, "regard": s_regard, "you": s_you,
          "abonne": s_abonne, "question": s_question, "logo": s_logo}

def PATH(typ, k, tg):
    st = SC[typ]
    if typ == "hook":    return _seg(k, [(0, 1.0, 0, 0), (4.0, 1.15, 0, 0)]) + (False,)
    if typ == "intro":   return _seg(k, [(0, 2.6, 0, 0), (1.8, 1.05, 0, 0)]) + (False,)
    if typ == "droit":   return _seg(k, [(0, 2.2, -200, 0), (2.0, 1.05, 0, 0)]) + (False,)
    if typ == "fax":     # elle avance dans le couloir, de porte en porte, vers la caméra
        o = MK_("sortir") - st
        if k < o: return _seg(k, [(0, 3.4, 0, 0), (o, 1.15, 0, 0)]) + (False,)
        return _seg(k, [(o, 1.15, 0, 0), (o + 1.0, 1.6, -180, 0)]) + (False,)
    if typ == "idee":
        u = MK_("usines") - st
        if k < u: return (1.0, 0.0, 0.0, 0.0, False)
        return _seg(k, [(u, 2.6, 0, 0), (u + 1.4, 1.1, 0, 0)]) + (False,)
    if typ == "doute":   return _seg(k, [(0, 1.5, 0, 0), (2.0, 1.0, 0, 0)]) + (False,)
    if typ == "cri":
        r = MK_("porte_cri") - st
        return _seg(k, [(0, 1.6, 0, 0), (r, 1.6, 0, 0), (r + 1.2, 0.95, 0, 0)]) + (False,)
    if typ == "usine":   return _seg(k, [(0, 2.4, 200, 0), (2.0, 1.05, 0, 0)]) + (False,)
    if typ == "magasin": return _seg(k, [(0, 3.0, 0, 0), (2.0, 1.05, 0, 0)]) + (False,)
    if typ == "succes":  return _seg(k, [(0, 1.3, 0, 0), (3.0, 1.0, 0, 0)]) + (False,)
    if typ == "regard":  return _seg(k, [(0, 1.0, 0, 0), (3.4, 2.4, 0, 0)]) + (False,)   # elle marche vers la porte de lumière
    if typ == "you":     return _seg(k, [(0, 1.35, -150, 0), (2.0, 0.9, 60, 0)]) + (False,)
    return (1.0, 0.0, 0.0, 0.0, False)

def CAMF(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1))
    dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "hook":    return (lerp(1.25, 1.08, u), lerp(40, -30, u) + hh[0], lerp(50, 0, u) + hh[1], lerp(0.06, -0.03, u), -0.03, lerp(-1.5, 0, u))
    if typ == "intro":   return (lerp(1.08, 1.18, u), lerp(-60, 60, u), hh[1], lerp(0.08, -0.05, u), 0.05, 0.0)
    if typ == "droit":   return (lerp(1.18, 1.06, u), lerp(70, -50, u) + hh[0], hh[1], lerp(-0.07, 0.07, u), -0.05, 0.0)
    if typ == "fax":     return (1.1 + 0.02 * math.sin(tg * 7), hh[0] * 2, hh[1] * 2 + 6 * math.sin(tg * 7), lerp(0.07, -0.07, u), 0.04, 1.0 * math.sin(tg * 3.5))
    if typ == "idee":    return (lerp(1.06, 1.2, u), hh[0], lerp(30, -30, u), lerp(0.06, -0.06, u), 0.05, 0.0)
    if typ == "doute":   return (lerp(1.06, 1.22, u), hh[0], lerp(0, -40, u), 0.0, 0.06, 0.0)
    if typ == "cri":
        kb = max(0.0, tg - M("porte_cri", 99))
        orb = math.sin(min(1, kb / 1.8) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    if typ == "usine":   return (lerp(1.2, 1.06, u), hh[0] * 1.5, lerp(-30, 30, u), lerp(-0.07, 0.05, u), -0.04, 0.0)
    if typ == "magasin": return (lerp(1.08, 1.2, u), lerp(-80, 60, u) + hh[0], hh[1], lerp(-0.07, 0.07, u), 0.03, 0.0)
    if typ == "succes":  return (lerp(1.06, 1.18, u), hh[0] * 2, hh[1], lerp(0.09, -0.09, u), 0.05, 1.0 * math.sin(tg * 3))
    if typ == "regard":  return (lerp(1.18, 1.06, u), hh[0], lerp(-40, 30, u), lerp(0.08, -0.06, u), 0.05, 0.0)
    if typ == "you":     return (lerp(1.06, 1.16, u), lerp(-60, 30, u) + hh[0], hh[1], lerp(0.06, -0.04, u), 0.0, 0.0)
    return None

# =============================================================== ép. 20 (27/11/2026) — Soichiro Honda « Tu as tout perdu ? » (2e histoire BUSINESS)
# Décors NOUVEAUX : USINE EN RUINES (murs de briques brisés, poutres tombées, gravats, poussière) aube grise / dorée avec un petit atelier neuf,
# VILLAGE JAPONAIS au crépuscule (montagnes génériques, rizières en terrasses, maisons en bois aux toits courbes, forge rougeoyante),
# GARAGE-ATELIER la nuit / doré (panneau d'outils, établi, lampe suspendue, moteur sur support, pneus), ROUTE CÔTIÈRE de course (falaises, mer, murets).
# Héros = silhouette lumineuse masculine (on retire la queue de cheval de l'ép. 19). Aucun logo, marque ni nom à l'écran.
_PLAYER0 = _PL_ORIG
RED2 = (255, 70, 60); GREEN2 = (70, 220, 120)

def _dust(d, tg, amt=1.0, col=(200, 190, 170), seed=3):
    r = np.random.default_rng(seed)
    for i in range(90):
        x0, y0, sp = r.uniform(0, W), r.uniform(0, H), r.uniform(0.3, 1.0)
        x = (x0 + tg * 40 * sp) % W; y = (y0 - tg * 25 * sp) % H; s = 2 + 3 * sp
        c = mix((30, 30, 40), col, amt * sp)
        d.ellipse((x - s, y - s, x + s, y + s), fill=c)

def _mountains(d, cfar, cnear, snow=None):
    for (pts, c) in (([(-100, HOR - 250), (120, HOR - 470), (330, HOR - 330), (520, HOR - 560), (760, HOR - 360), (940, HOR - 500), (1200, HOR - 300), (1200, HOR), (-100, HOR)], cfar),
                     ([(-100, HOR - 120), (200, HOR - 280), (420, HOR - 170), (700, HOR - 300), (980, HOR - 160), (1200, HOR - 230), (1200, HOR), (-100, HOR)], cnear)):
        d.polygon(pts, fill=c)
    if snow:
        for (x, y) in ((520, HOR - 560), (120, HOR - 470), (940, HOR - 500)):
            d.polygon([(x, y), (x - 55, y + 70), (x - 20, y + 55), (x + 10, y + 75), (x + 50, y + 62)], fill=snow)

def _jhouse(d, cx, by, w, h, wall, roof, lit=None):
    """maison en bois au toit de tuiles courbé (générique)"""
    d.rectangle((cx - w / 2, by - h, cx + w / 2, by), fill=wall)
    for i in range(1, 4): d.line((cx - w / 2 + i * w / 4, by - h, cx - w / 2 + i * w / 4, by), fill=mix(wall, (0, 0, 0), 0.35), width=max(1, int(w / 60)))
    if lit: d.rectangle((cx - w * 0.3, by - h * 0.7, cx + w * 0.3, by - h * 0.25), fill=lit)
    rh = h * 0.55; ov = w * 0.18
    pts = [(cx - w / 2 - ov, by - h + rh * 0.05)]
    for u in np.linspace(0, 1, 9):
        x = lerp(cx - w / 2 - ov, cx, u); y = by - h - rh * (u ** 0.7) + rh * 0.12 * math.sin(u * math.pi) * 0
        pts.append((x, y - rh * 0.15 * (1 - u) ** 3 * 0))
    pts.append((cx, by - h - rh))
    for u in np.linspace(0, 1, 9):
        x = lerp(cx, cx + w / 2 + ov, u); y = by - h - rh * ((1 - u) ** 0.7)
        pts.append((x, y))
    pts.append((cx + w / 2 + ov, by - h + rh * 0.05))
    # bords relevés
    pts = [(pts[0][0] - ov * 0.25, pts[0][1] - rh * 0.25)] + pts + [(pts[-1][0] + ov * 0.25, pts[-1][1] - rh * 0.25)]
    d.polygon(pts, fill=roof)
    d.line((cx - w * 0.15, by - h - rh, cx + w * 0.15, by - h - rh), fill=mix(roof, (0, 0, 0), 0.4), width=max(2, int(w / 30)))

def make_village(mode="dusk"):
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (40, 36, 80), (250, 150, 110), 1.2)
    _glow(img, (W / 2 - 200, HOR - 360, W / 2 + 200, HOR + 40), (255, 190, 120), 160, 60); d = ImageDraw.Draw(img)
    _mountains(d, (90, 80, 120), (60, 54, 90), (230, 220, 235))
    _ground(d, (70, 96, 60), (36, 52, 34), 0.05)
    for z in np.arange(0.7, 8, 0.55):   # rizières en terrasses (reflets)
        a = proj(-3000, z); b = proj(W + 3000, z)
        d.line((a[0], a[1], b[0], b[1]), fill=(150, 130, 120), width=max(1, int(5 / z)))
    for xw, z, s in ((-500, 3.2, 1.0), (250, 4.5, 0.9), (W - 150, 3.6, 1.0), (W + 600, 2.7, 1.1), (W / 2 + 80, 7.0, 0.8)):
        q = proj(xw, z)
        _jhouse(d, q[0], q[1], 520 * s / z, 300 * s / z, (120, 86, 60), (46, 44, 56), (255, 190, 110))
    # forge rougeoyante à gauche (premier plan)
    q = proj(-150, 1.6)
    _jhouse(d, q[0], q[1], 520 / 1.6, 330 / 1.6, (96, 70, 52), (40, 38, 48), (255, 120, 50))
    _glow(img, (q[0] - 260, q[1] - 340, q[0] + 260, q[1] + 60), (255, 120, 40), 150, 50)
    return img

def make_ruins(mode="dawn"):
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    if gold: _grad(d, 0, HOR, (90, 70, 120), (255, 190, 110), 1.1)
    else:    _grad(d, 0, HOR, (40, 46, 64), (120, 120, 130), 1.0)
    if gold:
        _glow(img, (W / 2 - 300, HOR - 420, W / 2 + 300, HOR + 60), (255, 210, 140), 220, 70); d = ImageDraw.Draw(img)
    brick = (120, 64, 50) if not gold else (190, 110, 76); dk = mix(brick, (0, 0, 0), 0.4)
    _ground(d, (90, 84, 80) if not gold else (180, 140, 100), (40, 38, 36) if not gold else (110, 80, 60), 0.05)
    rng = np.random.default_rng(45)
    # murs brisés (silhouettes en dents irrégulières)
    for x0, x1, hmax, z in ((-200, 380, 520, 3.0), (620, 1250, 600, 3.4), (200, 760, 300, 5.5)):
        a = proj(x0, z); b = proj(x1, z)
        xs = np.linspace(a[0], b[0], 14); top = [a[1] - rng.uniform(0.25, 1.0) * hmax / z * 2 for _ in xs]
        poly = [(a[0], a[1])] + list(zip(xs, top)) + [(b[0], b[1])]
        d.polygon(poly, fill=brick)
        for yy in np.arange(min(top), a[1], 14 / z * 3): d.line((a[0], yy, b[0], yy), fill=dk, width=1)
        for xx in xs[1:-1:3]:   # fenêtres vides
            ty = min(top); d.rectangle((xx - 18, a[1] - 120 / z * 3, xx + 18, a[1] - 60 / z * 3), fill=(30, 30, 40) if not gold else (255, 220, 150))
    # cheminée cassée
    q = proj(W - 200, 4.0); d.polygon([(q[0] - 26, q[1]), (q[0] + 26, q[1]), (q[0] + 22, q[1] - 300), (q[0] + 4, q[1] - 330), (q[0] - 22, q[1] - 290)], fill=dk)
    # poutres tombées + gravats au premier plan
    for (xa, za, xb, zb) in ((-300, 1.3, 300, 2.4), (W - 50, 1.5, W / 2 + 200, 2.8), (W / 2 - 500, 2.0, W / 2 + 100, 1.4)):
        pa = proj(xa, za); pb = proj(xb, zb)
        d.line((pa[0], pa[1] - 40, pb[0], pb[1] - 120), fill=(60, 44, 36) if not gold else (130, 90, 60), width=26)
    for i in range(70):
        z = rng.uniform(1.1, 6); xw = rng.uniform(-1500, W + 1500); q = proj(xw, z); r = rng.uniform(20, 60) / z
        d.polygon([(q[0] - r, q[1]), (q[0] - r * 0.3, q[1] - r * 0.9), (q[0] + r * 0.6, q[1] - r * 0.6), (q[0] + r, q[1])], fill=mix(brick, (60, 60, 60), rng.uniform(0, 0.5)))
    if gold:   # petit atelier neuf, fenêtre allumée, au fond
        q = proj(W / 2 + 40, 4.2); w_ = 600 / 4.2 * 2; h_ = 340 / 4.2 * 2
        d.rectangle((q[0] - w_ / 2, q[1] - h_, q[0] + w_ / 2, q[1]), fill=(160, 110, 70))
        d.polygon([(q[0] - w_ / 2 - 20, q[1] - h_), (q[0], q[1] - h_ - 70), (q[0] + w_ / 2 + 20, q[1] - h_)], fill=(80, 60, 60))
        d.rectangle((q[0] - w_ * 0.3, q[1] - h_ * 0.7, q[0] + w_ * 0.05, q[1] - h_ * 0.3), fill=(255, 230, 150))
        d.rectangle((q[0] + w_ * 0.15, q[1] - h_ * 0.75, q[0] + w_ * 0.38, q[1]), fill=(255, 210, 120))
        _glow(img, (q[0] - w_, q[1] - h_ * 1.4, q[0] + w_, q[1] + 40), (255, 210, 130), 90, 40)
    return img

def make_garage(mode="night"):
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    wall = (56, 60, 74) if not gold else (150, 112, 84)
    d.rectangle((0, 0, W, HOR), fill=wall)
    for x in range(0, W, 120): d.line((x, 0, x, HOR), fill=mix(wall, (0, 0, 0), 0.18), width=3)
    # porte de garage ouverte sur la rue (nuit / soleil)
    d.rectangle((W - 420, HOR - 560, W - 40, HOR), fill=(16, 22, 46) if not gold else (255, 200, 130))
    if not gold: _stars(d, 20, HOR - 300, 5)
    d.rectangle((W - 420, HOR - 600, W - 40, HOR - 560), fill=(90, 90, 100))
    # panneau d'outils (clés, marteaux) à gauche
    d.rectangle((60, 300, 560, 700), fill=mix(wall, (255, 255, 255), 0.1))
    tc = (200, 206, 220) if not gold else (255, 236, 200)
    for i in range(5):
        x = 110 + i * 95
        d.line((x, 340, x, 560), fill=tc, width=12); d.ellipse((x - 24, 322, x + 24, 370), outline=tc, width=10)
    for i in range(3):
        x = 140 + i * 140; d.rectangle((x - 40, 600, x + 40, 630), fill=tc); d.line((x, 630, x, 690), fill=(140, 100, 70), width=12)
    _ground(d, (80, 82, 90) if not gold else (190, 150, 110), (40, 40, 46) if not gold else (110, 84, 64), 0.03)
    # établi
    a = proj(-260, 1.6); b = proj(380, 1.6)
    d.rectangle((a[0], a[1] - 260 / 1.6 * 1.6, b[0], a[1] - 230 / 1.6 * 1.6), fill=(150, 104, 66))
    d.rectangle((a[0] + 10, a[1] - 230, a[0] + 30, a[1]), fill=(90, 64, 44)); d.rectangle((b[0] - 30, a[1] - 230, b[0] - 10, a[1]), fill=(90, 64, 44))
    # pile de pneus à droite
    for j in range(3):
        q = proj(W + 120, 2.0); y = q[1] - j * 46
        d.ellipse((q[0] - 90, y - 40, q[0] + 90, y + 10), fill=(26, 26, 30), outline=(70, 70, 80), width=4)
    # lampe suspendue
    d.line((W / 2, 0, W / 2, 230), fill=(30, 30, 34), width=6)
    d.polygon([(W / 2 - 90, 300), (W / 2 + 90, 300), (W / 2 + 40, 230), (W / 2 - 40, 230)], fill=(60, 64, 70))
    _glow(img, (W / 2 - 420, 200, W / 2 + 420, HOR + 500), (255, 220, 150), 120 if not gold else 160, 80)
    return img

def make_coast(mode="day"):
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR - 200, (70, 120, 190) if not gold else (110, 80, 140), (200, 220, 240) if not gold else (255, 190, 120), 1.0)
    d.rectangle((0, HOR - 200, W, HOR), fill=(40, 90, 140) if not gold else (200, 130, 110))
    for y in np.arange(HOR - 190, HOR, 18): d.line((0, y, W, y), fill=(90, 150, 200) if not gold else (255, 190, 140), width=2)
    # collines vertes à droite
    d.polygon([(W * 0.45, HOR), (W * 0.7, HOR - 260), (W, HOR - 330), (W, HOR)], fill=(60, 110, 60) if not gold else (150, 110, 70))
    _ground(d, (80, 130, 70) if not gold else (170, 130, 80), (40, 70, 40) if not gold else (110, 80, 50), 0.04)
    # route en perspective + murets de pierre
    d.polygon([proj(W / 2 - 300, 0.5), proj(W / 2 + 300, 0.5), proj(W / 2 + 300, 12), proj(W / 2 - 300, 12)], fill=(70, 72, 80) if not gold else (130, 110, 100))
    for z in np.arange(0.8, 12, 0.9):
        a = proj(W / 2 - 10, z); b = proj(W / 2 - 10, z + 0.4); d.line((a, b), fill=(240, 240, 240), width=max(1, int(10 / z)))
    for side in (-1, 1):
        for z in np.arange(0.6, 12, 0.35):
            q = proj(W / 2 + side * 340, z); hh = 50 / z
            d.rectangle((q[0] - 40 / z, q[1] - hh, q[0] + 40 / z, q[1]), fill=(150, 146, 136) if not gold else (210, 170, 130))
    return img

VIL = make_village(); RUIN_D = make_ruins("dawn"); RUIN_G = make_ruins("gold")
GAR_N = make_garage("night"); GAR_G = make_garage("gold"); COAST = make_coast("day"); COAST_G = make_coast("gold")
RUIND_ARR = np.asarray(RUIN_D.convert("RGB")).astype(np.float32); RUING_ARR = np.asarray(RUIN_G.convert("RGB")).astype(np.float32)
STAD_AMAT = GAR_N

# ---------------------------------------------------------------- objets
def series_banner(d, tg):
    if tg > 4.6 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 4.25) / 0.35)
    y = -150 + 220 * e - 260 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 20", 40, GOLD, MONO)

def ring(d, cx, cy, r, col, w=None):
    w = w or max(3, int(r * 0.28))
    d.ellipse((cx - r, cy - r * 0.42, cx + r, cy + r * 0.42), outline=col, width=w)
    d.arc((cx - r, cy - r * 0.42 + 3, cx + r, cy + r * 0.42 + 3), 10, 170, fill=mix(col, (0, 0, 0), 0.4), width=max(2, w // 2))

def ring_grid(img, d, ks, kj):
    """50 segments de piston (10 x 5) ; au contrôle, 47 barrés en rouge, 3 brillent en vert"""
    good = {7, 23, 41}
    for i in range(50):
        r_, c_ = divmod(i, 10)
        cx = 120 + c_ * 93; cy = 560 + r_ * 92
        a = ks * 2.5 - i * 0.04
        if a <= 0: continue
        sc = min(1, a)
        col = (200, 206, 220)
        if kj > 0:
            jj = kj * 3 - (i % 10) * 0.05
            if jj > 0: col = GREEN2 if i in good else mix(col, (110, 60, 60), min(1, jj))
        ring(d, cx, cy, 34 * sc, col)
        if kj > 0 and i not in good and kj * 3 - (i % 10) * 0.05 > 0.3:
            d.line((cx - 26, cy - 22, cx + 26, cy + 22), fill=RED2, width=7); d.line((cx - 26, cy + 22, cx + 26, cy - 22), fill=RED2, width=7)
        if kj > 0.4 and i in good:
            _glow(img, (cx - 60, cy - 50, cx + 60, cy + 50), (120, 255, 160), 120, 14); d = ImageDraw.Draw(img); ring(d, cx, cy, 34, GREEN2)
    return ImageDraw.Draw(img)

def anvil(img, d, cx, cy, s, tg, k):
    d.polygon([(cx - 150 * s, cy - 60 * s), (cx + 110 * s, cy - 60 * s), (cx + 200 * s, cy - 100 * s), (cx + 120 * s, cy - 20 * s), (cx + 60 * s, cy - 20 * s), (cx + 60 * s, cy + 50 * s),
               (cx + 120 * s, cy + 90 * s), (cx - 140 * s, cy + 90 * s), (cx - 80 * s, cy + 50 * s), (cx - 80 * s, cy - 20 * s), (cx - 150 * s, cy - 30 * s)], fill=(50, 52, 60), outline=(120, 120, 130))
    ph = (tg * 2.2) % 1.0
    if ph < 0.15:
        burst(d, cx, cy - 70 * s, ph * 6, 18, 220 * s, (255, 190, 80), 7, 5)
    _glow(img, (cx - 120 * s, cy - 140 * s, cx + 120 * s, cy), (255, 120, 40), 90, 20)

def bicycle(d, cx, cy, s, tg, motor=True):
    R = 110 * s; col = (230, 234, 244); ang = tg * 9
    for wx in (cx - 170 * s, cx + 170 * s):
        d.ellipse((wx - R, cy - R, wx + R, cy + R), outline=col, width=int(9 * s))
        for j in range(6):
            a = ang + j * math.pi / 3; d.line((wx, cy, wx + R * math.cos(a), cy + R * math.sin(a)), fill=mix(col, (0, 0, 0), 0.3), width=max(1, int(3 * s)))
    p = (cx - 20 * s, cy - 10 * s); seat = (cx - 60 * s, cy - 170 * s); head = (cx + 120 * s, cy - 180 * s)
    for a, b in ((p, seat), (p, head), (seat, head), (p, (cx - 170 * s, cy)), (seat, (cx - 170 * s, cy)), (head, (cx + 170 * s, cy))):
        d.line((a, b), fill=ORANGE, width=int(12 * s))
    d.line((seat[0] - 40 * s, seat[1], seat[0] + 30 * s, seat[1]), fill=(40, 40, 46), width=int(16 * s))
    d.line((head[0] - 30 * s, head[1] - 20 * s, head[0] + 40 * s, head[1] - 30 * s), fill=col, width=int(10 * s))
    if motor:
        sh = 4 * s * math.sin(tg * 60)
        d.rounded_rectangle((cx - 70 * s, cy - 120 * s + sh, cx + 40 * s, cy - 40 * s + sh), int(14 * s), fill=(70, 74, 84), outline=GOLD, width=int(4 * s))
        for j in range(4): d.line((cx - 60 * s + j * 25 * s, cy - 120 * s + sh, cx - 60 * s + j * 25 * s, cy - 140 * s + sh), fill=(150, 150, 160), width=int(6 * s))
        for j in range(5):   # bouffées d'échappement
            u = (tg * 1.6 + j / 5) % 1.0
            rr = (14 + 40 * u) * s
            x = cx - 200 * s - 220 * s * u; y = cy - 30 * s - 50 * s * u
            d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=mix((200, 200, 210), (40, 44, 60), u))

def motorbike(d, cx, cy, s, col=(230, 60, 50), tilt=0.0):
    """moto de course stylisée (sans numéro ni marque) + pilote recroquevillé"""
    R = 70 * s
    for wx in (cx - 120 * s, cx + 120 * s):
        d.ellipse((wx - R, cy - R, wx + R, cy + R), fill=(20, 20, 24), outline=(150, 150, 160), width=int(6 * s))
    d.polygon([(cx - 140 * s, cy - 40 * s), (cx - 40 * s, cy - 120 * s), (cx + 120 * s, cy - 120 * s), (cx + 170 * s, cy - 50 * s), (cx + 40 * s, cy - 10 * s)], fill=col)
    d.ellipse((cx - 40 * s, cy - 230 * s, cx + 40 * s, cy - 150 * s), fill=(240, 240, 240))
    d.polygon([(cx - 80 * s, cy - 120 * s), (cx - 30 * s, cy - 180 * s), (cx + 60 * s, cy - 160 * s), (cx + 20 * s, cy - 110 * s)], fill=(30, 30, 40))

def chequered(d, cx, cy, s, tg):
    d.line((cx, cy, cx, cy - 360 * s), fill=(220, 220, 220), width=int(10 * s))
    for i in range(6):
        for j in range(4):
            wv = 14 * s * math.sin(tg * 6 + i * 0.7)
            x = cx + i * 40 * s; y = cy - 360 * s + j * 40 * s + wv
            d.rectangle((x, y, x + 40 * s, y + 40 * s), fill=(250, 250, 250) if (i + j) % 2 == 0 else (20, 20, 20))

def cracks(d, k, seed=8):
    if k <= 0: return
    r = np.random.default_rng(seed)
    for i in range(7):
        x, y = W / 2 + r.uniform(-300, 300), HOR + r.uniform(60, 400)
        for j in range(int(min(1, k * 2) * 8)):
            nx, ny = x + r.uniform(-90, 90), y + r.uniform(20, 90)
            d.line((x, y, nx, ny), fill=(20, 16, 14), width=6); x, y = nx, ny

def debris(d, k, seed=9):
    if k <= 0: return
    r = np.random.default_rng(seed)
    for i in range(30):
        x0 = r.uniform(0, W); t = k - r.uniform(0, 0.8)
        if t <= 0: continue
        y = -60 + 1600 * t * t; s = r.uniform(14, 40)
        d.polygon([(x0 - s, y), (x0, y - s * 0.8), (x0 + s, y - s * 0.2), (x0 + s * 0.4, y + s * 0.6)], fill=(130, 70, 56))

# ---------------------------------------------------------------- scènes
def s_hook(img, d, tg, k):
    img.paste(RUIN_D); d = ImageDraw.Draw(img); _dust(d, tg, 0.8)
    ke = kM(tg, "effondrer")
    shadow(d, W / 2, FEET, 250); P(img, W / 2, FEET - (90 / ZF if ke > 0.6 else 0), 250, "kneel" if ke > 0.6 else "sad"); d = ImageDraw.Draw(img)
    if 0 < ke < 1.6: debris(d, ke)
    topsh(img); d = ImageDraw.Draw(img)
    series_banner(d, tg)
    hit = 0.0
    sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
    text(d, (W / 2, 400), "TU AS TOUT", fit("TU AS TOUT", int(140 * sc), 900), WHITE, BOLD, stroke=8, scol=BG)
    kp = kM(tg, "perdu")
    text(d, (W / 2, 560), "PERDU ?", pop(max(kp, 0.01), fit("PERDU ?", 150, 900), 0.25, 0.2), ORANGE, BOLD, stroke=10, scol=BG)
    kt = kM(tg, "terre")
    if kt > 0 and kM(tg, "a38") <= 0: hit = stamp(img, "PAR TERRE", (W / 2, 760), 130, -6, kt, RED2)
    ka = kM(tg, "a38")
    if ka > 0: badge(d, W / 2, 760, "38 ANS", ka, GOLD, 120)
    if ke > 0: hit = max(hit, stamp(img, "SON USINE S'EFFONDRE", (W / 2, 960), 80, -4, ke, RED2))
    return dict(hit=hit, shake=hit * 0.9 + (0.6 if 0 < ke < 1.2 else 0))

def s_intro(img, d, tg, k):
    img.paste(VIL); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 240); P(img, W / 2, FEET, 240, "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 300, "L'HISTOIRE VRAIE", 100, WHITE, k)
    TX(d, 430, "D'UN MÉCANICIEN", 110, ORANGE, k - 0.5)
    TX(d, 560, "QUI N'A JAMAIS LÂCHÉ", 76, AMBER, k - 0.9)
    return dict(hit=0.0)

def s_jeune(img, d, tg, k):
    kq = kM(tg, "quelques")
    if kq <= 0:
        img.paste(VIL); d = ImageDraw.Draw(img)
        q = proj(-150, 1.6); anvil(img, d, q[0] + 40, q[1] + 60, 0.9, tg, k); d = ImageDraw.Draw(img)
        k15 = kM(tg, "a15")
        shadow(d, W / 2 + 200, FEET, 220)
        P(img, W / 2 + 200, FEET, 220, run_pose(tg * 6) if k15 > 0.3 else "stand", facing=1); d = ImageDraw.Draw(img)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        TX(d, 270, "FILS D'UN FORGERON", 92, WHITE, kM(tg, "forgeron"))
        if k15 <= 0: TX(d, 390, "UN VILLAGE DU JAPON", 76, ICE, kM(tg, "japon"))
        if k15 > 0:
            badge(d, 200, 420, "15 ANS", k15, GOLD, 110)
            TX(d, 400, "SEUL À TOKYO", 100, ORANGE, kM(tg, "tokyo"), x=W / 2 + 120, maxw=720)
            TX(d, 520, "APPRENTI", 110, WHITE, kM(tg, "apprenti"), x=W / 2 + 120, maxw=720)
        return dict(hit=0.0)
    img.paste(GAR_N); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 245); P(img, W / 2, FEET, 245, "up" if kM(tg, "atelier1") > 0 else "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 270, "QUELQUES ANNÉES PLUS TARD…", 72, WHITE, kq)
    hit = stamp(img, "SON PROPRE ATELIER", (W / 2, 450), 96, -4, kM(tg, "atelier1"), GOLD)
    return dict(hit=hit)

def s_pistons(img, d, tg, k):
    img.paste(GAR_N); d = ImageDraw.Draw(img)
    shadow(d, W / 2 + 330, FEET, 230); P(img, W / 2 + 330, FEET, 230, "sad" if kM(tg, "trois") > 0.5 else "point", facing=-1); d = ImageDraw.Draw(img)
    dim(img, 0.25); topsh(img, 0.85); d = ImageDraw.Draw(img)
    hit = 0.0
    kc = kM(tg, "cinquante"); kt = kM(tg, "trois")
    if kc <= 0:
        TX(d, 270, "DES PIÈCES DE MOTEUR", 84, WHITE, kM(tg, "pieces"))
        ks = kM(tg, "segments")
        if ks > 0:
            for i in range(3): ring(d, W / 2 + (i - 1) * 230, 620, 90 * eout(min(1, (ks - i * 0.15) / 0.3)) if ks - i * 0.15 > 0 else 1, (210, 216, 230))
            TX(d, 400, "SEGMENTS DE PISTON", 80, ORANGE, ks)
        TX(d, 820, "POUR UN GRAND CONSTRUCTEUR", 64, ICE, kM(tg, "constructeur"))
        return dict(hit=0.0)
    TX(d, 270, "IL EN PRÉSENTE 50", 96, WHITE, kc)
    d = ring_grid(img, d, kc, kt)
    if kt > 0.6:
        hit = stamp(img, "3 SEULEMENT", (W / 2, 1120), 130, -6, kt - 0.6, RED2)
        TX(d, 400, "47 REFUSÉES", 96, RED2, kt - 0.3)
    return dict(hit=hit, shake=hit * 0.5)

def s_ecole(img, d, tg, k):
    img.paste(EXAM); dim(img, 0.35, (10, 14, 40)); d = ImageDraw.Draw(img)
    kl = kM(tg, "livrees")
    shadow(d, W / 2, FEET, 245, (60, 40, 30)); P(img, W / 2, FEET, 245, "up" if kl > 0 else "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.8); d = ImageDraw.Draw(img)
    hit = 0.0
    TX(d, 270, "RETOUR À L'ÉCOLE", 100, WHITE, kM(tg, "ecole"))
    kd = kM(tg, "deux")
    if kd > 0 and kl <= 0: counter(d, 430, 0, 2, kd, 0.6, 150, GOLD, "{} ANS")
    km = kM(tg, "metal")
    if km > 0 and kl <= 0:
        TX(d, 590, "COMPRENDRE LE MÉTAL", 80, ICE, km)
        ring(d, W / 2, 760, 120 * eout(min(1, km / 0.4)), GOLD, 20)
    if kl > 0:
        hit = stamp(img, "LIVRÉES !", (W / 2, 520), 160, -6, kl, GREEN2)
    return dict(hit=hit, flash=0.3 * max(0, 1 - kl / 0.25) if 0 < kl < 0.25 else 0)

def s_seisme(img, d, tg, k):
    kt = kM(tg, "tremblement"); ke = kM(tg, "effondre"); kv = kM(tg, "vend"); ka = kM(tg, "aurait"); km = kM(tg, "moi")
    hit = 0.0; shake = 0.0
    if ke <= 0:
        img.paste(GAR_N); d = ImageDraw.Draw(img)
        if kt > 0: cracks(d, kt); shake = 1.0 + 0.6 * math.sin(tg * 40)
        shadow(d, W / 2, FEET, 245); P(img, W / 2, FEET, 245, "wide" if kt > 0 else "stand"); d = ImageDraw.Draw(img)
        if kt > 0: debris(d, kt * 0.8)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        TX(d, 270, "JANVIER 1945", 120, WHITE, kM(tg, "janvier"))
        if kt > 0: hit = stamp(img, "TREMBLEMENT DE TERRE", (W / 2, 470), 84, -5, kt, RED2)
        return dict(hit=hit, shake=shake)
    img.paste(RUIN_D); d = ImageDraw.Draw(img); _dust(d, tg, 1.0)
    if ka <= 0: debris(d, ke * 0.7)
    shadow(d, W / 2, FEET, 250)
    P(img, W / 2, FEET - (90 / ZF if ka > 0 else 0), 250, "kneel" if ka > 0 else "sad"); d = ImageDraw.Draw(img)
    if ka > 0: dim(img, 0.25)
    topsh(img); d = ImageDraw.Draw(img)
    if ka <= 0:
        hit = stamp(img, "EFFONDRÉE", (W / 2, 330), 150, -6, ke, RED2)
        if kv > 0: TX(d, 560, "IL VEND CE QUI RESTE", 84, WHITE, kv)
        return dict(hit=hit, shake=max(0, 1.2 - ke) if ke < 1.2 else 0)
    TX(d, 280, "IL AURAIT PU SE DIRE…", 80, WHITE, ka)
    if km > 0: hit = stamp(img, "« C'EST FINI »", (W / 2, 520), 130, -6, km, RED2)
    return dict(hit=hit)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); kr = kM(tg, "reconstruire")
    c = (W / 2, 820)
    r = eout(max(0, kr) / 1.0) * 2300 if kr > 0 else 0
    img.paste(reveal(RUIND_ARR, RUING_ARR, c, r)); d = ImageDraw.Draw(img)
    if kr < 0.6: _dust(d, tg, max(0, 1 - max(0, kr) / 0.6))
    rays(img, min(1, max(0, kr) / 0.5)); d = ImageDraw.Draw(img)
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.14, 1.25); d = ImageDraw.Draw(img)
    burst(d, c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    shadow(d, W / 2, FEET, 270)
    P(img, W / 2, FEET, 270, POSES["sad"] if kb_ < 0 else (POSES["up"] if kr > 0 else POSES["shout"])); d = ImageDraw.Draw(img)
    topsh(img, 0.7); d = ImageDraw.Draw(img)
    hit = max(0, 1 - kk / 0.3) if kk > 0 else 0
    e = eout(kk / 0.22) if kk > 0 else 0
    x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr) / 0.22))
    f1 = fit("IL VA TOUT", 140, 960); f2 = pop(kr, fit("RECONSTRUIRE !", 130, 980), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0)
        if kb_ > 0: text(d, (x1 + o, 400), "IL VA TOUT", f1, cc, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
        if kr > 0: text(d, (x2 - o, 560), "RECONSTRUIRE !", f2, cc if cc != WHITE else GOLD, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_velo(img, d, tg, k):
    img.paste(RUIN_G); d = ImageDraw.Draw(img)
    kv = kM(tg, "velos")
    shadow(d, W / 2 + 250, FEET, 235, (110, 80, 60)); P(img, W / 2 + 250, FEET, 235, "up" if kv > 0.5 else "point", facing=-1); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 260, "SUR LES RUINES", 110, WHITE, kM(tg, "ruines"))
    TX(d, 380, "UN PETIT ATELIER", 90, GOLD, kM(tg, "atelier2"))
    km = kM(tg, "moteurs")
    if km > 0:
        bicycle(d, W / 2 - 120 + 60 * math.sin(tg * 1.5), 900, 1.15, tg, motor=True)
        TX(d, 520, "+ UN PETIT MOTEUR", 80, ORANGE, km)
    return dict(hit=0.0)

def s_entreprise(img, d, tg, k):
    img.paste(GAR_G); d = ImageDraw.Draw(img)
    ke = kM(tg, "entreprise")
    for i in range(3):   # rangée de motos neuves (génériques)
        if ke - i * 0.2 > 0: motorbike(d, 230 + i * 310, 1150 - i * 20, 0.75, ((230, 60, 50), (240, 240, 240), (230, 60, 50))[i])
    shadow(d, W / 2, FEET + 120, 220); P(img, W / 2, FEET + 120, 220, "up" if ke > 0 else "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    hit = 0.0
    TX(d, 260, "1948", 150, WHITE, kM(tg, "a1948"))
    badge(d, W / 2 + 330, 290, "42 ANS", kM(tg, "a42"), GOLD, 100)
    if ke > 0: hit = stamp(img, "SA PROPRE ENTREPRISE", (W / 2, 460), 84, -4, ke, GOLD)
    return dict(hit=hit)

def s_course(img, d, tg, k):
    k61 = kM(tg, "a1961")
    img.paste(COAST if k61 <= 0 else COAST_G); d = ImageDraw.Draw(img)
    hit = 0.0
    kt = kM(tg, "treize")
    # motos qui passent sur la route côtière
    for i in range(4 if k61 <= 0 else 3):
        z = 1.3 + ((tg * 0.9 + i * 0.9) % 4.0)
        q = proj(W / 2 + (-120 if i % 2 else 120), z)
        motorbike(d, q[0], q[1] - 70 / z, 1.2 / z, ((90, 90, 100), (60, 120, 200), (230, 200, 60), (90, 160, 90))[i])
    if k61 > 0:   # notre moto devant, rouge
        motorbike(d, W / 2, FEET - 40, 1.3 + 0.05 * math.sin(tg * 9), (230, 60, 50))
        chequered(d, 120, 1250, 1.2, tg)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    if k61 <= 0:
        TX(d, 260, "IL ANNONCE :", 90, WHITE, kM(tg, "annonce"))
        TX(d, 380, "ON VA GAGNER", 120, ORANGE, kM(tg, "annonce") + 0.4)
        TX(d, 500, "L'UNE DES PLUS CÉLÈBRES COURSES", 60, ICE, kM(tg, "celebres"))
        if kt > 0 and kM(tg, "continue") <= 0: hit = stamp(img, "13e", (W / 2, 720), 200, -6, kt, RED2)
        if kM(tg, "continue") > 0: TX(d, 720, "IL CONTINUE", 130, GOLD, kM(tg, "continue"))
        return dict(hit=hit)
    TX(d, 260, "1961", 150, WHITE, k61)
    kg = kM(tg, "gagnent")
    if kg > 0:
        hit = stamp(img, "VICTOIRE !", (W / 2, 470), 170, -6, kg, GOLD); confetti(d, kg * 0.6, 0.8)
    return dict(hit=hit, flash=0.4 * max(0, 1 - kg / 0.25) if 0 < kg < 0.25 else 0)

def s_succes(img, d, tg, k):
    img.paste(RUIN_G); d = ImageDraw.Draw(img); rays(img, 0.5); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 250, (110, 80, 60)); P(img, W / 2, FEET, 250, "up"); d = ImageDraw.Draw(img)
    topsh(img, 0.8); d = ImageDraw.Draw(img)
    TX(d, 270, "SON NOM", 120, WHITE, kM(tg, "nom"))
    globe(d, W / 2, 720, 210, kM(tg, "nom"), ICE)
    km = kM(tg, "monde"); hit = 0.0
    if km > 0: hit = stamp(img, "DANS LE MONDE ENTIER", (W / 2, 450), 84, -4, km, GOLD)
    return dict(hit=hit)

def s_regard(img, d, tg, k):
    kr = kM(tg, "reconstruit"); hit = 0.0
    img.paste(RUIN_D if kr <= 0 else RUIN_G); d = ImageDraw.Draw(img)
    if kr > 0: rays(img, 0.4 + 0.5 * min(1, kr / 0.5)); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 255, (120, 90, 70)); P(img, W / 2, FEET, 255, "up" if kr > 0 else "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 250, "IL AVAIT TOUT PERDU…", 92, WHITE, kM(tg, "homme"))
    if kr > 0: hit = stamp(img, "IL A TOUT RECONSTRUIT", (W / 2, 460), 90, -4, kr, GOLD)
    return dict(hit=hit, flash=0.4 * max(0, 1 - kr / 0.25) if kr > 0 else 0)

def duo(img, tg, kc, ka):
    """deux panneaux de choix : CACHE (froid) / ASSUME (doré), celui qu'on prononce s'allume"""
    for x, s_, kk, col in ((318, "CACHE", kc, ICE), (762, "ASSUME", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 200 * p, 88 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(96 * p), 335 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "cache1"); ka = kM(tg, "assume1"); ke = kM(tg, "ecris"); hit = 0.0
    img.paste(CAST); J = _H(img, "choix", k, tg)
    if kc > 0: voice(img, J["head"][0], J["head"][1], tg, 1.0 if ka <= 0 else 0.0)
    topsh(img, 0.9); duo(img, tg, kc, ka); d = ImageDraw.Draw(img)
    text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    kq = kM(tg, "accentq")
    if kq > 0: TX(d, 410, "TON ACCENT, TU LE…", 88, WHITE, kq)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_question(img, d, tg, k):
    img.paste(BOUL); dim(img, 0.6); d = ImageDraw.Draw(img)
    MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0); gx, gy = proj(C + 330, 1.5); PIC(img, gx, gy, HREF / 1.5, 180, "fist", 0, tg)
    return dict(hit=0.0)

def s_you(img, d, tg, k):
    kc = kM(tg, "chute"); kv = kM(tg, "vie"); hit = 0.0
    img.paste(RUIN_D); d = ImageDraw.Draw(img); _dust(d, tg, 0.6)
    shadow(d, W / 2, FEET, 262)
    P(img, W / 2, FEET, 262, blend_pose(POSES["stand"], POSES["point"], eout(max(0, k) / 0.4)))
    dim(img, 0.25); topsh(img); d = ImageDraw.Draw(img)
    text(d, (W / 2, 300), "ET TOI ?", int(150 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    TX(d, 470, "UNE CHUTE", 120, WHITE, kc)
    if kv > 0: hit = stamp(img, "VA DÉCIDER DE TA VIE ?", (W / 2, 630), 90, -4, kv, GOLD)
    return dict(hit=hit)

def s_abonne(img, d, tg, k):
    img.paste(STAD_AMAT); d = ImageDraw.Draw(img)
    dim(img, 0.6); d = ImageDraw.Draw(img)
    hit = 0.0
    P(img, 200, FEET + 20, 215, "point", fixed=True); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8)
    bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 420 - bh / 2, W / 2 + bw / 2, 420 + bh / 2), int(40 * sc), fill=RED)
    text(d, (W / 2 - bw / 2 + 90 * sc, 420), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 420), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 660, "DEMAIN · ÉPISODE 21", 74, GOLD, kd)
        kc = kM(tg, "confiseur")
        if kc > 0:
            text(d, (W / 2, 770), typew("LE CONFISEUR QUI A", kc, 30), fit("LE CONFISEUR QUI A", 68, 960), WHITE, BOLD, stroke=6, scol=BG)
            text(d, (W / 2, 860), typew("FAIT FAILLITE…", kc - 0.6, 30), fit("FAIT FAILLITE…", 68, 960), WHITE, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

SCENES = {"hook": s_hook, "intro": s_intro, "jeune": s_jeune, "pistons": s_pistons, "ecole": s_ecole, "seisme": s_seisme, "cri": s_cri,
          "velo": s_velo, "entreprise": s_entreprise, "course": s_course, "succes": s_succes, "regard": s_regard, "you": s_you,
          "abonne": s_abonne, "question": s_question, "logo": s_logo}

def PATH(typ, k, tg):
    st = SC[typ]
    if typ == "hook":    return _seg(k, [(0, 1.0, 0, 0), (6.5, 1.2, 0, 0)]) + (False,)
    if typ == "intro":   return _seg(k, [(0, 2.6, -200, 0), (1.9, 1.05, 0, 0)]) + (k < 1.9,)
    if typ == "jeune":
        q = MK_("quelques") - st
        if k < q: return _seg(k, [(0, 1.6, 200, 0), (q, 3.2, -260, 0)]) + (False,)
        return _seg(k, [(q, 2.6, 0, 0), (q + 1.5, 1.05, 0, 0)]) + (False,)
    if typ == "pistons": return _seg(k, [(0, 1.3, 0, 0), (3.0, 1.1, 0, 0)]) + (False,)
    if typ == "ecole":   return _seg(k, [(0, 2.4, -200, 0), (2.5, 1.05, 0, 0)]) + (False,)
    if typ == "seisme":  return _seg(k, [(0, 1.3, 0, 0), (6.0, 1.0, 0, 0)]) + (False,)
    if typ == "cri":
        r = MK_("reconstruire") - st
        return _seg(k, [(0, 1.6, 0, 0), (max(0.2, r), 1.6, 0, 0), (max(0.2, r) + 1.0, 0.95, 0, 0)]) + (False,)
    if typ == "velo":    return _seg(k, [(0, 2.4, 300, 0), (2.0, 1.1, 0, 0)]) + (False,)
    if typ == "entreprise": return _seg(k, [(0, 2.0, 0, 0), (2.4, 1.2, 0, 0)]) + (False,)
    if typ == "succes":  return _seg(k, [(0, 1.3, 0, 0), (2.0, 1.0, 0, 0)]) + (False,)
    if typ == "regard":  return _seg(k, [(0, 1.0, 0, 0), (2.2, 2.0, 0, 0)]) + (k < 2.2,)
    if typ == "you":     return _seg(k, [(0, 1.35, -150, 0), (2.0, 0.9, 60, 0)]) + (False,)
    return (1.0, 0.0, 0.0, 0.0, False)

def CAMF(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1))
    dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "hook":    return (lerp(1.25, 1.08, u), lerp(40, -30, u) + hh[0], lerp(50, 0, u) + hh[1], lerp(0.06, -0.03, u), -0.03, lerp(-1.5, 0, u))
    if typ == "intro":   return (lerp(1.08, 1.18, u), lerp(-60, 60, u), hh[1], lerp(0.08, -0.05, u), 0.05, 0.0)
    if typ == "jeune":   return (lerp(1.18, 1.06, u), lerp(70, -50, u) + hh[0], hh[1], lerp(-0.07, 0.07, u), -0.05, 0.0)
    if typ == "pistons": return (lerp(1.04, 1.1, u), hh[0], hh[1], lerp(0.04, -0.04, u), 0.03, 0.0)
    if typ == "ecole":   return (lerp(1.06, 1.18, u), hh[0], lerp(30, -30, u), lerp(0.06, -0.06, u), 0.05, 0.0)
    if typ == "seisme":  return (lerp(1.06, 1.2, u), hh[0] * 2, lerp(0, -40, u), lerp(-0.05, 0.05, u), 0.06, 1.5 * math.sin(tg * 2.5))
    if typ == "cri":
        kb = max(0.0, tg - M("reconstruire", 99))
        orb = math.sin(min(1, kb / 1.5) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    if typ == "velo":    return (lerp(1.2, 1.06, u), hh[0] * 1.5, lerp(-30, 30, u), lerp(-0.07, 0.05, u), -0.04, 0.0)
    if typ == "entreprise": return (lerp(1.08, 1.2, u), lerp(-80, 60, u) + hh[0], hh[1], lerp(-0.07, 0.07, u), 0.03, 0.0)
    if typ == "course":  return (1.1 + 0.02 * math.sin(tg * 7), hh[0] * 2, hh[1] * 2 + 6 * math.sin(tg * 7), lerp(0.07, -0.07, u), 0.04, 1.0 * math.sin(tg * 3.5))
    if typ == "succes":  return (lerp(1.06, 1.18, u), hh[0] * 2, hh[1], lerp(0.09, -0.09, u), 0.05, 1.0 * math.sin(tg * 3))
    if typ == "regard":  return (lerp(1.18, 1.06, u), hh[0], lerp(-40, 30, u), lerp(0.08, -0.06, u), 0.05, 0.0)
    if typ == "you":     return (lerp(1.06, 1.16, u), lerp(-60, 30, u) + hh[0], hh[1], lerp(0.06, -0.04, u), 0.0, 0.0)
    return None


# =============================================================== ép. 20 v2 (27/11/2026) — Steve Jobs « Viré de ta propre entreprise ? »
# (décision utilisateur du 27/11 : uniquement des personnes TRÈS connues). Décors NOUVEAUX : SALLE DU CONSEIL (longue table en perspective,
# fauteuils, silhouettes du conseil, baie vitrée sur la ville) nuit / dorée, RUE DE VILLE la nuit (lampadaires, trottoir, vitrines) nuit / pluie / aube dorée,
# STUDIO D'ANIMATION (écrans qui s'allument), GRANDE SCÈNE (projecteur, écran géant, public, flashs). Réutilisés : garage (ép. 20 v1), appartement (ép. 19),
# couloir (ép. 19). Aucun logo, aucune marque, aucun titre d'œuvre à l'écran.
def make_board(mode="night"):
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HOR), fill=(30, 34, 52) if not gold else (120, 90, 80))
    # baie vitrée sur la ville
    d.rectangle((80, 180, W - 80, HOR - 60), fill=(12, 18, 44) if not gold else (255, 190, 120))
    rng = np.random.default_rng(7); x = 80
    while x < W - 80:
        w_ = rng.uniform(50, 120); h_ = rng.uniform(160, 520)
        d.rectangle((x, HOR - 60 - h_, min(W - 80, x + w_), HOR - 60), fill=(22, 28, 60) if not gold else (170, 110, 90))
        for yy in np.arange(HOR - 60 - h_ + 14, HOR - 70, 26):
            for xx in np.arange(x + 8, min(W - 90, x + w_ - 8), 18):
                if rng.random() < 0.45: d.rectangle((xx, yy, xx + 8, yy + 12), fill=(255, 214, 130))
        x += w_ + 4
    for xx in np.arange(80, W - 60, 230): d.line((xx, 180, xx, HOR - 60), fill=(60, 64, 80), width=10)
    _ground(d, (70, 52, 46) if not gold else (180, 130, 90), (34, 26, 24) if not gold else (110, 76, 56), 0.03)
    # longue table en perspective
    d.polygon([proj(W / 2 - 230, 1.6), proj(W / 2 + 230, 1.6), proj(W / 2 + 230, 9), proj(W / 2 - 230, 9)], fill=(90, 60, 44) if not gold else (170, 120, 80))
    for z in np.arange(2.0, 9, 1.2):   # fauteuils + silhouettes du conseil
        for side in (-1, 1):
            q = proj(W / 2 + side * 330, z); s = 1 / z
            d.rounded_rectangle((q[0] - 70 * s, q[1] - 300 * s, q[0] + 70 * s, q[1] - 60 * s), int(20 * s), fill=(24, 24, 30))
            d.ellipse((q[0] - 36 * s, q[1] - 380 * s, q[0] + 36 * s, q[1] - 308 * s), fill=(40, 42, 54))
            d.rounded_rectangle((q[0] - 60 * s, q[1] - 310 * s, q[0] + 60 * s, q[1] - 150 * s), int(30 * s), fill=(40, 42, 54))
    _glow(img, (W / 2 - 400, 0, W / 2 + 400, HOR + 200), (255, 230, 180) if gold else (160, 180, 255), 70, 80)
    return img

def make_street(mode="night"):
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    if gold: _grad(d, 0, HOR, (110, 80, 140), (255, 190, 120), 1.1); _glow(img, (W / 2 - 300, HOR - 380, W / 2 + 300, HOR + 60), (255, 214, 150), 220, 70); d = ImageDraw.Draw(img)
    else: _grad(d, 0, HOR, (8, 12, 30), (30, 40, 70), 1.0); _stars(d, 50, 500, 12)
    for side in (-1, 1):   # immeubles en perspective
        for z in np.arange(1.0, 12, 1.1):
            q0 = proj(W / 2 + side * 520, z); q1 = proj(W / 2 + side * 520, z + 1.0); hh = 1100
            c = (40, 44, 66) if not gold else (170, 120, 100)
            d.polygon([(q0[0], q0[1]), (q1[0], q1[1]), (q1[0], q1[1] - hh / (z + 1)), (q0[0], q0[1] - hh / z)], fill=mix(c, (0, 0, 0), 0.1 * (side > 0)))
            for f in (0.3, 0.55, 0.8):
                y0 = q0[1] - hh / z * f; y1 = q1[1] - hh / (z + 1) * f
                d.line((q0[0], y0, q1[0], y1), fill=(255, 210, 130) if (int(z * 7) % 3 == 0 or gold) else (24, 28, 44), width=max(2, int(18 / z)))
    _ground(d, (50, 52, 64) if not gold else (170, 140, 110), (24, 24, 30) if not gold else (100, 80, 64), 0.0)
    d.polygon([proj(W / 2 - 300, 0.5), proj(W / 2 + 300, 0.5), proj(W / 2 + 300, 12), proj(W / 2 - 300, 12)], fill=(36, 36, 44) if not gold else (130, 110, 96))
    for z in (1.4, 2.6, 4.2, 6.5, 9.5):   # lampadaires
        for side in (-1, 1):
            q = proj(W / 2 + side * 400, z); hh = 700 / z
            d.line((q[0], q[1], q[0], q[1] - hh), fill=(20, 20, 26), width=max(2, int(14 / z)))
            if not gold: _glow(img, (q[0] - 120 / z, q[1] - hh - 80 / z, q[0] + 120 / z, q[1] - hh + 260 / z), (255, 200, 120), 150, 12); d = ImageDraw.Draw(img)
            d.ellipse((q[0] - 18 / z, q[1] - hh - 12 / z, q[0] + 18 / z, q[1] - hh + 12 / z), fill=(255, 230, 170))
    return img

def make_studio():
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HOR), fill=(18, 20, 34))
    _ground(d, (40, 40, 52), (20, 20, 28), 0.03)
    for z in (1.8, 2.8, 4.2):   # rangées de bureaux avec écrans éteints (allumés par screens())
        for xw in (-300, W / 2 - 260, W / 2 + 260, W + 300):
            a = proj(xw - 160, z); b = proj(xw + 160, z)
            d.rectangle((a[0], a[1] - 220 / z, b[0], a[1] - 200 / z), fill=(90, 70, 56))
    return img

def screens(img, d, k):
    """écrans des bureaux qui s'allument un par un, couleurs vives d'images de synthèse"""
    i = 0
    for z in (1.8, 2.8, 4.2):
        for xw in (-300, W / 2 - 260, W / 2 + 260, W + 300):
            a = proj(xw - 110, z); b = proj(xw + 110, z); hh = 160 / z
            on = k * 3 - i * 0.15 > 0; i += 1
            col = ((80, 200, 255), (255, 170, 70), (120, 230, 120), (240, 100, 160))[i % 4] if on else (30, 32, 40)
            d.rectangle((a[0], a[1] - 220 / z - hh, b[0], a[1] - 220 / z), fill=col, outline=(10, 10, 14), width=max(2, int(8 / z)))
            if on:
                cx = (a[0] + b[0]) / 2; cy = a[1] - 220 / z - hh / 2
                d.ellipse((cx - hh * 0.25, cy - hh * 0.25, cx + hh * 0.25, cy + hh * 0.25), fill=(255, 255, 255))
                _glow(img, (a[0] - 40 / z, a[1] - 220 / z - hh * 1.4, b[0] + 40 / z, a[1] - 220 / z + 40 / z), col, 60, 18); d = ImageDraw.Draw(img)
    return d

def make_stage(mode="night"):
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, H), fill=(6, 8, 16))
    # écran géant
    d.rectangle((90, 140, W - 90, 760), fill=(14, 18, 32) if not gold else (60, 40, 30), outline=(50, 54, 70), width=6)
    # scène
    d.polygon([(0, HOR + 120), (W, HOR + 120), (W, HOR + 200), (0, HOR + 200)], fill=(30, 30, 40) if not gold else (120, 90, 60))
    d.rectangle((0, HOR + 200, W, H), fill=(10, 10, 16))
    rng = np.random.default_rng(3)
    for i in range(420):   # public
        x = rng.uniform(0, W); y = rng.uniform(HOR + 420, H); r = 10 + (y - HOR) / 60
        d.ellipse((x - r, y - r, x + r, y + r), fill=(26, 28, 40) if not gold else (70, 50, 40))
    _glow(img, (W / 2 - 360, HOR - 500, W / 2 + 360, HOR + 260), (255, 240, 210), 110 if not gold else 170, 60)
    return img

def phone_big(img, d, cx, cy, s, k, glow=1.0):
    """téléphone à écran tactile GÉNÉRIQUE (aucun logo, aucune icône de marque)"""
    if k <= 0: return d
    a = eout(min(1, k / 0.5)); s *= (0.6 + 0.4 * a)
    _glow(img, (cx - 300 * s, cy - 480 * s, cx + 300 * s, cy + 480 * s), (180, 220, 255), int(120 * glow * a), 40); d = ImageDraw.Draw(img)
    d.rounded_rectangle((cx - 180 * s, cy - 360 * s, cx + 180 * s, cy + 360 * s), int(46 * s), fill=(14, 14, 18), outline=(200, 205, 215), width=int(8 * s))
    d.rounded_rectangle((cx - 158 * s, cy - 320 * s, cx + 158 * s, cy + 300 * s), int(20 * s), fill=(40, 90, 180))
    for r_ in range(5):
        for c_ in range(3):
            u = k * 4 - (r_ * 3 + c_) * 0.12
            if u <= 0: continue
            x = cx - 100 * s + c_ * 100 * s; y = cy - 240 * s + r_ * 105 * s; q = 34 * s * min(1, u)
            col = ((255, 160, 60), (90, 220, 140), (240, 90, 120), (120, 200, 255), (255, 220, 90))[(r_ + c_) % 5]
            d.rounded_rectangle((x - q, y - q, x + q, y + q), int(q * 0.35), fill=col)
    return d

def bottles(d, cx, cy, n, k):
    for i in range(n):
        u = k * 3 - i * 0.2
        if u <= 0: continue
        x = cx + (i - n / 2) * 90; y = cy - 40 * (1 - eout(min(1, u)))
        d.rounded_rectangle((x - 22, y - 110, x + 22, y), 14, fill=(120, 190, 160), outline=(200, 240, 220), width=3)
        d.rectangle((x - 9, y - 150, x + 9, y - 105), fill=(120, 190, 160), outline=(200, 240, 220), width=3)

def flashes(d, tg, amt=1.0, seed=5):
    r = np.random.default_rng(int(tg * 12) + seed)
    for i in range(int(6 * amt)):
        x, y = r.uniform(60, W - 60), r.uniform(HOR + 300, H - 300)
        d.ellipse((x - 30, y - 30, x + 30, y + 30), fill=(255, 255, 255))
        d.line((x - 70, y, x + 70, y), fill=(255, 255, 255), width=4); d.line((x, y - 70, x, y + 70), fill=(255, 255, 255), width=4)

def boxes(d, cx, cy, k):
    """premiers ordinateurs faits main sur l'établi : boîtiers en bois + écran/clavier génériques"""
    for i in range(3):
        u = k * 3 - i * 0.3
        if u <= 0: continue
        x = cx + (i - 1) * 230; y = cy
        d.rectangle((x - 90, y - 70, x + 90, y), fill=(170, 120, 70), outline=(90, 60, 40), width=4)
        d.rectangle((x - 70, y - 60, x + 70, y - 10), fill=(40, 44, 52))
        for j in range(8): d.rectangle((x - 64 + j * 16, y - 50, x - 54 + j * 16, y - 40), fill=(220, 220, 220))
        if i == 1:
            d.rectangle((x - 80, y - 210, x + 80, y - 80), fill=(30, 34, 40), outline=(160, 160, 170), width=5)
            d.rectangle((x - 66, y - 196, x + 66, y - 94), fill=(30, 120, 60))
            for j in range(4): d.line((x - 56, y - 180 + j * 22, x - 56 + (60 + 30 * ((j + int(k * 6)) % 3)), y - 180 + j * 22), fill=(140, 255, 160), width=5)

BOARD_N = make_board("night"); BOARD_G = make_board("gold"); STREET_N = make_street("night"); STREET_G = make_street("gold")
STUDIO = make_studio(); STAGE_N = make_stage("night"); STAGE_G = make_stage("gold")
STN_ARR = np.asarray(STREET_N.convert("RGB")).astype(np.float32); STG_ARR = np.asarray(STREET_G.convert("RGB")).astype(np.float32)
STAD_AMAT = STAGE_N

def s_hook(img, d, tg, k):
    img.paste(BOARD_N); d = ImageDraw.Draw(img)
    kp = kM(tg, "porte1")
    # le héros recule vers le fond : il est « sorti » de la salle
    shadow(d, W / 2, FEET, 250); P(img, W / 2, FEET, 250, "sad" if kp > 0 else "stand"); d = ImageDraw.Draw(img)
    topsh(img); d = ImageDraw.Draw(img)
    series_banner(d, tg)
    hit = 0.0
    sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
    text(d, (W / 2, 390), "VIRÉ DE TA PROPRE", fit("VIRÉ DE TA PROPRE", int(120 * sc), 940), WHITE, BOLD, stroke=8, scol=BG)
    ke = kM(tg, "entreprise1")
    text(d, (W / 2, 530), "ENTREPRISE ?", pop(max(ke, 0.01), fit("ENTREPRISE ?", 130, 940), 0.25, 0.2), ORANGE, BOLD, stroke=10, scol=BG)
    ka = kM(tg, "a30")
    if ka > 0: badge(d, W / 2, 720, "30 ANS", ka, GOLD, 120)
    if kp > 0: hit = stamp(img, "MIS À LA PORTE", (W / 2, 920), 110, -5, kp, RED2)
    kc = kM(tg, "creee")
    if kc > 0: TX(d, 1060, "DE SA PROPRE ENTREPRISE", 70, WHITE, kc)
    return dict(hit=hit, shake=hit * 0.8)

def s_intro(img, d, tg, k):
    img.paste(STREET_N); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 240); P(img, W / 2, FEET, 240, "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 300, "L'HISTOIRE VRAIE", 100, WHITE, k)
    TX(d, 430, "D'UN GÉNIE", 120, ORANGE, k - 0.4)
    TX(d, 560, "QU'ON A MIS DEHORS", 84, AMBER, k - 0.8)
    return dict(hit=0.0)

def s_jeunesse(img, d, tg, k):
    kd = kM(tg, "dimanche"); kt = kM(tg, "terre"); hit = 0.0
    if kd > 0:   # il marche à travers la ville la nuit
        img.paste(STREET_N); d = ImageDraw.Draw(img)
        shadow(d, W / 2, FEET, 235); P(img, W / 2, FEET, 235, run_pose(tg * 4)); d = ImageDraw.Draw(img)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        TX(d, 270, "LE DIMANCHE", 90, WHITE, kd)
        km = kM(tg, "km")
        if km > 0: counter(d, 420, 0, 11, km, 1.0, 150, GOLD, "{} KM À PIED")
        kr = kM(tg, "repas")
        if kr > 0: TX(d, 590, "POUR UN BON REPAS", 80, ICE, kr)
        return dict(hit=0.0)
    if kt <= 0:
        img.paste(EXAM); dim(img, 0.3, (10, 14, 40)); d = ImageDraw.Draw(img)
        ku = kM(tg, "universite")
        shadow(d, W / 2, FEET, 240, (60, 40, 30)); P(img, W / 2, FEET, 240, run_pose(tg * 5) if ku > 0.4 else "stand"); d = ImageDraw.Draw(img)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        TX(d, 270, "ADOPTÉ À LA NAISSANCE", 84, WHITE, kM(tg, "adopte"))
        if ku > 0:
            TX(d, 400, "IL QUITTE L'UNIVERSITÉ", 80, ORANGE, ku)
            badge(d, W / 2, 600, "6 MOIS", kM(tg, "six"), GOLD, 110)
        return dict(hit=0.0)
    img.paste(FLAT); d = ImageDraw.Draw(img)
    kb = kM(tg, "bouteilles")
    shadow(d, W / 2, FEET, 245, (50, 30, 20))
    if kb <= 0: P(img, W / 2, FEET - 120 / ZF, 245, "lie"); d = ImageDraw.Draw(img)
    else: P(img, W / 2 + 200, FEET, 245, "stand", facing=-1); d = ImageDraw.Draw(img)
    topsh(img, 0.8); d = ImageDraw.Draw(img)
    TX(d, 270, "IL DORT PAR TERRE", 96, WHITE, kt)
    TX(d, 380, "CHEZ DES AMIS", 80, ICE, kt + 0.3)
    if kb > 0:
        bottles(d, W / 2 - 80, 900, 6, kb)
        TX(d, 520, "BOUTEILLES VIDES", 90, ORANGE, kb)
        kmg = kM(tg, "manger")
        if kmg > 0: hit = stamp(img, "POUR MANGER", (W / 2, 660), 120, -6, kmg, RED2)
    return dict(hit=hit)

def s_garage(img, d, tg, k):
    kg = kM(tg, "grandit"); hit = 0.0
    if kg <= 0:
        img.paste(GAR_N); d = ImageDraw.Draw(img)
        a = proj(-260, 1.6); boxes(d, W / 2 - 60, a[1] - 262, kM(tg, "ordinateurs"))
        shadow(d, W / 2 + 280, FEET, 235); P(img, W / 2 + 280, FEET, 235, "point", facing=-1); d = ImageDraw.Draw(img)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        TX(d, 260, "1976", 150, WHITE, kM(tg, "y1976"))
        TX(d, 390, "AVEC UN AMI", 84, ICE, kM(tg, "ami"))
        if kM(tg, "garage") > 0: hit = stamp(img, "DANS UN GARAGE", (W / 2, 520), 110, -5, kM(tg, "garage"), GOLD)
        return dict(hit=hit)
    img.paste(BOARD_G); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 250, (110, 80, 60)); P(img, W / 2, FEET, 250, "up"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 280, "ELLE GRANDIT…", 110, WHITE, kg)
    ke = kM(tg, "enorme")
    if ke > 0: hit = stamp(img, "ÉNORME", (W / 2, 470), 170, -6, ke, GOLD)
    return dict(hit=hit)

def s_board(img, d, tg, k):
    kc = kM(tg, "contre"); kp = kM(tg, "porte2"); km = kM(tg, "monde1"); hit = 0.0
    img.paste(BOARD_N); d = ImageDraw.Draw(img)
    if km > 0: flashes(d, tg, 1.0)
    shadow(d, W / 2, FEET, 250); P(img, W / 2, FEET, 250, "sad" if kp > 0 else ("shy" if kc > 0 else "stand")); d = ImageDraw.Draw(img)
    topsh(img); d = ImageDraw.Draw(img)
    badge(d, 180, 300, "30 ANS", kM(tg, "a30b"), GOLD, 100)
    TX(d, 290, "LE CONSEIL", 110, WHITE, kM(tg, "conseil"), x=W / 2 + 90, maxw=760)
    if kc > 0: TX(d, 410, "CONTRE LUI", 110, RED2, kc, x=W / 2 + 90, maxw=760)
    if kp > 0: hit = stamp(img, "À LA PORTE", (W / 2, 600), 150, -6, kp, RED2)
    if km > 0: TX(d, 780, "DEVANT LE MONDE ENTIER", 74, WHITE, km)
    return dict(hit=hit, shake=hit * 0.8)

def s_doute(img, d, tg, k):
    km = kM(tg, "moi"); hit = 0.0
    img.paste(STREET_N); d = ImageDraw.Draw(img); rainfall(d, tg, 1.0)
    shadow(d, W / 2, FEET, 250)
    P(img, W / 2, FEET - 90 / ZF, 250, "kneel"); d = ImageDraw.Draw(img)
    dim(img, 0.25); topsh(img); d = ImageDraw.Draw(img)
    TX(d, 280, "IL AURAIT PU SE DIRE…", 80, WHITE, kM(tg, "aurait"))
    if km > 0: hit = stamp(img, "« C'EST FINI »", (W / 2, 520), 130, -6, km, RED2)
    return dict(hit=hit)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); kr = kM(tg, "zero")
    c = (W / 2, 820)
    r = eout(max(0, kr) / 1.0) * 2300 if kr > 0 else 0
    img.paste(reveal(STN_ARR, STG_ARR, c, r)); d = ImageDraw.Draw(img)
    if kr < 0.6: rainfall(d, tg, max(0, 1 - max(0, kr) / 0.6))
    rays(img, min(1, max(0, kr) / 0.5)); d = ImageDraw.Draw(img)
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.14, 1.25); d = ImageDraw.Draw(img)
    burst(d, c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    shadow(d, W / 2, FEET, 270)
    P(img, W / 2, FEET, 270, POSES["sad"] if kb_ < 0 else (POSES["up"] if kr > 0 else POSES["shout"])); d = ImageDraw.Draw(img)
    topsh(img, 0.7); d = ImageDraw.Draw(img)
    hit = max(0, 1 - kk / 0.3) if kk > 0 else 0
    e = eout(kk / 0.22) if kk > 0 else 0
    x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr) / 0.22))
    f1 = fit("IL VA REPARTIR", 130, 960); f2 = pop(kr, fit("DE ZÉRO !", 170, 980), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0)
        if kb_ > 0: text(d, (x1 + o, 400), "IL VA REPARTIR", f1, cc, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
        if kr > 0: text(d, (x2 - o, 570), "DE ZÉRO !", f2, cc if cc != WHITE else GOLD, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_studio(img, d, tg, k):
    ks = kM(tg, "studio"); k95 = kM(tg, "y1995"); hit = 0.0
    if ks <= 0:
        img.paste(GAR_G); d = ImageDraw.Draw(img)
        shadow(d, W / 2, FEET, 245, (110, 80, 60)); P(img, W / 2, FEET, 245, "fist"); d = ImageDraw.Draw(img)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        hit = stamp(img, "UNE NOUVELLE ENTREPRISE", (W / 2, 330), 84, -4, kM(tg, "nouvelle"), GOLD)
        return dict(hit=hit)
    img.paste(STUDIO); d = ImageDraw.Draw(img)
    d = screens(img, d, max(0, ks) * (0.4 if k95 <= 0 else 1.0) + (max(0, k95) if k95 > 0 else 0))
    shadow(d, W / 2, FEET, 245); P(img, W / 2, FEET, 245, "up" if kM(tg, "ordinateur") > 0 else "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    if k95 <= 0:
        TX(d, 270, "UN PETIT STUDIO", 110, WHITE, ks)
        TX(d, 390, "D'ANIMATION", 110, ORANGE, ks + 0.3)
        return dict(hit=0.0)
    TX(d, 260, "1995", 150, WHITE, k95)
    kp = kM(tg, "premier")
    if kp > 0: TX(d, 400, "LE 1er FILM", 110, GOLD, kp)
    ko = kM(tg, "ordinateur")
    if ko > 0: hit = stamp(img, "100 % FAIT PAR ORDINATEUR", (W / 2, 560), 80, -4, ko, GOLD)
    return dict(hit=hit)

def s_retour(img, d, tg, k):
    kf = kM(tg, "faillite"); kr = kM(tg, "rappelle"); kv = kM(tg, "revient"); hit = 0.0
    img.paste(BOARD_N if kr <= 0 else BOARD_G); d = ImageDraw.Draw(img)
    if kr > 0:
        light_door(img, W / 2, FEET - 40, 420, 820, eout(min(1, kr / 0.6)), 1.0); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 255, (110, 80, 60)); P(img, W / 2, FEET, 255, "up" if kv > 0 else "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 260, "1997", 150, WHITE, kM(tg, "y1997"))
    if kf > 0 and kr <= 0: hit = stamp(img, "AU BORD DE LA FAILLITE", (W / 2, 450), 84, -5, kf, RED2)
    k2 = kM(tg, "rachete2")
    if k2 > 0 and kr <= 0: TX(d, 640, "ELLE A BESOIN DE LUI", 80, ICE, k2)
    if kr > 0 and kv <= 0: TX(d, 430, "ON LE RAPPELLE", 110, GOLD, kr)
    if kv > 0: hit = stamp(img, "IL REVIENT !", (W / 2, 450), 160, -6, kv, GOLD)
    return dict(hit=hit, flash=0.4 * max(0, 1 - kv / 0.25) if 0 < kv < 0.25 else 0)

def s_phone(img, d, tg, k):
    kt = kM(tg, "telephone"); km = kM(tg, "monde2"); hit = 0.0
    img.paste(STAGE_N); d = ImageDraw.Draw(img)
    d = phone_big(img, d, W / 2, 450, 0.75, kt)
    if km > 0: flashes(d, tg, 1.4)
    shadow(d, W / 2 + 300, FEET, 230); P(img, W / 2 + 300, FEET, 230, "point", facing=-1); d = ImageDraw.Draw(img)
    topsh(img, 0.7); d = ImageDraw.Draw(img)
    TX(d, 860, "2007", 150, WHITE, kM(tg, "y2007"))
    if km > 0: hit = stamp(img, "IL VA CHANGER LE MONDE", (W / 2, 1040), 84, -4, km, GOLD)
    return dict(hit=hit, flash=0.3 * max(0, 1 - kt / 0.25) if 0 < kt < 0.25 else 0)

def s_regard(img, d, tg, k):
    kc = kM(tg, "change"); hit = 0.0
    img.paste(STAGE_N if kc <= 0 else STAGE_G); d = ImageDraw.Draw(img)
    if kc > 0: rays(img, 0.4 + 0.5 * min(1, kc / 0.5)); d = ImageDraw.Draw(img); confetti(d, kc * 0.6, 0.8)
    shadow(d, W / 2, FEET, 255, (120, 90, 70)); P(img, W / 2, FEET, 255, "up" if kc > 0 else "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 250, "MIS À LA PORTE…", 110, WHITE, kM(tg, "homme"))
    if kc > 0: hit = stamp(img, "IL A CHANGÉ LE MONDE", (W / 2, 460), 92, -4, kc, GOLD)
    return dict(hit=hit, flash=0.4 * max(0, 1 - kc / 0.25) if kc > 0 else 0)

def duo(img, tg, kc, ka):
    """deux panneaux de choix : CACHE (froid) / ASSUME (doré), celui qu'on prononce s'allume"""
    for x, s_, kk, col in ((318, "CACHE", kc, ICE), (762, "ASSUME", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 200 * p, 88 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(96 * p), 335 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "cache1"); ka = kM(tg, "assume1"); ke = kM(tg, "ecris"); hit = 0.0
    img.paste(CAST); J = _H(img, "choix", k, tg)
    if kc > 0: voice(img, J["head"][0], J["head"][1], tg, 1.0 if ka <= 0 else 0.0)
    topsh(img, 0.9); duo(img, tg, kc, ka); d = ImageDraw.Draw(img)
    text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    kq = kM(tg, "accentq")
    if kq > 0: TX(d, 410, "TON ACCENT, TU LE…", 88, WHITE, kq)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_question(img, d, tg, k):
    img.paste(BOUL); dim(img, 0.6); d = ImageDraw.Draw(img)
    MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0); gx, gy = proj(C + 330, 1.5); PIC(img, gx, gy, HREF / 1.5, 180, "fist", 0, tg)
    return dict(hit=0.0)

def s_you(img, d, tg, k):
    kf = kM(tg, "fermee"); kv = kM(tg, "vie"); hit = 0.0
    img.paste(COR_N); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 262)
    P(img, W / 2, FEET, 262, blend_pose(POSES["stand"], POSES["point"], eout(max(0, k) / 0.4)))
    dim(img, 0.25); topsh(img); d = ImageDraw.Draw(img)
    text(d, (W / 2, 300), "ET TOI ?", int(150 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    TX(d, 470, "UNE PORTE FERMÉE", 100, WHITE, kf)
    if kv > 0: hit = stamp(img, "VA DÉCIDER DE TA VIE ?", (W / 2, 630), 90, -4, kv, GOLD)
    return dict(hit=hit)

def s_abonne(img, d, tg, k):
    img.paste(STAD_AMAT); d = ImageDraw.Draw(img)
    dim(img, 0.6); d = ImageDraw.Draw(img)
    hit = 0.0
    P(img, 200, FEET + 20, 215, "point", fixed=True); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8)
    bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 420 - bh / 2, W / 2 + bw / 2, 420 + bh / 2), int(40 * sc), fill=RED)
    text(d, (W / 2 - bw / 2 + 90 * sc, 420), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 420), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 660, "DEMAIN · ÉPISODE 21", 74, GOLD, kd)
        kc = kM(tg, "joueur")
        if kc > 0:
            text(d, (W / 2, 770), typew("PAS PRIS DANS L'ÉQUIPE", kc, 30), fit("PAS PRIS DANS L'ÉQUIPE", 68, 960), WHITE, BOLD, stroke=6, scol=BG)
            text(d, (W / 2, 860), typew("DE SON LYCÉE…", kc - 0.6, 30), fit("DE SON LYCÉE…", 68, 960), WHITE, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

SCENES = {"hook": s_hook, "intro": s_intro, "jeunesse": s_jeunesse, "garage": s_garage, "board": s_board, "doute": s_doute, "cri": s_cri,
          "studio": s_studio, "retour": s_retour, "phone": s_phone, "regard": s_regard, "you": s_you,
          "abonne": s_abonne, "question": s_question, "logo": s_logo}

def PATH(typ, k, tg):
    st = SC[typ]
    if typ == "hook":    return _seg(k, [(0, 1.0, 0, 0), (6.5, 1.6, 0, 0)]) + (False,)   # il recule, poussé hors de la salle
    if typ == "intro":   return _seg(k, [(0, 2.6, -200, 0), (1.4, 1.1, 0, 0)]) + (k < 1.4,)
    if typ == "jeunesse":
        dm = MK_("dimanche") - st
        if k >= dm: return _seg(k, [(dm, 3.2, 0, 0), (dm + 4.0, 1.1, 0, 0)]) + (True,)
        return _seg(k, [(0, 2.2, -200, 0), (3.0, 1.1, 120, 0)]) + (False,)
    if typ == "garage":  return _seg(k, [(0, 1.4, 0, 0), (3.0, 1.1, 0, 0)]) + (False,)
    if typ == "board":   return _seg(k, [(0, 1.2, 0, 0), (5.0, 1.0, 0, 0)]) + (False,)
    if typ == "doute":   return _seg(k, [(0, 1.5, 0, 0), (2.0, 1.0, 0, 0)]) + (False,)
    if typ == "cri":
        r = MK_("zero") - st
        return _seg(k, [(0, 1.6, 0, 0), (max(0.2, r), 1.6, 0, 0), (max(0.2, r) + 1.0, 0.95, 0, 0)]) + (False,)
    if typ == "studio":  return _seg(k, [(0, 2.4, 200, 0), (2.4, 1.1, 0, 0)]) + (False,)
    if typ == "retour":  return _seg(k, [(0, 2.6, 0, 0), (6.5, 1.0, 0, 0)]) + (False,)
    if typ == "phone":   return (1.0, 0.0, 0.0, 0.0, False)
    if typ == "regard":  return _seg(k, [(0, 1.0, 0, 0), (2.2, 1.6, 0, 0)]) + (False,)
    if typ == "you":     return _seg(k, [(0, 1.35, -150, 0), (2.0, 0.9, 60, 0)]) + (False,)
    return (1.0, 0.0, 0.0, 0.0, False)

def CAMF(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1))
    dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "hook":    return (lerp(1.25, 1.08, u), lerp(40, -30, u) + hh[0], lerp(50, 0, u) + hh[1], lerp(0.06, -0.03, u), -0.03, lerp(-1.5, 0, u))
    if typ == "intro":   return (lerp(1.08, 1.18, u), lerp(-60, 60, u), hh[1], lerp(0.08, -0.05, u), 0.05, 0.0)
    if typ == "jeunesse": return (lerp(1.06, 1.18, u), lerp(60, -40, u) + hh[0], hh[1], lerp(-0.06, 0.06, u), 0.04, 0.8 * math.sin(tg * 2))
    if typ == "garage":  return (lerp(1.18, 1.06, u), hh[0], lerp(30, -30, u), lerp(0.06, -0.06, u), -0.04, 0.0)
    if typ == "board":   return (lerp(1.06, 1.2, u), hh[0] * 2, lerp(0, -40, u), lerp(-0.05, 0.05, u), 0.05, 1.2 * math.sin(tg * 2.5))
    if typ == "doute":   return (lerp(1.06, 1.22, u), hh[0], lerp(0, -40, u), 0.0, 0.06, 0.0)
    if typ == "cri":
        kb = max(0.0, tg - M("zero", 99))
        orb = math.sin(min(1, kb / 1.5) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    if typ == "studio":  return (lerp(1.2, 1.06, u), hh[0] * 1.5, lerp(-30, 30, u), lerp(-0.07, 0.05, u), -0.04, 0.0)
    if typ == "retour":  return (lerp(1.08, 1.2, u), lerp(-60, 60, u) + hh[0], hh[1], lerp(-0.06, 0.06, u), 0.03, 0.0)
    if typ == "phone":   return (lerp(1.2, 1.06, u), hh[0], hh[1], lerp(0.05, -0.05, u), 0.04, 0.0)
    if typ == "regard":  return (lerp(1.18, 1.06, u), hh[0], lerp(-40, 30, u), lerp(0.08, -0.06, u), 0.05, 0.0)
    if typ == "you":     return (lerp(1.06, 1.16, u), lerp(-60, 30, u) + hh[0], hh[1], lerp(0.06, -0.04, u), 0.0, 0.0)
    return None

# =============================================================== ép. 21 (28/11/2026) — Michael Jordan « Pas pris dans l'équipe ? »
# Décors NOUVEAUX : COULOIR DE LYCÉE (casiers, panneau de liège avec la LISTE de l'équipe : lignes sans nom, la sienne absente) nuit / doré,
# PETITE VILLE en AUTOMNE (maisons en bois à véranda, arbres roux, feuilles qui tombent), PETIT GYMNASE de lycée (parquet clair, gradins en bois,
# TOISE 1,75 m / 2 m), ALLÉE DE GARAGE la nuit avec un panier au-dessus de la porte (entraînement seul, compteur de jours),
# GRANDE ARÈNE universitaire (tableau d'affichage suspendu, chrono 0:15, flashs), PODIUM (6 trophées génériques, 2 médailles).
# Aucun nom, logo, maillot, numéro ni marque à l'écran.
RED2 = (255, 70, 60)
BB = (236, 110, 30); BB_D = (120, 50, 14)

def bball(d, x, y, r, rot=0.0):
    d.ellipse((x - r, y - r, x + r, y + r), fill=BB, outline=BB_D, width=max(2, int(r / 9)))
    w = max(2, int(r / 10))
    d.line((x - r, y, x + r, y), fill=BB_D, width=w)
    d.line((x + r * math.sin(rot) * 0.2, y - r, x - r * math.sin(rot) * 0.2, y + r), fill=BB_D, width=w)
    d.arc((x - r * 1.6, y - r, x - r * 0.35, y + r), -60, 60, fill=BB_D, width=w)
    d.arc((x + r * 0.35, y - r, x + r * 1.6, y + r), 120, 240, fill=BB_D, width=w)

def rim(d, cx, cy, s, col=(230, 232, 240)):
    """panneau + cercle + filet ; (cx, cy) = centre du cercle"""
    d.rectangle((cx - 150 * s, cy - 190 * s, cx + 150 * s, cy + 10 * s), fill=(250, 250, 252), outline=(40, 44, 60), width=max(2, int(8 * s)))
    d.rectangle((cx - 55 * s, cy - 100 * s, cx + 55 * s, cy - 20 * s), outline=(220, 70, 40), width=max(2, int(7 * s)))
    d.ellipse((cx - 75 * s, cy - 14 * s, cx + 75 * s, cy + 14 * s), outline=(236, 90, 30), width=max(2, int(9 * s)))
    for i in range(7):
        u = i / 6; x0 = cx - 72 * s + 144 * s * u; x1 = cx - 45 * s + 90 * s * u
        d.line((x0, cy + 4 * s, x1, cy + 110 * s), fill=col, width=max(1, int(3 * s)))

def shot(d, tg, k, sx, sy, hx, hy, r=26, dur=0.5, miss=False):
    v = min(1, max(0, k) / dur)
    if miss: hx += 90
    x = lerp(sx, hx, v); y = lerp(sy, hy - 30, v) - 320 * math.sin(math.pi * v)
    if v >= 1 and not miss: y = hy + 40 + 200 * min(1, (k - dur) / 0.3)
    if v >= 1 and miss: x += 160 * min(1, (k - dur) / 0.3); y = hy + 300 * min(1, (k - dur) / 0.3) ** 2
    bball(d, x, y, r, tg * 8)
    return v

def leaves(d, tg, amt=1.0, seed=11):
    r = np.random.default_rng(seed)
    for i in range(int(46 * amt)):
        x0 = r.uniform(0, W); sp = r.uniform(60, 140); ph = r.uniform(0, 6.28)
        y = (r.uniform(0, H) + tg * sp) % (H + 80) - 40; x = x0 + 40 * math.sin(tg * 1.3 + ph)
        c = ((230, 120, 40), (200, 70, 30), (240, 170, 60))[i % 3]; a = tg * 2 + ph
        d.ellipse((x - 12, y - 6 + 3 * math.sin(a), x + 12, y + 6 - 3 * math.sin(a)), fill=c)

# ---------------------------------------------------------------- décors
def make_hall(mode="night"):
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HOR), fill=(26, 32, 50) if not gold else (150, 110, 80))
    _ground(d, (70, 74, 88) if not gold else (210, 170, 120), (30, 32, 40) if not gold else (130, 96, 70), 0.04)
    for side in (-1, 1):   # casiers en perspective
        for z in np.arange(0.9, 9, 0.55):
            q0 = proj(W / 2 + side * 470, z); q1 = proj(W / 2 + side * 470, z + 0.5); hh = 900
            c = (40, 70, 120) if not gold else (200, 140, 80)
            if int(z * 20) % 2: c = mix(c, (0, 0, 0), 0.15)
            d.polygon([(q0[0], q0[1]), (q1[0], q1[1]), (q1[0], q1[1] - hh / (z + 0.5)), (q0[0], q0[1] - hh / z)], fill=c, outline=(14, 18, 30))
            for f in (0.72, 0.78):
                d.line((q0[0] + side * -6 / z, q0[1] - hh / z * f, q0[0] + side * -6 / z, q0[1] - hh / z * f + 6), fill=(200, 210, 230), width=max(1, int(6 / z)))
    # mur du fond + panneau de liège
    a = proj(W / 2 - 470, 9); b = proj(W / 2 + 470, 9)
    d.rectangle((a[0], a[1] - 900 / 9 - 40, b[0], a[1]), fill=(50, 56, 76) if not gold else (190, 150, 110))
    for z in (2.0, 4.0, 6.5):   # néons au plafond
        p = proj(W / 2, z); y = HOR - (HOR - 40) / z * 1.1
        d.rectangle((p[0] - 160 / z, y - 10 / z, p[0] + 160 / z, y + 10 / z), fill=(240, 246, 255) if not gold else (255, 236, 190))
        _glow(img, (p[0] - 260 / z, y - 80 / z, p[0] + 260 / z, y + 200 / z), (210, 225, 255) if not gold else (255, 220, 160), 90, 20); d = ImageDraw.Draw(img)
    return img

def roster(img, d, cx, cy, s, k, gap_k=0.0, gold_k=0.0, hl=True):
    """feuille de l'équipe épinglée sur du liège : 12 lignes sans nom ; une ligne VIDE (la sienne) ; gold_k = la ligne s'écrit en or"""
    if k <= 0: return d
    a = eout(min(1, k / 0.3)); w, h = 620 * s, 860 * s; y0 = cy - h / 2 + 80 * (1 - a)
    d.rectangle((cx - w / 2 - 40 * s, y0 - 40 * s, cx + w / 2 + 40 * s, y0 + h + 40 * s), fill=(150, 104, 60), outline=(90, 60, 30), width=max(2, int(8 * s)))
    d.rectangle((cx - w / 2, y0, cx + w / 2, y0 + h), fill=(246, 242, 228))
    d.ellipse((cx - 14 * s, y0 - 10 * s, cx + 14 * s, y0 + 18 * s), fill=(220, 50, 40))
    text(d, (cx, y0 + 60 * s), "ÉQUIPE PREMIÈRE", max(12, int(54 * s)), (30, 30, 40), BOLD)
    d.line((cx - w / 2 + 40 * s, y0 + 100 * s, cx + w / 2 - 40 * s, y0 + 100 * s), fill=(30, 30, 40), width=max(1, int(4 * s)))
    for i in range(12):
        yy = y0 + 150 * s + i * 56 * s
        text(d, (cx - w / 2 + 60 * s, yy), f"{i + 1}.", max(10, int(34 * s)), (60, 60, 80), MONO)
        if i == 11:   # sa ligne : vide
            if gap_k > 0 and hl:
                d.rectangle((cx - w / 2 + 100 * s, yy - 22 * s, cx + w / 2 - 40 * s, yy + 22 * s), outline=RED2, width=max(2, int(5 * s)))
            if gold_k > 0:
                L = (w - 160 * s) * eout(min(1, gold_k / 0.9))
                _glow(img, (cx - w / 2 + 90 * s, yy - 60 * s, cx - w / 2 + 110 * s + L, yy + 60 * s), (255, 214, 120), 160, 18); d = ImageDraw.Draw(img)
                pts = [(cx - w / 2 + 110 * s + t, yy + 8 * s * math.sin(t / (18 * s))) for t in np.arange(0, max(1, L), 6 * s)]
                if len(pts) > 1: d.line(pts, fill=GOLD, width=max(2, int(10 * s)))
            continue
        ln = (260 + 140 * ((i * 37) % 5) / 4) * s
        d.line((cx - w / 2 + 110 * s, yy, cx - w / 2 + 110 * s + ln, yy), fill=(70, 70, 90), width=max(2, int(9 * s)))
    return d

def make_town():
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (60, 70, 120), (250, 170, 110), 1.1)
    _glow(img, (W / 2 - 340, HOR - 300, W / 2 + 340, HOR + 80), (255, 210, 150), 160, 60); d = ImageDraw.Draw(img)
    _ground(d, (110, 90, 70), (60, 46, 36), 0.0)
    d.polygon([proj(W / 2 - 260, 0.5), proj(W / 2 + 260, 0.5), proj(W / 2 + 260, 14), proj(W / 2 - 260, 14)], fill=(70, 70, 80))
    for z in np.arange(2.0, 13, 1.6):   # pointillés de la route
        a = proj(W / 2 - 8, z); b = proj(W / 2 + 8, z + 0.6); d.rectangle((a[0], b[1], b[0], a[1]), fill=(240, 220, 150))
    for side in (-1, 1):
        for i, z in enumerate(np.arange(1.6, 12, 1.8)):
            q = proj(W / 2 + side * 640, z); s = 1 / z
            wall = ((236, 232, 220), (190, 210, 220), (230, 210, 170))[i % 3]
            d.rectangle((q[0] - 260 * s, q[1] - 520 * s, q[0] + 260 * s, q[1]), fill=wall, outline=(80, 70, 60), width=max(1, int(6 * s)))
            d.polygon([(q[0] - 300 * s, q[1] - 520 * s), (q[0], q[1] - 760 * s), (q[0] + 300 * s, q[1] - 520 * s)], fill=(90, 60, 50))
            d.rectangle((q[0] - 280 * s, q[1] - 220 * s, q[0] + 280 * s, q[1] - 200 * s), fill=(250, 250, 250))   # véranda
            for xx in (-180, 0, 180): d.line((q[0] + xx * s, q[1] - 200 * s, q[0] + xx * s, q[1]), fill=(250, 250, 250), width=max(1, int(10 * s)))
            for xx in (-150, 150): d.rectangle((q[0] + xx * s - 50 * s, q[1] - 440 * s, q[0] + xx * s + 50 * s, q[1] - 320 * s), fill=(255, 214, 140))
            t = proj(W / 2 + side * 380, z + 0.9); st = 1 / (z + 0.9)   # arbres roux
            d.line((t[0], t[1], t[0], t[1] - 420 * st), fill=(70, 46, 30), width=max(2, int(30 * st)))
            for j, (ox, oy, rr) in enumerate(((0, -560, 220), (-130, -460, 160), (130, -470, 170))):
                d.ellipse((t[0] + (ox - rr) * st, t[1] + (oy - rr) * st, t[0] + (ox + rr) * st, t[1] + (oy + rr) * st), fill=((220, 110, 40), (190, 70, 30), (240, 160, 50))[(i + j) % 3])
    return img

def make_schoolgym(mode="dark"):
    lit = mode == "lit"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HOR), fill=(40, 44, 60) if not lit else (120, 110, 100))
    for row in range(9):   # gradins en bois sur le côté gauche et droit (rangées)
        y = HOR - 60 - row * 54
        d.rectangle((0, y, W, y + 26), fill=(150, 110, 70) if not lit else (210, 160, 100))
        if lit:
            rng = np.random.default_rng(row)
            for xx in np.arange(rng.uniform(0, 30), W, 34): d.ellipse((xx, y - 30, xx + 22, y), fill=mix((240, 200, 160), (80, 60, 120), rng.random()))
    for xx in range(40, W, 200): d.rectangle((xx, 40, xx + 120, 64), fill=(250, 250, 240) if lit else (90, 90, 100))
    y = HOR; bh = 24.0; j = 0
    while y < H:   # parquet clair
        u = (y - HOR) / (H - HOR)
        c = mix((214, 170, 110), (170, 120, 70), u)
        if not lit: c = mix(c, (20, 22, 40), 0.55)
        d.rectangle((0, y, W, y + bh + 1), fill=mix(c, (0, 0, 0), 0.05 * (j % 2))); y += bh; bh *= 1.16; j += 1
    lc = (250, 250, 250) if lit else (130, 130, 140)
    d.line((proj(-500, 8), proj(W + 500, 8)), fill=lc, width=4)
    a, b = proj(W / 2 - 280, 5.2), proj(W / 2 + 280, 5.2); c_, e_ = proj(W / 2 - 280, 8), proj(W / 2 + 280, 8)
    d.polygon([a, b, e_, c_], outline=lc, width=4)
    p = proj(W / 2, 8); rim(d, p[0], p[1] - 600 / 8 * 3.6, 3.6 / 8)
    if not lit: _glow(img, (W / 2 - 380, HOR - 300, W / 2 + 380, H), (255, 230, 190), 70, 90)
    return img

def toise(d, cx, by, k, vmax, col, lab, s=1.0):
    """barre de mesure verticale : monte jusqu'à vmax (en m), 1 m = 520 px"""
    if k <= 0: return
    v = vmax * eout(min(1, k / 0.8)); h = v * 520 * s
    d.rectangle((cx - 16 * s, by - 2.2 * 520 * s, cx + 16 * s, by), fill=(30, 34, 50), outline=(110, 120, 150), width=2)
    for i in range(23):
        yy = by - i * 52 * s; d.line((cx - (30 if i % 5 == 0 else 20) * s, yy, cx - 16 * s, yy), fill=(160, 170, 200), width=2)
    d.rectangle((cx - 14 * s, by - h, cx + 14 * s, by), fill=col)
    d.line((cx - 60 * s, by - h, cx + 60 * s, by - h), fill=col, width=int(8 * s))
    text(d, (cx + 40 * s, by - h - 60 * s), lab if k > 0.8 else f"{v:.2f} M".replace(".", ","), int(84 * s), col, BOLD, stroke=6, scol=BG)

def make_drive(mode="night"):
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    if gold: _grad(d, 0, HOR, (90, 80, 150), (255, 186, 120), 1.0); _glow(img, (W / 2 - 300, HOR - 360, W / 2 + 300, HOR + 60), (255, 220, 160), 200, 70); d = ImageDraw.Draw(img)
    else: _grad(d, 0, HOR, (6, 10, 28), (26, 34, 66), 1.0); _stars(d, 70, 600, 21)
    # maison + garage au fond
    a = proj(W / 2 - 520, 5.5); b = proj(W / 2 + 520, 5.5); s = 1 / 5.5
    d.rectangle((a[0], a[1] - 1500 * s, b[0], a[1]), fill=(200, 196, 186) if not gold else (240, 210, 170), outline=(60, 56, 50), width=3)
    d.polygon([(a[0] - 60 * s, a[1] - 1500 * s), (W / 2, a[1] - 2300 * s), (b[0] + 60 * s, a[1] - 1500 * s)], fill=(70, 50, 46))
    d.rectangle((W / 2 - 340 * s, a[1] - 900 * s, W / 2 + 340 * s, a[1]), fill=(150, 150, 150) if not gold else (220, 200, 170), outline=(70, 70, 70), width=3)
    for i in range(5): d.line((W / 2 - 340 * s, a[1] - 900 * s + i * 180 * s, W / 2 + 340 * s, a[1] - 900 * s + i * 180 * s), fill=(110, 110, 110), width=2)
    for xx in (-430, 430): d.rectangle((W / 2 + (xx - 60) * s, a[1] - 1300 * s, W / 2 + (xx + 60) * s, a[1] - 1120 * s), fill=(255, 214, 140) if not gold else (255, 240, 200))
    rim(d, W / 2, a[1] - 1080 * s, 3.4 / 5.5)
    # lampe du garage
    _glow(img, (W / 2 - 420, a[1] - 1400 * s, W / 2 + 420, FEET + 200), (255, 220, 160), 110 if not gold else 60, 60); d = ImageDraw.Draw(img)
    _ground(d, (70, 74, 70) if not gold else (190, 170, 140), (30, 32, 30) if not gold else (120, 100, 80), 0.0)
    d.polygon([proj(W / 2 - 360, 0.5), proj(W / 2 + 360, 0.5), proj(W / 2 + 340, 5.5), proj(W / 2 - 340, 5.5)], fill=(120, 120, 124) if not gold else (220, 200, 170))
    for side in (-1, 1): d.polygon([proj(W / 2 + side * 380, 0.5), proj(W / 2 + side * 1400, 0.5), proj(W / 2 + side * 1400, 5.5), proj(W / 2 + side * 360, 5.5)], fill=(30, 60, 36) if not gold else (110, 150, 80))
    return img

def drive_hoop(): a = proj(W / 2, 5.5); return (W / 2, a[1] - 1080 / 5.5)

def make_arena(mode="dark"):
    lit = mode == "lit"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (4, 6, 20), (14, 20, 50), 1.0)
    rng = np.random.default_rng(9)
    for row in range(22):   # foule en anneau
        y = 120 + row * 34; amp = 60 * math.sin(row / 22 * math.pi)
        for xx in np.arange(rng.uniform(0, 16), W, 18):
            yy = y + amp * ((xx - W / 2) / (W / 2)) ** 2
            c = mix((60, 80, 160), (240, 240, 255), rng.random() * (0.8 if lit else 0.25))
            if rng.random() < (0.9 if lit else 0.6): d.ellipse((xx, yy, xx + 9, yy + 10), fill=c)
    y = HOR; bh = 24.0; j = 0
    while y < H:
        u = (y - HOR) / (H - HOR); c = mix((200, 150, 90), (140, 90, 50), u)
        if not lit: c = mix(c, (10, 14, 34), 0.5)
        d.rectangle((0, y, W, y + bh + 1), fill=mix(c, (0, 0, 0), 0.05 * (j % 2))); y += bh; bh *= 1.16; j += 1
    lc = (240, 236, 226)
    d.ellipse(proj(W / 2 - 300, 2.6) + proj(W / 2 + 300, 1.6), outline=lc, width=4)
    d.line((proj(-500, 9), proj(W + 500, 9)), fill=lc, width=4)
    a, b = proj(W / 2 - 280, 6), proj(W / 2 + 280, 6); c_, e_ = proj(W / 2 - 280, 9), proj(W / 2 + 280, 9)
    d.polygon([a, b, e_, c_], fill=(40, 70, 150), outline=lc, width=4)
    p = proj(W / 2, 9); rim(d, p[0], p[1] - 600 / 9 * 3.6, 3.6 / 9)
    for xx in range(0, W, 180):   # projecteurs
        _glow(img, (xx - 60, 0, xx + 60, 90), (255, 250, 230), 200 if lit else 90, 20); d = ImageDraw.Draw(img)
    return img

def arena_hoop(): p = proj(W / 2, 9); return (p[0], p[1] - 600 / 9 * 3.6)

def scoreboard(img, d, cx, cy, k, secs, flash=0.0):
    """tableau suspendu générique : chrono + deux scores sans nom"""
    if k <= 0: return d
    a = eout(min(1, k / 0.3)); w, h = 720, 330; y0 = cy - h / 2 - 140 * (1 - a)
    d.line((cx - 200, 0, cx - 200, y0), fill=(80, 80, 90), width=6); d.line((cx + 200, 0, cx + 200, y0), fill=(80, 80, 90), width=6)
    d.rounded_rectangle((cx - w / 2, y0, cx + w / 2, y0 + h), 24, fill=(10, 12, 20), outline=(120, 130, 160), width=5)
    col = (255, 80, 60) if secs <= 15 else (255, 210, 80)
    text(d, (cx, y0 + 110), f"0:{max(0, int(secs)):02d}", 130, col if flash < 0.5 else WHITE, MONO)
    text(d, (cx - 220, y0 + 250), "61", 90, (255, 210, 80), MONO); text(d, (cx + 220, y0 + 250), "62", 90, (255, 210, 80), MONO)
    text(d, (cx, y0 + 250), "–", 70, GREY, MONO)
    return d

def make_podium():
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, H, (30, 16, 40), (120, 60, 40), 1.0)
    for i in range(3):   # étagères
        y = 520 + i * 300; d.rectangle((120, y, W - 120, y + 26), fill=(150, 110, 60))
    _ground(d, (90, 60, 50), (40, 26, 24), 0.0)
    _glow(img, (W / 2 - 500, 200, W / 2 + 500, HOR + 300), (255, 214, 150), 100, 80)
    return img

HALL_N = make_hall("night"); HALL_G = make_hall("gold"); TOWN = make_town()
SGYM_D = make_schoolgym("dark"); SGYM_L = make_schoolgym("lit")
DRIVE_N = make_drive("night"); DRIVE_G = make_drive("gold")
ARENA_D = make_arena("dark"); ARENA_L = make_arena("lit"); PODIUM = make_podium()
HAN_ARR = np.asarray(HALL_N.convert("RGB")).astype(np.float32); HAG_ARR = np.asarray(HALL_G.convert("RGB")).astype(np.float32)
STAD_AMAT = ARENA_D

def series_banner(d, tg):
    if tg > 4.4 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 4.05) / 0.35)
    y = -150 + 220 * e - 260 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 21", 40, GOLD, MONO)

# ---------------------------------------------------------------- scènes
def s_hook(img, d, tg, k):
    img.paste(HALL_N); d = ImageDraw.Draw(img)
    d = roster(img, d, W / 2, 1150, 0.62, 1.0, gap_k=kM(tg, "retenu"))
    shadow(d, W / 2 + 250, FEET, 245); P(img, W / 2 + 250, FEET, 245, "sad" if kM(tg, "retenu") > 0 else "stand", facing=-1); d = ImageDraw.Draw(img)
    topsh(img); d = ImageDraw.Draw(img)
    series_banner(d, tg)
    sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
    text(d, (W / 2, 330), "PAS PRIS", fit("PAS PRIS", int(150 * sc), 940), WHITE, BOLD, stroke=8, scol=BG)
    text(d, (W / 2, 480), "DANS L'ÉQUIPE ?", pop(max(kM(tg, "equipe0"), 0.01), fit("DANS L'ÉQUIPE ?", 120, 940), 0.25, 0.2), ORANGE, BOLD, stroke=10, scol=BG)
    hit = 0.0
    ka = kM(tg, "a15")
    if ka > 0: badge(d, W / 2, 640, "15 ANS", ka, GOLD, 110)
    kr = kM(tg, "retenu")
    if kr > 0: hit = stamp(img, "PAS RETENU", (W / 2, 790), 120, -6, kr, RED2)
    kl = kM(tg, "lycee")
    if kl > 0: TX(d, 920, "DANS L'ÉQUIPE DE SON LYCÉE", 66, WHITE, kl)
    return dict(hit=hit, shake=hit * 0.8)

def s_intro(img, d, tg, k):
    img.paste(HALL_G); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 240); P(img, W / 2, FEET, 240, "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 300, "L'HISTOIRE VRAIE", 100, WHITE, k)
    TX(d, 430, "D'UNE LÉGENDE", 120, ORANGE, k - 0.4)
    TX(d, 560, "QU'ON N'AVAIT PAS CHOISIE", 74, AMBER, k - 0.8)
    return dict(hit=0.0)

def s_ville(img, d, tg, k):
    km = kM(tg, "mesure")
    if km <= 0:
        img.paste(TOWN); d = ImageDraw.Draw(img); leaves(d, tg, 1.0)
        shadow(d, W / 2, FEET, 235, (60, 44, 30)); P(img, W / 2, FEET, 235, run_pose(tg * 3.5)); d = ImageDraw.Draw(img)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        TX(d, 270, "AUTOMNE 1978", 110, WHITE, kM(tg, "automne"))
        TX(d, 400, "CAROLINE DU NORD", 84, AMBER, kM(tg, "caroline"))
        ka = kM(tg, "a15b")
        if ka > 0: badge(d, W / 2, 580, "15 ANS", ka, GOLD, 120)
        return dict(hit=0.0)
    img.paste(SGYM_D); d = ImageDraw.Draw(img)
    shadow(d, W / 2 + 120, FEET, 250); P(img, W / 2 + 120, FEET, 250, "stand"); d = ImageDraw.Draw(img)
    toise(d, W / 2 - 230, FEET, km, 1.75, GOLD, "1,75 M", 1.0)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 270, "IL MESURE", 100, WHITE, km)
    return dict(hit=0.0)

def s_selection(img, d, tg, k):
    kl = kM(tg, "liste"); hit = 0.0
    if kl <= 0:
        img.paste(SGYM_L); d = ImageDraw.Draw(img)
        hx, hy = proj(W / 2, 8); hy = hy - 600 / 8 * 3.6
        shadow(d, W / 2, FEET, 250); P(img, W / 2, FEET, 250, "up" if (k % 1.2) < 0.4 else "ready"); d = ImageDraw.Draw(img)
        s0 = JT.get("rh", (W / 2, FEET - 400)); shot(d, tg, (k % 1.2), s0[0], s0[1], hx, hy, 24, 0.7)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        TX(d, 270, "LES SÉLECTIONS", 110, WHITE, kM(tg, "selections"))
        TX(d, 400, "DE L'ÉQUIPE PREMIÈRE", 80, ORANGE, kM(tg, "premiere2"))
        return dict(hit=0.0)
    img.paste(HALL_N); d = ImageDraw.Draw(img)
    d = roster(img, d, W / 2, 1000, 0.95, kl, gap_k=0, hl=False)
    shadow(d, W / 2 - 330, FEET, 230); P(img, W / 2 - 330, FEET, 230, "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.8); d = ImageDraw.Draw(img)
    TX(d, 300, "LA LISTE EST AFFICHÉE", 84, WHITE, kl)
    return dict(hit=0.0)

def s_liste(img, d, tg, k):
    kp = kM(tg, "prefere"); kr = kM(tg, "reserve"); hit = 0.0
    if kp <= 0:
        img.paste(HALL_N); d = ImageDraw.Draw(img)
        d = roster(img, d, W / 2, 1000, 0.95, 1.0, gap_k=kM(tg, "pas1"))
        topsh(img, 0.8); d = ImageDraw.Draw(img)
        TX(d, 300, "SON NOM ?", 120, WHITE, k)
        kn = kM(tg, "pas1")
        if kn > 0: hit = stamp(img, "PAS SUR LA LISTE", (W / 2, 470), 100, -6, kn, RED2)
        return dict(hit=hit, shake=hit * 0.6)
    img.paste(SGYM_D); d = ImageDraw.Draw(img)
    shadow(d, W / 2 - 200, FEET, 250); P(img, W / 2 - 200, FEET, 250, "sad" if kr > 0 else "stand"); d = ImageDraw.Draw(img)
    shadow(d, W / 2 + 230, FEET, 290); P(img, W / 2 + 230, FEET, 290 * min(1.14, 1 + 0.14 * eout(kM(tg, "grand") / 0.6)) if kM(tg, "grand") > 0 else 290, "stand", facing=-1); d = ImageDraw.Draw(img)
    toise(d, 220, FEET, kp, 1.75, GOLD, "1,75 M", 0.8)
    toise(d, W - 220, FEET, kM(tg, "m2"), 2.0, ICE, "2 M", 0.8)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 270, "ON PRÉFÈRE UN AMI", 90, WHITE, kp)
    if kM(tg, "grand") > 0 and kr <= 0: TX(d, 390, "BEAUCOUP PLUS GRAND", 80, ICE, kM(tg, "grand"))
    if kr > 0: hit = stamp(img, "ÉQUIPE RÉSERVE", (W / 2, 540), 120, -5, kr, RED2)
    return dict(hit=hit)

def s_doute(img, d, tg, k):
    km = kM(tg, "moi"); hit = 0.0
    img.paste(SGYM_D); d = ImageDraw.Draw(img); dim(img, 0.35, (6, 8, 24)); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 250)
    P(img, W / 2, FEET - 90 / ZF, 250, "kneel"); d = ImageDraw.Draw(img)
    q = Q(W / 2 + 150, FEET + 10); bball(d, q[0], q[1] - 30 / ZF, 34 / ZF, 0.3)
    topsh(img); d = ImageDraw.Draw(img)
    TX(d, 280, "IL AURAIT PU SE DIRE…", 80, WHITE, kM(tg, "aurait"))
    kb = kM(tg, "basket")
    if kb > 0: TX(d, 400, "LE BASKET…", 100, ICE, kb)
    if km > 0: hit = stamp(img, "« PAS POUR MOI »", (W / 2, 560), 120, -6, km, RED2)
    return dict(hit=hit)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); kr = kM(tg, "ecrire")
    c = (W / 2, 900)
    r = eout(max(0, kr) / 1.0) * 2300 if kr > 0 else 0
    img.paste(reveal(HAN_ARR, HAG_ARR, c, r)); d = ImageDraw.Draw(img)
    rays(img, min(1, max(0, kr) / 0.5)); d = ImageDraw.Draw(img)
    d = roster(img, d, W / 2, 1060, 0.62, 1.0, gap_k=1.0 if kr <= 0 else 0, gold_k=max(0, kM(tg, "ecrire")), hl=kr <= 0)
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.14, 1.25); d = ImageDraw.Draw(img)
    burst(d, c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    shadow(d, W / 2 + 300, FEET, 250)
    P(img, W / 2 + 300, FEET, 250, POSES["sad"] if kb_ < 0 else (POSES["point"] if kr > 0 else POSES["shout"]), facing=-1); d = ImageDraw.Draw(img)
    topsh(img, 0.7); d = ImageDraw.Draw(img)
    hit = max(0, 1 - kk / 0.3) if kk > 0 else 0
    e = eout(kk / 0.22) if kk > 0 else 0
    x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr) / 0.22))
    f1 = fit("SON NOM,", 150, 960); f2 = pop(kr, fit("IL VA L'ÉCRIRE LUI-MÊME !", 100, 980), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0)
        if kb_ > 0: text(d, (x1 + o, 390), "SON NOM,", f1, cc, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
        if kr > 0: text(d, (x2 - o, 550), "IL VA L'ÉCRIRE LUI-MÊME !", f2, cc if cc != WHITE else GOLD, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_train(img, d, tg, k):
    kg = kM(tg, "grandit"); kp = kM(tg, "progresse"); hit = 0.0
    img.paste(DRIVE_N if kp <= 0 else DRIVE_G); d = ImageDraw.Draw(img)
    hx, hy = drive_hoop()
    shadow(d, W / 2, FEET, 250)
    sz = 250 * (1 + 0.1 * eout(min(1, max(0, kg) / 1.2)))
    ph = (k % 1.0)
    P(img, W / 2 + 60 * math.sin(k * 2.2), FEET - (60 * math.sin(math.pi * ph / 0.4) if ph < 0.4 else 0), sz, "up" if ph < 0.4 else "ready"); d = ImageDraw.Draw(img)
    s0 = JT.get("rh", (W / 2, FEET - 400)); shot(d, tg, ph, s0[0], s0[1], hx, hy, 22, 0.55, miss=(int(k) % 3 == 1 and kp <= 0))
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 250, "IL S'ENTRAÎNE", 110, WHITE, k)
    kc = kM(tg, "chaque")
    if kc > 0: counter(d, 390, 1, 365, kc, 2.4, 120, GOLD, "JOUR {}")
    if kg > 0 and kp <= 0: hit = stamp(img, "IL GRANDIT", (W / 2, 560), 120, -5, kg, ORANGE)
    if kp > 0: hit = stamp(img, "IL PROGRESSE", (W / 2, 560), 120, -5, kp, GOLD)
    return dict(hit=hit)

def s_varsity(img, d, tg, k):
    kj = kM(tg, "meilleur1"); hit = 0.0
    img.paste(SGYM_L); d = ImageDraw.Draw(img)
    if kj > 0: confetti(d, kj * 0.8, 0.6)
    shadow(d, W / 2, FEET, 262); P(img, W / 2, FEET, 262, "up" if kj > 0 else run_pose(k * 6)); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 270, "L'ANNÉE SUIVANTE", 96, WHITE, k)
    ke = kM(tg, "premiere3")
    if ke > 0 and kj <= 0: hit = stamp(img, "ÉQUIPE PREMIÈRE ✓", (W / 2, 430), 100, -4, ke, GREEN2 if "GREEN2" in globals() else GOLD)
    if kj > 0: hit = stamp(img, "LE MEILLEUR JOUEUR", (W / 2, 430), 100, -4, kj, GOLD)
    return dict(hit=hit)

def s_finale(img, d, tg, k):
    kt = kM(tg, "tir"); kf = kM(tg, "fin"); hit = 0.0
    img.paste(ARENA_D if kt <= 0 else ARENA_L); d = ImageDraw.Draw(img)
    secs = 15 - max(0, kM(tg, "secondes")) * 4
    d = scoreboard(img, d, W / 2, 330, k, secs if kM(tg, "secondes") > 0 else 30)
    hx, hy = arena_hoop()
    shadow(d, W / 2, FEET, 255)
    up = kt > 0 and kt < 0.5
    P(img, W / 2, FEET - (90 * math.sin(math.pi * min(1, kt / 0.5)) if up else 0), 255, "up" if kt > 0 else run_pose(k * 6)); d = ImageDraw.Draw(img)
    if kt > 0:
        s0 = JT.get("rh", (W / 2, FEET - 400)); shot(d, tg, kt, s0[0], s0[1], hx, hy, 24, 0.8)
        if kt > 0.8: flashes(d, tg, 1.2)
    topsh(img, 0.8); d = ImageDraw.Draw(img)
    TX(d, 620, "1982 · FINALE", 92, WHITE, kM(tg, "y1982"))
    if kt > 0 and kf <= 0: TX(d, 740, "LE TIR DE LA VICTOIRE", 80, GOLD, kt)
    if kf > 0: hit = stamp(img, "À 15 SECONDES DE LA FIN", (W / 2, 760), 62, -4, kf, GOLD)
    return dict(hit=hit, flash=0.35 * max(0, 1 - (kt - 0.8) / 0.25) if 0.8 < kt < 1.05 else 0)

def s_pro(img, d, tg, k):
    k3 = kM(tg, "troisieme"); k6 = kM(tg, "six1"); kfm = kM(tg, "six2"); ko = kM(tg, "medailles"); kn = kM(tg, "trophee"); hit = 0.0
    if k6 <= 0:
        img.paste(ARENA_L); d = ImageDraw.Draw(img)
        if k3 > 0: flashes(d, tg, 0.8)
        shadow(d, W / 2, FEET, 255); P(img, W / 2, FEET, 255, "up" if k3 > 0 else "stand"); d = ImageDraw.Draw(img)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        TX(d, 280, "1984", 150, WHITE, kM(tg, "y1984"))
        if k3 > 0: hit = stamp(img, "CHOISI EN 3e", (W / 2, 460), 130, -5, k3, GOLD)
        if kM(tg, "pros") > 0: TX(d, 630, "CHEZ LES PROS", 84, ICE, kM(tg, "pros"))
        return dict(hit=hit, flash=0.35 * max(0, 1 - k3 / 0.25) if 0 < k3 < 0.25 else 0)
    img.paste(PODIUM); d = ImageDraw.Draw(img)
    n = min(6, int(max(0, k6) * 5) + 1)
    for i in range(n):   # 6 trophées génériques qui apparaissent sur l'étagère
        trophy(d, 230 + i * 124, 500, 0.55, GOLD)
    if ko > 0:
        medal(d, W / 2 - 150, 980, 70, GOLD, ko); medal(d, W / 2 + 150, 980, 70, GOLD, ko - 0.2)
    if kn > 0: confetti(d, kn * 0.8, 0.8)
    shadow(d, W / 2, FEET, 245, (80, 50, 40)); P(img, W / 2, FEET, 245, "up" if kn > 0 else "fist"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    if kn > 0:
        TX(d, 250, "AUJOURD'HUI", 90, WHITE, kM(tg, "aujourdhui"))
        hit = stamp(img, "LE TROPHÉE PORTE SON NOM", (W / 2, 690), 70, -4, kn, GOLD)
        return dict(hit=hit, flash=0.3 * max(0, 1 - kn / 0.25) if kn < 0.25 else 0)
    if ko > 0:
        TX(d, 250, "6 TITRES", 110, GOLD, 1.0)
        hit = stamp(img, "2 MÉDAILLES D'OR", (W / 2, 690), 100, -4, ko, GOLD)
        return dict(hit=hit)
    counter(d, 250, 1, 6, k6, 1.0, 140, GOLD, "{} TITRES")
    if kfm > 0: hit = stamp(img, "6× MEILLEUR JOUEUR DES FINALES", (W / 2, 690), 60, -4, kfm, ORANGE)
    return dict(hit=hit)

def s_regard(img, d, tg, k):
    kl = kM(tg, "legende"); hit = 0.0
    img.paste(HALL_N if kl <= 0 else HALL_G); d = ImageDraw.Draw(img)
    if kl > 0: rays(img, 0.4 + 0.5 * min(1, kl / 0.5)); d = ImageDraw.Draw(img); confetti(d, kl * 0.6, 0.8)
    d = roster(img, d, W / 2 - 250, 1020, 0.5, 1.0, gap_k=1.0 if kl <= 0 else 0, gold_k=1.0 if kl > 0 else 0, hl=kl <= 0)
    shadow(d, W / 2 + 200, FEET, 255, (120, 90, 70)); P(img, W / 2 + 200, FEET, 255, "up" if kl > 0 else "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 250, "PAS PRIS…", 120, WHITE, kM(tg, "garcon"))
    if kl > 0: hit = stamp(img, "UNE LÉGENDE", (W / 2, 440), 140, -4, kl, GOLD)
    return dict(hit=hit, flash=0.4 * max(0, 1 - kl / 0.25) if kl > 0 else 0)

def duo(img, tg, kc, ka):
    """deux panneaux de choix : CACHE (froid) / ASSUME (doré), celui qu'on prononce s'allume"""
    for x, s_, kk, col in ((318, "CACHE", kc, ICE), (762, "ASSUME", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 200 * p, 88 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(96 * p), 335 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "cache1"); ka = kM(tg, "assume1"); ke = kM(tg, "ecris"); hit = 0.0
    img.paste(CAST); J = _H(img, "choix", k, tg)
    if kc > 0: voice(img, J["head"][0], J["head"][1], tg, 1.0 if ka <= 0 else 0.0)
    topsh(img, 0.9); duo(img, tg, kc, ka); d = ImageDraw.Draw(img)
    text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    kq = kM(tg, "accentq")
    if kq > 0: TX(d, 410, "TON ACCENT, TU LE…", 88, WHITE, kq)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_question(img, d, tg, k):
    img.paste(BOUL); dim(img, 0.6); d = ImageDraw.Draw(img)
    MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0); gx, gy = proj(C + 330, 1.5); PIC(img, gx, gy, HREF / 1.5, 180, "fist", 0, tg)
    return dict(hit=0.0)

def s_you(img, d, tg, k):
    kli = kM(tg, "liste2"); kv = kM(tg, "avenir"); hit = 0.0
    img.paste(HALL_N); d = ImageDraw.Draw(img)
    d = roster(img, d, W / 2, 1040, 0.55, 1.0, gap_k=1.0)
    shadow(d, W / 2 + 280, FEET, 262)
    P(img, W / 2 + 280, FEET, 262, blend_pose(POSES["stand"], POSES["point"], eout(max(0, k) / 0.4)), facing=-1)
    dim(img, 0.2); topsh(img); d = ImageDraw.Draw(img)
    text(d, (W / 2, 300), "ET TOI ?", int(150 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    TX(d, 470, "UNE LISTE", 110, WHITE, kli)
    if kv > 0: hit = stamp(img, "VA DÉCIDER DE TON AVENIR ?", (W / 2, 630), 82, -4, kv, GOLD)
    return dict(hit=hit)

def s_abonne(img, d, tg, k):
    img.paste(STAD_AMAT); d = ImageDraw.Draw(img)
    dim(img, 0.6); d = ImageDraw.Draw(img)
    hit = 0.0
    P(img, 200, FEET + 20, 215, "point", fixed=True); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8)
    bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 420 - bh / 2, W / 2 + bw / 2, 420 + bh / 2), int(40 * sc), fill=RED)
    text(d, (W / 2 - bw / 2 + 90 * sc, 420), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 420), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 660, "DEMAIN · ÉPISODE 22", 74, GOLD, kd)
        kc = kM(tg, "dessinateur")
        if kc > 0:
            text(d, (W / 2, 770), typew("SON 1er STUDIO A FAIT FAILLITE…", kc, 30), fit("SON 1er STUDIO A FAIT FAILLITE…", 64, 960), WHITE, BOLD, stroke=6, scol=BG)
            ke = kM(tg, "empire")
            if ke > 0: text(d, (W / 2, 860), typew("IL A CONSTRUIT UN EMPIRE", ke, 30), fit("IL A CONSTRUIT UN EMPIRE", 64, 960), GOLD, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

SCENES = {"hook": s_hook, "intro": s_intro, "ville": s_ville, "selection": s_selection, "liste": s_liste, "doute": s_doute, "cri": s_cri,
          "train": s_train, "varsity": s_varsity, "finale": s_finale, "pro": s_pro, "regard": s_regard, "you": s_you,
          "abonne": s_abonne, "question": s_question, "logo": s_logo}

def PATH(typ, k, tg):
    st = SC[typ]
    if typ == "hook":      return _seg(k, [(0, 1.0, 0, 0), (5.0, 1.35, 0, 0)]) + (False,)
    if typ == "intro":     return _seg(k, [(0, 2.6, -200, 0), (1.6, 1.1, 0, 0)]) + (k < 1.6,)
    if typ == "ville":
        m = MK_("mesure") - st
        if k < m: return _seg(k, [(0, 3.0, -150, 0), (m, 1.1, 100, 0)]) + (False,)
        return _seg(k, [(m, 1.4, 0, 0), (m + 2, 1.1, 0, 0)]) + (False,)
    if typ == "selection":
        l = MK_("liste") - st
        if k < l: return _seg(k, [(0, 1.6, -120, 0), (l, 1.1, 120, 0)]) + (False,)
        return _seg(k, [(l, 2.0, 0, 0), (l + 1.5, 1.2, 0, 0)]) + (l < k < l + 1.5,)
    if typ == "liste":     return _seg(k, [(0, 1.3, 0, 0), (6.0, 1.0, 0, 0)]) + (False,)
    if typ == "doute":     return _seg(k, [(0, 1.0, 0, 0), (2.5, 1.4, 0, 0)]) + (False,)
    if typ == "cri":       return _seg(k, [(0, 1.3, 0, 0), (2.5, 1.0, 0, 0)]) + (False,)
    if typ == "train":     return _seg(k, [(0, 1.6, 0, 0), (2.5, 1.0, 0, 0), (5.0, 1.3, 0, 0)]) + (False,)
    if typ == "varsity":   return _seg(k, [(0, 2.6, 200, 0), (2.0, 1.05, 0, 0)]) + (k < 2.0,)
    if typ == "finale":
        t_ = MK_("tir") - st
        return _seg(k, [(0, 2.4, -200, 0), (max(0.3, t_), 1.2, 0, 0)]) + (k < t_,)
    if typ == "pro":       return _seg(k, [(0, 1.5, 0, 0), (3.0, 1.0, 0, 0)]) + (False,)
    if typ == "regard":    return _seg(k, [(0, 1.6, 0, 0), (2.2, 1.0, 0, 0)]) + (False,)
    if typ == "you":       return _seg(k, [(0, 1.35, -150, 0), (2.0, 0.9, 60, 0)]) + (False,)
    return (1.0, 0.0, 0.0, 0.0, False)

def CAMF(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1))
    dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "hook":      return (lerp(1.25, 1.08, u), lerp(40, -30, u) + hh[0], lerp(50, 0, u) + hh[1], lerp(0.06, -0.03, u), -0.03, lerp(-1.5, 0, u))
    if typ == "intro":     return (lerp(1.08, 1.18, u), lerp(-60, 60, u), hh[1], lerp(0.08, -0.05, u), 0.05, 0.0)
    if typ == "ville":     return (lerp(1.06, 1.2, u), lerp(60, -40, u) + hh[0], hh[1], lerp(-0.07, 0.06, u), 0.04, 0.8 * math.sin(tg * 2))
    if typ == "selection": return (lerp(1.18, 1.06, u), hh[0], lerp(30, -30, u), lerp(0.06, -0.06, u), -0.04, 0.0)
    if typ == "liste":     return (lerp(1.06, 1.2, u), hh[0] * 2, lerp(0, -40, u), lerp(-0.05, 0.05, u), 0.05, 1.0 * math.sin(tg * 2.5))
    if typ == "doute":     return (lerp(1.22, 1.08, u), lerp(80, -60, u) + hh[0], hh[1], lerp(-0.08, 0.06, u), -0.05, lerp(1.5, 0, u))
    if typ == "cri":
        kb = max(0.0, tg - M("ecrire", 99))
        orb = math.sin(min(1, kb / 1.5) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    if typ == "train":     return (lerp(1.2, 1.06, u), hh[0] * 1.5, lerp(-30, 30, u), 0.07 * math.sin(k * 0.8), -0.04, 0.0)
    if typ == "varsity":   return (lerp(1.06, 1.2, u), lerp(-80, 60, u) + hh[0], hh[1], lerp(-0.06, 0.06, u), 0.03, 0.0)
    if typ == "finale":    return (lerp(1.08, 1.2, u), lerp(100, -80, u) + hh[0], hh[1], lerp(0.07, -0.07, u), -0.05, 0.0)
    if typ == "pro":       return (lerp(1.2, 1.06, u), hh[0], hh[1], lerp(0.05, -0.05, u), 0.04, 0.0)
    if typ == "regard":    return (lerp(1.18, 1.06, u), hh[0], lerp(-40, 30, u), lerp(0.08, -0.06, u), 0.05, 0.0)
    if typ == "you":       return (lerp(1.06, 1.16, u), lerp(-60, 30, u) + hh[0], hh[1], lerp(0.06, -0.04, u), 0.0, 0.0)
    return None



# =============================================================== ép. 22 (29/11/2026) — Walt Disney « Ton premier projet a échoué ? »
# Décors NOUVEAUX : ATELIER DE DESSIN des années 1920 (tables lumineuses inclinées, lampes, feuilles épinglées au mur, bobines de film,
# fenêtre sur la ville) nuit / sombre / doré ; KANSAS CITY au crépuscule (immeubles de briques, châteaux d'eau, réverbères) ;
# route de LOS ANGELES au coucher du soleil (collines, palmiers) ; WAGON DE TRAIN la nuit (banquettes, fenêtre où défilent les poteaux) ;
# SALLE DE CINÉMA (rideaux, faisceau du projecteur, fauteuils) ; ÉTAGÈRE de 22 trophées génériques.
# AUCUN personnage protégé dessiné (ni souris, ni lapin, ni princesse, ni château) : feuilles griffonnées abstraites seulement.
# Aucun nom de studio, logo, marque ni statuette officielle à l'écran.
RED2 = (255, 70, 60)
PAPER = (246, 240, 224); INK = (40, 44, 70)

def sheet(d, cx, cy, s, rot=0.0, scrib=1.0, seed=1, col=PAPER, gold=0.0):
    """feuille de dessin avec des traits de crayon ABSTRAITS (aucun personnage)"""
    w, h = 300 * s, 380 * s
    c, sn = math.cos(rot), math.sin(rot)
    pts = [(cx + x * c - y * sn, cy + x * sn + y * c) for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    d.polygon(pts, fill=mix(col, (255, 220, 120), gold), outline=(120, 110, 96))
    r = np.random.default_rng(seed)
    n = int(5 * scrib)
    for i in range(n):
        y0 = -h / 2 + h * (0.18 + 0.15 * i); amp = r.uniform(6, 22) * s
        L = [(-w * 0.38 + w * 0.76 * u, y0 + amp * math.sin(u * r.uniform(5, 11) + i)) for u in np.linspace(0, 1, 14)]
        L = [(cx + x * c - y * sn, cy + x * sn + y * c) for x, y in L]
        d.line(L, fill=mix(INK, GOLD, gold), width=max(1, int(4 * s)))

def make_atelier(mode="night"):
    gold = mode == "gold"; dark = mode == "dark"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    wall = (40, 36, 52) if not gold else (170, 126, 86)
    if dark: wall = (22, 20, 32)
    d.rectangle((0, 0, W, HOR), fill=wall)
    # fenêtre sur la ville
    d.rectangle((300, 150, 780, 560), fill=(14, 20, 44) if not gold else (255, 196, 130), outline=(90, 70, 50), width=14)
    if not gold: _stars(d, 30, 400, 7)
    for i, (x, hh) in enumerate(((320, 180), (400, 260), (480, 140), (560, 300), (650, 200), (720, 240))):
        d.rectangle((x, 560 - hh, x + 70, 560), fill=(30, 30, 50) if not gold else (190, 120, 90))
        for j in range(int(hh / 50)):
            if (i + j) % 2 == 0: d.rectangle((x + 16, 560 - hh + 20 + j * 50, x + 30, 560 - hh + 36 + j * 50), fill=(255, 214, 140))
    d.line((540, 150, 540, 560), fill=(90, 70, 50), width=10); d.line((300, 355, 780, 355), fill=(90, 70, 50), width=10)
    # feuilles épinglées au mur
    for i, (x, y, rt) in enumerate(((120, 300, -0.1), (190, 620, 0.08), (900, 280, 0.12), (960, 600, -0.06), (860, 760, 0.04))):
        sheet(d, x, y, 0.42, rt, 0.8, seed=i + 3, col=PAPER if not dark else (120, 116, 104))
    # étagère + bobines de film
    d.rectangle((60, 120, 260, 136), fill=(110, 80, 50))
    for i in range(3):
        cx = 100 + i * 60
        d.ellipse((cx - 26, 70, cx + 26, 122), outline=(160, 166, 180), width=6); d.ellipse((cx - 6, 90, cx + 6, 102), fill=(160, 166, 180))
    _ground(d, (120, 84, 56) if not gold else (220, 170, 110), (60, 40, 28) if not gold else (150, 100, 60), 0.05)
    # tables à dessin inclinées en perspective
    for z in (1.6, 2.6, 4.0):
        for xw in (-250, W + 250):
            a = proj(xw - 190, z); b = proj(xw + 190, z); hh = 300 / z
            d.polygon([(a[0], a[1] - hh), (b[0], b[1] - hh), (b[0] - 20 / z, b[1] - hh - 160 / z), (a[0] + 20 / z, a[1] - hh - 160 / z)], fill=(230, 226, 210) if not dark else (90, 88, 80), outline=(70, 56, 40))
            d.line((a[0] + 14 / z, a[1] - hh, a[0] + 14 / z, a[1]), fill=(70, 56, 40), width=max(2, int(10 / z)))
            d.line((b[0] - 14 / z, b[1] - hh, b[0] - 14 / z, b[1]), fill=(70, 56, 40), width=max(2, int(10 / z)))
            if not dark:
                lx = (a[0] + b[0]) / 2; ly = a[1] - hh - 260 / z
                d.line((lx, ly, lx + 40 / z, a[1] - hh - 170 / z), fill=(40, 40, 46), width=max(2, int(6 / z)))
                d.polygon([(lx - 50 / z, ly + 30 / z), (lx + 50 / z, ly + 30 / z), (lx + 20 / z, ly - 20 / z), (lx - 20 / z, ly - 20 / z)], fill=(40, 120, 80))
                _glow(img, (lx - 160 / z, ly, lx + 160 / z, a[1] - hh), (255, 226, 160), 120, 20); d = ImageDraw.Draw(img)
    return img

def make_kc():
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (50, 50, 100), (240, 150, 100), 1.1)
    _glow(img, (W / 2 - 300, HOR - 260, W / 2 + 300, HOR + 60), (255, 200, 140), 150, 60); d = ImageDraw.Draw(img)
    _ground(d, (90, 86, 84), (50, 46, 46), 0.0)
    d.polygon([proj(W / 2 - 300, 0.5), proj(W / 2 + 300, 0.5), proj(W / 2 + 300, 14), proj(W / 2 - 300, 14)], fill=(64, 62, 66))
    for z in np.arange(1.5, 13, 0.9):   # rails du tramway
        for xx in (-60, 60):
            a = proj(W / 2 + xx, z); b = proj(W / 2 + xx, z + 0.5); d.line((a, b), fill=(150, 140, 130), width=max(1, int(8 / z)))
    for side in (-1, 1):
        for i, z in enumerate(np.arange(1.5, 12, 1.4)):
            q = proj(W / 2 + side * 620, z); s = 1 / z; hb = (900, 1300, 1000, 1500, 1150)[i % 5]
            col = ((150, 70, 50), (170, 90, 60), (130, 60, 46))[i % 3]
            d.rectangle((q[0] - 300 * s, q[1] - hb * s, q[0] + 300 * s, q[1]), fill=col, outline=(60, 30, 24), width=max(1, int(6 * s)))
            for r_ in range(int(hb / 160)):
                for c_ in (-180, -60, 60, 180):
                    lit = (r_ + c_ // 60 + i) % 3 == 0
                    d.rectangle((q[0] + (c_ - 34) * s, q[1] - hb * s + (60 + r_ * 160) * s, q[0] + (c_ + 34) * s, q[1] - hb * s + (140 + r_ * 160) * s), fill=(255, 214, 140) if lit else (60, 50, 60))
            if i % 2 == 0:   # château d'eau sur le toit
                tx, ty = q[0] + side * -120 * s, q[1] - hb * s
                for lx in (-60, 60): d.line((tx + lx * s, ty, tx + lx * 0.6 * s, ty - 160 * s), fill=(40, 30, 30), width=max(1, int(10 * s)))
                d.rectangle((tx - 80 * s, ty - 300 * s, tx + 80 * s, ty - 160 * s), fill=(110, 76, 50), outline=(40, 30, 30), width=max(1, int(5 * s)))
                d.polygon([(tx - 90 * s, ty - 300 * s), (tx, ty - 380 * s), (tx + 90 * s, ty - 300 * s)], fill=(70, 50, 40))
            lp = proj(W / 2 + side * 330, z + 0.7); sl = 1 / (z + 0.7)   # réverbères
            d.line((lp[0], lp[1], lp[0], lp[1] - 520 * sl), fill=(30, 30, 34), width=max(2, int(14 * sl)))
            d.ellipse((lp[0] - 30 * sl, lp[1] - 580 * sl, lp[0] + 30 * sl, lp[1] - 520 * sl), fill=(255, 226, 160))
            _glow(img, (lp[0] - 120 * sl, lp[1] - 680 * sl, lp[0] + 120 * sl, lp[1] - 420 * sl), (255, 210, 140), 110, 16); d = ImageDraw.Draw(img)
    return img

def make_la():
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (110, 70, 140), (255, 170, 90), 1.0)
    d.ellipse((W / 2 - 150, HOR - 330, W / 2 + 150, HOR - 30), fill=(255, 222, 150))
    _glow(img, (W / 2 - 420, HOR - 500, W / 2 + 420, HOR + 80), (255, 200, 120), 170, 70); d = ImageDraw.Draw(img)
    pts = [(0, HOR)] + [(x, HOR - 120 - 90 * math.sin(x / 170) - 40 * math.sin(x / 61)) for x in range(0, W + 20, 20)] + [(W, HOR)]
    d.polygon(pts, fill=(140, 80, 90))
    _ground(d, (200, 150, 100), (130, 90, 60), 0.0)
    d.polygon([proj(W / 2 - 240, 0.5), proj(W / 2 + 240, 0.5), proj(W / 2 + 240, 14), proj(W / 2 - 240, 14)], fill=(90, 80, 80))
    for z in np.arange(2.0, 13, 1.6):
        a = proj(W / 2 - 8, z); b = proj(W / 2 + 8, z + 0.6); d.rectangle((a[0], b[1], b[0], a[1]), fill=(250, 230, 160))
    for side in (-1, 1):   # palmiers
        for z in np.arange(1.5, 13, 1.7):
            q = proj(W / 2 + side * 480, z); s = 1 / z
            top = (q[0] + side * 40 * s, q[1] - 1100 * s)
            d.line((q[0], q[1], top[0], top[1]), fill=(70, 46, 40), width=max(2, int(34 * s)))
            for a_ in range(0, 360, 40):
                ang = math.radians(a_); ex = top[0] + 260 * s * math.cos(ang); ey = top[1] + 120 * s * math.sin(ang) + 80 * s
                d.line((top[0], top[1], (top[0] + ex) / 2, top[1] - 40 * s), fill=(40, 70, 50), width=max(2, int(26 * s)))
                d.line(((top[0] + ex) / 2, top[1] - 40 * s, ex, ey), fill=(40, 70, 50), width=max(2, int(22 * s)))
    return img

def make_wagon():
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, H), fill=(60, 34, 30))
    d.rectangle((0, 0, W, 90), fill=(40, 24, 22))
    return img

def wagon_window(img, d, tg, gold=0.0):
    """grande fenêtre du wagon : nuit (ou aube dorée) + poteaux et arbres qui défilent"""
    x0, y0, x1, y1 = 120, 260, W - 120, 900
    sky0 = mix((8, 12, 34), (120, 80, 140), gold); sky1 = mix((30, 34, 70), (255, 180, 110), gold)
    for y in range(y0, y1, 6): d.rectangle((x0, y, x1, y + 6), fill=mix(sky0, sky1, (y - y0) / (y1 - y0)))
    if gold < 0.5: d.ellipse((780, 330, 860, 410), fill=(240, 240, 220))
    hy = 760
    d.polygon([(x0, hy)] + [(x, hy - 40 - 30 * math.sin((x + tg * 40) / 90)) for x in range(x0, x1 + 1, 20)] + [(x1, hy)], fill=mix((20, 24, 40), (150, 90, 80), gold))
    d.rectangle((x0, hy, x1, y1), fill=mix((14, 16, 26), (120, 90, 60), gold))
    for i in range(6):
        px = x1 - ((tg * 900 + i * 260) % (x1 - x0 + 200)) + 100
        if x0 < px < x1:
            d.line((px, hy + 60, px, y0 + 120), fill=mix((10, 10, 16), (70, 40, 30), gold), width=14)
            d.line((px - 50, y0 + 150, px + 50, y0 + 150), fill=mix((10, 10, 16), (70, 40, 30), gold), width=8)
    d.rectangle((x0 - 30, y0 - 30, x1 + 30, y1 + 30), outline=(120, 80, 50), width=34)
    d.line((W / 2, y0, W / 2, y1), fill=(120, 80, 50), width=24)
    # banquettes
    d.rounded_rectangle((40, 1180, W - 40, 1500), 40, fill=(130, 40, 40), outline=(70, 20, 20), width=8)
    d.rectangle((0, 1500, W, H), fill=(40, 26, 22))
    return d

def make_cinema(mode="dark"):
    lit = mode == "lit"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, H), fill=(14, 8, 14))
    d.rectangle((140, 200, W - 140, 760), fill=(240, 240, 230) if lit else (50, 50, 56))
    for side in (-1, 1):   # rideaux rouges
        x = 0 if side < 0 else W - 170
        for i in range(6): d.rectangle((x + i * 28, 140, x + i * 28 + 26, 900), fill=(150 - (i % 2) * 30, 20, 30))
    d.rectangle((0, 120, W, 170), fill=(130, 18, 28))
    rng = np.random.default_rng(4)
    for row in range(10):   # fauteuils + public de dos
        y = 1000 + row * 92; r = 24 + row * 4
        for xx in np.arange(30 + (row % 2) * 30, W, 2.4 * r):
            d.rounded_rectangle((xx - r, y - r * 0.4, xx + r, y + r * 1.4), int(r * 0.4), fill=(120, 20, 30))
            if rng.random() < (0.95 if lit else 0.5):
                d.ellipse((xx - r * 0.6, y - r * 1.6, xx + r * 0.6, y - r * 0.3), fill=(20, 16, 22))
    return img

def beam(img, a=1.0):
    """faisceau du projecteur depuis le fond de la salle vers l'écran"""
    if a <= 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
    dl.polygon([(W / 2 - 20, H - 60), (W / 2 + 20, H - 60), (W - 140, 760), (140, 760)], fill=(255, 246, 210, int(60 * a)))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(18)))

def screen_glow(img, d, tg, k):
    """images qui défilent sur l'écran : formes de couleur ABSTRAITES (aucun personnage)"""
    if k <= 0: return d
    for i in range(7):
        x = 200 + ((i * 170 + tg * 120) % 700); y = 300 + 300 * abs(math.sin(i * 1.3 + tg * 0.8))
        r = 40 + 30 * math.sin(i + tg)
        col = ((255, 170, 70), (120, 200, 255), (140, 230, 130), (240, 110, 160))[i % 4]
        d.ellipse((x - r, y - r, x + r, y + r), fill=mix((240, 240, 230), col, min(1, k)))
    return d

def beans(d, cx, cy, s):
    """boîte de conserve générique (sans étiquette de marque)"""
    d.rectangle((cx - 70 * s, cy - 90 * s, cx + 70 * s, cy + 90 * s), fill=(170, 176, 186), outline=(90, 96, 110), width=4)
    d.ellipse((cx - 70 * s, cy - 110 * s, cx + 70 * s, cy - 70 * s), fill=(200, 206, 216), outline=(90, 96, 110), width=4)
    d.rectangle((cx - 70 * s, cy - 40 * s, cx + 70 * s, cy + 40 * s), fill=(200, 80, 50))

def bills(d, tg, k, n=14, seed=3):
    """factures / feuilles de dettes qui tombent"""
    if k <= 0: return
    r = np.random.default_rng(seed)
    for i in range(n):
        u = k * 1.2 - i * 0.06
        if u <= 0: continue
        x = r.uniform(80, W - 80) + 40 * math.sin(tg * 2 + i); y = -100 + (u * 900) % (H + 200)
        rt = math.sin(tg * 3 + i) * 0.6
        c, sn = math.cos(rt), math.sin(rt)
        pts = [(x + a * c - b * sn, y + a * sn + b * c) for a, b in ((-60, -80), (60, -80), (60, 80), (-60, 80))]
        d.polygon(pts, fill=(240, 236, 226), outline=(120, 110, 96))
        d.line((x - 30 * c, y - 30 * sn, x + 30 * c, y + 30 * sn), fill=RED2, width=5)

def contract(d, cx, cy, s, k, paid_k=0.0):
    if k <= 0: return
    a = eout(min(1, k / 0.3)); y0 = cy - 300 * s + 60 * (1 - a)
    d.rectangle((cx - 280 * s, y0, cx + 280 * s, y0 + 600 * s), fill=PAPER, outline=(120, 110, 96), width=5)
    text(d, (cx, y0 + 70 * s), "COMMANDE", int(60 * s), INK, BOLD)
    text(d, (cx, y0 + 170 * s), "6 FILMS", int(80 * s), INK, BOLD)
    text(d, (cx, y0 + 290 * s), "11 000 $", int(110 * s), (30, 120, 60), BOLD)
    if paid_k > 0:
        text(d, (cx, y0 + 430 * s), "PAYÉ :", int(56 * s), INK, BOLD)
        text(d, (cx, y0 + 520 * s), "100 $", int(pop(paid_k, 100, 0.3) * s), RED2, BOLD)

def team_leave(img, tg, k, n=4):
    """silhouettes de l'équipe qui s'éloignent au fond (génériques)"""
    if k <= 0: return
    for i in range(n):
        z = 2.4 + 0.3 * i + 2.2 * eout(min(1, k / 2.0)); x, y = proj(W / 2 - 360 + i * 240, z)
        P(img, x, y, 230 / z, run_pose(tg * 6 + i), fixed=True)

def series_banner(d, tg):
    if tg > 4.4 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 4.05) / 0.35)
    y = -150 + 220 * e - 260 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 22", 40, GOLD, MONO)



# =============================================================== ép. 23 (01/12/2026) — Harry Kane « Pas assez athlétique ? » (épisode FOOTBALL de la semaine)
# Décors NOUVEAUX : CENTRE DE FORMATION de l'est de Londres la nuit (grillage, petits buts, plots, mâts de projecteurs, club-house,
# tours de la ville au loin) nuit / éteint / doré ; SALLE DES TROPHÉES VIDE (vitrines éclairées mais vides, poussière, médailles d'argent
# des finales perdues) sombre / dorée ; VIEILLE VILLE BAVAROISE l'hiver (maisons à pignons à redans, deux clochers à bulbes génériques, neige)
# nuit / dorée ; grande scène de cérémonie + BALLON DORÉ générique sur colonne. Réutilisés : route des prêts (panneaux), stade anglais.
# Aucun nom de club, logo, écusson, maillot officiel, ni nom de trophée à l'écran (noms dits à l'oral seulement).
_PLAYER0 = _PL_ORIG          # héros masculin (pas de queue de cheval)
RED2 = (255, 70, 60); SILV = (196, 204, 216)

def make_academy(mode="night"):
    gold = mode == "gold"; dark = mode == "dark"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    if gold: _grad(d, 0, HOR, (90, 70, 140), (255, 170, 100), 1.2)
    else: _grad(d, 0, HOR, (6, 10, 26) if dark else (10, 16, 40), (30, 34, 70) if dark else (46, 56, 104), 1.0); _stars(d, 50, 420, 23)
    rng = np.random.default_rng(5); xs = 0
    while xs < W:   # tours de la ville au loin
        bw = rng.uniform(40, 110); bh = rng.uniform(90, 300) * (1.6 if abs(xs - 700) < 120 else 1)
        col = (20, 24, 46) if not gold else (150, 100, 110)
        d.rectangle((xs, HOR - bh, xs + bw, HOR), fill=col)
        if not dark:
            for yy in np.arange(HOR - bh + 14, HOR - 8, 22):
                for xx in np.arange(xs + 8, xs + bw - 8, 16):
                    if rng.random() < 0.35: d.rectangle((xx, yy, xx + 6, yy + 9), fill=(255, 214, 140) if not gold else (255, 236, 200))
        xs += bw + rng.uniform(6, 30)
    # club-house bas avec fenêtres
    d.rectangle((W - 420, HOR - 120, W - 40, HOR), fill=(40, 44, 60) if not gold else (170, 120, 100))
    d.polygon([(W - 440, HOR - 120), (W - 20, HOR - 120), (W - 60, HOR - 160), (W - 400, HOR - 160)], fill=(30, 32, 44) if not gold else (120, 80, 70))
    for i in range(6): d.rectangle((W - 400 + i * 60, HOR - 90, W - 360 + i * 60, HOR - 50), fill=(255, 210, 130) if not dark else (30, 30, 40))
    # pelouse rayée en perspective
    g0, g1 = ((40, 120, 64), (22, 70, 40)) if not gold else ((150, 160, 70), (90, 110, 50))
    if dark: g0, g1 = (18, 44, 30), (10, 26, 18)
    _ground(d, g0, g1, 0.07)
    for z in (1.2, 3.0, 7.0):   # lignes blanches
        a, b = proj(-200, z), proj(W + 200, z); d.line((a, b), fill=(220, 236, 220) if not dark else (90, 110, 96), width=max(2, int(9 / z)))
    # grillage du fond
    d.rectangle((0, HOR - 170, W, HOR), outline=None)
    for x in range(0, W, 26): d.line((x, HOR - 170, x + 26, HOR), fill=(70, 80, 100) if not gold else (200, 170, 140), width=1)
    for x in range(0, W, 26): d.line((x + 26, HOR - 170, x, HOR), fill=(70, 80, 100) if not gold else (200, 170, 140), width=1)
    d.line((0, HOR - 170, W, HOR - 170), fill=(90, 100, 120), width=5)
    # petits buts et plots
    goal(d, W / 2, HOR + 40, 0.42, (230, 230, 230) if not dark else (110, 110, 120))
    for i, z in enumerate(np.arange(1.4, 6, 0.6)):
        for side in (-1, 1):
            x, y = proj(W / 2 + side * 260, z); s = 1 / z
            d.polygon([(x - 26 * s, y), (x + 26 * s, y), (x, y - 60 * s)], fill=(255, 140, 30) if not dark else (90, 60, 40))
    # mâts de projecteurs
    for px in (70, W - 70):
        d.rectangle((px - 8, 120, px + 8, HOR + 40), fill=(60, 64, 80))
        d.rounded_rectangle((px - 70, 80, px + 70, 160), 10, fill=(44, 48, 62))
        for i in range(4):
            for j in range(2): d.ellipse((px - 60 + i * 32, 92 + j * 34, px - 36 + i * 32, 116 + j * 34), fill=(255, 250, 220) if not dark else (70, 74, 86))
        if not dark: _glow(img, (px - 220, 0, px + 220, 360), (255, 244, 200) if not gold else (255, 220, 150), 120, 40); d = ImageDraw.Draw(img)
    return img

def make_cabinet(mode="dark"):
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HOR + 40), fill=(16, 16, 24) if not gold else (90, 60, 50))
    for x in range(0, W, 90): d.line((x, 0, x, HOR + 40), fill=(22, 22, 32) if not gold else (110, 76, 60), width=3)
    # vitrine : 3 étagères
    x0, x1, y0, y1 = 140, W - 140, 150, HOR + 10
    d.rectangle((x0 - 20, y0 - 20, x1 + 20, y1 + 20), fill=(40, 34, 30) if not gold else (150, 100, 60))
    d.rectangle((x0, y0, x1, y1), fill=(24, 26, 36) if not gold else (255, 220, 160))
    for i in range(3):
        y = y0 + 230 + i * 240
        d.rectangle((x0, y, x1, y + 14), fill=(120, 130, 150) if not gold else (255, 240, 210))
        for j in range(3):   # spots au-dessus de chaque emplacement
            cx = x0 + 120 + j * 220
            _glow(img, (cx - 90, y - 200, cx + 90, y + 10), (220, 230, 255) if not gold else (255, 220, 150), 70 if not gold else 120, 20); d = ImageDraw.Draw(img)
            if not gold: d.ellipse((cx - 60, y - 8, cx + 60, y + 6), outline=(70, 76, 96), width=3)   # trace vide
    d.line((W / 2, y0, W / 2, y1), fill=(70, 80, 100), width=4)
    _ground(d, (40, 34, 40) if not gold else (200, 150, 110), (18, 16, 22) if not gold else (120, 80, 60), 0.0)
    return img

def _bav_house(d, cx, by, w, h, wall, roof, lit):
    d.rectangle((cx - w / 2, by - h, cx + w / 2, by), fill=wall)
    st = 5; sw = w / 2 / st; sh = h * 0.5 / st   # pignon à redans
    pts = []
    for i in range(st):
        pts += [(cx - w / 2 + i * sw, by - h - i * sh), (cx - w / 2 + i * sw, by - h - (i + 1) * sh)]
    pts += [(cx, by - h - st * sh)]
    pts += [(2 * cx - x, y) for x, y in pts[::-1][1:]]
    d.polygon([(cx - w / 2, by - h)] + pts + [(cx + w / 2, by - h)], fill=wall)
    for r_ in range(3):
        for c_ in range(3):
            wx = cx - w * 0.3 + c_ * w * 0.3; wy = by - h * 0.85 + r_ * h * 0.28
            d.rectangle((wx - w * 0.06, wy, wx + w * 0.06, wy + h * 0.14), fill=lit if (r_ + c_) % 2 == 0 else mix(wall, (0, 0, 0), 0.4))

def make_munich(mode="night"):
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    if gold: _grad(d, 0, HOR, (110, 80, 150), (255, 180, 110), 1.1)
    else: _grad(d, 0, HOR, (8, 12, 30), (44, 54, 96), 1.0); _stars(d, 40, 380, 31)
    # deux clochers à bulbes génériques
    tc = (40, 34, 40) if not gold else (150, 100, 90)
    for tx in (W / 2 - 110, W / 2 + 110):
        d.rectangle((tx - 60, HOR - 620, tx + 60, HOR), fill=tc)
        d.ellipse((tx - 74, HOR - 760, tx + 74, HOR - 600), fill=(60, 90, 70) if not gold else (200, 170, 90))
        d.line((tx, HOR - 760, tx, HOR - 820), fill=tc, width=6)
        d.ellipse((tx - 26, HOR - 560, tx + 26, HOR - 508), fill=(255, 220, 150))
    d.rectangle((W / 2 - 170, HOR - 360, W / 2 + 170, HOR), fill=tc)
    wall_cols = [(170, 120, 100), (200, 170, 120), (150, 150, 160), (190, 110, 90)]
    if not gold: wall_cols = [mix(c, (10, 14, 30), 0.55) for c in wall_cols]
    lit = (255, 210, 130) if not gold else (255, 240, 200)
    for i, cx in enumerate(range(-40, W + 120, 170)):
        if abs(cx - W / 2) < 200: continue
        _bav_house(d, cx, HOR, 160, 300 + 60 * (i % 3), wall_cols[i % 4], None, lit)
    # place pavée enneigée
    _ground(d, (200, 206, 220) if not gold else (250, 220, 190), (120, 126, 146) if not gold else (200, 150, 120), 0.0)
    for z in np.arange(1.0, 10, 0.5):
        a, b = proj(-300, z), proj(W + 300, z); d.line((a, b), fill=(170, 176, 196) if not gold else (230, 190, 160), width=1)
    return img

def golden_ball(img, d, cx, cy, r, k, tg):
    """ballon doré générique sur colonne (aucune inscription, aucun logo)"""
    if k <= 0: return d
    a = eout(min(1, k / 0.5)); yy = cy + 260 * (1 - a)
    _glow(img, (cx - r * 1.7, yy - r * 1.7, cx + r * 1.7, yy + r * 1.7), (255, 220, 140), int(150 * a), 30); d = ImageDraw.Draw(img)
    d.polygon([(cx - r * 0.55, yy + r * 0.9), (cx + r * 0.55, yy + r * 0.9), (cx + r * 0.8, yy + r * 2.4), (cx - r * 0.8, yy + r * 2.4)], fill=(200, 150, 50))
    d.ellipse((cx - r, yy - r, cx + r, yy + r), fill=GOLD, outline=(150, 100, 20), width=6)
    rot = tg * 0.8
    for i in range(5):   # coutures de ballon stylisées
        ang = rot + i * 2 * math.pi / 5
        px, py = cx + r * 0.55 * math.cos(ang), yy + r * 0.55 * math.sin(ang)
        d.polygon([(px + r * 0.22 * math.cos(ang + j * 1.2566), py + r * 0.22 * math.sin(ang + j * 1.2566)) for j in range(5)], fill=(220, 160, 40))
    d.ellipse((cx - r * 0.55, yy - r * 0.75, cx - r * 0.1, yy - r * 0.4), fill=(255, 244, 200))
    return d

def boot_gold(d, cx, cy, s, k):
    """chaussure dorée générique (meilleur buteur)"""
    if k <= 0: return
    a = eout(min(1, k / 0.3)); s = s * (0.4 + 0.6 * a)
    d.polygon([(cx - 160 * s, cy + 40 * s), (cx - 150 * s, cy - 90 * s), (cx - 40 * s, cy - 100 * s), (cx + 10 * s, cy - 30 * s), (cx + 170 * s, cy), (cx + 180 * s, cy + 40 * s)], fill=GOLD, outline=(150, 100, 20))
    for i in range(5): d.line((cx - 100 * s + i * 50 * s, cy + 40 * s, cx - 100 * s + i * 50 * s, cy + 62 * s), fill=(150, 100, 20), width=max(3, int(12 * s)))

def net_goal(img, d, tg, k, every=0.55, n=99):
    """tirs qui finissent au fond du filet (stade), un toutes les `every` s"""
    gx, gy = W / 2, HOR + 30; goal(d, gx, gy + 60, 0.7)
    if k <= 0: return 0
    i = min(n, int(k / every)); u = (k - i * every) / every
    if i >= n: return n
    side = (-1, 1)[i % 2]
    tx = gx + side * 200 + 60 * math.sin(i); ty = gy - 120 + 40 * math.cos(i * 1.7)
    bx = lerp(W / 2 + side * -120, tx, eout(min(1, u / 0.5))); by = lerp(FEET - 40, ty, eout(min(1, u / 0.5))) - 120 * math.sin(math.pi * min(1, u / 0.5))
    ball(d, bx, by, lerp(34, 18, min(1, u / 0.5)), WHITE, tg * 14)
    if u > 0.5: burst(d, tx, ty, u - 0.5, 14, 120, GOLD, i)
    return i

def silver_medals(img, d, tg, k, n=4):
    """médailles d'argent des finales perdues qui tombent sur l'étagère"""
    for i in range(n):
        kk = k - i * 0.55
        if kk <= 0: continue
        x = 260 + i * 190; y = lerp(-200, 790, eout(min(1, kk / 0.5)))
        medal(d, x, y, 58, SILV, 1.0)

ACAD_N = make_academy("night"); ACAD_D = make_academy("dark"); ACAD_G = make_academy("gold")
CAB_D = make_cabinet("dark"); CAB_G = make_cabinet("gold")
MUN_N = make_munich("night"); MUN_G = make_munich("gold")
STAGE_N = make_stage("night"); STAGE_G = make_stage("gold"); ROAD = make_road()
STAD_ENG = make_stadium("eng"); STAD_AMAT = make_stadium("amat")
ACADD_ARR = np.asarray(ACAD_D.convert("RGB")).astype(np.float32); ENG_ARR = np.asarray(STAD_ENG.convert("RGB")).astype(np.float32)

def series_banner(d, tg):
    if tg > 4.6 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 4.25) / 0.35)
    y = -150 + 220 * e - 260 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 23", 40, GOLD, MONO)

KID = 175   # taille du héros enfant

# ---------------------------------------------------------------- scènes
def s_hook(img, d, tg, k):
    kr = kM(tg, "renvoye"); ka = kM(tg, "annee"); hit = 0.0
    if ka <= 0:
        img.paste(ACAD_N if kr <= 0 else ACAD_D); d = ImageDraw.Draw(img)
        if kr > 0: rain(d, tg, 0.8)
        x = W / 2 if kr <= 0 else W / 2 - 360 * eout(min(1, kr / 2.0))
        shadow(d, x, FEET, KID); P(img, x, FEET, KID, "sad" if kr > 0 else "stand", facing=-1 if kr > 0 else 1); d = ImageDraw.Draw(img)
        topsh(img); d = ImageDraw.Draw(img)
        series_banner(d, tg)
        sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
        text(d, (W / 2, 380), "PAS ASSEZ", fit("PAS ASSEZ", int(130 * sc), 860), WHITE, BOLD, stroke=8, scol=BG)
        text(d, (W / 2, 530), "ATHLÉTIQUE ?", pop(max(kM(tg, "athl1"), 0.01), fit("ATHLÉTIQUE ?", 130, 920), 0.25, 0.2), ORANGE, BOLD, stroke=10, scol=BG)
        badge(d, 250, 720, "8 ANS", kM(tg, "a8"), GOLD, 105)
        if kr > 0: hit = stamp(img, "RENVOYÉ", (W / 2 + 120, 720), 110, -6, kr, RED2)
        return dict(hit=hit, shake=hit * 0.8)
    # flash-forward : cette année, le ballon doré
    img.paste(STAGE_G); d = ImageDraw.Draw(img)
    rays(img, min(1, ka / 0.4)); d = ImageDraw.Draw(img)
    d = golden_ball(img, d, W / 2, 1060, 150, kM(tg, "ballon1") + 0.4, tg)
    flashes(d, tg, 0.5)
    topsh(img, 0.8); d = ImageDraw.Draw(img)
    series_banner(d, tg)
    TX(d, 300, "CETTE ANNÉE…", 120, WHITE, ka)
    kb = kM(tg, "ballon1")
    if kb > 0: hit = stamp(img, "LE MEILLEUR JOUEUR DE L'ANNÉE", (W / 2, 470), 76, -4, kb, GOLD)
    return dict(hit=hit, flash=0.5 * max(0, 1 - ka / 0.25))

def s_intro(img, d, tg, k):
    img.paste(ACAD_G); d = ImageDraw.Draw(img)
    shadow(d, W / 2, FEET, 245); P(img, W / 2, FEET, 245, "stand"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 300, "L'HISTOIRE VRAIE", 100, WHITE, k)
    TX(d, 430, "D'UN BUTEUR", 110, ORANGE, k - 0.4)
    TX(d, 560, "QU'ON A LAISSÉ PARTIR", 76, AMBER, k - 0.8)
    return dict(hit=0.0)

def s_academie(img, d, tg, k):
    kp = kM(tg, "partir"); ke = kM(tg, "essai1"); hit = 0.0
    if ke <= 0:
        img.paste(ACAD_N if kp <= 0 else ACAD_D); d = ImageDraw.Draw(img)
        if kp <= 0: others(img, tg, 3.4)
        x = W / 2 if kp <= 0 else W / 2 + 380 * eout(min(1, kp / 2.2))
        shadow(d, x, FEET, KID); P(img, x, FEET, KID, run_pose(tg * 7) if kp <= 0 else "sad", facing=1); d = ImageDraw.Draw(img)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        badge(d, W / 2, 330, "8 ANS", kM(tg, "a8b"), GOLD, 110)
        if kp <= 0: TX(d, 520, "CENTRE DE FORMATION", 80, WHITE, kM(tg, "arsenal"))
        ks = kM(tg, "saison")
        if ks > 0 and kp <= 0: TX(d, 640, "UNE SAISON PLUS TARD…", 72, AMBER, ks)
        if kp > 0: hit = stamp(img, "PAS ASSEZ ATHLÉTIQUE", (W / 2, 560), 90, -5, kM(tg, "athl2"), RED2)
        if kp > 0: TX(d, 440, "ON LE LAISSE PARTIR", 82, WHITE, kp)
        return dict(hit=hit, shake=hit * 0.5)
    img.paste(ACAD_D); d = ImageDraw.Draw(img); rain(d, tg, 0.6)
    shadow(d, W / 2, FEET, KID); P(img, W / 2, FEET, KID, "shy"); d = ImageDraw.Draw(img)
    gate(d, min(1, max(0, kM(tg, "rate")) / 0.5))
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 300, "UN ESSAI AILLEURS…", 90, WHITE, ke)
    hit = stamp(img, "RATÉ", (W / 2, 470), 150, -6, kM(tg, "rate"), RED2)
    return dict(hit=hit, shake=hit * 0.6)

def s_essai(img, d, tg, k):
    kb = kM(tg, "brille"); kp = kM(tg, "prend"); hit = 0.0
    img.paste(STAD_AMAT if kp <= 0 else ACAD_G); d = ImageDraw.Draw(img)
    if kp <= 0:
        others(img, tg, 3.0)
        x = lerp(W / 2 - 300, W / 2 + 60, eout(min(1, max(0, k) / 3)))
        shadow(d, x, FEET, KID + 15); P(img, x, FEET, KID + 15, run_pose(tg * 8) if kb <= 0 or kb > 1.2 else "kick"); d = ImageDraw.Draw(img)
        if kb > 0: goal_ball(d, tg, kb, W / 2 + 120, FEET - 30, W / 2 + 60, HOR + 10)
    else:
        confetti(d, kp * 0.5, 0.5)
        shadow(d, W / 2, FEET, KID + 25); P(img, W / 2, FEET, KID + 25, "up"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    badge(d, W / 2, 320, "11 ANS", kM(tg, "a11"), GOLD, 105)
    if kp <= 0:
        TX(d, 500, "UN NOUVEL ESSAI", 90, WHITE, kM(tg, "watford"))
        kc = kM(tg, "contre")
        if kb > 0 and kc <= 0: hit = stamp(img, "IL BRILLE !", (W / 2, 640), 110, -5, kb, GOLD)
        if kc > 0: hit = stamp(img, "…CONTRE CEUX QUI L'AVAIENT RECALÉ", (W / 2, 640), 64, -4, kc, ORANGE)
    else:
        hit = stamp(img, "CETTE FOIS, ILS LE PRENNENT", (W / 2, 520), 80, -4, kp, GOLD)
    return dict(hit=hit)

def s_prets(img, d, tg, k):
    kq = kM(tg, "quatre"); kn = kM(tg, "norwich"); ks = kM(tg, "seul"); hit = 0.0
    img.paste(ROAD); d = ImageDraw.Draw(img)
    labels = ["PRÊT N°1", "PRÊT N°2", "PRÊT N°3", "PRÊT N°4"]
    for i, lb in enumerate(labels):
        z = 4.2 - (k * 1.7) + i * 1.9
        if 1.7 < z < 9: signpost(d, W / 2 + (360 if i % 2 == 0 else -360), z, lb, bg=(150, 60, 50) if i == 2 else (30, 110, 60))
    shadow(d, W / 2, FEET, 230, (30, 30, 40)); P(img, W / 2, FEET, 230, run_pose(tg * 6) if ks <= 0 else "sad"); d = ImageDraw.Draw(img)
    if kn > 0: rain(d, tg, 0.7)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 260, "PRÊTÉ", 150, WHITE, kM(tg, "prete"))
    if kq > 0 and kn <= 0:
        hit = stamp(img, "4 FOIS", (W / 2, 430), 140, -5, kq, ORANGE)
        ka = kM(tg, "a17")
        if ka > 0: TX(d, 590, "À 17 ANS : 3e DIVISION", 76, AMBER, ka)
    if kn > 0:
        TX(d, 420, "UN PRÊT DE PLUS…", 84, AMBER, kn)
        if ks > 0: hit = stamp(img, "0 BUT", (W / 2, 590), 170, -6, ks, RED2)
    return dict(hit=hit, shake=hit * 0.5)

def s_doute(img, d, tg, k):
    km = kM(tg, "moi"); hit = 0.0
    img.paste(ACAD_D); d = ImageDraw.Draw(img); dim(img, 0.35, (6, 8, 24)); d = ImageDraw.Draw(img)
    rain(d, tg, 1.0)
    shadow(d, W / 2, FEET, 250); P(img, W / 2, FEET - 90 / ZF, 250, "kneel"); d = ImageDraw.Draw(img)
    topsh(img); d = ImageDraw.Draw(img)
    TX(d, 280, "IL AURAIT PU SE DIRE…", 84, WHITE, kM(tg, "aurait"))
    kn = kM(tg, "niveau")
    if kn > 0: TX(d, 400, "LE HAUT NIVEAU…", 100, ICE, kn)
    if km > 0: hit = stamp(img, "« PAS POUR MOI »", (W / 2, 560), 120, -6, km, RED2)
    return dict(hit=hit)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); kr = kM(tg, "reponse")
    c = (W / 2, HOR + 80)
    r = eout(max(0, kr) / 1.0) * 2300 if kr > 0 else 0
    img.paste(reveal(ACADD_ARR, ENG_ARR, c, r)); d = ImageDraw.Draw(img)
    rays(img, min(1, max(0, kr) / 0.5)); d = ImageDraw.Draw(img)
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.14, 1.25); d = ImageDraw.Draw(img)
    burst(d, c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    if kr > 0: goal_ball(d, tg, kr, W / 2 + 100, FEET - 40, W / 2 - 180, HOR - 60)
    shadow(d, W / 2, FEET, 255)
    P(img, W / 2, FEET, 255, POSES["sad"] if kb_ < 0 else (POSES["kick"] if 0 < kr < 0.5 else (POSES["up"] if kr > 0 else POSES["shout"]))); d = ImageDraw.Draw(img)
    topsh(img, 0.7); d = ImageDraw.Draw(img)
    hit = max(0, 1 - kk / 0.3) if kk > 0 else 0
    e = eout(kk / 0.22) if kk > 0 else 0
    x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr) / 0.22))
    f1 = fit("ALORS CHAQUE BUT", 120, 960); f2 = pop(kr, fit("SERA SA RÉPONSE !", 120, 980), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0)
        if kb_ > 0: text(d, (x1 + o, 390), "ALORS CHAQUE BUT", f1, cc, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
        if kr > 0: text(d, (x2 - o, 540), "SERA SA RÉPONSE !", f2, cc if cc != WHITE else GOLD, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_buts(img, d, tg, k):
    kb = kM(tg, "b21"); hit = 0.0
    img.paste(STAD_ENG); d = ImageDraw.Draw(img)
    i = net_goal(img, d, tg, kb, 0.42)
    crowd(d, tg, 14, up_all=kb > 0)
    P(img, 170, FEET + 160, 210, "fist" if kb > 0 else run_pose(tg * 6), fixed=True); d = ImageDraw.Draw(img)
    topsh(img, 0.8); d = ImageDraw.Draw(img)
    badge(d, W / 2, 320, "21 ANS", kM(tg, "a21"), GOLD, 105)
    kc = kM(tg, "chance")
    if kc > 0 and kb <= 0: TX(d, 500, "ENFIN SA CHANCE", 100, WHITE, kc)
    if kb > 0:
        counter(d, 520, 0, 21, kb, 1.4, 190, GOLD, suffix=" BUTS")
        TX(d, 680, "EN CHAMPIONNAT", 80, WHITE, kb - 0.3)
    return dict(hit=hit)

def s_records(img, d, tg, k):
    k18 = kM(tg, "y2018"); km = kM(tg, "monde"); k23 = kM(tg, "y2023"); ka = kM(tg, "angleterre"); hit = 0.0
    if k23 <= 0:
        img.paste(STAD_ENG); d = ImageDraw.Draw(img); dim(img, 0.3); d = ImageDraw.Draw(img)
        flashes(d, tg, 0.3)
        boot_gold(d, W / 2, 1120, 1.4, km)
        if km > 0: rays(img, 0.5); d = ImageDraw.Draw(img)
        topsh(img, 0.8); d = ImageDraw.Draw(img)
        TX(d, 290, "2018", 150, WHITE, k18)
        if km > 0: hit = stamp(img, "MEILLEUR BUTEUR DE LA COUPE DU MONDE", (W / 2, 1600), 62, -4, km, GOLD)
        return dict(hit=hit)
    img.paste(STAD_ENG); d = ImageDraw.Draw(img)
    i = net_goal(img, d, tg, k23, 0.25)
    crowd(d, tg, 14, up_all=True)
    topsh(img, 0.8); d = ImageDraw.Draw(img)
    TX(d, 290, "2023", 150, WHITE, k23)
    counter(d, 470, 0, 54, k23, 1.6, 150, GOLD, suffix=" BUTS")
    if ka > 0: hit = stamp(img, "N°1 DE L'HISTOIRE DE SON PAYS", (W / 2, 1600), 70, -4, ka, ORANGE)
    return dict(hit=hit)

def s_trophee(img, d, tg, k):
    kt = kM(tg, "trophee"); kf = kM(tg, "finales"); kr = kM(tg, "repete"); hit = 0.0
    img.paste(CAB_D); d = ImageDraw.Draw(img)
    if kf > 0: silver_medals(img, d, tg, kf, 4)
    shadow(d, W / 2 + 280, FEET + 80, 240, (20, 18, 24)); P(img, W / 2 + 280, FEET + 80, 240, "sad" if kr > 0 else "stand", facing=-1); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 230, "IL LUI MANQUE UNE CHOSE", 80, WHITE, kM(tg, "manque"))
    if kt > 0 and kf <= 0: hit = stamp(img, "0 TROPHÉE", (W / 2, 1600), 150, -5, kt, RED2)
    if kf > 0 and kr <= 0:
        hit = stamp(img, "FINALE PERDUE", (W / 2, 1560), 100, -4, kf, SILV)
        if kM(tg, "encore") > 0: TX(d, 1700, "ENCORE ET ENCORE…", 80, ICE, kM(tg, "encore"))
    if kr > 0: hit = stamp(img, "« IL NE GAGNERA JAMAIS RIEN »", (W / 2, 1600), 78, -5, kr, RED2)
    return dict(hit=hit, shake=hit * 0.4)

def s_bayern(img, d, tg, k):
    kt = kM(tg, "titre"); hit = 0.0
    img.paste(MUN_N if kt <= 0 else MUN_G); d = ImageDraw.Draw(img)
    if kt <= 0: snow(d, tg, 0.8)
    else: confetti(d, kt * 0.6, 0.8); rays(img, 0.4); d = ImageDraw.Draw(img)
    x = W / 2
    shadow(d, x, FEET, 255, (90, 96, 120)); P(img, x, FEET, 255, "up" if kt > 0 else run_pose(tg * 5)); d = ImageDraw.Draw(img)
    if kt > 0: trophy(d, Q(x, FEET - 640)[0], Q(x, FEET - 640)[1], 1.7 * min(1, kt / 0.3) + 0.01)
    topsh(img, 0.8); d = ImageDraw.Draw(img)
    TX(d, 260, "2025", 150, WHITE, kM(tg, "y2025"))
    badge(d, W - 190, 700, "31 ANS", kM(tg, "a31"), GOLD, 100)
    if kM(tg, "bayern") > 0 and kt <= 0: TX(d, 460, "EN ALLEMAGNE", 90, AMBER, kM(tg, "bayern"), x=W / 2 + 90)
    if kt > 0: hit = stamp(img, "ENFIN SON 1er GRAND TITRE !", (W / 2, 450), 84, -4, kt, GOLD)
    return dict(hit=hit, flash=0.4 * max(0, 1 - kt / 0.25) if kt > 0 else 0)

def s_ballon(img, d, tg, k):
    kr = kM(tg, "recoit"); hit = 0.0
    img.paste(STAGE_N if kr <= 0 else STAGE_G); d = ImageDraw.Draw(img)
    if kr > 0: rays(img, 0.6); d = ImageDraw.Draw(img)
    d = golden_ball(img, d, W / 2, 1000, 140, kM(tg, "ballon2"), tg)
    flashes(d, tg, 0.6 if kr > 0 else 0.2)
    if kr > 0: confetti(d, kr * 0.6, 0.8)
    topsh(img, 0.8); d = ImageDraw.Draw(img)
    TX(d, 270, "OCTOBRE 2026", 110, WHITE, kM(tg, "octobre"))
    kl = kM(tg, "londres3")
    if kl > 0 and kr <= 0: TX(d, 410, "À LONDRES…", 110, AMBER, kl)
    if kl > 0 and kr <= 0: TX(d, 530, "LA VILLE QUI L'AVAIT LAISSÉ PARTIR", 56, ICE, kl - 0.3)
    if kr > 0: hit = stamp(img, "LE PLUS GRAND TROPHÉE INDIVIDUEL", (W / 2, 440), 66, -4, kr, GOLD)
    return dict(hit=hit, flash=0.5 * max(0, 1 - kr / 0.25) if kr > 0 else 0)

def s_regard(img, d, tg, k):
    kd = kM(tg, "meilleur_j"); hit = 0.0
    img.paste(ACAD_N if kd <= 0 else ACAD_G); d = ImageDraw.Draw(img)
    if kd > 0: rays(img, 0.4 + 0.5 * min(1, kd / 0.5)); d = ImageDraw.Draw(img); confetti(d, kd * 0.6, 0.8)
    # l'enfant de 8 ans à côté de l'adulte qu'il est devenu
    shadow(d, W / 2 - 220, FEET, KID); P(img, W / 2 - 220, FEET, KID, "stand", facing=1); d = ImageDraw.Draw(img)
    kv = kM(tg, "devenu")
    if kv > 0:
        shadow(d, W / 2 + 150, FEET, 260, (60, 60, 70)); P(img, W / 2 + 150, FEET, 260, "up" if kd > 0 else "stand", facing=-1, alpha=min(1, kv / 0.6)); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 250, "« PAS ASSEZ ATHLÉTIQUE »…", 90, WHITE, kM(tg, "gamin"))
    if kd > 0:
        d.line((120, 250, W - 120, 250), fill=RED2, width=14)
        hit = stamp(img, "MEILLEUR JOUEUR DE L'ANNÉE", (W / 2, 420), 90, -4, kd, GOLD)
    return dict(hit=hit, flash=0.4 * max(0, 1 - kd / 0.25) if kd > 0 else 0)

def duo(img, tg, kc, ka):
    """deux panneaux de choix : CACHE (froid) / ASSUME (doré), celui qu'on prononce s'allume"""
    for x, s_, kk, col in ((318, "CACHE", kc, ICE), (762, "ASSUME", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 200 * p, 88 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(96 * p), 335 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "cache1"); ka = kM(tg, "assume1"); ke = kM(tg, "ecris"); hit = 0.0
    img.paste(CAST); J = _H(img, "choix", k, tg)
    if kc > 0: voice(img, J["head"][0], J["head"][1], tg, 1.0 if ka <= 0 else 0.0)
    topsh(img, 0.9); duo(img, tg, kc, ka); d = ImageDraw.Draw(img)
    text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    kq = kM(tg, "accentq")
    if kq > 0: TX(d, 410, "TON ACCENT, TU LE…", 88, WHITE, kq)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_question(img, d, tg, k):
    img.paste(BOUL); dim(img, 0.6); d = ImageDraw.Draw(img)
    MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0); gx, gy = proj(C + 330, 1.5); PIC(img, gx, gy, HREF / 1.5, 180, "fist", 0, tg)
    return dict(hit=0.0)

def s_you(img, d, tg, k):
    kn = kM(tg, "non"); ka = kM(tg, "avenir"); hit = 0.0
    img.paste(ACAD_N); d = ImageDraw.Draw(img)
    shadow(d, W / 2 + 280, FEET, 262)
    P(img, W / 2 + 280, FEET, 262, blend_pose(POSES["stand"], POSES["point"], eout(max(0, k) / 0.4)), facing=-1)
    dim(img, 0.2); topsh(img); d = ImageDraw.Draw(img)
    text(d, (W / 2, 300), "ET TOI ?", int(150 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    if kn > 0: TX(d, 470, "UN SEUL « NON »…", 96, WHITE, kn)
    if ka > 0: hit = stamp(img, "VA DÉCIDER DE TON AVENIR ?", (W / 2, 630), 84, -4, ka, GOLD)
    return dict(hit=hit)

def s_abonne(img, d, tg, k):
    img.paste(ACAD_D); d = ImageDraw.Draw(img)
    dim(img, 0.5); d = ImageDraw.Draw(img)
    hit = 0.0
    P(img, 200, FEET + 20, 215, "point", fixed=True); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8)
    bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 420 - bh / 2, W / 2 + bw / 2, 420 + bh / 2), int(40 * sc), fill=RED)
    text(d, (W / 2 - bw / 2 + 90 * sc, 420), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 420), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 660, "DEMAIN · ÉPISODE 24", 74, GOLD, kd)
        kc = kM(tg, "recommencer")
        if kc > 0:
            s1 = "IL A DÛ TOUT RECOMMENCER…"
            text(d, (W / 2, 770), typew(s1, kc, 30), fit(s1, 64, 960), WHITE, BOLD, stroke=6, scol=BG)
            ke = kM(tg, "a65")
            s2 = "À 65 ANS"
            if ke > 0: text(d, (W / 2, 880), typew(s2, ke, 20), fit(s2, 90, 960), GOLD, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

SCENES = {"hook": s_hook, "intro": s_intro, "academie": s_academie, "essai": s_essai, "prets": s_prets, "doute": s_doute, "cri": s_cri,
          "buts": s_buts, "records": s_records, "trophee": s_trophee, "bayern": s_bayern, "ballon": s_ballon, "regard": s_regard, "you": s_you,
          "abonne": s_abonne, "question": s_question, "logo": s_logo}

def PATH(typ, k, tg):
    st = SC[typ]
    if typ == "hook":      return _seg(k, [(0, 1.0, 0, 0), (8.0, 1.25, 0, 0)]) + (False,)
    if typ == "intro":     return _seg(k, [(0, 2.2, -200, 0), (1.4, 1.1, 0, 0)]) + (k < 1.4,)
    if typ == "academie":  return _seg(k, [(0, 1.6, -100, 0), (6.0, 1.05, 60, 0)]) + (False,)
    if typ == "essai":     return (1.0, 0.0, 0.0, 0.0, False)
    if typ == "prets":     return (1.0, 0.0, 0.0, 0.0, False)
    if typ == "doute":     return _seg(k, [(0, 1.0, 0, 0), (2.5, 1.4, 0, 0)]) + (False,)
    if typ == "cri":
        r = MK_("reponse") - st
        return _seg(k, [(0, 1.6, 0, 0), (max(0.1, r), 1.6, 0, 0), (r + 1.0, 0.9, 0, 0)]) + (False,)
    if typ in ("buts", "records", "ballon"): return (1.0, 0.0, 0.0, 0.0, False)
    if typ == "trophee":   return _seg(k, [(0, 1.3, 0, 0), (6.0, 1.0, 0, 0)]) + (False,)
    if typ == "bayern":    return _seg(k, [(0, 2.4, -150, 0), (2.6, 1.1, 0, 0)]) + (k < 2.4,)
    if typ == "regard":    return _seg(k, [(0, 1.5, 0, 0), (3.0, 1.0, 0, 0)]) + (False,)
    if typ == "you":       return _seg(k, [(0, 1.35, -150, 0), (2.0, 0.9, 60, 0)]) + (False,)
    return (1.0, 0.0, 0.0, 0.0, False)

def CAMF(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1))
    dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "hook":      return (lerp(1.22, 1.06, u), lerp(40, -30, u) + hh[0], lerp(50, 0, u) + hh[1], lerp(0.06, -0.03, u), -0.03, lerp(-1.5, 0, u))
    if typ == "intro":     return (lerp(1.08, 1.18, u), lerp(-60, 60, u), hh[1], lerp(0.08, -0.05, u), 0.05, 0.0)
    if typ == "academie":  return (lerp(1.06, 1.2, u), lerp(60, -40, u) + hh[0], hh[1], lerp(-0.07, 0.06, u), 0.04, 0.8 * math.sin(tg * 2))
    if typ == "essai":     return (lerp(1.06, 1.18, u), lerp(-70, 50, u) + hh[0], hh[1], lerp(0.06, -0.05, u), 0.03, 0.0)
    if typ == "prets":     return (lerp(1.04, 1.16, u), hh[0] * 2, lerp(0, -40, u), lerp(-0.05, 0.05, u), 0.05, 1.0 * math.sin(tg * 2.2))
    if typ == "doute":     return (lerp(1.22, 1.08, u), lerp(80, -60, u) + hh[0], hh[1], lerp(-0.08, 0.06, u), -0.05, lerp(1.5, 0, u))
    if typ == "cri":
        kb = max(0.0, tg - M("reponse", 99))
        orb = math.sin(min(1, kb / 1.5) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    if typ == "buts":      return (lerp(1.16, 1.04, u), lerp(-40, 40, u) + hh[0], hh[1], lerp(0.05, -0.05, u), 0.03, 0.0)
    if typ == "records":   return (lerp(1.04, 1.16, u), hh[0], lerp(-20, 20, u), lerp(-0.05, 0.05, u), 0.02, 0.0)
    if typ == "trophee":   return (lerp(1.16, 1.04, u), lerp(50, -50, u) + hh[0], hh[1], lerp(0.06, -0.04, u), -0.03, 0.0)
    if typ == "bayern":    return (lerp(1.06, 1.2, u), hh[0], lerp(0, -40, u), lerp(-0.05, 0.05, u), 0.05, 0.0)
    if typ == "ballon":    return (lerp(1.04, 1.18, u), hh[0], lerp(20, -20, u), lerp(0.04, -0.04, u), 0.04, 0.0)
    if typ == "regard":    return (lerp(1.18, 1.06, u), hh[0], lerp(-40, 30, u), lerp(0.08, -0.06, u), 0.05, 0.0)
    if typ == "you":       return (lerp(1.06, 1.16, u), lerp(-60, 30, u) + hh[0], hh[1], lerp(0.06, -0.04, u), 0.0, 0.0)
    return None


# =============================================================== ép. 26 (06/12/2026) — Albert Einstein « Personne ne veut t'embaucher ? »
# Décors NOUVEAUX : vieille ville de ZURICH au crépuscule (lac, Alpes enneigées, clochers génériques, quai pavé, réverbères),
# AMPHITHÉÂTRE d'université (gradins en bois, grand tableau noir griffonné, hautes fenêtres) sombre / doré,
# MANSARDE la nuit (poutres, lucarne sur les toits enneigés, lampe à pétrole, piles de livres) allumée / éteinte,
# BUREAU DES BREVETS (rangées de pupitres en perspective, hautes fenêtres, horloge murale, piles de dossiers) jour / nuit / doré,
# rue à ARCADES de Berne sous la neige avec une tour de l'horloge générique, COSMOS (étoiles, galaxie, orbites, lumière qui se courbe),
# grande SALLE DE CÉRÉMONIE dorée (lustres, estrade, médaille générique sans inscription).
# Aucune marque, aucun logo, aucun portrait ; aucun nom propre ni nom de prix en tampon (oral / sous-titres seulement).
_PLAYER0 = _PL_ORIG
RED2 = (255, 70, 60); BIG = 268; CHALK = (230, 232, 220)

def _roofs(d, base, col, seed, lit=None, n=12, spires=True):
    r = np.random.default_rng(seed); x = -40
    while x < W + 40:
        w_ = r.uniform(80, 150); h_ = r.uniform(120, 260)
        d.rectangle((x, base - h_, x + w_, base), fill=col)
        d.polygon([(x - 8, base - h_), (x + w_ / 2, base - h_ - w_ * 0.75), (x + w_ + 8, base - h_)], fill=mix(col, (0, 0, 0), 0.25))
        if lit:
            for yy in np.arange(base - h_ + 24, base - 30, 46):
                for xx in np.arange(x + 16, x + w_ - 20, 34):
                    if r.random() < 0.45: d.rectangle((xx, yy, xx + 14, yy + 22), fill=lit)
        x += w_ + r.uniform(2, 10)
    if spires:
        for sx, sh in ((300, 560), (760, 640)):
            d.rectangle((sx - 40, base - sh + 160, sx + 40, base), fill=mix(col, (0, 0, 0), 0.1))
            d.polygon([(sx - 48, base - sh + 160), (sx, base - sh - 60), (sx + 48, base - sh + 160)], fill=mix(col, (0, 0, 0), 0.3))
            d.ellipse((sx - 22, base - sh + 190, sx + 22, base - sh + 234), fill=lit if lit else mix(col, (255, 255, 255), 0.2))

def lamppost(img, x, by, h=520, on=True):
    d = ImageDraw.Draw(img)
    d.line((x, by, x, by - h), fill=(20, 22, 30), width=12)
    d.rectangle((x - 26, by - h - 60, x + 26, by - h), fill=(255, 220, 140) if on else (60, 60, 70), outline=(20, 22, 30), width=6)
    if on: _glow(img, (x - 200, by - h - 230, x + 200, by - h + 170), (255, 210, 130), 110, 40)

def make_zurich(mode="dusk"):
    """vieille ville de Zurich : Alpes enneigées, lac, toits pointus et clochers génériques, quai pavé, réverbères"""
    night = mode == "night"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    if night: _grad(d, 0, HOR, (6, 8, 26), (30, 36, 72), 1.0); _stars(d, 70, 420, 26)
    else: _grad(d, 0, HOR, (50, 60, 130), (255, 160, 120), 1.1)
    _mountains(d, (70, 80, 120) if night else (140, 120, 170), (44, 50, 84) if night else (100, 90, 140), snow=(210, 220, 240) if night else (255, 236, 236))
    d.rectangle((0, HOR - 230, W, HOR - 150), fill=(30, 40, 80) if night else (170, 140, 170))
    for i in range(14):
        y = HOR - 220 + i * 5; d.line((40 + i * 30, y, W - 60 - i * 20, y), fill=(60, 70, 120) if night else (255, 200, 170), width=1)
    _roofs(d, HOR, (34, 34, 52) if night else (90, 70, 90), 7, (255, 214, 130), spires=True)
    _ground(d, (80, 76, 84) if not night else (34, 34, 46), (40, 36, 44) if not night else (14, 14, 22), 0.05)
    r = np.random.default_rng(3)
    for z in np.arange(0.7, 10, 0.5):
        a, b = proj(W / 2 - 1400, z), proj(W / 2 + 1400, z)
        d.line((a, b), fill=(60, 56, 66) if not night else (26, 26, 36), width=max(1, int(4 / z)))
    for x in (120, W - 120): lamppost(img, x, FEET - 130, 620, True)
    if not night: _glow(img, (W / 2 - 400, HOR - 400, W / 2 + 400, HOR + 100), (255, 190, 140), 80, 70)
    return img

def make_amphi(mode="dark"):
    """amphithéâtre : grand tableau noir (griffonnages abstraits à la craie), hautes fenêtres en arc, gradins en bois en perspective"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    wall = (60, 46, 40) if not gold else (150, 110, 70)
    d.rectangle((0, 0, W, HOR), fill=wall)
    for x in (70, W - 250):
        d.rectangle((x, 120, x + 180, 560), fill=(20, 30, 60) if not gold else (255, 220, 160))
        d.ellipse((x, 30, x + 180, 210), fill=(20, 30, 60) if not gold else (255, 220, 160))
        d.line((x + 90, 40, x + 90, 560), fill=wall, width=8); d.line((x, 340, x + 180, 340), fill=wall, width=8)
    d.rectangle((280, 180, W - 280, 640), fill=(26, 40, 34), outline=(90, 64, 40), width=16)
    r = np.random.default_rng(12)
    for i in range(9):
        y = 230 + i * 44; x = 320 + r.uniform(0, 60)
        while x < W - 340:
            L = r.uniform(20, 70); d.line((x, y + r.uniform(-6, 6), x + L, y + r.uniform(-6, 6)), fill=CHALK if not gold else (255, 240, 200), width=4)
            x += L + r.uniform(10, 30)
    d.rectangle((0, HOR - 40, W, HOR), fill=(80, 56, 36) if not gold else (170, 120, 70))
    _ground(d, (110, 76, 50) if not gold else (200, 150, 90), (50, 34, 24) if not gold else (120, 80, 50), 0.06)
    for side in (-1, 1):
        for z in (1.3, 1.9, 2.8, 4.2, 6.5):
            a = proj(W / 2 + side * 260, z); b = proj(W / 2 + side * 1500, z); s = 1 / z
            d.rectangle((min(a[0], b[0]), a[1] - 150 * s, max(a[0], b[0]), a[1] - 110 * s), fill=(70, 46, 30) if not gold else (160, 110, 60))
            d.rectangle((min(a[0], b[0]), a[1] - 110 * s, max(a[0], b[0]), a[1]), fill=(46, 30, 20) if not gold else (120, 80, 44))
    if gold: _glow(img, (0, 0, W, 900), (255, 220, 160), 70, 60)
    return img

def make_garret(mode="night"):
    """mansarde : toit en pente, lucarne sur les toits enneigés, table + lampe à pétrole, livres ; dark = lampe éteinte"""
    dark = mode == "dark"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HOR), fill=(54, 40, 36))
    d.polygon([(0, 0), (W, 0), (W, 120), (0, 520)], fill=(40, 28, 24))
    for i in range(5): d.line((i * 260, 0, i * 260 - 60, 520 - i * 80), fill=(30, 20, 16), width=22)
    d.rectangle((560, 260, 900, 640), fill=(14, 20, 48))
    _stars(d, 20, 400, 33)
    d.ellipse((800, 290, 860, 350), fill=(240, 240, 220))
    Wn = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dw = ImageDraw.Draw(Wn)
    _roofs(dw, 640, (26, 30, 50), 9, (255, 210, 120), spires=False)
    for i in range(6): dw.polygon([(560 + i * 60, 560), (600 + i * 60, 540), (640 + i * 60, 560)], fill=(220, 226, 240))
    msk = Image.new("L", (W, H), 0); ImageDraw.Draw(msk).rectangle((560, 260, 900, 640), fill=255)
    img.paste(Wn, (0, 0), Image.composite(Wn.getchannel("A"), Image.new("L", (W, H), 0), msk)); d = ImageDraw.Draw(img)
    d.rectangle((560, 260, 900, 640), outline=(80, 56, 44), width=16); d.line((730, 260, 730, 640), fill=(80, 56, 44), width=10)
    _ground(d, (90, 60, 44), (44, 28, 20), 0.08)
    d.rectangle((60, HOR + 20, 420, HOR + 50), fill=(70, 46, 30)); d.rectangle((80, HOR + 50, 100, HOR + 260), fill=(50, 32, 22)); d.rectangle((380, HOR + 50, 400, HOR + 260), fill=(50, 32, 22))
    for i, (c, h_) in enumerate((((150, 50, 40), 40), ((40, 80, 120), 34), ((160, 130, 60), 46), ((60, 100, 60), 30))):
        y = HOR + 20 - sum(x[1] for x in (((0, 0), 40), ((0, 0), 34), ((0, 0), 46), ((0, 0), 30))[:i + 1])
        d.rectangle((260, y, 400, y + h_ - 4), fill=c)
    d.ellipse((120, HOR - 40, 200, HOR + 20), fill=(110, 80, 40)); d.rectangle((150, HOR - 110, 170, HOR - 40), fill=(255, 230, 160) if not dark else (90, 80, 70))
    if not dark: _glow(img, (-150, HOR - 400, 450, HOR + 250), (255, 200, 120), 160, 60)
    else: dim(img, 0.4, (4, 6, 20))
    return img

def make_patent(mode="day"):
    """bureau des brevets : rangées de pupitres en perspective, hautes fenêtres, horloge murale, dossiers ; night = une lampe ; gold"""
    night = mode == "night"; gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    wall = (150, 140, 120) if not night else (40, 40, 56)
    if gold: wall = (200, 160, 100)
    d.rectangle((0, 0, W, HOR), fill=wall)
    for i, x in enumerate((60, 330, 600, 870)):
        d.rectangle((x, 140, x + 150, 640), fill=(200, 220, 240) if not night else (14, 20, 46))
        if night: _stars(d, 4, 600, 40 + i)
        d.line((x + 75, 140, x + 75, 640), fill=mix(wall, (0, 0, 0), 0.3), width=8); d.line((x, 390, x + 150, 390), fill=mix(wall, (0, 0, 0), 0.3), width=8)
        d.rectangle((x, 140, x + 150, 640), outline=mix(wall, (0, 0, 0), 0.4), width=10)
    d.rectangle((0, HOR - 60, W, HOR), fill=mix(wall, (0, 0, 0), 0.35))
    _ground(d, (120, 100, 80) if not night else (40, 34, 36), (70, 56, 44) if not night else (16, 14, 18), 0.07)
    if gold: _ground(d, (220, 170, 100), (140, 100, 60), 0.07)
    desk = (90, 60, 36) if not night else (40, 28, 20)
    for side in (-1, 1):
        for z in (1.35, 2.0, 3.0, 4.6, 7.0):
            p = proj(W / 2 + side * 420, z); s = 1 / z
            d.polygon([(p[0] - 200 * s, p[1] - 260 * s), (p[0] + 200 * s, p[1] - 300 * s), (p[0] + 200 * s, p[1] - 250 * s), (p[0] - 200 * s, p[1] - 210 * s)], fill=mix(desk, (255, 255, 255), 0.15))
            d.rectangle((p[0] - 190 * s, p[1] - 210 * s, p[0] + 190 * s, p[1] - 150 * s), fill=desk)
            for lx in (-170, 170): d.rectangle((p[0] + lx * s - 10 * s, p[1] - 150 * s, p[0] + lx * s + 10 * s, p[1]), fill=mix(desk, (0, 0, 0), 0.3))
            for j in range(3): d.rectangle((p[0] - 120 * s + j * 6 * s, p[1] - 300 * s - j * 26 * s, p[0] - 20 * s + j * 6 * s, p[1] - 276 * s - j * 26 * s), fill=(230, 220, 190) if not night else (90, 86, 76))
    if night:
        p = proj(W / 2 + 420, 1.35)
        _glow(img, (p[0] - 300, p[1] - 600, p[0] + 300, p[1] - 100), (255, 210, 130), 150, 50)
    return img

def make_bern(mode="night"):
    """rue à arcades de Berne sous la neige : arcades en perspective des deux côtés, tour de l'horloge générique au fond"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (8, 10, 30) if not gold else (120, 90, 140), (40, 44, 80) if not gold else (255, 190, 130), 1.0)
    tx, ty = W / 2, HOR - 40
    d.rectangle((tx - 90, ty - 620, tx + 90, ty), fill=(70, 60, 64) if not gold else (170, 120, 90))
    d.polygon([(tx - 110, ty - 620), (tx, ty - 800), (tx + 110, ty - 620)], fill=(40, 34, 40) if not gold else (120, 70, 50))
    clock(d, tx, ty - 500, 60, 1.9, (255, 220, 150) if not gold else (255, 250, 220))
    stone = (110, 96, 84) if not gold else (210, 160, 110)
    for side in (-1, 1):
        for z in np.arange(1.0, 9.0, 0.8):
            p = proj(W / 2 + side * 520, z); q = proj(W / 2 + side * 520, z + 0.8); s = 1 / z
            d.rectangle((min(p[0], p[0] + side * 700 * s), p[1] - 1100 * s, max(p[0], p[0] + side * 700 * s), p[1] - 520 * s), fill=stone)
            d.rectangle((p[0] - 30 * s, p[1] - 520 * s, p[0] + 30 * s, p[1]), fill=mix(stone, (0, 0, 0), 0.2))
            d.arc((min(p[0], q[0]), p[1] - 620 * s, max(p[0], q[0]), p[1] - 380 * s), 180, 360, fill=mix(stone, (0, 0, 0), 0.3), width=max(2, int(20 * s)))
            for wx in (0.35, 0.65):
                xx = p[0] + side * 700 * s * wx
                d.rectangle((xx - 40 * s, p[1] - 960 * s, xx + 40 * s, p[1] - 820 * s), fill=(255, 210, 130) if not gold else (255, 240, 200))
    _ground(d, (130, 136, 160) if not gold else (250, 230, 200), (60, 64, 90) if not gold else (200, 160, 120), 0.04)
    return img

def make_cosmos(mode="gold"):
    """cosmos : étoiles, galaxie spirale, orbites dorées, lumière qui se courbe autour d'un astre"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), (3, 4, 14, 255)); d = ImageDraw.Draw(img)
    r = np.random.default_rng(77)
    for _ in range(900):
        x, y = r.uniform(0, W), r.uniform(0, H); s_ = r.uniform(0.6, 2.6)
        d.ellipse((x - s_, y - s_, x + s_, y + s_), fill=mix((180, 200, 255), (255, 240, 200), r.uniform(0, 1)))
    G = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dg = ImageDraw.Draw(G)
    for i in range(1400):
        t = r.uniform(0, 4 * math.pi); rr = 18 * t + r.normal(0, 12); arm = (i % 2) * math.pi
        x = 760 + rr * math.cos(t + arm); y = 420 + 0.45 * rr * math.sin(t + arm)
        dg.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(220, 190, 255, 200) if not gold else (255, 220, 160, 220))
    img.alpha_composite(G.filter(ImageFilter.GaussianBlur(2))); d = ImageDraw.Draw(img)
    _glow(img, (640, 360, 880, 480), (255, 240, 220), 200, 30); d = ImageDraw.Draw(img)
    for i in range(4):
        a_ = 300 + i * 140; b_ = 110 + i * 46
        d.ellipse((W / 2 - a_, 1250 - b_, W / 2 + a_, 1250 + b_), outline=(GOLD if gold else (110, 130, 200)) + (255,), width=3)
    d.ellipse((W / 2 - 90, 1160, W / 2 + 90, 1340), fill=(255, 226, 150) if gold else (150, 170, 230))
    _glow(img, (W / 2 - 300, 1000, W / 2 + 300, 1500), (255, 214, 140) if gold else (140, 160, 255), 160, 50)
    return img

def make_ceremony():
    """grande salle de cérémonie dorée : colonnes, lustres, rideaux, estrade, public en silhouettes"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (60, 30, 30), (140, 80, 50), 1.0)
    for x in (40, W - 160):
        d.rectangle((x, 0, x + 120, HOR), fill=(150, 30, 40)); d.line((x + 60, 0, x + 60, HOR), fill=(110, 20, 30), width=10)
    for x in (260, 470, 610, 820):
        d.rectangle((x - 30, 120, x + 30, HOR), fill=(220, 190, 140)); d.rectangle((x - 46, 110, x + 46, 140), fill=(240, 210, 160))
    for cx in (300, 780):
        d.line((cx, 0, cx, 140), fill=(200, 170, 90), width=4)
        for i in range(9):
            a = i * 2 * math.pi / 9; x = cx + 80 * math.cos(a); y = 180 + 26 * math.sin(a)
            d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(255, 240, 190))
        _glow(img, (cx - 220, 60, cx + 220, 320), (255, 220, 150), 110, 40); d = ImageDraw.Draw(img)
    d.rectangle((0, HOR - 80, W, HOR), fill=(120, 30, 34))
    _ground(d, (200, 150, 90), (120, 80, 50), 0.05)
    r = np.random.default_rng(55)
    for _ in range(140):
        z = r.uniform(1.1, 3.0); side = 1 if r.random() < 0.5 else -1
        p = proj(W / 2 + side * r.uniform(380, 1100), z); s = 1 / z
        d.ellipse((p[0] - 36 * s, p[1] - 300 * s, p[0] + 36 * s, p[1] - 228 * s), fill=(30, 18, 16))
        d.rounded_rectangle((p[0] - 56 * s, p[1] - 236 * s, p[0] + 56 * s, p[1]), int(26 * s), fill=(30, 18, 16))
    _glow(img, (0, 0, W, 900), (255, 210, 150), 50, 60)
    return img

def diploma(d, cx, cy, s, k=1.0, gold=False):
    """diplôme roulé + ruban"""
    if k <= 0: return
    s *= eout(min(1, k / 0.3))
    d.rounded_rectangle((cx - 170 * s, cy - 34 * s, cx + 170 * s, cy + 34 * s), int(34 * s), fill=(250, 240, 210) if not gold else (255, 226, 140), outline=(150, 130, 90), width=max(2, int(5 * s)))
    d.ellipse((cx + 140 * s, cy - 34 * s, cx + 200 * s, cy + 34 * s), fill=(230, 214, 176), outline=(150, 130, 90), width=max(2, int(5 * s)))
    d.rectangle((cx - 22 * s, cy - 36 * s, cx + 22 * s, cy + 36 * s), fill=(190, 30, 40))
    d.polygon([(cx - 22 * s, cy + 30 * s), (cx - 46 * s, cy + 110 * s), (cx - 10 * s, cy + 86 * s)], fill=(190, 30, 40))
    d.polygon([(cx + 22 * s, cy + 30 * s), (cx + 46 * s, cy + 110 * s), (cx + 10 * s, cy + 86 * s)], fill=(190, 30, 40))

def letter(d, cx, cy, s, rot, xk=0.0):
    """lettre de candidature (enveloppe) + croix rouge quand refusée"""
    pts = [(-110, -70), (110, -70), (110, 70), (-110, 70)]
    c, sn = math.cos(rot), math.sin(rot)
    def R(x, y): return (cx + (x * c - y * sn) * s, cy + (x * sn + y * c) * s)
    d.polygon([R(*p) for p in pts], fill=(244, 238, 222), outline=(160, 150, 130))
    d.line([R(-110, -70), R(0, 10), R(110, -70)], fill=(160, 150, 130), width=max(2, int(5 * s)))
    if xk > 0:
        u = min(1, xk / 0.15)
        d.line([R(-90, -60), R(lerp(-90, 90, u), lerp(-60, 60, u))], fill=RED2, width=max(3, int(16 * s)))
        if xk > 0.15: d.line([R(90, -60), R(lerp(90, -90, min(1, (xk - 0.15) / 0.15)), lerp(-60, 60, min(1, (xk - 0.15) / 0.15)))], fill=RED2, width=max(3, int(16 * s)))

def sheet(d, cx, cy, s, rot, glow=False):
    """feuille de papier griffonnée (abstrait)"""
    c, sn = math.cos(rot), math.sin(rot)
    def R(x, y): return (cx + (x * c - y * sn) * s, cy + (x * sn + y * c) * s)
    d.polygon([R(-90, -120), R(90, -120), R(90, 120), R(-90, 120)], fill=(255, 236, 170) if glow else (246, 242, 230), outline=(160, 140, 100))
    for i in range(7):
        y = -90 + i * 28; d.line([R(-66, y), R(lerp(10, 66, (i * 37 % 10) / 10), y)], fill=(80, 70, 60) if not glow else (150, 100, 30), width=max(2, int(5 * s)))

FORMULAS = ["E = mc²", "c", "Δt", "v", "λ", "h·ν", "√(1 − v²/c²)", "x²", "t′", "∞"]
def formulas(d, tg, amt=1.0, col=GOLD, seed=4):
    """symboles de physique qui flottent en orbite (pas une marque : notation scientifique générique)"""
    if amt <= 0: return
    r = np.random.default_rng(seed)
    for i in range(12):
        a0 = r.uniform(0, 2 * math.pi); rr = r.uniform(260, 470); sp = r.uniform(0.15, 0.35) * (1 if i % 2 else -1)
        a = a0 + tg * sp; x = W / 2 + rr * math.cos(a); y = 1000 + rr * 0.55 * math.sin(a)
        s = FORMULAS[i % len(FORMULAS)]
        text(d, (x, y), s, int(46 + 20 * (i % 3)), mix(BG, col, min(1, amt)), "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", stroke=3, scol=BG)

def medal(d, cx, cy, r, k=1.0):
    """médaille d'or générique (sans inscription ni portrait)"""
    if k <= 0: return
    r *= eout(min(1, k / 0.35))
    d.polygon([(cx - r * 0.5, cy - r * 2.2), (cx - r * 0.1, cy - r * 0.8), (cx + r * 0.1, cy - r * 0.8), (cx + r * 0.5, cy - r * 2.2)], fill=(30, 60, 140))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GOLD, outline=(160, 110, 20), width=max(2, int(r / 10)))
    d.ellipse((cx - r * 0.72, cy - r * 0.72, cx + r * 0.72, cy + r * 0.72), outline=(255, 240, 180), width=max(2, int(r / 16)))
    for i in range(8):
        a = i * math.pi / 4; d.line((cx + r * 0.25 * math.cos(a), cy + r * 0.25 * math.sin(a), cx + r * 0.55 * math.cos(a), cy + r * 0.55 * math.sin(a)), fill=(255, 240, 180), width=max(2, int(r / 14)))


# =============================================================== ép. 27 (07/12/2026) — Steven Spielberg « Refusé par l'école de tes rêves ? »
# Décors NOUVEAUX : banlieue du DÉSERT de l'Arizona au crépuscule (maisons basses, cactus candélabres, montagnes), CAMPUS d'école de cinéma
# la nuit (façade de briques à arcades, palmiers, GRILLE qui se ferme) / doré, PORT de Long Beach au crépuscule (jetée, grues, palmiers),
# PETITE CHAMBRE la nuit (bobines de film, projecteur éteint) sombre, PLATEAUX DE TOURNAGE (hangars arrondis, projecteurs, clap),
# salle de cinéma (make_cinema) sombre / pleine + faisceau, salle de cérémonie dorée + coupe générique.
# Aucune marque, aucun logo, aucun titre de film, aucun personnage de film, aucun portrait ; aucun nom propre ni nom de prix en tampon.
_PLAYER0 = _PL_ORIG
RED2 = (255, 70, 60); BIG = 268

def _palm(d, x, by, s, lean=1):
    top = (x + lean * 40 * s, by - 1100 * s)
    d.line((x, by, top[0], top[1]), fill=(46, 30, 30), width=max(2, int(34 * s)))
    for a_ in range(0, 360, 40):
        ang = math.radians(a_); ex = top[0] + 260 * s * math.cos(ang); ey = top[1] + 120 * s * math.sin(ang) + 80 * s
        d.line((top[0], top[1], (top[0] + ex) / 2, top[1] - 40 * s), fill=(24, 40, 34), width=max(2, int(26 * s)))
        d.line(((top[0] + ex) / 2, top[1] - 40 * s, ex, ey), fill=(24, 40, 34), width=max(2, int(22 * s)))

def _cactus(d, x, by, s, col):
    w = 40 * s
    d.rounded_rectangle((x - w, by - 520 * s, x + w, by), int(w), fill=col)
    d.rounded_rectangle((x - 150 * s, by - 380 * s, x - 150 * s + 2 * w * 0.8, by - 200 * s), int(w * 0.8), fill=col)
    d.rectangle((x - 150 * s + w * 0.4, by - 240 * s, x - w, by - 200 * s), fill=col)
    d.rounded_rectangle((x + 110 * s, by - 440 * s, x + 110 * s + 2 * w * 0.8, by - 260 * s), int(w * 0.8), fill=col)
    d.rectangle((x + w, by - 300 * s, x + 110 * s + w * 0.4, by - 260 * s), fill=col)

def make_suburb(mode="dusk"):
    """banlieue du désert (Arizona) : montagnes, maisons basses aux fenêtres allumées, cactus candélabres, sable"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (60, 50, 120), (255, 150, 90), 1.1)
    d.ellipse((W / 2 + 120, HOR - 300, W / 2 + 360, HOR - 60), fill=(255, 214, 140))
    _glow(img, (W / 2 - 200, HOR - 500, W, HOR + 60), (255, 180, 110), 120, 70); d = ImageDraw.Draw(img)
    _mountains(d, (150, 90, 120), (100, 60, 90))
    _ground(d, (200, 140, 90), (120, 76, 50), 0.0)
    for i, xw in enumerate((-500, -60, 420, 900, 1400, 1900)):
        z = 3.2 + (i % 2) * 1.1; p = proj(xw, z); s = 1 / z
        w_, h_ = 520 * s, 230 * s
        d.rectangle((p[0] - w_ / 2, p[1] - h_, p[0] + w_ / 2, p[1]), fill=(170, 120, 96))
        d.polygon([(p[0] - w_ / 2 - 30 * s, p[1] - h_), (p[0], p[1] - h_ - 90 * s), (p[0] + w_ / 2 + 30 * s, p[1] - h_)], fill=(90, 50, 50))
        for wx in (-0.3, 0.2):
            d.rectangle((p[0] + w_ * wx, p[1] - h_ * 0.75, p[0] + w_ * wx + 70 * s, p[1] - h_ * 0.35), fill=(255, 214, 130))
    for xw, z in ((-200, 1.6), (W + 260, 1.9), (300, 5.5), (W - 80, 6.5)):
        p = proj(xw, z); _cactus(d, p[0], p[1], 1 / z, (40, 70, 50))
    return img

def make_campus(mode="night"):
    """campus d'école de cinéma : façade de briques à arcades + tour générique, palmiers, pelouse, GRILLE en fer au premier plan"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    if gold: _grad(d, 0, HOR, (120, 80, 140), (255, 190, 120), 1.0)
    else: _grad(d, 0, HOR, (6, 8, 26), (34, 30, 66), 1.0); _stars(d, 60, 420, 27)
    brick = (150, 70, 50) if not gold else (220, 130, 80)
    d.rectangle((W / 2 - 90, HOR - 760, W / 2 + 90, HOR - 300), fill=mix(brick, (0, 0, 0), 0.1))
    d.polygon([(W / 2 - 110, HOR - 760), (W / 2, HOR - 900), (W / 2 + 110, HOR - 760)], fill=mix(brick, (0, 0, 0), 0.35))
    d.rectangle((60, HOR - 360, W - 60, HOR), fill=brick)
    for i in range(7):
        x = 110 + i * 140
        d.rectangle((x, HOR - 230, x + 90, HOR - 20), fill=(20, 16, 30) if not gold else (255, 220, 160))
        d.ellipse((x, HOR - 275, x + 90, HOR - 185), fill=(20, 16, 30) if not gold else (255, 220, 160))
        d.rectangle((x + 10, HOR - 340, x + 80, HOR - 290), fill=(255, 210, 130) if not gold else (255, 236, 190))
    d.rectangle((40, HOR - 380, W - 40, HOR - 356), fill=mix(brick, (255, 255, 255), 0.25))
    _ground(d, (40, 90, 50) if not gold else (120, 160, 80), (14, 40, 24) if not gold else (70, 100, 50), 0.05)
    d.polygon([proj(W / 2 - 160, 0.6), proj(W / 2 + 160, 0.6), proj(W / 2 + 160, 9), proj(W / 2 - 160, 9)], fill=(110, 100, 96) if not gold else (230, 200, 160))
    for side in (-1, 1):
        for z in (1.4, 2.4, 3.8):
            q = proj(W / 2 + side * 560, z); _palm(d, q[0], q[1], 1 / z, side)
    if not gold:
        for x in (150, W - 150): lamppost(img, x, FEET - 60, 560, True)
    if gold: _glow(img, (0, 0, W, 1000), (255, 210, 150), 60, 60)
    return img

def gate(img, k, gold=False):
    """grille en fer qui se ferme (k 0 -> 1) au premier plan"""
    d = ImageDraw.Draw(img); col = (24, 22, 30) if not gold else (120, 90, 40)
    u = eout(min(1, max(0, k)))
    for side in (-1, 1):
        x0 = W / 2 + side * (W / 2) * (1 - u) if side > 0 else W / 2 - (W / 2) * (1 - u)
        x1 = W + 20 if side > 0 else -20
        a, b = min(x0, x1), max(x0, x1)
        d.rectangle((a, 1120, b, 1140), fill=col); d.rectangle((a, 1760, b, 1780), fill=col)
        xx = a
        while xx < b:
            d.line((xx, 1060, xx, 1920), fill=col, width=12)
            d.polygon([(xx - 14, 1070), (xx, 1030), (xx + 14, 1070)], fill=col); xx += 70

def make_longbeach():
    """port de Long Beach au crépuscule : océan, jetée éclairée, grues de port, palmiers"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR - 120, (40, 40, 110), (255, 140, 100), 1.0)
    d.ellipse((140, HOR - 300, 360, HOR - 80), fill=(255, 200, 140))
    for i, x in enumerate((640, 800, 950)):
        y = HOR - 140
        d.line((x, y, x, y - 330), fill=(30, 26, 50), width=14); d.line((x - 30, y - 300, x + 200, y - 300), fill=(30, 26, 50), width=12)
        d.line((x, y - 330, x + 200, y - 300), fill=(30, 26, 50), width=5); d.line((x + 160, y - 300, x + 160, y - 200), fill=(30, 26, 50), width=3)
    d.rectangle((0, HOR - 140, W, HOR), fill=(60, 60, 130))
    for i in range(18):
        y = HOR - 135 + i * 7; d.line((0, y, W, y), fill=mix((90, 80, 160), (255, 170, 120), 0.5 * (1 - i / 18)), width=2)
    d.rectangle((520, HOR - 60, W, HOR - 40), fill=(40, 30, 40))
    for x in range(540, W, 70):
        d.line((x, HOR - 40, x, HOR), fill=(40, 30, 40), width=6); d.ellipse((x - 6, HOR - 80, x + 6, HOR - 68), fill=(255, 220, 150))
    _ground(d, (190, 160, 130), (110, 90, 70), 0.0)
    for side in (-1, 1):
        for z in (1.5, 2.6, 4.2):
            q = proj(W / 2 + side * 520, z); _palm(d, q[0], q[1], 1 / z, side)
    return img

def make_den(mode="dark"):
    """petite chambre la nuit : fenêtre étoilée, étagère de bobines de film, projecteur 8 mm éteint sur une table"""
    lit = mode == "lit"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HOR), fill=(40, 40, 64))
    d.rectangle((620, 220, 940, 620), fill=(10, 14, 40)); _stars(d, 14, 600, 51)
    d.ellipse((840, 260, 900, 320), fill=(235, 235, 220))
    d.rectangle((620, 220, 940, 620), outline=(80, 70, 70), width=14); d.line((780, 220, 780, 620), fill=(80, 70, 70), width=8)
    d.rectangle((80, 300, 440, 320), fill=(80, 56, 40)); d.rectangle((80, 470, 440, 490), fill=(80, 56, 40))
    for row, y in enumerate((300, 470)):
        for i in range(4):
            x = 110 + i * 84; d.ellipse((x, y - 76, x + 74, y - 2), fill=(70, 72, 84), outline=(150, 150, 160), width=4)
            d.ellipse((x + 28, y - 48, x + 46, y - 30), fill=(30, 30, 40))
    _ground(d, (70, 56, 50), (30, 24, 22), 0.07)
    d.rectangle((140, HOR + 40, 520, HOR + 70), fill=(90, 62, 42)); d.rectangle((160, HOR + 70, 180, HOR + 280), fill=(60, 40, 28)); d.rectangle((480, HOR + 70, 500, HOR + 280), fill=(60, 40, 28))
    projector(d, 330, HOR - 20, 1.0, 0)
    if lit: _glow(img, (0, 0, W, 900), (255, 220, 150), 60, 60)
    else: dim(img, 0.35, (4, 6, 20))
    return img

def projector(d, cx, cy, s, tg, on=False):
    """projecteur 8 mm générique : boîtier, 2 bobines qui tournent, objectif"""
    d.rounded_rectangle((cx - 120 * s, cy - 50 * s, cx + 110 * s, cy + 60 * s), int(16 * s), fill=(60, 64, 76), outline=(20, 20, 26), width=max(2, int(5 * s)))
    d.rectangle((cx + 110 * s, cy - 18 * s, cx + 170 * s, cy + 24 * s), fill=(40, 42, 50))
    d.ellipse((cx + 160 * s, cy - 22 * s, cx + 184 * s, cy + 28 * s), fill=(200, 220, 255) if on else (30, 30, 36))
    for bx in (-70, 60):
        c = (cx + bx * s, cy - 120 * s); r = 66 * s
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(90, 92, 104), outline=(20, 20, 26), width=max(2, int(5 * s)))
        for j in range(3):
            a = tg * 4 + j * 2.094
            d.ellipse((c[0] + 0.5 * r * math.cos(a) - 14 * s, c[1] + 0.5 * r * math.sin(a) - 14 * s, c[0] + 0.5 * r * math.cos(a) + 14 * s, c[1] + 0.5 * r * math.sin(a) + 14 * s), fill=(30, 30, 40))
        d.line((c[0], c[1], cx + bx * s * 0.6, cy - 50 * s), fill=(20, 20, 26), width=max(2, int(6 * s)))

def camera8(d, cx, cy, s, k=1.0):
    """petite caméra 8 mm familiale générique (sans marque)"""
    if k <= 0: return
    s *= eout(min(1, k / 0.3))
    d.rounded_rectangle((cx - 70 * s, cy - 50 * s, cx + 70 * s, cy + 50 * s), int(14 * s), fill=(70, 72, 84), outline=(20, 20, 26), width=max(2, int(4 * s)))
    d.rectangle((cx + 70 * s, cy - 24 * s, cx + 130 * s, cy + 24 * s), fill=(30, 30, 38))
    d.ellipse((cx + 118 * s, cy - 28 * s, cx + 142 * s, cy + 28 * s), fill=(150, 190, 255))
    d.rectangle((cx - 30 * s, cy + 50 * s, cx - 6 * s, cy + 130 * s), fill=(40, 40, 48))
    d.ellipse((cx - 50 * s, cy - 76 * s, cx - 20 * s, cy - 46 * s), fill=(255, 60, 60))

def clap(d, cx, cy, s, op=0.0, gold=False):
    """clap de tournage générique, rayures seulement (aucun texte)"""
    base = (30, 30, 34) if not gold else (120, 90, 30); st = (240, 240, 236) if not gold else (255, 230, 150)
    d.rectangle((cx - 140 * s, cy - 40 * s, cx + 140 * s, cy + 140 * s), fill=base, outline=st, width=max(2, int(5 * s)))
    for i in range(3): d.line((cx - 110 * s, cy + (10 + i * 40) * s, cx + 110 * s, cy + (10 + i * 40) * s), fill=st, width=max(2, int(4 * s)))
    a = -op * 0.6; c_, sn = math.cos(a), math.sin(a)
    def R(x, y): return (cx - 140 * s + x * c_ - y * sn, cy - 40 * s + x * sn + y * c_)
    d.polygon([R(0, 0), R(280 * s, 0), R(280 * s, -40 * s), R(0, -40 * s)], fill=base, outline=st)
    for i in range(5):
        x = 20 * s + i * 56 * s; d.polygon([R(x, -2 * s), R(x + 26 * s, -2 * s), R(x + 46 * s, -38 * s), R(x + 20 * s, -38 * s)], fill=st)

def make_lot(mode="night"):
    """plateaux de tournage : hangars au toit arrondi en perspective, portes géantes, projecteurs sur pieds, palmiers"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    if gold: _grad(d, 0, HOR, (120, 70, 120), (255, 180, 100), 1.0)
    else: _grad(d, 0, HOR, (8, 10, 30), (40, 36, 70), 1.0); _stars(d, 50, 400, 61)
    _ground(d, (120, 110, 110) if not gold else (220, 180, 130), (50, 46, 50) if not gold else (150, 110, 80), 0.04)
    wall = (190, 180, 160) if not gold else (250, 220, 170)
    for side in (-1, 1):
        for z in (1.3, 2.2, 3.6, 6.0):
            p = proj(W / 2 + side * 420, z); q = proj(W / 2 + side * 1500, z); s = 1 / z
            a, b = min(p[0], q[0]), max(p[0], q[0])
            d.rectangle((a, p[1] - 900 * s, b, p[1]), fill=mix(wall, (0, 0, 0), 0.15 * (z / 6)))
            d.chord((a, p[1] - 1060 * s, b, p[1] - 740 * s), 180, 360, fill=mix(wall, (0, 0, 0), 0.3))
            d.rectangle((p[0] + side * 80 * s if side > 0 else p[0] - 380 * s, p[1] - 600 * s, p[0] + side * 380 * s if side > 0 else p[0] - 80 * s, p[1]), fill=(60, 56, 60))
    for x in (W / 2 - 200, W / 2 + 200):
        p = proj(x, 4.0)
        d.line((p[0], p[1], p[0], p[1] - 260), fill=(30, 30, 34), width=6)
        d.ellipse((p[0] - 30, p[1] - 300, p[0] + 30, p[1] - 240), fill=(255, 240, 200))
        _glow(img, (p[0] - 160, p[1] - 420, p[0] + 160, p[1] - 120), (255, 230, 170), 110, 30); d = ImageDraw.Draw(img)
    return img

SUB = make_suburb("dusk"); CAMP_N = make_campus("night"); CAMP_G = make_campus("gold"); LB = make_longbeach()
DEN_D = make_den("dark"); LOT_N = make_lot("night"); LOT_G = make_lot("gold")
CIN_D = make_cinema("dark"); CIN_L = make_cinema("lit"); STUD = make_studio(); LA_G = make_la(); CERE = make_ceremony()
DEN_ARR = np.asarray(DEN_D.convert("RGB")).astype(np.float32); CINL_ARR = np.asarray(CIN_L.convert("RGB")).astype(np.float32)
STAD_AMAT = CAMP_N   # fond des scènes question / logo


# =============================================================== ép. 29 (09/12/2026) — Ed Sheeran « Tu pars de rien ? »
# PERSONNAGE ET ANIMATIONS DE L'ARTEFACT « MINDSET 24 COACH » (décision utilisateur du 08/12) : fig() de fig_artifact.py,
# silhouette crème articulée, chaque articulation animée par une suite d'angles en boucle. Nouveaux gestes : guitare (gratte),
# marche avec étui, dort assis dans la rame, chante au micro, bras levés devant la foule.
# Décors NOUVEAUX : petite ville anglaise de campagne (haies, cottages au toit de chaume, clocher générique) au crépuscule,
# rue de Londres la nuit (maisons mitoyennes, petit bar aux vitres chaudes, bus rouge générique sans texte), petite salle de concert sombre,
# RAME DE MÉTRO la nuit (banquettes, barres, tunnel qui défile ; aucun logo ni plan), canapé d'un ami, Los Angeles (ép. 22), grande scène dorée
# + foule et lumières de téléphones. Aucun titre de chanson, nom de maison de disques, logo ni drapeau à l'écran.
from fig_artifact import fig as _FIG, RUN as _RUN, CREAM as _CREAM
GTR = (196, 120, 60); GTR2 = (120, 70, 40); RED2 = (255, 70, 60); BIG_S = 5.2; SML_S = 4.3

O_STAND = dict(d=2, la="15;20;15", ra="-15;-20;-15")
O_GUIT = dict(d=0.42, lean="3", la="-62", le="-28", ra="-28;-42;-28", re="-75", bob="0 0;0 -2;0 0")
O_WALK = dict(d=0.9, lean="6", lt="-25;20;-25", lk="10;40;10", rt="20;-25;20", rk="40;10;40", la="6", le="-10",
              ra="-20;20;-20", re="-30", bob="0 0;0 -3;0 0;0 -3;0 0")
O_SLEEP = dict(d=4, lean="26;30;26", lt="-82", lk="82", rt="-82", rk="82", la="-8", le="-18", ra="-14", re="-20", seat=True)
O_SAD = dict(d=3, lean="18;22;18", lt="-82", lk="82", rt="-82", rk="82", la="-20", le="-40", ra="-25", re="-45", seat=True)
O_SING = dict(d=0.8, lean="-4", la="15;25;15", le="-10", ra="-35", re="-125;-118;-125", bob="0 0;0 -2;0 0")
O_SHOUT = dict(d=0.5, lean="-6", la="165;175;165", ra="195;185;195", bob="0 0;0 -6;0 0")
O_POINT = dict(d=1.2, la="15", ra="-88;-92;-88", re="0")
O_BOW = dict(d=3, lean="0;10;0", la="10", ra="-10")

def FG(img, x, y, s, o, tg, fixed=False, flip=False, guitar=False, case=False, col=_CREAM):
    """personnage de l'artefact posé au sol (x, y = pieds) dans le monde 3D (projeté par Q) ; s = échelle de fig()"""
    if not fixed:
        x, y = Q(x, y); s = s / ZF
        if WALK and not o.get("seat"): o = O_WALK
    o = dict(o, flip=flip)
    hip = y - (30 if o.get("seat") else 38) * s
    _FIG(img, x, hip, s, o, tg, col)
    d = ImageDraw.Draw(img); fl = -1 if flip else 1
    if guitar:   # guitare acoustique générique tenue devant le corps, manche vers l'avant-haut
        bx, by = x + fl * 6 * s, hip - 6 * s
        nx, ny = x + fl * 36 * s, hip - 30 * s
        d.line((bx, by, nx, ny), fill=GTR2, width=max(2, int(3.2 * s)))
        d.rectangle((nx - 3 * s, ny - 3 * s, nx + 3 * s, ny + 3 * s), fill=GTR2)
        d.ellipse((bx - 11 * s, by - 6 * s, bx + 5 * s, by + 10 * s), fill=GTR, outline=GTR2, width=max(1, int(s)))
        d.ellipse((bx - 6 * s, by - 9 * s, bx + 6 * s, by + 3 * s), fill=GTR, outline=GTR2, width=max(1, int(s)))
        d.ellipse((bx - 3 * s, by - 2 * s, bx + 3 * s, by + 4 * s), fill=(40, 26, 20))
    if case:     # étui de guitare porté à la main (bras arrière)
        cx, cy = x - fl * 3 * s, hip + 4 * s
        d.polygon([(cx - 6 * s, cy), (cx + 6 * s, cy), (cx + 8 * s, cy + 30 * s), (cx - 8 * s, cy + 30 * s)], fill=(120, 78, 48), outline=(70, 44, 30))
    return hip

def fshadow(d, x, y, s, fixed=False):
    shadow(d, x, y, s * 30, fixed=fixed)

def _cottage(d, cx, by, w, h, wall, roof, lit):
    d.rectangle((cx - w / 2, by - h, cx + w / 2, by), fill=wall)
    d.polygon([(cx - w / 2 - 14, by - h + 6), (cx - w / 4, by - h - h * 0.55), (cx + w / 4, by - h - h * 0.55), (cx + w / 2 + 14, by - h + 6)], fill=roof)
    d.rectangle((cx - w * 0.36, by - h * 0.62, cx - w * 0.16, by - h * 0.34), fill=lit)
    d.rectangle((cx + w * 0.16, by - h * 0.62, cx + w * 0.36, by - h * 0.34), fill=lit)
    d.rectangle((cx - w * 0.07, by - h * 0.45, cx + w * 0.07, by), fill=mix(wall, (0, 0, 0), 0.5))

def make_village(mode="dusk"):
    """petite ville de campagne anglaise : collines et haies, cottages au toit de chaume, clocher générique, route"""
    night = mode == "night"; gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    if night: _grad(d, 0, HOR - 150, (8, 12, 34), (40, 46, 90), 1.0); _stars(d, 80, 420, 29)
    elif gold: _grad(d, 0, HOR - 150, (110, 100, 170), (255, 200, 130), 1.0)
    else: _grad(d, 0, HOR - 150, (60, 70, 140), (250, 160, 120), 1.1)
    if not night: _glow(img, (W / 2 - 260, HOR - 480, W / 2 + 260, HOR - 120), (255, 210, 150), 120, 70); d = ImageDraw.Draw(img)
    hc = (40, 50, 60) if night else ((140, 150, 90) if gold else (80, 100, 90))
    d.polygon([(-40, HOR - 200), (260, HOR - 330), (560, HOR - 260), (840, HOR - 350), (1140, HOR - 240), (1140, HOR - 120), (-40, HOR - 120)], fill=hc)
    for i in range(6):   # haies
        y = HOR - 260 + i * 26; d.line((0, y + (i % 2) * 10, W, y - 8), fill=mix(hc, (0, 0, 0), 0.3), width=6)
    tc = (40, 38, 50) if night else (150, 130, 120)   # clocher générique carré
    d.rectangle((W / 2 + 150, HOR - 520, W / 2 + 230, HOR - 150), fill=tc)
    for i in range(4): d.rectangle((W / 2 + 150 + i * 22, HOR - 545, W / 2 + 162 + i * 22, HOR - 520), fill=tc)
    lit = (255, 210, 130) if not gold else (255, 236, 190)
    walls = [(236, 226, 206), (220, 206, 186), (240, 232, 214)]
    if night: walls = [mix(c, (10, 14, 30), 0.6) for c in walls]
    roof = (150, 120, 70) if not night else (60, 50, 40)
    for i, cx in enumerate(range(-20, W + 120, 170)):
        if abs(cx - W / 2 - 190) < 90: continue
        _cottage(d, cx, HOR - 110, 150, 120 + 20 * (i % 2), walls[i % 3], roof, lit)
    _ground(d, (90, 110, 80) if not night else (34, 44, 44), (40, 56, 40) if not night else (16, 22, 24), 0.04)
    d.polygon([proj(W / 2 - 200, 0.5), proj(W / 2 + 200, 0.5), proj(W / 2 + 200, 14), proj(W / 2 - 200, 14)], fill=(110, 100, 96) if not night else (44, 44, 52))
    for z in np.arange(1.2, 12, 1.8):
        for side in (-1, 1):
            q = proj(W / 2 + side * 520, z); r = 120 / z
            d.ellipse((q[0] - r, q[1] - 1.6 * r, q[0] + r, q[1] + 0.2 * r), fill=mix(hc, (0, 0, 0), 0.25))
    if night: dim(img, 0.12, (4, 6, 20))
    return img

def _terrace(d, x0, x1, by, h, wall, lit, seed=3):
    r = np.random.default_rng(seed)
    x = x0
    while x < x1:
        w = r.integers(150, 210)
        c = mix(wall, (0, 0, 0), r.uniform(0, 0.25))
        d.rectangle((x, by - h, x + w - 6, by), fill=c)
        d.rectangle((x, by - h - 18, x + w - 6, by - h), fill=mix(c, (0, 0, 0), 0.3))
        for rr in range(3):
            for cc in range(2):
                wx = x + 30 + cc * (w / 2 - 10); wy = by - h + 40 + rr * h / 3.4
                on = r.random() < 0.55
                d.rectangle((wx, wy, wx + 40, wy + 60), fill=lit if on else mix(c, (0, 0, 0), 0.5))
        d.line((x + 10, by - h + h * 0.7, x + w - 16, by - h + h * 0.7), fill=mix(c, (255, 255, 255), 0.15), width=3)
        x += w

def make_london(mode="night"):
    """rue de Londres la nuit : maisons mitoyennes, petit bar aux vitres chaudes (sans enseigne), réverbères, pavés mouillés"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    if gold: _grad(d, 0, HOR, (90, 80, 150), (255, 190, 120), 1.0)
    else: _grad(d, 0, HOR, (6, 10, 28), (40, 36, 70), 1.0); _stars(d, 40, 300, 31)
    for i, x in enumerate(range(-40, W + 80, 120)):   # silhouette lointaine
        hh = 260 + 80 * math.sin(i * 1.7) + (220 if i == 6 else 0)
        d.rectangle((x, HOR - 160 - hh, x + 100, HOR - 160), fill=(24, 26, 48) if not gold else (150, 120, 140))
    lit = (255, 206, 120) if not gold else (255, 236, 200)
    _terrace(d, -20, W / 2 - 160, HOR + 40, 560, (92, 60, 50) if not gold else (190, 130, 100), lit, 5)
    _terrace(d, W / 2 + 160, W + 40, HOR + 40, 600, (84, 62, 56) if not gold else (180, 130, 100), lit, 8)
    # petit bar : grande vitrine chaude au rez-de-chaussée gauche, sans texte
    d.rectangle((60, HOR - 150, 360, HOR + 40), fill=(40, 70, 56))
    d.rectangle((86, HOR - 126, 334, HOR + 10), fill=(255, 190, 100))
    for xx in (150, 210, 270): d.line((xx, HOR - 126, xx, HOR + 10), fill=(60, 44, 30), width=4)
    _glow(img, (40, HOR - 200, 380, HOR + 120), (255, 180, 90), 90, 40); d = ImageDraw.Draw(img)
    _ground(d, (60, 60, 76) if not gold else (170, 150, 140), (22, 22, 32) if not gold else (100, 80, 80), 0.05)
    for z in np.arange(1.0, 9, 0.5):
        a, b = proj(-400, z), proj(W + 400, z); d.line((a, b), fill=(46, 46, 60) if not gold else (150, 130, 124), width=1)
    for z in (1.6, 3.4, 6.5):   # réverbères + reflets
        for side in (-1, 1):
            q = proj(W / 2 + side * 470, z); hl = 900 / z
            d.line((q[0], q[1], q[0], q[1] - hl), fill=(30, 30, 40), width=max(2, int(14 / z)))
            d.ellipse((q[0] - 22 / z, q[1] - hl - 22 / z, q[0] + 22 / z, q[1] - hl + 22 / z), fill=(255, 220, 150))
            _glow(img, (q[0] - 140 / z, q[1] - hl - 140 / z, q[0] + 140 / z, q[1] - hl + 140 / z), (255, 200, 120), 90, 20)
            _glow(img, (q[0] - 60 / z, q[1] + 10, q[0] + 60 / z, q[1] + 260 / z), (255, 190, 110), 50, 16); d = ImageDraw.Draw(img)
    return img

def bus(d, x, y, s):
    """bus rouge à étage générique (sans texte ni numéro)"""
    w, h = 520 * s, 300 * s
    d.rounded_rectangle((x, y - h, x + w, y), int(26 * s), fill=(190, 30, 34))
    for row, yy in enumerate((y - h + 30 * s, y - h + 160 * s)):
        for i in range(5):
            xx = x + 20 * s + i * 100 * s
            d.rectangle((xx, yy, xx + 80 * s, yy + 70 * s), fill=(255, 220, 150) if (i + row) % 3 else (60, 40, 50))
    for wx in (x + 110 * s, x + 410 * s):
        d.ellipse((wx - 34 * s, y - 34 * s, wx + 34 * s, y + 34 * s), fill=(20, 20, 24))

def make_venue(mode="dark"):
    """petite salle de concert : mur de briques, petite estrade, micro, guirlande d'ampoules, quelques tables"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), (18, 12, 14, 255)); d = ImageDraw.Draw(img)
    bc = (70, 34, 30) if not gold else (150, 80, 50)
    for r_ in range(0, HOR + 60, 36):
        off = 0 if (r_ // 36) % 2 else 50
        for x in range(-100 + off, W + 100, 100):
            d.rectangle((x, r_, x + 94, r_ + 30), fill=mix(bc, (0, 0, 0), 0.15 * ((x // 100 + r_ // 36) % 3)))
    for i in range(14):   # guirlande
        x = 40 + i * 76; y = 140 + 40 * math.sin(i / 13 * math.pi)
        d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=(255, 220, 140))
        _glow(img, (x - 50, y - 50, x + 50, y + 50), (255, 200, 120), 60, 14)
    d = ImageDraw.Draw(img)
    d.rectangle((0, HOR - 40, W, HOR + 40), fill=(40, 26, 22))   # estrade
    _ground(d, (54, 36, 30), (14, 10, 10), 0.04)
    if gold: _glow(img, (W / 2 - 360, 100, W / 2 + 360, HOR + 300), (255, 200, 120), 90, 80)
    return img

def mic(d, x, y, s=1.0):
    d.line((x, y, x, y - 420 * s), fill=(30, 30, 34), width=int(8 * s))
    d.line((x - 70 * s, y, x + 70 * s, y), fill=(30, 30, 34), width=int(8 * s))
    d.line((x, y - 420 * s, x - 60 * s, y - 470 * s), fill=(30, 30, 34), width=int(6 * s))
    d.ellipse((x - 80 * s, y - 500 * s, x - 44 * s, y - 456 * s), fill=(80, 80, 90))

def make_tube(mode="night"):
    """intérieur d'une rame de métro générique la nuit : plafond arrondi, banquettes, barres, vitres sur le tunnel noir (aucun logo, aucun plan)"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), (20, 22, 30, 255)); d = ImageDraw.Draw(img)
    wall = (196, 200, 196) if not gold else (230, 210, 170)
    _grad(d, 0, 520, (150, 154, 150), wall, 1.0)
    d.rectangle((0, 520, W, 1060), fill=wall)
    for i in range(3):   # vitres
        x = 70 + i * 340
        d.rounded_rectangle((x, 560, x + 270, 900), 30, fill=(10, 12, 18), outline=(120, 124, 120), width=8)
    d.rectangle((0, 1060, W, 1260), fill=(40, 60, 120) if not gold else (150, 90, 60))   # banquette
    for x in range(0, W, 180): d.line((x, 1060, x, 1260), fill=(30, 44, 90) if not gold else (110, 60, 40), width=4)
    d.rectangle((0, 1250, W, 1300), fill=(30, 30, 36))
    _ground(d, (90, 86, 80), (40, 38, 36), 0.0)
    for x in (30, W - 30): d.line((x, 420, x, H), fill=(210, 214, 220), width=16)
    d.line((0, 470, W, 470), fill=(210, 214, 220), width=12)
    for x in range(60, W, 120): d.ellipse((x - 26, 140, x + 26, 170), fill=(250, 250, 230))
    return img

def tunnel_lights(d, tg, speed=900):
    for i in range(3):
        x0 = 70 + i * 340
        for j in range(4):
            xx = x0 + 270 - ((tg * speed + j * 160 + i * 60) % 340)
            if x0 + 10 < xx < x0 + 260: d.line((xx, 640, xx - 40, 820), fill=(255, 210, 140), width=6)

def make_flat():
    """salon d'un ami la nuit : canapé, lampe, fenêtre sur la ville"""
    img = Image.new("RGBA", (W, H), (24, 20, 30, 255)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HOR + 60), fill=(52, 46, 62))
    d.rectangle((640, 200, 960, 620), fill=(14, 18, 40), outline=(90, 80, 70), width=12)
    for i in range(14):
        x = 660 + (i * 53) % 280; y = 420 + (i * 37) % 180; d.rectangle((x, y, x + 10, y + 14), fill=(255, 210, 130))
    d.line((800, 200, 800, 620), fill=(90, 80, 70), width=8)
    d.rounded_rectangle((90, HOR - 160, 620, HOR + 30), 40, fill=(110, 70, 60))   # canapé
    d.rounded_rectangle((60, HOR - 60, 650, HOR + 80), 30, fill=(130, 84, 70))
    _glow(img, (180, 300, 420, 540), (255, 200, 120), 110, 40); d = ImageDraw.Draw(img)
    d.line((300, 430, 300, HOR - 160), fill=(30, 26, 30), width=8); d.polygon([(250, 430), (350, 430), (320, 360), (280, 360)], fill=(255, 220, 150))
    _ground(d, (70, 50, 46), (24, 18, 18), 0.03)
    return img

def make_arena(mode="gold"):
    """grande scène : faisceaux, écran géant sans image, foule en silhouettes avec lumières de téléphones"""
    img = Image.new("RGBA", (W, H), (8, 8, 20, 255)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (10, 10, 30), (60, 30, 70), 1.0)
    d.rectangle((W / 2 - 330, 220, W / 2 + 330, 600), fill=(255, 190, 110) if mode == "gold" else (60, 60, 90))
    _glow(img, (W / 2 - 500, 80, W / 2 + 500, 760), (255, 190, 110), 120, 70); d = ImageDraw.Draw(img)
    d.rectangle((0, HOR - 60, W, HOR + 20), fill=(30, 24, 30))
    _ground(d, (30, 24, 40), (8, 6, 12), 0.0)
    return img

def beams3(img, tg, a=1.0):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
    for i in range(6):
        ang = math.sin(tg * 0.8 + i) * 0.35; x0 = 120 + i * 168
        x1 = x0 + 1400 * math.sin(ang); dl.polygon([(x0 - 10, 0), (x0 + 10, 0), (x1 + 140, 1500), (x1 - 140, 1500)], fill=(255, 230, 170, int(40 * a)))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(12)))

def crowd_front(d, tg, amt=1.0, phones=1.0):
    r = np.random.default_rng(7)
    for row in range(3):
        y = 1500 + row * 150
        for i in range(14):
            x = -40 + i * 84 + (row % 2) * 40 + r.uniform(-10, 10)
            bob = 10 * math.sin(tg * 6 + i + row) * amt
            c = (14 + row * 6, 12 + row * 6, 20 + row * 6)
            d.ellipse((x - 34, y - 70 + bob, x + 34, y - 2 + bob), fill=c)
            d.rectangle((x - 50, y - 10 + bob, x + 50, y + 200), fill=c)
            if r.random() < 0.45 * phones:
                hx = x + r.uniform(-30, 30); hy = y - 120 + bob - 20 * math.sin(tg * 3 + i)
                d.line((x, y, hx, hy), fill=c, width=16)
                d.rectangle((hx - 9, hy - 16, hx + 9, hy + 4), fill=(255, 250, 220))

def disc(d, cx, cy, r, k, rot=0.0, gold=False):
    if k <= 0: return
    r = r * eout(min(1, k / 0.3))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(20, 20, 24) if not gold else GOLD, outline=(80, 80, 90) if not gold else (255, 236, 180), width=6)
    for q in (0.8, 0.65, 0.5): d.ellipse((cx - r * q, cy - r * q, cx + r * q, cy + r * q), outline=(50, 50, 56) if not gold else (220, 160, 50), width=2)
    d.ellipse((cx - r * 0.3, cy - r * 0.3, cx + r * 0.3, cy + r * 0.3), fill=ORANGE if not gold else (255, 250, 230))
    a = rot; d.line((cx + r * 0.35 * math.cos(a), cy + r * 0.35 * math.sin(a), cx + r * 0.9 * math.cos(a), cy + r * 0.9 * math.sin(a)), fill=(255, 255, 255), width=3)

def bars_chart(d, k, n2=True):
    """classement générique : une barre monte jusqu'à la 2e place"""
    if k <= 0: return
    hs = [520, 440, 380, 320, 260]
    for i, h in enumerate(hs):
        x = 170 + i * 160; u = eout(min(1, max(0, k - i * 0.05) / 0.5))
        hi = (i == 1)
        d.rectangle((x - 50, 1380 - h * u, x + 50, 1380), fill=GOLD if hi else (70, 80, 110))
        text(d, (x, 1420), f"{i + 1}", 46, WHITE if not hi else GOLD, BOLD, stroke=4, scol=BG)


# =============================================================== ép. 30 (10/12/2026) — Harrison Ford « Aucun avenir ? »
# PERSONNAGE DE L'ARTEFACT (fig_artifact.fig via FG) avec de NOUVEAUX gestes : marteau qui frappe, scie qui va-et-vient, plateau de groom,
# lecture d'un livre assis, planche portée sur l'épaule, salut au public. Décors NOUVEAUX : banlieue d'hiver près de Chicago (neige),
# petit théâtre d'université (projecteur), collines de Los Angeles la nuit (ville en grille de lumières), PLATEAU de tournage d'un hall d'hôtel
# (colonnes, lustre, caméra, projecteurs), BUREAU de studio la nuit (stores), ATELIER de menuiserie nuit/doré, CHARPENTE de maison sur une colline
# au soleil couchant, COULOIR d'auditions, boulevard de nuit (voiture ancienne générique), PLATEAU au grand fond étoilé, façade de cinéma
# d'avant-première (ampoules, sans texte). Aucun titre de film, aucun personnage de film, aucun nom de studio, aucun logo, aucun portrait.
from fig_artifact import fig_segments as _FSEG
WOOD = (176, 120, 70); WOOD2 = (120, 78, 44); STEEL = (190, 196, 206)

O_HAMMER = dict(d=0.55, lean="12", la="10", le="-20", ra="-165;-55;-165", re="-25;-5;-25", lt="6", rt="-14", bob="0 0;0 1;0 0")
O_SAW = dict(d=0.6, lean="26", la="-40", le="-40", ra="-70;-40;-70", re="-40;-10;-40", lt="12", rt="-30", rk="20")
O_TRAY = dict(d=1.6, lean="0", la="12;16;12", le="-6", ra="-60", re="-110", bob="0 0;0 -1;0 0")
O_READ = dict(d=3, lean="22", lt="-82", lk="82", rt="-82", rk="82", la="-55", le="-55", ra="-50;-55;-50", re="-60", seat=True)
O_CARRY = dict(d=0.9, lean="6", lt="-25;20;-25", lk="10;40;10", rt="20;-25;20", rk="40;10;40", la="6", le="-10",
               ra="-150", re="-80", bob="0 0;0 -3;0 0;0 -3;0 0")
O_WAVE = dict(d=0.7, lean="-2", la="12", le="-10", ra="-160;-185;-160", re="-15;5;-15", bob="0 0;0 -1;0 0")
O_DOWN = dict(d=3, lean="16;20;16", la="8", le="-5", ra="-6", re="-5")
O_SUIT = dict(O_WALK, ra="-6;6;-6", re="-5")

def _hand(o, t, x, hip, s, flip):
    segs, _ = _FSEG(o, t); fl = -1 if flip else 1
    (ax, ay), (bx, by) = segs[6][0], segs[6][1]
    return (x + fl * bx * s, hip + by * s), (fl * (bx - ax), (by - ay))

def FG2(img, x, y, s, o, tg, fixed=False, flip=False, tool=None, ph=0.0):
    """FG + outil tenu dans la main avant : hammer, saw, tray, book, plank, suit (valise)"""
    if not fixed:
        x, y = Q(x, y); s = s / ZF
        if WALK and not o.get("seat"): o = O_CARRY if tool == "plank" else (O_SUIT if tool == "suit" else O_WALK)
    o = dict(o, flip=flip)
    hip = y - (30 if o.get("seat") else 38) * s
    d = ImageDraw.Draw(img); fl = -1 if flip else 1
    if tool == "suit":
        segs, _ = _FSEG(o, tg); hx, hy = x + fl * segs[6][1][0] * s, hip + segs[6][1][1] * s
        d.rounded_rectangle((hx - 13 * s, hy + 2 * s, hx + 13 * s, hy + 22 * s), int(3 * s), fill=(120, 70, 44), outline=(60, 34, 22), width=max(1, int(s)))
        d.line((hx - 4 * s, hy + 2 * s, hx - 4 * s, hy - 1 * s, hx + 4 * s, hy - 1 * s, hx + 4 * s, hy + 2 * s), fill=(60, 34, 22), width=max(1, int(1.4 * s)))
    _FIG(img, x, hip, s, o, tg, _CREAM)
    d = ImageDraw.Draw(img)
    if tool in (None, "suit"): return hip
    (hx, hy), (vx, vy) = _hand(o, tg, x, hip, s, flip)
    n = math.hypot(vx, vy) + 1e-6; ux, uy = vx / n, vy / n; px, py = -uy, ux
    if tool == "hammer":
        ex, ey = hx + ux * 20 * s, hy + uy * 20 * s
        d.line((hx, hy, ex, ey), fill=WOOD2, width=max(2, int(3 * s)))
        d.line((ex - px * 7 * s, ey - py * 7 * s, ex + px * 7 * s, ey + py * 7 * s), fill=STEEL, width=max(3, int(5 * s)))
    elif tool == "saw":
        ex, ey = hx + ux * 34 * s, hy + uy * 34 * s
        d.polygon([(hx, hy), (ex, ey), (ex + px * 6 * s, ey + py * 6 * s), (hx + px * 10 * s, hy + py * 10 * s)], fill=STEEL, outline=(120, 126, 136))
        d.rectangle((hx - 4 * s, hy - 4 * s, hx + 4 * s, hy + 4 * s), fill=WOOD2)
    elif tool == "tray":
        d.ellipse((hx - 16 * s, hy - 4 * s, hx + 16 * s, hy + 2 * s), fill=(220, 220, 228), outline=(140, 140, 150))
        d.rectangle((hx - 3 * s, hy - 14 * s, hx + 3 * s, hy - 3 * s), fill=(230, 236, 255))
        d.polygon([(hx + 6 * s, hy - 3 * s), (hx + 12 * s, hy - 3 * s), (hx + 10 * s, hy - 10 * s), (hx + 8 * s, hy - 10 * s)], fill=(250, 200, 120))
    elif tool == "book":
        d.polygon([(hx - 12 * s, hy - 8 * s), (hx, hy - 4 * s), (hx, hy + 6 * s), (hx - 12 * s, hy + 2 * s)], fill=(240, 232, 210), outline=(120, 90, 60))
        d.polygon([(hx, hy - 4 * s), (hx + 12 * s, hy - 8 * s), (hx + 12 * s, hy + 2 * s), (hx, hy + 6 * s)], fill=(250, 244, 226), outline=(120, 90, 60))
    elif tool == "plank":
        sx, sy = x + fl * 2 * s, hip - 33 * s
        d.line((sx - fl * 40 * s, sy + 6 * s, sx + fl * 40 * s, sy - 8 * s), fill=WOOD, width=max(3, int(6 * s)))
    return hip

def _midwest(mode="dusk"):
    """banlieue d'hiver près de Chicago : ciel gris-rose, maisons à étage et porches, arbres nus, neige au sol"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    night = mode == "night"
    if night: _grad(d, 0, HOR, (10, 14, 34), (50, 56, 90), 1.0); _stars(d, 40, 400, 17)
    else: _grad(d, 0, HOR, (90, 100, 140), (240, 176, 160), 1.0)
    for i, x in enumerate(range(-40, W + 200, 230)):
        by = HOR - 40; w_, h_ = 200, 190 + 30 * (i % 2)
        wall = ((214, 200, 186), (180, 190, 200), (200, 170, 150))[i % 3]
        if night: wall = mix(wall, (12, 16, 34), 0.55)
        d.rectangle((x, by - h_, x + w_, by), fill=wall)
        d.polygon([(x - 14, by - h_), (x + w_ / 2, by - h_ - 100), (x + w_ + 14, by - h_)], fill=(70, 60, 70))
        d.polygon([(x - 6, by - h_ - 4), (x + w_ / 2, by - h_ - 96), (x + w_ + 6, by - h_ - 4), (x + w_ / 2, by - h_ - 80)], fill=(244, 246, 252))
        for wx, wy in ((x + 30, by - h_ + 30), (x + 130, by - h_ + 30), (x + 30, by - 90)):
            d.rectangle((wx, wy, wx + 44, wy + 54), fill=(255, 206, 130))
        d.rectangle((x + 110, by - 90, x + w_ - 10, by - 80), fill=(240, 240, 246))
    r = np.random.default_rng(12)
    for _ in range(9):   # arbres nus
        x = r.uniform(0, W); by = HOR - 30; h_ = r.uniform(280, 420); c = (50, 44, 50)
        d.line((x, by, x, by - h_), fill=c, width=10)
        for j in range(7):
            yy = by - h_ * (0.4 + 0.08 * j); L = 60 + 10 * j; sd = 1 if j % 2 else -1
            d.line((x, yy, x + sd * L, yy - L * 0.7), fill=c, width=4)
    _ground(d, (226, 232, 244), (170, 182, 210), 0.03)
    d.polygon([proj(W / 2 - 180, 0.5), proj(W / 2 + 180, 0.5), proj(W / 2 + 180, 14), proj(W / 2 - 180, 14)], fill=(150, 156, 172))
    if night: dim(img, 0.15, (4, 6, 20))
    return img

def _stage(mode="dark"):
    """petit théâtre d'université : murs noirs, plancher, rideaux rouges, projecteur, rangées de fauteuils vides au premier plan"""
    lit = mode == "lit"
    img = Image.new("RGBA", (W, H), (10, 8, 12, 255)); d = ImageDraw.Draw(img)
    for side in (-1, 1):
        x = 0 if side < 0 else W - 200
        for i in range(7): d.rectangle((x + i * 29, 0, x + i * 29 + 27, HOR + 40), fill=(140 - (i % 2) * 30, 22, 30))
    d.rectangle((0, 0, W, 110), fill=(120, 18, 26))
    _ground(d, (120, 80, 50), (50, 32, 20), 0.05)
    for z in np.arange(1.0, 8, 0.45):
        a, b = proj(-200, z), proj(W + 200, z); d.line((a, b), fill=(90, 58, 36), width=2)
    if lit:
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
        dl.polygon([(W / 2 - 40, 0), (W / 2 + 40, 0), (W / 2 + 330, FEET + 60), (W / 2 - 330, FEET + 60)], fill=(255, 240, 200, 70))
        img.alpha_composite(L.filter(ImageFilter.GaussianBlur(16))); d = ImageDraw.Draw(img)
        d.ellipse((W / 2 - 330, FEET - 40, W / 2 + 330, FEET + 100), fill=(200, 160, 110))
    for row in range(3):   # fauteuils vides
        y = 1650 + row * 110; r = 46 + row * 8
        for xx in np.arange(20 + (row % 2) * 40, W, 2.3 * r):
            d.rounded_rectangle((xx - r, y - r * 0.5, xx + r, y + r * 1.5), int(r * 0.4), fill=(70 + row * 10, 16, 24))
    return img

def _hills(mode="night"):
    """collines de Los Angeles la nuit : la ville en grille de lumières jusqu'à l'horizon, route en lacets, palmiers"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    if gold: _grad(d, 0, HOR - 200, (90, 60, 130), (255, 170, 100), 1.0)
    else: _grad(d, 0, HOR - 200, (8, 8, 30), (70, 40, 90), 1.0); _stars(d, 60, 400, 33)
    d.rectangle((0, HOR - 200, W, HOR + 40), fill=(20, 18, 40) if not gold else (150, 100, 110))
    r = np.random.default_rng(21)
    for zi in range(26):
        y = HOR - 196 + (zi ** 1.6) * 0.9
        for _ in range(int(40 + zi * 4)):
            x = r.uniform(0, W); c = (255, 210, 130) if r.random() < 0.7 else (240, 240, 255)
            s = 1 + zi * 0.08; d.ellipse((x - s, y - s, x + s, y + s), fill=c)
    _glow(img, (0, HOR - 260, W, HOR + 60), (255, 170, 90), 60, 40); d = ImageDraw.Draw(img)
    d.polygon([(-40, HOR + 40)] + [(x, HOR + 10 - 120 * math.sin(x / 260) ** 2) for x in range(-40, W + 60, 30)] + [(W + 40, HOR + 40)], fill=(16, 14, 26) if not gold else (110, 70, 70))
    _ground(d, (36, 30, 40) if not gold else (170, 120, 90), (12, 10, 16) if not gold else (110, 70, 50), 0.0)
    d.polygon([proj(W / 2 - 200, 0.5), proj(W / 2 + 200, 0.5), proj(W / 2 + 200, 14), proj(W / 2 - 200, 14)], fill=(30, 28, 36) if not gold else (120, 96, 90))
    for z in np.arange(2.0, 13, 1.6):
        a = proj(W / 2 - 6, z); b = proj(W / 2 + 6, z + 0.6); d.rectangle((a[0], b[1], b[0], a[1]), fill=(230, 210, 150))
    for side in (-1, 1):
        for z in (1.4, 2.5, 4.0):
            q = proj(W / 2 + side * 540, z); _palm(d, q[0], q[1], 1 / z, side)
    return img

def _lobby():
    """PLATEAU de tournage d'un hall d'hôtel : sol en damier, colonnes, comptoir, lustre ; bords du décor, caméra, projecteurs, câbles"""
    img = Image.new("RGBA", (W, H), (14, 12, 16, 255)); d = ImageDraw.Draw(img)
    d.rectangle((120, 80, W - 120, HOR), fill=(150, 110, 80))
    for x in (230, 450, 630, 850):
        d.rectangle((x - 34, 140, x + 34, HOR), fill=(236, 226, 206)); d.rectangle((x - 50, 130, x + 50, 160), fill=(250, 240, 220))
    d.rectangle((360, HOR - 210, 720, HOR), fill=(110, 60, 40)); d.rectangle((350, HOR - 224, 730, HOR - 206), fill=(200, 160, 90))
    for i in range(12):
        a = i * 2 * math.pi / 12; x = W / 2 + 90 * math.cos(a); y = 220 + 24 * math.sin(a)
        d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(255, 240, 190))
    d.line((W / 2, 80, W / 2, 200), fill=(200, 170, 90), width=4)
    _glow(img, (W / 2 - 260, 100, W / 2 + 260, 360), (255, 220, 150), 110, 40); d = ImageDraw.Draw(img)
    y = HOR; bh = 30.0; j = 0
    while y < H:   # damier en perspective
        z = (FEET - HOR) / max(1, (y - HOR + 1)); cw = 140 / max(0.4, z)
        for i, x in enumerate(np.arange(W / 2 - 20 * cw, W / 2 + 20 * cw, cw)):
            d.rectangle((x, y, x + cw, y + bh + 1), fill=(220, 214, 200) if (i + j) % 2 else (50, 46, 50))
        y += bh; bh *= 1.18; j += 1
    for x in (0, W - 120):   # dos des panneaux du décor
        d.rectangle((x, 0, x + 120, H), fill=(60, 48, 36))
        for yy in range(60, H, 260): d.line((x, yy, x + 120, yy + 120), fill=(90, 70, 50), width=8)
    for x in (60, W - 60):   # projecteurs sur pieds
        d.line((x, 1500, x, 760), fill=(30, 30, 34), width=10)
        d.rectangle((x - 60, 700, x + 60, 790), fill=(40, 40, 46)); d.ellipse((x - 44, 710, x + 44, 780), fill=(255, 246, 210))
        _glow(img, (x - 200, 600, x + 200, 900), (255, 240, 200), 90, 30); d = ImageDraw.Draw(img)
    return img

def _cine_cam(d, cx, cy, s=1.0):
    """caméra de cinéma générique sur trépied (aucune marque)"""
    for dx in (-90, 0, 90): d.line((cx, cy, cx + dx * s, cy + 300 * s), fill=(30, 30, 34), width=int(8 * s))
    d.rounded_rectangle((cx - 110 * s, cy - 120 * s, cx + 70 * s, cy), int(14 * s), fill=(40, 40, 48))
    d.rectangle((cx + 70 * s, cy - 90 * s, cx + 150 * s, cy - 30 * s), fill=(24, 24, 30))
    for bx in (-70, 10):
        d.ellipse((cx + (bx - 46) * s, cy - 220 * s, cx + (bx + 46) * s, cy - 128 * s), fill=(54, 54, 62), outline=(20, 20, 24), width=int(4 * s))

def _office(mode="night"):
    """bureau de studio la nuit : boiseries, grande fenêtre à stores (rayures de lumière), bureau massif, lampe, fauteuil vide"""
    img = Image.new("RGBA", (W, H), (20, 14, 14, 255)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HOR + 40), fill=(60, 36, 28))
    for x in range(0, W, 120): d.line((x, 0, x, HOR + 40), fill=(46, 26, 20), width=6)
    d.rectangle((300, 140, 780, 620), fill=(16, 20, 44))
    for i in range(20):
        x = 320 + (i * 47) % 440; y = 400 + (i * 29) % 200; d.rectangle((x, y, x + 12, y + 16), fill=(255, 210, 130))
    for y in range(150, 620, 26): d.rectangle((300, y, 780, y + 12), fill=(150, 130, 100))
    d.rectangle((300, 140, 780, 620), outline=(90, 60, 40), width=14)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
    for i in range(8):
        y0 = 160 + i * 56; dl.polygon([(300, y0), (780, y0), (W + 300, y0 + 1300), (-100, y0 + 1300)], fill=(255, 220, 160, 16))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(6))); d = ImageDraw.Draw(img)
    _ground(d, (70, 40, 34), (20, 12, 10), 0.03)
    d.rounded_rectangle((420, HOR - 260, 660, HOR - 40), 30, fill=(30, 20, 20))   # fauteuil
    d.rectangle((200, HOR - 60, 880, HOR + 30), fill=(90, 52, 34)); d.rectangle((220, HOR + 30, 860, HOR + 240), fill=(70, 40, 26))
    d.line((760, HOR - 60, 760, HOR - 200), fill=(30, 30, 30), width=8); d.polygon([(700, HOR - 200), (820, HOR - 200), (790, HOR - 250), (730, HOR - 250)], fill=(40, 120, 80))
    _glow(img, (620, HOR - 260, 900, HOR - 20), (255, 220, 150), 120, 30)
    return img

def _shop(mode="night"):
    """atelier de menuiserie : murs de planches, panneau à outils (silhouettes), établis en perspective, ampoules, sciure ; doré = soleil par la fenêtre"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), (24, 16, 12, 255)); d = ImageDraw.Draw(img)
    wall = (110, 72, 44) if not gold else (190, 130, 80)
    for i, x in enumerate(range(0, W, 90)):
        d.rectangle((x, 0, x + 86, HOR + 40), fill=mix(wall, (0, 0, 0), 0.1 * (i % 3)))
    d.rectangle((640, 160, 960, 480), fill=(14, 18, 40) if not gold else (255, 210, 140), outline=(70, 46, 30), width=14)
    d.line((800, 160, 800, 480), fill=(70, 46, 30), width=8)
    if gold:
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
        dl.polygon([(640, 160), (960, 160), (700, FEET + 100), (60, FEET + 100)], fill=(255, 220, 150, 50))
        img.alpha_composite(L.filter(ImageFilter.GaussianBlur(20))); d = ImageDraw.Draw(img)
    d.rectangle((90, 180, 520, 520), fill=(150, 120, 90) if not gold else (220, 180, 130))   # panneau à outils
    for i in range(6):
        for j in range(4): d.ellipse((110 + i * 70, 200 + j * 80, 116 + i * 70, 206 + j * 80), fill=(90, 70, 50))
    tc = (50, 46, 50)
    d.line((140, 240, 140, 380), fill=tc, width=10); d.rectangle((120, 230, 160, 252), fill=tc)            # marteau
    d.polygon([(220, 230), (330, 230), (330, 260), (240, 330)], fill=tc)                                     # scie
    d.line((380, 240, 380, 400), fill=tc, width=8); d.line((440, 240, 470, 400), fill=tc, width=8)          # tournevis / ciseau
    d.rectangle((180, 420, 470, 440), fill=tc)                                                               # règle
    _ground(d, (150, 110, 70) if not gold else (230, 180, 120), (70, 48, 30) if not gold else (150, 100, 60), 0.04)
    for z in (1.7, 3.0):
        for xw in (-180, W + 180):
            a = proj(xw - 220, z); b = proj(xw + 220, z); hh = 320 / z
            d.rectangle((a[0], a[1] - hh - 30 / z, b[0], a[1] - hh), fill=WOOD)
            d.line((a[0] + 16 / z, a[1] - hh, a[0] + 16 / z, a[1]), fill=WOOD2, width=max(2, int(14 / z)))
            d.line((b[0] - 16 / z, b[1] - hh, b[0] - 16 / z, b[1]), fill=WOOD2, width=max(2, int(14 / z)))
            for k_ in range(3): d.rectangle((a[0] + 30 / z, a[1] - hh - (60 + 26 * k_) / z, b[0] - 40 / z - 20 * k_ / z, a[1] - hh - (36 + 26 * k_) / z), fill=mix(WOOD, (255, 230, 180), 0.2 * k_))
    for x in (280, 560, 840):
        d.line((x, 0, x, 120), fill=(30, 30, 30), width=3); d.ellipse((x - 16, 116, x + 16, 148), fill=(255, 224, 150))
        _glow(img, (x - 150, 40, x + 150, 300), (255, 200, 120), 100, 30); d = ImageDraw.Draw(img)
    r = np.random.default_rng(3)
    for _ in range(160):
        x, y = r.uniform(0, W), r.uniform(HOR + 40, H); s = r.uniform(1, 4); d.ellipse((x - s, y - s, x + s, y + s), fill=(230, 190, 130))
    if not gold: dim(img, 0.1, (6, 6, 20))
    return img

def _frame(mode="gold"):
    """charpente en bois d'une maison sur une colline au soleil couchant : montants, solives, échelle, tréteaux"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (110, 70, 140), (255, 176, 100), 1.0)
    d.ellipse((120, HOR - 330, 380, HOR - 70), fill=(255, 220, 150))
    _glow(img, (0, HOR - 500, 600, HOR + 60), (255, 190, 120), 150, 70); d = ImageDraw.Draw(img)
    d.polygon([(-40, HOR)] + [(x, HOR - 80 - 60 * math.sin(x / 210)) for x in range(-40, W + 60, 30)] + [(W + 40, HOR)], fill=(150, 90, 90))
    _ground(d, (190, 150, 100), (120, 86, 56), 0.0)
    return img

def frame_build(d, k, cx=W / 2 + 160, by=HOR + 160, s=1.0):
    """la charpente se monte montant par montant (k 0 -> 1)"""
    n = 9; w_ = 640 * s; h_ = 420 * s; c = (150, 96, 54)
    for i in range(n):
        u = min(1, max(0, k * n - i))
        if u <= 0: break
        x = cx - w_ / 2 + i * w_ / (n - 1)
        d.line((x, by, x, by - h_ * eout(u)), fill=c, width=int(14 * s))
    if k > 0.6:
        u = min(1, (k - 0.6) / 0.4)
        d.line((cx - w_ / 2, by - h_, cx - w_ / 2 + w_ * u, by - h_), fill=c, width=int(16 * s))
        d.line((cx - w_ / 2, by - h_, cx - w_ / 2 + w_ / 2 * u, by - h_ - 220 * s * u), fill=c, width=int(14 * s))
        d.line((cx + w_ / 2, by - h_, cx + w_ / 2 - w_ / 2 * u, by - h_ - 220 * s * u), fill=c, width=int(14 * s))
    d.line((cx - w_ / 2 - 30, by, cx + w_ / 2 + 30, by), fill=c, width=int(18 * s))

def _hall():
    """couloir d'auditions : murs clairs, portes en perspective, chaises le long du mur, silhouettes qui attendent, néons"""
    img = Image.new("RGBA", (W, H), (30, 30, 36, 255)); d = ImageDraw.Draw(img)
    vx, vy = W / 2, HOR - 120
    d.polygon([(0, 0), (W, 0), (vx + 120, vy - 140), (vx - 120, vy - 140)], fill=(200, 200, 190))
    d.polygon([(0, 0), (vx - 120, vy - 140), (vx - 120, vy + 100), (0, H)], fill=(170, 172, 160))
    d.polygon([(W, 0), (vx + 120, vy - 140), (vx + 120, vy + 100), (W, H)], fill=(160, 162, 152))
    d.rectangle((vx - 120, vy - 140, vx + 120, vy + 100), fill=(120, 90, 60))
    d.polygon([(0, H), (vx - 120, vy + 100), (vx + 120, vy + 100), (W, H)], fill=(90, 84, 80))
    for i in range(4):   # portes sur le mur droit + gauche
        u0 = 0.18 + i * 0.2; u1 = u0 + 0.09
        for side in (-1, 1):
            def P_(u, v): xa = lerp(0 if side < 0 else W, vx + side * 120, u); ya_top = lerp(0, vy - 140, u); ya_bot = lerp(H, vy + 100, u); return (xa, lerp(ya_top, ya_bot, v))
            d.polygon([P_(u0, 0.35), P_(u1, 0.35), P_(u1, 0.98), P_(u0, 0.98)], fill=(110, 70, 46))
            d.ellipse((P_(u1, 0.7)[0] - 5, P_(u1, 0.7)[1] - 5, P_(u1, 0.7)[0] + 5, P_(u1, 0.7)[1] + 5), fill=GOLD)
    for i in range(4):   # néons
        y = lerp(30, vy - 150, i / 4); hw = lerp(300, 80, i / 4); d.rectangle((vx - hw, y, vx + hw, y + 14 - 2 * i), fill=(250, 250, 230))
    for i, u in enumerate((0.1, 0.3, 0.5)):   # silhouettes assises qui attendent
        x = lerp(0, vx - 120, u) + 40; y = lerp(H, vy + 100, u) - 40; s = 1 - u * 0.8
        d.ellipse((x - 30 * s, y - 330 * s, x + 30 * s, y - 270 * s), fill=(50, 50, 60))
        d.rounded_rectangle((x - 45 * s, y - 270 * s, x + 45 * s, y - 120 * s), int(20 * s), fill=(50, 50, 60))
        d.rectangle((x - 50 * s, y - 130 * s, x + 50 * s, y - 100 * s), fill=(70, 70, 80))
    return img

def _boulevard():
    """boulevard de nuit années 70 : enseignes lumineuses SANS texte, petit restaurant éclairé, palmiers, chaussée mouillée"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (10, 8, 30), (60, 30, 80), 1.0); _stars(d, 30, 300, 9)
    d.rectangle((60, HOR - 330, 560, HOR + 20), fill=(60, 40, 60))
    d.rectangle((90, HOR - 200, 530, HOR - 10), fill=(255, 200, 130))
    for x in range(110, 520, 70): d.line((x, HOR - 200, x, HOR - 10), fill=(120, 80, 60), width=4)
    d.rounded_rectangle((120, HOR - 470, 520, HOR - 370), 40, outline=(255, 80, 160), width=12)
    d.ellipse((620, HOR - 560, 760, HOR - 420), outline=(80, 230, 255), width=12)
    _glow(img, (40, HOR - 560, 800, HOR + 40), (255, 120, 180), 70, 40); d = ImageDraw.Draw(img)
    _ground(d, (50, 40, 60), (16, 12, 20), 0.0)
    for z in np.arange(2.0, 13, 1.6):
        a = proj(W / 2 - 6, z); b = proj(W / 2 + 6, z + 0.6); d.rectangle((a[0], b[1], b[0], a[1]), fill=(240, 220, 150))
    for side in (-1, 1):
        for z in (1.5, 2.6, 4.4):
            q = proj(W / 2 + side * 560, z); _palm(d, q[0], q[1], 1 / z, side)
    return img

def oldcar(d, x, y, s, flip=False):
    """voiture ancienne générique de profil (aucune marque), phares allumés"""
    fl = -1 if flip else 1
    def X(v): return x + fl * v * s
    d.polygon([(X(-300), y - 60 * s), (X(-280), y - 120 * s), (X(-120), y - 130 * s), (X(-60), y - 200 * s), (X(120), y - 200 * s), (X(190), y - 130 * s), (X(300), y - 120 * s), (X(310), y - 60 * s)], fill=(200, 40, 50))
    d.rectangle((min(X(-300), X(310)), y - 70 * s, max(X(-300), X(310)), y - 30 * s), fill=(170, 30, 40))
    d.polygon([(X(-40), y - 190 * s), (X(40), y - 190 * s), (X(40), y - 135 * s), (X(-100), y - 135 * s)], fill=(30, 40, 70))
    d.polygon([(X(60), y - 190 * s), (X(115), y - 190 * s), (X(170), y - 135 * s), (X(60), y - 135 * s)], fill=(30, 40, 70))
    for wx in (-190, 200):
        d.ellipse((X(wx) - 52 * s, y - 82 * s, X(wx) + 52 * s, y + 22 * s), fill=(16, 16, 20)); d.ellipse((X(wx) - 22 * s, y - 52 * s, X(wx) + 22 * s, y - 8 * s), fill=(200, 200, 210))
    d.ellipse((X(300) - 12 * s, y - 110 * s, X(300) + 12 * s, y - 86 * s), fill=(255, 250, 210))

def _starstage():
    """plateau de tournage : immense fond étoilé incurvé, rampes de projecteurs, sol noir brillant"""
    img = Image.new("RGBA", (W, H), (4, 4, 10, 255)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (6, 8, 26), (24, 20, 60), 1.0); _stars(d, 260, HOR, 77); _stars(d, 40, HOR, 78, (255, 230, 180))
    d.ellipse((620, 220, 900, 500), fill=(60, 70, 120)); d.ellipse((650, 240, 900, 490), fill=(24, 20, 60))
    d.rectangle((0, 0, W, 60), fill=(20, 20, 26))
    for x in range(40, W, 110):
        d.rectangle((x, 50, x + 60, 100), fill=(40, 40, 48)); d.ellipse((x + 10, 80, x + 50, 110), fill=(255, 246, 220))
    _ground(d, (30, 30, 40), (6, 6, 10), 0.0)
    return img

def _premiere():
    """façade de cinéma d'avant-première : marquise bordée d'ampoules (SANS texte), tapis rouge en perspective, cordons, foule et flashs"""
    img = Image.new("RGBA", (W, H), (10, 8, 14, 255)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (14, 10, 30), (70, 40, 60), 1.0)
    d.rectangle((120, 120, W - 120, HOR), fill=(80, 40, 40))
    d.polygon([(80, 360), (W - 80, 360), (W - 140, 560), (140, 560)], fill=(200, 160, 90))
    for i in range(30):
        x = lerp(100, W - 100, i / 29); d.ellipse((x - 9, 352, x + 9, 370), fill=(255, 240, 180))
        x2 = lerp(150, W - 150, i / 29); d.ellipse((x2 - 9, 552, x2 + 9, 570), fill=(255, 240, 180))
    _glow(img, (60, 300, W - 60, 640), (255, 210, 140), 110, 40); d = ImageDraw.Draw(img)
    for x in (260, 540, 820): d.rectangle((x - 80, 620, x + 80, HOR), fill=(255, 200, 120))
    _ground(d, (40, 30, 40), (12, 8, 12), 0.0)
    d.polygon([proj(W / 2 - 170, 0.5), proj(W / 2 + 170, 0.5), proj(W / 2 + 170, 14), proj(W / 2 - 170, 14)], fill=(180, 20, 36))
    for side in (-1, 1):
        for z in np.arange(1.2, 10, 1.2):
            q = proj(W / 2 + side * 230, z); s = 1 / z
            d.line((q[0], q[1], q[0], q[1] - 200 * s), fill=GOLD, width=max(2, int(12 * s)))
            q2 = proj(W / 2 + side * 230, z + 1.2); d.line((q[0], q[1] - 160 * s, q2[0], q2[1] - 160 / (z + 1.2)), fill=(170, 20, 30), width=max(2, int(10 * s)))
    return img

def strike_text(d, y, s, size, k, col=WHITE):
    if k <= 0: return
    f = fit(s, size, 940); text(d, (W / 2, y), s, f, col, BOLD, stroke=7, scol=BG)
    u = eout(min(1, max(0, k - 0.35) / 0.25))
    if u > 0:
        hw = len(s) * f * 0.29
        d.line((W / 2 - hw, y + 6, W / 2 - hw + 2 * hw * u, y - 6), fill=RED2, width=14)


# =============================================================== ép. 31 (11/12/2026) — Thomas Edison « Nul à l'école ? »
# PERSONNAGE DE L'ARTEFACT (FG2) avec de NOUVEAUX gestes : vendre des journaux (journal brandi), tenir une fiole, taper sur un manipulateur
# de télégraphe assis, lever une ampoule. Décors NOUVEAUX : petite école en bois de l'Ohio au crépuscule, salle de classe sombre (tableau noir,
# pupitres), cuisine familiale à la lampe à pétrole, quai de gare au crépuscule + wagon générique, intérieur du wagon à bagages (caisses, fioles),
# bureau de télégraphe la nuit, salle d'assemblée (pupitres en hémicycle), rue de New York en 1869 (briques, becs de gaz), LABORATOIRE en bois
# de Menlo Park sombre/doré (étagères de bocaux), Menlo Park sous la neige la nuit (lampadaires à ampoules, foule), ville moderne illuminée.
# Aucun nom propre en tampon, aucun portrait, aucun logo, aucune marque.
GLASS = (210, 226, 240); FIL = (255, 230, 150)
O_HOLD = dict(d=1.4, lean="-2", la="12;16;12", le="-10", ra="-150;-156;-150", re="-25", bob="0 0;0 -1;0 0")
O_SELL = dict(d=0.6, lean="-4", la="10", le="-10", ra="-140;-170;-140", re="-30;0;-30", bob="0 0;0 -2;0 0")
O_TAP = dict(d=0.35, lean="20", lt="-82", lk="82", rt="-82", rk="82", la="-55", le="-55;-40;-55", ra="-55", re="-60;-42;-60", seat=True)
O_FLASK = dict(d=1.1, lean="10", la="-60", le="-60", ra="-80;-70;-80", re="-70;-90;-70")

def bulb(img, x, y, s, on=0.0, fil=True):
    """ampoule à incandescence générique : globe en verre, culot, filament en boucle ; on 0 -> 1 = s'allume"""
    if on > 0: _glow(img, (x - 260 * s, y - 300 * s, x + 260 * s, y + 220 * s), (255, 214, 130), int(200 * min(1, on)), int(40 * s) + 4)
    d = ImageDraw.Draw(img)
    gl = mix(GLASS, (255, 244, 200), min(1, on))
    d.ellipse((x - 70 * s, y - 150 * s, x + 70 * s, y), outline=gl, width=max(2, int(6 * s)), fill=mix((40, 50, 70), (255, 236, 180), min(1, on) * 0.6))
    d.polygon([(x - 36 * s, y - 14 * s), (x + 36 * s, y - 14 * s), (x + 26 * s, y + 40 * s), (x - 26 * s, y + 40 * s)], fill=mix((60, 70, 90), (255, 236, 180), min(1, on) * 0.4), outline=gl)
    for i in range(4): d.line((x - 26 * s, y + (46 + 12 * i) * s, x + 26 * s, y + (40 + 12 * i) * s), fill=(170, 150, 110), width=max(2, int(8 * s)))
    d.ellipse((x - 12 * s, y + 90 * s, x + 12 * s, y + 106 * s), fill=(60, 50, 40))
    if fil:
        c = mix((90, 80, 70), FIL, min(1, on)); w = max(2, int((3 + 3 * on) * s))
        d.line((x - 14 * s, y + 20 * s, x - 14 * s, y - 70 * s), fill=(150, 150, 160), width=max(1, int(3 * s)))
        d.line((x + 14 * s, y + 20 * s, x + 14 * s, y - 70 * s), fill=(150, 150, 160), width=max(1, int(3 * s)))
        d.arc((x - 30 * s, y - 120 * s, x + 30 * s, y - 50 * s), 160, 380, fill=c, width=w)
        d.line((x - 28 * s, y - 80 * s, x - 14 * s, y - 70 * s), fill=c, width=w); d.line((x + 28 * s, y - 80 * s, x + 14 * s, y - 70 * s), fill=c, width=w)

def FG3(img, x, y, s, o, tg, fixed=False, flip=False, item=None, on=0.0):
    """FG2 + objet dans la main avant : paper (journal), flask (fiole), bulb (ampoule), book"""
    if item in (None, "book", "suit"): return FG2(img, x, y, s, o, tg, fixed=fixed, flip=flip, tool=item)
    if not fixed:
        x, y = Q(x, y); s = s / ZF
        if WALK and not o.get("seat"): o = O_WALK
    hip = FG2(img, x, y, s, o, tg, fixed=True, flip=flip)
    (hx, hy), _ = _hand(dict(o, flip=flip), tg, x, hip, s, flip)
    d = ImageDraw.Draw(img)
    if item == "paper":
        d.polygon([(hx - 14 * s, hy - 20 * s), (hx + 14 * s, hy - 24 * s), (hx + 16 * s, hy + 4 * s), (hx - 12 * s, hy + 8 * s)], fill=(236, 230, 212), outline=(120, 110, 90))
        for j in range(4): d.line((hx - 9 * s, hy - (15 - 5 * j) * s, hx + 10 * s, hy - (18 - 5 * j) * s), fill=(110, 104, 96), width=max(1, int(1.2 * s)))
    elif item == "flask":
        d.polygon([(hx - 3 * s, hy - 12 * s), (hx + 3 * s, hy - 12 * s), (hx + 3 * s, hy - 5 * s), (hx + 9 * s, hy + 6 * s), (hx - 9 * s, hy + 6 * s), (hx - 3 * s, hy - 5 * s)], fill=(120, 220, 180), outline=GLASS)
    elif item == "bulb":
        bulb(img, hx, hy - 16 * s, s * 0.14, on)
    return hip

def _country(mode="dusk"):
    """campagne de l'Ohio au crépuscule : champs, clôture en bois, petite école en bois rouge avec clocheton, arbres"""
    night = mode == "night"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    if night: _grad(d, 0, HOR, (8, 10, 30), (40, 40, 80), 1.0); _stars(d, 60, 500, 31)
    else: _grad(d, 0, HOR, (70, 80, 150), (255, 170, 110), 1.1); d.ellipse((760, HOR - 200, 900, HOR - 60), fill=(255, 220, 160))
    d.polygon([(-40, HOR)] + [(x, HOR - 60 - 30 * math.sin(x / 170)) for x in range(-40, W + 60, 30)] + [(W + 40, HOR)], fill=(70, 80, 60) if not night else (20, 26, 30))
    sx, by = 330, HOR + 10; wall = (170, 60, 46) if not night else (70, 30, 30)
    d.rectangle((sx - 170, by - 230, sx + 170, by), fill=wall)
    d.polygon([(sx - 190, by - 228), (sx, by - 340), (sx + 190, by - 228)], fill=(60, 50, 50))
    d.rectangle((sx - 30, by - 420, sx + 30, by - 330), fill=wall); d.polygon([(sx - 44, by - 418), (sx, by - 470), (sx + 44, by - 418)], fill=(60, 50, 50))
    d.ellipse((sx - 14, by - 400, sx + 14, by - 372), fill=GOLD)
    d.rectangle((sx - 30, by - 120, sx + 30, by), fill=(90, 50, 34))
    for wx in (sx - 130, sx + 70): d.rectangle((wx, by - 170, wx + 60, by - 90), fill=(255, 210, 140))
    r = np.random.default_rng(7)
    for _ in range(6):
        x = r.uniform(560, W); h_ = r.uniform(240, 380); d.line((x, HOR + 10, x, HOR - h_ + 120), fill=(60, 44, 36), width=12)
        d.ellipse((x - 110, HOR - h_, x + 110, HOR - h_ + 200), fill=(50, 80, 50) if not night else (20, 34, 28))
    _ground(d, (150, 130, 80) if not night else (40, 40, 36), (90, 70, 40) if not night else (16, 16, 14), 0.05)
    for z in np.arange(1.2, 9, 0.9):   # clôture
        q = proj(W / 2 + 520, z); s = 1 / z
        d.line((q[0], q[1], q[0], q[1] - 160 * s), fill=(110, 80, 50), width=max(2, int(14 * s)))
    a, b = proj(W / 2 + 520, 1.2), proj(W / 2 + 520, 9)
    for hh in (60, 120): d.line((a[0], a[1] - hh / 1.2, b[0], b[1] - hh / 9), fill=(110, 80, 50), width=6)
    d.polygon([proj(W / 2 - 160, 0.5), proj(W / 2 + 160, 0.5), proj(W / 2 + 160, 14), proj(W / 2 - 160, 14)], fill=(170, 140, 100) if not night else (50, 46, 40))
    return img

def _classroom(mode="dark"):
    """salle de classe d'autrefois : tableau noir (signes à la craie, aucun mot), pupitres en bois en perspective, poêle, fenêtres"""
    dark = mode == "dark"
    img = Image.new("RGBA", (W, H), (20, 16, 14, 255)); d = ImageDraw.Draw(img)
    wall = (150, 120, 90) if not dark else (60, 48, 40)
    d.rectangle((0, 0, W, HOR + 30), fill=wall)
    d.rectangle((180, 170, 900, 560), fill=(30, 46, 40), outline=(110, 76, 46), width=18)
    r = np.random.default_rng(2)
    for j in range(5):
        y = 230 + j * 62; x = 230
        while x < 840:
            w_ = r.uniform(30, 90); d.line((x, y + r.uniform(-4, 4), x + w_, y + r.uniform(-4, 4)), fill=(220, 224, 210), width=4); x += w_ + r.uniform(14, 30)
    for x in (40, W - 140): d.rectangle((x, 160, x + 100, 520), fill=(30, 40, 70) if dark else (190, 210, 230), outline=(110, 76, 46), width=10)
    _ground(d, (120, 84, 54) if not dark else (50, 36, 26), (60, 40, 26) if not dark else (16, 12, 10), 0.06)
    desk = (130, 86, 50) if not dark else (60, 40, 26)
    for side in (-1, 1):
        for z in (1.25, 1.8, 2.7, 4.2, 6.5):
            p = proj(W / 2 + side * 380, z); s = 1 / z
            d.polygon([(p[0] - 210 * s, p[1] - 280 * s), (p[0] + 210 * s, p[1] - 300 * s), (p[0] + 210 * s, p[1] - 250 * s), (p[0] - 210 * s, p[1] - 230 * s)], fill=mix(desk, (255, 255, 255), 0.12))
            d.rectangle((p[0] - 200 * s, p[1] - 230 * s, p[0] + 200 * s, p[1] - 170 * s), fill=desk)
            for lx in (-180, 180): d.rectangle((p[0] + lx * s - 10 * s, p[1] - 170 * s, p[0] + lx * s + 10 * s, p[1]), fill=mix(desk, (0, 0, 0), 0.35))
    d.rectangle((960, HOR - 160, 1040, HOR + 60), fill=(30, 30, 34)); d.line((1000, HOR - 160, 1000, 0), fill=(30, 30, 34), width=16)
    if dark: dim(img, 0.15, (4, 6, 20))
    return img

def _kitchen():
    """cuisine familiale la nuit : lampe à pétrole sur la table, livres empilés, étagères, fenêtre étoilée, cheminée"""
    img = Image.new("RGBA", (W, H), (24, 16, 12, 255)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HOR + 30), fill=(96, 64, 44))
    for x in range(0, W, 110): d.line((x, 0, x, HOR + 30), fill=(80, 52, 36), width=5)
    d.rectangle((620, 160, 900, 500), fill=(12, 16, 40), outline=(70, 46, 30), width=14); _stars(d, 12, 480, 61)
    d.line((760, 160, 760, 500), fill=(70, 46, 30), width=8)
    d.rectangle((80, 150, 460, 170), fill=(70, 46, 30)); d.rectangle((80, 330, 460, 350), fill=(70, 46, 30))
    cols = ((150, 40, 40), (40, 70, 130), (40, 110, 70), (170, 130, 60), (110, 60, 120))
    for row, yb in enumerate((150, 330)):
        x = 96
        for i in range(10):
            w_ = 26 + (i * 7) % 14; h_ = 100 + (i * 13) % 40
            d.rectangle((x, yb - h_, x + w_, yb), fill=cols[(i + row) % 5]); x += w_ + 4
    d.rectangle((40, HOR - 300, 300, HOR + 30), fill=(80, 70, 66)); d.rectangle((80, HOR - 180, 260, HOR + 30), fill=(20, 12, 10))
    _glow(img, (40, HOR - 200, 300, HOR + 60), (255, 140, 60), 120, 30); d = ImageDraw.Draw(img)
    _ground(d, (110, 76, 50), (50, 32, 22), 0.05)
    d.rectangle((560, HOR + 40, 1060, HOR + 90), fill=(130, 86, 50)); d.rectangle((580, HOR + 90, 1040, HOR + 260), fill=(90, 58, 36))
    for i in range(4): d.rectangle((640 + i * 8, HOR + 40 - 26 * (i + 1), 800 + i * 4, HOR + 40 - 26 * i), fill=cols[i])
    d.ellipse((900, HOR - 60, 960, HOR + 40), fill=(255, 230, 160)); d.rectangle((910, HOR + 20, 950, HOR + 44), fill=(160, 120, 60))
    _glow(img, (680, HOR - 320, 1080, HOR + 220), (255, 200, 120), 170, 50)
    return img

def _depot(mode="dusk"):
    """quai de gare au crépuscule : toit à auvent, lanternes, wagon de voyageurs générique (aucun texte), fumée"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (60, 60, 120), (255, 150, 100), 1.1)
    d.rectangle((0, HOR - 360, W, HOR - 10), fill=(110, 30, 30))   # flanc du wagon
    d.rectangle((0, HOR - 380, W, HOR - 350), fill=(60, 20, 20))
    for x in range(30, W, 200): d.rounded_rectangle((x, HOR - 320, x + 140, HOR - 180), 14, fill=(255, 210, 140))
    d.rectangle((0, HOR - 40, W, HOR - 10), fill=(40, 20, 20))
    for x in range(80, W, 330):
        d.ellipse((x - 60, HOR - 70, x + 60, HOR + 50), fill=(24, 20, 20)); d.ellipse((x - 20, HOR - 30, x + 20, HOR + 10), fill=(110, 100, 90))
    _ground(d, (150, 130, 110), (80, 66, 56), 0.06)
    d.rectangle((0, 0, W, 120), fill=(60, 44, 36))
    for x in (130, 540, 950):
        d.line((x, 120, x, HOR + 300), fill=(50, 38, 30), width=16)
        d.rectangle((x + 10, 300, x + 60, 370), fill=(255, 210, 120), outline=(40, 30, 24), width=5)
        _glow(img, (x - 150, 200, x + 220, 470), (255, 200, 110), 90, 30); d = ImageDraw.Draw(img)
    for i in range(5): d.rectangle((480 + i * 6, HOR + 120 - i * 26, 600 - i * 4, HOR + 146 - i * 26), fill=(230, 224, 206), outline=(120, 110, 90))
    return img

def _baggage(mode="night"):
    """intérieur du wagon à bagages : planches, caisses, lanterne, petite table avec fioles et cornues ; fenêtre où défile la nuit"""
    img = Image.new("RGBA", (W, H), (20, 14, 12, 255)); d = ImageDraw.Draw(img)
    for i, y in enumerate(range(0, HOR + 40, 60)): d.rectangle((0, y, W, y + 56), fill=mix((100, 66, 40), (0, 0, 0), 0.08 * (i % 3)))
    d.rectangle((560, 200, 940, 480), fill=(10, 14, 36), outline=(60, 40, 26), width=16); _stars(d, 14, 470, 44)
    _ground(d, (110, 76, 50), (40, 28, 20), 0.08)
    for (x, y, w_, h_) in ((40, HOR - 120, 260, 240), (60, HOR - 300, 200, 180), (820, HOR - 80, 240, 200)):
        d.rectangle((x, y, x + w_, y + h_), fill=(150, 110, 66), outline=(80, 56, 34), width=8); d.line((x, y, x + w_, y + h_), fill=(80, 56, 34), width=6)
    d.rectangle((420, HOR - 10, 760, HOR + 20), fill=(120, 80, 50)); d.rectangle((440, HOR + 20, 470, HOR + 200), fill=(80, 50, 30)); d.rectangle((710, HOR + 20, 740, HOR + 200), fill=(80, 50, 30))
    for i, (cx, col) in enumerate(((480, (120, 220, 180)), (560, (240, 140, 80)), (640, (160, 160, 255)), (710, (255, 220, 120)))):
        d.polygon([(cx - 6, HOR - 90), (cx + 6, HOR - 90), (cx + 6, HOR - 60), (cx + 26, HOR - 12), (cx - 26, HOR - 12), (cx - 6, HOR - 60)], fill=col, outline=GLASS)
    d.line((300, 0, 300, 140), fill=(30, 30, 30), width=4); d.rectangle((280, 140, 320, 200), fill=(255, 210, 120), outline=(40, 30, 20), width=5)
    _glow(img, (120, 40, 480, 360), (255, 200, 110), 120, 40)
    return img

def window_scroll(d, tg, box=(560, 200, 940, 480)):
    """poteaux qui défilent dans la fenêtre du wagon"""
    x0, y0, x1, y1 = box
    for i in range(3):
        px = x1 - ((tg * 600 + i * 160) % (x1 - x0 + 80)) + 40
        if x0 + 16 < px < x1 - 16: d.line((px, y1 - 16, px, y0 + 60), fill=(4, 6, 14), width=10)

def _telegraph(mode="night"):
    """bureau de télégraphe la nuit : comptoir, manipulateur en laiton, fils au mur, horloge, lampe ; fenêtre avec poteaux"""
    dark = mode == "dark"
    img = Image.new("RGBA", (W, H), (16, 14, 20, 255)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HOR + 30), fill=(70, 66, 60) if not dark else (36, 34, 34))
    d.rectangle((120, 180, 460, 520), fill=(10, 14, 40), outline=(80, 60, 40), width=14); _stars(d, 10, 500, 51)
    for x in (200, 380): d.line((x, 520, x, 300), fill=(4, 6, 14), width=10); d.line((x - 50, 320, x + 50, 320), fill=(4, 6, 14), width=6)
    d.line((120, 330, 460, 350), fill=(4, 6, 14), width=3)
    d.ellipse((700, 150, 860, 310), fill=(240, 236, 220), outline=(90, 70, 40), width=10)
    d.line((780, 230, 780, 175), fill=(30, 30, 30), width=6); d.line((780, 230, 820, 250), fill=(30, 30, 30), width=6)
    for i in range(5): d.line((560, 380 + i * 30, W, 360 + i * 34), fill=(30, 26, 26), width=3)
    _ground(d, (90, 70, 56) if not dark else (36, 30, 26), (40, 30, 24) if not dark else (12, 10, 8), 0.05)
    d.rectangle((500, HOR - 10, W, HOR + 40), fill=(110, 72, 44)); d.rectangle((520, HOR + 40, W, HOR + 300), fill=(80, 50, 30))
    d.rectangle((640, HOR - 40, 760, HOR - 10), fill=(180, 140, 60)); d.line((660, HOR - 40, 740, HOR - 70), fill=(200, 160, 70), width=8); d.ellipse((730, HOR - 82, 756, HOR - 60), fill=(30, 30, 30))
    d.line((960, HOR - 10, 960, HOR - 200), fill=(30, 30, 30), width=8); d.polygon([(900, HOR - 200), (1020, HOR - 200), (990, HOR - 250), (930, HOR - 250)], fill=(40, 110, 80))
    if not dark: _glow(img, (820, HOR - 300, 1080, HOR + 40), (255, 220, 150), 130, 30)
    else: dim(img, 0.25, (4, 6, 20))
    return img

def _chamber():
    """salle d'assemblée générique : hémicycle de pupitres, colonnes, tribune, lumière froide (aucun drapeau, aucun emblème)"""
    img = Image.new("RGBA", (W, H), (20, 20, 26, 255)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HOR + 30), fill=(140, 130, 116))
    for x in (90, 320, 760, 990): d.rectangle((x - 40, 100, x + 40, HOR + 30), fill=(210, 204, 190)); d.rectangle((x - 56, 90, x + 56, 120), fill=(226, 220, 206))
    d.rectangle((400, 200, 680, 560), fill=(110, 70, 46)); d.rectangle((380, 180, 700, 210), fill=(160, 120, 70))
    _ground(d, (90, 40, 40), (40, 16, 18), 0.04)
    for row in range(4):
        cy = FEET + 40 + row * 150; rx = 360 + row * 170; s = 0.8 + row * 0.15
        for i in range(-4, 5):
            a = i * 0.32; x = W / 2 + rx * math.sin(a); y = cy - 120 * math.cos(a) * (1 - row * 0.1)
            d.rounded_rectangle((x - 70 * s, y - 40 * s, x + 70 * s, y + 20 * s), int(10 * s), fill=(110, 70, 44), outline=(60, 36, 22))
    dim(img, 0.12, (6, 10, 30))
    return img

def votebox(d, x, y, s, k=1.0):
    """machine à compter les votes : boîte en bois, cadran, deux boutons (OUI/NON sans texte : vert / rouge), fils"""
    if k <= 0: return
    u = eout(min(1, k / 0.3)); y = y + (1 - u) * 300
    d.rounded_rectangle((x - 130 * s, y - 90 * s, x + 130 * s, y + 60 * s), int(14 * s), fill=(130, 86, 50), outline=(70, 46, 28), width=max(2, int(6 * s)))
    d.ellipse((x - 60 * s, y - 70 * s, x + 60 * s, y + 10 * s), fill=(240, 236, 220), outline=(90, 70, 40), width=max(2, int(4 * s)))
    d.line((x, y - 30 * s, x + 34 * s, y - 52 * s), fill=(30, 30, 30), width=max(2, int(4 * s)))
    d.ellipse((x - 110 * s, y + 18 * s, x - 70 * s, y + 50 * s), fill=GREEN); d.ellipse((x + 70 * s, y + 18 * s, x + 110 * s, y + 50 * s), fill=RED)
    d.line((x + 130 * s, y, x + 220 * s, y + 70 * s), fill=(40, 40, 40), width=max(2, int(3 * s)))

def _nyc():
    """New York 1869 la nuit : immeubles en briques et fonte, becs de gaz, pavés mouillés, fils télégraphiques"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (8, 10, 30), (50, 46, 80), 1.0); _stars(d, 30, 300, 13)
    xs = 0; i = 0
    while xs < W:
        w_ = 170 + (i * 37) % 70; h_ = 520 + (i * 61) % 260; col = ((110, 56, 44), (90, 70, 60), (130, 80, 56))[i % 3]
        d.rectangle((xs, HOR - h_, xs + w_, HOR + 20), fill=col); d.rectangle((xs - 6, HOR - h_ - 20, xs + w_ + 6, HOR - h_), fill=mix(col, (0, 0, 0), 0.3))
        for wy in range(HOR - h_ + 40, HOR - 60, 90):
            for wx in range(xs + 20, xs + w_ - 30, 50):
                if (wx * 7 + wy * 3 + i) % 5 < 2: d.rectangle((wx, wy, wx + 26, wy + 50), fill=(255, 206, 130))
                else: d.rectangle((wx, wy, wx + 26, wy + 50), fill=(30, 26, 36))
        xs += w_ + 8; i += 1
    for x in range(0, W, 260): d.line((x, 300, x + 260, 330), fill=(20, 20, 26), width=3)
    _ground(d, (70, 64, 70), (20, 18, 24), 0.0)
    for z in np.arange(0.8, 12, 0.35):
        a, b = proj(-400, z), proj(W + 400, z); d.line((a, b), fill=(50, 46, 54), width=max(1, int(3 / z)))
    for side in (-1, 1):
        for z in (1.3, 2.4, 4.0):
            q = proj(W / 2 + side * 480, z); lamppost(img, q[0], q[1], 520 / z, True)
    return img

def _menlo(mode="dark"):
    """laboratoire de Menlo Park : grande salle en bois, étagères de bocaux sur les murs en perspective, longues tables,
    becs de gaz (dark) / ampoules électriques allumées (gold)"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), (14, 10, 8, 255)); d = ImageDraw.Draw(img)
    vx, vy = W / 2, HOR - 60
    wl = (110, 76, 48) if not gold else (190, 140, 90); wr = mix(wl, (0, 0, 0), 0.15)
    d.polygon([(0, 0), (vx - 200, vy - 260), (vx - 200, vy + 80), (0, H)], fill=wl)
    d.polygon([(W, 0), (vx + 200, vy - 260), (vx + 200, vy + 80), (W, H)], fill=wr)
    d.polygon([(0, 0), (W, 0), (vx + 200, vy - 260), (vx - 200, vy - 260)], fill=mix(wl, (0, 0, 0), 0.3))
    d.rectangle((vx - 200, vy - 260, vx + 200, vy + 80), fill=mix(wl, (0, 0, 0), 0.25))
    d.rectangle((vx - 120, vy - 200, vx + 120, vy - 20), fill=(14, 20, 46) if not gold else (255, 220, 160))
    d.polygon([(0, H), (vx - 200, vy + 80), (vx + 200, vy + 80), (W, H)], fill=(80, 56, 36) if not gold else (170, 120, 76))
    cols = ((120, 220, 180), (240, 140, 80), (160, 160, 255), (255, 220, 120), (230, 230, 230))
    for side in (-1, 1):
        for j in range(5):   # étagères en perspective
            v = 0.12 + j * 0.13
            def P_(u, v=v): xa = lerp(0 if side < 0 else W, vx + side * 200, u); return (xa, lerp(lerp(0, vy - 260, u), lerp(H, vy + 80, u), v))
            d.line((P_(0.0), P_(0.85)), fill=(60, 40, 24), width=8)
            for b in range(14):
                u = 0.05 + b * 0.057; p = P_(u); s = 1 - u * 0.85
                d.rectangle((p[0] - 10 * s, p[1] - 40 * s, p[0] + 10 * s, p[1]), fill=cols[(b + j) % 5])
    for z in (1.4, 2.4, 4.0):   # longue table centrale
        a, b = proj(W / 2 - 260, z), proj(W / 2 + 260, z); s = 1 / z
        d.rectangle((a[0], a[1] - 300 * s, b[0], a[1] - 260 * s), fill=(130, 90, 56) if not gold else (200, 150, 96))
    for i, (x, y) in enumerate(((300, 160), (540, 220), (780, 160), (420, 330), (660, 330))):
        d.line((x, 0, x, y), fill=(40, 30, 20), width=3)
        if gold: bulb(img, x, y + 60, 0.5, 1.0); d = ImageDraw.Draw(img)
        else:
            d.ellipse((x - 12, y, x + 12, y + 30), fill=(255, 190, 90)); _glow(img, (x - 90, y - 60, x + 90, y + 110), (255, 170, 80), 70, 20); d = ImageDraw.Draw(img)
    if not gold: dim(img, 0.22, (4, 6, 20))
    return img

def _snowlab():
    """Menlo Park la nuit sous la neige : bâtiment du laboratoire aux fenêtres éclairées, lampadaires à ampoules le long du chemin, foule"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (6, 8, 26), (40, 40, 80), 1.0); _stars(d, 60, 420, 71)
    bx, by = W / 2, HOR + 10
    d.rectangle((bx - 400, by - 300, bx + 400, by), fill=(230, 226, 214))
    d.polygon([(bx - 430, by - 296), (bx, by - 420), (bx + 430, by - 296)], fill=(70, 60, 64))
    d.polygon([(bx - 420, by - 302), (bx, by - 414), (bx + 420, by - 302), (bx, by - 380)], fill=(244, 246, 252))
    for row in (by - 250, by - 130):
        for x in range(int(bx - 350), int(bx + 350), 100): d.rectangle((x, row, x + 56, row + 80), fill=(255, 226, 150))
    _glow(img, (bx - 500, by - 400, bx + 500, by + 60), (255, 210, 130), 110, 50); d = ImageDraw.Draw(img)
    _ground(d, (226, 232, 244), (150, 160, 190), 0.03)
    d.polygon([proj(W / 2 - 170, 0.5), proj(W / 2 + 170, 0.5), proj(W / 2 + 170, 14), proj(W / 2 - 170, 14)], fill=(190, 194, 210))
    for side in (-1, 1):
        for z in (1.5, 2.6, 4.2, 7.0):
            q = proj(W / 2 + side * 320, z); s = 1 / z
            d.line((q[0], q[1], q[0], q[1] - 620 * s), fill=(30, 30, 36), width=max(2, int(14 * s)))
            bulb(img, q[0], q[1] - 640 * s, 0.9 * s, 1.0); d = ImageDraw.Draw(img)
    return img

def visitors(d, tg, amt=1.0):
    """silhouettes de visiteurs en manteaux et chapeaux, de dos, qui avancent vers le laboratoire"""
    r = np.random.default_rng(9)
    for i in range(int(16 * amt)):
        z = r.uniform(1.3, 5.0); xw = W / 2 + r.uniform(-700, 700); q = proj(xw, z); s = 1.1 / z
        x, y = q[0], q[1] + 6 * math.sin(tg * 5 + i) * s
        c = (24, 24, 32)
        d.rounded_rectangle((x - 40 * s, y - 230 * s, x + 40 * s, y), int(16 * s), fill=c)
        d.ellipse((x - 26 * s, y - 290 * s, x + 26 * s, y - 236 * s), fill=c)
        d.rectangle((x - 40 * s, y - 296 * s, x + 40 * s, y - 286 * s), fill=c); d.rectangle((x - 22 * s, y - 330 * s, x + 22 * s, y - 292 * s), fill=c)

def _city(mode="night"):
    """ville moderne la nuit vue d'en haut : tours éclairées, avenues de lumière jusqu'à l'horizon (aucune enseigne)"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR - 120, (6, 6, 24), (60, 40, 90), 1.0); _stars(d, 50, 360, 91)
    r = np.random.default_rng(15)
    for layer, (base, hmax, col) in enumerate(((HOR - 100, 520, (24, 26, 50)), (HOR - 40, 700, (16, 18, 36)))):
        x = -20
        while x < W:
            w_ = r.uniform(60, 140); h_ = r.uniform(180, hmax); d.rectangle((x, base - h_, x + w_, base + 60), fill=col)
            for wy in np.arange(base - h_ + 16, base + 40, 26):
                for wx in np.arange(x + 8, x + w_ - 10, 20):
                    if r.random() < 0.55: d.rectangle((wx, wy, wx + 9, wy + 12), fill=(255, 214, 140) if r.random() < 0.8 else (220, 236, 255))
            x += w_ + r.uniform(4, 20)
    _glow(img, (0, HOR - 300, W, HOR + 80), (255, 180, 100), 70, 50); d = ImageDraw.Draw(img)
    _ground(d, (30, 26, 40), (10, 8, 16), 0.0)
    for k_ in range(-3, 4):
        for z in np.arange(1.0, 14, 0.25):
            q = proj(W / 2 + k_ * 300, z); s = 1 / z; d.ellipse((q[0] - 5 * s, q[1] - 5 * s, q[0] + 5 * s, q[1] + 5 * s), fill=(255, 210, 130))
    return img

def failbulbs(img, tg, k, n1, n2):
    """rangée d'ampoules d'essai : chacune grésille puis s'éteint (échec) ; n1 = nb d'échecs visibles"""
    for i in range(6):
        x = 150 + i * 156; y = 1240
        kk = k - i * 0.22
        on = 0.0
        if kk > 0: on = max(0.0, 1 - kk / 0.5) * (0.6 + 0.4 * math.sin(tg * 60 + i))
        bulb(img, x, y, 0.62, on)
        if kk > 0.5:
            d = ImageDraw.Draw(img); u = min(1, (kk - 0.5) / 0.15)
            d.line((x - 50, y - 120, x - 50 + 100 * u, y - 120 + 140 * u), fill=RED2, width=10)


# =============================================================== ép. 32 (12/12/2026) — Marie Curie « Pas le droit d'étudier ? »
# PERSONNAGE DE L'ARTEFACT en version HÉROÏNE (FGW : chignon + longue jupe dessinés par-dessus fig()), gestes : lire assise à la bougie,
# marcher avec un livre, tenir une fiole qui BRILLE, poing levé. Décors NOUVEAUX : vieille ville de Varsovie au crépuscule sous la neige
# (maisons hautes et étroites colorées, pignons, pavés), façade d'université en pierre + GRILLE qui se ferme, appartement secret la nuit
# (table, bougie, silhouettes d'étudiantes), manoir de campagne au crépuscule (gouvernante), toits de Paris en zinc au crépuscule,
# laboratoire-hangar (verrière, fioles lumineuses) sombre/doré. Réutilisés : make_garret (mansarde enneigée), make_amphi, make_ceremony,
# make_cosmos, medal(). Aucun portrait, aucun drapeau, aucun logo, aucun nom propre de personne en tampon.
from fig_artifact import interp2 as _I2
SKIRT = (200, 186, 164); SKIRT2 = (150, 136, 116); VIAL = (130, 255, 200)
O_HOLDV = dict(O_HOLD)
O_STUDY = dict(d=2.4, lean="24", lt="-82", lk="82", rt="-82", rk="82", la="-55", le="-60", ra="-48;-56;-48", re="-62;-54;-62", seat=True)
O_FIST = dict(d=0.6, lean="-4", la="12", le="-10", ra="-170;-178;-170", re="-10", bob="0 0;0 -3;0 0")
O_COLD = dict(d=1.2, lean="20;23;20", lt="-82", lk="82", rt="-82", rk="82", la="-70", le="-110;-104;-110", ra="-70", re="-110;-116;-110", seat=True)

def FGW(img, x, y, s, o, tg, fixed=False, flip=False, item=None, on=0.0):
    """héroïne : personnage de l'artefact + chignon + longue jupe ; item comme FG3 + 'glow' (fiole lumineuse)"""
    if not fixed:
        x, y = Q(x, y); s = s / ZF
        if WALK and not o.get("seat"): o = O_WALK
    it = "flask" if item == "glow" else item
    hip = FG3(img, x, y, s, o, tg, fixed=True, flip=flip, item=it, on=on)
    oo = dict(o, flip=flip); fl = -1 if flip else 1
    bx, by = (0, 0)
    if o.get("bob"): bx, by = _I2(o["bob"], tg, o.get("d", 0.6))
    hx0, hy0 = x + bx * s, hip + by * s
    segs, (hc, hr) = _FSEG(oo, tg)
    d = ImageDraw.Draw(img)
    P_ = lambda p: (hx0 + fl * p[0] * s, hy0 + p[1] * s)
    k1, k2 = P_(segs[0][1]), P_(segs[-2][1])
    f1, f2 = P_(segs[1][1]), P_(segs[-1][1])
    if o.get("seat"):
        bot = [(k2[0] + fl * 4 * s, k2[1] + 6 * s), (k1[0] + fl * 4 * s, k1[1] + 8 * s)]
        d.polygon([P_((-8, -3)), P_((8, -3))] + bot + [P_((-10, 8))], fill=SKIRT, outline=SKIRT2)
    else:
        yb = max(f1[1], f2[1]) - 9 * s
        xa = min(k1[0], k2[0], f1[0], f2[0]) - 6 * s; xb = max(k1[0], k2[0], f1[0], f2[0]) + 6 * s
        d.polygon([P_((-7, -4)), P_((7, -4)), (xb, yb), (xa, yb)], fill=SKIRT, outline=SKIRT2)
        for j in (0.33, 0.66): d.line((lerp(P_((0, -2))[0], lerp(xa, xb, j), 1), P_((0, -2))[1] + 6 * s, lerp(xa, xb, j), yb), fill=SKIRT2, width=max(1, int(s * 0.8)))
    hcx, hcy = P_(hc)
    d.ellipse((hcx - fl * 9 * s - 5 * s, hcy - 9 * s, hcx - fl * 9 * s + 5 * s, hcy + 1 * s), fill=_CREAM)
    if item == "glow":
        (hx, hy), _ = _hand(oo, tg, x, hip, s, flip)
        a = 0.6 + 0.4 * math.sin(tg * 5) if on <= 0 else 1.0
        _glow(img, (hx - 26 * s, hy - 36 * s, hx + 26 * s, hy + 16 * s), VIAL, int(130 * a), int(4 * s) + 4)
    return hip

def _warsaw(mode="dusk"):
    """vieille ville de Varsovie au crépuscule, neige : maisons hautes et étroites colorées à pignons, fenêtres chaudes, pavés, réverbères"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (40, 40, 100), (240, 150, 120), 1.1); _stars(d, 20, 260, 21)
    cols = ((196, 120, 70), (120, 150, 110), (210, 180, 110), (150, 90, 90), (110, 130, 170), (220, 200, 160))
    for side in (-1, 1):
        for i, z in enumerate(np.arange(1.1, 7.5, 0.55)):
            q0 = proj(W / 2 + side * 330, z); q1 = proj(W / 2 + side * 330, z + 0.55); s = 1 / z
            hgt = (720 + 120 * ((i * 3) % 4)) * s; col = cols[(i + (side > 0) * 2) % 6]
            xa, xb = sorted((q0[0], q0[0] + side * 520 * s))
            d.rectangle((min(q0[0], q1[0]) if side > 0 else q1[0], q1[1] - hgt / (z + 0.55) * z, max(q0[0], q1[0]) if side < 0 else q0[0] + 1, q0[1]), fill=mix(col, (0, 0, 0), 0.25))
            d.polygon([(q0[0], q0[1]), (q1[0], q1[1]), (q1[0], q1[1] - hgt * z / (z + 0.55)), (q0[0], q0[1] - hgt)], fill=col)
            tx, ty = (q0[0] + q1[0]) / 2, (q0[1] - hgt + q1[1] - hgt * z / (z + 0.55)) / 2
            d.polygon([(q0[0], q0[1] - hgt), (q1[0], q1[1] - hgt * z / (z + 0.55)), (tx, ty - 120 * s)], fill=mix(col, (0, 0, 0), 0.2))
            d.line((q0[0], q0[1] - hgt, tx, ty - 120 * s), fill=(244, 246, 252), width=max(1, int(10 * s)))
            for fy in (0.25, 0.5, 0.75):
                wx = lerp(q0[0], q1[0], 0.5); wy = lerp(q0[1], q0[1] - hgt, fy)
                d.rectangle((wx - 18 * s, wy - 34 * s, wx + 18 * s, wy + 34 * s), fill=(255, 210, 140) if (i + int(fy * 4)) % 3 else (40, 40, 60))
    _ground(d, (200, 206, 222), (120, 126, 150), 0.0)
    for z in np.arange(0.8, 10, 0.3):
        a, b = proj(W / 2 - 330, z), proj(W / 2 + 330, z); d.line((a, b), fill=(170, 176, 196), width=max(1, int(3 / z)))
    for z in (1.6, 3.0, 5.0):
        q = proj(W / 2 - 300, z); lamppost(img, q[0], q[1], 520 / z, True)
    return img

def _univ(mode="night"):
    """façade d'université en pierre : colonnes, fronton nu (aucun texte), hautes fenêtres, escalier ; nuit froide"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    if gold: _grad(d, 0, HOR, (90, 80, 150), (255, 190, 120), 1.0)
    else: _grad(d, 0, HOR, (6, 8, 26), (34, 40, 76), 1.0); _stars(d, 50, 300, 41)
    st = (190, 184, 172) if gold else (96, 100, 116); st2 = mix(st, (0, 0, 0), 0.25)
    d.rectangle((60, 300, W - 60, HOR + 20), fill=st)
    d.polygon([(40, 300), (W / 2, 130), (W - 40, 300)], fill=st2); d.polygon([(110, 290), (W / 2, 170), (W - 110, 290)], fill=st)
    for x in range(140, W - 100, 135):
        d.rectangle((x - 26, 330, x + 26, HOR - 10), fill=mix(st, (255, 255, 255), 0.15)); d.rectangle((x - 36, 320, x + 36, 342), fill=st2)
        d.rectangle((x + 40, 420, x + 92, 640), fill=(255, 214, 150) if gold else (24, 30, 56))
    for i in range(5): d.rectangle((60 - i * 20, HOR - 10 + i * 18, W - 60 + i * 20, HOR + 8 + i * 18), fill=mix(st2, (0, 0, 0), 0.1 * i))
    _ground(d, (170, 160, 150) if gold else (60, 62, 76), (90, 84, 80) if gold else (20, 20, 30), 0.0)
    if not gold: snowcap = None
    return img

def _secret():
    """appartement la nuit : table ronde, bougie, livres ouverts, silhouettes d'étudiantes autour, rideaux tirés"""
    img = Image.new("RGBA", (W, H), (14, 10, 12, 255)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HOR + 30), fill=(70, 46, 50))
    for x in range(0, W, 90): d.line((x, 0, x, HOR + 30), fill=(60, 38, 42), width=4)
    d.rectangle((640, 160, 960, 520), fill=(10, 14, 36)); _stars(d, 10, 500, 17)
    d.rectangle((600, 140, 700, 560), fill=(120, 30, 40)); d.rectangle((900, 140, 1000, 560), fill=(120, 30, 40))
    d.rectangle((60, 220, 400, 240), fill=(70, 46, 30))
    for i in range(9): d.rectangle((76 + i * 34, 120 + (i % 3) * 12, 100 + i * 34, 220), fill=((150, 40, 40), (40, 70, 130), (170, 130, 60))[i % 3])
    _ground(d, (90, 60, 44), (36, 24, 18), 0.05)
    for i, xw in enumerate((W / 2 - 420, W / 2 + 430)):   # silhouettes assises de dos/de profil
        q = proj(xw, 1.5); s = 1 / 1.5; c = (26, 20, 24)
        d.ellipse((q[0] - 40 * s, q[1] - 470 * s, q[0] + 40 * s, q[1] - 390 * s), fill=c); d.ellipse((q[0] - 30 * s + (1 - 2 * i) * 30 * s, q[1] - 470 * s, q[0] + 30 * s + (1 - 2 * i) * 30 * s, q[1] - 420 * s), fill=c)
        d.rounded_rectangle((q[0] - 70 * s, q[1] - 390 * s, q[0] + 70 * s, q[1] - 120 * s), int(30 * s), fill=c)
        d.polygon([(q[0] - 90 * s, q[1] - 160 * s), (q[0] + 90 * s, q[1] - 160 * s), (q[0] + 110 * s, q[1]), (q[0] - 110 * s, q[1])], fill=c)
    d.ellipse((W / 2 - 330, HOR + 190, W / 2 + 330, HOR + 290), fill=(110, 72, 44))
    d.rectangle((W / 2 - 20, HOR + 280, W / 2 + 20, HOR + 520), fill=(70, 46, 30))
    for bx in (-180, 150):
        d.polygon([(W / 2 + bx, HOR + 220), (W / 2 + bx + 70, HOR + 210), (W / 2 + bx + 70, HOR + 240), (W / 2 + bx, HOR + 250)], fill=(240, 232, 210))
        d.polygon([(W / 2 + bx + 70, HOR + 210), (W / 2 + bx + 140, HOR + 220), (W / 2 + bx + 140, HOR + 250), (W / 2 + bx + 70, HOR + 240)], fill=(250, 244, 226))
    d.rectangle((W / 2 - 10, HOR + 150, W / 2 + 10, HOR + 230), fill=(240, 236, 220)); d.ellipse((W / 2 - 8, HOR + 122, W / 2 + 8, HOR + 152), fill=(255, 210, 120))
    _glow(img, (W / 2 - 360, HOR - 120, W / 2 + 360, HOR + 380), (255, 190, 110), 150, 50)
    return img

def _manor():
    """manoir de campagne au crépuscule : maison blanche à colonnes et toit à croupe, champs, bouleaux, chemin"""
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    _grad(d, 0, HOR, (60, 70, 140), (255, 170, 120), 1.1); d.ellipse((800, HOR - 260, 940, HOR - 120), fill=(255, 220, 170))
    d.polygon([(-40, HOR)] + [(x, HOR - 50 - 24 * math.sin(x / 150)) for x in range(-40, W + 60, 30)] + [(W + 40, HOR)], fill=(80, 96, 70))
    mx, by = 420, HOR + 10
    d.rectangle((mx - 300, by - 240, mx + 300, by), fill=(236, 230, 214))
    d.polygon([(mx - 330, by - 236), (mx - 220, by - 360), (mx + 220, by - 360), (mx + 330, by - 236)], fill=(110, 70, 60))
    d.polygon([(mx - 110, by - 240), (mx, by - 320), (mx + 110, by - 240)], fill=(226, 220, 204))
    for x in (mx - 90, mx - 30, mx + 30, mx + 90): d.rectangle((x - 10, by - 236, x + 10, by), fill=(250, 248, 240))
    for x in (mx - 250, mx - 180, mx + 160, mx + 230): d.rectangle((x - 22, by - 190, x + 22, by - 110), fill=(255, 210, 140))
    for i in range(7):
        x = 760 + i * 52; h_ = 320 + (i * 37) % 120
        d.line((x, HOR + 10, x, HOR - h_), fill=(236, 236, 230), width=10)
        for j in range(4): d.line((x - 4, HOR - h_ * (0.2 + j * 0.2), x + 4, HOR - h_ * (0.2 + j * 0.2)), fill=(40, 40, 40), width=3)
        d.ellipse((x - 60, HOR - h_ - 60, x + 60, HOR - h_ + 80), fill=(150, 160, 70))
    _ground(d, (150, 150, 90), (80, 84, 50), 0.05)
    d.polygon([proj(W / 2 - 150, 0.5), proj(W / 2 + 150, 0.5), proj(W / 2 + 150, 14), proj(W / 2 - 150, 14)], fill=(176, 150, 110))
    return img

def _paris(mode="dusk"):
    """toits de Paris au crépuscule : zinc gris-bleu, cheminées en terre cuite, lucarnes éclairées, dôme générique au loin"""
    night = mode == "night"
    img = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(img)
    if night: _grad(d, 0, HOR, (6, 8, 26), (40, 40, 80), 1.0); _stars(d, 60, 400, 23)
    else: _grad(d, 0, HOR, (70, 70, 140), (255, 160, 120), 1.1)
    d.ellipse((780, 330, 960, 510), fill=(150, 150, 170) if not night else (60, 64, 90)); d.rectangle((790, 420, 950, 560), fill=(150, 150, 170) if not night else (60, 64, 90))
    r = np.random.default_rng(31)
    for layer, (base, col) in enumerate(((HOR - 120, (120, 130, 160)), (HOR - 30, (90, 100, 130)), (HOR + 80, (70, 78, 104)))):
        x = -40
        while x < W:
            w_ = r.uniform(160, 260); h_ = r.uniform(80, 150)
            d.rectangle((x, base, x + w_, base + 400), fill=(230, 220, 200) if not night else (90, 86, 80))
            d.polygon([(x - 10, base), (x + 30, base - h_), (x + w_ - 30, base - h_), (x + w_ + 10, base)], fill=col if not night else mix(col, (0, 0, 0), 0.5))
            for wx in np.arange(x + 40, x + w_ - 40, 70):
                d.rectangle((wx, base - h_ * 0.7, wx + 30, base - h_ * 0.2), fill=(255, 210, 140) if r.random() < 0.6 else (40, 40, 60))
            for cx in (x + 30, x + w_ - 50):
                d.rectangle((cx, base - h_ - 50, cx + 22, base - h_ + 4), fill=(170, 90, 60))
            x += w_ + r.uniform(0, 20)
    _ground(d, (90, 96, 120), (40, 44, 60), 0.0)
    return img

def _shed(mode="dark"):
    """laboratoire-hangar : charpente, verrière au plafond, établis, fioles et cornues ; gold = fioles qui brillent"""
    gold = mode == "gold"
    img = Image.new("RGBA", (W, H), (14, 12, 14, 255)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HOR + 30), fill=(70, 60, 54) if not gold else (120, 96, 70))
    for i in range(6):
        x = 90 + i * 180; d.polygon([(x, 0), (x + 150, 0), (x + 130, 240), (x + 20, 240)], fill=(20, 26, 50) if not gold else (60, 70, 110))
        d.line((x + 75, 0, x + 75, 240), fill=(40, 34, 30), width=6)
    d.rectangle((0, 240, W, 270), fill=(50, 40, 34))
    for x in range(0, W, 200): d.line((x, 270, x + 100, HOR + 30), fill=(56, 46, 40), width=10)
    _ground(d, (96, 80, 66) if not gold else (150, 120, 90), (40, 32, 26), 0.05)
    for z in (1.4, 2.3, 3.8):
        a, b = proj(W / 2 - 420, z), proj(W / 2 + 420, z); s = 1 / z
        d.rectangle((a[0], a[1] - 300 * s, b[0], a[1] - 260 * s), fill=(120, 84, 54))
        for xx in np.arange(a[0] + 40 * s, b[0] - 20 * s, 70 * s):
            d.polygon([(xx - 6 * s, a[1] - 360 * s), (xx + 6 * s, a[1] - 360 * s), (xx + 6 * s, a[1] - 330 * s), (xx + 22 * s, a[1] - 300 * s), (xx - 22 * s, a[1] - 300 * s), (xx - 6 * s, a[1] - 330 * s)], fill=VIAL if gold else (90, 120, 110), outline=GLASS)
            if gold: _glow(img, (xx - 50 * s, a[1] - 400 * s, xx + 50 * s, a[1] - 260 * s), VIAL, 90, max(4, int(14 * s))); d = ImageDraw.Draw(img)
    if not gold: dim(img, 0.2, (4, 6, 20))
    return img

WARSAW = _warsaw(); UNIV_N = _univ("night"); SECRET = _secret(); MANOR = _manor(); PARIS = _paris("dusk"); PARIS_N = _paris("night")
SHED_D = _shed("dark"); SHED_G = _shed("gold"); GARRET = make_garret("night"); GARRET_D = make_garret("dark")
AMPHI_D = make_amphi("dark"); AMPHI_G = make_amphi("gold"); CERE = make_ceremony(); COSMOS = make_cosmos("gold")
GARD_ARR = np.asarray(GARRET_D.convert("RGB")).astype(np.float32); AMPG_ARR = np.asarray(AMPHI_G.convert("RGB")).astype(np.float32)
STAD_AMAT = COSMOS

def series_banner(d, tg):
    if tg > 4.6 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 4.25) / 0.35)
    y = -150 + 220 * e - 260 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 32", 40, GOLD, MONO)

DRK = (150, 26, 36)
# ---------------------------------------------------------------- scènes
def s_hook(img, d, tg, k):
    ka = kM(tg, "auj"); hit = 0.0
    if ka <= 0:
        img.paste(UNIV_N); d = ImageDraw.Draw(img); snow(d, tg, 0.6)
        fshadow(d, W / 2, FEET - 120, BIG_S); FGW(img, W / 2, FEET - 120, BIG_S, O_DOWN, tg, fixed=True, item="book"); d = ImageDraw.Draw(img)
        gate(img, min(1, (tg + 0.1) / 0.8)); d = ImageDraw.Draw(img)
        topsh(img); d = ImageDraw.Draw(img); series_banner(d, tg)
        sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
        text(d, (W / 2, 400), "PAS LE DROIT", fit("PAS LE DROIT", int(140 * sc), 980), ORANGE, BOLD, stroke=10, scol=BG)
        text(d, (W / 2, 540), "D'ÉTUDIER ?", fit("D'ÉTUDIER ?", int(140 * sc), 980), ORANGE, BOLD, stroke=10, scol=BG)
        kf = kM(tg, "femmes1")
        if kf > 0: hit = stamp(img, "INTERDITE AUX FEMMES", (W / 2, 720), 100, -6, kf, RED2)
        return dict(hit=hit, shake=hit * 0.8)
    img.paste(COSMOS); d = ImageDraw.Draw(img)
    FGW(img, W / 2, 1420, SML_S + 0.6, O_HOLDV, tg, fixed=True, item="glow", on=1.0); d = ImageDraw.Draw(img)
    dim(img, 0.2); topsh(img, 0.8); d = ImageDraw.Draw(img); series_banner(d, tg)
    TX(d, 300, "AUJOURD'HUI…", 110, WHITE, ka)
    kl = kM(tg, "entier")
    if kl > 0: hit = stamp(img, "CONNUE DANS LE MONDE ENTIER", (W / 2, 470), 84, -4, kl, GOLD)
    return dict(hit=hit, flash=0.5 * max(0, 1 - ka / 0.25))

def s_intro(img, d, tg, k):
    img.paste(SHED_G); d = ImageDraw.Draw(img)
    fshadow(d, W / 2, FEET, BIG_S); FGW(img, W / 2, FEET, BIG_S, O_FLASK, tg, item="glow"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 300, "ILS ONT FAILLI ABANDONNER", 74, WHITE, k)
    TX(d, 420, "ÉPISODE 32", 110, GOLD, kM(tg, "ep"))
    TX(d, 560, "L'HISTOIRE VRAIE", 90, WHITE, kM(tg, "hist"))
    TX(d, 670, "DE LA FEMME QUI A FORCÉ LES PORTES", 56, AMBER, kM(tg, "hist") - 0.4)
    TX(d, 740, "DE LA SCIENCE", 56, AMBER, kM(tg, "hist") - 0.6)
    return dict(hit=0.0)

def s_enfance(img, d, tg, k):
    km = kM(tg, "mais"); hit = 0.0
    if km <= 0:
        img.paste(WARSAW); d = ImageDraw.Draw(img); snow(d, tg, 0.7)
        fshadow(d, W / 2, FEET, SML_S); FGW(img, W / 2, FEET, BIG_S, O_WALK, tg, item="book"); d = ImageDraw.Draw(img)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        badge(d, W / 2, 330, "1867", k, GOLD, 120)
        kv = kM(tg, "varsovie")
        if kv > 0: hit = stamp(img, "VARSOVIE", (W / 2, 520), 130, -5, kv, NE2)
        if kM(tg, "pologne") > 0: TX(d, 680, "POLOGNE", 80, WHITE, kM(tg, "pologne"))
        return dict(hit=hit, shake=hit * 0.3)
    img.paste(UNIV_N); d = ImageDraw.Draw(img); snow(d, tg, 0.5)
    FGW(img, W / 2, FEET - 120, BIG_S, O_DOWN, tg, fixed=True); d = ImageDraw.Draw(img)
    kf = kM(tg, "femmes2"); gate(img, min(1, max(0, kf + 0.3) / 0.5)); d = ImageDraw.Draw(img)
    topsh(img); d = ImageDraw.Draw(img)
    TX(d, 280, "À L'ÉPOQUE, DANS SON PAYS…", 66, WHITE, km)
    if kM(tg, "univ2") > 0: TX(d, 400, "L'UNIVERSITÉ", 110, ICE, kM(tg, "univ2"))
    if kf > 0: hit = stamp(img, "INTERDITE AUX FEMMES", (W / 2, 570), 104, -6, kf, RED2)
    return dict(hit=hit, shake=hit * 0.8)

def s_secret(img, d, tg, k):
    hit = 0.0
    img.paste(SECRET); d = ImageDraw.Draw(img)
    FGW(img, W / 2 + 10, FEET + 60, BIG_S, O_STUDY, tg, fixed=True, item="book"); d = ImageDraw.Draw(img)
    fl = 0.9 + 0.1 * math.sin(tg * 13); _glow(img, (W / 2 - 120, HOR + 40, W / 2 + 120, HOR + 260), (255, 200, 120), int(90 * fl), 20); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 280, "ALORS ELLE SUIT DES COURS", 74, WHITE, k)
    ks = kM(tg, "secret")
    if ks > 0: hit = stamp(img, "EN SECRET", (W / 2, 450), 150, -6, ks, RED2)
    if kM(tg, "soir") > 0: TX(d, 640, "LE SOIR, DANS DES APPARTEMENTS", 62, AMBER, kM(tg, "soir"))
    return dict(hit=hit, shake=hit * 0.5)

def s_accord(img, d, tg, k):
    kg = kM(tg, "gouv"); hit = 0.0
    img.paste(MANOR); d = ImageDraw.Draw(img)
    if kg <= 0:
        fshadow(d, W / 2, FEET, BIG_S); FGW(img, W / 2, FEET, BIG_S, O_POINT, tg); d = ImageDraw.Draw(img)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        TX(d, 300, "UN ACCORD", 120, WHITE, k)
        if kM(tg, "soeur") > 0: TX(d, 440, "AVEC SA SŒUR", 96, GOLD, kM(tg, "soeur"))
        return dict(hit=0.0)
    fshadow(d, W / 2 - 120, FEET, BIG_S); FGW(img, W / 2 - 120, FEET, BIG_S, O_READ if False else O_HOLD, tg, fixed=True, item="book"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    hit = stamp(img, "GOUVERNANTE", (W / 2, 330), 140, -5, kg, ORANGE)
    km = kM(tg, "medecine")
    if km > 0: TX(d, 520, "POUR PAYER LES ÉTUDES", 72, WHITE, km)
    if km > 0.3: TX(d, 610, "DE SA SŒUR À PARIS", 72, WHITE, km - 0.3)
    kt = kM(tg, "tour")
    if kt > 0: hit = max(hit, stamp(img, "ENSUITE, CE SERA SON TOUR", (W / 2, 780), 74, -4, kt, GOLD))
    return dict(hit=hit, shake=hit * 0.4)

def s_doute(img, d, tg, k):
    km = kM(tg, "moi"); hit = 0.0
    img.paste(GARRET_D); d = ImageDraw.Draw(img)
    FGW(img, W / 2 - 40, FEET - 40, BIG_S, O_SAD, tg, fixed=True); d = ImageDraw.Draw(img)
    dim(img, 0.25); topsh(img); d = ImageDraw.Draw(img)
    TX(d, 300, "ELLE AURAIT PU SE DIRE…", 78, WHITE, k)
    ki = kM(tg, "science1")
    if ki > 0: TX(d, 440, "« LA SCIENCE,", 110, ICE, ki)
    if km > 0: hit = stamp(img, "CE N'EST PAS POUR MOI »", (W / 2, 600), 88, -6, km, RED2)
    return dict(hit=hit)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); kr = kM(tg, "place")
    c = (W / 2, 700)
    r = eout(max(0, kr) / 0.9) * 2400 if kr > 0 else 0
    img.paste(reveal(GARD_ARR, AMPG_ARR, c, r)); d = ImageDraw.Draw(img)
    rays(img, min(1, max(0, kr) / 0.5)); d = ImageDraw.Draw(img)
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.14, 1.25); d = ImageDraw.Draw(img)
    burst(d, c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    if kb_ < 0: FGW(img, W / 2 - 40, FEET - 40, BIG_S, O_SAD, tg, fixed=True)
    elif kr <= 0.2: FGW(img, W / 2, FEET, BIG_S, O_SHOUT, tg, fixed=True)
    else: FGW(img, W / 2, FEET, BIG_S + 0.5, O_FIST, tg, fixed=True)
    d = ImageDraw.Draw(img)
    topsh(img, 0.7); d = ImageDraw.Draw(img)
    hit = max(0, 1 - kk / 0.3) if kk > 0 else 0
    e = eout(kk / 0.22) if kk > 0 else 0
    x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr) / 0.22))
    f1 = fit("ALORS ELLE VA", 130, 980); f2 = pop(kr, fit("PRENDRE SA PLACE !", 130, 980), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0)
        if kb_ > 0: text(d, (x1 + o, 380), "ALORS ELLE VA", f1, cc, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
        if kr > 0: text(d, (x2 - o, 540), "PRENDRE SA PLACE !", f2, cc if cc != WHITE else GOLD, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_paris(img, d, tg, k):
    kh = kM(tg, "hiver"); hit = 0.0
    if kh <= 0:
        img.paste(PARIS); d = ImageDraw.Draw(img)
        fshadow(d, W / 2, FEET, BIG_S); FGW(img, W / 2, FEET, BIG_S, O_SUIT, tg, item="suit"); d = ImageDraw.Draw(img)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        badge(d, W / 2, 330, "OCT. 1891", k, GOLD, 140)
        kp = kM(tg, "paris2")
        if kp > 0: hit = stamp(img, "PARIS", (W / 2, 540), 160, -5, kp, NE2)
        return dict(hit=hit, shake=hit * 0.3)
    img.paste(GARRET); d = ImageDraw.Draw(img); snow(d, tg, 0.5)
    FGW(img, W / 2 - 140, FEET + 20, BIG_S, O_COLD if kM(tg, "etudie") <= 0 else O_STUDY, tg, fixed=True, item=None if kM(tg, "etudie") <= 0 else "book"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 280, "L'HIVER, DANS SA PETITE CHAMBRE", 64, WHITE, kh)
    kv = kM(tg, "vetements")
    if kv > 0: TX(d, 400, "TOUS SES VÊTEMENTS SUR ELLE", 66, ICE, kv)
    if kv > 0.3: TX(d, 480, "POUR AVOIR CHAUD", 66, ICE, kv - 0.3)
    ke = kM(tg, "etudie")
    if ke > 0: hit = stamp(img, "ET ELLE ÉTUDIE", (W / 2, 660), 120, -5, ke, GOLD)
    return dict(hit=hit, shake=hit * 0.4)

def s_physique(img, d, tg, k):
    hit = 0.0
    img.paste(AMPHI_G); d = ImageDraw.Draw(img)
    fshadow(d, W / 2, FEET, BIG_S); FGW(img, W / 2, FEET, BIG_S, O_WAVE, tg); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    badge(d, W / 2, 330, "1893", k, GOLD, 120)
    kp = kM(tg, "physique")
    if kp > 0: confetti(d, kp * 0.5, 0.5)
    if kM(tg, "premiere1") > 0: hit = stamp(img, "1re EN PHYSIQUE", (W / 2, 540), 130, -5, kM(tg, "premiere1"), DRK)
    return dict(hit=hit, shake=hit * 0.4)

def s_polonium(img, d, tg, k):
    ke = kM(tg, "element"); kp = kM(tg, "polonium"); hit = 0.0
    img.paste(SHED_G if ke > 0 else SHED_D); d = ImageDraw.Draw(img)
    fshadow(d, W / 2, FEET, BIG_S); FGW(img, W / 2, FEET, BIG_S, O_HOLDV if ke > 0 else O_FLASK, tg, item="glow" if ke > 0 else "flask", on=1.0 if ke > 0 else 0.0); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    badge(d, W / 2, 330, "1898", k, GOLD, 120)
    if ke > 0: TX(d, 510, "UN NOUVEL ÉLÉMENT", 90, WHITE, ke)
    if kp > 0: hit = stamp(img, "POLONIUM", (W / 2, 680), 150, -5, kp, GOLD)
    kh = kM(tg, "honneur")
    if kh > 0: TX(d, 850, "EN L'HONNEUR DE SON PAYS", 64, AMBER, kh)
    return dict(hit=hit, shake=hit * 0.5, flash=0.4 * max(0, 1 - ke / 0.2) if ke > 0 else 0)

def s_nobel(img, d, tg, k):
    k11 = kM(tg, "1911"); ks = kM(tg, "seule"); hit = 0.0
    img.paste(CERE); d = ImageDraw.Draw(img)
    fshadow(d, W / 2, FEET + 40, BIG_S); FGW(img, W / 2, FEET + 40, BIG_S, O_WAVE, tg, fixed=True); d = ImageDraw.Draw(img)
    medal(d, W / 2 - 300, 1100, 70, kM(tg, "nobel1")); 
    if k11 > 0: medal(d, W / 2 + 300, 1100, 70, k11)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    if k11 <= 0:
        badge(d, W / 2, 330, "1903", k, GOLD, 120)
        kf = kM(tg, "femme")
        if kf > 0: TX(d, 510, "LA 1re FEMME RÉCOMPENSÉE", 76, WHITE, kf)
        kn = kM(tg, "nobel1")
        if kn > 0: hit = stamp(img, "LE PLUS GRAND PRIX DE LA SCIENCE", (W / 2, 660), 70, -4, kn, DRK)
        return dict(hit=hit, shake=hit * 0.4)
    badge(d, W / 2, 330, "1911", k11, GOLD, 120)
    kc = kM(tg, "chimie")
    if kc > 0: TX(d, 510, "UN 2e PRIX, EN CHIMIE", 86, WHITE, kc)
    if ks > 0: hit = stamp(img, "SEULE DANS 2 SCIENCES", (W / 2, 660), 100, -4, ks, DRK)
    if kM(tg, "differentes") > 0: TX(d, 800, "AUJOURD'HUI ENCORE", 64, AMBER, kM(tg, "differentes"))
    return dict(hit=hit, shake=hit * 0.4, flash=0.4 * max(0, 1 - k11 / 0.2) if k11 > 0 else 0)

def s_legende(img, d, tg, k):
    kd = kM(tg, "droit2"); kt = kM(tg, "toujours"); hit = 0.0
    img.paste(COSMOS); d = ImageDraw.Draw(img)
    FGW(img, W / 2, 1420, SML_S + 0.6, O_HOLDV, tg, fixed=True, item="glow", on=1.0); d = ImageDraw.Draw(img)
    if kt > 0: confetti(d, kt * 0.4, 0.8)
    dim(img, 0.2); topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 270, "CELLE QUI N'AVAIT PAS", 84, WHITE, k)
    if kd > 0: strike_text(d, 420, "LE DROIT D'ÉTUDIER", 100, kd)
    if kt > 0: hit = stamp(img, "A CHANGÉ LA SCIENCE", (W / 2, 600), 110, -4, kt, GOLD)
    return dict(hit=hit, shake=hit * 0.4, flash=0.4 * max(0, 1 - kt / 0.2) if kt > 0 else 0)

def duo(img, tg, kc, ka):
    """deux panneaux de choix : CACHE (froid) / ASSUME (doré), celui qu'on prononce s'allume"""
    for x, s_, kk, col in ((318, "CACHE", kc, ICE), (762, "ASSUME", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 200 * p, 88 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(96 * p), 335 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "cache1"); ka = kM(tg, "assume1"); ke = kM(tg, "ecris"); hit = 0.0
    img.paste(CAST); J = _H(img, "choix", k, tg)
    if kc > 0: voice(img, J["head"][0], J["head"][1], tg, 1.0 if ka <= 0 else 0.0)
    topsh(img, 0.9); duo(img, tg, kc, ka); d = ImageDraw.Draw(img)
    text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    kq = kM(tg, "accentq")
    if kq > 0: TX(d, 410, "TON ACCENT, TU LE…", 88, WHITE, kq)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_question(img, d, tg, k):
    img.paste(BOUL); dim(img, 0.6); d = ImageDraw.Draw(img)
    MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0); gx, gy = proj(C + 330, 1.5); PIC(img, gx, gy, HREF / 1.5, 180, "fist", 0, tg)
    return dict(hit=0.0)

def s_you(img, d, tg, k):
    ka = kM(tg, "avenir1"); kp = kM(tg, "porte"); hit = 0.0
    img.paste(UNIV_N); d = ImageDraw.Draw(img)
    fshadow(d, W / 2 + 260, FEET, BIG_S)
    FGW(img, W / 2 + 260, FEET, BIG_S, O_POINT, tg, flip=True); d = ImageDraw.Draw(img)
    if kp > 0: gate(img, min(1, kp / 0.6)); d = ImageDraw.Draw(img)
    dim(img, 0.15); topsh(img); d = ImageDraw.Draw(img)
    text(d, (W / 2, 300), "ET TOI ?", int(150 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    if kp > 0: TX(d, 470, "UNE PORTE FERMÉE", 100, WHITE, kp)
    if ka > 0: hit = stamp(img, "VA DÉCIDER DE TON AVENIR ?", (W / 2, 610), 90, -4, ka, GOLD)
    return dict(hit=hit)

def s_abonne(img, d, tg, k):
    img.paste(PARIS_N); d = ImageDraw.Draw(img)
    dim(img, 0.5); d = ImageDraw.Draw(img)
    hit = 0.0
    FGW(img, 210, FEET + 20, SML_S, O_POINT, tg, fixed=True); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8)
    bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 420 - bh / 2, W / 2 + bw / 2, 420 + bh / 2), int(40 * sc), fill=RED)
    text(d, (W / 2 - bw / 2 + 90 * sc, 420), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 420), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 660, "DEMAIN · ÉPISODE 33", 74, GOLD, kd)
        kc = kM(tg, "gamin")
        if kc > 0:
            s1 = "LE GAMIN QUI VENDAIT DE L'EAU"; s1b = "DANS LES EMBOUTEILLAGES…"
            text(d, (W / 2, 770), typew(s1, kc, 34), fit(s1, 70, 960), WHITE, BOLD, stroke=6, scol=BG)
            if kc > 0.8: text(d, (W / 2, 860), typew(s1b, kc - 0.8, 30), fit(s1b, 70, 960), WHITE, BOLD, stroke=6, scol=BG)
            s2 = "DEVENU MEILLEUR JOUEUR D'AFRIQUE"
            kch = kM(tg, "devenu")
            if kch > 0: text(d, (W / 2, 970), typew(s2, kch, 34), fit(s2, 66, 960), GOLD, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

SCENES = {"hook": s_hook, "intro": s_intro, "enfance": s_enfance, "secret": s_secret, "accord": s_accord, "doute": s_doute,
          "cri": s_cri, "paris": s_paris, "physique": s_physique, "polonium": s_polonium, "nobel": s_nobel, "legende": s_legende,
          "abonne": s_abonne, "question": s_question, "logo": s_logo}

def PATH(typ, k, tg):
    st = SC[typ]
    if typ == "hook":     return _seg(k, [(0, 1.0, 0, 0), (10.0, 1.2, 0, 0)]) + (False,)
    if typ == "intro":    return _seg(k, [(0, 1.6, -160, 0), (1.6, 1.05, 0, 0)]) + (False,)
    if typ == "enfance":
        u = MK_("mais") - st
        if k < u: return _seg(k, [(0, 3.0, 200, 0), (max(0.5, u), 1.15, -40, 0)]) + (True,)
        return (1.0, 0.0, 0.0, 0.0, False)
    if typ == "accord":
        u = MK_("gouv") - st
        if k < u: return _seg(k, [(0, 2.2, -120, 0), (max(0.5, u), 1.05, 30, 0)]) + (True,)
        return (1.0, 0.0, 0.0, 0.0, False)
    if typ == "paris":
        u = MK_("hiver") - st
        if k < u: return _seg(k, [(0, 3.0, -220, 0), (max(0.5, u), 1.05, 60, 0)]) + (True,)
        return (1.0, 0.0, 0.0, 0.0, False)
    if typ == "physique": return _seg(k, [(0, 2.4, 160, 0), (2.0, 1.05, 0, 0)]) + (True,)
    if typ == "polonium": return _seg(k, [(0, 2.6, -140, 0), (1.6, 1.1, 0, 0)]) + (True,)
    if typ == "you":      return _seg(k, [(0, 1.35, -150, 0), (2.0, 0.95, 40, 0)]) + (False,)
    return (1.0, 0.0, 0.0, 0.0, False)

def CAMF(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1))
    dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "hook":     return (lerp(1.2, 1.05, u), lerp(40, -30, u) + hh[0], lerp(40, 0, u) + hh[1], lerp(0.06, -0.03, u), -0.03, lerp(-1.5, 0, u))
    if typ == "intro":    return (lerp(1.08, 1.18, u), lerp(-60, 60, u), hh[1], lerp(0.08, -0.05, u), 0.05, 0.0)
    if typ == "enfance":  return (lerp(1.04, 1.18, u), lerp(70, -50, u) + hh[0], hh[1], lerp(0.08, -0.05, u), 0.05, 0.0)
    if typ == "secret":   return (lerp(1.18, 1.06, u), lerp(-40, 40, u) + hh[0], lerp(-20, 10, u), lerp(-0.05, 0.05, u), -0.05, lerp(1.0, -1.0, u))
    if typ == "accord":   return (lerp(1.04, 1.16, u), lerp(50, -40, u) + hh[0], hh[1], lerp(-0.06, 0.05, u), 0.04, 0.0)
    if typ == "doute":    return (lerp(1.22, 1.08, u), lerp(80, -60, u) + hh[0], hh[1], lerp(-0.08, 0.06, u), -0.05, lerp(1.5, 0, u))
    if typ == "cri":
        kb = max(0.0, tg - M("place", 99))
        orb = math.sin(min(1, kb / 1.5) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    if typ == "paris":    return (lerp(1.12, 1.02, u), lerp(-40, 40, u) + hh[0], hh[1], lerp(0.05, -0.05, u), 0.03, 0.0)
    if typ == "physique": return (lerp(1.04, 1.16, u), lerp(-50, 50, u) + hh[0], lerp(-20, 10, u), lerp(0.07, -0.07, u), 0.05, 0.0)
    if typ == "polonium": return (lerp(1.16, 1.04, u), hh[0] * 0.5, lerp(20, -20, u), lerp(-0.05, 0.05, u), -0.04, 0.0)
    if typ == "nobel":    return (lerp(1.14, 1.04, u), lerp(40, -40, u) + hh[0], hh[1], lerp(-0.05, 0.05, u), 0.03, 0.0)
    if typ == "legende":  return (lerp(1.16, 1.04, u), lerp(-30, 30, u), lerp(30, -20, u), lerp(0.04, -0.05, u), -0.04, 1.0 * math.sin(tg * 2.5))
    if typ == "you":      return (lerp(1.06, 1.16, u), lerp(-60, 30, u) + hh[0], hh[1], lerp(0.06, -0.04, u), 0.0, 0.0)
    return None


# =============================================================== ép. 32 v2 « NÉON » (12/12/2026) — demande utilisateur : même style que sa vidéo de référence
# (pictogramme ORANGE lumineux, monde noir en FIL DE FER orange, sol quadrillé en perspective qui brille, reflet, personnages secondaires BLANCS,
#  tunnel de vitesse au cri). Inspiration de STYLE uniquement : aucun plan, texte ni objet repris de la vidéo de référence.
NE = (255, 138, 28); NE2 = (255, 190, 90); NWH = (236, 236, 240)
_CREAM = NE; SKIRT = (235, 120, 20); SKIRT2 = (255, 170, 60)

def _nbase(grid=1.0, horizon=1.0):
    img = Image.new("RGBA", (W, H), (4, 4, 6, 255)); L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    a = int(150 * grid)
    for xw in range(-3000, W + 3000, 180):
        d.line((proj(xw, 0.45), proj(xw, 40)), fill=NE + (a,), width=2)
    for z in (0.5, 0.6, 0.72, 0.86, 1.0, 1.2, 1.45, 1.75, 2.1, 2.6, 3.2, 4.0, 5.2, 7.0, 10, 16):
        y = proj(0, z)[1]; d.line((0, y, W, y), fill=NE + (int(a * min(1, 1.6 / z + 0.2)),), width=2)
    d.line((0, HOR, W, HOR), fill=NE + (int(230 * horizon),), width=4)
    return img, L

def _nfin(img, L, k=1.0):
    g = L.filter(ImageFilter.GaussianBlur(10)); g2 = L.filter(ImageFilter.GaussianBlur(30))
    img.alpha_composite(g2); img.alpha_composite(g); img.alpha_composite(L)
    _glow(img, (0, HOR - 90, W, HOR + 90), NE, 70, 40)
    return img

def _box(d, x0, x1, z0, z1, h, col=NE, w=4, a=255):
    """boîte en fil de fer posée au sol : x monde [x0,x1], profondeur [z0,z1], hauteur h (px au premier plan)"""
    P = lambda x, z, hh: (proj(x, z)[0], proj(x, z)[1] - hh / z)
    for z in (z0, z1):
        pts = [P(x0, z, 0), P(x1, z, 0), P(x1, z, h), P(x0, z, h)]
        d.line(pts + [pts[0]], fill=col + (a,), width=max(1, int(w / max(1, z * 0.6))))
    for x in (x0, x1):
        for hh in (0, h): d.line((P(x, z0, hh), P(x, z1, hh)), fill=col + (a,), width=max(1, int(w * 0.7)))

def picto(d, x, y, s, col=NWH, a=255):
    """pictogramme blanc (personnage secondaire) debout, pieds en (x, y)"""
    d.ellipse((x - 22 * s, y - 250 * s, x + 22 * s, y - 206 * s), fill=col + (a,))
    d.rounded_rectangle((x - 32 * s, y - 200 * s, x + 32 * s, y - 100 * s), int(16 * s), fill=col + (a,))
    d.rectangle((x - 28 * s, y - 110 * s, x - 6 * s, y), fill=col + (a,)); d.rectangle((x + 6 * s, y - 110 * s, x + 28 * s, y), fill=col + (a,))

def n_univ():
    img, L = _nbase(); d = ImageDraw.Draw(L)
    _box(d, 60, W - 60, 2.2, 3.4, 900, NE, 5)
    for x in range(160, W - 100, 150):
        a, b = proj(x, 2.2), proj(x, 2.2); d.line((a[0], a[1], a[0], a[1] - 820 / 2.2), fill=NE + (255,), width=4)
    t0, t1 = proj(40, 2.2), proj(W - 40, 2.2); top = t0[1] - 900 / 2.2
    d.line((t0[0], top, W / 2, top - 160, t1[0], top), fill=NE2 + (255,), width=5)
    return _nfin(img, L)

def n_warsaw():
    img, L = _nbase(); d = ImageDraw.Draw(L)
    for side in (-1, 1):
        for i, z in enumerate(np.arange(1.3, 8, 0.8)):
            hh = 700 + 160 * ((i * 3) % 4); x0 = W / 2 + side * 360; x1 = W / 2 + side * 900
            P = lambda x, zz, h: (proj(x, zz)[0], proj(x, zz)[1] - h / zz)
            q = [P(x0, z, 0), P(x0, z + 0.7, 0), P(x0, z + 0.7, hh), P((x0), z + 0.35, hh + 260), P(x0, z, hh)]
            d.line(q + [q[0]], fill=NE + (255,), width=max(2, int(5 / z * 1.4)))
            for fy in (0.3, 0.6):
                c = P(x0, z + 0.35, hh * fy); r = 26 / z
                d.rectangle((c[0] - r, c[1] - 1.6 * r, c[0] + r, c[1] + 1.6 * r), outline=NE2 + (255,), width=2)
    return _nfin(img, L)

def n_secret():
    img, L = _nbase(0.7); d = ImageDraw.Draw(L)
    _box(d, W / 2 - 330, W / 2 + 330, 1.1, 1.6, 300, NE, 5)
    for xw in (W / 2 - 520, W / 2 + 520): picto(d, proj(xw, 1.4)[0], proj(xw, 1.4)[1], 1.6 / 1.4, NWH, 230)
    img = _nfin(img, L); _glow(img, (W / 2 - 260, HOR + 60, W / 2 + 260, HOR + 360), (255, 200, 110), 160, 40)
    return img

def n_manor():
    img, L = _nbase(); d = ImageDraw.Draw(L)
    _box(d, 120, 760, 3.0, 4.0, 700, NE, 5)
    a, b = proj(120, 3.0), proj(760, 3.0); top = a[1] - 700 / 3.0
    d.line((a[0] - 30, top, (a[0] + b[0]) / 2, top - 130, b[0] + 30, top), fill=NE2 + (255,), width=5)
    for x in range(200, 700, 120): p = proj(x, 3.0); d.line((p[0], p[1], p[0], p[1] - 600 / 3.0), fill=NE + (200,), width=3)
    return _nfin(img, L)

def n_paris(night=False):
    img, L = _nbase(); d = ImageDraw.Draw(L)
    x = -40; r = np.random.default_rng(31)
    while x < W:
        w_ = r.uniform(150, 240); h_ = r.uniform(260, 420); base = HOR - 10
        d.line((x, base, x, base - h_, x + 30, base - h_ - 80, x + w_ - 30, base - h_ - 80, x + w_, base - h_, x + w_, base), fill=NE + (255,), width=4)
        for cx in (x + 40, x + w_ - 60): d.rectangle((cx, base - h_ - 130, cx + 20, base - h_ - 80), outline=NE2 + (255,), width=3)
        for wx in np.arange(x + 30, x + w_ - 40, 60): d.rectangle((wx, base - h_ + 40, wx + 26, base - h_ + 90), outline=NE + (180,), width=2)
        x += w_ + 20
    return _nfin(img, L)

def n_garret(dark=False):
    img, L = _nbase(0.5 if dark else 0.8, 0.6 if dark else 1.0); d = ImageDraw.Draw(L)
    a = 140 if dark else 255
    d.line((0, 120, W, 520), fill=NE + (a,), width=6); d.line((0, 120, 0, HOR), fill=NE + (a,), width=4)
    d.rectangle((640, 420, 900, 700), outline=NE2 + (a,), width=6); d.line((770, 420, 770, 700), fill=NE2 + (a,), width=4)
    _box(d, W / 2 - 500, W / 2 - 120, 1.3, 1.8, 260, NE, 4, a)
    img = _nfin(img, L)
    if dark: dim(img, 0.35, (0, 0, 0))
    return img

def n_amphi(gold=True):
    img, L = _nbase(1.2 if gold else 0.6); d = ImageDraw.Draw(L)
    d.rectangle((260, 220, W - 260, 620), outline=NE2 + (255,), width=8)
    rr = np.random.default_rng(3)
    for j in range(6):
        y = 270 + j * 56; x = 300
        while x < W - 320:
            l_ = rr.uniform(20, 70); d.line((x, y, x + l_, y), fill=NE + (200,), width=3); x += l_ + rr.uniform(10, 30)
    for z in (1.3, 1.8, 2.6, 3.8):
        for side in (-1, 1): _box(d, W / 2 + side * 240, W / 2 + side * 1200, z, z + 0.25, 140, NE, 3)
    img = _nfin(img, L)
    if gold: _glow(img, (0, 0, W, H), NE, 60, 80)
    return img

def n_shed(gold=False):
    img, L = _nbase(); d = ImageDraw.Draw(L)
    for z in (1.5, 2.4, 3.8):
        _box(d, W / 2 - 440, W / 2 + 440, z, z + 0.3, 280, NE, 4)
        for xw in np.arange(W / 2 - 400, W / 2 + 420, 90):
            p = proj(xw, z); s = 1 / z; y0 = p[1] - 280 * s
            d.polygon([(p[0] - 7 * s, y0 - 60 * s), (p[0] + 7 * s, y0 - 60 * s), (p[0] + 7 * s, y0 - 30 * s), (p[0] + 24 * s, y0), (p[0] - 24 * s, y0), (p[0] - 7 * s, y0 - 30 * s)], outline=(VIAL if gold else NE2) + (255,), fill=(VIAL + (160,)) if gold else None)
    img = _nfin(img, L)
    if gold: _glow(img, (0, HOR - 300, W, HOR + 300), VIAL, 70, 60)
    return img

def n_cere():
    img, L = _nbase(1.1); d = ImageDraw.Draw(L)
    for x in (180, 400, 680, 900): p = proj(x, 3.0); d.line((p[0], p[1], p[0], p[1] - 1300 / 3.0), fill=NE + (255,), width=5)
    rr = np.random.default_rng(55)
    for _ in range(26):
        z = rr.uniform(1.2, 3.2); side = 1 if rr.random() < 0.5 else -1; xw = W / 2 + side * rr.uniform(380, 1000)
        p = proj(xw, z); picto(d, p[0], p[1], 1.4 / z, NWH, 210)
    return _nfin(img, L)

def n_stairs():
    """escalier de lumière qui monte en spirale vers un cercle doré (sommet), fond étoilé noir"""
    img, L = _nbase(0.6); d = ImageDraw.Draw(L)
    _stars(ImageDraw.Draw(img), 120, 800, 9, (200, 200, 220))
    for i in range(34):
        u = i / 34; a = u * 3.6; r = 420 * (1 - u * 0.7)
        cx, cy = W / 2 + r * math.cos(a), 1500 - u * 1150 + 60 * math.sin(a)
        w = 120 * (1 - u * 0.6); d.line((cx - w, cy, cx + w, cy - 8), fill=NE + (255,), width=max(2, int(6 * (1 - u * 0.6))))
    d.ellipse((W / 2 - 110, 230, W / 2 + 110, 310), outline=NE2 + (255,), width=6)
    img = _nfin(img, L); _glow(img, (W / 2 - 300, 120, W / 2 + 300, 420), NE2, 150, 50)
    return img

WARSAW = n_warsaw(); UNIV_N = n_univ(); SECRET = n_secret(); MANOR = n_manor(); PARIS = n_paris(); PARIS_N = n_paris(True)
SHED_D = n_shed(False); SHED_G = n_shed(True); GARRET = n_garret(); GARRET_D = n_garret(True)
AMPHI_D = n_amphi(False); AMPHI_G = n_amphi(True); CERE = n_cere(); COSMOS = n_stairs()
GARD_ARR = np.asarray(GARRET_D.convert("RGB")).astype(np.float32); AMPG_ARR = np.asarray(AMPHI_G.convert("RGB")).astype(np.float32)
STAD_AMAT = COSMOS

def tunnel(img, tg, a):
    """tunnel de vitesse : rayons orange qui filent depuis le centre"""
    if a <= 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    rr = np.random.default_rng(int(tg * 30) % 997)
    for _ in range(70):
        ang = rr.uniform(0, 2 * math.pi); r0 = rr.uniform(80, 500); r1 = r0 + rr.uniform(200, 900)
        d.line((W / 2 + r0 * math.cos(ang), 760 + r0 * math.sin(ang), W / 2 + r1 * math.cos(ang), 760 + r1 * math.sin(ang)), fill=NE + (int(220 * a),), width=int(rr.uniform(3, 12)))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(3))); img.alpha_composite(L)

def bigword(img, d, w1, w2, k, dur=0.9):
    """écran de mots géants blancs sur noir (rupture plein écran)"""
    if k <= 0 or k > dur: return False
    img.paste((4, 4, 6, 255), (0, 0, W, H)); d = ImageDraw.Draw(img)
    sc = 1 + 0.25 * (1 - eout(k / 0.15))
    text(d, (W / 2, 820), w1, fit(w1, int(170 * sc), 980), WHITE, BOLD)
    if w2: text(d, (W / 2, 1010), w2, fit(w2, int(170 * sc), 980), NE, BOLD)
    return True

_s_cri0 = s_cri
def s_cri(img, d, tg, k):
    r = _s_cri0(img, d, tg, k); kr = kM(tg, "place")
    if kr > 0: tunnel(img, tg, max(0, 1 - kr / 0.9))
    return r

_s_enf0 = s_enfance
def s_enfance(img, d, tg, k):
    kf = kM(tg, "femmes2") - 0.45
    if bigword(img, d, "INTERDITE", "AUX FEMMES", kf, 0.8): return dict(hit=max(0, 1 - kf / 0.2))
    return _s_enf0(img, d, tg, k)

_s_nob0 = s_nobel
def s_nobel(img, d, tg, k):
    kf = kM(tg, "femme")
    if bigword(img, d, "1re FEMME", "RÉCOMPENSÉE", kf, 0.85): return dict(hit=max(0, 1 - kf / 0.2), shake=0.3)
    return _s_nob0(img, d, tg, k)

DRK = NE
SCENES.update({"cri": s_cri, "enfance": s_enfance, "nobel": s_nobel})


# =============================================================== ép. 32 v3 « MARCHE HUMAINE » (12/12/2026) — retour utilisateur :
# « prends la manière dont il DÉPLACE le personnage : il se déplace comme un humain à l'intérieur d'un champ ».
# Nouveau personnage PICTOGRAMME 3D (tête ronde séparée, tronc arrondi, membres épais) avec un vrai cycle de MARCHE humain
# (balancier bras/jambes opposés, genou qui plie en phase d'oscillation, rebond du bassin 2×/cycle, roulis du bassin, buste penché),
# COURSE, MONTÉE D'ESCALIER, assis, debout qui respire ; il VOYAGE réellement dans le décor (profondeur + latéral, pieds qui ne glissent pas :
# la phase du pas suit la distance parcourue), se tourne dans la direction de la marche (vue de dos / de profil / de face),
# REFLET sur le sol noir brillant, halo, et la CAMÉRA le SUIT (travelling). Personnages secondaires = mêmes pictogrammes en BLANC.
PX_M = 329.0; Z_M = 3.34      # 1 m = 329 unités latérales ; 1 unité de profondeur = 3,34 m
HREF = 560.0                   # hauteur du personnage (px) à z = 1

def _pose(act, ph, tg):
    """angles (degrés) : t=cuisse (+ = vers l'avant), f=flexion du genou, a=bras (+ avant), e=flexion du coude ; lean, bob, sway, roll"""
    s, c = math.sin(ph), math.cos(ph)
    P = dict(tL=0, fL=4, tR=0, fR=4, aL=0, eL=8, aR=0, eR=8, sL=8, sR=8, lean=0, bob=0, sway=0, yawb=0, head=0)
    if act == "walk":
        P.update(tR=26 * s, tL=-26 * s, fR=6 + 42 * max(0, c) ** 1.4, fL=6 + 42 * max(0, -c) ** 1.4,
                 aR=-22 * s, aL=22 * s, eR=14 + 8 * max(0, -s), eL=14 + 8 * max(0, s), lean=4, bob=-0.014 * math.cos(2 * ph), sway=0.012 * s, yawb=7 * s)
    elif act == "run":
        P.update(tR=42 * s, tL=-42 * s, fR=20 + 85 * max(0, c) ** 1.2, fL=20 + 85 * max(0, -c) ** 1.2,
                 aR=-55 * s, aL=55 * s, eR=85, eL=85, lean=13, bob=0.03 * abs(math.sin(ph)) - 0.015, sway=0.01 * s, yawb=10 * s)
    elif act == "climb":
        P.update(tR=30 + 30 * s, tL=30 - 30 * s, fR=20 + 70 * max(0, c), fL=20 + 70 * max(0, -c),
                 aR=-25 * s, aL=25 * s, eR=20, eL=20, lean=10, bob=-0.02 * math.cos(2 * ph), yawb=5 * s)
    elif act in ("idle", "hold", "book", "point", "fist", "wave", "raise", "sad_stand"):
        b = math.sin(tg * 2.2)
        P.update(aR=4, aL=-4, eR=10, eL=10, bob=0.004 * b, sL=10, sR=10)
        if act == "book": P.update(aR=55, eR=70, aL=50, eL=75, sR=4, sL=4, head=12)
        if act == "point": P.update(aR=88 + 2 * b, eR=0, sR=4)
        if act == "fist": P.update(aR=175, eR=10 + 6 * b, sR=12, lean=-4)
        if act == "raise": P.update(aR=160, eR=20, aL=160, eL=20, sR=18, sL=18, lean=-5)
        if act == "hold": P.update(aR=135 + 3 * b, eR=35, sR=6, head=-12)
        if act == "wave": P.update(aR=150 + 18 * math.sin(tg * 7), eR=30, sR=20)
        if act == "sad_stand": P.update(lean=14, head=25, aR=-4, aL=4)
    elif act in ("sit", "write", "sad", "cold"):
        b = math.sin(tg * 2.0)
        P.update(tR=88, tL=88, fR=92, fL=92, bob=-0.24, lean=6 + 2 * b)
        if act == "write": P.update(aR=62, eR=55 + 12 * math.sin(tg * 9), aL=55, eL=60, lean=18, head=18)
        if act == "sad": P.update(lean=28, head=30, aR=40, eR=80, aL=40, eL=80)
        if act == "cold": P.update(lean=16, aR=30, eR=120 + 8 * math.sin(tg * 14), aL=30, eL=120 - 8 * math.sin(tg * 14), sR=-20, sL=-20, head=10)
    return P

def _joints(P):
    """squelette en coordonnées corps (unité = hauteur, y vers le haut, z vers l'avant)"""
    R = math.radians
    J = {}
    pel = (P["sway"], 0.52 + P["bob"], 0.0)
    lean = R(P["lean"]); yb = R(P["yawb"])
    def rot_y(v, a): return (v[0] * math.cos(a) + v[2] * math.sin(a), v[1], -v[0] * math.sin(a) + v[2] * math.cos(a))
    def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
    chest = add(pel, (0, 0.28 * math.cos(lean), 0.28 * math.sin(lean)))
    neck = add(pel, (0, 0.33 * math.cos(lean), 0.33 * math.sin(lean)))
    hlean = lean + R(P["head"]) * 0.5
    head = add(neck, (0, 0.135 * math.cos(hlean), 0.135 * math.sin(hlean) + 0.01))
    J["pel"], J["chest"], J["head"] = pel, chest, head
    for side, sg in (("L", -1), ("R", 1)):
        hip = add(pel, rot_y((sg * 0.075, 0, 0), -yb * 0.6))
        a = R(P["t" + side]); f = R(P["f" + side])
        knee = add(hip, (0, -0.245 * math.cos(a), 0.245 * math.sin(a)))
        foot = add(knee, (0, -0.245 * math.cos(a - f), 0.245 * math.sin(a - f)))
        J["hip" + side], J["knee" + side], J["foot" + side] = hip, knee, foot
        sh = add(chest, rot_y((sg * 0.165, -0.015, 0), yb))
        aa = R(P["a" + side]); ee = R(P["e" + side]); ab = R(P["s" + side]) * sg
        el = add(sh, (0.17 * math.sin(ab) * math.cos(aa) if False else 0.17 * math.sin(ab), -0.17 * math.cos(aa) * math.cos(ab), 0.17 * math.sin(aa)))
        hd = add(el, (0.03 * sg * 0, -0.16 * math.cos(aa + ee), 0.16 * math.sin(aa + ee)))
        J["sh" + side], J["el" + side], J["hand" + side] = sh, el, hd
    return J

def PIC(img, gx, gy, hpx, theta, act, ph, tg, col=None, refl=True, skirt=False, item=None, glow=True, alpha=255):
    """dessine le pictogramme 3D : (gx, gy) = point au sol à l'écran, hpx = hauteur en px, theta = cap (0 = de dos, 90 = vers la droite, 180 = de face)"""
    col = col or NE
    P = _pose(act, ph, tg); J = _joints(P)
    th = math.radians(theta); ct, st_ = math.cos(th), math.sin(th)
    def pr(p):
        X = p[0] * ct + p[2] * st_; Zr = -p[0] * st_ + p[2] * ct
        return (gx + X * hpx, gy - p[1] * hpx, Zr)
    Q_ = {k: pr(v) for k, v in J.items()}
    pad = int(hpx * 0.9)
    bw, bh = int(hpx * 1.8), int(hpx * 1.35)
    ox, oy = gx - bw / 2, gy - hpx * 1.15
    lay = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    L = lambda p: (p[0] - ox, p[1] - oy)
    dark = mix(col, (0, 0, 0), 0.28); lite = mix(col, (255, 255, 255), 0.22)
    def cap(a, b, w, c):
        A, B = L(a), L(b); d.line((A, B), fill=c + (alpha,), width=max(2, int(w)))
        r = w / 2
        for q in (A, B): d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=c + (alpha,))
    wl, wa = 0.115 * hpx, 0.085 * hpx
    tw = (0.27 * abs(ct) + 0.17 * abs(st_)) * hpx
    limbs = []
    for sd in "LR":
        limbs.append(((Q_["hip" + sd][2] + Q_["knee" + sd][2] + Q_["foot" + sd][2]) / 3, "leg", sd))
        limbs.append(((Q_["sh" + sd][2] + Q_["el" + sd][2] + Q_["hand" + sd][2]) / 3, "arm", sd))
    torso_z = (Q_["pel"][2] + Q_["chest"][2]) / 2
    limbs.append((torso_z, "torso", ""))
    limbs.sort(key=lambda t: -t[0])
    for zz, kind, sd in limbs:
        c = dark if zz > torso_z + 0.01 else col
        if kind == "leg":
            cap(Q_["hip" + sd], Q_["knee" + sd], wl, c); cap(Q_["knee" + sd], Q_["foot" + sd], wl * 0.92, c)
        elif kind == "arm":
            cap(Q_["sh" + sd], Q_["el" + sd], wa, c); cap(Q_["el" + sd], Q_["hand" + sd], wa * 0.9, c)
        else:
            A, B = Q_["pel"], Q_["chest"]
            ax_, ay_ = L(A); bx_, by_ = L(B)
            vx, vy = bx_ - ax_, by_ - ay_; n_ = math.hypot(vx, vy) + 1e-6; ux, uy = vx / n_, vy / n_; nx_, ny_ = -uy, ux
            hw, hb = tw / 2, tw * 0.44
            top = (bx_ + ux * 0.035 * hpx, by_ + uy * 0.035 * hpx); bot = (ax_ - ux * 0.03 * hpx, ay_ - uy * 0.03 * hpx)
            rr_ = 0.045 * hpx
            poly = [(top[0] + nx_ * (hw - rr_), top[1] + ny_ * (hw - rr_)), (top[0] - nx_ * (hw - rr_), top[1] - ny_ * (hw - rr_))]
            d.polygon([(top[0] + nx_ * hw - ux * rr_, top[1] + ny_ * hw - uy * rr_), (top[0] - nx_ * hw - ux * rr_, top[1] - ny_ * hw - uy * rr_),
                       (bot[0] - nx_ * hb, bot[1] - ny_ * hb), (bot[0] + nx_ * hb, bot[1] + ny_ * hb)], fill=col + (alpha,))
            d.line(poly, fill=col + (alpha,), width=int(2 * rr_) + 1)
            for q in poly: d.ellipse((q[0] - rr_, q[1] - rr_, q[0] + rr_, q[1] + rr_), fill=col + (alpha,))
            d.ellipse((bot[0] - hb, bot[1] - 0.04 * hpx, bot[0] + hb, bot[1] + 0.04 * hpx), fill=col + (alpha,))
            if skirt:
                hx, hy = L(A); kx = (Q_["kneeL"][0] + Q_["kneeR"][0]) / 2 - ox; ky = max(Q_["kneeL"][1], Q_["kneeR"][1]) - oy - 0.03 * hpx
                sw = tw * 0.46; bwid = max(abs(Q_["kneeL"][0] - Q_["kneeR"][0]) / 2 + 0.07 * hpx, sw * 1.5)
                d.polygon([(hx - sw, hy - 0.03 * hpx), (hx + sw, hy - 0.03 * hpx), (kx + bwid, ky), (kx - bwid, ky)], fill=mix(col, (255, 255, 255), 0.1) + (alpha,))
    hc = L(Q_["head"]); hr = 0.082 * hpx
    if skirt:   # chignon (derrière la tête, côté opposé au regard)
        bx_ = hc[0] - st_ * 0.06 * hpx; by_ = hc[1] - 0.02 * hpx
        d.ellipse((bx_ - hr * 0.5, by_ - hr * 0.5, bx_ + hr * 0.5, by_ + hr * 0.5), fill=(dark if ct > -0.2 else col) + (alpha,))
    d.ellipse((hc[0] - hr, hc[1] - hr, hc[0] + hr, hc[1] + hr), fill=col + (alpha,))
    if item == "book" and act in ("walk", "run", "climb"): item = None
    if item:
        hd = L(Q_["handR"])
        if item == "book":
            d.rectangle((hd[0] - 0.05 * hpx, hd[1] - 0.035 * hpx, hd[0] + 0.05 * hpx, hd[1] + 0.02 * hpx), fill=(245, 240, 225, 255))
        elif item in ("flask", "glow"):
            s_ = hpx / 560
            d.polygon([(hd[0] - 6 * s_, hd[1] - 34 * s_), (hd[0] + 6 * s_, hd[1] - 34 * s_), (hd[0] + 6 * s_, hd[1] - 16 * s_), (hd[0] + 20 * s_, hd[1] + 6 * s_), (hd[0] - 20 * s_, hd[1] + 6 * s_), (hd[0] - 6 * s_, hd[1] - 16 * s_)], fill=VIAL + (255,), outline=(230, 255, 245, 255))
        elif item == "suit":
            hd = L(Q_["handL"]) if False else hd
            d.rounded_rectangle((hd[0] - 0.07 * hpx, hd[1], hd[0] + 0.07 * hpx, hd[1] + 0.1 * hpx), int(0.012 * hpx), fill=(250, 220, 170, 255))
    if refl:   # reflet sur le sol brillant
        r_ = lay.transpose(Image.FLIP_TOP_BOTTOM)
        gy_l = gy - oy
        rr = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); rr.paste(r_, (0, int(2 * gy_l - bh)), r_) if 2 * gy_l - bh > -bh else None
        a_ = np.asarray(rr).copy(); a_[..., 3] = (a_[..., 3] * 0.32).astype(np.uint8)
        fade = np.clip(1 - (np.arange(bh)[:, None] - gy_l) / (0.6 * hpx), 0, 1); a_[..., 3] = (a_[..., 3] * fade).astype(np.uint8)
        rr = Image.fromarray(a_).filter(ImageFilter.GaussianBlur(max(1, hpx / 120)))
        img.alpha_composite(rr, (int(ox), int(oy)))
    if glow:
        g = lay.filter(ImageFilter.GaussianBlur(max(2, hpx / 40)))
        img.alpha_composite(g, (int(ox), int(oy)))
    img.alpha_composite(lay, (int(ox), int(oy)))
    if item == "glow":
        hd = Q_["handR"]; _glow(img, (hd[0] - 0.12 * hpx, hd[1] - 0.16 * hpx, hd[0] + 0.12 * hpx, hd[1] + 0.06 * hpx), VIAL, 150, int(hpx / 50) + 4)
    _glow(img, (gx - 0.25 * hpx, gy - 0.05 * hpx, gx + 0.25 * hpx, gy + 0.05 * hpx), col, 90, int(hpx / 30) + 2)
    return Q_

def track(k, pts):
    """pts = [(t, xw, z, act, cap)] ; renvoie xw, z, cap, act, phase. Entre deux points différents : déplacement (act = celui du point d'arrivée,
    'walk' par défaut) ; deux points identiques : immobile (act, cap du point). La phase suit la distance (pieds qui ne glissent pas)."""
    dist = 0.0; prev_th = pts[0][4] if pts[0][4] is not None else 0.0
    if k <= pts[0][0]:
        a = pts[0]; return a[1], a[2], prev_th, (a[3] or "idle"), 0.0
    for a, b in zip(pts, pts[1:]):
        dx = (b[1] - a[1]) / PX_M; dz = (b[2] - a[2]) * Z_M; seg = math.hypot(dx, dz); dur = max(1e-3, b[0] - a[0])
        mv = seg > 0.02
        th = math.degrees(math.atan2(dx, dz)) if mv else (b[4] if b[4] is not None else prev_th)
        if k <= b[0]:
            u = (k - a[0]) / dur
            if mv:
                ue = u
                act = b[3] or "walk"; stride = 2.6 if act == "run" else (0.9 if act == "climb" else 1.4)
                return lerp(a[1], b[1], ue), lerp(a[2], b[2], ue), th, act, (dist + seg * ue) / stride * 2 * math.pi
            tt = min(1, (k - a[0]) / 0.35); thh = prev_th + ((th - prev_th + 180) % 360 - 180) * ease(tt)
            return b[1], b[2], thh, (b[3] or "idle"), dist / 1.4 * 2 * math.pi
        dist += seg; prev_th = th
    b = pts[-1]; return b[1], b[2], (b[4] if b[4] is not None else prev_th), (b[3] or "idle"), dist / 1.4 * 2 * math.pi

def HERO(img, k, pts, tg, item=None, col=None, hscale=1.0, skirt=True):
    xw, z, th, act, ph = track(k, pts)
    gx, gy = proj(xw, z)
    return PIC(img, gx, gy, HREF * hscale / z, th, act, ph, tg, col=col, skirt=skirt, item=item)

CHAR = {}   # type de scène -> fonction k -> trajectoire (pour que la caméra suive)
def _follow(typ, k, base):
    """caméra qui suit le personnage : zoom + panoramique pour le garder vers le centre"""
    f = CHAR.get(typ)
    if not f or base is None: return base
    pts = f(k)
    if not pts: return base
    xw, z, th, act, ph = track(k, pts)
    gx, gy = proj(xw, z); hpx = HREF / z
    zc, px, py, yaw, pitch, roll = base
    zc = max(zc, 1.08)
    tx, ty = W / 2, 1180
    px = 0.65 * (tx - W / 2 - zc * (gx - W / 2)); py = 0.5 * (ty - H / 2 - zc * (gy - 0.45 * hpx - H / 2))
    px = max(-260, min(260, px)); py = max(-220, min(220, py))
    return (zc, px, py, yaw, pitch, roll)

def RM(name, typ): return M(name, 99) - SC[typ]
C = W / 2
def ch_hook(k):
    if k < RM("auj", "hook"): return [(0, C - 40, 0.9, None, 0), (2.6, C, 1.75, "walk", None), (3.0, C, 1.75, "idle", 0), (3.6, C, 1.75, "sad_stand", 180)]
    return None
def ch_intro(k): return [(0, C - 520, 3.2, None, 150), (2.6, C - 40, 1.25, "walk", None), (3.0, C - 40, 1.25, "hold", 180)]
def ch_enf(k):
    m = RM("mais", "enfance")
    if k < m: return [(0, C + 60, 4.2, None, 180), (m, C - 20, 1.35, "walk", None)]
    return [(m, C - 60, 0.9, None, 0), (m + 1.6, C, 1.6, "walk", None), (m + 2.0, C, 1.6, "idle", 0)]
def ch_secret(k): return [(0, C + 560, 1.35, None, 270), (1.3, C + 60, 1.25, "walk", None), (1.5, C + 60, 1.25, "write", 180)]
def ch_accord(k):
    g = RM("gouv", "accord")
    if k < g: return [(0, C + 200, 0.95, None, 0), (g, C + 80, 2.3, "walk", None)]
    return [(g, C - 120, 1.15, None, 180), (g + 5, C - 120, 1.15, "book", 180)]
def ch_doute(k): return [(0, C - 30, 1.05, "sad", 180), (9, C - 30, 1.05, "sad", 180)]
def ch_cri(k):
    p = RM("place", "cri"); b = K["boom"] - SC["cri"]
    return [(0, C, 1.25, "sad", 180), (max(0.05, b), C, 1.25, "sad", 180), (b + 0.12, C, 1.25, "idle", 180), (p, C, 1.25, "fist", 180), (p + 0.25, C, 1.25, "fist", 180), (p + 1.6, C, 0.62, "run", None)]
def ch_paris(k):
    h = RM("hiver", "paris")
    if k < h: return [(0, C - 700, 1.5, None, 90), (h, C + 520, 1.5, "walk", None)]
    e = RM("etudie", "paris")
    return [(h, C - 160, 1.1, "cold", 180), (e, C - 160, 1.1, "cold", 180), (e + 0.1, C - 160, 1.1, "write", 180), (e + 9, C - 160, 1.1, "write", 180)]
def ch_phys(k): return [(0, C, 0.85, None, 0), (2.0, C, 2.1, "walk", None), (2.3, C, 2.1, "raise", 180)]
def ch_polo(k):
    e = RM("element", "polonium")
    return [(0, C + 520, 2.6, None, 220), (e, C - 40, 1.2, "walk", None), (e + 0.3, C - 40, 1.2, "hold", 180)]
def ch_nobel(k):
    t11 = RM("1911", "nobel")
    return [(0, C, 0.8, None, 0), (t11 - 0.4, C, 2.2, "walk", None), (t11 + 0.2, C, 2.2, "wave", 180), (t11 + 9, C, 2.2, "raise", 180)]
def ch_you(k):
    p = RM("porte", "you")
    return [(0, C + 360, 1.6, None, 0), (max(0.6, p), C + 120, 1.9, "walk", None), (p + 0.4, C + 120, 1.9, "point", 180), (p + 9, C + 120, 1.9, "point", 180)]
def ch_abonne(k): return [(0, C - 760, 1.25, None, 90), (2.4, C - 300, 1.25, "walk", None), (2.6, C - 300, 1.25, "point", 120), (9, C - 300, 1.25, "point", 120)]
CHAR.update({"hook": ch_hook, "intro": ch_intro, "enfance": ch_enf, "secret": ch_secret, "accord": ch_accord, "doute": ch_doute, "cri": ch_cri,
             "paris": ch_paris, "physique": ch_phys, "polonium": ch_polo, "nobel": ch_nobel, "you": ch_you, "abonne": ch_abonne})

def crowd(img, tg, n=18, seed=55, turn=0.0):
    rr = np.random.default_rng(seed)
    for _ in range(n):
        z = rr.uniform(1.0, 3.4); side = 1 if rr.random() < 0.5 else -1; xw = C + side * rr.uniform(330, 950)
        gx, gy = proj(xw, z); th = 180 if rr.random() < 0.7 else 0
        th = th + turn * (90 if side > 0 else -90) * (1 if th == 180 else -1)
        PIC(img, gx, gy, HREF * 0.97 / z, th, "idle", 0, tg + rr.uniform(0, 6), col=NWH, skirt=False, glow=False, alpha=235)

def _H(img, typ, k, tg, item=None):
    pts = CHAR[typ](k); return HERO(img, k, pts, tg, item=item)

def s_hook(img, d, tg, k):
    ka = kM(tg, "auj"); hit = 0.0
    if ka <= 0:
        img.paste(UNIV_N); d = ImageDraw.Draw(img); snow(d, tg, 0.5)
        _H(img, "hook", k, tg, "book"); d = ImageDraw.Draw(img)
        kf = kM(tg, "femmes1"); gate(img, min(1, max(0, kf + 0.4) / 0.6)); d = ImageDraw.Draw(img)
        topsh(img); d = ImageDraw.Draw(img); series_banner(d, tg)
        sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
        text(d, (W / 2, 400), "PAS LE DROIT", fit("PAS LE DROIT", int(140 * sc), 980), ORANGE, BOLD, stroke=10, scol=BG)
        text(d, (W / 2, 540), "D'ÉTUDIER ?", fit("D'ÉTUDIER ?", int(140 * sc), 980), ORANGE, BOLD, stroke=10, scol=BG)
        if kf > 0: hit = stamp(img, "INTERDITE AUX FEMMES", (W / 2, 720), 100, -6, kf, RED2)
        return dict(hit=hit, shake=hit * 0.8)
    img.paste(COSMOS); d = ImageDraw.Draw(img)
    PIC(img, C, 1560, 520, 180, "hold", 0, tg, skirt=True, item="glow"); d = ImageDraw.Draw(img)
    topsh(img, 0.8); d = ImageDraw.Draw(img); series_banner(d, tg)
    TX(d, 300, "AUJOURD'HUI…", 110, WHITE, ka)
    kl = kM(tg, "entier")
    if kl > 0: hit = stamp(img, "CONNUE DANS LE MONDE ENTIER", (W / 2, 470), 84, -4, kl, GOLD)
    return dict(hit=hit, flash=0.5 * max(0, 1 - ka / 0.25))

def s_intro(img, d, tg, k):
    img.paste(SHED_G); d = ImageDraw.Draw(img)
    _H(img, "intro", k, tg, "glow"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 300, "ILS ONT FAILLI ABANDONNER", 74, WHITE, k)
    TX(d, 420, "ÉPISODE 32", 110, GOLD, kM(tg, "ep"))
    TX(d, 560, "L'HISTOIRE VRAIE", 90, WHITE, kM(tg, "hist"))
    TX(d, 670, "DE LA FEMME QUI A FORCÉ LES PORTES", 56, AMBER, kM(tg, "hist") - 0.4)
    TX(d, 740, "DE LA SCIENCE", 56, AMBER, kM(tg, "hist") - 0.6)
    return dict(hit=0.0)

def s_enfance(img, d, tg, k):
    km = kM(tg, "mais"); hit = 0.0
    kf = kM(tg, "femmes2") - 0.45
    if km <= 0:
        img.paste(WARSAW); d = ImageDraw.Draw(img); snow(d, tg, 0.7)
        _H(img, "enfance", k, tg, "book"); d = ImageDraw.Draw(img)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        badge(d, W / 2, 330, "1867", k, GOLD, 120)
        kv = kM(tg, "varsovie")
        if kv > 0: hit = stamp(img, "VARSOVIE", (W / 2, 520), 130, -5, kv, NE2)
        if kM(tg, "pologne") > 0: TX(d, 680, "POLOGNE", 80, WHITE, kM(tg, "pologne"))
        return dict(hit=hit, shake=hit * 0.3)
    img.paste(UNIV_N); d = ImageDraw.Draw(img); snow(d, tg, 0.5)
    _H(img, "enfance", k, tg); d = ImageDraw.Draw(img)
    kf0 = kM(tg, "femmes2"); gate(img, min(1, max(0, kf0 + 0.3) / 0.5)); d = ImageDraw.Draw(img)
    topsh(img); d = ImageDraw.Draw(img)
    TX(d, 280, "À L'ÉPOQUE, DANS SON PAYS…", 66, WHITE, km)
    if kM(tg, "univ2") > 0: TX(d, 400, "L'UNIVERSITÉ", 110, ICE, kM(tg, "univ2"))
    if kf0 > 0: hit = stamp(img, "INTERDITE AUX FEMMES", (W / 2, 570), 104, -6, kf0, RED2)
    return dict(hit=hit, shake=hit * 0.8)

def s_secret(img, d, tg, k):
    img.paste(SECRET); d = ImageDraw.Draw(img)
    _H(img, "secret", k, tg, "book" if k > 1.4 else None); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 280, "ALORS ELLE SUIT DES COURS", 74, WHITE, k)
    ks = kM(tg, "secret"); hit = 0.0
    if ks > 0: hit = stamp(img, "EN SECRET", (W / 2, 450), 150, -6, ks, RED2)
    if kM(tg, "soir") > 0: TX(d, 640, "LE SOIR, DANS DES APPARTEMENTS", 62, AMBER, kM(tg, "soir"))
    return dict(hit=hit, shake=hit * 0.5)

def s_accord(img, d, tg, k):
    kg = kM(tg, "gouv"); hit = 0.0
    img.paste(MANOR); d = ImageDraw.Draw(img)
    ks = kM(tg, "soeur")
    if ks > -0.3:   # la sœur (pictogramme blanc) part vers l'horizon, à gauche : direction Paris
        u = max(0, ks + 0.3); xw = C - 250 - 260 * u; z = 1.3 + 0.55 * u
        if z < 6: gx, gy = proj(xw, z); PIC(img, gx, gy, HREF / z, math.degrees(math.atan2(-260 / PX_M, 0.55 * Z_M)), "walk", u * 3.0 * 2 * math.pi / 1.4 * 0.75, tg, col=NWH, skirt=True, glow=False); d = ImageDraw.Draw(img)
    _H(img, "accord", k, tg, "book" if kg > 0 else None); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    if kg <= 0:
        TX(d, 300, "UN ACCORD", 120, WHITE, k)
        if ks > 0: TX(d, 440, "AVEC SA SŒUR", 96, GOLD, ks)
        return dict(hit=0.0)
    hit = stamp(img, "GOUVERNANTE", (W / 2, 330), 140, -5, kg, ORANGE)
    km = kM(tg, "medecine")
    if km > 0: TX(d, 520, "POUR PAYER LES ÉTUDES", 72, WHITE, km)
    if km > 0.3: TX(d, 610, "DE SA SŒUR À PARIS", 72, WHITE, km - 0.3)
    kt = kM(tg, "tour")
    if kt > 0: hit = max(hit, stamp(img, "ENSUITE, CE SERA SON TOUR", (W / 2, 780), 74, -4, kt, GOLD))
    return dict(hit=hit, shake=hit * 0.4)

def s_doute(img, d, tg, k):
    km = kM(tg, "moi"); hit = 0.0
    img.paste(GARRET_D); d = ImageDraw.Draw(img)
    _H(img, "doute", k, tg); d = ImageDraw.Draw(img)
    dim(img, 0.2); topsh(img); d = ImageDraw.Draw(img)
    TX(d, 300, "ELLE AURAIT PU SE DIRE…", 78, WHITE, k)
    ki = kM(tg, "science1")
    if ki > 0: TX(d, 440, "« LA SCIENCE,", 110, ICE, ki)
    if km > 0: hit = stamp(img, "CE N'EST PAS POUR MOI »", (W / 2, 600), 88, -6, km, RED2)
    return dict(hit=hit)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); kr = kM(tg, "place")
    c = (W / 2, 700)
    r = eout(max(0, kr) / 0.9) * 2400 if kr > 0 else 0
    img.paste(reveal(GARD_ARR, AMPG_ARR, c, r)); d = ImageDraw.Draw(img)
    rays(img, min(1, max(0, kr) / 0.5)); d = ImageDraw.Draw(img)
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.14, 1.25); d = ImageDraw.Draw(img)
    burst(d, c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    if kr > 0: tunnel(img, tg, max(0, 1 - kr / 1.2))
    _H(img, "cri", k, tg); d = ImageDraw.Draw(img)
    topsh(img, 0.7); d = ImageDraw.Draw(img)
    hit = max(0, 1 - kk / 0.3) if kk > 0 else 0
    e = eout(kk / 0.22) if kk > 0 else 0
    x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr) / 0.22))
    f1 = fit("ALORS ELLE VA", 130, 980); f2 = pop(kr, fit("PRENDRE SA PLACE !", 130, 980), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0)
        if kb_ > 0: text(d, (x1 + o, 380), "ALORS ELLE VA", f1, cc, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
        if kr > 0: text(d, (x2 - o, 540), "PRENDRE SA PLACE !", f2, cc if cc != WHITE else GOLD, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_paris(img, d, tg, k):
    kh = kM(tg, "hiver"); hit = 0.0
    if kh <= 0:
        img.paste(PARIS); d = ImageDraw.Draw(img)
        _H(img, "paris", k, tg, "suit"); d = ImageDraw.Draw(img)
        topsh(img, 0.85); d = ImageDraw.Draw(img)
        badge(d, W / 2, 330, "OCT. 1891", k, GOLD, 140)
        kp = kM(tg, "paris2")
        if kp > 0: hit = stamp(img, "PARIS", (W / 2, 540), 160, -5, kp, NE2)
        return dict(hit=hit, shake=hit * 0.3)
    img.paste(GARRET); d = ImageDraw.Draw(img); snow(d, tg, 0.5)
    ke = kM(tg, "etudie")
    _H(img, "paris", k, tg, "book" if ke > 0 else None); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 280, "L'HIVER, DANS SA PETITE CHAMBRE", 64, WHITE, kh)
    kv = kM(tg, "vetements")
    if kv > 0: TX(d, 400, "TOUS SES VÊTEMENTS SUR ELLE", 66, ICE, kv)
    if kv > 0.3: TX(d, 480, "POUR AVOIR CHAUD", 66, ICE, kv - 0.3)
    if ke > 0: hit = stamp(img, "ET ELLE ÉTUDIE", (W / 2, 660), 120, -5, ke, GOLD)
    return dict(hit=hit, shake=hit * 0.4)

def s_physique(img, d, tg, k):
    img.paste(AMPHI_G); d = ImageDraw.Draw(img)
    _H(img, "physique", k, tg); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    badge(d, W / 2, 330, "1893", k, GOLD, 120); hit = 0.0
    kp = kM(tg, "physique")
    if kp > 0: confetti(d, kp * 0.5, 0.5)
    if kM(tg, "premiere1") > 0: hit = stamp(img, "1re EN PHYSIQUE", (W / 2, 540), 130, -5, kM(tg, "premiere1"), NE)
    return dict(hit=hit, shake=hit * 0.4)

def s_polonium(img, d, tg, k):
    ke = kM(tg, "element"); kp = kM(tg, "polonium"); hit = 0.0
    img.paste(SHED_G if ke > 0 else SHED_D); d = ImageDraw.Draw(img)
    _H(img, "polonium", k, tg, "glow" if ke > 0 else "flask"); d = ImageDraw.Draw(img)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    badge(d, W / 2, 330, "1898", k, GOLD, 120)
    if ke > 0: TX(d, 510, "UN NOUVEL ÉLÉMENT", 90, WHITE, ke)
    if kp > 0: hit = stamp(img, "POLONIUM", (W / 2, 680), 150, -5, kp, GOLD)
    kh = kM(tg, "honneur")
    if kh > 0: TX(d, 850, "EN L'HONNEUR DE SON PAYS", 64, AMBER, kh)
    return dict(hit=hit, shake=hit * 0.5, flash=0.4 * max(0, 1 - ke / 0.2) if ke > 0 else 0)

def s_nobel(img, d, tg, k):
    k11 = kM(tg, "1911"); ks = kM(tg, "seule"); hit = 0.0
    kf = kM(tg, "femme")
    if bigword(img, d, "1re FEMME", "RÉCOMPENSÉE", kf, 0.85): return dict(hit=max(0, 1 - kf / 0.2), shake=0.3)
    img.paste(CERE); d = ImageDraw.Draw(img)
    crowd(img, tg, 16, 55, turn=min(1, max(0, kM(tg, "nobel1")) / 0.5)); d = ImageDraw.Draw(img)
    _H(img, "nobel", k, tg); d = ImageDraw.Draw(img)
    medal(d, W / 2 - 300, 1100, 70, kM(tg, "nobel1"))
    if k11 > 0: medal(d, W / 2 + 300, 1100, 70, k11)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    if k11 <= 0:
        badge(d, W / 2, 330, "1903", k, GOLD, 120)
        if kf > 0: TX(d, 510, "LA 1re FEMME RÉCOMPENSÉE", 76, WHITE, kf)
        kn = kM(tg, "nobel1")
        if kn > 0: hit = stamp(img, "LE PLUS GRAND PRIX DE LA SCIENCE", (W / 2, 660), 70, -4, kn, NE)
        return dict(hit=hit, shake=hit * 0.4)
    badge(d, W / 2, 330, "1911", k11, GOLD, 120)
    kc = kM(tg, "chimie")
    if kc > 0: TX(d, 510, "UN 2e PRIX, EN CHIMIE", 86, WHITE, kc)
    if ks > 0: hit = stamp(img, "SEULE DANS 2 SCIENCES", (W / 2, 660), 100, -4, ks, NE)
    if kM(tg, "differentes") > 0: TX(d, 800, "AUJOURD'HUI ENCORE", 64, AMBER, kM(tg, "differentes"))
    return dict(hit=hit, shake=hit * 0.4, flash=0.4 * max(0, 1 - k11 / 0.2) if k11 > 0 else 0)

STAIRP = []
for _i in range(34):
    _u = _i / 34; _a = _u * 3.6; _r = 420 * (1 - _u * 0.7)
    STAIRP.append((W / 2 + _r * math.cos(_a), 1500 - _u * 1150 + 60 * math.sin(_a), 1 - _u * 0.6))
def s_legende(img, d, tg, k):
    kd = kM(tg, "droit2"); kt = kM(tg, "toujours"); hit = 0.0
    img.paste(COSMOS); d = ImageDraw.Draw(img)
    # elle MONTE l'escalier de lumière (vue de dos), marche après marche
    u = min(1.0, k / 3.2) * 0.42; f = u * 33; i0 = int(f); fr = f - i0
    a, b = STAIRP[i0], STAIRP[min(33, i0 + 1)]
    gx, gy = lerp(a[0], b[0], fr), lerp(a[1], b[1], fr); sc = lerp(a[2], b[2], fr)
    th = math.degrees(math.atan2(b[0] - a[0], 0.0001 + (a[1] - b[1]) * 0.4))
    PIC(img, gx, gy - 4, 430 * sc, th, "climb", f * math.pi, tg, skirt=True); d = ImageDraw.Draw(img)
    if kt > 0: confetti(d, kt * 0.4, 0.8)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 270, "CELLE QUI N'AVAIT PAS", 84, WHITE, k)
    if kd > 0: strike_text(d, 420, "LE DROIT D'ÉTUDIER", 100, kd)
    if kt > 0: hit = stamp(img, "A CHANGÉ LA SCIENCE", (W / 2, 600), 110, -4, kt, GOLD)
    return dict(hit=hit, shake=hit * 0.4, flash=0.4 * max(0, 1 - kt / 0.2) if kt > 0 else 0)

def duo(img, tg, kc, ka):
    """deux panneaux de choix : CACHE (froid) / ASSUME (doré), celui qu'on prononce s'allume"""
    for x, s_, kk, col in ((318, "CACHE", kc, ICE), (762, "ASSUME", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 200 * p, 88 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(96 * p), 335 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "cache1"); ka = kM(tg, "assume1"); ke = kM(tg, "ecris"); hit = 0.0
    img.paste(CAST); J = _H(img, "choix", k, tg)
    if kc > 0: voice(img, J["head"][0], J["head"][1], tg, 1.0 if ka <= 0 else 0.0)
    topsh(img, 0.9); duo(img, tg, kc, ka); d = ImageDraw.Draw(img)
    text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    kq = kM(tg, "accentq")
    if kq > 0: TX(d, 410, "TON ACCENT, TU LE…", 88, WHITE, kq)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_question(img, d, tg, k):
    img.paste(BOUL); dim(img, 0.6); d = ImageDraw.Draw(img)
    MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0); gx, gy = proj(C + 330, 1.5); PIC(img, gx, gy, HREF / 1.5, 180, "fist", 0, tg)
    return dict(hit=0.0)

def s_you(img, d, tg, k):
    ka = kM(tg, "avenir1"); kp = kM(tg, "porte"); hit = 0.0
    img.paste(UNIV_N); d = ImageDraw.Draw(img)
    _H(img, "you", k, tg); d = ImageDraw.Draw(img)
    if kp > 0: gate(img, min(1, kp / 0.6)); d = ImageDraw.Draw(img)
    topsh(img); d = ImageDraw.Draw(img)
    text(d, (W / 2, 300), "ET TOI ?", int(150 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    if kp > 0: TX(d, 470, "UNE PORTE FERMÉE", 100, WHITE, kp)
    if ka > 0: hit = stamp(img, "VA DÉCIDER DE TON AVENIR ?", (W / 2, 610), 90, -4, ka, GOLD)
    return dict(hit=hit)

def s_abonne(img, d, tg, k):
    img.paste(PARIS_N); d = ImageDraw.Draw(img)
    dim(img, 0.35); d = ImageDraw.Draw(img); hit = 0.0
    _H(img, "abonne", k, tg); d = ImageDraw.Draw(img)
    topsh(img, 0.6); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8)
    bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 420 - bh / 2, W / 2 + bw / 2, 420 + bh / 2), int(40 * sc), fill=RED)
    text(d, (W / 2 - bw / 2 + 90 * sc, 420), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 420), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 660, "DEMAIN · ÉPISODE 33", 74, GOLD, kd)
        kc = kM(tg, "gamin")
        if kc > 0:
            s1 = "LE GAMIN QUI VENDAIT DE L'EAU"; s1b = "DANS LES EMBOUTEILLAGES…"
            text(d, (W / 2, 770), typew(s1, kc, 34), fit(s1, 70, 960), WHITE, BOLD, stroke=6, scol=BG)
            if kc > 0.8: text(d, (W / 2, 860), typew(s1b, kc - 0.8, 30), fit(s1b, 70, 960), WHITE, BOLD, stroke=6, scol=BG)
            s2 = "DEVENU MEILLEUR JOUEUR D'AFRIQUE"
            kch = kM(tg, "devenu")
            if kch > 0: text(d, (W / 2, 970), typew(s2, kch, 34), fit(s2, 66, 960), GOLD, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

SCENES.update({"hook": s_hook, "intro": s_intro, "enfance": s_enfance, "secret": s_secret, "accord": s_accord, "doute": s_doute,
               "cri": s_cri, "paris": s_paris, "physique": s_physique, "polonium": s_polonium, "nobel": s_nobel, "legende": s_legende,
               "abonne": s_abonne})
def PATH(typ, k, tg): return (1.0, 0.0, 0.0, 0.0, False)
_CAMF0 = CAMF
def CAMF(typ, k, tg): return _follow(typ, k, _CAMF0(typ, k, tg))




# =============================================================== ép. 33 (13/12/2026) — Victor Osimhen « Tu pars de zéro ? » (épisode FOOTBALL de la semaine)
# STYLE DÉFINITIF (néon + pictogramme 3D qui marche comme un humain) avec de NOUVEAUX décors en fil de fer liés aux vrais lieux :
# embouteillage de Lagos la nuit (voitures en fil de fer, phares), Lagos (tours, pont sur la lagune, palmiers), quartier près d'une
# immense décharge (collines de déchets, cabanes), terrain d'essai (lignes, but, projecteurs) + coéquipiers blancs, intérieur de bus
# la nuit, grand stade doré, petite ville d'hiver allemande (bleu froid, neige), Charleroi (cheminées d'usine, terrils), baie de Naples
# (volcan, mer, feux d'artifice), cérémonie. Objets : bouteille d'eau dans la main, ballon au pied en course, trophée générique.
# Aucun logo, écusson, maillot, drapeau, nom de club à l'écran (villes seulement), aucun portrait.
WATER = (120, 200, 255); COLD = (120, 170, 255)

def _nbase_c(col, grid=1.0):
    img = Image.new("RGBA", (W, H), (4, 4, 8, 255)); L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    a = int(150 * grid)
    for xw in range(-3000, W + 3000, 180): d.line((proj(xw, 0.45), proj(xw, 40)), fill=col + (a,), width=2)
    for z in (0.5, 0.6, 0.72, 0.86, 1.0, 1.2, 1.45, 1.75, 2.1, 2.6, 3.2, 4.0, 5.2, 7.0, 10, 16):
        y = proj(0, z)[1]; d.line((0, y, W, y), fill=col + (int(a * min(1, 1.6 / z + 0.2)),), width=2)
    d.line((0, HOR, W, HOR), fill=col + (230,), width=4)
    return img, L

def _nfin_c(img, L, col):
    g = L.filter(ImageFilter.GaussianBlur(10)); g2 = L.filter(ImageFilter.GaussianBlur(30))
    img.alpha_composite(g2); img.alpha_composite(g); img.alpha_composite(L)
    _glow(img, (0, HOR - 90, W, HOR + 90), col, 70, 40)
    return img

def _palm(d, x, y, h, col=NE, a=255):
    top = (x + h * 0.12, y - h)
    d.line(((x, y), (x + h * 0.05, y - h * 0.5), top), fill=col + (a,), width=max(2, int(h / 60)))
    for ang in (-150, -115, -70, -30, 10):
        r = math.radians(ang); e = (top[0] + h * 0.32 * math.cos(r), top[1] + h * 0.32 * math.sin(r) + h * 0.12)
        mid = ((top[0] + e[0]) / 2, min(top[1], e[1]) - h * 0.06)
        d.line((top, mid, e), fill=col + (a,), width=max(2, int(h / 80)))

def _car(d, xc, z, col=NE, lights=None, face=True):
    """voiture en fil de fer posée au sol (centre xc, avant à la profondeur z)"""
    _box(d, xc - 150, xc + 150, z, z + 0.42, 120, col, 4)
    _box(d, xc - 120, xc + 120, z + 0.1, z + 0.3, 215, col, 3)
    for xx in (xc - 115, xc + 115):
        for zz in (z + 0.04, z + 0.36):
            p = proj(xx, zz); r = 34 / zz
            d.ellipse((p[0] - r, p[1] - 2 * r, p[0] + r, p[1]), outline=NE2 + (255,), width=max(2, int(4 / zz)))
    if lights is not None:
        for xx in (xc - 110, xc + 110):
            p = proj(xx, z if face else z + 0.42); lights.append((p[0], p[1] - 70 / z, 30 / z, face))

def n_traffic(dark=False):
    img, L = _nbase(0.8); d = ImageDraw.Draw(L); lights = []
    # skyline basse + palmiers au loin
    x = -20; r = np.random.default_rng(7)
    while x < W:
        w_ = r.uniform(90, 200); h_ = r.uniform(60, 230)
        d.rectangle((x, HOR - h_, x + w_, HOR), outline=NE + (170,), width=3)
        for wy in np.arange(HOR - h_ + 20, HOR - 15, 34):
            for wx in np.arange(x + 14, x + w_ - 14, 30):
                if r.random() < 0.45: d.rectangle((wx, wy, wx + 10, wy + 14), fill=NE2 + (150,))
        x += w_ + r.uniform(10, 40)
    for px in (90, 330, 760, 1000): _palm(d, px, HOR, 210, NE, 220)
    # deux files de voitures, une allée libre au centre (là où il court)
    for z in (6.5, 4.6, 3.3, 2.4, 1.75):
        for xc in (C - 470, C + 470): _car(d, xc, z, NE, lights, face=(xc > C))
        for xc in (C - 1250, C + 1250): _car(d, xc, z + 0.2, NE, lights, face=(xc > C))
    img = _nfin(img, L)
    for x_, y_, rr_, face in lights:
        _glow(img, (x_ - rr_, y_ - rr_, x_ + rr_, y_ + rr_), (255, 250, 230) if face else (255, 60, 50), 210, max(3, int(rr_ / 2)))
    if dark: dim(img, 0.35, (0, 0, 0))
    return img

def n_lagos(night=False):
    img, L = _nbase(); d = ImageDraw.Draw(L)
    r = np.random.default_rng(12); x = -30
    while x < W:
        w_ = r.uniform(70, 150); h_ = r.uniform(140, 520) if abs(x - W * 0.6) < 260 else r.uniform(80, 260)
        d.rectangle((x, HOR - h_, x + w_, HOR), outline=NE + (255,), width=4)
        for wy in np.arange(HOR - h_ + 24, HOR - 20, 46): d.line((x + 12, wy, x + w_ - 12, wy), fill=NE + (120,), width=2)
        x += w_ + r.uniform(16, 50)
    # pont sur la lagune (longue ligne + piliers) et reflets
    y0 = HOR + 60
    d.line((0, y0, W, y0 - 40), fill=NE2 + (255,), width=5)
    for xx in range(40, W, 110): d.line((xx, y0 - xx * 40 / W, xx, y0 - xx * 40 / W + 70), fill=NE + (200,), width=3)
    for j in range(8):
        yy = y0 + 100 + j * 26; d.line((60 + 30 * j, yy, W - 60 - 30 * j, yy), fill=NE + (90,), width=2)
    for px, ph in ((70, 380), (980, 420), (260, 250)): _palm(d, px, HOR + 300, ph, NE, 255)
    img = _nfin(img, L)
    if night: dim(img, 0.25, (0, 0, 0))
    return img

def n_dump():
    """quartier à côté d'une immense décharge : collines de déchets en dents de scie, fumées, cabanes"""
    img, L = _nbase(0.7); d = ImageDraw.Draw(L)
    r = np.random.default_rng(21)
    for layer, (yb, amp, a) in enumerate(((HOR, 300, 140), (HOR + 10, 210, 200), (HOR + 20, 130, 255))):
        pts = [(-20, yb)]; x = -20
        while x < W + 40:
            x += r.uniform(30, 70); pts.append((x, yb - amp * (0.4 + 0.6 * abs(math.sin(x / 260 + layer))) - r.uniform(0, 40)))
        pts.append((W + 40, yb)); d.line(pts, fill=NE + (a,), width=3 + layer)
        for _ in range(14):   # débris
            xx = r.uniform(0, W); yy = yb - r.uniform(10, amp * 0.6); s_ = r.uniform(8, 22)
            d.rectangle((xx, yy, xx + s_, yy + s_ * 0.7), outline=NE2 + (a,), width=2)
    for sx in (260, 640, 880):   # fumées
        d.line([(sx + 30 * math.sin(i * 0.9), HOR - 260 - i * 40) for i in range(9)], fill=(200, 200, 210, 110), width=6)
    for z, xc in ((1.6, C - 560), (2.3, C + 520), (3.4, C - 650), (4.8, C + 600), (6.5, C - 500)):
        _box(d, xc - 160, xc + 160, z, z + 0.45, 200, NE, 4)
        a_, b_ = proj(xc - 175, z), proj(xc + 175, z); top = a_[1] - 200 / z
        d.line((a_[0], top, b_[0], top - 50 / z), fill=NE2 + (255,), width=max(2, int(6 / z)))
        p = proj(xc - 40, z); d.rectangle((p[0], p[1] - 120 / z, p[0] + 50 / z, p[1]), outline=NE2 + (255,), width=2)
    return _nfin(img, L)

def n_pitch(gold=False, dark=False):
    img, L = _nbase(1.1 if gold else 0.7); d = ImageDraw.Draw(L)
    col = NE2 if gold else NE
    P_ = lambda x, z: proj(x, z)
    for x in (C - 900, C + 900): d.line((P_(x, 1.0), P_(x, 9)), fill=col + (255,), width=4)
    d.line((P_(C - 900, 9), P_(C + 900, 9)), fill=col + (255,), width=4)
    d.line((P_(C - 900, 2.2), P_(C + 900, 2.2)), fill=col + (220,), width=4)
    cx, cy = P_(C, 2.2); d.ellipse((cx - 300 / 2.2, cy - 70, cx + 300 / 2.2, cy + 70), outline=col + (220,), width=4)
    d.line((P_(C - 400, 9), P_(C - 400, 6.5), P_(C + 400, 6.5), P_(C + 400, 9)), fill=col + (220,), width=3)
    g0, g1 = P_(C - 160, 9), P_(C + 160, 9); gh = 260 / 9
    d.line((g0, (g0[0], g0[1] - gh), (g1[0], g1[1] - gh), g1), fill=WHITE + (255,), width=4)
    for x in (C - 1100, C + 1100):
        for z in (2.5, 7.5):
            p = P_(x, z); top = p[1] - 1500 / z
            d.line((p, (p[0], top)), fill=col + (255,), width=max(2, int(8 / z)))
            d.rectangle((p[0] - 60 / z, top - 50 / z, p[0] + 60 / z, top), outline=col + (255,), width=2)
    img = _nfin(img, L)
    for x in (C - 1100, C + 1100):
        for z in (2.5, 7.5):
            p = P_(x, z); top = p[1] - 1500 / z
            _glow(img, (p[0] - 80 / z, top - 70 / z, p[0] + 80 / z, top + 20 / z), (255, 245, 220), 230 if not dark else 60, 8)
    if gold: _glow(img, (0, 0, W, H), NE, 50, 80)
    if dark: dim(img, 0.45, (0, 0, 0))
    return img

def n_stadium(gold=True):
    img = n_pitch(gold=gold); L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    r = np.random.default_rng(5)
    for tier in range(5):   # tribunes en arc au fond et sur les côtés
        y = HOR - 40 - tier * 70
        d.arc((-260 - tier * 60, y - 200, W + 260 + tier * 60, y + 260), 190, 350, fill=NE + (230,), width=4)
    for _ in range(420):
        a = r.uniform(math.radians(195), math.radians(345)); tier = r.uniform(0, 5)
        cx_, cy_ = W / 2, HOR - 40 - tier * 70 + 30; rx, ry = W / 2 + 260 + tier * 60, 230
        x, y = cx_ + rx * math.cos(a), cy_ + ry * math.sin(a)
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(NWH if r.random() < 0.6 else NE2) + (200,))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(4))); img.alpha_composite(L)
    return img

def n_bus(dark=False):
    """intérieur d'un bus la nuit : allée centrale, rangées de sièges, fenêtres, lampadaires qui défilent dehors"""
    img, L = _nbase(0.4, 0.5); d = ImageDraw.Draw(L)
    for z in np.arange(1.3, 7.5, 0.75):
        for side in (-1, 1):
            x0 = C + side * 170; x1 = C + side * 560
            _box(d, min(x0, x1), max(x0, x1), z, z + 0.18, 160, NE, 3)
            _box(d, min(x0, x1), max(x0, x1), z + 0.18, z + 0.26, 330, NE, 3)
    for side in (-1, 1):
        xw = C + side * 640
        d.line((proj(xw, 1.0)[0], proj(xw, 1.0)[1] - 880, proj(xw, 12)[0], proj(xw, 12)[1] - 880 / 12), fill=NE + (220,), width=4)
        d.line((proj(xw, 1.0)[0], proj(xw, 1.0)[1] - 380, proj(xw, 12)[0], proj(xw, 12)[1] - 380 / 12), fill=NE + (220,), width=4)
        for z in np.arange(1.2, 10, 1.1):
            p = proj(xw, z); d.line((p[0], p[1] - 880 / z, p[0], p[1] - 380 / z), fill=NE + (160,), width=3)
    img = _nfin(img, L)
    if dark: dim(img, 0.5, (0, 0, 0))
    return img

def n_town():
    """petite ville d'hiver (Allemagne) : maisons à pignons pointus, clocher générique, bleu froid"""
    img, L = _nbase_c(COLD, 0.8); d = ImageDraw.Draw(L)
    for side in (-1, 1):
        for i, z in enumerate(np.arange(1.4, 8, 0.9)):
            hh = 520 + 140 * ((i * 5) % 3); x0 = C + side * 380
            P = lambda x, zz, h: (proj(x, zz)[0], proj(x, zz)[1] - h / zz)
            q = [P(x0, z, 0), P(x0, z + 0.8, 0), P(x0, z + 0.8, hh), P(x0, z + 0.4, hh + 380), P(x0, z, hh)]
            d.line(q + [q[0]], fill=COLD + (255,), width=max(2, int(6 / z * 1.4)))
            c = P(x0, z + 0.4, hh * 0.55); rr = 24 / z
            d.rectangle((c[0] - rr, c[1] - 1.5 * rr, c[0] + rr, c[1] + 1.5 * rr), outline=(200, 220, 255, 255), width=2)
    p = proj(C, 9); d.line((p[0] - 30, p[1], p[0] - 30, p[1] - 210, p[0], p[1] - 330, p[0] + 30, p[1] - 210, p[0] + 30, p[1]), fill=COLD + (255,), width=3)
    return _nfin_c(img, L, COLD)

def n_charleroi():
    """ville industrielle : cheminées d'usine, terrils (collines en cône), hangars à toits en dents de scie"""
    img, L = _nbase(); d = ImageDraw.Draw(L)
    for cx_, h_, w_ in ((160, 330, 520), (820, 260, 420), (520, 190, 300)):
        d.line((cx_ - w_ / 2, HOR, cx_, HOR - h_, cx_ + w_ / 2, HOR), fill=NE + (210,), width=4)
    x = 40
    while x < W - 120:
        d.line((x, HOR, x, HOR - 90, x + 70, HOR - 140, x + 70, HOR - 90, x + 140, HOR - 140, x + 140, HOR), fill=NE2 + (220,), width=3); x += 190
    for z, xc in ((2.0, C - 600), (3.2, C + 560), (5.0, C - 420), (7.0, C + 380)):
        p = proj(xc, z); h_ = 1300 / z
        d.rectangle((p[0] - 26 / z, p[1] - h_, p[0] + 26 / z, p[1]), outline=NE + (255,), width=max(2, int(6 / z)))
        for j in range(3): d.line((p[0] - 30 / z, p[1] - h_ * (0.3 + 0.25 * j), p[0] + 30 / z, p[1] - h_ * (0.3 + 0.25 * j)), fill=NE2 + (255,), width=2)
        d.line([(p[0] + 40 * math.sin(i * 0.8) / z * 3, p[1] - h_ - i * 30 / z * 3) for i in range(8)], fill=(210, 210, 220, 120), width=max(2, int(8 / z)))
    return _nfin(img, L)

def n_naples(gold=False):
    """baie : volcan à deux sommets au fond, ville sur la côte, mer qui scintille"""
    img, L = _nbase(1.0 if gold else 0.7); d = ImageDraw.Draw(L)
    col = NE2 if gold else NE
    d.line((80, HOR - 30, 420, HOR - 380, 520, HOR - 340, 600, HOR - 420, 980, HOR - 60), fill=col + (255,), width=5)
    r = np.random.default_rng(9); x = 0
    while x < W:
        w_ = r.uniform(40, 90); h_ = r.uniform(30, 110)
        d.rectangle((x, HOR - h_, x + w_, HOR), outline=NE + (200,), width=2); x += w_ + r.uniform(4, 16)
    for j in range(10):
        yy = HOR + 50 + j * 34; ww = 300 + 60 * j
        for k_ in range(3):
            xs = r.uniform(0, W - ww); d.line((xs, yy, xs + ww * 0.3, yy), fill=(WATER if not gold else NE2) + (150,), width=3)
    img = _nfin(img, L)
    if gold: _glow(img, (0, 0, W, HOR + 200), NE, 60, 80)
    return img



# =============================================================== ép. 34 (14/12/2026) — Steve Harvey « Personne ne prend ton rêve au sérieux ? »
# STYLE DÉFINITIF (néon + pictogramme 3D qui marche comme un humain) avec de NOUVEAUX décors en fil de fer liés aux vrais lieux :
# salle de classe (tableau, pupitres, institutrice en pictogramme blanc), Cleveland au bord du lac (tours, ponts), campus + grille,
# usine (petits boulots), club d'humour (mur de briques, scène, micro, projecteur, public), parking de nuit + station-service avec
# une voiture, intérieur de voiture la nuit (volant, pare-brise, pluie), théâtre de New York (marquise à ampoules, sans nom),
# plateau de télévision (caméras, écrans, rampe de projecteurs), cérémonie, escalier de lumière. Objets : micro, télévision-cadeau.
# Aucun logo, nom d'émission, de chaîne ou de prix à l'écran, aucun portrait.
TVBLUE = (120, 200, 255)

def n_school(dark=False):
    """salle de classe : tableau noir au fond, pupitres en rangées, fenêtres à gauche, institutrice (pictogramme blanc)"""
    img, L = _nbase(0.5 if dark else 0.8, 0.6 if dark else 1.0); d = ImageDraw.Draw(L)
    a = 150 if dark else 255
    d.rectangle((250, 330, W - 250, 640), outline=NE2 + (a,), width=7)
    rr = np.random.default_rng(34)
    for j in range(4):
        y = 380 + j * 60; x = 290
        while x < W - 310:
            l_ = rr.uniform(20, 80); d.line((x, y, x + l_, y), fill=NWH + (int(a * 0.6),), width=3); x += l_ + rr.uniform(12, 34)
    for i in range(3):   # fenêtres (mur de gauche en perspective)
        x0 = 30 + i * 70; d.rectangle((x0, 300 + i * 30, x0 + 50, 640 - i * 20), outline=NE + (int(a * 0.8),), width=3)
    for z in (1.5, 2.0, 2.7, 3.6):
        for xc in (C - 520, C + 520):
            _box(d, xc - 210, xc + 210, z, z + 0.22, 190, NE, 3, a)
    p = proj(C + 330, 4.6); picto(d, p[0], p[1], 1.5 / 4.6, NWH, 230 if not dark else 140)
    img = _nfin(img, L)
    if dark: dim(img, 0.35, (0, 0, 0))
    return img

def n_cleveland(night=False):
    """grande ville au bord d'un lac : tours, ponts en arche sur la rivière, reflets"""
    img, L = _nbase(); d = ImageDraw.Draw(L)
    r = np.random.default_rng(216); x = -30
    while x < W:
        w_ = r.uniform(60, 140); mid = abs(x - W * 0.5) < 220
        h_ = r.uniform(300, 600) if mid else r.uniform(90, 300)
        d.rectangle((x, HOR - h_, x + w_, HOR), outline=NE + (255,), width=4)
        if mid and r.random() < 0.5: d.line((x + w_ / 2, HOR - h_, x + w_ / 2, HOR - h_ - 90), fill=NE2 + (255,), width=3)
        for wy in np.arange(HOR - h_ + 24, HOR - 20, 42): d.line((x + 10, wy, x + w_ - 10, wy), fill=NE + (110,), width=2)
        x += w_ + r.uniform(12, 44)
    y0 = HOR + 110
    for bx in (60, 560):   # ponts en arche
        d.line((bx, y0, bx + 460, y0), fill=NE2 + (255,), width=5)
        d.arc((bx + 40, y0 - 120, bx + 420, y0 + 120), 180, 360, fill=NE2 + (255,), width=4)
        for xx in range(bx + 60, bx + 420, 40):
            yy = y0 - 120 * math.sqrt(max(0, 1 - ((xx - bx - 230) / 190) ** 2)); d.line((xx, yy, xx, y0), fill=NE + (170,), width=2)
    for j in range(9):
        yy = y0 + 70 + j * 30; d.line((40 + 40 * j, yy, W - 40 - 40 * j, yy), fill=NE + (90,), width=2)
    img = _nfin(img, L)
    if night: dim(img, 0.25, (0, 0, 0))
    return img

def n_club(gold=False, dark=False):
    """club d'humour : mur de briques, petite scène, pied de micro, projecteur, tables + public (pictogrammes blancs)"""
    img, L = _nbase(1.1 if gold else 0.7, 0.8); d = ImageDraw.Draw(L)
    col = NE2 if gold else NE
    for j in range(13):   # mur de briques
        y = 180 + j * 52; off = 0 if j % 2 else 55
        d.line((0, y, W, y), fill=col + (110,), width=2)
        for x in range(off, W, 110): d.line((x, y, x, y + 52), fill=col + (90,), width=2)
    _box(d, C - 640, C + 640, 2.2, 3.6, 120, col, 5)   # scène
    p = proj(C + 260, 3.0); top = p[1] - (120 + 520) / 3.0
    d.line((p[0], p[1] - 120 / 3.0, p[0], top), fill=NWH + (255,), width=4)   # pied de micro
    d.ellipse((p[0] - 12, top - 26, p[0] + 12, top + 2), outline=NWH + (255,), width=3)
    rr = np.random.default_rng(8)
    for z, xc in ((1.15, C - 640), (1.2, C + 660), (1.5, C - 900), (1.55, C + 920)):
        q = proj(xc, z); d.ellipse((q[0] - 150 / z, q[1] - 170 / z, q[0] + 150 / z, q[1] - 130 / z), outline=col + (230,), width=3)
        d.line((q[0], q[1] - 150 / z, q[0], q[1]), fill=col + (200,), width=3)
    for i in range(10):
        z = rr.uniform(1.0, 1.5); xw = C + (-1 if i % 2 else 1) * rr.uniform(560, 1150)
        q = proj(xw, z); picto(d, q[0], q[1], 1.2 / z, NWH, 200 if not dark else 120)
    img = _nfin(img, L)
    if gold:
        _glow(img, (C - 300, 200, C + 300, HOR + 120), (255, 235, 180), 120, 60)
        _glow(img, (0, 0, W, H), NE, 50, 80)
    if dark: dim(img, 0.5, (0, 0, 0))
    return img

def n_parking(dark=False):
    """rue de nuit : station-service (auvent sur piliers, pompes), lampadaire, voiture garée au centre"""
    img, L = _nbase(0.7); d = ImageDraw.Draw(L); lights = []
    _box(d, C + 160, C + 1300, 5.0, 6.6, 620, NE, 4)   # auvent
    for xc in (C + 300, C + 800):
        _box(d, xc - 50, xc + 50, 5.5, 5.8, 230, NE2, 3)
    r = np.random.default_rng(3); x = -20
    while x < C:
        w_ = r.uniform(90, 180); h_ = r.uniform(80, 240)
        d.rectangle((x, HOR - h_, x + w_, HOR), outline=NE + (160,), width=3); x += w_ + r.uniform(10, 40)
    lp = proj(C - 760, 2.4); d.line((lp[0], lp[1], lp[0], lp[1] - 1300 / 2.4), fill=NE + (255,), width=4)
    d.line((lp[0], lp[1] - 1300 / 2.4, lp[0] + 110, lp[1] - 1300 / 2.4), fill=NE + (255,), width=4)
    _car(d, C + 40, 2.1, NE, lights, face=True)
    img = _nfin(img, L)
    _glow(img, (lp[0] + 60, lp[1] - 1300 / 2.4 - 30, lp[0] + 160, lp[1] - 1300 / 2.4 + 40), (255, 220, 150), 200, 14)
    if dark: dim(img, 0.4, (0, 0, 0))
    return img

def n_carin(dark=False):
    """intérieur de voiture la nuit : pare-brise, volant, tableau de bord, pluie sur la vitre"""
    img, L = _nbase(0.35, 0.5); d = ImageDraw.Draw(L)
    a = 160 if dark else 255
    d.line((40, 260, W - 40, 260), fill=NE + (a,), width=6)
    d.line((40, 260, 0, 1000), fill=NE + (a,), width=6); d.line((W - 40, 260, W, 1000), fill=NE + (a,), width=6)
    d.line((0, 1000, W, 1000), fill=NE + (a,), width=7)
    d.ellipse((120, 1020, 520, 1300), outline=NE2 + (a,), width=8)
    d.line((320, 1160, 320, 1300), fill=NE2 + (a,), width=6)
    rr = np.random.default_rng(7)
    for _ in range(60):
        x = rr.uniform(60, W - 60); y = rr.uniform(280, 980); d.line((x, y, x - 4, y + rr.uniform(12, 30)), fill=TVBLUE + (120,), width=2)
    for xx in (200, 520, 860):   # lampadaires flous dehors
        d.ellipse((xx - 10, 520, xx + 10, 540), fill=NE2 + (int(a * 0.7),))
    img = _nfin(img, L)
    if dark: dim(img, 0.45, (0, 0, 0))
    return img

def n_marquee():
    """théâtre de New York : tours au fond, grande marquise à ampoules (aucun nom), porte d'entrée"""
    img, L = _nbase(1.0); d = ImageDraw.Draw(L)
    r = np.random.default_rng(1993); x = -30
    while x < W:
        w_ = r.uniform(60, 130); h_ = r.uniform(380, 760)
        d.rectangle((x, HOR - h_, x + w_, HOR), outline=NE + (200,), width=3)
        for wy in np.arange(HOR - h_ + 30, HOR - 20, 50): d.line((x + 10, wy, x + w_ - 10, wy), fill=NE + (90,), width=2)
        x += w_ + r.uniform(8, 30)
    _box(d, C - 560, C + 560, 2.6, 3.2, 980, NE, 5)   # façade
    _box(d, C - 640, C + 640, 2.3, 2.6, 0, NE2, 4)
    bx0, by0 = proj(C - 620, 2.3); bx1, by1 = proj(C + 620, 2.3)
    top = by0 - 760 / 2.3; bot = by0 - 560 / 2.3
    d.rectangle((bx0, top, bx1, bot), outline=NE2 + (255,), width=6)
    img = _nfin(img, L)
    for xx in np.arange(bx0 + 14, bx1, 34):
        for yy in (top, bot): _glow(img, (xx - 6, yy - 6, xx + 6, yy + 6), (255, 240, 190), 230, 3)
    _glow(img, (0, 0, W, H), NE, 40, 80)
    return img

def n_tvset(gold=True):
    """plateau de télévision : mur d'écrans, rampe de projecteurs, caméras sur pieds (blanches), estrade"""
    img, L = _nbase(1.1 if gold else 0.7); d = ImageDraw.Draw(L)
    col = NE2 if gold else NE
    for i in range(4):
        for j in range(3):
            x0 = 170 + i * 190; y0 = 260 + j * 130; d.rectangle((x0, y0, x0 + 170, y0 + 110), outline=col + (230,), width=4)
            d.rectangle((x0 + 12, y0 + 12, x0 + 158, y0 + 98), fill=TVBLUE + (50,))
    d.line((40, 150, W - 40, 150), fill=col + (255,), width=5)
    for x in range(110, W - 60, 140): d.polygon([(x - 20, 150), (x + 20, 150), (x + 34, 200), (x - 34, 200)], outline=col + (255,))
    _box(d, C - 420, C + 420, 2.2, 3.0, 70, col, 4)
    for xc, z in ((C - 820, 1.35), (C + 840, 1.4)):
        q = proj(xc, z); s = 1 / z
        for dx in (-90, 0, 90): d.line((q[0], q[1] - 420 * s, q[0] + dx * s, q[1]), fill=NWH + (230,), width=3)
        d.rectangle((q[0] - 90 * s, q[1] - 560 * s, q[0] + 90 * s, q[1] - 420 * s), outline=NWH + (255,), width=4)
        d.rectangle((q[0] + (90 if xc < C else -130) * s, q[1] - 530 * s, q[0] + (130 if xc < C else -90) * s, q[1] - 450 * s), outline=NWH + (255,), width=3)
    img = _nfin(img, L)
    for x in range(110, W - 60, 140): _glow(img, (x - 30, 190, x + 30, 230), (255, 240, 200), 160 if gold else 70, 10)
    if gold: _glow(img, (0, 0, W, H), NE, 50, 80)
    return img


# =============================================================== ép. 35 (15/12/2026) — Beyoncé « Tu as perdu devant tout le monde ? »
# STYLE DÉFINITIF (néon + pictogramme 3D qui se déplace comme un humain). HÉROÏNE (chignon + jupe) + groupe de chanteuses en pictogrammes blancs.
# NOUVEAUX décors en fil de fer : Houston (gratte-ciel + échangeur d'autoroute), studio de répétition (miroirs, barre, enceintes), plateau du concours télé
# (grandes étoiles, pupitres, caméras), coulisses (miroirs à ampoules, portant), bureau de maison de disques (disques au mur), grande salle de concert
# sombre/dorée (écran géant, faisceaux, mer de lumières), studio d'enregistrement (vitre, console, micro). NOUVEAUX gestes : dance, sing, cry.
# Aucun logo, nom d'émission, de label ni de prix à l'écran ; aucun portrait ; coupe générique (pas le trophée réel).
_pose34 = _pose
def _pose(act, ph, tg):
    if act not in ("dance", "sing", "cry"): return _pose34(act, ph, tg)
    P = _pose34("idle", ph, tg); w = tg * 7.4
    s, c = math.sin(w), math.cos(w)
    if act == "dance":
        P.update(tL=16 * max(0, s), fL=10 + 34 * max(0, s), tR=16 * max(0, -s), fR=10 + 34 * max(0, -s), aR=95 + 60 * s, eR=40, aL=95 - 60 * s, eL=40,
                 sR=34, sL=34, bob=-0.02 + 0.018 * abs(c), sway=0.03 * s, yawb=10 * s, roll=4 * s)
    if act == "sing":
        P.update(aR=62 + 4 * s, eR=112, sR=8, aL=70 + 40 * math.sin(w * 0.5), eL=24, sL=38, bob=0.008 * abs(c), sway=0.016 * s, head=-10, yawb=5 * s)
    if act == "cry":
        P.update(lean=20 + 2 * math.sin(tg * 9), head=34, aR=58, eR=120, aL=58, eL=120, sR=2, sL=2)
    return P

def _star(d, x, y, r, col, w=4, a=255, rot=-90):
    pts = []
    for i in range(10):
        q = math.radians(rot + i * 36); rr_ = r if i % 2 == 0 else r * 0.42
        pts.append((x + rr_ * math.cos(q), y + rr_ * math.sin(q)))
    d.line(pts + [pts[0]], fill=col + (a,), width=w)

def n_houston(night=False):
    """Houston : gratte-ciel (toits en gradins), échangeur d'autoroute en courbes, ciel large"""
    img, L = _nbase(); d = ImageDraw.Draw(L)
    r = np.random.default_rng(713); x = -20
    while x < W:
        w_ = r.uniform(70, 130); mid = abs(x - W * 0.52) < 300
        h_ = r.uniform(330, 640) if mid else r.uniform(60, 170)
        d.rectangle((x, HOR - h_, x + w_, HOR), outline=NE + (255,), width=4)
        if mid:
            st = r.integers(0, 3)
            if st == 0: d.rectangle((x + 16, HOR - h_ - 50, x + w_ - 16, HOR - h_), outline=NE2 + (255,), width=3)
            if st == 1: d.line((x, HOR - h_, x + w_ / 2, HOR - h_ - 70, x + w_, HOR - h_), fill=NE2 + (255,), width=3)
            for wx in np.arange(x + 16, x + w_ - 8, 22): d.line((wx, HOR - h_ + 14, wx, HOR - 12), fill=NE + (95,), width=2)
        x += w_ + r.uniform(10, 34)
    for j, yb in enumerate((HOR + 40, HOR + 95)):   # échangeur
        pts = [(xx, yb + 46 * math.sin(xx / 230 + j * 1.9) - j * 10) for xx in range(-20, W + 40, 20)]
        d.line(pts, fill=NE2 + (255,), width=6); d.line([(a, b + 16) for a, b in pts], fill=NE + (200,), width=3)
        for a, b in pts[2::6]: d.line((a, b + 16, a, b + 120), fill=NE + (150,), width=4)
    img = _nfin(img, L)
    if night: dim(img, 0.25, (0, 0, 0))
    return img

def n_studio():
    """studio de répétition : mur de miroirs, barre de danse, enceintes, parquet"""
    img, L = _nbase(1.1); d = ImageDraw.Draw(L)
    for i in range(5):
        x0 = 60 + i * 196; d.rectangle((x0, 360, x0 + 178, HOR + 60), outline=NE2 + (255,), width=5)
        d.line((x0 + 30, 520, x0 + 110, 400), fill=TVBLUE + (130,), width=4); d.line((x0 + 60, 560, x0 + 150, 430), fill=TVBLUE + (90,), width=3)
    d.line((30, HOR - 60, W - 30, HOR - 60), fill=NWH + (230,), width=6)
    for x0 in (30, W - 190):
        d.rectangle((x0, HOR - 10, x0 + 160, HOR + 250), outline=NE + (255,), width=5)
        for cy, rr_ in ((HOR + 60, 34), (HOR + 170, 58)): d.ellipse((x0 + 80 - rr_, cy - rr_, x0 + 80 + rr_, cy + rr_), outline=NE2 + (255,), width=4)
    d.line((0, 300, W, 300), fill=NE + (200,), width=4)
    for x in range(120, W, 210): d.line((x, 300, x + 90, 300), fill=(255, 240, 200, 255), width=10)
    return _nfin(img, L)

def n_contest(dark=False):
    """plateau du concours télévisé : grandes étoiles au fond, rideau de lignes, estrade, pupitres, caméras blanches"""
    img, L = _nbase(0.9); d = ImageDraw.Draw(L); a = 130 if dark else 255
    for x in range(20, W, 46): d.line((x, 170, x, HOR), fill=NE + (int(a * 0.28),), width=2)
    _star(d, W / 2, 520, 250, NE2, 8, a)
    _star(d, W / 2, 520, 170, NE, 4, a)
    for x, y, r_ in ((170, 400, 90), (910, 400, 90), (120, 660, 60), (960, 660, 60)): _star(d, x, y, r_, NE, 4, a)
    d.line((20, 170, W - 20, 170), fill=NE2 + (a,), width=6)
    _box(d, C - 900, C + 900, 2.4, 3.6, 70, NE2, 5, a)
    for xc in (C - 760, C + 760): _box(d, xc - 120, xc + 120, 2.2, 2.5, 330, NE, 4, a)
    for xc, z in ((C - 560, 1.1), (C + 580, 1.12)):
        q = proj(xc, z); s = 1 / z
        for dx in (-90, 0, 90): d.line((q[0], q[1] - 420 * s, q[0] + dx * s, q[1]), fill=NWH + (int(a * 0.85),), width=3)
        d.rectangle((q[0] - 90 * s, q[1] - 560 * s, q[0] + 90 * s, q[1] - 420 * s), outline=NWH + (a,), width=4)
    img = _nfin(img, L)
    if not dark:
        for x in (200, 540, 880): _glow(img, (x - 60, 140, x + 60, 210), (255, 240, 200), 150, 16)
    else: dim(img, 0.3, (0, 0, 0))
    return img

def n_backstage():
    """coulisses : grands miroirs à ampoules, tables de maquillage, portant à costumes"""
    img, L = _nbase(0.5); d = ImageDraw.Draw(L)
    bulbs = []
    for x0 in (70, 420, 770):
        d.rounded_rectangle((x0, 420, x0 + 240, 760), 16, outline=NE2 + (255,), width=5)
        d.rectangle((x0 - 20, 800, x0 + 260, 826), outline=NE + (255,), width=4)
        for lx in (x0, x0 + 240): d.line((lx, 826, lx, HOR + 60), fill=NE + (220,), width=4)
        for k_ in range(6):
            bulbs += [(x0 - 1, 440 + k_ * 60), (x0 + 241, 440 + k_ * 60)]
        bulbs += [(x0 + 40 + k_ * 40, 419) for k_ in range(5)]
    d.line((C + 250, HOR + 40, W + 20, HOR + 40), fill=NWH + (200,), width=5)
    for k_ in range(6):
        x = C + 280 + k_ * 48; d.polygon([(x, HOR + 40), (x - 22, HOR + 90), (x - 34, HOR + 270), (x + 34, HOR + 270), (x + 22, HOR + 90)], outline=NE + (230,))
    img = _nfin(img, L)
    for x, y in bulbs: _glow(img, (x - 8, y - 8, x + 8, y + 8), (255, 236, 190), 200, 4)
    dim(img, 0.18, (0, 0, 0)); return img

def n_label():
    """bureau de maison de disques : disques encadrés au mur, grand bureau, porte à droite"""
    img, L = _nbase(0.9); d = ImageDraw.Draw(L)
    for j in range(2):
        for i in range(4):
            x0 = 80 + i * 240; y0 = 330 + j * 240
            d.rectangle((x0, y0, x0 + 200, y0 + 200), outline=NE + (255,), width=4)
            for r_ in (82, 62, 44): d.ellipse((x0 + 100 - r_, y0 + 100 - r_, x0 + 100 + r_, y0 + 100 + r_), outline=NE2 + (230 if r_ == 82 else 120,), width=4 if r_ == 82 else 2)
            d.ellipse((x0 + 86, y0 + 86, x0 + 114, y0 + 114), fill=NE2 + (220,))
    _box(d, C - 900, C + 100, 2.5, 3.3, 250, NE2, 5)
    q = proj(C - 420, 3.5); picto(d, q[0], q[1], 1.8 / 2.6, NWH, 220)
    return _nfin(img, L)

def n_arena(gold=False, dark=False):
    """grande salle de concert : écran géant, rampe, faisceaux, gradins de points lumineux, scène"""
    img, L = _nbase(1.1 if gold else 0.7); d = ImageDraw.Draw(L); col = NE2 if gold else NE; a = 130 if dark else 255
    d.rectangle((250, 250, W - 250, 700), outline=col + (a,), width=7)
    for i in range(11):   # barres d'égaliseur sur l'écran géant
        h_ = 60 + 150 * abs(math.sin(i * 1.3)); x = 290 + i * 46; d.rectangle((x, 670 - h_, x + 28, 670), outline=col + (int(a * 0.8),), width=3)
    d.line((30, 170, W - 30, 170), fill=col + (a,), width=6)
    for x in range(90, W, 150):
        d.polygon([(x - 18, 170), (x + 18, 170), (x + 30, 214), (x - 30, 214)], outline=col + (a,))
    r = np.random.default_rng(35)
    for _ in range(520):   # gradins : lumières du public des deux côtés
        sd = 1 if r.random() < 0.5 else -1; u = r.uniform(0, 1); x = W / 2 + sd * (300 + 260 * u + r.uniform(-20, 20)); y = r.uniform(430 - 120 * u, HOR - 10)
        s = r.uniform(1.5, 4); d.ellipse((x - s, y - s, x + s, y + s), fill=(NWH if r.random() < 0.6 else col) + (int(a * 0.85),))
    _box(d, C - 900, C + 900, 2.3, 3.6, 90, col, 6, a)
    img = _nfin(img, L)
    if gold:
        B = Image.new("RGBA", (W, H), (0, 0, 0, 0)); bd = ImageDraw.Draw(B)
        for x, tx in ((90, 420), (390, 620), (690, 460), (990, 660)): bd.polygon([(x - 14, 214), (x + 14, 214), (tx + 130, 1250), (tx - 130, 1250)], fill=(255, 220, 150, 46))
        img.alpha_composite(B.filter(ImageFilter.GaussianBlur(14))); _glow(img, (0, 0, W, H), NE, 46, 80)
    if dark: dim(img, 0.4, (0, 0, 0))
    return img

def n_record():
    """studio d'enregistrement : vitre de la régie, console à curseurs, micro suspendu, panneaux acoustiques"""
    img, L = _nbase(0.8); d = ImageDraw.Draw(L)
    d.rounded_rectangle((170, 330, W - 170, 720), 20, outline=NE2 + (255,), width=7)
    for x0 in (300, 540, 780): picto(d, x0, 800, 1.35, NWH, 120)
    d.rectangle((174, 724, W - 174, 900), fill=(6, 5, 5, 255))
    for x in (20, 100, W - 150, W - 70):
        for y in range(320, 860, 60): d.polygon([(x, y), (x + 50, y + 26), (x, y + 52)], outline=NE + (190,))
    _box(d, C - 760, C + 760, 2.7, 3.2, 150, NE, 5)
    for i in range(15):
        x = 300 + i * 34; y = 742; d.line((x, y, x, y + 56), fill=NE + (200,), width=3); yy = y + 12 + 34 * abs(math.sin(i * 2.1)); d.rectangle((x - 8, yy, x + 8, yy + 9), fill=NE2 + (255,))
    d.line((W / 2 + 215, 0, W / 2 + 215, 560), fill=NWH + (220,), width=4)
    return _nfin(img, L)


# =============================================================== ép. 36 (16/12/2026) — Robert Lewandowski « Trop frêle ? » (épisode FOOTBALL de la semaine)
# STYLE DÉFINITIF (néon + pictogramme 3D qui se déplace comme un humain). NOUVEAU : geste de FRAPPE complet (armer, frapper, accompagner) avec le ballon qui part
# dans la profondeur et fait trembler le filet (shoot()), GÉANTS blancs autour d'un petit héros (accroche) qu'il dépasse à la fin (chute en boucle), route de nuit
# animée (road(), voiture du père), village polonais, sortie du club la nuit avec sa mère, banc de touche, stades à 3 niveaux (n_goal).
# Aucun logo, écusson, maillot, drapeau, nom de club ni de compétition à l'écran ; aucun portrait ; coupe générique.
_stamp35 = stamp; _TX35 = TX
def stamp(img, s, center, size, angle, k, col=RED, **kw):
    """tampon sur plaque sombre : lisible devant les tribunes lumineuses"""
    if k <= 0: return 0.0
    f = fit(s, size, 860); tw = ImageDraw.Draw(img).textlength(s, font=F(BOLD, f)); hw, hh = tw / 2 + 46, f * 0.86
    q = math.radians(-angle); pts = [(center[0] + x * math.cos(q) - y * math.sin(q), center[1] + x * math.sin(q) + y * math.cos(q)) for x, y in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
    Z = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(Z).polygon(pts, fill=(5, 4, 6, 215)); img.alpha_composite(Z.filter(ImageFilter.GaussianBlur(7)))
    return _stamp35(img, s, center, f, angle, k, col, **kw)
def TX(d, y, s, size, col, k=None, amp=0.14, maxw=880, stroke=8, x=None): _TX35(d, y, s, size, col, k, amp, maxw, stroke, x)
_pose35 = _pose
def _pose(act, ph, tg):
    if act == "kick":
        P = _pose35("idle", 0, tg); u = ph
        if u < 0.28: a = ease(u / 0.28); t_, f_ = lerp(0, -48, a), lerp(6, 95, a)
        elif u < 0.38: a = (u - 0.28) / 0.10; t_, f_ = lerp(-48, 78, a), lerp(95, 4, a)
        else: a = ease(min(1, (u - 0.38) / 0.42)); t_, f_ = lerp(78, 0, a), lerp(4, 6, a)
        s = t_ / 78
        P.update(tR=t_, fR=f_, tL=-6 * s, fL=12, aR=-45 * s, aL=55 * s, eR=25, eL=25, sL=40, sR=26, lean=8 - 14 * s, yawb=-14 * s, bob=0.012 * abs(s))
        return P
    if act == "hug":
        P = _pose35("idle", 0, tg); P.update(aR=62, eR=26, aL=62, eL=26, sR=16, sL=16, lean=5, head=10); return P
    return _pose35(act, ph, tg)

def series_banner(d, tg):
    if tg > 4.6 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 4.25) / 0.35)
    y = -150 + 220 * e - 260 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 37", 40, GOLD, MONO)

GZ = 3.7; GW = 620; GH = 760     # but : profondeur, demi-largeur, hauteur (unités monde)
def _g(x, h): p = proj(x, GZ); return (p[0], p[1] - h / GZ)

def n_goal(level=1, gold=False, dark=False, mud=False):
    """terrain vu derrière le tireur, grand but au fond. level 1 = petit terrain (palissade, tribune en planches), 2 = tribune moyenne, 3 = grand stade"""
    img, L = _nbase(1.1 if gold else 0.75); d = ImageDraw.Draw(L); col = NE2 if gold else NE
    r = np.random.default_rng(36 + level)
    if level == 1:
        for x in range(0, W, 46): d.rectangle((x, HOR - 120, x + 40, HOR - 4), outline=NE + (170,), width=3)
        d.line((0, HOR - 84, W, HOR - 84), fill=NE + (200,), width=4)
        for j in range(4): d.line((40 + 24 * j, HOR - 130 - 34 * j, 330, HOR - 130 - 34 * j), fill=NE2 + (230,), width=5)
        d.line((30, HOR - 300, 350, HOR - 330), fill=NE + (255,), width=6); d.line((40, HOR - 300, 40, HOR), fill=NE + (255,), width=5); d.line((340, HOR - 328, 340, HOR), fill=NE + (255,), width=5)
        masts = ((C + 1500, 3.4, 1500),)
    else:
        nt = 3 if level == 2 else 7
        for t_ in range(nt):
            y = HOR - 20 - t_ * 58
            d.line([(x, y - 60 * ((x - W / 2) / (W / 2)) ** 2 * (1 + 0.25 * t_)) for x in range(-20, W + 40, 30)], fill=NE + (220,), width=4)
        for _ in range(150 * nt):
            x = r.uniform(0, W); t_ = r.uniform(0, nt - 0.4); y = HOR - 26 - t_ * 58 - 60 * ((x - W / 2) / (W / 2)) ** 2 * (1 + 0.25 * t_)
            d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(NWH if r.random() < 0.6 else NE2) + (210,))
        masts = ((C - 1500, 3.4, 1900), (C + 1500, 3.4, 1900)) if level == 2 else ()
    # lignes : ligne de but, surface, point
    for x in (C - 1500, C + 1500): d.line((proj(x, 0.8), proj(x, GZ)), fill=col + (230,), width=4)
    d.line((proj(C - 2600, GZ), proj(C + 2600, GZ)), fill=col + (255,), width=5)
    d.line((proj(C - 1150, GZ), proj(C - 1150, 2.2), proj(C + 1150, 2.2), proj(C + 1150, GZ)), fill=col + (230,), width=4)
    if mud:
        for x, z in ((C - 380, 1.15), (C + 420, 1.5), (C - 620, 1.9), (C + 120, 2.3), (C + 700, 1.1)):
            p = proj(x, z); rr_ = 190 / z; d.ellipse((p[0] - rr_, p[1] - rr_ * 0.22, p[0] + rr_, p[1] + rr_ * 0.22), outline=NE2 + (200,), width=3); d.ellipse((p[0] - rr_ * 0.6, p[1] - rr_ * 0.12, p[0] + rr_ * 0.6, p[1] + rr_ * 0.12), outline=NE + (130,), width=2)
    # filet puis poteaux
    for i in range(13):
        x = C - GW + i * 2 * GW / 12; d.line((_g(x, 0), _g(x, GH)), fill=NWH + (80,), width=2)
    for j in range(7): d.line((_g(C - GW, GH * j / 7), _g(C + GW, GH * j / 7)), fill=NWH + (80,), width=2)
    d.line((_g(C - GW, 0), _g(C - GW, GH), _g(C + GW, GH), _g(C + GW, 0)), fill=NWH + (255,), width=9)
    for x, z, h in masts:
        p = proj(x, z); d.line((p[0], p[1], p[0], p[1] - h / z), fill=col + (255,), width=6); d.rectangle((p[0] - 46, p[1] - h / z - 44, p[0] + 46, p[1] - h / z), outline=col + (255,), width=4)
    img = _nfin(img, L)
    for x, z, h in masts:
        p = proj(x, z); _glow(img, (p[0] - 70, p[1] - h / z - 70, p[0] + 70, p[1] - h / z + 20), (255, 245, 220), 220 if not dark else 130, 18)
    if level == 3:
        for x in (110, 400, 680, 970): _glow(img, (x - 70, 330, x + 70, 400), (255, 245, 220), 170, 18)
    if gold: _glow(img, (0, 0, W, H), NE, 46, 80)
    if dark: dim(img, 0.38, (0, 0, 0))
    return img

def _tree(d, x, y, h, col=NE, a=220):
    """arbre d'hiver sans feuilles"""
    d.line((x, y, x, y - h), fill=col + (a,), width=max(2, int(h / 34)))
    for u, l_, sg in ((0.4, 0.34, 1), (0.5, 0.32, -1), (0.65, 0.26, 1), (0.75, 0.22, -1), (0.88, 0.14, 1)):
        bx, by = x, y - h * u; d.line((bx, by, bx + sg * h * l_ * 0.7, by - h * l_), fill=col + (a,), width=max(2, int(h / 70)))

def n_village(night=False):
    """village polonais : maisons basses à grand toit, cheminées qui fument, arbres d'hiver, clôtures, petit but en bois, flaques"""
    img, L = _nbase(0.8); d = ImageDraw.Draw(L)
    for x, h in ((60, 190), (365, 240), (610, 170), (835, 230), (1030, 260)): _tree(d, x, HOR, h)
    for x0, w_, h_ in ((90, 230, 90), (420, 170, 70), (650, 170, 80), (880, 190, 95)):
        d.rectangle((x0, HOR - h_, x0 + w_, HOR), fill=(6, 5, 5, 255), outline=NE + (255,), width=5)
        d.polygon([(x0 - 24, HOR - h_), (x0 + w_ / 2, HOR - h_ - 130), (x0 + w_ + 24, HOR - h_)], fill=(6, 5, 5, 255), outline=NE2 + (255,)); d.line((x0 - 24, HOR - h_, x0 + w_ / 2, HOR - h_ - 130, x0 + w_ + 24, HOR - h_), fill=NE2 + (255,), width=5)
        for k_ in (0.25, 0.68): d.rectangle((x0 + w_ * k_, HOR - h_ + 22, x0 + w_ * k_ + 30, HOR - h_ + 56), fill=(255, 214, 130, 235))
        cx_ = x0 + w_ * 0.72; d.rectangle((cx_, HOR - h_ - 130, cx_ + 22, HOR - h_ - 70), outline=NE + (255,), width=4)
        d.line([(cx_ + 11 + 12 * math.sin(i * 0.9), HOR - h_ - 140 - i * 20) for i in range(8)], fill=(190, 190, 200, 120), width=6)
    for sd in (-1, 1):   # clôtures en bois
        for z in np.arange(1.2, 5, 0.35):
            p = proj(C + sd * 980, z); d.line((p[0], p[1], p[0], p[1] - 150 / z), fill=NE + (230,), width=max(2, int(9 / z)))
        for hh in (60, 120): a, b = proj(C + sd * 980, 1.0), proj(C + sd * 980, 6); d.line((a[0], a[1] - hh, b[0], b[1] - hh / 6), fill=NE + (230,), width=4)
    a, b = proj(C + 250, 3.2), proj(C + 900, 3.2); d.line((a, (a[0], a[1] - 150), (b[0], b[1] - 150), b), fill=NWH + (240,), width=8)
    for x, z in ((C - 380, 1.1), (C + 420, 1.45), (C - 560, 1.9), (C + 60, 2.5)):
        p = proj(x, z); rr_ = 200 / z; d.ellipse((p[0] - rr_, p[1] - rr_ * 0.2, p[0] + rr_, p[1] + rr_ * 0.2), outline=NE2 + (210,), width=3)
    img = _nfin(img, L)
    if night: dim(img, 0.25, (0, 0, 0))
    return img

def n_road():
    img, L = _nbase(0.35); d = ImageDraw.Draw(L)
    for x in (C - 620, C + 620): d.line((proj(x, 0.6), proj(x, 60)), fill=NE2 + (255,), width=7)
    r = np.random.default_rng(4); x = 330
    while x < 760:   # la capitale à l'horizon
        w_ = r.uniform(26, 52); h_ = r.uniform(50, 190); d.rectangle((x, HOR - h_, x + w_, HOR), outline=NE2 + (255,), width=3)
        for wy in np.arange(HOR - h_ + 12, HOR - 10, 22): d.rectangle((x + w_ / 2 - 4, wy, x + w_ / 2 + 4, wy + 8), fill=(255, 226, 150, 230))
        x += w_ + r.uniform(4, 16)
    img = _nfin(img, L); _glow(img, (300, HOR - 160, 780, HOR + 20), NE, 130, 60)
    return img

def road(img, tg):
    """éléments qui défilent : pointillés, arbres, + voiture du père vue de dos (deux têtes à l'intérieur)"""
    d = ImageDraw.Draw(img); v = tg * 3.2
    for i in range(14, -1, -1):
        z = (i * 1.1 - v) % 15.4 + 0.75
        a, b = proj(C, z), proj(C, z + 0.45); d.line((a, b), fill=NWH + (255,), width=max(2, int(16 / z)))
        for sd in (-1, 1):
            p = proj(C + sd * 980, z); _tree(d, p[0], p[1], 900 / z, NE, 235)
    z = 1.55; xc = C + 250 + 16 * math.sin(tg * 1.4); s = 1 / z; bx, by = proj(xc, z); by += 3 * math.sin(tg * 17)
    d.ellipse((bx - 330 * s, by - 26, bx + 330 * s, by + 26), fill=(0, 0, 0, 200))
    for sx in (-200, 200): d.rounded_rectangle((bx + (sx - 46) * s, by - 90 * s, bx + (sx + 46) * s, by + 8), 8, fill=(16, 14, 14, 255), outline=NE2 + (255,), width=4)
    d.polygon([(bx - 230 * s, by - 290 * s), (bx - 170 * s, by - 480 * s), (bx + 170 * s, by - 480 * s), (bx + 230 * s, by - 290 * s)], fill=(14, 11, 10, 255), outline=NE + (255,))
    for hx, hr, c in ((-82, 48, NWH), (84, 38, NE)):   # père (blanc) et fils (orange)
        d.ellipse((bx + (hx - hr) * s, by - (350 + hr * 1.0) * s, bx + (hx + hr) * s, by - (350 - hr) * s), fill=c + (255,))
        d.rounded_rectangle((bx + (hx - hr * 1.15) * s, by - 312 * s, bx + (hx + hr * 1.15) * s, by - 280 * s), 10, fill=c + (255,))
    d.line([(bx - 230 * s, by - 290 * s), (bx - 170 * s, by - 480 * s), (bx + 170 * s, by - 480 * s), (bx + 230 * s, by - 290 * s)], fill=NE + (255,), width=7)
    d.rounded_rectangle((bx - 275 * s, by - 290 * s, bx + 275 * s, by - 60 * s), 22, fill=(18, 12, 8, 255), outline=NE + (255,), width=7)
    for sx in (-215, 215):
        _glow(img, (bx + (sx - 60) * s, by - 250 * s, bx + (sx + 60) * s, by - 170 * s), (255, 50, 40), 220, 12)
        ImageDraw.Draw(img).rounded_rectangle((bx + (sx - 40) * s, by - 232 * s, bx + (sx + 40) * s, by - 190 * s), 8, fill=(255, 90, 70, 255))

def n_exit(dark=False):
    """sortie du club la nuit : bâtiment, grille ouverte, allée, lampadaire ; froid"""
    img, L = _nbase_c(COLD, 0.7); d = ImageDraw.Draw(L)
    d.rectangle((250, HOR - 300, 830, HOR), outline=COLD + (230,), width=5)
    for j in range(2):
        for i in range(6): d.rectangle((280 + i * 92, HOR - 270 + j * 120, 340 + i * 92, HOR - 200 + j * 120), outline=COLD + (170,), width=3)
    d.rectangle((490, HOR - 130, 590, HOR), outline=(255, 226, 150, 255), width=5)
    for sd in (-1, 1):
        a = proj(C + sd * 420, 2.9); e = W + 20 if sd > 0 else -20
        d.line((a[0], a[1] - 250, e, a[1] - 250), fill=COLD + (255,), width=6); d.line((a[0], a[1] - 30, e, a[1] - 30), fill=COLD + (255,), width=5)
        for x in np.arange(a[0], e, sd * 34): d.line((x, a[1] - 270, x, a[1]), fill=COLD + (210,), width=4)
        d.rectangle((a[0] - 14, a[1] - 310, a[0] + 14, a[1]), fill=(8, 8, 14, 255), outline=COLD + (255,), width=5)
    p = proj(C - 640, 1.7); d.line((p[0], p[1], p[0], p[1] - 520, p[0] + 70, p[1] - 560), fill=COLD + (255,), width=8)
    img = _nfin_c(img, L, COLD)
    _glow(img, (p[0] + 10, p[1] - 620, p[0] + 140, p[1] - 500), (255, 236, 190), 220, 26); _glow(img, (470, HOR - 150, 610, HOR + 40), (255, 226, 150), 110, 26)
    if dark: dim(img, 0.42, (0, 0, 0))
    return img

def n_bench():
    """banc de touche abrité, terrain éclairé au fond"""
    img, L = _nbase(0.7); d = ImageDraw.Draw(L)
    for t_ in range(3): d.line((0, HOR - 60 - 60 * t_, W, HOR - 60 - 60 * t_), fill=NE + (200,), width=3)
    r = np.random.default_rng(8)
    for _ in range(260): x, y = r.uniform(0, W), HOR - r.uniform(40, 230); d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(NWH if r.random() < 0.6 else NE2) + (190,))
    a, b = proj(C - 860, 2.0), proj(C + 860, 2.0)
    d.rectangle((a[0], a[1] - 420, b[0], b[1]), fill=(8, 6, 6, 235), outline=NE2 + (255,), width=6)
    d.line((a[0] - 30, a[1] - 420, a[0] - 80, a[1] - 350), fill=NE2 + (255,), width=6); d.line((b[0] + 30, b[1] - 420, b[0] + 80, b[1] - 350), fill=NE2 + (255,), width=6); d.line((a[0] - 80, a[1] - 350, b[0] + 80, b[1] - 350), fill=NE2 + (200,), width=4)
    for i in range(1, 6): x = lerp(a[0], b[0], i / 6); d.line((x, a[1] - 420, x, a[1]), fill=NE + (110,), width=3)
    _box(d, C - 840, C + 840, 1.72, 1.95, 130, NE, 5)
    return _nfin(img, L)

def MAN(img, xw, z, th, act, tg, hs=0.97, skirt=False, ph=0.0, alpha=235):
    gx, gy = proj(xw, z); return PIC(img, gx, gy, HREF * hs / z, th, act, ph, tg, col=NWH, skirt=skirt, glow=False, alpha=alpha)

def _H(img, typ, k, tg, item=None, hs=1.0, ball_=False):
    xw, z, th, act, ph = track(k, CHAR[typ](k)); gx, gy = proj(xw, z); hpx = HREF * hs / z
    J = PIC(img, gx, gy, hpx, th, act, ph, tg, skirt=False, item=item if item == "suit" else None); d = ImageDraw.Draw(img); s = hpx / 560
    if item == "cup": _TR2(d, J["handR"][0], J["handR"][1] - 70 * s, 0.75 * s, GOLD)
    if ball_:
        f = J["footR"] if J["footR"][1] >= J["footL"][1] - 1 else J["footL"]; lead = math.sin(math.radians(th)); dep = -math.cos(math.radians(th))
        ball(d, f[0] + lead * 0.06 * hpx, gy - 0.035 * hpx + dep * 0.02 * hpx, 0.04 * hpx, WHITE, tg * 9, None)
    return J


# =============================================================== ép. 37 (17/12/2026) — Bruce Lee « On t'a jugé sur ton accent ? »
# STYLE DÉFINITIF (néon + pictogramme 3D). NOUVEAU : enchaînement d'ART MARTIAL en solo (garde, coup de poing, coup de pied haut, saut), porté seul ou avec des
# élèves blancs qui imitent ; plateau de serveur ; ondes de voix qui se brisent (accent) ; décors plateau d'audition, paquebot à quai, restaurant à lanternes avec
# chambre au-dessus, ruelle de briques, chambre sous la pluie, océan traversé, tournage dans la jungle, baie de Hong Kong, boulevard aux étoiles.
# Aucun nom de personne, de série, de film ni de studio à l'écran ; aucun portrait, costume reconnaissable, arme ni adversaire.
_pose36 = _pose
def _pose(act, ph, tg):
    if act == "tray":     # marche en portant un plateau
        P = _pose36("walk", ph, tg); P.update(aR=150, eR=-20, sR=12, lean=2); return P
    if act not in ("form", "guard", "fly", "lying"): return _pose36(act, ph, tg)
    P = _pose36("idle", 0, tg)
    G = dict(tL=16, fL=14, tR=-16, fR=14, aL=58, eL=62, aR=42, eR=88, sL=6, sR=6, lean=4, yawb=-14, bob=-0.02)
    P.update(G); P["bob"] += 0.006 * math.sin(tg * 7)
    if act == "guard": return P
    if act == "fly":
        P.update(tR=92, fR=4, tL=48, fL=118, aR=-30, eR=40, aL=70, eL=50, lean=-16, yawb=14, bob=0); return P
    u = (tg % 2.0) / 2.0
    def bump(a, b, c_, d_): return ease((u - a) / (b - a)) if u < b else (1.0 if u < c_ else 1 - ease((u - c_) / (d_ - c_)))
    def go(tgt, w):
        for q, v in tgt.items(): P[q] = lerp(P[q], v, max(0.0, min(1.0, w)))
    go(dict(aR=92, eR=0, yawb=24, tL=30, fL=30, lean=10), bump(0.06, 0.12, 0.17, 0.24))
    go(dict(aL=92, eL=0, yawb=-26, tL=32, fL=32, lean=10), bump(0.26, 0.32, 0.37, 0.44))
    go(dict(tR=118, fR=2, tL=-4, fL=8, lean=-26, aR=-20, eR=40, aL=40, eL=70, bob=0.0, yawb=20), bump(0.50, 0.60, 0.70, 0.86))
    return P

# ---------------------------------------------------------------- décors
def n_casting(dark=False):
    """plateau d'audition : rampe de projecteurs, grand cyclorama vide, croix au sol, caméra"""
    img, L = _nbase(0.8); d = ImageDraw.Draw(L)
    d.rectangle((150, 250, W - 150, HOR), outline=NE + (255,), width=6)
    for i in range(1, 6): d.line((150 + i * 130, 250, 150 + i * 130, HOR), fill=NE + (70,), width=2)
    d.line((30, 170, W - 30, 170), fill=NE2 + (255,), width=6)
    for x in range(110, W - 60, 170): d.polygon([(x - 22, 170), (x + 22, 170), (x + 38, 224), (x - 38, 224)], outline=NE2 + (255,))
    for s in (1, -1): d.line((proj(C - 130, 1.7 + 0.16 * s), proj(C + 130, 1.7 - 0.16 * s)), fill=NWH + (255,), width=7)
    img = _nfin(img, L)
    for x in range(110, W - 60, 170): _glow(img, (x - 34, 214, x + 34, 258), (255, 240, 200), 170, 10)
    B = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(B).polygon([(C - 30, 224), (C + 30, 224), (C + 250, 1240), (C - 250, 1240)], fill=(255, 225, 160, 50)); img.alpha_composite(B.filter(ImageFilter.GaussianBlur(16)))
    if dark: dim(img, 0.4, (0, 0, 0))
    return img

def _ship(d, x, y, s, col=NE2):
    """paquebot de profil, posé sur l'eau en (x, y)"""
    d.polygon([(x - 420 * s, y - 130 * s), (x + 470 * s, y - 150 * s), (x + 370 * s, y), (x - 360 * s, y)], fill=(6, 6, 10, 255), outline=col + (255,))
    d.line([(x - 420 * s, y - 130 * s), (x + 470 * s, y - 150 * s), (x + 370 * s, y), (x - 360 * s, y), (x - 420 * s, y - 130 * s)], fill=col + (255,), width=max(3, int(7 * s)))
    for j, (x0, x1) in enumerate(((-320, 300), (-270, 230), (-210, 150))):
        d.rectangle((x + x0 * s, y - (200 + 62 * j) * s, x + x1 * s, y - (138 + 62 * j) * s), fill=(6, 6, 10, 255), outline=col + (255,), width=max(2, int(5 * s)))
        for wx in np.arange(x0 + 24, x1 - 14, 40): d.rectangle((x + wx * s, y - (180 + 62 * j) * s, x + (wx + 16) * s, y - (162 + 62 * j) * s), fill=(255, 220, 140, 240))
    for cx_ in (-120, 0): d.polygon([(x + cx_ * s, y - 324 * s), (x + (cx_ + 56) * s, y - 324 * s), (x + (cx_ + 44) * s, y - 440 * s), (x + (cx_ - 12) * s, y - 440 * s)], fill=(6, 6, 10, 255), outline=NE + (255,))
    for wx in range(-340, 380, 48): d.ellipse((x + (wx - 7) * s, y - 80 * s, x + (wx + 7) * s, y - 66 * s), fill=(255, 220, 140, 230))

def n_dock():
    """quai la nuit : paquebot, bollards, vagues"""
    img, L = _nbase(0.55); d = ImageDraw.Draw(L)
    _ship(d, 560, HOR + 10, 1.0)
    for j in range(4): d.line([(x, HOR + 18 + 13 * j + 5 * math.sin(x * 0.05 + j * 1.7)) for x in range(-20, W + 40, 20)], fill=ICE + (190 - 30 * j,), width=3)
    for z in (1.3, 1.9, 2.8):
        for sd in (-1, 1): _box(d, C + sd * 820 - 45, C + sd * 820 + 45, z, z + 0.1, 110, NE2, 4)
    return _nfin(img, L)

def n_resto():
    """restaurant de quartier : salle au rez-de-chaussée (lanternes, tables), petite chambre éclairée juste au-dessus"""
    img, L = _nbase(0.8); d = ImageDraw.Draw(L)
    d.rectangle((60, 560, W - 60, HOR), outline=NE + (255,), width=6); d.rectangle((60, 300, W - 60, 560), outline=NE + (230,), width=5)
    for j in range(4): d.line((60, 330 + 60 * j, 380, 330 + 60 * j), fill=NE + (90,), width=2); d.line((700, 330 + 60 * j, W - 60, 330 + 60 * j), fill=NE + (90,), width=2)
    d.rectangle((400, 330, 680, 545), fill=(60, 40, 14, 255), outline=NE2 + (255,), width=7)    # chambre : lit, ampoule
    d.rectangle((430, 490, 590, 522), outline=NWH + (255,), width=4); d.rectangle((430, 474, 470, 492), fill=NWH + (230,)); d.line((620, 335, 620, 380), fill=NWH + (230,), width=3); d.ellipse((608, 378, 632, 404), fill=(255, 235, 170, 255))
    for i in range(8): d.line((W - 70 - 34 * i, HOR - 40 * i, W - 104 - 34 * i, HOR - 40 * i, W - 104 - 34 * i, HOR - 40 * (i + 1)), fill=NE2 + (255,), width=5)
    for x in (150, 330, 520, 690): d.line((x, 560, x, 600), fill=NE + (255,), width=3); d.ellipse((x - 34, 600, x + 34, 652), fill=(150, 40, 20, 255), outline=NE2 + (255,), width=4); d.line((x, 652, x, 676), fill=NE2 + (255,), width=3)
    for xc, z in ((C - 720, 2.2), (C + 560, 2.5), (C - 820, 1.35), (C + 860, 1.4)):
        p = proj(xc, z); d.ellipse((p[0] - 190 / z, p[1] - 205 / z, p[0] + 190 / z, p[1] - 145 / z), fill=(10, 8, 8, 255), outline=NE2 + (255,), width=4); d.line((p[0], p[1] - 150 / z, p[0], p[1]), fill=NE2 + (255,), width=5)
        for dx in (-70, 40): d.ellipse((p[0] + (dx - 24) / z, p[1] - 190 / z, p[0] + (dx + 24) / z, p[1] - 174 / z), outline=NWH + (255,), width=3)
    img = _nfin(img, L)
    for x in (150, 330, 520, 690): _glow(img, (x - 50, 590, x + 50, 664), (255, 110, 50), 150, 18)
    _glow(img, (400, 330, 680, 545), (255, 220, 140), 110, 30)
    return img

def n_alley():
    """ruelle : deux murs de briques qui fuient vers le fond, escaliers de secours, lampe, voitures garées au bout"""
    img, L = _nbase(0.8); d = ImageDraw.Draw(L); Z0, Z1 = 0.75, 5.0; HH = 1500
    P = lambda x, z, h: (proj(x, z)[0], proj(x, z)[1] - h / z)
    for sd in (-1, 1):
        x = C + sd * 1000
        for h in range(0, HH + 1, 125): d.line((P(x, Z0, h), P(x, Z1, h)), fill=NE + (255 if h in (0, HH) else 120,), width=5 if h in (0, HH) else 2)
        zs = np.geomspace(Z0, Z1, 18)
        for i, z in enumerate(zs):
            for j in range(12):
                if (i + j) % 2 == 0: d.line((P(x, z, 125 * j), P(x, z, 125 * (j + 1))), fill=NE + (110,), width=2)
        for j, z in enumerate((1.5, 2.3, 3.4)):    # balcons de secours
            a, b = P(x, z, 800), P(x, z * 1.25, 800); dx = -sd * 150
            d.line((a, (a[0] + dx / z, a[1]), (b[0] + dx / z / 1.25, b[1]), b), fill=NE2 + (255,), width=4); d.line(((a[0] + dx / z, a[1]), (a[0] + dx / z, a[1] - 130 / z), (b[0] + dx / z / 1.25, b[1] - 104 / z)), fill=NE2 + (255,), width=3)
            for k_ in range(5): d.line((a[0] + dx / z * 0.4, a[1] + 60 * k_ / z, a[0] + dx / z * 0.8, a[1] + 60 * k_ / z), fill=NE2 + (220,), width=3)
    _car(d, C - 330, 5.4, NE); _car(d, C + 330, 5.6, NE)
    img = _nfin(img, L); _glow(img, (C - 170, 430, C + 170, HOR + 60), (255, 215, 140), 90, 60)
    return img

def n_bedroom(dark=False):
    """chambre la nuit, froide : lit, fenêtre sous la pluie, calendrier, chaussures contre le mur"""
    img, L = _nbase_c(COLD, 0.6); d = ImageDraw.Draw(L)
    d.rectangle((40, 200, W - 40, HOR), outline=COLD + (220,), width=5)
    d.rectangle((620, 290, 920, 640), outline=COLD + (255,), width=7); d.line((770, 290, 770, 640), fill=COLD + (255,), width=4); d.line((620, 465, 920, 465), fill=COLD + (255,), width=4)
    r = np.random.default_rng(70)
    for _ in range(50): x, y = r.uniform(626, 914), r.uniform(296, 615); d.line((x, y, x - 5, y + 22), fill=(170, 200, 255, 160), width=2)
    d.rectangle((170, 330, 390, 570), outline=COLD + (255,), width=5); d.rectangle((170, 330, 390, 378), fill=COLD + (200,))
    for i in range(5):
        for j in range(4): d.rectangle((184 + i * 40, 394 + j * 42, 212 + i * 40, 424 + j * 42), outline=COLD + (200,), width=2); d.line((184 + i * 40, 394 + j * 42, 212 + i * 40, 424 + j * 42), fill=RED2 + (230,), width=3)
    _box(d, C - 620, C + 620, 1.75, 2.6, 130, COLD, 6)
    a, b = proj(C - 620, 2.6), proj(C + 620, 2.6); d.rectangle((a[0] - 16, a[1] - 130, a[0], a[1]), outline=COLD + (255,), width=4)
    img = _nfin_c(img, L, COLD)
    if dark: dim(img, 0.42, (0, 0, 0))
    return img

def n_ocean(gold=True):
    """l'océan : vagues à perte de vue, soleil à l'horizon"""
    img = Image.new("RGBA", (W, H), (4, 4, 6, 255)); L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.ellipse((C - 230, HOR - 260, C + 230, HOR + 200), fill=(255, 170, 60, 80), outline=NE2 + (255,), width=7); d.rectangle((0, HOR, W, H), fill=(4, 4, 6, 255))
    for i in range(26):
        y = HOR + 6 + 2.0 * i ** 1.85; amp = 2 + 0.9 * i; d.line([(x, y + amp * math.sin(x * 0.055 / (1 + i * 0.12) + i * 2.1)) for x in range(-20, W + 40, 14)], fill=(NE2 if abs(i - 4) < 4 else NE) + (235,), width=2 + i // 5)
    d.line((0, HOR, W, HOR), fill=NE + (255,), width=5)
    img = _nfin(img, L); _glow(img, (C - 300, HOR - 320, C + 300, HOR + 120), NE, 120, 70); return img

def n_jungle():
    """tournage en Asie : palmiers, collines, rivière, caméra sur trépied et clap"""
    img, L = _nbase(1.0); d = ImageDraw.Draw(L)
    d.line([(x, HOR - 110 - 70 * math.sin(x * 0.006 + 1) - 34 * math.sin(x * 0.017)) for x in range(-10, W + 20, 18)], fill=NE + (230,), width=5)
    for x, h in ((70, 560), (210, 400), (890, 430), (1010, 600), (770, 300), (330, 270)): _palm(d, x, HOR, h, NE2 if h > 420 else NE)
    for xc, z in ((C - 800, 1.35),):
        q = proj(xc, z); s = 1 / z
        for dx in (-90, 0, 90): d.line((q[0], q[1] - 420 * s, q[0] + dx * s, q[1]), fill=NWH + (240,), width=4)
        d.rectangle((q[0] - 90 * s, q[1] - 560 * s, q[0] + 90 * s, q[1] - 420 * s), fill=(8, 8, 10, 255), outline=NWH + (255,), width=5); d.polygon([(q[0] + 90 * s, q[1] - 520 * s), (q[0] + 150 * s, q[1] - 560 * s), (q[0] + 150 * s, q[1] - 430 * s), (q[0] + 90 * s, q[1] - 465 * s)], outline=NWH + (255,))
        for dx in (-45, 45): d.ellipse((q[0] + (dx - 42) * s, q[1] - 645 * s, q[0] + (dx + 42) * s, q[1] - 561 * s), outline=NWH + (255,), width=4)
    img = _nfin(img, L); _glow(img, (0, 0, W, H), NE, 34, 80); return img

def n_hk(gold=False):
    """baie de Hong Kong la nuit : pic, forêt de tours, jonque à voiles, reflets"""
    img, L = _nbase(1.0 if gold else 0.7); d = ImageDraw.Draw(L)
    d.line([(-10, HOR - 330), (150, HOR - 430), (330, HOR - 620), (470, HOR - 560), (640, HOR - 690), (820, HOR - 500), (960, HOR - 430), (W + 10, HOR - 300)], fill=NE + (200,), width=5)
    r = np.random.default_rng(852); x = -20
    while x < W:
        w_ = r.uniform(44, 92); h_ = r.uniform(170, 470)
        d.rectangle((x, HOR - h_, x + w_, HOR), fill=(6, 5, 6, 255), outline=(NE2 if r.random() < 0.4 else NE) + (255,), width=4)
        for wy in np.arange(HOR - h_ + 16, HOR - 14, 26):
            for wx in np.arange(x + 9, x + w_ - 10, 17):
                if r.random() < 0.55: d.rectangle((wx, wy, wx + 8, wy + 11), fill=(255, 222, 140, int(r.uniform(120, 245))))
        x += w_ + r.uniform(3, 18)
    for sd, jx in ((1, 890),):     # jonque
        jy = HOR + 120; d.polygon([(jx - 120, jy - 40), (jx + 120, jy - 56), (jx + 84, jy), (jx - 90, jy)], fill=(8, 6, 6, 255), outline=NWH + (255,))
        for mx, mh in ((-44, 210), (40, 170)):
            d.polygon([(jx + mx, jy - 46), (jx + mx - 12, jy - mh), (jx + mx + 74, jy - mh * 0.72), (jx + mx + 62, jy - 50)], fill=(50, 24, 8, 255), outline=NE2 + (255,))
            for q in (0.3, 0.5, 0.7): d.line((jx + mx - 8, jy - mh * q - 14, jx + mx + 68, jy - mh * q * 0.8 - 18), fill=NE2 + (230,), width=3)
    img = _nfin(img, L)
    if gold: _glow(img, (0, 0, W, H), NE, 44, 80)
    return img

def n_boulevard():
    """boulevard aux étoiles : palmiers, façades, projecteurs de première, grandes étoiles posées au sol jusqu'à l'horizon"""
    img, L = _nbase(0.7); d = ImageDraw.Draw(L)
    r = np.random.default_rng(93); x = -20
    while x < W:
        w_ = r.uniform(110, 190); h_ = r.uniform(120, 260); d.rectangle((x, HOR - h_, x + w_, HOR), outline=NE + (220,), width=4); d.rectangle((x + 16, HOR - h_ + 22, x + w_ - 16, HOR - h_ + 54), outline=NE2 + (230,), width=3); x += w_ + r.uniform(4, 20)
    for sd in (-1, 1):
        for z in (1.5, 2.2, 3.3, 5.0): p = proj(C + sd * 1020, z); _palm(d, p[0], p[1], 1250 / z, NE2)
        for z in (0.95, 1.3, 1.8, 2.6, 3.9): _fstar(d, C + sd * 400, z, 170, NE, 4)
    img = _nfin(img, L)
    B = Image.new("RGBA", (W, H), (0, 0, 0, 0)); bd = ImageDraw.Draw(B)
    for x0, x1 in ((200, 60), (420, 560), (860, 720)): bd.polygon([(x0 - 8, HOR), (x0 + 8, HOR), (x1 + 70, 0), (x1 - 70, 0)], fill=(255, 220, 150, 60))
    img.alpha_composite(B.filter(ImageFilter.GaussianBlur(10))); _glow(img, (0, 0, W, H), NE, 36, 80)
    return img

def _fstar(d, xw, z, r, col, w=5, fill=None, k=1.0):
    """étoile couchée sur le sol (en perspective)"""
    pts = []
    for i in range(10):
        q = math.radians(-90 + i * 36); rr_ = (r if i % 2 == 0 else r * 0.42) * k; pts.append(proj(xw + rr_ * math.cos(q), max(0.45, z - 0.0012 * rr_ * math.sin(q))))
    if fill: d.polygon(pts, fill=fill)
    d.line(pts + [pts[0]], fill=col + (255,), width=w)


# =============================================================== ép. 38 (18/12/2026) — Usain Bolt « Critiqué par les tiens ? »
# STYLE DÉFINITIF (néon + pictogramme 3D). NOUVEAU : SPRINT face caméra (race() : couloirs qui défilent, adversaires blancs), pose « limp » (main sur la cuisse),
# pose « start » (départ accroupi), huées du stade (boo()), chrono LED (chrono()), gros plan du lacet défait (shoe()), arc de médailles (medals()),
# pistes n_track(kind) : king (palmiers, collines), athens (temple sur la colline), ny (gratte-ciel), pekin (gradins en vagues), berlin (colonnes) ; village n_jam.
# Aucun nom de personne, anneau, logo, drapeau ni tenue officielle ; le geste de victoire célèbre de l'athlète n'est PAS repris.
_pose37 = _pose
def _pose(act, ph, tg):
    if act == "limp":
        P = _pose37("idle", 0, tg); b = math.sin(tg * 3)
        P.update(tR=24, fR=58, tL=-4, fL=10, aR=14, eR=26, aL=-12, eL=40, lean=24 + 2 * b, head=30, bob=-0.03, sR=2); return P
    if act == "start":
        P = _pose37("idle", 0, tg); P.update(tL=98, fL=112, tR=40, fR=112, aR=4, eR=0, aL=4, eL=0, lean=66, head=-30, bob=-0.17, sR=14, sL=14); return P
    return _pose37(act, ph, tg)

def series_banner(d, tg):
    if tg > 3.75 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 3.4) / 0.35); y = -150 + 275 * e - 300 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 38", 40, GOLD, MONO)

LANES = [C + (i - 3) * 330 for i in range(7)]
def n_track(kind="king", gold=False, dark=False):
    """piste d'athlétisme vue dans l'axe : couloirs qui fuient vers l'horizon, gradins à points des deux côtés, fond propre à la ville"""
    img, L = _nbase(0.28); d = ImageDraw.Draw(L); col = NE2 if gold else NE; r = np.random.default_rng(len(kind) * 7 + 38)
    if kind == "king":
        for yb, amp, a in ((HOR - 150, 170, 150), (HOR - 90, 130, 220)):
            d.line([(x, yb - amp * (0.5 + 0.5 * math.sin(x / 190 + amp))) for x in range(-10, W + 30, 20)], fill=NE + (a,), width=4)
        for px, ph in ((240, 250), (420, 190), (700, 200), (860, 260)): _palm(d, px, HOR, ph, NE2, 255)
    elif kind == "athens":
        d.line([(120, HOR), (270, HOR - 100), (340, HOR - 125), (760, HOR - 125), (830, HOR - 95), (980, HOR)], fill=NE + (255,), width=5)
        y = HOR - 125
        d.rectangle((370, y - 20, 730, y), outline=NWH + (255,), width=4)
        for i in range(8): x = 392 + i * 45; d.rectangle((x, y - 140, x + 18, y - 20), outline=NWH + (255,), width=4)
        d.rectangle((374, y - 166, 726, y - 140), outline=NWH + (255,), width=4); d.line((362, y - 166, 550, y - 232, 738, y - 166), fill=NWH + (255,), width=5)
    elif kind == "ny":
        x = -10
        while x < W:
            w_ = r.uniform(44, 100); h_ = r.uniform(180, 520); d.rectangle((x, HOR - h_, x + w_, HOR), fill=(6, 5, 6, 255), outline=(NE2 if r.random() < 0.35 else NE) + (255,), width=4)
            if r.random() < 0.3: d.line((x + w_ / 2, HOR - h_, x + w_ / 2, HOR - h_ - 80), fill=NE2 + (255,), width=4)
            for wy in np.arange(HOR - h_ + 16, HOR - 14, 28):
                for wx in np.arange(x + 10, x + w_ - 10, 18):
                    if r.random() < 0.5: d.rectangle((wx, wy, wx + 8, wy + 12), fill=(255, 222, 140, int(r.uniform(110, 240))))
            x += w_ + r.uniform(2, 14)
    elif kind == "pekin":
        for t_ in range(7): d.line([(x, HOR - 30 - t_ * 62 - 46 * math.sin(x / 175 + t_ * 0.7)) for x in range(-10, W + 30, 18)], fill=NE + (230,), width=4)
    else:
        for i in range(13): x = 20 + i * 84; d.rectangle((x, HOR - 300, x + 24, HOR - 30), outline=NE2 + (255,), width=4)
        for yy in (HOR - 340, HOR - 300, HOR - 30): d.line((0, yy, W, yy), fill=NE2 + (255,), width=6)
    # gradins latéraux
    for sd in (-1, 1):
        for t_ in range(6):
            a, b = proj(C + sd * 1420, 1.0), proj(C + sd * 1420, 12); hh = 110 + t_ * 105
            d.line((a[0] + sd * 40 * t_, a[1] - hh, b[0], b[1] - hh / 12), fill=NE + (190,), width=4)
            for _ in range(46):
                z = 1.0 / r.uniform(1 / 9, 1.0); p = proj(C + sd * (1420 + 40 * t_), z); s = max(2, 13 / z); y = p[1] - (hh + 45) / z
                d.ellipse((p[0] - s, y - s, p[0] + s, y + s), fill=(NWH if r.random() < 0.65 else NE2) + (215,))
    for i, x in enumerate([C + (j - 3.5) * 330 for j in range(8)]): d.line((proj(x, 0.5), proj(x, 40)), fill=(NWH if 0 < i < 7 else col) + (255 if gold else 215,), width=5)
    img = _nfin(img, L)
    for x in (70, W - 70): _glow(img, (x - 90, 250, x + 90, 330), (255, 245, 220), 190 if not dark else 70, 22)
    if gold: _glow(img, (0, 0, W, H), NE, 46, 80)
    if dark: dim(img, 0.45, (0, 0, 0))
    return img

def n_jam():
    """village de Jamaïque : collines rondes, palmiers, épicerie au toit de tôle avec auvent rayé, chemin de terre, guichet de cricket en bois"""
    img, L = _nbase(0.7); d = ImageDraw.Draw(L)
    for yb, amp, w_, a in ((HOR - 170, 190, 210, 150), (HOR - 60, 150, 150, 230)): d.line([(x, yb - amp * abs(math.sin(x / w_ + amp))) for x in range(-10, W + 30, 14)], fill=NE + (a,), width=4)
    x0, x1, yb = 590, 1010, HOR + 70
    d.rectangle((x0, yb - 250, x1, yb), fill=(7, 5, 5, 255), outline=NE2 + (255,), width=7)
    d.polygon([(x0 - 40, yb - 250), (x0 + 30, yb - 350), (x1 - 30, yb - 350), (x1 + 40, yb - 250)], fill=(12, 8, 6, 255), outline=NE2 + (255,))
    for j in range(12): x = x0 - 20 + j * 39; d.line((x, yb - 250, lerp(x, (x0 + x1) / 2, 0.16), yb - 350), fill=NE + (200,), width=3)
    for j in range(8): d.polygon([(x0 + 20 + j * 48, yb - 180), (x0 + 68 + j * 48, yb - 180), (x0 + 62 + j * 49, yb - 130), (x0 + 12 + j * 49, yb - 130)], fill=(NE if j % 2 else NWH) + (225,))
    d.rectangle((x0 + 40, yb - 124, x0 + 230, yb - 36), fill=(255, 214, 130, 120), outline=NE2 + (255,), width=4)
    for j in range(5): d.ellipse((x0 + 52 + j * 34, yb - 66, x0 + 80 + j * 34, yb - 38), fill=NE2 + (255,))
    d.rectangle((x0 + 280, yb - 150, x0 + 370, yb), outline=NE2 + (255,), width=5)
    for px, py, ph in ((60, HOR + 40, 520), (250, HOR, 330), (500, HOR + 10, 400), (1060, HOR + 50, 600)): _palm(d, px, py, ph, NE2 if ph > 450 else NE, 255)
    d.line((proj(C - 420, 0.6), proj(C - 120, 9)), fill=NE2 + (200,), width=5); d.line((proj(C + 520, 0.6), proj(C - 60, 9)), fill=NE2 + (200,), width=5)
    for dx in (-60, 0, 60): a = proj(C - 640 + dx, 1.5); d.line((a[0], a[1], a[0], a[1] - 190), fill=NWH + (255,), width=9)
    return _nfin(img, L)

KING = n_track("king", True); KING_D = n_track("king", False, True); ATH = n_track("athens"); NYT = n_track("ny", True); PEK = n_track("pekin", True); BER = n_track("berlin", True); JAM = n_jam()
STAD_AMAT = KING_D
KD_ARR = np.asarray(KING_D.convert("RGB")).astype(np.float32); KG_ARR = np.asarray(KING.convert("RGB")).astype(np.float32)

def ground(img, tg, v=2.6):
    """repères de piste qui défilent (la caméra recule devant les coureurs)"""
    d = ImageDraw.Draw(img)
    for i in range(16):
        z = (i * 0.8 + v * tg) % 12.8 + 0.55; f = min(1, (z - 0.55) / 0.5) * min(1, (13.3 - z) / 3)
        for x in [C + (j - 3.5) * 330 for j in range(8)]:
            a, b = proj(x - 60, z), proj(x + 60, z); d.line((a, b), fill=NE2 + (int(255 * max(0, f)),), width=max(2, int(9 / z)))

def speedlines(img, tg, a=1.0):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); rr = np.random.default_rng(int(tg * 24) % 613)
    for _ in range(26):
        q = rr.uniform(0, 2 * math.pi); r0 = rr.uniform(560, 800); r1 = r0 + rr.uniform(160, 500)
        d.line((W / 2 + r0 * math.cos(q), 1050 + r0 * math.sin(q), W / 2 + r1 * math.cos(q), 1050 + r1 * math.sin(q)), fill=(255, 220, 160, int(150 * a)), width=int(rr.uniform(3, 8)))
    img.alpha_composite(L)

def RUNH(img, xw, z, tg, hs=1.0, col=None, th=180, f=2.1, alpha=255, act="run"):
    gx, gy = proj(xw, z); ph = tg * f * 2 * math.pi
    return PIC(img, gx, gy - 16 * abs(math.sin(ph)) / z, HREF * hs / z, th, act, ph, tg, col=col, glow=col is None, alpha=alpha)

def race(img, tg, hero_z, others, hx=C):
    """sprint face caméra : adversaires blancs (couloir, profondeur), héros orange ; dessin du plus loin au plus près"""
    ground(img, tg); items = [(z, x, False) for x, z in others] + [(hero_z, hx, True)]; J = None
    for z, x, h in sorted(items, key=lambda q: -q[0]):
        if h: J = RUNH(img, x, z, tg, 1.06, None, 180, 2.3)
        else: RUNH(img, x, z, tg + x * 0.001, 0.97, NWH, 180, 2.1, 235)
    return J

def boo(img, tg, k, n=9):
    """huées qui descendent des gradins"""
    if k <= 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); rr = np.random.default_rng(6)
    for i in range(n):
        q = (tg * 0.7 + i * 0.37) % 1.0; sd = -1 if i % 2 else 1; y0 = 800 + (i // 2) * 105; x = W / 2 + sd * lerp(360, 290, q); y = y0 + 40 * q
        s = int(lerp(44, 78, q)); text(d, (x, y), "HOU !" if i % 3 else "HOUUU", s, ICE + (int(245 * math.sin(math.pi * q) * min(1, k / 0.3)),), BOLD, stroke=6, scol=(4, 6, 12, int(200 * math.sin(math.pi * q))))
    img.alpha_composite(L)

def chrono(img, cx, cy, v, k, col=GOLD, s=1.0):
    d = ImageDraw.Draw(img); t_ = f"{v:.2f}".replace(".", ","); e = eout(k / 0.2); hw, hh = 350 * s * e, 130 * s
    _glow(img, (cx - hw, cy - hh, cx + hw, cy + hh), col, 110, 34); d = ImageDraw.Draw(img)
    d.rounded_rectangle((cx - hw, cy - hh, cx + hw, cy + hh), 26, fill=(8, 7, 8, 255), outline=col, width=9)
    if e > 0.8: text(d, (cx, cy), t_, int(200 * s), col, MONO)

def shoe(img, cx, cy, k, tg):
    """loupe : chaussure de course générique au lacet défait qui se balance"""
    if k <= 0: return
    r = 205 * (eout(k / 0.22) + 0.08 * math.exp(-k * 7)); _glow(img, (cx - r, cy - r, cx + r, cy + r), NE, 120, 30); d = ImageDraw.Draw(img); s = r / 205
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(8, 7, 9, 255), outline=GOLD, width=9); y = cy + 18 * math.sin(tg * 9)
    q = lambda a, b: (cx + a * s, y + b * s)
    d.polygon([q(-150, 60), q(-140, -60), q(-70, -80), q(-30, -30), q(60, 0), q(130, 22), q(152, 60)], fill=NE)
    d.rounded_rectangle((*q(-156, 56), *q(158, 84)), 10, fill=NWH)
    for i in range(4): d.line((q(-58 + 30 * i, -46 + 16 * i), q(-20 + 30 * i, -70 + 22 * i)), fill=NWH, width=int(9 * s))
    for sg, ln in ((1, 120), (-1, 95)):
        pts = [q(-34 + sg * 12 * j + 16 * math.sin(tg * 8 + j + sg), -62 - 30 * math.sin(j * 0.6) + j * ln / 9) for j in range(9)]; d.line(pts, fill=WHITE, width=int(10 * s), joint="curve")

def medals(img, k, n=8):
    d = ImageDraw.Draw(img)
    for i in range(n):
        ki = k - 0.1 * i
        if ki <= 0: continue
        q = math.radians(180 + 180 * (i + 0.5) / n); x, y = W / 2 + 365 * math.cos(q), 1190 + 400 * math.sin(q); r = 50 * (1 + 0.6 * math.exp(-ki * 9)) * eout(ki / 0.12)
        d.polygon([(x - 34, y - 96), (x - 8, y - 96), (x + 14, y - 34), (x - 10, y - 30)], fill=NE); d.polygon([(x + 34, y - 96), (x + 8, y - 96), (x - 14, y - 34), (x + 10, y - 30)], fill=RED2)
        d.ellipse((x - r, y - r, x + r, y + r), fill=GOLD, outline=(255, 240, 190), width=6); d.ellipse((x - r * 0.68, y - r * 0.68, x + r * 0.68, y + r * 0.68), outline=(170, 110, 20), width=4); text(d, (x, y), "1", int(r * 0.9), (120, 70, 10), BOLD)

def fans(img, tg, act, n=10, seed=3):
    """spectateurs blancs au bord de la piste"""
    for i in range(n):
        sd = 1 if i % 2 else -1; z = 3.6 - 0.5 * (i // 2); MAN(img, C + sd * (1020 + 50 * (i % 3)), z, 180 - sd * 50, act if act != "raise" or (i + int(tg * 3)) % 3 else "wave", tg + i * 0.4, 0.95)

# ---------------------------------------------------------------- trajectoires (la caméra suit)
def fixed(x, z, act="idle", th=180): return lambda k: [(0, x, z, act, th), (60, x, z, act, th)]
def ch_village(k):
    c = RM("quinze", "village")
    if k < c: return [(0, C - 820, 2.3, None, 90), (max(1.0, c), C + 260, 1.15, "run", None)]
    return [(c, C, 2.8, None, 180), (c + 0.9, C, 1.5, "run", None), (c + 1.0, C, 1.5, "raise", 180), (c + 30, C, 1.5, "raise", 180)]
def ch_athenes(k):
    e = RM("cinq", "athenes")
    if k < e: return [(0, C, 1.5, None, 0), (1.0, C, 1.6, "walk", None), (1.1, C, 1.6, "start", 135), (30, C, 1.6, "start", 135)]
    return [(e, C, 2.3, "run", 180), (e + 30, C, 2.3, "run", 180)]
def ch_doute(k): return [(0, C, 1.6, "sad", 180), (30, C, 1.6, "sad", 180)]
def ch_cri(k):
    p = RM("plus2", "cri"); b = K["boom"] - SC["cri"]
    return [(0, C, 1.6, "sad", 180), (max(0.05, b), C, 1.6, "sad", 180), (b + 0.12, C, 1.6, "start", 180), (p, C, 1.6, "start", 180), (p + 0.9, C, 1.0, "run", None), (p + 30, C, 1.0, "run", None)]
def ch_cent(k):
    l = RM("lui2", "cent")
    return [(0, C - 560, 1.9, None, 90), (0.8, C - 210, 1.5, "walk", None), (0.9, C - 210, 1.5, "idle", 90), (l, C - 210, 1.5, "idle", 90), (l + 0.1, C - 210, 1.5, "point", 120), (l + 30, C - 210, 1.5, "point", 120)]
def ch_choix(k):
    c = RM("casse1", "choix"); a = RM("booste1", "choix")
    return [(0, C, 2.6, None, 180), (max(0.4, c - 0.3), C, 1.6, "walk", None), (c, C - 190, 1.5, "walk", None), (c + 0.1, C - 190, 1.5, "sad_stand", 200), (a - 0.4, C - 190, 1.5, "sad_stand", 200), (a, C + 190, 1.5, "run", None), (a + 0.1, C + 190, 1.5, "fist", 180), (a + 30, C + 190, 1.5, "fist", 180)]
def ch_leg(k): return [(0, C, 3.6, None, 180), (2.0, C, 1.5, "walk", None), (2.1, C, 1.5, "raise", 180), (30, C, 1.5, "raise", 180)]
CHAR.clear()
CHAR.update({"hook": fixed(C, 1.55), "intro": fixed(C, 1.5), "village": ch_village, "athenes": ch_athenes, "relais": fixed(C, 1.5), "doute": ch_doute, "cri": ch_cri, "cent": ch_cent,
             "choix": ch_choix, "pekin": fixed(C, 1.35), "berlin": fixed(C, 1.35), "legende": ch_leg, "abonne": ch_abonne})

# ---------------------------------------------------------------- scènes
def s_hook(img, d, tg, k):
    ka = kM(tg, "auj"); kh = kM(tg, "hue0"); hit = 0.0
    if ka <= 0:
        img.paste(KING_D); kl = kM(tg, "lui0")
        if kl <= 0: race(img, tg, 1.55, [(C - 660, 2.3), (C + 660, 2.5)])
        else:
            fans(img, tg, "point"); gx, gy = proj(C, 1.55); PIC(img, gx, gy, HREF / 1.55, 128, "limp", 0, tg)
        boo(img, tg, kl - 0.2)
        topsh(img); d = ImageDraw.Draw(img); series_banner(d, tg); sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
        text(d, (W / 2, 350), "CRITIQUÉ", fit("CRITIQUÉ", int(150 * sc), 900), ORANGE, BOLD, stroke=10, scol=BG)
        text(d, (W / 2, 488), "PAR LES TIENS ?", fit("PAR LES TIENS ?", int(120 * sc), 920), WHITE, BOLD, stroke=10, scol=BG)
        if kh > -0.3: hit = stamp(img, "HUÉ PAR SON STADE", (W / 2, 640), 100, -5, kh + 0.3, RED2)
        return dict(hit=max(hit, max(0, 1 - tg / 0.25)), shake=hit * 0.8)
    img.paste(KING); race(img, tg, 1.35, [(C - 660, 2.6), (C + 660, 2.8), (C - 330, 3.3), (C + 330, 3.1)]); speedlines(img, tg)
    topsh(img, 0.8); d = ImageDraw.Draw(img); TX(d, 290, "AUJOURD'HUI…", 110, WHITE, ka); kl = kM(tg, "rapide")
    if kl > -0.35: hit = stamp(img, "LE PLUS RAPIDE", (W / 2, 450), 124, -4, kl + 0.35, GOLD); d = ImageDraw.Draw(img); TX(d, 605, "DE L'HISTOIRE", 100, WHITE, kM(tg, "histo0"))
    return dict(hit=hit, flash=0.5 * max(0, 1 - ka / 0.25))

def s_intro(img, d, tg, k):
    img.paste(KING); ground(img, tg); RUNH(img, C, 1.5, tg, 1.06, None, 180, 2.3); topsh(img, 0.85); d = ImageDraw.Draw(img); kh = kM(tg, "hist")
    TX(d, 300, "ILS ONT FAILLI ABANDONNER", 74, WHITE, k); TX(d, 420, "ÉPISODE 38", 110, GOLD, kM(tg, "ep")); TX(d, 560, "L'HISTOIRE VRAIE", 90, WHITE, kh)
    TX(d, 670, "DU GARÇON HUÉ CHEZ LUI", 66, AMBER, kh - 0.3); TX(d, 748, "DEVENU UNE LÉGENDE DU SPRINT", 60, AMBER, kh - 0.5)
    return dict(hit=0.0)

def s_village(img, d, tg, k):
    kq = kM(tg, "quinze"); hit = 0.0
    if kq <= 0:
        img.paste(JAM); ke = kM(tg, "epicerie"); MAN(img, C + 560, 2.6, 180, "wave", tg, 0.97); MAN(img, C + 800, 2.7, 180, "idle", tg, 0.97, skirt=True); _H(img, "village", k, tg)
        topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 280, "JAMAÏQUE", 130, GOLD, kM(tg, "jam")); TX(d, 410, "UN PETIT VILLAGE", 84, WHITE, kM(tg, "petit"))
        if ke > 0: hit = stamp(img, "L'ÉPICERIE DE SES PARENTS", (W / 2, 560), 84, -4, ke, NE2)
        return dict(hit=hit * 0.6)
    img.paste(KING); kc = kM(tg, "champion"); kl = kM(tg, "acclame"); fans(img, tg, "raise"); _H(img, "village", k, tg); d = ImageDraw.Draw(img)
    if kc > 0: confetti(d, kc * 0.4, 0.9)
    topsh(img, 0.85); d = ImageDraw.Draw(img); badge(d, W / 2, 270, "15 ANS", kq, GOLD, 108)
    if kl <= 0:
        if kc > 0: hit = stamp(img, "CHAMPION DU MONDE", (W / 2, 450), 108, -4, kc, GOLD); d = ImageDraw.Draw(img); TX(d, 595, "DES JUNIORS", 96, WHITE, kM(tg, "junior"))
    else: hit = stamp(img, "LE STADE L'ACCLAME", (W / 2, 470), 108, 3, kl, NE2)
    return dict(hit=hit, shake=hit * 0.4, flash=0.4 * max(0, 1 - kc / 0.2) if kc > 0 else 0)

def s_athenes(img, d, tg, k):
    k5 = kM(tg, "cinq"); ke = kM(tg, "elimine"); hit = 0.0; img.paste(ATH)
    if k5 <= 0:
        for x, z in ((C - 660, 1.75), (C - 330, 1.7), (C + 330, 1.7), (C + 660, 1.75)): MAN(img, x, z, 135, "start", tg, 0.97)
        _H(img, "athenes", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); badge(d, W / 2, 235, "17 ANS", k, GOLD, 92); TX(d, 390, "LES JEUX, À ATHÈNES", 92, WHITE, kM(tg, "jeux1")); kb = kM(tg, "blessure")
        if kb > -0.4: TX(d, 490, "IL REVIENT DE BLESSURE", 76, ICE, kb + 0.4)
        return dict(hit=0.0)
    race(img, tg, 2.3, [(C - 660, 1.25), (C - 330, 1.45), (C + 330, 1.35), (C + 660, 1.6)])
    if ke > 0.1: dim(img, 0.4, (0, 0, 0))
    topsh(img, 0.85); d = ImageDraw.Draw(img); badge(d, W / 2, 235, "5e", k5, NWH, 100)
    if ke > 0: hit = stamp(img, "ÉLIMINÉ", (W / 2, 490), 160, -5, ke, RED2); d = ImageDraw.Draw(img); TX(d, 650, "DÈS SON PREMIER TOUR", 82, WHITE, kM(tg, "premier"))
    return dict(hit=hit, shake=hit * 0.8)

def s_relais(img, d, tg, k):
    kc = kM(tg, "cuisse"); ks = kM(tg, "arrete"); kh = kM(tg, "hue1"); kx = kM(tg, "crient"); hit = 0.0; img.paste(KING_D)
    if kc <= 0:
        J = race(img, tg, 1.5, [(C - 660, 1.9), (C - 330, 2.6), (C + 660, 2.2), (C + 330, 2.9)]); h_ = J["handR"]; ImageDraw.Draw(img).line((h_[0] - 6, h_[1] + 34, h_[0] + 10, h_[1] - 40), fill=WHITE, width=15)
    else:
        for x, z0 in ((C - 660, 1.6), (C + 660, 1.8)):
            z = z0 - kc * 1.1
            if z > 0.62: RUNH(img, x, z, tg, 0.97, NWH, 180, 2.1, 235)
        if ks > 0: fans(img, tg, "point")
        gx, gy = proj(C, 1.5); PIC(img, gx, gy, HREF / 1.5, 128, "limp", 0, tg); boo(img, tg, kh + 0.2, 11)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    if kh <= -0.2:
        TX(d, 270, "KINGSTON", 110, GOLD, kM(tg, "king2")); TX(d, 385, "EN PLEIN RELAIS…", 80, WHITE, kM(tg, "relais0"))
        if kc > 0: hit = stamp(img, "SA CUISSE LÂCHE", (W / 2, 540), 112, -5, kc, RED2)
    else:
        hit = stamp(img, "LE STADE LE HUE", (W / 2, 320), 124, -4, kh + 0.2, RED2); d = ImageDraw.Draw(img)
        if kx > 0: TX(d, 480, "CERTAINS CRIENT :", 76, WHITE, kx)
        ke = kM(tg, "expres")
        if ke > -0.45: hit = max(hit, stamp(img, "« IL A FAIT EXPRÈS ! »", (W / 2, 610), 96, 3, ke + 0.45, ICE))
    return dict(hit=hit, shake=hit * 0.9, flash=0.4 * max(0, 1 - kc / 0.15) if kc > 0 else 0)

def s_doute(img, d, tg, k):
    img.paste(KING_D); dim(img, 0.3, (0, 0, 0)); B = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(B).polygon([(C - 30, 0), (C + 30, 0), (C + 260, 1260), (C - 260, 1260)], fill=(170, 200, 255, 60)); img.alpha_composite(B.filter(ImageFilter.GaussianBlur(18)))
    _H(img, "doute", k, tg); topsh(img); d = ImageDraw.Draw(img); hit = 0.0; TX(d, 300, "IL SE DEMANDE…", 100, WHITE, kM(tg, "demande")); kc = kM(tg, "doit")
    if kc > 0: hit = stamp(img, "DOIT-IL CONTINUER ?", (W / 2, 480), 106, -4, kc, ICE)
    return dict(hit=hit * 0.6)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); kr = kM(tg, "plus2"); c = (W / 2, 700); r = eout(max(0, kr) / 0.6) * 2400 if kr > 0 else 0
    img.paste(reveal(KD_ARR, KG_ARR, c, r)); rays(img, min(1, max(0, kr) / 0.4))
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.1, 1.5); burst(ImageDraw.Draw(img), c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    if kr > 0: tunnel(img, tg, max(0, 1 - kr / 1.1)); ground(img, tg, 4.0)
    if kr > 0.9: RUNH(img, C, 1.0, tg, 1.0, None, 180, 2.6)
    else: _H(img, "cri", k, tg)
    topsh(img, 0.7); d = ImageDraw.Draw(img); hit = max(0, 1 - kk / 0.3) if kk > 0 else 0; e = eout(kk / 0.15) if kk > 0 else 0
    x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr) / 0.15)); a_, b_ = "ALORS IL VA COURIR", "ENCORE PLUS VITE !"; f1 = fit(a_, 120, 900); f2 = pop(kr, fit(b_, 150, 900), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0)
        if kb_ > 0: text(d, (x1 + o, 350), a_, f1, cc, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
        if kr > 0: text(d, (x2 - o, 500), b_, f2, cc if cc != WHITE else GOLD, BOLD, stroke=9 if cc == WHITE else 0, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_cent(img, d, tg, k):
    km = kM(tg, "mai"); kl = kM(tg, "lui2"); hit = 0.0
    if km <= 0:
        img.paste(KING); MAN(img, C + 330, 1.5, 250, "point" if kl <= 0 else "idle", tg, 1.0, alpha=255); _H(img, "cent", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img)
        TX(d, 245, "SON ENTRAÎNEUR LE VOIT SUR", 66, WHITE, k); k4 = kM(tg, "quatre"); k1 = kM(tg, "cent1")
        if k4 > 0: text(d, (245 if k1 > -0.3 else W / 2, 420), "400 M", int(150 + 40 * (1 - eout(k4 / 0.15))) if k1 <= -0.3 else 84, WHITE if k1 <= -0.3 else GREY, BOLD, stroke=8, scol=BG)
        if k1 > -0.3: d.line((135, 440, 135 + 220 * eout((k1 + 0.3) / 0.2), 400), fill=RED2, width=14); hit = stamp(img, "100 M !", (720, 420), 124, -4, k1 + 0.3, GOLD); d = ImageDraw.Draw(img)
        if kl > 0: TX(d, 590, "LUI, IL RÉCLAME LE 100", 78, GOLD, kl)
        return dict(hit=hit, shake=hit * 0.4)
    img.paste(NYT); kr = kM(tg, "record1"); u = min(1, max(0, km) / 1.6)
    if kr > 0: fireworks(ImageDraw.Draw(img), tg, 0.7)
    race(img, tg, lerp(1.8, 1.3, u), [(C - 660, lerp(1.8, 2.5, u)), (C - 330, lerp(1.75, 2.1, u)), (C + 330, lerp(1.75, 2.3, u)), (C + 660, lerp(1.8, 2.7, u))]); speedlines(img, tg, u)
    topsh(img, 0.85); d = ImageDraw.Draw(img); badge(d, W / 2, 270, "2008", km, GOLD, 100); TX(d, 430, "NEW YORK", 110, WHITE, kM(tg, "york"))
    if kr > 0: hit = stamp(img, "RECORD DU MONDE !", (W / 2, 590), 112, -4, kr, GOLD)
    return dict(hit=hit, shake=hit * 0.8, flash=0.5 * max(0, 1 - kr / 0.2) if kr > 0 else 0)

def duo(img, tg, kc, ka):
    for x, s_, kk, col in ((318, "CASSE", kc, ICE), (762, "BOOSTE", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 200 * p, 88 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(96 * p), 335 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "casse1"); ka = kM(tg, "booste1"); ke = kM(tg, "ecris"); hit = 0.0; img.paste(KING_D if ka <= 0 else KING); _H(img, "choix", k, tg)
    if kc > 0 and ka <= 0: boo(img, tg, kc + 0.2, 6)
    topsh(img, 0.9); duo(img, tg, kc, ka); d = ImageDraw.Draw(img); text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG); kq = kM(tg, "critiques")
    if kq > 0: TX(d, 410, "LES CRITIQUES, ÇA TE…", 84, WHITE, kq)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_pekin(img, d, tg, k):
    kp = kM(tg, "meme"); hit = 0.0; img.paste(PEK if kp > 0 else KING); kg = kM(tg, "gagne"); kl = kM(tg, "lacet"); kr = kM(tg, "bat")
    if kr > 0: fireworks(ImageDraw.Draw(img), tg, 1.0)
    race(img, tg, 1.35, [] if kp <= 0 else [(C - 660, 2.6), (C - 330, 2.3), (C + 330, 2.5), (C + 660, 2.9)]); speedlines(img, tg); topsh(img, 0.85)
    if 0 < kl and kr <= 0: shoe(img, 800, 800, kl, tg)
    d = ImageDraw.Draw(img)
    if kp <= 0: return dict(hit=stamp(img, "LUI, ÇA LE BOOSTE", (W / 2, 400), 116, -4, kM(tg, "booste2") + 0.4, GOLD))
    if kr <= 0:
        TX(d, 260, "LE MÊME ÉTÉ", 76, WHITE, kp); TX(d, 375, "JEUX DE PÉKIN", 108, GOLD, kM(tg, "pekin0"))
        if kg > 0 and kl <= 0: hit = stamp(img, "1er DU 100 MÈTRES", (W / 2, 540), 108, -4, kg, NE2)
        if kl > 0: hit = stamp(img, "LACET DÉFAIT !", (W / 2, 525), 108, 3, kl, NE2)
    else: TX(d, 290, "ET IL BAT ENCORE…", 92, WHITE, kr); hit = stamp(img, "LE RECORD !", (W / 2, 460), 128, -4, kM(tg, "record2") + 0.25, GOLD)
    return dict(hit=hit, shake=hit * 0.6)

def s_berlin(img, d, tg, k):
    k9 = kM(tg, "neuf"); ke = kM(tg, "huit58"); kd = kM(tg, "depuis"); hit = 0.0; img.paste(BER); t0 = M("berlin0", 0) - 0.3; t1 = M("huit58", 1)
    if kd > 0: confetti(ImageDraw.Draw(img), kd * 0.4, 0.9)
    race(img, tg, 1.35, [(C - 660, 2.9), (C - 330, 2.6), (C + 330, 2.8), (C + 660, 3.2)]); speedlines(img, tg); topsh(img, 0.85); d = ImageDraw.Draw(img)
    if kd <= 0: TX(d, 250, "BERLIN · 2009", 96, WHITE, k)
    if tg > t0 and kd <= 0:
        v = 9.58 * min(1, (tg - t0) / (t1 - t0)); done = v >= 9.579; chrono(img, W / 2, 480, v, tg - t0, GOLD if done else NE2, 1.0 + (0.1 * math.exp(-ke * 6) if done else 0)); hit = max(0, 1 - ke / 0.3) if done and ke > 0 else 0
        if done: TX(ImageDraw.Draw(img), 690, "SECONDES", 84, WHITE, ke)
    if kd > 0:
        chrono(img, W / 2, 300, 9.58, 1, GOLD, 0.8); hit = stamp(img, "17 ANS PLUS TARD", (W / 2, 510), 100, -4, kd, NE2); km = kM(tg, "personne0")
        if km > 0: TX(ImageDraw.Draw(img), 660, "PERSONNE N'A FAIT MIEUX", 78, WHITE, km)
    return dict(hit=hit, shake=hit * 0.7, flash=0.5 * max(0, 1 - ke / 0.2) if 0 < ke < 0.2 else 0)

def s_legende(img, d, tg, k):
    kh = kM(tg, "hue2"); k8 = kM(tg, "huit"); hit = 0.0; img.paste(KING); d = ImageDraw.Draw(img); fans(img, tg, "raise")
    if k8 > 0: medals(img, k8)
    _H(img, "legende", k, tg); d = ImageDraw.Draw(img)
    if k8 > 0: confetti(d, k8 * 0.4, 0.8)
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 260, "CELUI QUE SON PUBLIC", 80, WHITE, k)
    if kh > -0.15: strike_text(d, 375, "A HUÉ", 130, kh + 0.15)
    if k8 > 0: hit = stamp(img, "8 MÉDAILLES D'OR", (W / 2, 535), 116, -4, k8, GOLD); TX(ImageDraw.Draw(img), 665, "AUX JEUX", 84, WHITE, kM(tg, "olymp") + 0.1)
    return dict(hit=hit, shake=hit * 0.4, flash=0.4 * max(0, 1 - k8 / 0.2) if k8 > 0 else 0)

def s_question(img, d, tg, k):
    img.paste(KING); dim(img, 0.62); MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0); gx, gy = proj(C + 330, 1.5); PIC(img, gx, gy, HREF / 1.5, 180, "fist", 0, tg)
    return dict(hit=0.0)

def s_abonne(img, d, tg, k):
    img.paste(JAM); dim(img, 0.45); hit = 0.0; _H(img, "abonne", k, tg); topsh(img, 0.6); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8); bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 320 - bh / 2, W / 2 + bw / 2, 320 + bh / 2), int(40 * sc), fill=RED); text(d, (W / 2 - bw / 2 + 90 * sc, 320), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 320), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 535, "DEMAIN · ÉPISODE 39", 74, GOLD, kd); kc = kM(tg, "garcon"); kx = kM(tg, "extra"); kch = kM(tg, "devenu2"); s1, s1b, s2 = "LE GARÇON QU'ON COMPARAIT", "À UN EXTRATERRESTRE…", "DEVENU UN COMIQUE CONNU PARTOUT"
        if kc > 0: text(d, (W / 2, 640), typew(s1, kc, 26), fit(s1, 78, 900), WHITE, BOLD, stroke=6, scol=BG)
        if kx > -0.2: text(d, (W / 2, 732), typew(s1b, kx + 0.2, 30), fit(s1b, 78, 900), WHITE, BOLD, stroke=6, scol=BG)
        if kch > 0: text(d, (W / 2, 832), typew(s2, kch, 34), fit(s2, 66, 900), GOLD, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

SCENES.clear()
SCENES.update({"hook": s_hook, "intro": s_intro, "village": s_village, "athenes": s_athenes, "relais": s_relais, "doute": s_doute, "cri": s_cri, "cent": s_cent, "choix": s_choix,
               "pekin": s_pekin, "berlin": s_berlin, "legende": s_legende, "abonne": s_abonne, "question": s_question, "logo": s_logo})

def _CAMF38(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1)); dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "cri":
        kb = max(0.0, tg - M("plus2", 99)); orb = math.sin(min(1, kb / 1.2) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    T_ = {"hook": (1.1, 1.2, 40, -30, 0.06, -0.06, -0.03), "intro": (1.06, 1.18, 60, -60, -0.1, 0.08, 0.05), "village": (1.04, 1.12, 60, -50, 0.06, -0.06, 0.03),
          "athenes": (1.04, 1.18, 50, -50, -0.1, 0.1, 0.04), "relais": (1.04, 1.2, 50, -40, 0.08, -0.08, 0.04), "doute": (1.24, 1.1, 60, -40, -0.07, 0.05, -0.04),
          "cent": (1.04, 1.16, 40, -40, -0.08, 0.1, 0.04), "pekin": (1.04, 1.16, -40, 40, 0.1, -0.1, 0.05), "berlin": (1.14, 1.04, 0, 0, -0.1, 0.1, 0.05),
          "legende": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.02), "choix": (1.04, 1.12, 0, 0, -0.04, 0.05, 0.02), "abonne": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.0)}
    if typ not in T_: return None
    z0, z1, x0, x1, y0, y1, p = T_[typ]
    return (lerp(z0, z1, u), lerp(x0, x1, u) + hh[0], hh[1], lerp(y0, y1, u), p, 0.0)
def CAMF(typ, k, tg): return _follow(typ, k, _CAMF38(typ, k, tg))


# =============================================================== ép. 39 (19/12/2026) — Rowan Atkinson « Moqué à l'école ? »
# STYLE DÉFINITIF (néon + pictogramme 3D). NOUVEAU : face() = grand visage-émoticône GÉNÉRIQUE en néon qui enchaîne les grimaces (aucune ressemblance, aucun
# costume ni objet du personnage télé), pose « laugh », haha() (rires moqueurs ou joyeux), curtain() (rideau qui se ferme), globe(), décors n_yard, n_oxford,
# n_mirror, n_theatre, n_montreal, n_london. À l'écran : jamais le nom du personnage, de la chaîne, ni d'anneaux olympiques.
_pose38 = _pose
def _pose(act, ph, tg):
    if act == "laugh":
        P = _pose38("idle", 0, tg); b = math.sin(tg * 13); P.update(lean=10 + 9 * b, head=-14, aR=40, eR=95, aL=40, eL=95, sR=-8, sL=-8, bob=0.008 * b); return P
    if act == "silly":   # gestes clownesques génériques
        P = _pose38("idle", 0, tg); b = math.sin(tg * 5); c = math.sin(tg * 5 + 1.6); P.update(aR=60 + 50 * b, eR=60, aL=60 - 50 * b, eL=60, sR=38, sL=38, tR=18 * max(0, b), fR=40 * max(0, b), tL=18 * max(0, -b), fL=40 * max(0, -b), lean=6 * c, head=16 * b, bob=0.012 * abs(c)); return P
    return _pose38(act, ph, tg)

def series_banner(d, tg):
    if tg > 3.75 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 3.4) / 0.35); y = -150 + 275 * e - 300 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 39", 40, GOLD, MONO)

# grimaces : courbe bouche, ouverture, inclinaison sourcils, œil G, œil D, décalage regard, penché
FACES = [(1.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0), (-0.5, 0.0, 0.8, 0.6, 1.5, 0.6, -10), (0.1, 1.0, -0.5, 1.5, 1.5, 0.0, 0), (0.9, 0.5, 0.5, 0.25, 1.3, -0.5, 9), (-0.9, 0.0, -0.8, 1.2, 1.2, -0.7, -6), (1.0, 0.9, 0.2, 0.8, 0.8, 0.0, 6)]
def face(img, cx, cy, r, tg, col=NE, seq=None, rate=1.5, sad=False, alpha=255):
    seq = [(-0.8, 0, -0.9, 0.9, 0.9, 0.0, -4)] if sad else (seq or FACES); u = tg * rate; i = int(u); f = ease(min(1, (u - i) / 0.3)); A = seq[(i - 1) % len(seq)]; B = seq[i % len(seq)]
    cv, op, br, el, er, lk, tl = [lerp(a, b, f) for a, b in zip(A, B)]; a_ = math.radians(tl)
    pad = int(r * 1.5); lay = Image.new("RGBA", (2 * pad, 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); w_ = max(4, int(r * 0.055))
    q = lambda x, y: (pad + (x * math.cos(a_) - y * math.sin(a_)) * r, pad + (x * math.sin(a_) + y * math.cos(a_)) * r)
    d.ellipse((pad - r, pad - r, pad + r, pad + r), fill=(14, 8, 4, 255), outline=col + (255,), width=w_)
    for sx, e_ in ((-0.36, el), (0.36, er)):
        c = q(sx, -0.2); rx, ry = 0.17 * r, max(0.03, 0.2 * e_) * r; d.ellipse((c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry), fill=NWH + (255,))
        if e_ > 0.35: pr_ = 0.085 * r; px = c[0] + lk * 0.08 * r; d.ellipse((px - pr_, c[1] - pr_, px + pr_, c[1] + pr_), fill=(14, 8, 4, 255))
        sg = -1 if sx < 0 else 1; y0 = -0.53 - 0.1 * (e_ - 1); d.line((q(sx - 0.17, y0 - sg * -0.1 * br), q(sx + 0.17, y0 + sg * -0.1 * br)), fill=col + (255,), width=int(w_ * 1.1))
    pts = [q(x, 0.36 + 0.24 * cv * (1 - (x / 0.48) ** 2)) for x in np.linspace(-0.48, 0.48, 17)]
    if op > 0.08:
        low = [q(x, 0.36 + (0.24 * cv + 0.42 * op) * (1 - (x / 0.48) ** 2)) for x in np.linspace(0.48, -0.48, 17)]; top_ = [q(x, 0.36) for x in np.linspace(-0.48, 0.48, 17)]
        d.polygon(top_ + low, fill=RED2 + (255,)); d.line(top_ + low + [top_[0]], fill=NWH + (255,), width=w_, joint="curve")
    else: d.line(pts, fill=NWH + (255,), width=int(w_ * 1.3), joint="curve")
    _glow(img, (cx - r, cy - r, cx + r, cy + r), col, 110, int(r * 0.25) + 4)
    if alpha < 255: lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha / 255)))
    img.alpha_composite(lay, (max(0, int(cx - pad)), max(0, int(cy - pad))))

def haha(img, tg, k, col=ICE, n=9):
    if k <= 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for i in range(n):
        q = (tg * 0.8 + i * 0.37) % 1.0; sd = -1 if i % 2 else 1; y0 = 900 + (i // 2) * 95; x = W / 2 + sd * lerp(270, 350, q); y = y0 - 90 * q; a = math.sin(math.pi * q) * min(1, k / 0.3)
        text(d, (x, y), "HA HA !" if i % 3 else "HAHAHA", int(lerp(42, 72, q)), col + (int(245 * a),), BOLD, stroke=6, scol=(4, 6, 12, int(200 * a)))
    img.alpha_composite(L)

def n_yard(gold=False, dark=False):
    """cour de récréation : école en briques à fronton et horloge, grille, balançoire, marelle au sol, arbres"""
    img, L = _nbase(0.6); d = ImageDraw.Draw(L); x0, x1, yt = 150, 930, HOR - 330
    d.rectangle((x0, yt, x1, HOR - 10), fill=(7, 5, 5, 255), outline=NE + (255,), width=6); d.polygon([(400, yt), (540, yt - 130), (680, yt)], fill=(7, 5, 5, 255), outline=NE2 + (255,)); d.line([(400, yt), (540, yt - 130), (680, yt)], fill=NE2 + (255,), width=6)
    d.ellipse((505, yt - 85, 575, yt - 15), outline=NWH + (255,), width=5); d.line((540, yt - 50, 540, yt - 74), fill=NWH + (255,), width=4); d.line((540, yt - 50, 558, yt - 44), fill=NWH + (255,), width=4)
    for r_ in range(2):
        for i in range(6):
            x = x0 + 35 + i * 122
            if r_ == 1 and i in (2, 3): continue
            y = yt + 40 + r_ * 145; d.rectangle((x, y, x + 92, y + 96), fill=(255, 214, 130, 60), outline=NE2 + (230,), width=4); d.line((x + 46, y, x + 46, y + 96), fill=NE2 + (200,), width=3); d.line((x, y + 48, x + 92, y + 48), fill=NE2 + (200,), width=3)
    d.rectangle((470, HOR - 160, 610, HOR - 10), outline=NWH + (255,), width=5); d.line((540, HOR - 160, 540, HOR - 10), fill=NWH + (255,), width=4)
    for x in range(-10, W + 20, 34): d.line((x, HOR - 70, x, HOR + 8), fill=NE + (150,), width=3)
    d.line((0, HOR - 62, W, HOR - 62), fill=NE + (170,), width=3)
    for tx_, r_ in ((55, 120), (1025, 135)): d.line((tx_, HOR, tx_, HOR - 190), fill=NE + (255,), width=10); d.ellipse((tx_ - r_, HOR - 190 - 1.7 * r_, tx_ + r_, HOR - 190 + 0.3 * r_), fill=(6, 5, 5, 255), outline=NE2 + (230,), width=5)
    a, b = proj(C + 620, 2.0), proj(C + 1250, 2.0); h_ = 330   # balançoire
    for q in (a, b): d.line((q[0] - 45, q[1], q[0], q[1] - h_, q[0] + 45, q[1]), fill=NWH + (240,), width=7)
    d.line((a[0], a[1] - h_, b[0], b[1] - h_), fill=NWH + (240,), width=7); m_ = (a[0] + b[0]) / 2
    for dx in (-34, 34): d.line((m_ + dx, a[1] - h_, m_ + dx + 22, a[1] - 90), fill=NWH + (200,), width=4)
    d.line((m_ - 22, a[1] - 90, m_ + 66, a[1] - 90), fill=NE2 + (255,), width=9)
    for i in range(5):   # marelle
        z0, z1 = 1.0 + i * 0.35, 1.0 + (i + 1) * 0.35
        for xa, xb in (((-1, 0), (0, 1)) if i % 2 else ((-0.5, 0.5),)): P_ = [proj(C - 720 + xa * 210, z0), proj(C - 720 + xb * 210, z0), proj(C - 720 + xb * 210, z1), proj(C - 720 + xa * 210, z1)]; d.line(P_ + [P_[0]], fill=NWH + (220,), width=5)
    img = _nfin(img, L)
    if gold: _glow(img, (0, 0, W, H), NE, 60, 80)
    if dark: dim(img, 0.42, (0, 0, 0))
    return img

def n_oxford():
    """ville universitaire : grande rotonde à dôme, flèches et tours à pinacles, murs de collège, pavés"""
    img, L = _nbase(0.9); d = ImageDraw.Draw(L)
    def spire(x, w_, h_, col):
        d.rectangle((x - w_, HOR - h_, x + w_, HOR), fill=(6, 5, 6, 255), outline=col + (255,), width=5); d.polygon([(x - w_, HOR - h_), (x, HOR - h_ - 3.4 * w_), (x + w_, HOR - h_)], fill=(6, 5, 6, 255), outline=col + (255,))
        for sx in (-1, 1): d.line((x + sx * w_, HOR - h_, x + sx * w_, HOR - h_ - w_), fill=col + (255,), width=5)
        for j in range(int(h_ // 95)): d.arc((x - w_ * 0.45, HOR - h_ + 22 + j * 95, x + w_ * 0.45, HOR - h_ + 70 + j * 95), 180, 360, fill=NE2 + (255,), width=4); d.line((x - w_ * 0.45, HOR - h_ + 46 + j * 95, x - w_ * 0.45, HOR - h_ + 84 + j * 95), fill=NE2 + (255,), width=4); d.line((x + w_ * 0.45, HOR - h_ + 46 + j * 95, x + w_ * 0.45, HOR - h_ + 84 + j * 95), fill=NE2 + (255,), width=4)
    for x, w_, h_, c_ in ((70, 46, 300, NE), (200, 36, 400, NE), (900, 42, 420, NE), (1020, 54, 320, NE)): spire(x, w_, h_, c_)
    cx = 550; d.rectangle((cx - 210, HOR - 260, cx + 210, HOR), fill=(6, 5, 6, 255), outline=NE2 + (255,), width=6)
    for i in range(9): x = cx - 190 + i * 47; d.line((x, HOR - 250, x, HOR - 90), fill=NWH + (230,), width=6)
    d.line((cx - 225, HOR - 260, cx + 225, HOR - 260), fill=NE2 + (255,), width=9); d.line((cx - 225, HOR - 86, cx + 225, HOR - 86), fill=NE2 + (255,), width=6)
    d.rectangle((cx - 150, HOR - 330, cx + 150, HOR - 260), fill=(6, 5, 6, 255), outline=NE + (255,), width=5); d.pieslice((cx - 150, HOR - 470, cx + 150, HOR - 190), 180, 360, fill=(6, 5, 6, 255), outline=NE2 + (255,), width=6)
    for a in (-90, -45, 0, 45, 90): d.line([(cx + a * math.cos(t_), HOR - 330 - 140 * math.sin(t_)) for t_ in np.linspace(0, math.pi / 2, 9)], fill=NE + (210,), width=3)
    d.rectangle((cx - 24, HOR - 520, cx + 24, HOR - 468), outline=NE2 + (255,), width=5); d.line((cx, HOR - 520, cx, HOR - 570), fill=NE2 + (255,), width=5)
    return _nfin(img, L)

def n_mirror():
    """loge : grand miroir ovale à ampoules, tablette, portant"""
    img, L = _nbase(0.7, 0.6); d = ImageDraw.Draw(L)
    for x in range(-20, W + 40, 120): d.line((x, 0, x, HOR), fill=NE + (45,), width=3)
    d.ellipse((C - 320, 330, C + 320, 1010), fill=(10, 10, 16, 255), outline=NE2 + (255,), width=12); d.line((C - 400, 1030, C + 400, 1030), fill=NE2 + (255,), width=10)
    for x in (C - 360, C + 360): d.line((x, 1030, x, 1150), fill=NE + (255,), width=8)
    for s_ in (-1, 1): d.line([(C + s_ * 170, 420), (C + s_ * 250, 530)], fill=NWH + (120,), width=5)
    img = _nfin(img, L)
    for i in range(18): q = 2 * math.pi * i / 18; x, y = C + 366 * math.cos(q), 670 + 386 * math.sin(q); _glow(img, (x - 15, y - 15, x + 15, y + 15), (255, 236, 180), 255, 8); ImageDraw.Draw(img).ellipse((x - 12, y - 12, x + 12, y + 12), fill=(255, 246, 215))
    return img

def n_theatre(gold=False, dark=False):
    """salle de spectacle vue de la salle : cadre de scène, rideaux plissés, plancher, balcons latéraux remplis de spectateurs, rampe"""
    img, L = _nbase(0.8); d = ImageDraw.Draw(L); col = NE2 if gold else NE; rr = np.random.default_rng(39)
    for j in range(9):   # rideau de fond
        x = 250 + j * 72; d.line([(x + 10 * math.sin(y / 70 + j), y) for y in range(300, HOR, 24)], fill=RED2 + (130,), width=5)
    d.line([(190, HOR + 20), (190, 330)] + [(C - 350 * math.cos(t_), 330 - 150 * math.sin(t_)) for t_ in np.linspace(0, math.pi, 25)] + [(890, 330), (890, HOR + 20)], fill=col + (255,), width=12)
    d.line([(160, HOR + 20), (160, 320)] + [(C - 380 * math.cos(t_), 320 - 180 * math.sin(t_)) for t_ in np.linspace(0, math.pi, 25)] + [(920, 320), (920, HOR + 20)], fill=NE + (190,), width=5)
    for sd in (-1, 1):
        for j in range(4): x = C + sd * (340 - j * 30); d.line([(x - sd * 24 * math.sin((y - 300) / 190), y) for y in range(250, HOR + 10, 20)], fill=RED2 + (235,), width=8)
        for t_ in range(3):   # balcons
            y = 420 + t_ * 190; xa, xb = (C + sd * 392, C + sd * 560); d.line((xa, y, xb, y + 40), fill=col + (255,), width=8); d.line((xa, y + 46, xb, y + 100), fill=col + (200,), width=5)
            for i in range(5): x = lerp(xa, xb, (i + 0.5) / 5); yy = lerp(y, y + 40, (i + 0.5) / 5); d.ellipse((x - 12, yy - 44, x + 12, yy - 20), fill=NWH + (230,)); d.rounded_rectangle((x - 15, yy - 18, x + 15, yy), 6, fill=NWH + (230,))
    img = _nfin(img, L)
    for x in range(230, 880, 70): _glow(img, (x - 13, HOR + 2, x + 13, HOR + 20), (255, 236, 180), 235, 7)
    B = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(B).polygon([(C - 40, 60), (C + 40, 60), (C + 330, 1330), (C - 330, 1330)], fill=(255, 232, 175, 62 if gold else 34)); img.alpha_composite(B.filter(ImageFilter.GaussianBlur(20)))
    if gold: _glow(img, (0, 0, W, H), NE, 60, 80)
    if dark: dim(img, 0.5, (0, 0, 0))
    return img

def n_montreal():
    """Montréal l'hiver : colline, maisons en rangée aux escaliers extérieurs tournants, grand pont métallique"""
    img, L = _nbase(0.7); d = ImageDraw.Draw(L)
    d.line([(x, HOR - 210 - 200 * math.exp(-((x - 380) / 300) ** 2)) for x in range(-10, W + 20, 18)], fill=NE + (170,), width=4)
    d.line([(x, HOR - 250 - 170 * abs(math.sin((x - 560) / 180))) for x in range(560, W + 20, 12)], fill=NWH + (190,), width=5); d.line((540, HOR - 245, W, HOR - 245), fill=NWH + (190,), width=5)
    for x in range(580, W, 44): d.line((x, HOR - 245, x, HOR - 250 - 170 * abs(math.sin((x - 560) / 180))), fill=NWH + (110,), width=3)
    for i in range(4):
        x0 = 10 + i * 272; yb = HOR + 30; hh = 250 + 30 * (i % 2); d.rectangle((x0, yb - hh, x0 + 244, yb), fill=(6, 5, 6, 255), outline=NE2 + (255,), width=6)
        d.line([(x0 - 6, yb - hh), (x0 + 60, yb - hh - 44), (x0 + 184, yb - hh - 44), (x0 + 250, yb - hh)], fill=NWH + (255,), width=8)
        for xx, yy in ((26, 30), (150, 30), (150, 150)): d.rectangle((x0 + xx, yb - hh + yy, x0 + xx + 66, yb - hh + yy + 74), fill=(255, 214, 130, 110), outline=NE + (255,), width=4)
        pts = [(x0 + 20 + 110 * t_, yb - 124 * t_) for t_ in np.linspace(0, 1, 9)]
        for p, q in zip(pts, pts[1:]): d.line((p[0], p[1], q[0], p[1], q[0], q[1]), fill=NE2 + (255,), width=5)
        d.line((pts[0][0], pts[0][1] - 48, pts[-1][0], pts[-1][1] - 48), fill=NWH + (230,), width=4)
    return _nfin(img, L)

def n_london():
    """Londres de nuit : tour à horloge, grande roue, pont à deux tours, fleuve, stade lumineux"""
    img, L = _nbase(1.0); d = ImageDraw.Draw(L); r = np.random.default_rng(12)
    x = -10
    while x < W: w_ = r.uniform(40, 90); h_ = r.uniform(70, 190); d.rectangle((x, HOR - h_, x + w_, HOR), outline=NE + (120,), width=3); x += w_ + 6
    cx, cy, R_ = 860, HOR - 250, 205; d.ellipse((cx - R_, cy - R_, cx + R_, cy + R_), outline=NE2 + (255,), width=7); d.ellipse((cx - R_ + 22, cy - R_ + 22, cx + R_ - 22, cy + R_ - 22), outline=NE + (180,), width=3)
    for i in range(20): q = math.pi * i / 10; d.line((cx, cy, cx + R_ * math.cos(q), cy + R_ * math.sin(q)), fill=NE + (130,), width=2); px, py = cx + (R_ + 14) * math.cos(q), cy + (R_ + 14) * math.sin(q); d.ellipse((px - 9, py - 9, px + 9, py + 9), fill=NWH + (255,))
    d.line((cx - 90, HOR, cx, cy, cx + 90, HOR), fill=NE2 + (255,), width=7)
    x = 200; d.rectangle((x - 46, HOR - 520, x + 46, HOR), fill=(6, 5, 6, 255), outline=NE2 + (255,), width=6); d.rectangle((x - 56, HOR - 520, x + 56, HOR - 410), fill=(6, 5, 6, 255), outline=NE2 + (255,), width=6); d.polygon([(x - 56, HOR - 520), (x, HOR - 680), (x + 56, HOR - 520)], fill=(6, 5, 6, 255), outline=NE2 + (255,))
    d.ellipse((x - 42, HOR - 507, x + 42, HOR - 423), fill=(255, 236, 180, 255), outline=NWH + (255,), width=5); d.line((x, HOR - 465, x, HOR - 496), fill=(40, 20, 5, 255), width=5); d.line((x, HOR - 465, x + 20, HOR - 455), fill=(40, 20, 5, 255), width=5)
    for xx in (-22, 0, 22): d.line((x + xx, HOR - 395, x + xx, HOR - 10), fill=NE + (190,), width=3)
    for px in (400, 600): d.rectangle((px - 28, HOR - 300, px + 28, HOR), fill=(6, 5, 6, 255), outline=NE2 + (255,), width=5); d.polygon([(px - 32, HOR - 300), (px, HOR - 370), (px + 32, HOR - 300)], fill=(6, 5, 6, 255), outline=NE2 + (255,))
    d.line((428, HOR - 230, 572, HOR - 230), fill=NWH + (255,), width=6); d.line((280, HOR - 70, 720, HOR - 70), fill=NWH + (255,), width=7)
    for a, b in ((285, 372), (715, 628)): d.line([(lerp(a, b, u), HOR - 70 - 180 * u * u) for u in np.linspace(0, 1, 9)], fill=NE2 + (255,), width=5)
    img = _nfin(img, L); _glow(img, (0, 0, W, H), NE, 42, 80); return img

YARD = n_yard(); YARD_D = n_yard(False, True); YARD_G = n_yard(True); OXF = n_oxford(); MIR = n_mirror(); TH = n_theatre(); TH_D = n_theatre(False, True); TH_G = n_theatre(True); MTL = n_montreal(); LDN = n_london(); MARQ = n_marquee(); TVG = n_tvset(True)
STAD_AMAT = TH_D
KD_ARR = np.asarray(TH_D.convert("RGB")).astype(np.float32); KG_ARR = np.asarray(TH_G.convert("RGB")).astype(np.float32)

def curtain(img, u):
    """rideau de scène qui se ferme (u : 0 ouvert -> 1 fermé)"""
    if u <= 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); hw = 350 * u
    for sd in (-1, 1):
        x0 = C + sd * 350; x1 = x0 - sd * hw; d.polygon([(x0, 190), (x1, 190), (x1, HOR + 45), (x0, HOR + 45)], fill=(58, 8, 14, 255))
        for j in range(9): x = lerp(x0, x1, j / 8); d.line([(x + 5 * math.sin(y / 60 + j), y) for y in range(190, HOR + 45, 24)], fill=RED2 + (235,), width=7)
        d.line((x0, HOR + 45, x1, HOR + 45), fill=GOLD + (255,), width=12)
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(8))); img.alpha_composite(L)

def globe(img, cx, cy, r, k, tg):
    if k <= 0: return
    r = r * eout(k / 0.3); _glow(img, (cx - r, cy - r, cx + r, cy + r), NE, 120, 40); d = ImageDraw.Draw(img); d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(8, 7, 9, 255), outline=NE2, width=8)
    for i in range(6): w_ = r * abs(math.cos(math.pi * i / 6 + tg * 0.5)); d.ellipse((cx - w_, cy - r, cx + w_, cy + r), outline=NE + (170,), width=3)
    for j in (-0.6, -0.3, 0, 0.3, 0.6): h_ = r * math.sqrt(1 - j * j); d.line((cx - h_, cy + j * r, cx + h_, cy + j * r), fill=NE + (170,), width=3)
    rr = np.random.default_rng(5)
    for i in range(int(min(1, k / 1.2) * 110)):
        la = math.asin(rr.uniform(-0.95, 0.95)); lo = rr.uniform(0, 2 * math.pi) + tg * 0.5
        if math.cos(lo) < 0: continue
        x, y = cx + r * math.cos(la) * math.sin(lo), cy + r * math.sin(la); d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=WHITE)

def bolt_(img, x, y, s, k, tg):
    if k <= 0: return
    s = s * eout(k / 0.2) * (1 + 0.06 * math.sin(tg * 20)); pts = [(x + a * s, y + b * s) for a, b in ((10, -100), (-50, 15), (-8, 15), (-22, 100), (50, -25), (8, -25))]; _glow(img, (x - 60 * s, y - 100 * s, x + 60 * s, y + 100 * s), GOLD, 170, 24); ImageDraw.Draw(img).polygon(pts, fill=GOLD)

def kids(img, tg, acts=("point", "laugh"), n=6):
    for i in range(n):
        sd = 1 if i % 2 else -1; j = i // 2; MAN(img, C + sd * (470 + 190 * j), 1.7 + 0.35 * j, 180 + (90 if sd > 0 else -90), acts[(i + j) % len(acts)], tg + i * 0.31, 0.86, skirt=i in (1, 4))
def public(img, tg, act="laugh", n=8):
    """spectateurs debout de chaque côté de la scène"""
    for i in range(n):
        sd = 1 if i % 2 else -1; j = i // 2; MAN(img, C + sd * (640 + 110 * (j % 2)), 1.55 + 0.42 * j, 180 + (75 if sd > 0 else -75), act if (i + int(tg * 2)) % 3 else "raise", tg + i * 0.4, 0.92)

# ---------------------------------------------------------------- trajectoires
def ch_hook(k):
    a = RM("auj", "hook")
    if k < a: return [(0, C + 10, 2.5, None, 180), (1.3, C, 1.7, "walk", None), (1.5, C, 1.7, "sad_stand", 200), (30, C, 1.7, "sad_stand", 200)]
    return [(a, C, 2.6, None, 180), (a + 0.9, C, 1.5, "run", None), (a + 1.0, C, 1.5, "silly", 180), (a + 30, C, 1.5, "silly", 180)]
def ch_enf(k):
    c = RM("cour", "enfance")
    return [(0, C - 760, 2.2, None, 90), (c + 0.5, C, 1.55, "walk", None), (c + 0.8, C, 1.55, "idle", 180), (RM("moque", "enfance"), C, 1.55, "idle", 180), (RM("moque", "enfance") + 0.1, C, 1.55, "sad_stand", 200), (30, C, 1.55, "sad_stand", 200)]
def ch_oxf(k):
    l = RM("met", "oxford"); s_ = RM("labas", "oxford")
    if k < l: return [(0, C - 700, 1.5, None, 90), (s_, C + 60, 1.35, "walk", None), (s_ + 0.2, C + 60, 1.35, "book", 180), (30, C + 60, 1.35, "book", 180)]
    return [(l, C + 620, 1.1, None, 270), (l + 0.8, C + 190, 1.3, "walk", None), (l + 1.0, C + 190, 1.3, "silly", 330), (30, C + 190, 1.3, "silly", 330)]
def ch_ny(k):
    a = RM("arrete", "newyork") - 0.5
    if k < a: return [(0, C - 640, 0.95, None, 60), (a, C + 40, 2.1, "walk", None)]
    return [(a, C, 1.5, "silly", 180), (a + 0.7, C, 1.5, "silly", 180), (a + 0.8, C, 1.5, "sad_stand", 180), (30, C, 1.5, "sad_stand", 180)]
def ch_cri(k):
    p = RM("plus2", "cri"); b = K["boom"] - SC["cri"]
    return [(0, C, 1.6, "sad", 180), (max(0.05, b), C, 1.6, "sad", 180), (b + 0.12, C, 1.6, "fist", 180), (p, C, 1.6, "fist", 180), (p + 0.5, C, 1.05, "run", None), (p + 0.6, C, 1.05, "silly", 180), (p + 30, C, 1.05, "silly", 180)]
def ch_mtl(k):
    c = RM("francais", "montreal") - 0.6
    if k < c: return [(0, C + 720, 1.7, None, 270), (c, C - 60, 1.4, "walk", None)]
    return [(c, C, 1.45, "silly", 180), (30, C, 1.45, "silly", 180)]
def ch_tv(k): return [(0, C - 520, 1.7, None, 90), (1.0, C, 1.45, "run", None), (1.1, C, 1.45, "fist", 180), (RM("janvier", "tv"), C, 1.45, "fist", 180), (RM("janvier", "tv") + 0.1, C, 1.45, "silly", 180), (30, C, 1.45, "silly", 180)]
def ch_ldn(k): return [(0, C - 760, 1.9, None, 90), (1.7, C, 1.45, "run", None), (1.8, C, 1.45, "silly", 180), (30, C, 1.45, "silly", 180)]
def ch_leg(k):
    c = RM("devenu3", "legende") - 0.2
    if k < c: return [(0, C, 3.4, None, 180), (c, C, 1.7, "walk", None)]
    return [(c, C, 1.7, None, 180), (c + 0.5, C, 1.4, "run", None), (c + 0.6, C, 1.4, "raise", 180), (30, C, 1.4, "raise", 180)]
CHAR.clear()
CHAR.update({"hook": ch_hook, "intro": lambda k: [(0, C - 560, 2.6, None, 120), (2.2, C, 1.5, "walk", None), (2.3, C, 1.5, "wave", 180), (30, C, 1.5, "wave", 180)], "enfance": ch_enf, "oxford": ch_oxf, "newyork": ch_ny, "doute": ch_doute, "cri": ch_cri, "montreal": ch_mtl,
             "choix": ch_choix, "tv": ch_tv, "londres": ch_ldn, "legende": ch_leg, "abonne": ch_abonne})

# ---------------------------------------------------------------- scènes
def s_hook(img, d, tg, k):
    ka = kM(tg, "auj"); kx = kM(tg, "extra"); hit = 0.0
    if ka <= 0:
        img.paste(YARD); kids(img, tg); _H(img, "hook", k, tg, hs=0.92); haha(img, tg, tg + 0.35)
        topsh(img); d = ImageDraw.Draw(img); series_banner(d, tg); sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
        text(d, (W / 2, 350), "MOQUÉ", fit("MOQUÉ", int(170 * sc), 900), ORANGE, BOLD, stroke=10, scol=BG)
        text(d, (W / 2, 500), "À L'ÉCOLE ?", fit("À L'ÉCOLE ?", int(140 * sc), 920), WHITE, BOLD, stroke=10, scol=BG)
        if kx > -0.2: hit = stamp(img, "« UN EXTRATERRESTRE »", (W / 2, 655), 92, -5, kx + 0.2, RED2)
        return dict(hit=max(hit, max(0, 1 - tg / 0.25)), shake=hit * 0.8)
    img.paste(TH_G); public(img, tg); _H(img, "hook", k, tg); confetti(ImageDraw.Draw(img), ka * 0.4, 0.8)
    topsh(img, 0.8); d = ImageDraw.Draw(img); TX(d, 270, "AUJOURD'HUI…", 110, WHITE, ka); kl = kM(tg, "rire0")
    if kl > -0.35: hit = stamp(img, "IL FAIT RIRE", (W / 2, 430), 124, -4, kl + 0.35, GOLD); d = ImageDraw.Draw(img); TX(d, 585, "LE MONDE ENTIER", 100, WHITE, kM(tg, "entier") + 0.2)
    return dict(hit=hit, flash=0.5 * max(0, 1 - ka / 0.25))

def s_intro(img, d, tg, k):
    img.paste(TH); _H(img, "intro", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); kh = kM(tg, "hist")
    TX(d, 300, "ILS ONT FAILLI ABANDONNER", 74, WHITE, k); TX(d, 420, "ÉPISODE 39", 110, GOLD, kM(tg, "ep")); TX(d, 560, "L'HISTOIRE VRAIE", 90, WHITE, kh)
    TX(d, 670, "DU GARÇON MOQUÉ À L'ÉCOLE", 66, AMBER, kh - 0.3); TX(d, 748, "DEVENU UNE LÉGENDE DU RIRE", 64, AMBER, kh - 0.5)
    return dict(hit=0.0)

def s_enfance(img, d, tg, k):
    kc = kM(tg, "cour"); km = kM(tg, "moque"); hit = 0.0; img.paste(YARD if km <= 0 else YARD_D); kids(img, tg, ("idle", "wave") if km <= 0 else ("point", "laugh")); _H(img, "enfance", k, tg, hs=0.92); haha(img, tg, km)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    if km <= -0.2: TX(d, 270, "NORD DE L'ANGLETERRE", 90, GOLD, kM(tg, "nord") + 0.2); TX(d, 390, "DANS LA COUR DE RÉCRÉ…", 76, WHITE, kc)
    else:
        TX(d, 280, "ON SE MOQUE DE…", 92, WHITE, km + 0.2); kv = kM(tg, "visage2")
        if kv > -0.15: hit = stamp(img, "SON VISAGE", (W / 2, 450), 140, -5, kv + 0.15, RED2)
    return dict(hit=hit, shake=hit * 0.7)

def s_oxford(img, d, tg, k):
    km = kM(tg, "met"); hit = 0.0
    if km <= 0:
        img.paste(OXF); ke = kM(tg, "elec"); _H(img, "oxford", k, tg, "book"); topsh(img, 0.85); d = ImageDraw.Draw(img); kl = kM(tg, "labas")
        if kl <= 0:
            if ke > 0: bolt_(img, 175, 330, 0.85, ke, tg); bolt_(img, 905, 330, 0.85, ke - 0.1, tg); d = ImageDraw.Draw(img)
            TX(d, 240, "IL ÉTUDIE", 92, WHITE, k); 
            if ke > 0: text(d, (W / 2, 360), "L'ÉLECTRICITÉ", fit("L'ÉLECTRICITÉ", 100, 600), GOLD, BOLD, stroke=8, scol=BG)
            ko = kM(tg, "oxf")
            if ko > -0.2: hit = stamp(img, "OXFORD", (W / 2, 520), 130, -4, ko + 0.2, NE2)
        else:
            TX(d, 260, "UN JOUR, IL DOIT", 80, WHITE, kl); ks = kM(tg, "sketch")
            if ks > -0.5: hit = stamp(img, "PRÉPARER UN SKETCH", (W / 2, 400), 104, -4, ks + 0.5, NE2)
        return dict(hit=hit * 0.6)
    img.paste(MIR); kj = kM(tg, "joue"); kn = kM(tg, "ne"); face(img, C - 20, 620, 205, tg, seq=[FACES[0]] if kj <= -0.2 else None, rate=2.0)
    _H(img, "oxford", k, tg); topsh(img, 0.7); d = ImageDraw.Draw(img)
    if kn <= -0.5:
        TX(d, 225, "DEVANT UN MIROIR…", 92, WHITE, kM(tg, "miroir") + 0.3)
    else: hit = stamp(img, "UN PERSONNAGE EST NÉ", (W / 2, 235), 100, -3, kn + 0.5, GOLD)
    return dict(hit=hit, flash=0.4 * max(0, 1 - (kn + 0.5) / 0.2) if kn > -0.5 else 0)

def s_newyork(img, d, tg, k):
    ka = kM(tg, "arrete") + 0.5; ks = kM(tg, "sept"); kr = kM(tg, "rideau"); hit = 0.0
    if ka <= 0:
        img.paste(MARQ); _H(img, "newyork", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); badge(d, W / 2, 235, "1986", kM(tg, "a86"), GOLD, 96); TX(d, 400, "IL TENTE SA CHANCE", 78, WHITE, kM(tg, "a86") - 0.9); TX(d, 505, "À NEW YORK", 110, GOLD, kM(tg, "york") + 0.25)
        return dict(hit=0.0)
    img.paste(TH if ks <= 0 else TH_D); _H(img, "newyork", k, tg)
    if kr > -0.1: curtain(img, ease(min(1, (kr + 0.1) / 0.75)))
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    if kr <= -0.1:
        TX(d, 270, "SON SPECTACLE S'ARRÊTE", 80, WHITE, ka - 0.4)
        if ks > 0:
            n = min(7, int(ks / 0.11) + 1)
            for i in range(7):
                x = 156 + i * 128; on = i < n; d.rounded_rectangle((x - 54, 350, x + 54, 478), 16, fill=GOLD if on else (14, 12, 14), outline=GOLD if on else GREY, width=5); text(d, (x, 414), str(i + 1), 78, BG if on else GREY, BOLD)
            k7 = ks - 0.75
            if k7 > 0: hit = stamp(img, "7 REPRÉSENTATIONS", (W / 2, 600), 92, -4, k7, RED2)
    else: hit = stamp(img, "LE RIDEAU TOMBE", (W / 2, 330), 118, -4, kM(tg, "tombe") + 0.15, RED2)
    return dict(hit=hit, shake=hit * 0.8)

def s_doute(img, d, tg, k):
    img.paste(TH_D); curtain(img, 1); dim(img, 0.35, (0, 0, 0)); B = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(B).polygon([(C - 30, 0), (C + 30, 0), (C + 260, 1260), (C - 260, 1260)], fill=(170, 200, 255, 66)); img.alpha_composite(B.filter(ImageFilter.GaussianBlur(18)))
    _H(img, "doute", k, tg); topsh(img); d = ImageDraw.Draw(img); hit = 0.0; TX(d, 300, "BEAUCOUP AURAIENT…", 92, WHITE, k); kc = kM(tg, "reve")
    if kc > -0.5: hit = stamp(img, "RANGÉ LEUR RÊVE", (W / 2, 470), 112, -4, kc + 0.5, ICE)
    return dict(hit=hit * 0.6)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); kr = kM(tg, "plus2"); c = (W / 2, 700); r = eout(max(0, kr) / 0.6) * 2400 if kr > 0 else 0
    img.paste(reveal(KD_ARR, KG_ARR, c, r)); rays(img, min(1, max(0, kr) / 0.4))
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.1, 1.5); burst(ImageDraw.Draw(img), c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    if kr > 0: tunnel(img, tg, max(0, 1 - kr / 1.1)); public(img, tg)
    _H(img, "cri", k, tg); topsh(img, 0.7); d = ImageDraw.Draw(img); hit = max(0, 1 - kk / 0.3) if kk > 0 else 0; e = eout(kk / 0.15) if kk > 0 else 0
    x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr) / 0.15)); a_, a2_, b_ = "ALORS IL VA FAIRE", "RIRE LE MONDE…", "SANS UN MOT !"; f1 = fit(a_, 116, 900); f2 = pop(kr, fit(b_, 150, 900), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0); st = 9 if cc == WHITE else 0
        if kb_ > 0: text(d, (x1 + o, 290), a_, f1, cc, BOLD, stroke=st, scol=BG); text(d, (x1 + o, 405), a2_, f1, cc, BOLD, stroke=st, scol=BG)
        if kr > 0: text(d, (x2 - o, 605), b_, f2, cc if cc != WHITE else GOLD, BOLD, stroke=st, scol=BG)
        if kr > 0: text(d, (x2 - o, 505), "PRESQUE", 84, cc if cc != WHITE else GOLD, BOLD, stroke=st, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_montreal(img, d, tg, k):
    kf = kM(tg, "francais") + 0.6; kp = kM(tg, "pari"); kv = kM(tg, "visage4"); hit = 0.0
    if kf <= 0:
        img.paste(MTL); snow(ImageDraw.Draw(img), tg, 0.8); _H(img, "montreal", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 270, "MONTRÉAL", 130, GOLD, k); TX(d, 400, "IL DEMANDE À JOUER DEVANT", 68, WHITE, kM(tg, "demande")); return dict(hit=0.0)
    img.paste(TH_G)
    if kp > 0: face(img, C, 675, 178, tg, rate=2.2)
    else: public(img, tg, "idle")
    _H(img, "montreal", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img)
    if kp <= 0: hit = stamp(img, "UN PUBLIC FRANCOPHONE", (W / 2, 300), 96, -4, kf, NE2)
    else:
        TX(d, 250, "SON PARI : TOUT PASSE PAR…", 68, WHITE, kp)
        if kv > -0.2: hit = stamp(img, "SON VISAGE", (W / 2, 395), 130, -4, kv + 0.2, GOLD)
    return dict(hit=hit * 0.8)

def duo(img, tg, kc, ka):
    for x, s_, kk, col in ((300, "FAIBLESSE", kc, ICE), (780, "FORCE", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 218 * p, 88 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(96 * p), 380 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "casse1"); ka = kM(tg, "booste1"); ke = kM(tg, "ecris"); hit = 0.0; img.paste(YARD_D if ka <= 0 else YARD_G); _H(img, "choix", k, tg)
    topsh(img, 0.9); duo(img, tg, kc, ka); d = ImageDraw.Draw(img); text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG); kq = kM(tg, "diff")
    if kq > 0: TX(d, 410, "TA DIFFÉRENCE, C'EST UNE…", 78, WHITE, kq)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_tv(img, d, tg, k):
    kj = kM(tg, "janvier"); k8 = kM(tg, "dix8"); kv = kM(tg, "voyage"); kp = kM(tg, "pays"); hit = 0.0
    if kj <= 0:
        img.paste(TH_G); public(img, tg); _H(img, "tv", k, tg); topsh(img, 0.85); return dict(hit=stamp(img, "LUI, IL EN FAIT UNE FORCE", (W / 2, 380), 92, -4, kM(tg, "force2") + 0.4, GOLD))
    img.paste(TVG)
    if kv <= 0:
        x0, y0, x1, y1 = C - 300, 480, C + 300, 900; _glow(img, (x0, y0, x1, y1), TVBLUE, 120, 30); d = ImageDraw.Draw(img)
        d.rounded_rectangle((x0, y0, x1, y1), 34, fill=(10, 16, 26), outline=NE2, width=14)
        for s_ in (-1, 1): d.line((C, y0, C + s_ * 120, y0 - 95), fill=NE2, width=8)
        face(img, C, 690, 165, tg, rate=1.8); d = ImageDraw.Draw(img)
        for y in range(y0 + 20, y1 - 10, 16): d.line((x0 + 18, y, x1 - 18, y), fill=(120, 200, 255, 26), width=3)
    else: globe(img, C, 745, 235, kv, tg)
    _H(img, "tv", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img)
    if k8 <= -0.2: badge(d, 190, 285, "1990", kj, GOLD, 88) if False else TX(d, 215, "1er JANVIER 1990", 92, GOLD, kj); TX(d, 325, "SON PERSONNAGE À LA TÉLÉ", 66, WHITE, kM(tg, "arrive"))
    elif kv <= 0: hit = stamp(img, "18 MILLIONS", (W / 2, 225), 120, -3, k8 + 0.2, GOLD); TX(ImageDraw.Draw(img), 350, "DEVANT UN SEUL ÉPISODE", 72, WHITE, kM(tg, "tele"))
    else:
        TX(d, 235, "LA SÉRIE VOYAGE DANS", 78, WHITE, kv)
        if kp > -0.2: hit = stamp(img, "PRÈS DE 200 PAYS", (W / 2, 375), 112, -4, kp + 0.2, GOLD)
    return dict(hit=hit, shake=hit * 0.5, flash=0.3 * max(0, 1 - kj / 0.2))

def s_londres(img, d, tg, k):
    img.paste(LDN); ko = kM(tg, "ouv"); hit = 0.0; fireworks(ImageDraw.Draw(img), tg, 1.0 if ko > -0.5 else 0.5); public(img, tg, "laugh", 6); _H(img, "londres", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img)
    badge(d, W / 2, 225, "2012", kM(tg, "a2012"), GOLD, 92); TX(d, 360, "OUVERTURE DES JEUX", 80, WHITE, ko); kl = kM(tg, "londres")
    if kl > -0.2: hit = stamp(img, "LONDRES", (W / 2, 465), 104, -4, kl + 0.2, NE2)
    return dict(hit=hit * 0.7)

def s_legende(img, d, tg, k):
    kd = kM(tg, "devenu3") + 0.2; km = kM(tg, "moquait"); kc = kM(tg, "connus"); hit = 0.0
    if kd <= 0:
        img.paste(YARD); kids(img, tg); _H(img, "legende", k, tg); haha(img, tg, k + 0.3); topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 270, "CE VISAGE", 110, GOLD, k); TX(d, 400, "DONT ON SE MOQUAIT…", 82, WHITE, km + 0.5); return dict(hit=0.0)
    img.paste(TH_G); rays(img, min(1, kd / 0.4) * 0.7); face(img, C, 665, 185 * (0.4 + 0.6 * eout(kd / 0.3)), tg, col=GOLD, seq=[FACES[0], FACES[5]], rate=1.6); public(img, tg); _H(img, "legende", k, tg); d = ImageDraw.Draw(img); confetti(d, kd * 0.4, 1.0)
    topsh(img, 0.85); d = ImageDraw.Draw(img); strike_text(d, 225, "MOQUÉ", 104, kd)
    if kc > -0.5: hit = stamp(img, "CONNU DANS LE MONDE ENTIER", (W / 2, 385), 92, -4, kc + 0.5, GOLD)
    return dict(hit=hit, shake=hit * 0.5, flash=0.5 * max(0, 1 - kd / 0.2))

def s_question(img, d, tg, k):
    img.paste(YARD_G); dim(img, 0.62); MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0); gx, gy = proj(C + 330, 1.5); PIC(img, gx, gy, HREF / 1.5, 180, "fist", 0, tg)
    return dict(hit=0.0)

def s_abonne(img, d, tg, k):
    img.paste(TH); dim(img, 0.45); hit = 0.0; _H(img, "abonne", k, tg); topsh(img, 0.6); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8); bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 320 - bh / 2, W / 2 + bw / 2, 320 + bh / 2), int(40 * sc), fill=RED); text(d, (W / 2 - bw / 2 + 90 * sc, 320), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 320), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 500, "DEMAIN · ÉPISODE 40", 74, GOLD, kd); kc = kM(tg, "fille"); kx = kM(tg, "jamais"); kch = kM(tg, "devenu2"); s1, s1b, s2 = "LA FILLE QUI NE SERAIT", "« JAMAIS CÉLÈBRE »…", "DEVENUE UNE STAR MONDIALE"
        if kc > 0: text(d, (W / 2, 598), typew(s1, kc, 26), fit(s1, 78, 900), WHITE, BOLD, stroke=6, scol=BG)
        if kx > -0.2: text(d, (W / 2, 690), typew(s1b, kx + 0.2, 30), fit(s1b, 86, 900), WHITE, BOLD, stroke=6, scol=BG)
        if kch > 0: text(d, (W / 2, 784), typew(s2, kch, 34), fit(s2, 66, 900), GOLD, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

SCENES.clear()
SCENES.update({"hook": s_hook, "intro": s_intro, "enfance": s_enfance, "oxford": s_oxford, "newyork": s_newyork, "doute": s_doute, "cri": s_cri, "montreal": s_montreal, "choix": s_choix,
               "tv": s_tv, "londres": s_londres, "legende": s_legende, "abonne": s_abonne, "question": s_question, "logo": s_logo})

def _CAMF39(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1)); dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "cri":
        kb = max(0.0, tg - M("plus2", 99)); orb = math.sin(min(1, kb / 1.2) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    T_ = {"hook": (1.16, 1.06, 40, -30, 0.06, -0.06, -0.03), "intro": (1.06, 1.18, 60, -60, -0.1, 0.08, 0.05), "enfance": (1.04, 1.18, 60, -50, 0.08, -0.07, 0.03),
          "oxford": (1.04, 1.1, 50, -50, -0.05, 0.05, 0.02), "newyork": (1.04, 1.12, 50, -40, 0.07, -0.05, 0.04), "doute": (1.24, 1.1, 60, -40, -0.07, 0.05, -0.04),
          "montreal": (1.04, 1.12, 40, -40, -0.07, 0.07, 0.03), "tv": (1.1, 1.04, -30, 30, 0.06, -0.06, 0.03), "londres": (1.14, 1.04, 0, 0, -0.08, 0.08, 0.05),
          "legende": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.02), "choix": (1.04, 1.12, 0, 0, -0.04, 0.05, 0.02), "abonne": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.0)}
    if typ not in T_: return None
    z0, z1, x0, x1, y0, y1, p = T_[typ]
    return (lerp(z0, z1, u), lerp(x0, x1, u) + hh[0], hh[1], lerp(y0, y1, u), p, 0.0)
def CAMF(typ, k, tg): return _follow(typ, k, _CAMF39(typ, k, tg))


# =============================================================== ép. 40 (20/12/2026) — Lady Gaga « Tu n'y arriveras jamais ? »
# STYLE DÉFINITIF (néon + pictogramme 3D), HÉROÏNE (chignon + jupe, aucune tenue ni accessoire reconnaissable). NOUVEAU : pose « keys » (joue du piano assise),
# piano(), keyboard() (clavier géant dont les touches s'allument), notes(), page() (écran géant du groupe en ligne, visages rieurs), disc() (disque qui se brise),
# radio() (poste dont l'onde reste plate), steps() (escalier du classement), n_rio + sea() (plage de Rio et foule immense de lumières), mic_().
# À l'écran : aucun nom de personne, de réseau social, de label, de prix ni de chanson.
_pose39 = _pose
def _pose(act, ph, tg):
    if act == "keys":
        P = _pose39("sad", 0, tg); s = math.sin(tg * 9); P.update(lean=9 + 2 * math.sin(tg * 2.2), head=10 + 8 * math.sin(tg * 2.2), aR=52 + 9 * s, eR=42 - 8 * s, aL=52 - 9 * s, eL=42 + 8 * s, sR=5, sL=5); return P
    return _pose39(act, ph, tg)

def mic_(d, x, y, s):
    d.line((x, y, x + 5 * s, y + 46 * s), fill=(200, 200, 210, 255), width=max(3, int(11 * s))); d.ellipse((x - 15 * s, y - 26 * s, x + 15 * s, y + 6 * s), fill=(250, 250, 255, 255))

def _H(img, typ, k, tg, item=None, hs=1.0, act_=None):
    xw, z, th, act, ph = track(k, CHAR[typ](k)); gx, gy = proj(xw, z); hpx = HREF * hs / z
    J = PIC(img, gx, gy, hpx, th, act, ph, tg, skirt=True); s = hpx / 560
    if item == "mic" and act == "sing": mic_(ImageDraw.Draw(img), J["handR"][0], J["handR"][1], 1.4 * s)
    return J

def series_banner(d, tg):
    if tg > 3.75 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 3.4) / 0.35); y = -150 + 275 * e - 300 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 40", 40, GOLD, MONO)

# ---------------------------------------------------------------- objets
def note_(d, x, y, s, col, a=255, two=False):
    w_ = max(3, int(7 * s)); c = col + (a,)
    d.ellipse((x - 20 * s, y - 14 * s, x + 16 * s, y + 14 * s), fill=c); d.line((x + 13 * s, y, x + 13 * s, y - 84 * s), fill=c, width=w_)
    if two: d.ellipse((x + 42 * s, y - 26 * s, x + 78 * s, y + 2 * s), fill=c); d.line((x + 75 * s, y - 12 * s, x + 75 * s, y - 96 * s), fill=c, width=w_); d.line((x + 13 * s, y - 84 * s, x + 75 * s, y - 96 * s), fill=c, width=w_ * 2)
    else: d.line((x + 13 * s, y - 84 * s, x + 42 * s, y - 52 * s), fill=c, width=w_)
def notes(img, tg, k, cx=W / 2, y0=1000, n=10, spread=430, rise=620):
    if k <= 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for i in range(n):
        q = (tg * 0.36 + i * 0.137) % 1.0; sd = -1 if i % 2 else 1; x = cx + sd * (70 + spread * q * (0.5 + 0.5 * ((i * 7) % 5) / 4)) + 24 * math.sin(tg * 3 + i); y = y0 - rise * q
        note_(d, x, y, 0.75 + 0.5 * ((i * 3) % 4) / 4, (NE2, NWH, GOLD)[i % 3], int(250 * math.sin(math.pi * q) * min(1, k / 0.4)), i % 3 == 0)
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(9))); img.alpha_composite(L)

def keyboard(img, y, h, tg, k, n=14, dead=False):
    """clavier géant : les touches s'allument"""
    if k <= 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); w_ = (W - 80) / n; e = eout(k / 0.4); y = y + (1 - e) * 200
    on = {int(tg * 6 * 1.7) * 5 % n, (int(tg * 6) * 3 + 4) % n, (int(tg * 3) * 2 + 9) % n} if not dead else set()
    for i in range(n):
        x = 40 + i * w_; o = i in on; d.rounded_rectangle((x + 3, y, x + w_ - 3, y + h + (8 if o else 0)), 9, fill=(GOLD if o else ((214, 208, 200) if not dead else (40, 40, 48))) + (255,), outline=NE + (255,), width=3)
    for i in range(n - 1):
        if i % 7 in (2, 6): continue
        x = 40 + (i + 1) * w_; d.rounded_rectangle((x - w_ * 0.28, y, x + w_ * 0.28, y + h * 0.6), 6, fill=(10, 8, 10, 255), outline=NE + (255,), width=3)
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(16))); img.alpha_composite(L)

def piano(d, x, gy, s, col=NE2, lid=1.0, flip=1):
    """piano droit de profil 3/4, posé au sol : x = côté du clavier"""
    X = lambda a: x + flip * a * s; Y = lambda b: gy - b * s; R = lambda a, b, c_, e, **kw: d.rectangle((min(X(a), X(c_)), Y(e), max(X(a), X(c_)), Y(b)), **kw)
    R(60, 0, 330, 430, fill=(8, 6, 6, 255), outline=col + (255,), width=7); R(50, 430, 340, 452, fill=(8, 6, 6, 255), outline=col + (255,), width=6)
    R(-20, 205, 60, 240, fill=(8, 6, 6, 255), outline=col + (255,), width=6); R(-20, 0, 0, 205, outline=col + (255,), width=5)
    if lid > 0.5: R(-20, 240, 58, 254, fill=(235, 230, 222, 255))
    else: R(-24, 240, 60, 262, fill=(60, 60, 72, 255), outline=ICE + (255,), width=4)
    R(90, 250, 300, 400, outline=col + (150,), width=3); R(90, 40, 300, 190, outline=col + (150,), width=3)
    d.polygon([(X(62), Y(300)), (X(30), Y(390)), (X(62), Y(390))], fill=NWH + (230,))

def page(img, cx, cy, w, h, k, tg, msg=0.0, grow=0.0, laugh=True):
    """écran géant d'un groupe en ligne générique : avatars rieurs, messages, compteur de rires"""
    if k <= 0: return
    e = 0.7 + 0.3 * eout(k / 0.25); w, h = w * e, h * e; x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    _glow(img, (x0, y0, x1, y1), TVBLUE, 120, 40); d = ImageDraw.Draw(img); d.rounded_rectangle((x0, y0, x1, y1), 34, fill=(9, 14, 24, 255), outline=TVBLUE, width=9)
    d.rounded_rectangle((x0 + 22, y0 + 22, x1 - 22, y0 + 100), 18, fill=(24, 44, 72)); d.ellipse((x0 + 40, y0 + 34, x0 + 94, y0 + 88), fill=GREY); text(d, (x0 + 116 + 130, y0 + 61), "GROUPE EN LIGNE", fit("GROUPE EN LIGNE", 44, w - 260), WHITE, BOLD)
    for i in range(3): d.ellipse((x1 - 120 + i * 26, y0 + 54, x1 - 106 + i * 26, y0 + 68), fill=NWH)
    rh = (h - 140) / 3
    for i in range(3):
        a = k - 0.12 - 0.16 * i
        if a <= 0: continue
        yy = y0 + 122 + i * rh; sx = (1 - eout(a / 0.2)) * 120; r = rh * 0.33
        if laugh: face(img, x0 + 74 + sx, yy + rh * 0.42, r, tg + i * 0.4, col=RED2, seq=[FACES[0], FACES[5], FACES[2]], rate=2.6)
        d = ImageDraw.Draw(img); bw = w * (0.66, 0.5, 0.6)[i]; d.rounded_rectangle((x0 + 140 + sx, yy + 6, x0 + 140 + bw + sx, yy + rh * 0.8), 20, fill=(34, 40, 56), outline=(90, 110, 150), width=3)
        for j in range(2): d.rounded_rectangle((x0 + 164 + sx, yy + 24 + j * rh * 0.3, x0 + 164 + sx + bw * (0.8, 0.5)[j], yy + 36 + j * rh * 0.3), 6, fill=(120, 136, 168))

def disc(img, cx, cy, r, tg, u):
    """disque : tourne (u = 0) puis se brise en deux (u -> 1)"""
    _glow(img, (cx - r, cy - r, cx + r, cy + r), GOLD if u <= 0 else NE, 110 if u <= 0 else 30, 30); S = int(r * 2.3); L = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(L); c = S / 2
    d.ellipse((c - r, c - r, c + r, c + r), fill=(12, 10, 12, 255), outline=GOLD + (255,), width=8)
    for q in (0.84, 0.7, 0.56): d.ellipse((c - r * q, c - r * q, c + r * q, c + r * q), outline=NE + (150,), width=3)
    d.ellipse((c - r * 0.27, c - r * 0.27, c + r * 0.27, c + r * 0.27), fill=(190, 96, 16) + (255,)); d.ellipse((c - 9, c - 9, c + 9, c + 9), fill=(10, 8, 10, 255))
    if u <= 0: L = L.rotate(-tg * 120 % 360, resample=Image.BICUBIC); img.alpha_composite(L, (int(cx - c), int(cy - c))); return
    zz = [(c + (5 if i % 2 else -5) * r / 100, S * i / 8) for i in range(9)]
    for sd in (-1, 1):
        m_ = Image.new("L", (S, S), 0); ImageDraw.Draw(m_).polygon([(0 if sd < 0 else S, 0)] + zz + [(0 if sd < 0 else S, S)], fill=255); P_ = L.copy(); P_.putalpha(Image.fromarray(np.minimum(np.asarray(L.getchannel("A")), np.asarray(m_))))
        P_ = P_.rotate((30 if sd < 0 else 8) * u, resample=Image.BICUBIC); img.alpha_composite(P_, (int(cx - c + sd * 85 * u), int(cy - c + (130 if sd < 0 else -10) * u * u)))

def radio(img, cx, cy, s, tg, k):
    """poste de radio générique ; l'onde reste plate"""
    if k <= 0: return
    s *= eout(k / 0.25); x0, y0, x1, y1 = cx - 300 * s, cy - 150 * s, cx + 300 * s, cy + 150 * s; _glow(img, (x0, y0, x1, y1), ICE, 60, 30); d = ImageDraw.Draw(img)
    d.line((cx + 180 * s, y0, cx + 290 * s, y0 - 150 * s), fill=NWH, width=7); d.rounded_rectangle((x0, y0, x1, y1), int(34 * s), fill=(10, 10, 14), outline=ICE, width=9)
    d.ellipse((cx - 265 * s, cy - 105 * s, cx - 55 * s, cy + 105 * s), outline=ICE, width=7)
    for q in (0.7, 0.4): d.ellipse((cx - 160 * s - 105 * s * q, cy - 105 * s * q, cx - 160 * s + 105 * s * q, cy + 105 * s * q), outline=GREY, width=4)
    d.rounded_rectangle((cx - 10 * s, cy - 96 * s, cx + 262 * s, cy + 10 * s), 12, fill=(5, 12, 16), outline=GREY, width=4); fl = max(0, 1 - k / 0.7)
    d.line([(cx + (4 + 252 * u) * s, cy - 43 * s + 34 * s * fl * math.sin(u * 34 + tg * 20)) for u in np.linspace(0, 1, 60)], fill=RED2, width=6)
    for i in range(3): d.ellipse((cx + (30 + i * 90) * s - 20 * s, cy + 62 * s - 20 * s, cx + (30 + i * 90) * s + 20 * s, cy + 62 * s + 20 * s), outline=ICE, width=5)

def waves_(img, x, y, tg, k, col=GOLD, n=5, r1=900):
    if k <= 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for i in range(n):
        q = (tg * 0.9 + i / n) % 1.0; r = 60 + r1 * q; a = int(220 * (1 - q) * min(1, k / 0.3))
        for a0 in (-38, 142): d.arc((x - r, y - r, x + r, y + r), a0, a0 + 76, fill=col + (a,), width=int(14 - 8 * q))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(8))); img.alpha_composite(L)

# ---------------------------------------------------------------- décors
def n_newyork(dark=False):
    """New York : deux rives de gratte-ciel à gradins et réservoirs d'eau sur les toits, avenue au centre, pont suspendu au fond"""
    img, L = _nbase(1.0); d = ImageDraw.Draw(L); r = np.random.default_rng(404)
    d.line([(x, HOR - 60) for x in (300, 780)], fill=NWH + (200,), width=5)
    for px in (410, 670): d.rectangle((px - 16, HOR - 230, px + 16, HOR), outline=NWH + (230,), width=5); d.line((px - 16, HOR - 130, px + 16, HOR - 130), fill=NWH + (200,), width=4)
    d.line([(x, HOR - 225 + 130 * (1 - ((x - 540) / 130) ** 2)) for x in range(410, 671, 10)], fill=NWH + (200,), width=4)
    for x in range(420, 670, 20): d.line((x, HOR - 225 + 130 * (1 - ((x - 540) / 130) ** 2), x, HOR - 60), fill=NWH + (90,), width=2)
    for sd in (-1, 1):
        for i, (off, w_, h_) in enumerate(((500, 150, 640), (390, 120, 520), (300, 100, 720), (215, 80, 430))):
            x = C + sd * off; x0, x1 = x - w_ / 2, x + w_ / 2; h_ += 50 * (sd > 0) * (i % 2); c_ = NE2 if i % 2 else NE; d.rectangle((x0, HOR - h_, x1, HOR + 14 * (3 - i)), fill=(6, 5, 6, 255), outline=c_ + (255,), width=5)
            for yy in np.arange(HOR - h_ + 26, HOR - 20, 46):
                for xx in np.arange(x0 + 16, x1 - 18, 28):
                    if r.random() < 0.62: d.rectangle((xx, yy, xx + 14, yy + 24), fill=(255, 214, 130, int(r.uniform(90, 230))))
            if i == 2: d.rectangle((x - 30, HOR - h_ - 60, x + 30, HOR - h_), fill=(6, 5, 6, 255), outline=c_ + (255,), width=5); d.line((x, HOR - h_ - 60, x, HOR - h_ - 150), fill=c_ + (255,), width=5)
            if i == 1: d.rectangle((x - 26, HOR - h_ - 70, x + 26, HOR - h_ - 22), fill=(6, 5, 6, 255), outline=NWH + (255,), width=4); d.polygon([(x - 30, HOR - h_ - 70), (x, HOR - h_ - 98), (x + 30, HOR - h_ - 70)], outline=NWH + (255,)); d.line((x - 20, HOR - h_ - 22, x - 20, HOR - h_), fill=NWH + (255,), width=4); d.line((x + 20, HOR - h_ - 22, x + 20, HOR - h_), fill=NWH + (255,), width=4)
    for z in (1.1, 1.6, 2.3, 3.4, 5): a, b = proj(C - 26, z), proj(C + 26, z * 1.18); d.polygon([proj(C - 24, z), proj(C + 24, z), proj(C + 24, z * 1.18), proj(C - 24, z * 1.18)], fill=NWH + (200,))
    img = _nfin(img, L)
    if dark: dim(img, 0.45, (0, 0, 0))
    return img

def n_room(dark=False):
    """salon la nuit : grande fenêtre sur la ville, lampe, cadres"""
    img, L = _nbase(0.7); d = ImageDraw.Draw(L); r = np.random.default_rng(7); col = ICE if dark else NE2
    d.rectangle((330, 250, 750, 730), fill=(5, 6, 14, 255), outline=col + (255,), width=8); x = 340
    while x < 735: w_ = min(r.uniform(34, 70), 742 - x); h_ = r.uniform(90, 330); d.rectangle((x, 726 - h_, x + w_, 726), outline=NE + (150,), width=3); [d.rectangle((x + 10, y, x + 20, y + 12), fill=(255, 214, 130, 170)) for y in np.arange(726 - h_ + 16, 710, 34)]; x += w_ + 5
    d.line((540, 250, 540, 730), fill=col + (255,), width=6); d.line((330, 490, 750, 490), fill=col + (255,), width=6)
    for x0, y0, w_, h_ in ((90, 360, 150, 110), (110, 540, 120, 150), (840, 380, 150, 190)): d.rectangle((x0, y0, x0 + w_, y0 + h_), outline=NE + (170,), width=5)
    d.line((0, HOR - 26, W, HOR - 26), fill=NE + (160,), width=4); img = _nfin(img, L)
    if dark: dim(img, 0.5, (0, 0, 0))
    return img

def n_campus(dark=False):
    """université en ville : bâtiment à colonnes et fronton, grand escalier, bannières unies, arbres"""
    img, L = _nbase(0.8); d = ImageDraw.Draw(L)
    d.rectangle((120, HOR - 330, 960, HOR - 40), fill=(6, 5, 6, 255), outline=NE + (255,), width=6); d.polygon([(90, HOR - 330), (540, HOR - 510), (990, HOR - 330)], fill=(6, 5, 6, 255), outline=NE2 + (255,)); d.line([(90, HOR - 330), (540, HOR - 510), (990, HOR - 330), (90, HOR - 330)], fill=NE2 + (255,), width=8); d.ellipse((500, HOR - 440, 580, HOR - 360), outline=NWH + (255,), width=5)
    for i in range(8): x = 170 + i * 106; d.rectangle((x - 17, HOR - 318, x + 17, HOR - 44), fill=(8, 6, 6, 255), outline=NWH + (235,), width=4); d.rectangle((x - 26, HOR - 326, x + 26, HOR - 310), fill=NWH + (235,))
    for j in range(4): d.rectangle((100 - j * 26, HOR - 40 + j * 18, 980 + j * 26, HOR - 22 + j * 18), fill=(8, 6, 6, 255), outline=NE2 + (255,), width=4)
    for tx_, r_ in ((30, 110), (1050, 120)): d.line((tx_, HOR + 30, tx_, HOR - 170), fill=NE + (255,), width=10); d.ellipse((tx_ - r_, HOR - 170 - 1.7 * r_, tx_ + r_, HOR - 170 + 0.3 * r_), fill=(6, 5, 5, 255), outline=NE2 + (230,), width=5)
    img = _nfin(img, L)
    if dark: dim(img, 0.5, (0, 0, 0))
    return img

def n_rio():
    """baie de Rio la nuit : pain de sucre et mornes, océan, plage en arc, immeubles du front de mer"""
    img, L = _nbase(0.35); d = ImageDraw.Draw(L)
    f1 = lambda x: 60 + 330 * math.exp(-((x - 250) / 95) ** 4 * 1.0) + 120 * math.exp(-((x - 420) / 110) ** 2); f2 = lambda x: 40 + 190 * math.exp(-((x - 760) / 150) ** 2) + 250 * math.exp(-((x - 980) / 120) ** 2)
    for f, c_, w_ in ((f2, NE, 5), (f1, NE2, 7)): pts = [(x, HOR - f(x)) for x in range(-10, W + 20, 12)]; d.polygon(pts + [(W + 10, HOR), (-10, HOR)], fill=(6, 5, 8, 255)); d.line(pts, fill=c_ + (255,), width=w_)
    for j in range(7): y = HOR + 8 + j * 9; d.line([(x, y + 4 * math.sin(x / (30 + j * 9) + j)) for x in range(0, W + 20, 14)], fill=TVBLUE + (210 - j * 18,), width=4)
    r = np.random.default_rng(22); x = 560
    while x < W: w_ = r.uniform(26, 52); h_ = r.uniform(50, 130); d.rectangle((x, HOR - h_, x + w_, HOR), fill=(8, 6, 8, 255), outline=NE2 + (220,), width=3); [d.rectangle((x + 8, y, x + 16, y + 8), fill=(255, 224, 150, 220)) for y in np.arange(HOR - h_ + 10, HOR - 8, 20)]; x += w_ + 5
    for i in range(70): x, y = r.uniform(0, W), r.uniform(40, 420); d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=NWH + (200,))
    img = _nfin(img, L); _glow(img, (0, HOR - 60, W, HOR + 120), NE, 70, 60); return img

_rr = np.random.default_rng(2100); _SEA = []
for _j in range(26):
    _z = 5.2 * (0.86 ** _j) if 5.2 * (0.86 ** _j) > 1.3 else 1.3 + (_j % 5) * 0.2
    for _i in range(int(60 if _z > 3 else 34 if _z > 2 else 15)): _SEA.append((_rr.uniform(-560, 560) * _z, _z * _rr.uniform(0.95, 1.05), _rr.uniform(0, 6.28), _rr.random()))
_SEA.sort(key=lambda q: -q[1])
def sea(img, tg, k, lane=330):
    """foule immense : têtes et bras levés, lumières, qui ondulent en perspective jusqu'à la mer"""
    if k <= 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); u = min(1, k / 1.1)
    for dx, z, p, c in _SEA:
        if abs(dx) < lane and z < 2.6: continue
        if z < 5.4 - 4.6 * u: continue
        x, y = proj(C + dx, z); s = 1 / z; y -= 14 * s * abs(math.sin(tg * 5 + p)); h_ = 150 * s; q_ = max(0.5, min(0.95, 1.25 / z + 0.25)); col = mix((8, 6, 8), NWH if c < 0.62 else NE2, q_); a = 255; o_ = (8, 6, 8, 255); ow = max(1, int(6 * s))
        d.ellipse((x - 22 * s, y - h_ - 44 * s, x + 22 * s, y - h_), fill=col + (a,), outline=o_, width=ow); d.rounded_rectangle((x - 33 * s, y - h_ + 4 * s, x + 33 * s, y + 4 * s), int(14 * s), fill=col + (a,), outline=o_, width=ow)
        if c < 0.5:
            sw = 22 * s * math.sin(tg * 4 + p)
            for sd in (-1, 1): d.line((x + sd * 28 * s, y - h_ + 16 * s, x + sd * 40 * s + sw, y - h_ - 78 * s), fill=col + (a,), width=max(2, int(15 * s)))
        if c > 0.72: hx, hy = x + 34 * s, y - h_ - 80 * s; g = (13 + 4 * math.sin(tg * 6 + p)) * s + 2; d.ellipse((hx - g, hy - g, hx + g, hy + g), fill=(255, 248, 215, 255))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(7))); img.alpha_composite(L)

NYC = n_newyork(); NYC_D = n_newyork(True); ROOM = n_room(); ROOM_D = n_room(True); CAMP = n_campus(); CAMP_D = n_campus(True); LAB = n_label(); CL = n_club(); CL_G = n_club(True); RIO = n_rio(); AR_G = n_arena(True); REC = n_record()
STAD_AMAT = CAMP_D
KD_ARR = np.asarray(ROOM_D.convert("RGB")).astype(np.float32); KG_ARR = np.asarray(CL_G.convert("RGB")).astype(np.float32)

# ---------------------------------------------------------------- trajectoires
def ch_hook(k):
    a = RM("auj", "hook")
    if k < a: return [(0, C, 2.3, None, 180), (1.5, C, 1.3, "walk", None), (1.7, C, 1.3, "sad_stand", 200), (30, C, 1.3, "sad_stand", 200)]
    return [(a, C, 2.8, None, 180), (a + 0.9, C, 1.5, "run", None), (a + 1.0, C, 1.5, "sing", 180), (a + 30, C, 1.5, "sing", 180)]
def ch_enf(k):
    n = RM("ans", "enfance") - 0.35
    if k < n: return [(0, C - 620, 2.4, None, 120), (n, C - 60, 1.5, "walk", None)]
    return [(n, C - 150, 1.35, "keys", 90), (30, C - 150, 1.35, "keys", 90)]
def ch_camp(k):
    g = RM("groupe2", "campus")
    return [(0, C - 640, 2.0, None, 110), (max(0.5, g), C, 1.35, "walk", None), (max(0.6, g + 0.1), C, 1.35, "idle", 180), (RM("moque", "campus"), C, 1.35, "idle", 180), (RM("moque", "campus") + 0.1, C, 1.35, "sad_stand", 200), (30, C, 1.35, "sad_stand", 200)]
def ch_lab(k):
    t_, s_, l = RM("trois", "label"), RM("signe", "label"), RM("lache", "label")
    if k < t_: return [(0, C + 560, 2.4, None, 240), (s_ - 0.5, C, 1.45, "walk", None), (s_ - 0.4, C, 1.45, "fist", 180), (30, C, 1.45, "fist", 180)]
    return [(t_, C, 1.3, "idle", 180), (l, C, 1.3, "idle", 180), (l + 0.1, C, 1.3, "sad_stand", 200), (RM("dev", "label"), C + 160, 2.1, "walk", None), (30, C + 200, 2.6, "walk", None)]
def ch_doute(k): return [(0, C - 150, 1.35, "sad", 90), (30, C - 150, 1.35, "sad", 90)]
def ch_cri(k):
    p = RM("plus2", "cri"); b = K["boom"] - SC["cri"]
    return [(0, C, 1.6, "sad", 180), (max(0.05, b), C, 1.6, "sad", 180), (b + 0.12, C, 1.6, "fist", 180), (p, C, 1.6, "fist", 180), (p + 0.5, C, 1.05, "run", None), (p + 0.6, C, 1.05, "sing", 180), (p + 30, C, 1.05, "sing", 180)]
def ch_clubs(k):
    c = RM("clubs", "clubs") - 0.25; e = RM("ecrit", "clubs") - 0.25
    if k < c: return [(0, C + 640, 1.15, None, 290), (c, C - 60, 2.0, "walk", None)]
    if k < e: return [(c, C, 1.45, "sing", 180), (30, C, 1.45, "sing", 180)]
    return [(e, C - 30, 1.4, "write", 160), (e + 30, C - 30, 1.4, "write", 160)]
def ch_single(k):
    a = RM("avril", "single") - 0.1; r_ = RM("debut", "single") - 0.15
    if k < a: return [(0, C - 420, 2.2, None, 110), (a, C, 1.2, "run", None)]
    if k < r_: return [(a, C, 1.45, "sing", 180), (30, C, 1.45, "sing", 180)]
    return [(r_, C, 1.3, "idle", 200), (RM("radios", "single"), C, 1.3, "idle", 200), (RM("radios", "single") + 0.4, C, 1.3, "sad_stand", 200), (30, C, 1.3, "sad_stand", 200)]
def ch_rio(k):
    return [(0, C - 560, 1.9, None, 90), (1.5, C, 1.4, "run", None), (1.6, C, 1.4, "sing", 180), (RM("record", "rio"), C, 1.4, "sing", 180), (RM("record", "rio") + 0.1, C, 1.4, "raise", 180), (30, C, 1.4, "raise", 180)]
def ch_leg(k):
    c = RM("fait", "legende") - 0.25
    if k < c: return [(0, C, 3.4, None, 180), (c, C, 1.6, "walk", None)]
    return [(c, C, 1.5, "sing", 180), (c + 30, C, 1.5, "sing", 180)]
def ch_abonne(k): return [(0, C - 760, 1.25, None, 90), (2.2, C - 300, 1.25, "walk", None), (2.4, C - 300, 1.25, "point", 120), (9, C - 300, 1.25, "point", 120)]
CHAR.clear()
CHAR.update({"hook": ch_hook, "abonne": ch_abonne, "intro": lambda k: [(0, C - 560, 2.6, None, 120), (2.2, C, 1.5, "walk", None), (2.3, C, 1.5, "wave", 180), (30, C, 1.5, "wave", 180)], "enfance": ch_enf, "campus": ch_camp, "label": ch_lab,
             "doute": ch_doute, "cri": ch_cri, "clubs": ch_clubs, "choix": ch_choix, "single": ch_single, "rio": ch_rio, "legende": ch_leg})

def mockers(img, tg, n=4):
    for i in range(n): sd = 1 if i % 2 else -1; j = i // 2; MAN(img, C + sd * (500 + 170 * j), 1.45 + 0.4 * j, 180 + (80 if sd > 0 else -80), ("laugh", "point")[(i + j) % 2], tg + i * 0.31, 0.95, skirt=i in (1, 2))
def band(img, tg, n=6):
    for i in range(n): sd = 1 if i % 2 else -1; j = i // 2; MAN(img, C + sd * (520 + 190 * j), 1.35 + 0.42 * j, 180 + sd * 60, "raise" if (i + int(tg * 3)) % 3 else "wave", tg + i * 0.4, 0.92, skirt=i in (1, 4))

# ---------------------------------------------------------------- scènes
def s_hook(img, d, tg, k):
    ka = kM(tg, "auj"); kg = kM(tg, "elle0"); kj = kM(tg, "jam2"); hit = 0.0
    if ka <= 0:
        img.paste(CAMP_D); page(img, C, 890 if kg <= 0 else 880, 820, 540, 1.0 + tg, tg); mockers(img, tg); _H(img, "hook", k, tg); haha(img, tg, tg + 0.35, n=7)
        topsh(img); d = ImageDraw.Draw(img); series_banner(d, tg); sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
        if kg <= 0:
            text(d, (W / 2, 335), "TU N'Y ARRIVERAS", fit("TU N'Y ARRIVERAS", int(120 * sc), 900), WHITE, BOLD, stroke=10, scol=BG)
            k1 = kM(tg, "jam1"); text(d, (W / 2, 480), "JAMAIS ?", fit("JAMAIS ?", int((165 + 40 * math.exp(-max(0, k1) * 8) * (k1 > 0)) * sc), 900), ORANGE, BOLD, stroke=10, scol=BG)
        else:
            TX(d, 330, "UN GROUPE CONTRE SON RÊVE", 78, WHITE, kM(tg, "groupe") + 0.2)
            if kj > -0.45: hit = stamp(img, "« JAMAIS CÉLÈBRE »", (W / 2, 485), 118, -5, kj + 0.45, RED2)
        return dict(hit=max(hit, max(0, 1 - tg / 0.25)), shake=hit * 0.8)
    img.paste(RIO); sea(img, tg, ka + 0.5); _H(img, "hook", k, tg, "mic"); waves_(img, C, 700, tg, ka, GOLD, 4, 600)
    topsh(img, 0.8); d = ImageDraw.Draw(img); TX(d, 270, "AUJOURD'HUI…", 110, WHITE, ka); kl = kM(tg, "mill0")
    if kl > -0.5: hit = stamp(img, "DES MILLIONS", (W / 2, 430), 130, -4, kl + 0.5, GOLD); TX(ImageDraw.Draw(img), 585, "DE PERSONNES L'ÉCOUTENT", 78, WHITE, kl)
    return dict(hit=hit, flash=0.5 * max(0, 1 - ka / 0.25))

def s_abonne(img, d, tg, k):
    img.paste(NYC_D); dim(img, 0.35); hit = 0.0; _H(img, "abonne", k, tg); topsh(img, 0.6); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8); bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 320 - bh / 2, W / 2 + bw / 2, 320 + bh / 2), int(40 * sc), fill=RED); text(d, (W / 2 - bw / 2 + 90 * sc, 320), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 320), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 500, "DEMAIN · ÉPISODE 41", 74, GOLD, kd); kc = kM(tg, "garcon"); kx = kM(tg, "plonge"); kch = kM(tg, "devenu2"); s1, s1b, s2 = "LE GARÇON QUI FAISAIT", "LA PLONGE AU RESTO…", "DEVENU UN DÉFENSEUR DE LÉGENDE"
        if kc > 0: text(d, (W / 2, 598), typew(s1, kc, 26), fit(s1, 78, 900), WHITE, BOLD, stroke=6, scol=BG)
        if kx > -0.2: text(d, (W / 2, 690), typew(s1b, kx + 0.2, 30), fit(s1b, 86, 900), WHITE, BOLD, stroke=6, scol=BG)
        if kch > 0: text(d, (W / 2, 784), typew(s2, kch, 34), fit(s2, 66, 900), GOLD, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

def s_intro(img, d, tg, k):
    img.paste(NYC); _H(img, "intro", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); kh = kM(tg, "hist")
    TX(d, 300, "ILS ONT FAILLI ABANDONNER", 74, WHITE, k); TX(d, 420, "ÉPISODE 40", 110, GOLD, kM(tg, "ep")); TX(d, 560, "L'HISTOIRE VRAIE", 90, WHITE, kh)
    TX(d, 670, "DE CELLE QUI NE SERAIT", 70, AMBER, kh - 0.3); TX(d, 752, "« JAMAIS CÉLÈBRE »", 78, AMBER, kh - 0.5)
    return dict(hit=0.0)

def _pianist(img, typ, k, tg, lid=1.0, col=NE2):
    z = 1.35; gx, gy = proj(C - 150, z); s = 1.0 / z; d = ImageDraw.Draw(img); piano(d, gx + 185 * s, gy, s * 1.0, col, lid); d.rectangle((gx - 70 * s, gy - 128 * s, gx + 60 * s, gy - 108 * s), fill=(8, 6, 6), outline=col, width=5)
    for dx in (-56, 46): d.line((gx + dx * s, gy - 108 * s, gx + dx * s, gy), fill=col, width=5)
    _H(img, typ, k, tg, hs=0.72 if typ == "enfance" else 1.0)

def s_enfance(img, d, tg, k):
    ka = kM(tg, "ans") + 0.35; kp = kM(tg, "piano"); ko = kM(tg, "oreille"); hit = 0.0
    if ka <= 0:
        img.paste(NYC); _H(img, "enfance", k, tg, hs=0.72); topsh(img, 0.85); TX(ImageDraw.Draw(img), 300, "NEW YORK", 150, GOLD, kM(tg, "ny") + 0.3); return dict(hit=0.0)
    img.paste(ROOM); keyboard(img, 1500, 190, tg, kp + 0.5); _pianist(img, "enfance", k, tg); notes(img, tg, kp + 0.4, 700, 980); topsh(img, 0.8); d = ImageDraw.Draw(img)
    TX(d, 265, "À 4 ANS", 150, GOLD, ka)
    if ko <= -0.2: TX(d, 420, "ELLE JOUE DU PIANO", 88, WHITE, kp + 0.4)
    else: hit = stamp(img, "À L'OREILLE", (W / 2, 425), 112, -4, ko + 0.2, NE2)
    return dict(hit=hit * 0.6)

def s_campus(img, d, tg, k):
    kg = kM(tg, "groupe2"); km = kM(tg, "moque"); kr = kM(tg, "reve"); hit = 0.0; img.paste(CAMP if km <= 0 else CAMP_D)
    if km > 0: mockers(img, tg)
    if kg > -0.1: page(img, C, 800, 700, 430, kg + 0.1, tg)
    _H(img, "campus", k, tg); haha(img, tg, km, n=6); topsh(img, 0.85); d = ImageDraw.Draw(img)
    if km <= 0: TX(d, 290, "À L'UNIVERSITÉ…", 108, GOLD, k + 0.1)
    else:
        TX(d, 270, "ON SE MOQUE DE", 92, WHITE, km)
        if kr > -0.2: hit = stamp(img, "SON RÊVE", (W / 2, 430), 140, -5, kr + 0.2, RED2)
    return dict(hit=hit, shake=hit * 0.7)

def s_label(img, d, tg, k):
    kt = kM(tg, "trois"); ks = kM(tg, "signe"); kl = kM(tg, "lache"); kv = kM(tg, "dev"); hit = 0.0
    if kt <= 0:
        img.paste(LAB); _H(img, "label", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); badge(d, W / 2, 225, "2006", kM(tg, "a06"), GOLD, 92)
        if ks <= -0.2: TX(d, 385, "UNE GRANDE MAISON", 86, WHITE, kM(tg, "maison") + 0.2); TX(d, 485, "DE DISQUES", 86, WHITE, kM(tg, "maison"))
        else: hit = stamp(img, "ELLE SIGNE !", (W / 2, 425), 140, -4, ks + 0.2, GOLD)
        return dict(hit=hit)
    img.paste(LAB); dim(img, 0.35 if kl <= 0 else 0.62, (0, 0, 0)); disc(img, C, 690, 190, tg, ease(min(1, max(0, kl) / 0.35))); _H(img, "label", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 245, "3 MOIS PLUS TARD…", 100, WHITE, kt)
    if kl > 0: hit = stamp(img, "ON LA LÂCHE", (W / 2, 400), 138, -5, kl, RED2)
    if kv > -0.1: TX(ImageDraw.Draw(img), 560, "ELLE EST DÉVASTÉE", 78, ICE, kv + 0.1)
    return dict(hit=hit, shake=hit * 0.9)

def s_doute(img, d, tg, k):
    kf = kM(tg, "ferme"); img.paste(ROOM_D); rainfall(ImageDraw.Draw(img), tg, 0.35); B = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(B).polygon([(C - 90, 0), (C - 10, 0), (C + 260, 1300), (C - 320, 1300)], fill=(170, 200, 255, 60)); img.alpha_composite(B.filter(ImageFilter.GaussianBlur(18)))
    _pianist(img, "doute", k, tg, 1.0 if kf <= 0.1 else 0.0, ICE); topsh(img); d = ImageDraw.Draw(img); hit = 0.0; TX(d, 290, "BEAUCOUP AURAIENT…", 92, WHITE, k)
    if kf > 0: hit = stamp(img, "FERMÉ LE PIANO", (W / 2, 450), 118, -4, kf, ICE)
    return dict(hit=hit * 0.6)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); kr = kM(tg, "plus2"); c = (W / 2, 700); r = eout(max(0, kr) / 0.6) * 2400 if kr > 0 else 0
    img.paste(reveal(KD_ARR, KG_ARR, c, r)); rays(img, min(1, max(0, kr) / 0.4))
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.1, 1.5); burst(ImageDraw.Draw(img), c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    if kr > 0: tunnel(img, tg, max(0, 1 - kr / 1.1)); band(img, tg); waves_(img, C, 720, tg, kr, GOLD, 6, 1000)
    _H(img, "cri", k, tg, "mic"); topsh(img, 0.7); d = ImageDraw.Draw(img); hit = max(0, 1 - kk / 0.3) if kk > 0 else 0; e = eout(kk / 0.15) if kk > 0 else 0
    x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr) / 0.15)); a_, a2_, b_ = "ALORS ELLE VA", "CHANTER ENCORE", "PLUS FORT !"; f1 = fit(a2_, 116, 900); f2 = pop(kr, fit(b_, 180, 900), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0); st = 9 if cc == WHITE else 0
        if kb_ > 0: text(d, (x1 + o, 290), a_, f1, cc, BOLD, stroke=st, scol=BG)
        if kr > 0: text(d, (x2 - o, 405), a2_, f1, cc, BOLD, stroke=st, scol=BG); text(d, (x2 - o, 565), b_, f2, cc if cc != WHITE else GOLD, BOLD, stroke=st, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_clubs(img, d, tg, k):
    kc = kM(tg, "clubs") + 0.15; ke = kM(tg, "ecrit") + 0.15; hit = 0.0
    if kc <= 0: img.paste(MARQ); _H(img, "clubs", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 270, "ELLE REPART", 110, WHITE, k + 0.1); TX(d, 400, "DE TOUT EN BAS", 110, ORANGE, kM(tg, "bas") + 0.45); return dict(hit=0.0)
    if ke <= 0: img.paste(CL); waves_(img, C, 760, tg, kc, NE2, 3, 420); _H(img, "clubs", k, tg, "mic"); topsh(img, 0.85); return dict(hit=0.6 * stamp(img, "LES CLUBS DE NEW YORK", (W / 2, 320), 96, -4, kc, GOLD))
    img.paste(REC); d = ImageDraw.Draw(img); gx, gy = proj(C - 30, 1.4); _H(img, "clubs", k, tg); d = ImageDraw.Draw(img)
    d.polygon([(gx - 330, gy - 170), (gx + 330, gy - 170), (gx + 380, gy - 130), (gx - 380, gy - 130)], fill=(8, 6, 6), outline=NE2); d.line((gx - 380, gy - 130, gx + 380, gy - 130), fill=NE2, width=9)
    for sx in (-340, 340): d.line((gx + sx, gy - 130, gx + sx, gy + 60), fill=NE2, width=8)
    for i in range(3):   # partitions qui s'envolent vers d'autres artistes
        q = (tg * 0.55 + i / 3) % 1.0; sd = -1 if i % 2 else 1; x, y = gx + sd * (80 + 400 * q), gy - 180 - 420 * q; d.polygon([(x - 46, y - 60), (x + 46, y - 66), (x + 46, y + 56), (x - 46, y + 62)], fill=(240, 236, 226), outline=NE); [d.line((x - 34, y - 34 + j * 18, x + 34, y - 37 + j * 18), fill=(150, 130, 110), width=3) for j in range(5)]; note_(d, x, y + 14, 0.5, (30, 20, 10))
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 265, "ELLE ÉCRIT DES CHANSONS", 78, WHITE, ke); ko = kM(tg, "artistes")
    if ko > -0.5: hit = stamp(img, "POUR D'AUTRES", (W / 2, 400), 122, -4, ko + 0.5, NE2)
    return dict(hit=hit * 0.7)

def duo(img, tg, kc, ka):
    for x, s_, kk, col in ((300, "DOUTE", kc, ICE), (780, "FONCE", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 218 * p, 88 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(96 * p), 380 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "casse1"); ka = kM(tg, "booste1"); ke = kM(tg, "ecris"); hit = 0.0; img.paste(NYC_D if ka <= 0 else NYC); _H(img, "choix", k, tg)
    topsh(img, 0.9); duo(img, tg, kc, ka); d = ImageDraw.Draw(img); text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG); kq = kM(tg, "croit")
    if kq > -0.4: TX(d, 410, "QUAND ON NE CROIT PAS EN TOI…", 70, WHITE, kq + 0.4)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_single(img, d, tg, k):
    ka = kM(tg, "avril"); kr = kM(tg, "debut") + 0.15; kn = kM(tg, "radios"); hit = 0.0
    if ka <= 0: img.paste(CL_G); band(img, tg, 4); tunnel(img, tg, 0.6); _H(img, "single", k, tg); topsh(img, 0.85); return dict(hit=0.7 * stamp(img, "ELLE FONCE", (W / 2, 350), 140, -4, k + 0.1, GOLD))
    if kr <= 0:
        img.paste(REC); notes(img, tg, ka, C, 1050); _H(img, "single", k, tg, "mic"); topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 240, "AVRIL 2008", 112, GOLD, ka); ks = kM(tg, "single")
        if ks > -0.4: hit = stamp(img, "SON 1er SINGLE", (W / 2, 400), 118, -4, ks + 0.4, NE2)
        return dict(hit=hit * 0.7)
    img.paste(NYC_D); radio(img, C, 660, 1.0, tg, kr); _H(img, "single", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 250, "LES RADIOS", 110, WHITE, kn + 0.2)
    if kn > 0.15: hit = stamp(img, "NE SUIVENT PAS", (W / 2, 400), 112, -4, kn - 0.15, RED2)
    return dict(hit=hit * 0.8, shake=hit * 0.5)

STEPS = [(150 + i * 112, 1330 - i * 78) for i in range(8)]
def s_grimpe(img, d, tg, k):
    """escalier du classement : elle monte marche après marche jusqu'au n° 1"""
    kp = kM(tg, "place"); dur = M("place") - SC["grimpe"]; u = min(1.0, max(0, k) / max(0.5, dur - 0.1)); pos = u * 7; hit = 0.0; img.paste(AR_G); dim(img, 0.45 * (1 - u) + 0.1, (0, 0, 0)); d = ImageDraw.Draw(img)
    for i, (x, y) in enumerate(STEPS):
        on = pos >= i - 0.3; c_ = GOLD if i == 7 else (NE2 if on else NE); d.rectangle((x - 56, y, x + 56, 1640), fill=(70, 34, 8) if on else (8, 6, 6), outline=c_, width=7)
        if on: _glow(img, (x - 56, y - 6, x + 56, y + 14), c_, 150, 12); d = ImageDraw.Draw(img)
    x, y = STEPS[7]; text(d, (x, y + 80), "N° 1", 54, GOLD, BOLD); notes(img, tg, 1, lerp(STEPS[0][0], STEPS[7][0], u), 1000, 6, 200, 400)
    i = min(6, int(pos)); f = ease(pos - i) if u < 1 else 1; hx = lerp(STEPS[i][0], STEPS[i + 1][0], f); hy = lerp(STEPS[i][1], STEPS[i + 1][1], f) - 46 * math.sin(math.pi * f) * (u < 1)
    PIC(img, hx, hy, 380, 90 if u < 1 else 180, "climb" if u < 1 else "raise", pos * math.pi, tg, skirt=True, refl=False)
    if u >= 1: confetti(ImageDraw.Draw(img), kp * 0.4, 1.0)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    if kp <= -0.35: TX(d, 250, "LA CHANSON GRIMPE…", 96, WHITE, kM(tg, "grimpe") + 0.5); TX(d, 375, "SEMAINE APRÈS SEMAINE", 80, AMBER, kM(tg, "sem") + 0.1)
    else: hit = stamp(img, "N° 1", (W / 2, 290), 200, -4, kp + 0.35, GOLD); TX(ImageDraw.Draw(img), 480, "AUX ÉTATS-UNIS", 96, WHITE, kM(tg, "usa") + 0.1)
    return dict(hit=hit, shake=hit * 0.7, flash=0.5 * max(0, 1 - (kp + 0.35) / 0.2) if kp > -0.35 else 0)

def s_rio(img, d, tg, k):
    kd = kM(tg, "devant"); k2 = kM(tg, "deux"); kr = kM(tg, "record"); hit = 0.0; img.paste(RIO); sea(img, tg, 0.25 * min(1, k) + max(0, kd + 0.2) * 1.3)
    if kr > 0: fireworks(ImageDraw.Draw(img), tg, 1.0)
    waves_(img, C, 720, tg, k2, GOLD, 4, 800); _H(img, "rio", k, tg, "mic"); topsh(img, 0.85); d = ImageDraw.Draw(img)
    if k2 <= -0.4: badge(d, W / 2, 220, "2025", k + 0.1, GOLD, 92); TX(d, 385, "RIO DE JANEIRO", 108, WHITE, kM(tg, "rio") + 0.5); 
    elif kr <= -0.3: hit = stamp(img, "+ DE 2 MILLIONS", (W / 2, 285), 140, -4, k2 + 0.4, GOLD); TX(ImageDraw.Draw(img), 450, "DE PERSONNES DEVANT ELLE", 78, WHITE, k2)
    else: hit = stamp(img, "RECORD DU MONDE", (W / 2, 285), 128, -4, kr + 0.3, GOLD); TX(ImageDraw.Draw(img), 440, "CONCERT GRATUIT D'UNE CHANTEUSE", 62, WHITE, kr)
    return dict(hit=hit, shake=hit * 0.6)

def s_legende(img, d, tg, k):
    kd = kM(tg, "fait") + 0.25; kc = kM(tg, "planete"); hit = 0.0
    if kd <= 0: img.paste(CAMP_D); page(img, C, 790, 720, 440, 1.0, tg); mockers(img, tg); _H(img, "legende", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 270, "CELLE QUI NE SERAIT", 88, WHITE, k + 0.1); TX(d, 400, "« JAMAIS CÉLÈBRE »…", 98, RED2, kM(tg, "celebre2") + 0.5); return dict(hit=0.0)
    img.paste(RIO); sea(img, tg, 3); rays(img, min(1, kd / 0.4) * 0.6); globe(img, C, 660, 190, kd, tg); waves_(img, C, 720, tg, kd, GOLD, 5, 900); _H(img, "legende", k, tg, "mic"); d = ImageDraw.Draw(img); confetti(d, kd * 0.4, 1.0)
    topsh(img, 0.85); d = ImageDraw.Draw(img); strike_text(d, 215, "JAMAIS CÉLÈBRE", 92, kd)
    if kc > -0.6: hit = stamp(img, "ELLE FAIT CHANTER LA PLANÈTE", (W / 2, 375), 92, -4, kc + 0.6, GOLD)
    return dict(hit=hit, shake=hit * 0.5, flash=0.5 * max(0, 1 - kd / 0.2))

def s_question(img, d, tg, k):
    img.paste(NYC); dim(img, 0.6); MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0); gx, gy = proj(C + 330, 1.5); PIC(img, gx, gy, HREF / 1.5, 180, "fist", 0, tg, skirt=True)
    return dict(hit=0.0)

SCENES.clear()
SCENES.update({"hook": s_hook, "abonne": s_abonne, "intro": s_intro, "enfance": s_enfance, "campus": s_campus, "label": s_label, "doute": s_doute, "cri": s_cri, "clubs": s_clubs, "choix": s_choix,
               "single": s_single, "grimpe": s_grimpe, "rio": s_rio, "legende": s_legende, "question": s_question, "logo": s_logo})

def _CAMF40(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1)); dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "cri":
        kb = max(0.0, tg - M("plus2", 99)); orb = math.sin(min(1, kb / 1.2) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    T_ = {"hook": (1.14, 1.05, 40, -30, 0.05, -0.05, -0.03), "intro": (1.06, 1.18, 60, -60, -0.1, 0.08, 0.05), "enfance": (1.04, 1.16, 60, -50, 0.08, -0.07, 0.03), "campus": (1.04, 1.14, 50, -50, -0.06, 0.06, 0.02),
          "label": (1.04, 1.12, 50, -40, 0.07, -0.05, 0.04), "doute": (1.24, 1.1, 60, -40, -0.07, 0.05, -0.04), "clubs": (1.04, 1.12, 40, -40, -0.07, 0.07, 0.03), "single": (1.1, 1.04, -30, 30, 0.06, -0.06, 0.03),
          "rio": (1.16, 1.02, 0, 0, -0.08, 0.08, 0.06), "legende": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.02), "choix": (1.04, 1.12, 0, 0, -0.04, 0.05, 0.02), "abonne": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.0)}
    if typ == "grimpe": return (1.0 + 0.04 * u, lerp(20, -20, u) + hh[0], hh[1], 0.0, 0.0, 0.0)
    if typ not in T_: return None
    z0, z1, x0, x1, y0, y1, p = T_[typ]
    return (lerp(z0, z1, u), lerp(x0, x1, u) + hh[0], hh[1], lerp(y0, y1, u), p, 0.0)
def CAMF(typ, k, tg): return _follow(typ, k, _CAMF40(typ, k, tg))


# =============================================================== ép. 41 (21/12/2026) — Virgil van Dijk « Trop de limites ? » (épisode FOOTBALL de la semaine)
# STYLE DÉFINITIF (néon + pictogramme 3D). NOUVEAU : pose « wash » (fait la plonge, gestes circulaires), plonge de restaurant (évier, piles d'assiettes, vapeur,
# bulles), canal de Breda (maisons à pignons à redans, vélos, pont), polder du nord (moulins génériques, train qui file), lochs et montagnes d'Écosse, docks,
# héros qui GRANDIT devant une toise (+18 cm), brassard « C » lumineux, coupe générique soulevée. Aucun logo, écusson, maillot, nom de club ni de compétition à l'écran.
_pose40 = _pose
def _pose(act, ph, tg):
    if act == "wash":
        P = _pose40("idle", 0, tg); s = math.sin(tg * 7); c = math.cos(tg * 7)
        P.update(aR=62 + 10 * s, eR=58 + 12 * c, aL=58 - 6 * s, eL=66 - 8 * c, sR=8, sL=8, lean=14, head=20); return P
    return _pose40(act, ph, tg)

def _H(img, typ, k, tg, item=None, hs=1.0, ball_=False):
    xw, z, th, act, ph = track(k, CHAR[typ](k)); gx, gy = proj(xw, z); hpx = HREF * hs / z
    J = PIC(img, gx, gy, hpx, th, act, ph, tg, skirt=False); d = ImageDraw.Draw(img); s = hpx / 560
    if item == "cup": _TR2(d, (J["handR"][0] + J["handL"][0]) / 2, min(J["handR"][1], J["handL"][1]) - 40 * s, 0.75 * s, GOLD)
    if item == "armband":
        ex, ey = J["handL"]; sx, sy = J.get("elbowL", J["handL"]) if "elbowL" in J else (ex, ey)
        _glow(img, (sx - 34 * s, sy - 34 * s, sx + 34 * s, sy + 34 * s), GOLD, 160, 14); d = ImageDraw.Draw(img); d.ellipse((sx - 26 * s, sy - 26 * s, sx + 26 * s, sy + 26 * s), fill=GOLD); text(d, (sx, sy), "C", max(12, int(36 * s)), BG, BOLD)
    if ball_:
        f = J["footR"] if J["footR"][1] >= J["footL"][1] - 1 else J["footL"]; lead = math.sin(math.radians(th)); dep = -math.cos(math.radians(th))
        ball(d, f[0] + lead * 0.06 * hpx, gy - 0.035 * hpx + dep * 0.02 * hpx, 0.04 * hpx, WHITE, tg * 9, None)
    return J

def series_banner(d, tg):
    if tg > 3.75 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 3.4) / 0.35); y = -150 + 275 * e - 300 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 41", 40, GOLD, MONO)

# ---------------------------------------------------------------- objets
def plates(img, cx, by, tg, k, n=9, col=NE2):
    """piles d'assiettes qui montent à côté de l'évier + bulles qui s'envolent"""
    if k <= 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); m = int(min(n, 2 + k * 5))
    for p_, off in enumerate((-150, 150)):
        for i in range(m + p_):
            y = by - i * 26; d.ellipse((cx + off - 95, y - 15, cx + off + 95, y + 15), fill=(14, 12, 12, 255), outline=(col if i % 2 else NWH) + (255,), width=4)
    for i in range(12):
        q = (tg * 0.4 + i * 0.083) % 1.0; x = cx - 40 + 80 * math.sin(i * 2.3) + 30 * math.sin(tg * 2 + i); y = by + 60 - 520 * q; r_ = 8 + 10 * ((i * 7) % 4) / 3
        d.ellipse((x - r_, y - r_, x + r_, y + r_), outline=(200, 225, 255, int(230 * math.sin(math.pi * q))), width=3)
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(8))); img.alpha_composite(L)

def steam(img, x, y, tg, a=1.0):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for i in range(6):
        q = (tg * 0.25 + i / 6) % 1.0; r_ = 40 + 90 * q; d.ellipse((x - r_ + 60 * math.sin(i + tg), y - 300 * q - r_, x + r_ + 60 * math.sin(i + tg), y - 300 * q + r_), fill=(220, 225, 235, int(70 * a * math.sin(math.pi * q))))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(22)))

def windmill(d, x, y, s, tg, col=NE2):
    d.polygon([(x - 50 * s, y), (x + 50 * s, y), (x + 28 * s, y - 260 * s), (x - 28 * s, y - 260 * s)], fill=(6, 5, 6, 255), outline=col + (255,)); d.line([(x - 50 * s, y), (x - 28 * s, y - 260 * s), (x + 28 * s, y - 260 * s), (x + 50 * s, y)], fill=col + (255,), width=max(2, int(5 * s)))
    hx, hy = x, y - 250 * s
    for i in range(4):
        a = tg * 1.3 + i * math.pi / 2; ex, ey = hx + 210 * s * math.cos(a), hy + 210 * s * math.sin(a); px_, py_ = -math.sin(a) * 30 * s, math.cos(a) * 30 * s
        d.line((hx, hy, ex, ey), fill=NWH + (255,), width=max(2, int(5 * s))); d.polygon([(hx + (ex - hx) * 0.25, hy + (ey - hy) * 0.25), (ex, ey), (ex + px_, ey + py_), (hx + (ex - hx) * 0.25 + px_, hy + (ey - hy) * 0.25 + py_)], outline=NWH + (200,))
    d.ellipse((hx - 9 * s, hy - 9 * s, hx + 9 * s, hy + 9 * s), fill=GOLD + (255,))

def railtrain(img, tg, k, y=None):
    """train qui file de droite à gauche sur la ligne d'horizon"""
    d = ImageDraw.Draw(img); y = y or HOR - 8; x0 = W + 80 - ((tg * 420) % (W + 1900))
    d.line((0, y, W, y), fill=NE, width=4)
    for i in range(5):
        x = x0 + i * 300
        if x > W + 20 or x < -320: continue
        d.rounded_rectangle((x, y - 110, x + 285, y - 10), 16 if i else 34, fill=(8, 6, 8), outline=NE2, width=5)
        for j in range(5): d.rectangle((x + 20 + j * 52, y - 92, x + 58 + j * 52, y - 58), fill=(255, 224, 150))
    _glow(img, (x0 - 60, y - 90, x0 + 30, y - 40), (255, 240, 200), 160, 14)

# ---------------------------------------------------------------- décors
def n_breda(dark=False):
    """canal d'une vieille ville néerlandaise : maisons étroites à pignons à redans, quai, vélos, petit pont"""
    img, L = _nbase(0.7); d = ImageDraw.Draw(L)
    for sd in (-1, 1):
        x = C + sd * 120
        for i, (w_, h_) in enumerate(((110, 330), (95, 380), (120, 300), (100, 420), (90, 350))):
            x0 = x if sd > 0 else x - w_; x1 = x0 + w_
            d.rectangle((x0, HOR - h_, x1, HOR - 40), fill=(6, 5, 6, 255), outline=(NE if i % 2 else NE2) + (255,), width=4)
            st = [(x0, HOR - h_)]
            for j in range(3): st += [(x0 + w_ * (j + 1) / 8, HOR - h_), (x0 + w_ * (j + 1) / 8, HOR - h_ - 34 * (j + 1))]
            st += [(x1 - w_ * 3 / 8, HOR - h_ - 102), (x1 - w_ * 3 / 8, HOR - h_ - 68), (x1 - w_ * 2 / 8, HOR - h_ - 68), (x1 - w_ * 2 / 8, HOR - h_ - 34), (x1 - w_ / 8, HOR - h_ - 34), (x1 - w_ / 8, HOR - h_), (x1, HOR - h_)]
            d.line(st, fill=(NE if i % 2 else NE2) + (255,), width=4)
            for yy in range(int(HOR - h_ + 30), int(HOR - 70), 62):
                for xx in (x0 + 18, x1 - 40): d.rectangle((xx, yy, xx + 22, yy + 32), fill=(255, 214, 130, 200))
            x = x1 + 6 if sd > 0 else x0 - 6
    for j in range(5): y = HOR - 30 + j * 10; d.line([(x, y + 3 * math.sin(x / 25 + j)) for x in range(0, W, 12)], fill=ICE + (180 - 30 * j,), width=3)
    d.arc((C - 220, HOR - 140, C + 220, HOR + 60), 180, 360, fill=NWH + (230,), width=7)
    for bx in (C - 470, C + 380):
        p = proj(bx, 1.9); s = 1 / 1.9
        for dx in (-70, 70): d.ellipse((p[0] + (dx - 55) * s, p[1] - 110 * s, p[0] + (dx + 55) * s, p[1]), outline=NWH + (220,), width=4)
        d.line((p[0] - 70 * s, p[1] - 55 * s, p[0], p[1] - 55 * s, p[0] + 70 * s, p[1] - 55 * s, p[0] + 20 * s, p[1] - 130 * s, p[0] - 30 * s, p[1] - 55 * s), fill=NWH + (220,), width=4)
    img = _nfin(img, L)
    if dark: dim(img, 0.45, (0, 0, 0))
    return img

def n_kitchen(dark=False):
    """plonge d'un petit restaurant : carrelage, grand évier inox, étagères d'assiettes, casseroles suspendues, hotte, porte battante à hublot"""
    img, L = _nbase(0.5); d = ImageDraw.Draw(L)
    for y in range(240, HOR - 40, 70): d.line((40, y, W - 40, y), fill=NE + (70,), width=2)
    for x in range(40, W - 40, 70): d.line((x, 240, x, HOR - 40), fill=NE + (70,), width=2)
    d.polygon([(250, 170), (830, 170), (760, 300), (320, 300)], fill=(6, 5, 6, 255), outline=NE2 + (255,)); d.line([(250, 170), (830, 170), (760, 300), (320, 300), (250, 170)], fill=NE2 + (255,), width=6)
    for i, x in enumerate(range(360, 740, 76)): d.line((x, 300, x, 360 + 20 * (i % 2)), fill=NWH + (220,), width=3); d.ellipse((x - 34, 360 + 20 * (i % 2), x + 34, 410 + 20 * (i % 2)), outline=NE + (255,), width=5)
    for y in (430, 540):
        d.line((60, y, 300, y), fill=NWH + (230,), width=5)
        for x in range(80, 290, 26): d.ellipse((x - 9, y - 70, x + 9, y), outline=NE2 + (230,), width=3)
    d.rectangle((830, 360, 1010, HOR - 30), outline=NE + (255,), width=6); d.ellipse((885, 420, 955, 490), outline=NWH + (230,), width=5)
    a, b = proj(C - 420, 1.95), proj(C + 420, 1.95); d.rectangle((a[0], a[1] - 300, b[0], a[1] - 230), fill=(14, 14, 18, 255), outline=NWH + (255,), width=7)
    d.rectangle((a[0] + 30, a[1] - 300, b[0] - 30, a[1] - 260), fill=(40, 70, 110, 255)); d.line((C - 30, a[1] - 300, C - 30, a[1] - 430, C + 70, a[1] - 430, C + 70, a[1] - 380), fill=NWH + (255,), width=8)
    _box(d, C - 420, C + 420, 1.95, 2.3, 230, NWH, 4)
    img = _nfin(img, L); _glow(img, (300, 160, 780, 320), (255, 235, 190), 70, 40)
    if dark: dim(img, 0.5, (0, 0, 0))
    return img

def n_polder(gold=False):
    """polder du nord : plaine plate, canaux droits jusqu'à l'horizon, moulins, grand ciel"""
    img, L = _nbase(0.9); d = ImageDraw.Draw(L)
    for x in (C - 300, C + 300): d.line((proj(x, 0.7), proj(x, 40)), fill=ICE + (230,), width=5)
    for z in (1.6, 2.6, 4.2): d.line((proj(C - 3000, z), proj(C + 3000, z)), fill=NE + (90,), width=2)
    for x, s in ((140, 0.9), (330, 0.55), (820, 0.75), (980, 0.5)): windmill(d, x, HOR - 6, s, 0)
    r = np.random.default_rng(41)
    for i in range(80): x, y = r.uniform(0, W), r.uniform(60, 520); d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=NWH + (190,))
    img = _nfin(img, L)
    if gold: _glow(img, (0, HOR - 200, W, HOR + 80), NE, 90, 70)
    return img

def n_glen():
    """Écosse : montagnes arrondies, loch, petit château en ruine sur un promontoire, brume"""
    img, L = _nbase(0.6); d = ImageDraw.Draw(L)
    f1 = lambda x: 150 + 170 * math.exp(-((x - 260) / 210) ** 2) + 90 * math.sin(x / 140)
    f2 = lambda x: 120 + 230 * math.exp(-((x - 820) / 190) ** 2) + 50 * math.sin(x / 90 + 1)
    for f, c_ in ((f2, NE), (f1, NE2)): pts = [(x, HOR - 60 - f(x)) for x in range(-10, W + 20, 14)]; d.polygon(pts + [(W + 10, HOR - 60), (-10, HOR - 60)], fill=(6, 5, 8, 255)); d.line(pts, fill=c_ + (255,), width=5)
    for j in range(5): y = HOR - 50 + j * 11; d.line([(x, y + 3 * math.sin(x / 30 + j)) for x in range(0, W, 12)], fill=ICE + (200 - 30 * j,), width=3)
    x0 = 700; d.rectangle((x0, HOR - 200, x0 + 90, HOR - 60), outline=NWH + (230,), width=4); d.line([(x0, HOR - 200), (x0, HOR - 225), (x0 + 22, HOR - 225), (x0 + 22, HOR - 200), (x0 + 45, HOR - 200), (x0 + 45, HOR - 225), (x0 + 67, HOR - 225), (x0 + 67, HOR - 200), (x0 + 90, HOR - 200), (x0 + 90, HOR - 225)], fill=NWH + (230,), width=4)
    d.rectangle((x0 + 90, HOR - 140, x0 + 170, HOR - 60), outline=NWH + (200,), width=4)
    img = _nfin(img, L); B = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(B).rectangle((0, HOR - 140, W, HOR - 40), fill=(200, 210, 230, 40)); img.alpha_composite(B.filter(ImageFilter.GaussianBlur(30)))
    return img

KIT = n_kitchen(); KIT_D = n_kitchen(True); BRE = n_breda(); BRE_D = n_breda(True); POL = n_polder(); POL_G = n_polder(True); GLEN = n_glen(); DOCK = n_dock()
G1 = n_goal(1); G1_D = n_goal(1, dark=True); G2_G = n_goal(2, gold=True); G3_G = n_goal(3, gold=True); EXIT_D = n_exit(True); BED_D = n_bedroom(True); STAD = n_stadium(True)
KD_ARR = np.asarray(BED_D.convert("RGB")).astype(np.float32); KG_ARR = np.asarray(G2_G.convert("RGB")).astype(np.float32)

# ---------------------------------------------------------------- trajectoires
def ch_hook(k):
    a = RM("auj", "hook")
    if k < a: return [(0, C, 1.5, "wash", 180), (30, C, 1.5, "wash", 180)]
    return [(a, C, 2.8, None, 180), (a + 0.9, C, 1.5, "run", None), (a + 1.0, C, 1.5, "raise", 180), (a + 30, C, 1.5, "raise", 180)]
def ch_abonne(k): return [(0, C - 760, 1.25, None, 90), (2.2, C - 300, 1.25, "walk", None), (2.4, C - 300, 1.25, "point", 120), (9, C - 300, 1.25, "point", 120)]
def ch_intro(k): return [(0, C - 560, 2.6, None, 120), (2.2, C, 1.5, "walk", None), (2.3, C, 1.5, "wave", 180), (30, C, 1.5, "wave", 180)]
def ch_enf(k):
    v = RM("ado2", "enfance") - 0.2
    if k < v: return [(0, C - 620, 2.4, None, 120), (v, C - 40, 1.6, "walk", None)]
    return [(v, C, 1.5, "wash", 180), (30, C, 1.5, "wash", 180)]
def ch_form(k):
    b = RM("briller", "formation")
    return [(0, C + 600, 1.4, None, 300), (1.2, C - 200, 1.9, "run", None), (b, C - 300, 2.2, "run", None), (b + 0.1, C - 300, 2.2, "sad_stand", 200), (30, C - 300, 2.2, "sad_stand", 200)]
def ch_cro(k): return [(0, C - 140, 1.45, "idle", 180), (30, C - 140, 1.45, "idle", 180)]
def ch_refus(k):
    c = RM("conv", "refus")
    return [(0, C, 1.6, "idle", 180), (c, C, 1.6, "idle", 180), (c + 0.1, C, 1.6, "sad_stand", 200), (RM("vue", "refus"), C, 1.6, "sad_stand", 200), (RM("vue", "refus") + 0.2, C + 100, 1.9, "walk", None), (30, C + 300, 3.6, "walk", None)]
def ch_doute(k): return [(0, C - 150, 1.35, "sad", 90), (30, C - 150, 1.35, "sad", 90)]
def ch_cri(k):
    p = RM("ailleurs", "cri"); b = K["boom"] - SC["cri"]
    return [(0, C, 1.6, "sad", 180), (max(0.05, b), C, 1.6, "sad", 180), (b + 0.12, C, 1.6, "fist", 180), (p, C, 1.6, "fist", 180), (p + 0.5, C, 1.15, "run", None), (p + 0.6, C, 1.15, "fist", 180), (p + 30, C, 1.15, "fist", 180)]
def ch_gron(k): return [(0, C - 500, 1.4, None, 60), (4.5, C + 160, 3.2, "walk", None), (30, C + 300, 6.0, "walk", None)]
def ch_choix(k):
    c = RM("lache1", "choix"); a = RM("prouve1", "choix")
    return [(0, C, 2.6, None, 180), (max(0.4, c - 0.3), C, 1.6, "walk", None), (c, C - 190, 1.5, "walk", None), (c + 0.1, C - 190, 1.5, "sad_stand", 200), (a - 0.4, C - 190, 1.5, "sad_stand", 200), (a, C + 190, 1.5, "run", None), (a + 0.1, C + 190, 1.5, "fist", 180), (30, C + 190, 1.5, "fist", 180)]
def ch_eco(k):
    e = RM("angl", "ecosse") - 0.2
    if k < e: return [(0, C - 640, 1.6, None, 90), (e, C, 1.5, "run", None)]
    return [(e, C - 300, 2.4, None, 120), (e + 1.6, C, 1.5, "walk", None), (e + 1.7, C, 1.5, "kick", 180), (30, C, 1.5, "kick", 180)]
def ch_eur(k):
    s_ = RM("souleve", "europe")
    return [(0, C, 2.2, None, 180), (max(0.3, s_ - 0.2), C, 1.45, "run", None), (s_, C, 1.45, "raise", 180), (30, C, 1.45, "raise", 180)]
def ch_cap(k): return [(0, C - 500, 2.0, None, 110), (1.6, C, 1.45, "walk", None), (1.7, C, 1.45, "fist", 180), (30, C, 1.45, "fist", 180)]
def ch_leg(k):
    a = RM("aucune", "legende") - 0.3
    if k < a: return [(0, C, 1.5, "wash", 180), (30, C, 1.5, "wash", 180)]
    return [(a, C, 1.5, "raise", 180), (a + 30, C, 1.5, "raise", 180)]
CHAR.clear()
CHAR.update({"hook": ch_hook, "abonne": ch_abonne, "intro": ch_intro, "enfance": ch_enf, "formation": ch_form, "croissance": ch_cro, "refus": ch_refus, "doute": ch_doute, "cri": ch_cri,
             "groningue": ch_gron, "choix": ch_choix, "ecosse": ch_eco, "europe": ch_eur, "capitaine": ch_cap, "legende": ch_leg})

def stars_crowd(img, tg, n=6, act="raise"):
    for i in range(n): sd = 1 if i % 2 else -1; j = i // 2; MAN(img, C + sd * (520 + 190 * j), 1.4 + 0.42 * j, 180 + sd * 60, act if (i + int(tg * 3)) % 3 else "wave", tg + i * 0.4, 0.92)

# ---------------------------------------------------------------- scènes
def _sink(img, k, tg):
    plates(img, C, 1150, tg, 1.0 + k); steam(img, C, 1000, tg, 0.7)

def s_hook(img, d, tg, k):
    ka = kM(tg, "auj"); kl = kM(tg, "lui0"); kc = kM(tg, "club0"); hit = 0.0
    if ka <= 0:
        img.paste(KIT_D if kc > 0 else KIT); _H(img, "hook", k, tg); _sink(img, k, tg)
        topsh(img); d = ImageDraw.Draw(img); series_banner(d, tg); sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
        if kl <= 0:
            text(d, (W / 2, 335), "TROP DE", fit("TROP DE", int(130 * sc), 900), WHITE, BOLD, stroke=10, scol=BG)
            k1 = kM(tg, "lim1"); text(d, (W / 2, 490), "LIMITES ?", fit("LIMITES ?", int((165 + 40 * math.exp(-max(0, k1) * 8) * (k1 > 0)) * sc), 900), ORANGE, BOLD, stroke=10, scol=BG)
        elif kc <= -0.1:
            TX(d, 330, "ADO, IL FAIT", 92, WHITE, kl); hit = stamp(img, "LA PLONGE", (W / 2, 470), 140, -4, kM(tg, "plonge0") + 0.3, NE2)
        else:
            TX(d, 300, "SON CLUB", 100, WHITE, kc + 0.1); hit = stamp(img, "NE CROIT PAS EN LUI", (W / 2, 450), 104, -5, kM(tg, "croyait") + 0.3, RED2)
        return dict(hit=max(hit, max(0, 1 - tg / 0.25)), shake=hit * 0.7)
    img.paste(STAD); stars_crowd(img, tg); _H(img, "hook", k, tg); confetti(ImageDraw.Draw(img), ka * 0.4, 0.8)
    topsh(img, 0.8); d = ImageDraw.Draw(img); TX(d, 270, "AUJOURD'HUI…", 110, WHITE, ka); kd = kM(tg, "def0")
    if kd > -0.6: hit = stamp(img, "UN DES MEILLEURS", (W / 2, 430), 118, -4, kd + 0.6, GOLD); TX(ImageDraw.Draw(img), 585, "DÉFENSEURS DU MONDE", 86, WHITE, kd)
    return dict(hit=hit, flash=0.5 * max(0, 1 - ka / 0.25))

def s_abonne(img, d, tg, k):
    img.paste(G1_D); dim(img, 0.3); hit = 0.0; _H(img, "abonne", k, tg); topsh(img, 0.6); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8); bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 320 - bh / 2, W / 2 + bw / 2, 320 + bh / 2), int(40 * sc), fill=RED); text(d, (W / 2 - bw / 2 + 90 * sc, 320), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 320), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 500, "DEMAIN · ÉPISODE 42", 74, GOLD, kd); kc = kM(tg, "joueur"); kx = kM(tg, "petit0"); kch = kM(tg, "devenu2"); s1, s1b, s2 = "LE JOUEUR QUE LES GRANDES", "FACS TROUVAIENT TROP PETIT…", "DEVENU UNE LÉGENDE DU BASKET"
        if kc > 0: text(d, (W / 2, 598), typew(s1, kc, 26), fit(s1, 74, 900), WHITE, BOLD, stroke=6, scol=BG)
        if kx > -0.4: text(d, (W / 2, 690), typew(s1b, kx + 0.4, 30), fit(s1b, 80, 900), WHITE, BOLD, stroke=6, scol=BG)
        if kch > 0: text(d, (W / 2, 784), typew(s2, kch, 34), fit(s2, 66, 900), GOLD, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

def s_intro(img, d, tg, k):
    img.paste(BRE); _H(img, "intro", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); kh = kM(tg, "hist")
    TX(d, 300, "ILS ONT FAILLI ABANDONNER", 74, WHITE, k); TX(d, 420, "ÉPISODE 41", 110, GOLD, kM(tg, "ep")); TX(d, 560, "L'HISTOIRE VRAIE", 90, WHITE, kh)
    TX(d, 670, "DU PLONGEUR", 76, AMBER, kh - 0.3); TX(d, 752, "À QUI ON TROUVAIT « TROP DE LIMITES »", 56, AMBER, kh - 0.5)
    return dict(hit=0.0)

def s_enfance(img, d, tg, k):
    kv = kM(tg, "ado2") + 0.2; hit = 0.0
    if kv <= 0:
        img.paste(BRE); _H(img, "enfance", k, tg, hs=0.85); topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 280, "BREDA", 160, GOLD, kM(tg, "breda") + 0.3); TX(d, 430, "PAYS-BAS", 90, WHITE, kM(tg, "pays") + 0.2); return dict(hit=0.0)
    img.paste(KIT); _H(img, "enfance", k, tg, hs=0.9); _sink(img, kv, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 270, "ADO…", 130, WHITE, kv)
    kx = kM(tg, "vaisselle")
    if kx > -0.3: hit = stamp(img, "IL LAVE LA VAISSELLE", (W / 2, 430), 104, -4, kx + 0.3, NE2)
    return dict(hit=hit * 0.6)

def s_formation(img, d, tg, k):
    kb = kM(tg, "briller"); img.paste(G1 if kb <= 0 else G1_D); hit = 0.0; _H(img, "formation", k, tg, ball_=kb <= 0); topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 260, "CENTRE DE FORMATION", 82, WHITE, k + 0.1); TX(d, 370, "ARRIÈRE DROIT…", 96, AMBER, kM(tg, "arriere") + 0.2)
    if kb > -0.1: hit = stamp(img, "SANS BRILLER", (W / 2, 520), 122, -5, kb + 0.1, RED2)
    return dict(hit=hit * 0.7)

def s_croissance(img, d, tg, k):
    k18 = kM(tg, "cm18") + 0.1; u = ease(min(1, max(0, k18) / 0.9)); img.paste(G1); d = ImageDraw.Draw(img)
    gx, gy = proj(C + 230, 1.45); hp = HREF / 1.45; top0 = gy - hp * 0.88; top1 = gy - hp
    d.rectangle((gx - 12, gy - hp * 1.15, gx + 12, gy), fill=(14, 12, 12), outline=NWH, width=3)
    for i in range(24): yy = gy - i * hp * 1.15 / 23; d.line((gx - (34 if i % 5 == 0 else 22), yy, gx - 12, yy), fill=NWH, width=2)
    ty = lerp(top0, top1, u); d.line((gx - 340, ty, gx + 40, ty), fill=GOLD if u > 0 else NE2, width=6); _glow(img, (gx - 340, ty - 8, gx + 40, ty + 8), GOLD, int(120 * u), 10); d = ImageDraw.Draw(img)
    if u > 0: d.line((gx - 340, top0, gx + 40, top0), fill=NE + (140,), width=3); d.rectangle((gx - 10, ty, gx + 10, top0), fill=GOLD)
    _H(img, "croissance", k, tg, hs=0.88 + 0.12 * u)
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 250, "L'ÉTÉ DE SES 17 ANS", 84, WHITE, kM(tg, "ete") + 0.2); hit = 0.0
    if k18 > 0: hit = stamp(img, "+18 CM", (W / 2, 420), 170, -4, k18, GOLD)
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_refus(img, d, tg, k):
    kl = kM(tg, "lim2"); kc = kM(tg, "contrat"); img.paste(EXIT_D); hit = 0.0; _H(img, "refus", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 250, "SON CLUB N'EST PAS", 86, WHITE, k + 0.1); TX(d, 350, "CONVAINCU", 110, ICE, kM(tg, "conv") + 0.2)
    if kc <= -0.2:
        if kl > -0.2: hit = stamp(img, "« TROP DE LIMITES »", (W / 2, 520), 110, -5, kl + 0.2, RED2)
    else: hit = stamp(img, "AUCUN CONTRAT PRO", (W / 2, 520), 108, -5, kc + 0.2, RED2)
    return dict(hit=hit, shake=hit * 0.8)

def s_doute(img, d, tg, k):
    kc = kM(tg, "crampons"); img.paste(BED_D); rainfall(ImageDraw.Draw(img), tg, 0.4); _H(img, "doute", k, tg); topsh(img); d = ImageDraw.Draw(img); hit = 0.0
    TX(d, 290, "BEAUCOUP AURAIENT…", 92, WHITE, k)
    if kc > -0.2: hit = stamp(img, "RANGÉ LES CRAMPONS", (W / 2, 450), 110, -4, kc + 0.2, ICE)
    return dict(hit=hit * 0.6)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); kr = kM(tg, "ailleurs"); c = (W / 2, 700); r = eout(max(0, kr) / 0.6) * 2400 if kr > 0 else 0
    img.paste(reveal(KD_ARR, KG_ARR, c, r)); rays(img, min(1, max(0, kr) / 0.4))
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.1, 1.5); burst(ImageDraw.Draw(img), c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    if kr > 0: tunnel(img, tg, max(0, 1 - kr / 1.1)); stars_crowd(img, tg)
    _H(img, "cri", k, tg); topsh(img, 0.7); d = ImageDraw.Draw(img); hit = max(0, 1 - kk / 0.3) if kk > 0 else 0; e = eout(kk / 0.15) if kk > 0 else 0
    x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr) / 0.15)); a_, a2_, b_ = "ALORS IL VA", "LE PROUVER", "AILLEURS !"; f1 = fit(a2_, 130, 900); f2 = pop(kr, fit(b_, 190, 900), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0); st = 9 if cc == WHITE else 0
        if kb_ > 0: text(d, (x1 + o, 290), a_, f1, cc, BOLD, stroke=st, scol=BG)
        if kM(tg, "ailleurs") > -0.35: text(d, (x2 - o, 415), a2_, f1, cc, BOLD, stroke=st, scol=BG)
        if kr > 0: text(d, (x2 - o, 580), b_, f2, cc if cc != WHITE else GOLD, BOLD, stroke=st, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_groningue(img, d, tg, k):
    kl = kM(tg, "libre"); kn = kM(tg, "nord"); kg = kM(tg, "gron"); img.paste(POL if kg <= 0 else POL_G); d = ImageDraw.Draw(img)
    for x, s in ((140, 0.9), (330, 0.55), (820, 0.75), (980, 0.5)): windmill(d, x, HOR - 6, s, tg)
    railtrain(img, tg, k); _H(img, "groningue", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); badge(d, W / 2, 225, "2010", kM(tg, "a2010") + 0.2, GOLD, 92); hit = 0.0
    if kn <= -0.1:
        if kl > -0.2: hit = stamp(img, "IL PART LIBRE", (W / 2, 420), 128, -4, kl + 0.2, NE2)
    elif kg <= -0.1: TX(d, 400, "TOUT AU NORD DU PAYS", 86, WHITE, kn + 0.1)
    else: hit = stamp(img, "GRONINGUE", (W / 2, 420), 150, -4, kg + 0.1, GOLD)
    return dict(hit=hit * 0.7)

def duo(img, tg, kc, ka):
    for x, s_, kk, col in ((300, "LÂCHE", kc, ICE), (780, "PROUVE", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 218 * p, 88 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(96 * p), 380 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "lache1"); ka = kM(tg, "prouve1"); ke = kM(tg, "ecris"); hit = 0.0; img.paste(G1_D if ka <= 0 else G2_G); _H(img, "choix", k, tg)
    topsh(img, 0.9); duo(img, tg, kc, ka); d = ImageDraw.Draw(img); text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG); kq = kM(tg, "doute1")
    if kq > -0.4: TX(d, 410, "QUAND ON DOUTE DE TOI…", 76, WHITE, kq + 0.4)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_ecosse(img, d, tg, k):
    ke = kM(tg, "ecosse"); ka = kM(tg, "angl") + 0.2; k18 = kM(tg, "a2018"); kc = kM(tg, "cher"); hit = 0.0
    if k18 <= 0:
        if ka <= 0: img.paste(GLEN); _H(img, "ecosse", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); hit = stamp(img, "IL PROUVE", (W / 2, 300), 140, -4, k + 0.1, GOLD); TX(d, 460, "L'ÉCOSSE…", 100, WHITE, ke + 0.2); return dict(hit=hit * 0.6)
        img.paste(DOCK); _H(img, "ecosse", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 300, "PUIS L'ANGLETERRE", 100, WHITE, ka); return dict(hit=0.0)
    img.paste(G3_G); stars_crowd(img, tg, 4, "wave"); _H(img, "ecosse", k, tg, ball_=True); topsh(img, 0.85); d = ImageDraw.Draw(img); badge(d, W / 2, 225, "2018", k18 + 0.2, GOLD, 92)
    if kc > -0.3: hit = stamp(img, "LE DÉFENSEUR", (W / 2, 400), 120, -4, kc + 0.3, GOLD); TX(ImageDraw.Draw(img), 545, "LE PLUS CHER DU MONDE", 82, WHITE, kc + 0.1)
    if kM(tg, "epoque") > 0: TX(ImageDraw.Draw(img), 640, "(À L'ÉPOQUE)", 56, AMBER, kM(tg, "epoque"))
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_europe(img, d, tg, k):
    ks = kM(tg, "souleve"); kd = kM(tg, "deux"); hit = 0.0; img.paste(G3_G)
    if ks > 0: fireworks(ImageDraw.Draw(img), tg, 1.0)
    stars_crowd(img, tg, 6); _H(img, "europe", k, tg, item="cup" if ks > 0 else None); confetti(ImageDraw.Draw(img), max(0, ks) * 0.4, 1.0); topsh(img, 0.85); d = ImageDraw.Draw(img); badge(d, W / 2, 225, "2019", k + 0.2, GOLD, 92)
    if kd <= -0.3:
        if ks > -0.3: hit = stamp(img, "LA PLUS GRANDE", (W / 2, 400), 118, -4, ks + 0.3, GOLD); TX(ImageDraw.Draw(img), 540, "COUPE D'EUROPE", 96, WHITE, kM(tg, "coupe") + 0.1)
    else: hit = stamp(img, "2e", (W / 2, 400), 190, -4, kd + 0.3, NE2); TX(ImageDraw.Draw(img), 560, "MEILLEUR JOUEUR DE LA PLANÈTE", 66, WHITE, kd)
    return dict(hit=hit, shake=hit * 0.6, flash=0.5 * max(0, 1 - ks / 0.2) if ks > 0 else 0)

def s_capitaine(img, d, tg, k):
    kc = kM(tg, "capitaine"); kh = kM(tg, "champion"); img.paste(STAD); stars_crowd(img, tg, 6); hit = 0.0
    J = _H(img, "capitaine", k, tg)
    if kc > -0.3:
        s = 1.0; ex, ey = (J["handL"][0] * 0.5 + J["handR"][0] * 0.5, J["handL"][1] * 0.5 + J["handR"][1] * 0.5) if False else (C + 120, 820)
        rr = 110 * eout(min(1, (kc + 0.3) / 0.3)); _glow(img, (C - rr, 640 - rr, C + rr, 640 + rr), GOLD, 170, 30); d = ImageDraw.Draw(img); d.ellipse((C - rr, 640 - rr, C + rr, 640 + rr), fill=GOLD, outline=NWH, width=6)
        if rr > 40: text(d, (C, 640), "C", int(rr * 1.3), BG, BOLD)
    topsh(img, 0.85); d = ImageDraw.Draw(img); badge(d, W / 2, 225, "2025", k + 0.2, GOLD, 92)
    if kh > -0.3: hit = stamp(img, "CHAMPION D'ANGLETERRE", (W / 2, 390), 96, -4, kh + 0.3, GOLD)
    if kc > -0.2: TX(ImageDraw.Draw(img), 520, "COMME CAPITAINE", 92, WHITE, kc + 0.2)
    return dict(hit=hit * 0.8, shake=hit * 0.5)

def s_legende(img, d, tg, k):
    ka = kM(tg, "aucune") + 0.3; hit = 0.0
    if ka <= 0:
        img.paste(KIT_D); _H(img, "legende", k, tg); _sink(img, k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 270, "LE PLONGEUR QUI AVAIT", 82, WHITE, k + 0.1); TX(d, 400, "« TROP DE LIMITES »…", 96, RED2, kM(tg, "lim3") + 0.4); return dict(hit=0.0)
    img.paste(STAD); stars_crowd(img, tg); rays(img, min(1, ka / 0.4) * 0.6); _H(img, "legende", k, tg); confetti(ImageDraw.Draw(img), ka * 0.4, 1.0)
    topsh(img, 0.85); d = ImageDraw.Draw(img); strike_text(d, 215, "TROP DE LIMITES", 92, ka)
    hit = stamp(img, "N'EN A PLUS AUCUNE", (W / 2, 380), 112, -4, ka, GOLD)
    return dict(hit=hit, shake=hit * 0.5, flash=0.5 * max(0, 1 - ka / 0.2))

def s_question(img, d, tg, k):
    img.paste(G1_D); dim(img, 0.4); MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0); gx, gy = proj(C + 330, 1.5); PIC(img, gx, gy, HREF / 1.5, 180, "fist", 0, tg)
    return dict(hit=0.0)

SCENES.clear()
SCENES.update({"hook": s_hook, "abonne": s_abonne, "intro": s_intro, "enfance": s_enfance, "formation": s_formation, "croissance": s_croissance, "refus": s_refus, "doute": s_doute, "cri": s_cri,
               "groningue": s_groningue, "choix": s_choix, "ecosse": s_ecosse, "europe": s_europe, "capitaine": s_capitaine, "legende": s_legende, "question": s_question, "logo": s_logo})

def _CAMF41(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1)); dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "cri":
        kb = max(0.0, tg - M("ailleurs", 99)); orb = math.sin(min(1, kb / 1.2) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    T_ = {"hook": (1.14, 1.05, 40, -30, 0.05, -0.05, -0.03), "intro": (1.06, 1.18, 60, -60, -0.1, 0.08, 0.05), "enfance": (1.04, 1.16, 60, -50, 0.08, -0.07, 0.03), "formation": (1.04, 1.14, 50, -50, -0.06, 0.06, 0.02),
          "croissance": (1.04, 1.12, -30, 30, 0.05, -0.05, -0.03), "refus": (1.04, 1.12, 50, -40, 0.07, -0.05, 0.04), "doute": (1.24, 1.1, 60, -40, -0.07, 0.05, -0.04), "groningue": (1.04, 1.12, 40, -40, -0.07, 0.07, 0.03),
          "ecosse": (1.1, 1.04, -30, 30, 0.06, -0.06, 0.03), "europe": (1.16, 1.02, 0, 0, -0.08, 0.08, 0.06), "capitaine": (1.04, 1.12, 30, -30, 0.05, -0.05, 0.02), "legende": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.02),
          "choix": (1.04, 1.12, 0, 0, -0.04, 0.05, 0.02), "abonne": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.0)}
    if typ not in T_: return None
    z0, z1, x0, x1, y0, y1, p = T_[typ]
    return (lerp(z0, z1, u), lerp(x0, x1, u) + hh[0], hh[1], lerp(y0, y1, u), p, 0.0)
def CAMF(typ, k, tg): return _follow(typ, k, _CAMF41(typ, k, tg))




# =============================================================== ép. 42 (22/12/2026) — Stephen Curry « Trop petit ? »
# STYLE DÉFINITIF (néon + pictogramme 3D). NOUVEAU : TIR EN SUSPENSION complet (pose « jshot » : flexion, saut, déclenchement au-dessus de la tête, retombée)
# et ancien tir « lowshot » poussé depuis la poitrine, DRIBBLE (« dribble », ballon qui rebondit sous la main), ballon qui vole en cloche jusqu'au panier
# (panier réussi : filet qui s'illumine ; raté : rebond sur l'arceau), salle de lycée et grande salle en fil de fer (lignes du terrain, raquette, ligne à 3 points,
# panneau + arceau, tribunes), Charlotte (tours), campus + grille lumineuse qui se ferme, compteur de paniers à 3 points, 4 coupes + médaille.
# Aucun logo, nom d'équipe, de ligue, de marque ni numéro de maillot à l'écran.
_pose41 = _pose
def _shot(P, u, arm_peak=172, elb_rel=8, jump=0.09):
    if u < 0.3:
        a = ease(u / 0.3); P.update(tR=lerp(0, 38, a), tL=lerp(0, 38, a), fR=lerp(4, 72, a), fL=lerp(4, 72, a), aR=lerp(40, 118, a), eR=lerp(80, 112, a),
                                   aL=lerp(40, 108, a), eL=lerp(80, 100, a), bob=-0.07 * a, lean=8 * a)
    elif u < 0.5:
        a = ease((u - 0.3) / 0.2); P.update(tR=lerp(38, -4, a), tL=lerp(38, 6, a), fR=lerp(72, 10, a), fL=lerp(72, 18, a), aR=lerp(118, arm_peak, a), eR=lerp(112, elb_rel, a),
                                           aL=lerp(108, arm_peak - 22, a), eL=lerp(100, 40, a), bob=lerp(-0.07, jump, a), lean=lerp(8, -4, a))
    else:
        a = ease((u - 0.5) / 0.5); P.update(tR=lerp(-4, 0, a), tL=lerp(6, 0, a), fR=lerp(10, 4, a), fL=lerp(18, 4, a), aR=lerp(arm_peak, 25, a * a), eR=lerp(elb_rel, 20, a),
                                           aL=lerp(arm_peak - 22, 10, a), eL=lerp(40, 10, a), bob=jump * (1 - a) ** 1.5, lean=-4 * (1 - a))
    return P
SHOT_T = 1.6
def _pose(act, ph, tg):
    if act == "jshot": return _shot(_pose41("idle", 0, tg), (tg % SHOT_T) / SHOT_T)
    if act == "lowshot": return _shot(_pose41("idle", 0, tg), (tg % SHOT_T) / SHOT_T, arm_peak=100, elb_rel=12, jump=0.02)
    if act == "dribble":
        P = _pose41("walk", ph, tg) if ph > 0.01 else _pose41("idle", 0, tg); s = math.sin(tg * 9)
        P.update(aR=34, eR=42 + 26 * s, sR=14, lean=max(P.get("lean", 0), 10)); return P
    return _pose41(act, ph, tg)

def series_banner(d, tg):
    if tg > 3.75 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 3.4) / 0.35); y = -150 + 275 * e - 300 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 42", 40, GOLD, MONO)

# ---------------------------------------------------------------- terrain + panier
ZB = 3.3                                   # profondeur du panier
RIM_H = 915                                # hauteur de l'arceau (px à z = 1)
def _w(x, z, h): p = proj(x, z); return (p[0], p[1] - h / z)
def RIM(): return _w(C, ZB, RIM_H)

def hoop(d, col=NWH, a=255, glow_net=0.0):
    rx, ry = RIM(); bw, bh = 105, 64
    pole_b = _w(C, ZB + 0.25, 0); d.line((pole_b, _w(C, ZB + 0.25, RIM_H + 180)), fill=NE + (a,), width=6)
    d.rectangle((rx - bw, ry - bh - 40, rx + bw, ry + 12), fill=(6, 5, 6, a), outline=col + (a,), width=5)
    d.rectangle((rx - 34, ry - 50, rx + 34, ry - 4), outline=NE2 + (a,), width=4)
    for i in range(7):                         # filet
        x0 = rx - 34 + i * 68 / 6; x1 = rx - 20 + i * 40 / 6
        d.line((x0, ry, x1, ry + 46), fill=(NE2 if glow_net > 0 else NWH) + (int(a * (0.6 + 0.4 * glow_net)),), width=2)
    for j in (16, 32): d.line((rx - 30 + j * 0.3, ry + j, rx + 30 - j * 0.3, ry + j), fill=NWH + (int(a * 0.6),), width=2)
    d.ellipse((rx - 38, ry - 9, rx + 38, ry + 9), outline=NE + (a,), width=5)

def n_court(kind="gym", gold=False, dark=False):
    """salle de basket en fil de fer : lignes du terrain en perspective, raquette, ligne à 3 points, panneau + arceau, tribunes (lycée) ou grande salle"""
    img, L = _nbase(0.45); d = ImageDraw.Draw(L)
    big = kind == "arena"
    for t_ in range(4 if big else 2):
        y = HOR - 70 - 62 * t_; d.line((0, y, W, y), fill=NE + (190,), width=3)
    r = np.random.default_rng(42 if big else 7)
    for _ in range(520 if big else 90):
        x, y = r.uniform(0, W), HOR - r.uniform(40, 300 if big else 160); d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(NWH if r.random() < 0.6 else NE2) + (200,))
    # lignes du terrain
    for x in (C - 1500, C + 1500): d.line((proj(x, 0.75), proj(x, ZB + 0.3)), fill=NWH + (220,), width=4)
    d.line((proj(C - 1500, ZB + 0.3), proj(C + 1500, ZB + 0.3)), fill=NWH + (230,), width=5)
    d.line((proj(C - 400, ZB + 0.3), proj(C - 400, 2.25), proj(C + 400, 2.25), proj(C + 400, ZB + 0.3)), fill=NE2 + (240,), width=5)
    d.line([proj(C + 400 * math.cos(a), 2.25 - 0.35 * math.sin(a)) for a in np.linspace(0, math.pi, 30)], fill=NE2 + (220,), width=4)
    d.line([proj(C + 2050 * math.sin(a), ZB - 1.95 * math.cos(a)) for a in np.linspace(-1.35, 1.35, 60)], fill=NE + (255,), width=6)
    if big:
        cx, cy = W / 2, 190; d.rectangle((cx - 170, cy - 90, cx + 170, cy + 90), fill=(6, 5, 6, 255), outline=NE2 + (255,), width=6)
        for sx in (-1, 1): d.line((cx + sx * 120, 0, cx + sx * 120, cy - 90), fill=NE + (200,), width=3)
        d.rectangle((cx - 140, cy - 60, cx + 140, cy + 60), outline=NE + (200,), width=3)
    hoop(d)
    img = _nfin(img, L)
    if big:
        for x in (140, 400, 680, 940): _glow(img, (x - 80, 300, x + 80, 380), (255, 245, 220), 150, 20)
    if gold: _glow(img, (0, 0, W, H), NE, 46, 80)
    if dark: dim(img, 0.45, (0, 0, 0))
    return img

def n_charlotte(night=True):
    """grande ville du sud-est américain : tours de bureaux (une tour à couronne générique), arbres, avenue"""
    img, L = _nbase(0.7); d = ImageDraw.Draw(L)
    towers = ((90, 120, 380), (230, 110, 470), (370, 90, 300), (470, 130, 640), (640, 100, 420), (760, 120, 520), (900, 110, 340), (1000, 80, 260))
    for i, (x, w_, h_) in enumerate(towers):
        d.rectangle((x - w_ / 2, HOR - h_, x + w_ / 2, HOR - 30), fill=(6, 5, 6, 255), outline=(NE if i % 2 else NE2) + (255,), width=4)
        for yy in range(int(HOR - h_ + 26), int(HOR - 50), 38):
            for xx in np.arange(x - w_ / 2 + 14, x + w_ / 2 - 14, 24):
                if (int(xx) * 7 + yy) % 5: d.rectangle((xx, yy, xx + 10, yy + 16), fill=(255, 214, 130, 170))
    x, h_ = 470, 640
    for j in range(5): d.arc((x - 50 + j * 4, HOR - h_ - 70 + j * 10, x + 50 - j * 4, HOR - h_ + 30), 180, 360, fill=NWH + (230,), width=3)
    d.line((x, HOR - h_ - 70, x, HOR - h_ - 130), fill=NWH + (230,), width=4)
    for tx_ in (40, 180, 900, 1040):
        d.line((tx_, HOR + 20, tx_, HOR - 90), fill=NE + (255,), width=8); d.ellipse((tx_ - 70, HOR - 210, tx_ + 70, HOR - 70), fill=(6, 5, 5, 255), outline=NE2 + (230,), width=5)
    for x in (C - 260, C + 260): d.line((proj(x, 0.7), proj(x, 40)), fill=NWH + (200,), width=4)
    img = _nfin(img, L)
    if not night: _glow(img, (0, HOR - 300, W, HOR + 60), NE, 80, 80)
    return img

def gate_n(img, k):
    """grille lumineuse orange qui se ferme au premier plan"""
    if k <= 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); u = eout(min(1, k))
    for side in (-1, 1):
        a, b = (W / 2 + (W / 2) * (1 - u), W + 20) if side > 0 else (-20, W / 2 - (W / 2) * (1 - u))
        d.rectangle((a, 1150, b, 1166), fill=NE + (255,)); d.rectangle((a, 1760, b, 1776), fill=NE + (255,)); xx = a + 10
        while xx < b:
            d.line((xx, 1080, xx, 1920), fill=NE2 + (255,), width=9); d.polygon([(xx - 14, 1090), (xx, 1046), (xx + 14, 1090)], fill=NE2 + (255,)); xx += 72
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(10))); img.alpha_composite(L)

# ---------------------------------------------------------------- héros + ballon
def _H(img, typ, k, tg, item=None, hs=1.0, shot=None, dribble=False):
    """shot = 'in' (panier), 'out' (rebond sur l'arceau) ou None ; ballon dessiné AVANT topsh() pour suivre la caméra"""
    xw, z, th, act, ph = track(k, CHAR[typ](k)); gx, gy = proj(xw, z); hpx = HREF * hs / z
    J = PIC(img, gx, gy, hpx, th, act, ph, tg, skirt=False); d = ImageDraw.Draw(img); s = hpx / 560; br = 0.06 * hpx
    if item == "cup": _TR2(d, (J["handR"][0] + J["handL"][0]) / 2, min(J["handR"][1], J["handL"][1]) - 40 * s, 0.75 * s, GOLD)
    if dribble and act in ("dribble",):
        hx_, hy_ = J["handR"][:2]; q = abs(math.sin(tg * 4.5)); by = lerp(hy_ + br, gy - br, q)
        ball(d, hx_ + 6 * s, by, br, NE2, tg * 6, None)
    if shot and act in ("jshot", "lowshot"):
        u = (tg % SHOT_T) / SHOT_T; hx_, hy_ = J["handR"][:2]
        if u < 0.5: ball(d, hx_, hy_ - br * 0.8, br, NE2, 0, None)
        else:
            v = min(1.0, (u - 0.5) / 0.38); x0, y0 = gx + 10 * s, gy - hpx * 1.22; rx, ry = RIM()
            if shot == "out": rx += 10
            if v < 1.0 or shot == "in":
                bx = lerp(x0, rx, v); by = lerp(y0, ry - 10, v) - (380 + 0.3 * abs(y0 - ry)) * 4 * v * (1 - v); rr_ = lerp(br, max(10, br * 0.45), v)
                if v >= 1.0:   # traverse le filet
                    w_ = (u - 0.88) / 0.12; bx, by = rx, ry + 60 * w_; rr_ = max(10, br * 0.45)
                    _glow(img, (rx - 60, ry - 20, rx + 60, ry + 70), NE2, int(200 * (1 - w_)), 16); d = ImageDraw.Draw(img)
                ball(d, bx, by, rr_, NE2, tg * 8, None)
            else:
                w_ = (u - 0.88) / 0.12; ball(d, rx + 40 + 160 * w_, ry - 30 * math.sin(w_ * math.pi) + 120 * w_ * w_, max(10, br * 0.45), NE2, tg * 8, None)
    return J

def miss_marks(img, n):
    d = ImageDraw.Draw(img)
    for i in range(int(n)):
        x = 150 + (i % 6) * 156; y = 1000 + (i // 6) * 110; d.line((x - 34, y - 34, x + 34, y + 34), fill=RED2, width=12); d.line((x - 34, y + 34, x + 34, y - 34), fill=RED2, width=12)

# ---------------------------------------------------------------- décors
GYM = n_court("gym"); GYM_D = n_court("gym", dark=True); ARENA = n_court("arena"); ARENA_G = n_court("arena", gold=True); ARENA_D = n_court("arena", dark=True)
CLT = n_charlotte(); CAMP = n_campus(); CAMP_D = n_campus(True)
GD_ARR = np.asarray(GYM_D.convert("RGB")).astype(np.float32); AG_ARR = np.asarray(ARENA_G.convert("RGB")).astype(np.float32)

# ---------------------------------------------------------------- trajectoires
def ch_hook(k):
    a = RM("auj", "hook")
    if k < a: return [(0, C, 1.55, "sad_stand", 180), (30, C, 1.55, "sad_stand", 180)]
    return [(a, C - 120, 1.7, "jshot", 0), (a + 30, C - 120, 1.7, "jshot", 0)]
def ch_abonne(k): return [(0, C - 760, 1.25, None, 90), (2.2, C - 300, 1.25, "walk", None), (2.4, C - 300, 1.25, "point", 120), (9, C - 300, 1.25, "point", 120)]
def ch_intro(k): return [(0, C - 560, 2.6, None, 120), (2.2, C, 1.5, "dribble", None), (2.3, C, 1.5, "dribble", 180), (30, C, 1.5, "dribble", 180)]
def ch_enf(k): return [(0, C - 620, 2.4, None, 120), (3.2, C + 60, 1.6, "dribble", None), (3.3, C + 60, 1.6, "dribble", 180), (30, C + 60, 1.6, "dribble", 180)]
def ch_lyc(k): return [(0, C - 40, 1.5, "idle", 180), (30, C - 40, 1.5, "idle", 180)]
def ch_tir(k): return [(0, C - 100, 1.75, "lowshot", 0), (30, C - 100, 1.75, "lowshot", 0)]
def ch_sem(k):
    s_ = RM("selon", "semaines")
    if k < s_: return [(0, C + 120, 1.8, "jshot", 0), (30, C + 120, 1.8, "jshot", 0)]
    return [(s_, C + 120, 1.6, "sad", 160), (s_ + 30, C + 120, 1.6, "sad", 160)]
def ch_refus(k): return [(0, C - 500, 2.6, None, 60), (2.8, C, 1.7, "walk", None), (3.0, C, 1.7, "sad_stand", 0), (30, C, 1.7, "sad_stand", 0)]
def ch_doute(k): return [(0, C - 150, 1.35, "sad", 90), (30, C - 150, 1.35, "sad", 90)]
def ch_cri(k):
    p = RM("monde", "cri"); b = K["boom"] - SC["cri"]
    return [(0, C, 1.6, "sad", 180), (max(0.05, b), C, 1.6, "sad", 180), (b + 0.12, C, 1.6, "fist", 180), (p, C, 1.6, "fist", 180), (p + 0.2, C - 60, 1.7, "jshot", 0), (p + 30, C - 60, 1.7, "jshot", 0)]
def ch_dav(k): return [(0, C - 520, 1.5, None, 60), (3.0, C + 80, 2.4, "dribble", None), (30, C + 240, 4.5, "dribble", None)]
def ch_choix(k):
    c = RM("recule1", "choix"); a = RM("tire1", "choix")
    return [(0, C, 2.6, None, 180), (max(0.4, c - 0.3), C, 1.6, "walk", None), (c, C - 190, 1.5, "walk", None), (c + 0.1, C - 190, 1.5, "sad_stand", 200),
            (a - 0.4, C - 190, 1.5, "sad_stand", 200), (a, C + 190, 1.5, "run", None), (a + 0.1, C + 190, 1.5, "jshot", 0), (30, C + 190, 1.5, "jshot", 0)]
def ch_2008(k): return [(0, C - 200, 1.6, "jshot", 0), (30, C - 200, 1.6, "jshot", 0)]
def ch_champ(k):
    c = RM("champion", "champion")
    return [(0, C, 2.2, None, 180), (max(0.3, c - 0.2), C, 1.45, "run", None), (c, C, 1.45, "raise", 180), (30, C, 1.45, "raise", 180)]
def ch_mvp(k): return [(0, C - 500, 2.0, None, 110), (1.6, C, 1.45, "walk", None), (1.7, C, 1.45, "fist", 180), (30, C, 1.45, "fist", 180)]
def ch_rec(k): return [(0, C + 160, 1.7, "jshot", 0), (30, C + 160, 1.7, "jshot", 0)]
def ch_titres(k): return [(0, C, 1.55, "raise", 180), (30, C, 1.55, "raise", 180)]
def ch_leg(k):
    a = RM("devenu", "legende") - 0.3
    if k < a: return [(0, C, 1.55, "sad_stand", 180), (30, C, 1.55, "sad_stand", 180)]
    return [(a, C - 80, 1.6, "jshot", 0), (a + 30, C - 80, 1.6, "jshot", 0)]
CHAR.clear()
CHAR.update({"hook": ch_hook, "abonne": ch_abonne, "intro": ch_intro, "enfance": ch_enf, "lycee": ch_lyc, "tir": ch_tir, "semaines": ch_sem, "refus": ch_refus, "doute": ch_doute,
             "cri": ch_cri, "davidson": ch_dav, "choix": ch_choix, "saison2008": ch_2008, "champion": ch_champ, "mvp": ch_mvp, "record": ch_rec, "titres": ch_titres, "legende": ch_leg})

def tall_mates(img, tg, act="idle", hs=1.28):
    for i, (x, z) in enumerate(((C - 330, 1.75), (C + 330, 1.75), (C - 620, 2.2), (C + 620, 2.2))): MAN(img, x, z, 180 + (25 if x < C else -25), act if i < 2 else "idle", tg + i * 0.3, hs)

# ---------------------------------------------------------------- scènes
def s_hook(img, d, tg, k):
    ka = kM(tg, "auj"); kl = kM(tg, "lui0"); km = kM(tg, "maigre"); hit = 0.0
    if ka <= 0:
        img.paste(GYM if kl <= 0 else GYM_D); tall_mates(img, tg); _H(img, "hook", k, tg, hs=0.82)
        topsh(img); d = ImageDraw.Draw(img); series_banner(d, tg); sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
        if kl <= 0:
            text(d, (W / 2, 360), "TROP", fit("TROP", int(150 * sc), 900), WHITE, BOLD, stroke=10, scol=BG)
            text(d, (W / 2, 530), "PETIT ?", fit("PETIT ?", int(190 * sc), 900), ORANGE, BOLD, stroke=10, scol=BG)
        elif km <= -0.1:
            TX(d, 310, "LES GRANDES UNIVERSITÉS", 80, WHITE, kl); hit = stamp(img, "N'EN VEULENT PAS", (W / 2, 450), 120, -4, kM(tg, "univ0") + 0.2, RED2)
        else:
            TX(d, 310, "TROP MAIGRE,", 110, WHITE, km + 0.1); hit = stamp(img, "TROP FRÊLE", (W / 2, 470), 150, -5, kM(tg, "frele") + 0.2, RED2)
        return dict(hit=max(hit, max(0, 1 - tg / 0.25)), shake=hit * 0.7)
    img.paste(ARENA_G); stars_crowd(img, tg, 4, "wave"); _H(img, "hook", k, tg, shot="in"); confetti(ImageDraw.Draw(img), ka * 0.4, 0.8)
    topsh(img, 0.8); d = ImageDraw.Draw(img); TX(d, 270, "AUJOURD'HUI…", 110, WHITE, ka); kt = kM(tg, "tireur0")
    if kt > -0.6: hit = stamp(img, "LE MEILLEUR TIREUR", (W / 2, 430), 112, -4, kt + 0.6, GOLD); TX(ImageDraw.Draw(img), 580, "DE L'HISTOIRE DU BASKET", 80, WHITE, kM(tg, "basket0") + 0.3)
    return dict(hit=hit, flash=0.5 * max(0, 1 - ka / 0.25))

def s_abonne(img, d, tg, k):
    img.paste(GYM_D); dim(img, 0.3); hit = 0.0; _H(img, "abonne", k, tg); topsh(img, 0.6); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8); bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 320 - bh / 2, W / 2 + bw / 2, 320 + bh / 2), int(40 * sc), fill=RED); text(d, (W / 2 - bw / 2 + 90 * sc, 320), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 320), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 500, "DEMAIN · ÉPISODE 43", 74, GOLD, kd); kc = kM(tg, "fille"); kx = kM(tg, "terrains"); kch = kM(tg, "devenue"); s1, s1b, s2 = "LA FILLE QUI S'ENTRAÎNAIT", "SUR DES TERRAINS ABÎMÉS…", "DEVENUE UNE LÉGENDE DU TENNIS"
        if kc > 0: text(d, (W / 2, 598), typew(s1, kc, 26), fit(s1, 74, 900), WHITE, BOLD, stroke=6, scol=BG)
        if kx > -0.4: text(d, (W / 2, 690), typew(s1b, kx + 0.4, 30), fit(s1b, 78, 900), WHITE, BOLD, stroke=6, scol=BG)
        if kch > 0: text(d, (W / 2, 784), typew(s2, kch, 34), fit(s2, 66, 900), GOLD, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

def s_intro(img, d, tg, k):
    img.paste(GYM); _H(img, "intro", k, tg, dribble=True); topsh(img, 0.85); d = ImageDraw.Draw(img); kh = kM(tg, "hist")
    TX(d, 300, "ILS ONT FAILLI ABANDONNER", 74, WHITE, k); TX(d, 420, "ÉPISODE 42", 110, GOLD, kM(tg, "ep")); TX(d, 560, "L'HISTOIRE VRAIE", 90, WHITE, kh)
    TX(d, 670, "DU GARÇON « TROP PETIT »", 72, AMBER, kh - 0.3); TX(d, 752, "DEVENU LE PLUS GRAND TIREUR", 60, AMBER, kh - 0.5)
    return dict(hit=0.0)

def s_enfance(img, d, tg, k):
    img.paste(CLT); _H(img, "enfance", k, tg, hs=0.9, dribble=True); topsh(img, 0.85); d = ImageDraw.Draw(img)
    hit = stamp(img, "CHARLOTTE", (W / 2, 290), 150, -4, kM(tg, "charlotte") + 0.3, GOLD); TX(ImageDraw.Draw(img), 440, "ÉTATS-UNIS", 90, WHITE, kM(tg, "usa") + 0.2)
    return dict(hit=hit * 0.5)

def s_lycee(img, d, tg, k):
    k1 = kM(tg, "m173"); kg = kM(tg, "kg"); img.paste(GYM); tall_mates(img, tg); d = ImageDraw.Draw(img)
    gx, gy = proj(C + 200, 1.5); hp = HREF / 1.5
    d.rectangle((gx - 10, gy - hp * 1.3, gx + 10, gy), fill=(14, 12, 12), outline=NWH, width=3)
    for i in range(27): yy = gy - i * hp * 1.3 / 26; d.line((gx - (34 if i % 5 == 0 else 20), yy, gx - 10, yy), fill=NWH, width=2)
    ty = gy - hp * 0.82; d.line((gx - 300, ty, gx + 30, ty), fill=GOLD if k1 > 0 else NE2, width=6)
    _H(img, "lycee", k, tg, hs=0.82); topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 290, "AU LYCÉE", 110, WHITE, k + 0.1); hit = 0.0
    if k1 > -0.1: hit = stamp(img, "1,73 M", (W / 2, 410), 160, -4, k1 + 0.1, GOLD)
    if kg > -0.2: TX(ImageDraw.Draw(img), 560, "MOINS DE 60 KG", 96, ICE, kg + 0.2)
    return dict(hit=hit * 0.8, shake=hit * 0.3)

def s_tir(img, d, tg, k):
    kb = kM(tg, "bas"); kr = kM(tg, "reprendre"); img.paste(GYM); hit = 0.0
    MAN(img, C + 430, 1.8, 225, "point" if kr > -0.6 else "idle", tg, 1.0); _H(img, "tir", k, tg, shot="out"); topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 250, "SON TIR PART", 96, WHITE, k + 0.1); TX(d, 360, "DE TROP BAS", 110, ICE, kb + 0.2)
    if kr > -0.3: TX(d, 490, "SON PÈRE :", 76, AMBER, kM(tg, "pere1") + 0.1); hit = stamp(img, "TOUT REPRENDRE", (W / 2, 620), 120, -4, kr + 0.3, NE2)
    return dict(hit=hit * 0.7)

def s_semaines(img, d, tg, k):
    ks = kM(tg, "selon"); kl = kM(tg, "loin"); hit = 0.0
    if ks <= 0:
        img.paste(GYM); _H(img, "semaines", k, tg, shot="out"); miss_marks(img, min(12, max(0, k) / 0.35)); topsh(img, 0.85); d = ImageDraw.Draw(img)
        TX(d, 260, "PENDANT DES SEMAINES…", 88, WHITE, kM(tg, "semaines") + 0.2)
        if kl > -0.3: hit = stamp(img, "PLUS RIEN DE LOIN", (W / 2, 420), 116, -4, kl + 0.3, RED2)
        return dict(hit=hit * 0.6)
    img.paste(GYM_D); rainfall(ImageDraw.Draw(img), tg, 0.25); _H(img, "semaines", k, tg); topsh(img, 0.9); d = ImageDraw.Draw(img)
    TX(d, 260, "SELON SON PÈRE…", 90, AMBER, ks + 0.1); ka = kM(tg, "arreter")
    if ka > -0.4: hit = stamp(img, "IL A FAILLI TOUT ARRÊTER", (W / 2, 420), 100, -4, ka + 0.4, ICE)
    return dict(hit=hit * 0.6)

def s_refus(img, d, tg, k):
    kc = kM(tg, "celle"); kb = kM(tg, "bourse"); img.paste(CAMP if kc <= 0 else CAMP_D); hit = 0.0; _H(img, "refus", k, tg); gate_n(img, kM(tg, "univ2") + 0.2)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    if kc <= -0.1:
        TX(d, 260, "LES GRANDES UNIVERSITÉS", 80, WHITE, k + 0.1); hit = stamp(img, "NE VEULENT PAS DE LUI", (W / 2, 410), 100, -4, kM(tg, "veulent") + 0.3, RED2)
    else:
        TX(d, 250, "CELLE OÙ A JOUÉ", 92, WHITE, kc + 0.1); TX(d, 350, "SON PÈRE…", 92, AMBER, kc - 0.1)
        if kb > -0.3: hit = stamp(img, "UNE PLACE SANS BOURSE", (W / 2, 500), 104, -5, kb + 0.3, RED2)
    return dict(hit=hit, shake=hit * 0.7)

def s_doute(img, d, tg, k):
    kc = kM(tg, "ballon"); img.paste(GYM_D); d = ImageDraw.Draw(img); _H(img, "doute", k, tg)
    u = max(0, k) * 0.35; bx, bz = C + 150 + 650 * min(1, u), 1.45 + 0.9 * min(1, u); p = proj(bx, bz); ball(ImageDraw.Draw(img), p[0], p[1] - 34 / bz, 34 / bz * 1.4, NE2, tg * 3, None)
    topsh(img); d = ImageDraw.Draw(img); hit = 0.0; TX(d, 290, "BEAUCOUP AURAIENT…", 92, WHITE, k)
    if kc > -0.2: hit = stamp(img, "RANGÉ LE BALLON", (W / 2, 450), 120, -4, kc + 0.2, ICE)
    return dict(hit=hit * 0.6)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); kr = kM(tg, "monde"); c = (W / 2, 700); r = eout(max(0, kr) / 0.6) * 2400 if kr > 0 else 0
    img.paste(reveal(GD_ARR, AG_ARR, c, r)); rays(img, min(1, max(0, kr) / 0.4))
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.1, 1.5); burst(ImageDraw.Draw(img), c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    if kr > 0: tunnel(img, tg, max(0, 1 - kr / 1.1)); stars_crowd(img, tg)
    _H(img, "cri", k, tg, shot="in"); topsh(img, 0.7); d = ImageDraw.Draw(img); hit = max(0, 1 - kk / 0.3) if kk > 0 else 0; e = eout(kk / 0.15) if kk > 0 else 0
    x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr + 0.35) / 0.15)); a_, a2_, b_ = "ALORS IL VA", "TIRER PLUS QUE", "TOUT LE MONDE !"; f1 = fit(a2_, 120, 880); f2 = pop(kr, fit(b_, 150, 880), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0); st = 9 if cc == WHITE else 0
        if kb_ > 0: text(d, (x1 + o, 290), a_, f1, cc, BOLD, stroke=st, scol=BG)
        if kM(tg, "tirer") > 0: text(d, (x2 - o, 415), a2_, f1, cc, BOLD, stroke=st, scol=BG)
        if kr > 0: text(d, (x2 - o, 570), b_, f2, cc if cc != WHITE else GOLD, BOLD, stroke=st, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_davidson(img, d, tg, k):
    kd = kM(tg, "davidson"); img.paste(CAMP); _H(img, "davidson", k, tg, dribble=True); topsh(img, 0.85); d = ImageDraw.Draw(img); hit = 0.0
    TX(d, 260, "UNE PETITE UNIVERSITÉ", 86, WHITE, kM(tg, "petiteu") + 0.2)
    if kd > -0.2: hit = stamp(img, "IL Y VA", (W / 2, 420), 150, -4, kd + 0.2, GOLD)
    return dict(hit=hit * 0.7)

def duo(img, tg, kc, ka):
    for x, s_, kk, col in ((300, "RECULE", kc, ICE), (780, "TIRE", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 218 * p, 88 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(96 * p), 380 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "recule1"); ka = kM(tg, "tire1"); ke = kM(tg, "ecris"); hit = 0.0; img.paste(GYM_D if ka <= 0 else ARENA_G); _H(img, "choix", k, tg, shot="in" if ka > 0 else None)
    topsh(img, 0.9); duo(img, tg, kc, ka); d = ImageDraw.Draw(img); text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG); kq = kM(tg, "sous")
    if kq > -0.4: TX(d, 410, "QUAND ON TE SOUS-ESTIME…", 72, WHITE, kq + 0.4)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_saison2008(img, d, tg, k):
    k8 = kM(tg, "a2008"); kg = kM(tg, "grands"); kd = kM(tg, "deux"); img.paste(ARENA); fans(img, tg, "wave", 8); _H(img, "saison2008", k, tg, shot="in"); topsh(img, 0.85); d = ImageDraw.Draw(img); hit = 0.0
    if k8 <= -0.1: hit = stamp(img, "IL TIRE", (W / 2, 330), 160, -4, k + 0.1, GOLD); return dict(hit=hit * 0.6)
    badge(d, W / 2, 225, "2008", k8 + 0.2, GOLD, 92)
    if kd <= -0.2:
        TX(d, 400, "SA PETITE ÉQUIPE", 90, WHITE, kM(tg, "equipe") + 0.2)
        if kg > -0.3: hit = stamp(img, "BAT LES GRANDS", (W / 2, 540), 124, -4, kg + 0.3, GOLD)
    else:
        hit = stamp(img, "À 2 POINTS", (W / 2, 420), 150, -4, kd + 0.2, NE2); TX(ImageDraw.Draw(img), 570, "DU DERNIER CARRÉ DU PAYS", 74, WHITE, kM(tg, "carre") + 0.2)
    return dict(hit=hit * 0.7)

def s_champion(img, d, tg, k):
    kc = kM(tg, "champion"); ks = kM(tg, "saison"); img.paste(ARENA_G); hit = 0.0
    if kc > 0: fireworks(ImageDraw.Draw(img), tg, 1.0)
    stars_crowd(img, tg, 6); _H(img, "champion", k, tg, item="cup" if kc > 0 else None); confetti(ImageDraw.Draw(img), max(0, kc) * 0.4, 1.0); topsh(img, 0.85); d = ImageDraw.Draw(img); badge(d, W / 2, 225, "2015", k + 0.2, GOLD, 92)
    if kc > -0.3: hit = stamp(img, "CHAMPION", (W / 2, 400), 150, -4, kc + 0.3, GOLD)
    if ks > -0.4: TX(ImageDraw.Draw(img), 550, "+ MEILLEUR JOUEUR DE LA SAISON", 64, WHITE, ks + 0.4)
    return dict(hit=hit, shake=hit * 0.6, flash=0.5 * max(0, 1 - kc / 0.2) if kc > 0 else 0)

def s_mvp(img, d, tg, k):
    ku = kM(tg, "unan"); img.paste(ARENA); stars_crowd(img, tg, 6, "raise"); _H(img, "mvp", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); badge(d, W / 2, 225, "2016", k + 0.2, GOLD, 92); hit = 0.0
    TX(d, 390, "LE PREMIER ÉLU", 100, WHITE, kM(tg, "premier1") + 0.2)
    if ku > -0.3: hit = stamp(img, "À L'UNANIMITÉ", (W / 2, 530), 130, -4, ku + 0.3, GOLD); TX(ImageDraw.Draw(img), 670, "DE L'HISTOIRE", 76, AMBER, kM(tg, "hist2") + 0.2)
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_record(img, d, tg, k):
    k21 = kM(tg, "a2021"); kr = kM(tg, "record"); k25 = kM(tg, "a2025"); kq = kM(tg, "reussir"); img.paste(ARENA_D if kr <= 0 else ARENA_G); hit = 0.0
    if kr > 0: stars_crowd(img, tg, 4, "wave")
    _H(img, "record", k, tg, shot="in"); topsh(img, 0.85); d = ImageDraw.Draw(img)
    if k25 <= 0:
        badge(d, W / 2, 225, "2021", k21 + 0.2, GOLD, 92); v = int(lerp(2500, 2974, ease(max(0, k) / max(0.5, M("record", 99) - SC["record"]))))
        text(d, (W / 2, 420), f"{v:,}".replace(",", " "), 170, WHITE, BOLD, stroke=8, scol=BG); TX(d, 540, "TIRS À 3 POINTS", 70, AMBER, k21)
        if kr > -0.2: hit = stamp(img, "RECORD BATTU", (W / 2, 680), 120, -4, kr + 0.2, GOLD)
    else:
        badge(d, W / 2, 225, "2025", k25 + 0.2, GOLD, 92); v = int(lerp(2974, 4000, ease(min(1, max(0, k25) / max(0.4, M("reussir", 99) - M("a2025", 99) + 0.6)))))
        text(d, (W / 2, 420), f"{v:,}".replace(",", " "), pop(kq, 190, 0.15), GOLD if v >= 4000 else WHITE, BOLD, stroke=8, scol=BG)
        if kq > -0.2: hit = stamp(img, "LE PREMIER À 4 000", (W / 2, 590), 110, -4, kq + 0.2, GOLD)
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_titres(img, d, tg, k):
    km = kM(tg, "medaille"); img.paste(ARENA_G); fireworks(ImageDraw.Draw(img), tg, 0.7); stars_crowd(img, tg, 4); _H(img, "titres", k, tg); d = ImageDraw.Draw(img); hit = 0.0
    for i in range(4):
        kk = k - 0.25 * i
        if kk > 0: _TR2(d, 200 + i * 227, 1010 - 30 * eout(min(1, kk / 0.3)), 0.42, GOLD)
    if km > 0:
        mx, my = 880, 1180; r_ = 70 * eout(min(1, km / 0.3)); _glow(img, (mx - r_ - 20, my - r_ - 20, mx + r_ + 20, my + r_ + 20), GOLD, 170, 20); d = ImageDraw.Draw(img)
        d.ellipse((mx - r_, my - r_, mx + r_, my + r_), fill=GOLD, outline=NWH, width=5); d.polygon([(mx - 30, my - r_ - 60), (mx + 30, my - r_ - 60), (mx + 10, my - r_), (mx - 10, my - r_)], fill=NE)
    topsh(img, 0.85); d = ImageDraw.Draw(img); hit = stamp(img, "4 TITRES", (W / 2, 300), 160, -4, k + 0.15, GOLD); TX(ImageDraw.Draw(img), 440, "DE CHAMPION", 90, WHITE, k)
    if km > -0.3: TX(ImageDraw.Draw(img), 570, "+ 1 MÉDAILLE D'OR OLYMPIQUE", 66, AMBER, km + 0.3)
    return dict(hit=hit * 0.7, shake=hit * 0.3)

def s_legende(img, d, tg, k):
    ka = kM(tg, "devenu") + 0.3; hit = 0.0
    if ka <= 0:
        img.paste(GYM_D); tall_mates(img, tg); _H(img, "legende", k, tg, hs=0.82); topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 270, "LE GARÇON", 100, WHITE, k + 0.1); TX(d, 400, "« TROP PETIT »…", 110, RED2, kM(tg, "petit2") + 0.3); return dict(hit=0.0)
    img.paste(ARENA_G); stars_crowd(img, tg); rays(img, min(1, ka / 0.4) * 0.6); _H(img, "legende", k, tg, shot="in"); confetti(ImageDraw.Draw(img), ka * 0.4, 1.0)
    topsh(img, 0.85); d = ImageDraw.Draw(img); strike_text(d, 250, "TROP PETIT", 100, ka)
    hit = stamp(img, "LE PLUS GRAND TIREUR", (W / 2, 400), 104, -4, ka, GOLD); kt = kM(tg, "temps")
    if kt > -0.4: TX(ImageDraw.Draw(img), 540, "DE TOUS LES TEMPS", 84, WHITE, kt + 0.4)
    return dict(hit=hit, shake=hit * 0.5, flash=0.5 * max(0, 1 - ka / 0.2))

def s_question(img, d, tg, k):
    img.paste(GYM_D); dim(img, 0.4); MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0); gx, gy = proj(C + 330, 1.5); PIC(img, gx, gy, HREF / 1.5, 180, "jshot", 0, tg)
    return dict(hit=0.0)

SCENES.clear()
SCENES.update({"hook": s_hook, "abonne": s_abonne, "intro": s_intro, "enfance": s_enfance, "lycee": s_lycee, "tir": s_tir, "semaines": s_semaines, "refus": s_refus, "doute": s_doute,
               "cri": s_cri, "davidson": s_davidson, "choix": s_choix, "saison2008": s_saison2008, "champion": s_champion, "mvp": s_mvp, "record": s_record, "titres": s_titres,
               "legende": s_legende, "question": s_question, "logo": s_logo})

def _CAMF42(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1)); dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "cri":
        kb = max(0.0, tg - M("monde", 99)); orb = math.sin(min(1, kb / 1.2) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    T_ = {"hook": (1.14, 1.05, 40, -30, 0.05, -0.05, -0.03), "intro": (1.06, 1.18, 60, -60, -0.1, 0.08, 0.05), "enfance": (1.04, 1.16, 60, -50, 0.08, -0.07, 0.03), "lycee": (1.04, 1.12, -30, 30, 0.05, -0.05, -0.03),
          "tir": (1.04, 1.12, 50, -50, -0.06, 0.06, 0.02), "semaines": (1.1, 1.04, -40, 40, 0.06, -0.06, 0.03), "refus": (1.04, 1.12, 50, -40, 0.07, -0.05, 0.04), "doute": (1.24, 1.1, 60, -40, -0.07, 0.05, -0.04),
          "davidson": (1.04, 1.12, 40, -40, -0.07, 0.07, 0.03), "saison2008": (1.1, 1.04, -30, 30, 0.06, -0.06, 0.03), "champion": (1.16, 1.02, 0, 0, -0.08, 0.08, 0.06), "mvp": (1.04, 1.12, 30, -30, 0.05, -0.05, 0.02),
          "record": (1.06, 1.14, -40, 40, 0.04, -0.04, 0.02), "titres": (1.1, 1.03, 0, 0, -0.05, 0.05, 0.03), "legende": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.02), "choix": (1.04, 1.12, 0, 0, -0.04, 0.05, 0.02), "abonne": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.0)}
    if typ not in T_: return None
    z0, z1, x0, x1, y0, y1, p = T_[typ]
    return (lerp(z0, z1, u), lerp(x0, x1, u) + hh[0], hh[1], lerp(y0, y1, u), p, 0.0)
def CAMF(typ, k, tg): return _follow(typ, k, _CAMF42(typ, k, tg))



# =============================================================== ép. 43 (23/12/2026) — Serena Williams « Pas de club ? Pas de coach ? »
# STYLE DÉFINITIF (néon + pictogramme 3D, HÉROÏNE). NOUVEAU : coup droit de TENNIS complet (pose « swing » : préparation, rotation des épaules,
# frappe, accompagnement au-dessus de l'épaule) avec RAQUETTE dessinée dans la main et balle qui arrive puis repart dans la profondeur ;
# SERVICE (« serve » : lancer de balle, armé, frappe en extension) ; court public en fil de fer FISSURÉ (fissures au sol, grillage, lampadaire
# qui clignote, éclats de verre qui scintillent, caisse de vieilles balles), quartier de maisons basses et palmiers (Compton) avec les tours au loin,
# père en pictogramme blanc qui lit un livre / regarde une vidéo, journal qui vole, grand court central doré (tribunes), 23 coupes, 4 médailles.
# Aucun nom de tournoi, de marque, de ligue ni de journal à l'écran ; aucun visage ni tenue reconnaissable.
_pose42 = _pose
SW_T = 1.5
def _swing(P, u):
    if u < 0.38:
        a = ease(u / 0.38); P.update(yawb=lerp(0, -50, a), aR=lerp(10, 30, a), sR=lerp(10, 85, a), eR=lerp(20, 35, a), aL=lerp(0, 60, a), sL=lerp(8, 50, a), eL=lerp(10, 20, a),
                                    tR=lerp(0, 16, a), fR=lerp(4, 30, a), tL=lerp(0, -10, a), fL=lerp(4, 26, a), lean=lerp(0, 8, a), bob=-0.03 * a)
    elif u < 0.52:
        a = ease((u - 0.38) / 0.14); P.update(yawb=lerp(-50, 38, a), aR=lerp(30, 92, a), sR=lerp(85, 55, a), eR=lerp(35, 8, a), aL=lerp(60, 20, a), sL=lerp(50, 20, a), eL=20,
                                             tR=lerp(16, -6, a), fR=lerp(30, 14, a), tL=lerp(-10, 14, a), fL=lerp(26, 14, a), lean=lerp(8, 4, a), bob=-0.03 * (1 - a))
    elif u < 0.78:
        a = ease((u - 0.52) / 0.26); P.update(yawb=lerp(38, 46, a), aR=lerp(92, 160, a), sR=lerp(55, 10, a), eR=lerp(8, 95, a), aL=lerp(20, 0, a), sL=20, eL=30,
                                             tR=-6, fR=14, tL=14, fL=14, lean=4)
    else:
        a = ease((u - 0.78) / 0.22); P.update(yawb=lerp(46, 0, a), aR=lerp(160, 10, a), sR=lerp(10, 10, a), eR=lerp(95, 20, a), aL=lerp(0, 0, a), sL=lerp(20, 8, a), eL=lerp(30, 10, a),
                                             tR=lerp(-6, 0, a), fR=lerp(14, 4, a), tL=lerp(14, 0, a), fL=lerp(14, 4, a), lean=lerp(4, 0, a))
    return P
def _serve(P, u):
    if u < 0.4:
        a = ease(u / 0.4); P.update(aL=lerp(10, 172, a), eL=lerp(10, 0, a), aR=lerp(10, 150, a), eR=lerp(20, 150, a), sR=lerp(8, 30, a), fR=lerp(4, 40, a), fL=lerp(4, 40, a),
                                   tR=lerp(0, 24, a), tL=lerp(0, 24, a), lean=lerp(0, -10, a), bob=-0.06 * a)
    elif u < 0.55:
        a = ease((u - 0.4) / 0.15); P.update(aL=lerp(172, 60, a), eL=10, aR=lerp(150, 182, a), eR=lerp(150, 0, a), sR=lerp(30, 6, a), fR=lerp(40, 6, a), fL=lerp(40, 20, a),
                                            tR=lerp(24, -2, a), tL=lerp(24, 10, a), lean=lerp(-10, 2, a), bob=lerp(-0.06, 0.07, a))
    else:
        a = ease((u - 0.55) / 0.45); P.update(aL=lerp(60, 0, a), eL=10, aR=lerp(182, -20, a), eR=lerp(0, 30, a), sR=lerp(6, 14, a), fR=lerp(6, 4, a), fL=lerp(20, 4, a),
                                             tR=lerp(-2, 0, a), tL=lerp(10, 0, a), lean=lerp(14, 0, a), bob=0.07 * (1 - a) ** 1.5)
    return P
def _pose(act, ph, tg):
    if act == "swing": return _swing(_pose42("idle", 0, tg), (tg % SW_T) / SW_T)
    if act == "serve": return _serve(_pose42("idle", 0, tg), (tg % 1.8) / 1.8)
    if act == "ready":
        P = _pose42("idle", 0, tg); b = math.sin(tg * 6)
        P.update(tR=14, tL=14, fR=34, fL=34, bob=-0.05 + 0.008 * b, lean=14, aR=40, eR=50, aL=40, eL=55, sR=14, sL=14); return P
    return _pose42(act, ph, tg)

def series_banner(d, tg):
    if tg > 3.75 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 3.4) / 0.35); y = -150 + 275 * e - 300 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 43", 40, GOLD, MONO)

# ---------------------------------------------------------------- court de tennis en fil de fer
ZN = 2.55                                   # profondeur du filet
CZ0, CZ1 = 1.05, 5.6                        # ligne de fond proche / lointaine
CHW, CSW = 900, 700                         # demi-largeur double / simple (px monde)
_rng43 = np.random.default_rng(43)
CRACKS = []
for _ in range(16):
    x, z = _rng43.uniform(C - 1100, C + 1100), _rng43.uniform(0.75, 4.2); pts = [(x, z)]
    for _j in range(int(_rng43.integers(4, 9))):
        x += _rng43.uniform(-120, 120); z += _rng43.uniform(-0.18, 0.25); pts.append((x, max(0.7, z)))
    CRACKS.append(pts)
SHARDS = [(_rng43.uniform(C - 1200, C + 1200), _rng43.uniform(0.8, 3.6), _rng43.uniform(0, 6.28)) for _ in range(46)]

def _court_lines(d, a=255, w=5):
    for x in (C - CHW, C + CHW): d.line((proj(x, CZ0), proj(x, CZ1)), fill=NWH + (a,), width=w)
    for x in (C - CSW, C + CSW): d.line((proj(x, CZ0), proj(x, CZ1)), fill=NWH + (int(a * 0.85),), width=max(2, w - 1))
    for z in (CZ0, CZ1): d.line((proj(C - CHW, z), proj(C + CHW, z)), fill=NWH + (a,), width=w)
    for z in (1.6, 4.1): d.line((proj(C - CSW, z), proj(C + CSW, z)), fill=NE2 + (a,), width=max(2, w - 1))
    d.line((proj(C, 1.6), proj(C, 4.1)), fill=NE2 + (a,), width=max(2, w - 1))

def _net(d, a=255):
    hl, hr = 330, 330; L_, R_ = proj(C - CHW - 80, ZN), proj(C + CHW + 80, ZN)
    top = lambda p, h: (p[0], p[1] - h / ZN)
    for p in (L_, R_): d.line((p, top(p, hl + 30)), fill=NE + (a,), width=7)
    d.line((top(L_, hl + 30), top(proj(C, ZN), hl - 10), top(R_, hr + 30)), fill=NWH + (a,), width=6)
    for i in range(1, 30):
        x = lerp(L_[0], R_[0], i / 30); d.line((x, L_[1], x, L_[1] - (hl - 10 + 40 * abs(i / 30 - 0.5)) / ZN), fill=NE + (int(a * 0.45),), width=2)
    for j in range(1, 6):
        yy = L_[1] - j * (hl - 20) / ZN / 6; d.line((L_[0], yy, R_[0], yy), fill=NE + (int(a * 0.35),), width=2)

def _fence(d, z=6.2, h=900, a=200):
    x0, x1 = C - 2600, C + 2600; P = lambda x, hh: (proj(x, z)[0], proj(x, z)[1] - hh / z)
    d.line((P(x0, h), P(x1, h)), fill=NE + (a,), width=4)
    for x in range(int(x0), int(x1), 420): d.line((P(x, 0), P(x, h)), fill=NE + (a,), width=5)
    for x in range(int(x0), int(x1), 70):
        d.line((P(x, 0), P(x + 260, h)), fill=NE + (int(a * 0.35),), width=1); d.line((P(x + 260, 0), P(x, h)), fill=NE + (int(a * 0.35),), width=1)

def _palm(d, x, base, hgt, a=230, col=None):
    col = col or NE2; tx, ty = x + hgt * 0.12, base - hgt
    d.line([(x + hgt * 0.12 * (t / 10) ** 2, base - hgt * t / 10) for t in range(11)], fill=col + (a,), width=7)
    for ang in (-160, -130, -100, -70, -40, -15, 200):
        r = math.radians(ang); ex, ey = tx + 150 * math.cos(r), ty + 70 * math.sin(r) + 60
        d.line([(tx, ty), ((tx + ex) / 2, min(ty, ey) - 30), (ex, ey)], fill=col + (a,), width=5)

def _lamp(d, x, z, on=1.0, a=255):
    b = proj(x, z); tp = (b[0], b[1] - 1150 / z); d.line((b, tp), fill=NE + (a,), width=max(3, int(8 / z)))
    d.rectangle((tp[0] - 60 / z, tp[1] - 22 / z, tp[0] + 60 / z, tp[1] + 10 / z), fill=(int(255 * on), int(235 * on), int(190 * on), a), outline=NE2 + (a,), width=3)
    return tp

def n_publiccourt(dark=False, gold=False, clean=False):
    img, L = _nbase(0.35); d = ImageDraw.Draw(L)
    for i, (x, hh) in enumerate(((60, 520), (250, 620), (870, 560), (1020, 600))): _palm(d, x, HOR - 10, hh, 200)
    for x, w_, h_ in ((420, 70, 210), (520, 90, 300), (620, 60, 250), (700, 80, 180)):
        d.rectangle((x - w_ / 2, HOR - h_, x + w_ / 2, HOR - 6), fill=(6, 5, 6, 255), outline=NE + (150,), width=2)
    _fence(d); _court_lines(d, 235)
    if not clean:
        for pts in CRACKS: d.line([proj(x, z) for x, z in pts], fill=(255, 225, 190, 150), width=3)
    _net(d)
    lamps = [_lamp(d, C - 1500, 3.4, 0.25 if not gold else 1), _lamp(d, C + 1500, 3.4, 0.9)]
    img = _nfin(img, L)
    if not dark: _glow(img, (lamps[1][0] - 140, lamps[1][1] - 60, lamps[1][0] + 140, lamps[1][1] + 260), (255, 235, 190), 120, 40)
    if gold: _glow(img, (0, 0, W, H), NE, 46, 80)
    if dark: dim(img, 0.42, (0, 0, 0))
    return img

def n_centre(gold=False, dark=False):
    """grand court central : tribunes pleines (points), écran géant sans texte, projecteurs, court propre"""
    img, L = _nbase(0.3); d = ImageDraw.Draw(L)
    for t_ in range(5): y = HOR - 60 - 70 * t_; d.line((0, y, W, y), fill=NE + (200,), width=3)
    r = np.random.default_rng(431)
    for _ in range(700):
        x, y = r.uniform(0, W), HOR - r.uniform(30, 360); d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(NWH if r.random() < 0.6 else NE2) + (210,))
    cx, cy = W / 2, 200; d.rectangle((cx - 190, cy - 100, cx + 190, cy + 100), fill=(6, 5, 6, 255), outline=NE2 + (255,), width=6)
    d.rectangle((cx - 160, cy - 70, cx + 160, cy + 70), outline=NE + (200,), width=3)
    _court_lines(d, 255, 6); _net(d)
    img = _nfin(img, L)
    for x in (120, 380, 700, 960): _glow(img, (x - 80, 320, x + 80, 400), (255, 245, 220), 160, 20)
    if gold: _glow(img, (0, 0, W, H), NE, 50, 80)
    if dark: dim(img, 0.45, (0, 0, 0))
    return img

def n_compton(night=True):
    """quartier de maisons basses (toits à deux pentes, porches), palmiers très hauts, lampadaires, tours de la grande ville au loin"""
    img, L = _nbase(0.6); d = ImageDraw.Draw(L)
    for x, w_, h_ in ((470, 60, 330), (540, 80, 420), (610, 50, 260), (680, 70, 360), (750, 50, 240)):
        d.rectangle((x - w_ / 2, HOR - h_, x + w_ / 2, HOR - 150), fill=(6, 5, 6, 255), outline=NE + (130,), width=2)
    for i, x in enumerate((40, 330, 760, 1060)): _palm(d, x, HOR - 90, 760 + 60 * (i % 2), 230)
    for i, (x, z) in enumerate(((C - 1100, 2.2), (C + 1100, 2.2), (C - 1150, 3.6), (C + 1150, 3.6), (C - 1200, 6.0), (C + 1200, 6.0))):
        P = lambda xx, hh: (proj(xx, z)[0], proj(xx, z)[1] - hh / z); w2 = 330
        pts = [P(x - w2, 0), P(x + w2, 0), P(x + w2, 300), P(x, 470), P(x - w2, 300)]
        d.polygon(pts, fill=(6, 5, 6, 255)); d.line(pts + [pts[0]], fill=(NE if i % 2 else NE2) + (255,), width=max(2, int(5 / z)))
        d.rectangle(P(x - 70, 0) + P(x + 70, 190) if False else (P(x - 70, 190)[0], P(x - 70, 190)[1], P(x + 70, 0)[0], P(x + 70, 0)[1]), outline=NE2 + (220,), width=max(2, int(4 / z)))
        d.rectangle((P(x - 250, 220)[0], P(x - 250, 220)[1], P(x - 130, 120)[0], P(x - 130, 120)[1]), fill=(255, 214, 130, 160))
    for x in (C - 330, C + 330): d.line((proj(x, 0.7), proj(x, 40)), fill=NWH + (200,), width=4)
    img = _nfin(img, L)
    if not night: _glow(img, (0, HOR - 300, W, HOR + 60), NE, 80, 80)
    return img

# ---------------------------------------------------------------- héroïne + raquette + balle
def _racket(d, J, s, a=255, col=None):
    col = col or NWH; ex, ey = J["elR"][:2]; hx, hy = J["handR"][:2]; vx, vy = hx - ex, hy - ey; n_ = math.hypot(vx, vy) + 1e-6; ux, uy = vx / n_, vy / n_
    neck = (hx + ux * 70 * s, hy + uy * 70 * s); cxr, cyr = hx + ux * 125 * s, hy + uy * 125 * s
    d.line((hx, hy, neck[0], neck[1]), fill=col + (a,), width=max(3, int(9 * s)))
    rx, ry = 40 * s, 56 * s; ang = math.atan2(uy, ux)
    pts = [(cxr + ry * math.cos(t) * math.cos(ang) - rx * math.sin(t) * math.sin(ang), cyr + ry * math.cos(t) * math.sin(ang) + rx * math.sin(t) * math.cos(ang)) for t in np.linspace(0, 2 * math.pi, 26)]
    d.line(pts, fill=col + (a,), width=max(3, int(8 * s)))
    for f in (-0.5, 0, 0.5):
        d.line(((cxr - ux * ry * 0.9) + (-uy) * rx * f, (cyr - uy * ry * 0.9) + ux * rx * f, (cxr + ux * ry * 0.9) + (-uy) * rx * f, (cyr + uy * ry * 0.9) + ux * rx * f), fill=NE2 + (int(a * 0.7),), width=max(1, int(2 * s)))
    return (cxr, cyr)

def tball(d, x, y, r):
    d.ellipse((x - r, y - r, x + r, y + r), fill=(214, 255, 90), outline=(250, 255, 220), width=max(1, int(r / 5)))
    d.arc((x - r * 0.9, y - r * 1.5, x + r * 0.9, y + r * 0.2), 20, 160, fill=(250, 255, 230), width=max(1, int(r / 6)))

def _H(img, typ, k, tg, hs=1.0, rally=False, racket=True):
    xw, z, th, act, ph = track(k, CHAR[typ](k)); gx, gy = proj(xw, z); hpx = HREF * hs / z
    J = PIC(img, gx, gy, hpx, th, act, ph, tg, skirt=True); d = ImageDraw.Draw(img); s = hpx / 560
    if racket and act not in ("sad", "sit", "write", "cold"):
        head = _racket(d, J, s)
        if rally and act == "swing":
            u = (tg % SW_T) / SW_T; far = proj(C + 260, CZ1 - 0.5); far = (far[0], far[1] - 160 / (CZ1 - 0.5)); br = 0.03 * hpx
            if u < 0.45:
                v = u / 0.45; bx = lerp(far[0], head[0], v); by = lerp(far[1], head[1], v) - 260 * 4 * v * (1 - v) * s; tball(d, bx, by, lerp(5, br, v))
            else:
                v = min(1, (u - 0.45) / 0.45); far2 = proj(C - 380, CZ1 - 0.3); far2 = (far2[0], far2[1] - 150 / (CZ1 - 0.3))
                bx = lerp(head[0], far2[0], v); by = lerp(head[1], far2[1], v) - 320 * 4 * v * (1 - v) * s; tball(d, bx, by, lerp(br, 5, v))
                if u < 0.52: _glow(img, (head[0] - 70 * s, head[1] - 70 * s, head[0] + 70 * s, head[1] + 70 * s), NE2, 200, 14); d = ImageDraw.Draw(img)
        if rally and act == "serve":
            u = (tg % 1.8) / 1.8; br = 0.03 * hpx
            if u < 0.45: hx_, hy_ = J["handL"][:2]; tball(d, hx_, hy_ - br - 160 * s * math.sin(min(1, u / 0.45) * math.pi * 0.9), br)
            else:
                v = min(1, (u - 0.45) / 0.35); far = proj(C + 200, 3.9); bx = lerp(head[0], far[0], v); by = lerp(head[1], far[1], v); tball(d, bx, by, lerp(br, 6, v))
                if u < 0.52: _glow(img, (head[0] - 90 * s, head[1] - 90 * s, head[0] + 90 * s, head[1] + 90 * s), NE2, 230, 16); d = ImageDraw.Draw(img)
    return J

def crate(img, x, z, n=14, a=255):
    d = ImageDraw.Draw(img); _box(d, x - 120, x + 120, z, z + 0.25, 150, NE2, 5, a)
    r = np.random.default_rng(int(x))
    for i in range(n):
        bx, bz = x + r.uniform(-100, 100), z + r.uniform(0.02, 0.22); p = proj(bx, bz); tball(d, p[0], p[1] - (150 + r.uniform(-10, 20)) / bz, 14 / bz)

def shards(img, tg, amt=1.0):
    d = ImageDraw.Draw(img)
    for x, z, ph in SHARDS:
        tw = max(0.0, math.sin(tg * 3 + ph)) ** 6 * amt
        if tw < 0.05: continue
        p = proj(x, z); r = (6 + 18 * tw) / z
        d.polygon([(p[0], p[1] - r), (p[0] + r * 0.3, p[1]), (p[0], p[1] + r), (p[0] - r * 0.3, p[1])], fill=(255, 255, 255, int(255 * tw)))
        d.line((p[0] - r, p[1], p[0] + r, p[1]), fill=(255, 255, 255, int(200 * tw)), width=2)

def flicker(img, tg):
    tp = proj(C - 1500, 3.4); tp = (tp[0], tp[1] - 1150 / 3.4); on = 1.0 if (math.sin(tg * 23) + math.sin(tg * 7.3)) > 0.6 else 0.0
    if on: _glow(img, (tp[0] - 120, tp[1] - 50, tp[0] + 120, tp[1] + 230), (255, 235, 190), 120, 36)

def bookscreen(img, x, y, k, tg):
    if k <= 0: return
    d = ImageDraw.Draw(img); e = eout(min(1, k / 0.3)); s = e
    d.rectangle((x - 120 * s, y - 80 * s, x + 120 * s, y + 80 * s), fill=(6, 5, 6), outline=NWH, width=5); d.polygon([(x - 30 * s, y - 40 * s), (x - 30 * s, y + 40 * s), (x + 40 * s, y)], fill=NE2)
    for j in range(3): d.line((x - 100 * s, y + 100 * s + j * 16, x + 100 * s, y + 100 * s + j * 16), fill=NWH, width=3)

def book(img, x, y, k, tg, col=NWH):
    if k <= 0: return
    d = ImageDraw.Draw(img); e = eout(min(1, k / 0.3)); fl = 0.5 + 0.5 * math.sin(tg * 5)
    d.polygon([(x, y), (x - 130 * e, y - 30 * e), (x - 130 * e, y + 100 * e), (x, y + 130 * e)], fill=(8, 7, 8), outline=col)
    d.polygon([(x, y), (x + 130 * e, y - 30 * e), (x + 130 * e, y + 100 * e), (x, y + 130 * e)], fill=(8, 7, 8), outline=col)
    for j in range(5):
        d.line((x - 110 * e, y + j * 20 * e, x - 20 * e, y + 20 * e + j * 20 * e), fill=NE2, width=3); d.line((x + 20 * e, y + 20 * e + j * 20 * e, x + 110 * e, y + j * 20 * e), fill=NE2, width=3)
    d.line((x, y, x + 120 * e * (1 - 2 * fl), y - 20 * e), fill=col, width=3)

def newspaper(img, k, tg):
    if k <= 0: return
    L = Image.new("RGBA", (700, 900), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rectangle((20, 20, 680, 880), fill=(236, 232, 220, 255), outline=(255, 255, 255, 255), width=6)
    d.rectangle((60, 60, 640, 150), fill=(40, 36, 40, 255))
    for j in range(3): d.rectangle((60, 190 + j * 70, 640 - 90 * j, 230 + j * 70), fill=(60, 56, 60, 255))
    d.rectangle((60, 420, 330, 640), outline=(80, 76, 80, 255), width=5)
    for j in range(12): d.line((370, 430 + j * 34, 640, 430 + j * 34), fill=(120, 116, 120, 255), width=6)
    for j in range(5): d.line((60, 680 + j * 34, 640, 680 + j * 34), fill=(120, 116, 120, 255), width=6)
    e = eout(min(1, k / 0.45)); ang = lerp(540, -6, e); sc = lerp(0.1, 0.68, e)
    L = L.rotate(ang, expand=True, resample=Image.BICUBIC); L = L.resize((max(2, int(L.width * sc)), max(2, int(L.height * sc))), Image.BICUBIC)
    img.alpha_composite(L, (int(W / 2 - L.width / 2), int(900 - L.height / 2)))

def cups(img, n, y0=1470):
    d = ImageDraw.Draw(img)
    for i in range(int(n)):
        x = 130 + (i % 8) * 117; y = y0 + (i // 8) * 140; _TR2(d, x, y, 0.3, GOLD)

# ---------------------------------------------------------------- décors
PUB = n_publiccourt(); PUB_D = n_publiccourt(dark=True); PUB_G = n_publiccourt(gold=True); CEN = n_centre(); CEN_G = n_centre(gold=True); CEN_D = n_centre(dark=True)
CPT = n_compton()
PD_ARR = np.asarray(PUB_D.convert("RGB")).astype(np.float32); CG_ARR = np.asarray(CEN_G.convert("RGB")).astype(np.float32)





# =============================================================== ép. 45 (26/12/2026) — Nikola Tesla « Chassé de ta propre entreprise ? »
# STYLE DÉFINITIF (néon + pictogramme 3D). NOUVEAU : pose « dig » (pioche : il creuse un fossé, terre qui vole), fossé + tas de terre au premier plan,
# rue de New York des années 1880 (n_ny1884 : immeubles bas en briques, métro aérien sur viaduc, réverbères), village de montagne des Balkans (n_village45),
# MOTEUR À CHAMP TOURNANT animé (motor45 : 6 bobines qui s'allument tour à tour, rotor qui tourne), LABORATOIRE (n_lab45 : bobine haute tension + arcs électriques
# animés arcs45(), établis, machines), INCENDIE (flames45 : flammes, fumée, feuilles qui brûlent), EXPOSITION UNIVERSELLE (n_fair45 : palais blancs, bassin,
# milliers d'ampoules qui s'allument), CHUTES DU NIAGARA (n_niagara45 : falaises, chute animée, centrale, pylônes, courant qui file jusqu'à la ville qui s'allume).
# Aucun logo, aucune marque, aucun visage ; « le tesla » = l'unité de mesure, écrit en police ordinaire (jamais le logo de la marque automobile).
_pose44 = _pose
DIG_T = 1.25
def _pose(act, ph, tg):
    if act == "dig":
        P = _pose44("idle", 0, tg); u = (tg % DIG_T) / DIG_T
        up = ease(u / 0.55) if u < 0.55 else 1 - ease((u - 0.55) / 0.2)       # lève la pioche lentement, l'abat vite
        P.update(aR=lerp(35, 165, up), aL=lerp(30, 160, up), eR=lerp(25, 30, up), eL=lerp(30, 35, up), sR=6, sL=6,
                 lean=lerp(34, 6, up), head=lerp(26, -4, up), tR=-12, tL=14, fR=22, fL=18, bob=lerp(-0.03, 0.0, up))
        return P
    return _pose44(act, ph, tg)

def series_banner(d, tg):
    if tg > 3.75 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 3.4) / 0.35); y = -150 + 275 * e - 300 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 45", 40, GOLD, MONO)

def counter_big(d, y, v, k, col=GOLD, size=200, suf=""):
    if k <= 0: return
    text(d, (W / 2, y), f"{v}{suf}", pop(k, size, 0.15), col, BOLD, stroke=8, scol=BG)

# ---------------------------------------------------------------- objets
def pickaxe(d, J, s, tg):
    """pioche tenue à deux mains : manche dans l'axe épaule -> mains, fer au bout"""
    hx, hy = (J["handR"][0] + J["handL"][0]) / 2, (J["handR"][1] + J["handL"][1]) / 2
    u = (tg % DIG_T) / DIG_T; up = ease(u / 0.55) if u < 0.55 else 1 - ease((u - 0.55) / 0.2)
    ang = math.radians(lerp(70, -60, up))                      # 70° = vers le sol devant, -60° = au-dessus de l'épaule
    ex, ey = hx + math.cos(ang) * 150 * s, hy + math.sin(ang) * 150 * s
    d.line((hx - math.cos(ang) * 40 * s, hy - math.sin(ang) * 40 * s, ex, ey), fill=(255, 225, 170), width=max(3, int(10 * s)))
    px, py = -math.sin(ang), math.cos(ang)
    d.line((ex - px * 70 * s, ey - py * 70 * s, ex + px * 70 * s, ey + py * 70 * s), fill=NWH, width=max(3, int(13 * s)))
    return up

def ditch(img, tg, k, dig=True, y0=1300, y1=1420):
    """fossé au premier plan + tas de terre qui grandit + mottes qui volent"""
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.polygon([(-20, y0), (W + 20, y0 - 30), (W + 20, y1 - 30), (-20, y1)], fill=(14, 8, 4, 255), outline=NE + (255,), width=6)
    for x in range(0, W, 60): d.line((x, y0 - x * 30 / W + 8, x + 30, y1 - x * 30 / W - 8), fill=NE + (70,), width=2)
    hpile = 60 + 90 * min(1, max(0, k) / 5)
    d.polygon([(W - 420, y0 - 40), (W - 230, y0 - 40 - hpile), (W - 40, y0 - 40)], fill=(26, 16, 10, 255), outline=NE2 + (230,))
    if dig:
        r = np.random.default_rng(int(tg / DIG_T) + 7); u = (tg % DIG_T) / DIG_T
        if u > 0.72:
            v = (u - 0.72) / 0.28
            for i in range(7):
                x = W / 2 + 40 + r.uniform(-60, 60) + v * r.uniform(150, 420); y = y0 - 30 - math.sin(v * math.pi) * r.uniform(80, 220)
                d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=NE2 + (int(255 * (1 - v * 0.6)),))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(8))); img.alpha_composite(L)

def motor45(img, cx, cy, R, tg, k, on=True):
    """moteur à champ tournant : stator à 6 bobines qui s'allument tour à tour, rotor (flèche) qui tourne"""
    if k <= 0: return
    a = min(1, k / 0.4); L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=NE + (int(255 * a),), width=10)
    d.ellipse((cx - R * 0.72, cy - R * 0.72, cx + R * 0.72, cy + R * 0.72), outline=NE + (int(160 * a),), width=4)
    th = tg * 3.2 if on else 0.0
    for i in range(6):
        ang = i * math.pi / 3; act = max(0.0, math.cos(ang - th)) ** 3 if on else 0.2
        c = mix(NE, (255, 250, 220), act); x, y = cx + math.cos(ang) * R * 0.86, cy + math.sin(ang) * R * 0.86
        d.ellipse((x - 34, y - 34, x + 34, y + 34), fill=c + (int((90 + 165 * act) * a),), outline=NE2 + (int(255 * a),), width=4)
    x1, y1 = cx + math.cos(th) * R * 0.6, cy + math.sin(th) * R * 0.6; x2, y2 = cx - math.cos(th) * R * 0.6, cy - math.sin(th) * R * 0.6
    d.line((x2, y2, x1, y1), fill=(255, 245, 210, int(255 * a)), width=16); d.ellipse((cx - 24, cy - 24, cx + 24, cy + 24), fill=GOLD + (int(255 * a),))
    d.polygon([(x1 + math.cos(th) * 40, y1 + math.sin(th) * 40), (x1 - math.sin(th) * 26, y1 + math.cos(th) * 26), (x1 + math.sin(th) * 26, y1 - math.cos(th) * 26)], fill=(255, 245, 210, int(255 * a)))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(14))); img.alpha_composite(L)

def arcs45(img, x0, y0, tg, n=5, r=260, a=1.0, col=(200, 225, 255)):
    """arcs électriques qui crépitent autour d'un point (sommet de la bobine)"""
    if a <= 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); rr = np.random.default_rng(int(tg * 24) % 9973)
    for _ in range(n):
        ang = rr.uniform(-math.pi * 0.95, -math.pi * 0.05) if rr.random() < 0.7 else rr.uniform(0, math.pi)
        L_ = rr.uniform(0.5, 1.0) * r; pts = [(x0, y0)]
        for j in range(1, 8):
            f = j / 7; pts.append((x0 + math.cos(ang) * L_ * f + rr.uniform(-22, 22), y0 + math.sin(ang) * L_ * f + rr.uniform(-22, 22)))
        d.line(pts, fill=col + (int(255 * a),), width=int(rr.uniform(3, 7)), joint="curve")
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(10))); img.alpha_composite(L.filter(ImageFilter.GaussianBlur(3))); img.alpha_composite(L)

def coil45(d, xw, z, hgt=620, a=255, k=1.0):
    """bobine haute tension en fil de fer : socle, cylindre spiralé, tore au sommet ; k = part construite (0..1)"""
    b = proj(xw, z); s = 1 / z; top = min(b[1] - hgt * s * k, b[1] - 42 * s)
    d.rectangle((b[0] - 90 * s, b[1] - 40 * s, b[0] + 90 * s, b[1]), outline=NE + (a,), width=max(2, int(5 * s)))
    d.rectangle((b[0] - 42 * s, top, b[0] + 42 * s, b[1] - 40 * s), outline=NE2 + (a,), width=max(2, int(5 * s)))
    yy = b[1] - 50 * s
    while yy > top + 10: d.line((b[0] - 42 * s, yy, b[0] + 42 * s, yy - 8 * s), fill=NE + (int(a * 0.7),), width=2); yy -= 16 * s
    if k >= 0.98: d.ellipse((b[0] - 120 * s, top - 50 * s, b[0] + 120 * s, top + 10 * s), outline=NWH + (a,), width=max(3, int(9 * s)))
    return (b[0], top - 20 * s)

def flames45(img, tg, a=1.0, y=1500, xs=None):
    """flammes + fumée + braises sur toute la largeur (incendie du laboratoire)"""
    if a <= 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); xs = xs or range(-40, W + 60, 70)
    for i, x in enumerate(xs):
        h = (260 + 160 * math.sin(tg * 5 + i * 1.7) + 90 * math.sin(tg * 11 + i)) * a
        for j, (col, sc) in enumerate((((255, 90, 20), 1.0), ((255, 170, 40), 0.7), ((255, 240, 170), 0.4))):
            hh = h * sc; w_ = 70 * sc; sw = 26 * math.sin(tg * 7 + i * 2 + j)
            d.polygon([(x - w_, y), (x + w_, y), (x + w_ * 0.4 + sw * 0.5, y - hh * 0.55), (x + sw, y - hh), (x - w_ * 0.4 + sw * 0.5, y - hh * 0.55)], fill=col + (int(230 * a),))
    rr = np.random.default_rng(45)
    for i in range(40):
        ph = (tg * rr.uniform(0.3, 0.7) + rr.random()) % 1; x = rr.uniform(0, W) + 60 * math.sin(tg + i); yy = y - ph * 1100
        d.ellipse((x - 5, yy - 5, x + 5, yy + 5), fill=(255, 200, 90, int(255 * (1 - ph) * a)))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(22))); img.alpha_composite(L.filter(ImageFilter.GaussianBlur(6))); img.alpha_composite(L)
    S = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(S)
    for i in range(9):
        ph = (tg * 0.12 + i / 9) % 1; x = (i * 137) % W + 80 * math.sin(tg * 0.5 + i); yy = y - 300 - ph * 900; r_ = 120 + 260 * ph
        ds.ellipse((x - r_, yy - r_, x + r_, yy + r_), fill=(30, 26, 24, int(150 * (1 - ph) * a)))
    img.alpha_composite(S.filter(ImageFilter.GaussianBlur(40)))

def burning_sheets(img, tg, k, n=8):
    d = ImageDraw.Draw(img)
    for i in range(n):
        ph = (k * 0.35 + i / n) % 1; x = 120 + (i * 131) % 860 + 40 * math.sin(tg * 2 + i); y = 1450 - ph * 700
        rot = 0.6 * math.sin(tg * 1.5 + i); s = 0.5 * (1 - 0.5 * ph)
        sheet(d, x, y, s, rot); r_ = 60 * s * (0.4 + ph)
        d.ellipse((x - r_, y - r_ * 0.6 + 20 * s, x + r_, y + r_ * 0.6 + 20 * s), fill=(255, 120, 30))

def pylon45(d, x, base, h, a=255, col=None):
    col = col or NE
    d.line((x - h * 0.16, base, x, base - h, x + h * 0.16, base), fill=col + (a,), width=max(2, int(h / 90)))
    for f in (0.35, 0.62, 0.86):
        y = base - h * f; w_ = h * 0.16 * (1 - f) + (h * 0.13 if f > 0.8 else 0)
        d.line((x - w_, y, x + w_, y), fill=col + (a,), width=max(2, int(h / 120)))
    return (x - h * 0.13, base - h * 0.86), (x + h * 0.13, base - h * 0.86)

# ---------------------------------------------------------------- décors
def n_village45(dark=False):
    """village de montagne des Balkans la nuit : crêtes sur 2 plans, maisons basses aux toits pentus, sentier"""
    img, L = _nbase(0.7); d = ImageDraw.Draw(L); r = np.random.default_rng(1856)
    for j, (yb, amp, col, al) in enumerate(((HOR - 120, 260, NE, 150), (HOR - 30, 180, NE2, 230))):
        pts = []; x = -40
        while x <= W + 40: pts.append((x, yb - amp * (0.4 + 0.6 * abs(math.sin(x * 0.0055 + j * 2.1))) * (0.7 + 0.3 * r.random()))); x += 60
        d.line(pts, fill=col + (al,), width=5 - j)
    for (x, z) in ((C - 520, 2.4), (C - 260, 3.1), (C + 280, 2.8), (C + 560, 2.2), (C + 60, 4.0)):
        b = proj(x, z); s = 1 / z; w_ = 230 * s; h_ = 190 * s
        d.rectangle((b[0] - w_, b[1] - h_, b[0] + w_, b[1]), fill=(6, 5, 6, 255), outline=NE + (255,), width=max(2, int(5 * s)))
        d.polygon([(b[0] - w_ - 30 * s, b[1] - h_), (b[0], b[1] - h_ - 170 * s), (b[0] + w_ + 30 * s, b[1] - h_)], fill=(6, 5, 6, 255), outline=NE2 + (255,))
        d.rectangle((b[0] - 40 * s, b[1] - 110 * s, b[0] + 10 * s, b[1] - 50 * s), fill=(255, 210, 120, 220))
    d.ellipse((780, 240, 880, 340), outline=NWH + (220,), width=5)
    img = _nfin(img, L)
    if dark: dim(img, 0.4, (0, 0, 0))
    return img

def n_ny1884(dark=False):
    """rue de New York des années 1880 : immeubles bas en briques (corniches, fenêtres), métro aérien sur viaduc, réverbères à gaz"""
    img, L = _nbase(0.9); d = ImageDraw.Draw(L); r = np.random.default_rng(1884)
    for sd in (-1, 1):
        for i, z in enumerate(np.arange(1.25, 7, 0.75)):
            hh = 560 + 140 * ((i * 7) % 3); x0 = C + sd * 330; x1 = C + sd * 980
            P = lambda x, zz, h: (proj(x, zz)[0], proj(x, zz)[1] - h / zz)
            q = [P(x0, z, 0), P(x0, z + 0.7, 0), P(x0, z + 0.7, hh), P(x0, z, hh)]
            d.polygon(q, fill=(8, 5, 5, 255), outline=NE + (255,)); d.line((P(x0, z, hh + 30), P(x0, z + 0.7, hh + 30)), fill=NE2 + (255,), width=max(2, int(6 / z)))
            for fy in (0.25, 0.5, 0.75):
                for fz in (0.2, 0.5):
                    c = P(x0, z + fz, hh * fy); rr_ = 22 / z
                    d.rectangle((c[0] - rr_, c[1] - 1.5 * rr_, c[0] + rr_, c[1] + 1.5 * rr_), fill=(255, 210, 120, int(r.uniform(60, 220))) if r.random() < 0.6 else None, outline=NE2 + (200,))
    for z in np.arange(1.6, 9, 0.9):
        a_, b_ = proj(C - 230, z), proj(C + 230, z); top = a_[1] - 520 / z
        d.line((a_[0], a_[1], a_[0], top), fill=NWH + (170,), width=max(2, int(6 / z))); d.line((b_[0], b_[1], b_[0], top), fill=NWH + (170,), width=max(2, int(6 / z)))
    for xx in (C - 230, C + 230):
        d.line([(proj(xx, z)[0], proj(xx, z)[1] - 520 / z) for z in (1.6, 9)], fill=NWH + (200,), width=5)
    for xx in (C - 700, C + 700):
        for z in (1.5, 2.6, 4.5): _lamp(d, xx, z, 1.0, 230)
    img = _nfin(img, L)
    if dark: dim(img, 0.42, (0, 0, 0))
    return img

def n_lab45(dark=False, gold=False):
    """laboratoire : grande bobine au centre, établis en fil de fer, machines (dynamos), fenêtres hautes"""
    img, L = _nbase(0.8); d = ImageDraw.Draw(L)
    for x in range(120, W - 100, 210): d.rectangle((x, 260, x + 130, 560), outline=NE + (170,), width=4); d.line((x + 65, 260, x + 65, 560), fill=NE + (120,), width=3)
    _box(d, C - 980, C - 420, 1.6, 2.3, 170, NE2, 5); _box(d, C + 420, C + 980, 1.6, 2.3, 170, NE2, 5)
    for (x, z) in ((C - 700, 3.2), (C + 700, 3.2)):
        b = proj(x, z); s = 1 / z; d.ellipse((b[0] - 120 * s, b[1] - 260 * s, b[0] + 120 * s, b[1] - 20 * s), outline=NE + (230,), width=5)
        d.ellipse((b[0] - 50 * s, b[1] - 190 * s, b[0] + 50 * s, b[1] - 90 * s), outline=NE2 + (230,), width=4)
    coil45(d, C, 3.6, 700)
    img = _nfin(img, L)
    if gold: _glow(img, (0, 0, W, H), NE, 52, 80)
    if dark: dim(img, 0.45, (0, 0, 0))
    return img

def n_burnt45():
    """laboratoire détruit : établis effondrés, bobine cassée, poutres tombées"""
    img, L = _nbase(0.5, 0.6); d = ImageDraw.Draw(L)
    for (a_, b_) in (((80, 300), (520, 640)), ((1000, 260), (560, 700)), ((200, 820), (900, 760))): d.line((a_, b_), fill=NE + (160,), width=12)
    P = lambda x, z, h: (proj(x, z)[0], proj(x, z)[1] - h / z)
    d.line((P(C - 980, 1.8, 0), P(C - 420, 1.8, 120)), fill=NE2 + (200,), width=6); d.line((P(C + 420, 1.8, 140), P(C + 980, 2.2, 0)), fill=NE2 + (200,), width=6)
    coil45(d, C, 3.6, 700, 150, 0.35)
    img = _nfin(img, L); dim(img, 0.35, (0, 0, 0))
    return img

def n_fair45(lit=False):
    """exposition universelle la nuit : palais blancs à colonnes et dômes autour d'un grand bassin ; lit = milliers d'ampoules allumées"""
    img, L = _nbase(0.6); d = ImageDraw.Draw(L); r = np.random.default_rng(1893); DOTS = []
    for sd in (-1, 1):
        for i, z in enumerate((1.6, 2.4, 3.6, 5.4)):
            x0 = C + sd * 420; x1 = C + sd * 1100
            P = lambda x, zz, h: (proj(x, zz)[0], proj(x, zz)[1] - h / zz)
            hh = 420 - 40 * i; q = [P(x0, z, 0), P(x0, z + 0.7, 0), P(x0, z + 0.7, hh), P(x0, z, hh)]
            d.polygon(q, fill=(10, 10, 14, 255), outline=NWH + (230,))
            for f in np.linspace(0.08, 0.92, 6): d.line((P(x0, z + 0.7 * f, 20), P(x0, z + 0.7 * f, hh - 40)), fill=NWH + (150,), width=max(2, int(5 / z)))
            c = P(x0, z + 0.35, hh); rd = 90 / z; d.chord((c[0] - rd, c[1] - rd, c[0] + rd, c[1] + rd), 180, 360, outline=NWH + (230,), width=max(2, int(5 / z)))
            for f in np.linspace(0.02, 0.98, 16): DOTS.append(P(x0, z + 0.7 * f, hh + 4))
            for f in np.linspace(0.05, 0.95, 7): DOTS.append(P(x0, z + 0.7 * f, hh * 0.55))
    b0, b1 = proj(C - 300, 1.3), proj(C + 300, 1.3); t0, t1 = proj(C - 300, 9), proj(C + 300, 9)
    d.polygon([b0, b1, t1, t0], fill=(8, 14, 26, 255), outline=ICE + (200,))
    c = proj(C, 7.5); d.rectangle((c[0] - 120, c[1] - 260, c[0] + 120, c[1]), fill=(10, 10, 14, 255), outline=NWH + (255,), width=4)
    d.chord((c[0] - 120, c[1] - 380, c[0] + 120, c[1] - 140), 180, 360, outline=NWH + (255,), width=4)
    for f in np.linspace(0, 1, 18): DOTS.append((c[0] - 120 + 240 * f, c[1] - 262))
    img = _nfin(img, L)
    if lit:
        Lg = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dg = ImageDraw.Draw(Lg)
        for (x, y) in DOTS: dg.ellipse((x - 6, y - 6, x + 6, y + 6), fill=(255, 240, 190, 255))
        for (x, y) in DOTS:                                                               # reflets dans le bassin
            if C - 300 < x < C + 300 or True:
                yy = 2 * HOR - y + 40
                if yy < H: dg.ellipse((x - 4, yy - 4, x + 4, yy + 4), fill=(255, 220, 150, 90))
        img.alpha_composite(Lg.filter(ImageFilter.GaussianBlur(14))); img.alpha_composite(Lg.filter(ImageFilter.GaussianBlur(5))); img.alpha_composite(Lg)
        _glow(img, (0, 0, W, HOR), (255, 220, 150), 50, 90)
    return img

def n_niagara45(lit=False):
    """chutes du Niagara la nuit : falaise en arc, chute d'eau, brume, centrale électrique à gauche, pylônes jusqu'à la ville à l'horizon"""
    img, L = _nbase(0.5); d = ImageDraw.Draw(L)
    d.line([(x, 640 + 40 * math.sin(x * 0.006)) for x in range(-20, W + 30, 20)], fill=ICE + (255,), width=6)
    d.polygon([(-20, 640), (W + 20, 640), (W + 20, 900), (-20, 900)], fill=(6, 10, 18, 255))
    for x in range(0, W, 26): d.line((x, 640 + 40 * math.sin(x * 0.006), x, 900), fill=ICE + (60,), width=3)
    _box(d, C - 980, C - 560, 1.5, 2.1, 300, NE2, 6)
    for i in range(3):
        b = proj(C - 900 + 130 * i, 1.55); d.ellipse((b[0] - 50, b[1] - 180, b[0] + 50, b[1] - 80), outline=NE + (255,), width=5)
    img = _nfin(img, L)
    if lit:
        r = np.random.default_rng(1896); Lg = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dg = ImageDraw.Draw(Lg)
        for _ in range(160): x = r.uniform(620, 1060); y = HOR - r.uniform(0, 40); dg.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(255, 230, 160, 255))
        img.alpha_composite(Lg.filter(ImageFilter.GaussianBlur(8))); img.alpha_composite(Lg); _glow(img, (600, HOR - 160, W, HOR + 30), (255, 220, 150), 120, 50)
    return img

NIA_PYL = [(C - 420, 1.9), (C - 60, 2.6), (C + 220, 3.6), (C + 400, 5.2), (C + 520, 8.0)]
def niagara_live(img, tg, k, kc):
    """eau qui tombe (traits animés), brume, câbles entre pylônes, impulsions de courant qui filent vers la ville"""
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for i, x in enumerate(range(0, W, 18)):
        top = 640 + 40 * math.sin(x * 0.006); ph = (tg * 1.6 + i * 0.37) % 1
        y = top + ph * (900 - top); d.line((x, y, x, min(900, y + 70)), fill=(220, 240, 255, 200), width=3)
    for i in range(10):
        x = (i * 113) % W; d.ellipse((x - 140, 840 + 10 * math.sin(tg + i), x + 140, 960), fill=(200, 220, 240, 40))
    tops = []
    for (x, z) in NIA_PYL:
        b = proj(x, z); tops.append(pylon45(d, b[0], b[1], 900 / z, 255, NE2))
    for (aL_, aR_), (bL_, bR_) in zip(tops, tops[1:]):
        for p, q in ((aL_, bL_), (aR_, bR_)): d.line([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 30), q], fill=NE + (230,), width=3, joint="curve")
    if kc > 0:
        for j in range(3):
            u = ((kc * 0.9 + j / 3) % 1)
            seg = min(len(tops) - 2, int(u * (len(tops) - 1))); f = u * (len(tops) - 1) - seg
            p, q = tops[seg][1], tops[seg + 1][1]; x, y = lerp(p[0], q[0], f), lerp(p[1], q[1], f)
            d.ellipse((x - 16, y - 16, x + 16, y + 16), fill=(255, 250, 210, 255))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(9))); img.alpha_composite(L)

def n_office45(gold=False):
    """bureau d'investisseurs : grande baie vitrée sur la ville la nuit, longue table, fauteuils"""
    img, L = _nbase(0.7); d = ImageDraw.Draw(L)
    d.rectangle((60, 220, W - 60, HOR - 30), fill=(5, 6, 12, 255), outline=NE + (230,), width=6)
    for x in range(220, W - 60, 160): d.line((x, 220, x, HOR - 30), fill=NE + (160,), width=4)
    r = np.random.default_rng(886); x = 70
    while x < W - 80:
        w_ = r.uniform(50, 110); h_ = r.uniform(80, 260); d.rectangle((x, HOR - 30 - h_, x + w_, HOR - 30), outline=NE2 + (140,), width=3); x += w_ + 8
    _box(d, C - 820, C + 820, 2.4, 3.0, 150, NE2, 6)
    img = _nfin(img, L)
    if gold: _glow(img, (0, 0, W, H), NE, 50, 80)
    return img

VIL45 = n_village45(); VIL45_D = n_village45(True); NY45 = n_ny1884(); NY45_D = n_ny1884(True)
LAB45 = n_lab45(); LAB45_D = n_lab45(dark=True); LAB45_G = n_lab45(gold=True); BURNT45 = n_burnt45()
FAIR45 = n_fair45(); FAIR45_L = n_fair45(True); NIA45 = n_niagara45(); NIA45_L = n_niagara45(True)
OFF45 = n_office45(); OFF45_G = n_office45(True)
NYD_ARR = np.asarray(NY45_D.convert("RGB")).astype(np.float32)
_cg = n_ny1884(); _glow(_cg, (0, 0, W, H), NE, 60, 80)
r_ = np.random.default_rng(9); _dg = ImageDraw.Draw(_cg)
for _ in range(260): xx, yy = r_.uniform(0, W), r_.uniform(200, HOR); _dg.ellipse((xx - 5, yy - 5, xx + 5, yy + 5), fill=(255, 235, 170))
NYG_ARR = np.asarray(_cg.convert("RGB")).astype(np.float32); NY45_G = _cg

def _H(img, typ, k, tg, hs=1.0, item=None):
    xw, z, th, act, ph = track(k, CHAR[typ](k)); gx, gy = proj(xw, z); hpx = HREF * hs / z
    J = PIC(img, gx, gy, hpx, th, act, ph, tg, skirt=False); d = ImageDraw.Draw(img); s = hpx / 560
    if act == "dig": pickaxe(d, J, s, tg)
    if item == "sheet": sheet(d, J["handR"][0] + 10 * s, J["handR"][1] - 30 * s, 0.45 * s, -0.2)
    return J

# ---------------------------------------------------------------- trajectoires
def ch_hook(k):
    a = RM("auj", "hook"); f = RM("fosses0", "hook")
    if k < f: return [(0, C - 80, 1.75, "sad_stand", 180), (0.5, C - 80, 1.75, "sad_stand", 180), (f - 0.1, C - 80, 1.35, "walk", None), (30, C - 80, 1.35, "sad_stand", 180)]
    if k < a: return [(f, C - 60, 1.45, "dig", 110), (30, C - 60, 1.45, "dig", 110)]
    return [(a, C - 80, 1.6, "raise", 170), (a + 30, C - 80, 1.6, "raise", 170)]
def ch_abonne(k): return [(0, C - 760, 1.25, None, 90), (2.2, C - 300, 1.25, "walk", None), (2.4, C - 300, 1.25, "point", 120), (9, C - 300, 1.25, "point", 120)]
def ch_intro(k): return [(0, C - 600, 2.8, None, 120), (2.2, C - 260, 1.6, "walk", None), (2.3, C - 260, 1.6, "point", 120), (30, C - 260, 1.6, "point", 120)]
def ch_idee(k): return [(0, C - 520, 2.2, None, 120), (1.6, C - 330, 1.5, "walk", None), (1.7, C - 330, 1.5, "point", 120), (30, C - 330, 1.5, "point", 120)]
def ch_paris(k):
    p = RM("personne", "paris")
    return [(0, C - 500, 2.4, None, 120), (max(0.5, p - 0.1), C - 200, 1.6, "walk", None), (p, C - 200, 1.6, "point", 110), (p + 0.6, C - 200, 1.6, "sad_stand", 200), (30, C - 200, 1.6, "sad_stand", 200)]
def ch_ny(k): return [(0, C, 4.2, None, 180), (2.6, C - 40, 1.55, "walk", None), (2.7, C - 40, 1.55, "idle", 180), (30, C - 40, 1.55, "idle", 180)]
def ch_entreprise(k):
    p = RM("poussent", "entreprise")
    if k < p: return [(0, C - 360, 1.7, "point", 120), (30, C - 360, 1.7, "point", 120)]
    return [(p, C - 360, 1.7, "sad_stand", 200), (p + 1.4, C - 120, 1.15, "walk", None), (p + 30, C - 120, 1.15, "sad_stand", 180)]
def ch_fosses(k): return [(0, C - 60, 1.45, "dig", 110), (30, C - 60, 1.45, "dig", 110)]
def ch_doute(k): return [(0, C - 150, 1.45, "sad", 150), (30, C - 150, 1.45, "sad", 150)]
def ch_cri(k):
    p = RM("meme", "cri"); b = K["boom"] - SC["cri"]
    return [(0, C, 1.6, "sad", 180), (max(0.05, b), C, 1.6, "sad", 180), (b + 0.12, C, 1.6, "fist", 180), (p + 0.6, C, 1.6, "fist", 180), (p + 0.8, C, 1.6, "raise", 180), (p + 30, C, 1.6, "raise", 180)]
def ch_industriel(k): return [(0, C - 640, 2.4, None, 90), (1.4, C - 250, 1.7, "walk", None), (1.5, C - 250, 1.7, "point", 100), (30, C - 250, 1.7, "point", 100)]
def ch_expo(k): return [(0, C, 3.4, None, 180), (2.6, C, 1.5, "walk", None), (2.7, C, 1.5, "raise", 180), (30, C, 1.5, "raise", 180)]
def ch_incendie(k):
    p = RM("detruit", "incendie")
    return [(0, C + 140, 1.55, "idle", 180), (max(0.1, p), C + 140, 1.55, "idle", 180), (p + 0.25, C + 140, 1.55, "sad_stand", 180), (30, C + 140, 1.55, "sad_stand", 180)]
def ch_choix(k):
    c = RM("abandonnes1", "choix"); a = RM("reconstruis1", "choix")
    return [(0, C, 2.6, None, 180), (max(0.4, c - 0.3), C, 1.6, "walk", None), (c, C - 190, 1.5, "walk", None), (c + 0.1, C - 190, 1.5, "sad_stand", 200),
            (a - 0.4, C - 190, 1.5, "sad_stand", 200), (a, C + 190, 1.5, "run", None), (a + 0.1, C + 190, 1.5, "raise", 160), (30, C + 190, 1.5, "raise", 160)]
def ch_reconstruit(k): return [(0, C - 520, 2.3, None, 70), (0.9, C - 260, 1.6, "run", None), (1.0, C - 260, 1.6, "point", 100), (30, C - 260, 1.6, "point", 100)]
def ch_niagara(k): return [(0, C - 430, 1.7, "idle", 150), (30, C - 430, 1.7, "idle", 150)]
def ch_leg(k):
    a = RM("donne", "legende") - 0.3
    if k < a: return [(0, C - 400, 2.6, None, 160), (max(0.3, a), C, 1.6, "walk", None), (a + 0.05, C, 1.6, "idle", 180)]
    return [(a, C, 1.6, "raise", 180), (a + 30, C, 1.6, "raise", 180)]
CHAR.clear()
CHAR.update({"hook": ch_hook, "abonne": ch_abonne, "intro": ch_intro, "idee": ch_idee, "paris": ch_paris, "ny": ch_ny, "entreprise": ch_entreprise,
             "fosses": ch_fosses, "doute": ch_doute, "cri": ch_cri, "industriel": ch_industriel, "expo": ch_expo, "incendie": ch_incendie,
             "choix": ch_choix, "reconstruit": ch_reconstruit, "niagara": ch_niagara, "legende": ch_leg})

# ---------------------------------------------------------------- scènes
def s_hook(img, d, tg, k):
    ka = kM(tg, "auj"); kl = kM(tg, "lui0"); kd = kM(tg, "dehors0"); kf = kM(tg, "fosses0"); hit = 0.0
    if ka <= 0:
        img.paste(OFF45 if kf <= 0 else NY45_D)
        if kf <= 0:
            for i, (x, z) in enumerate(((C + 330, 2.0), (C + 560, 2.4))): MAN(img, x, z, 250, "point", tg + i)
            _H(img, "hook", k, tg); gate_n(img, kd + 0.15)
        else:
            _H(img, "hook", k, tg); ditch(img, tg, kf)
        topsh(img); d = ImageDraw.Draw(img); series_banner(d, tg); sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
        if kl <= 0:
            text(d, (W / 2, 330), "CHASSÉ DE TA", fit("CHASSÉ DE TA", int(118 * sc), 920), WHITE, BOLD, stroke=10, scol=BG)
            if tg > 0.3: text(d, (W / 2, 480), "PROPRE ENTREPRISE ?", fit("PROPRE ENTREPRISE ?", int(pop(tg - 0.3, 112, 0.25)), 940), ORANGE, BOLD, stroke=10, scol=BG)
        else:
            if kd > -0.2 and kf <= 0: hit = stamp(img, "MIS DEHORS", (W / 2, 400), 140, -4, kd + 0.2, RED2)
            if kf > -0.2: TX(ImageDraw.Draw(img), 300, "IL DOIT CREUSER", 96, WHITE, kf + 0.2); hit = max(hit, stamp(img, "DES FOSSÉS", (W / 2, 460), 140, -4, kf, NE2))
        return dict(hit=max(hit, max(0, 1 - tg / 0.25)), shake=hit * 0.7)
    img.paste(LAB45_G); tp = proj(C, 3.6); arcs45(img, tp[0], tp[1] - 700 / 3.6 - 10, tg, 6, 300, 1.0)
    _H(img, "hook", k, tg); topsh(img, 0.8); d = ImageDraw.Draw(img); TX(d, 260, "AUJOURD'HUI…", 104, WHITE, ka); kn = kM(tg, "nom0")
    if kn > -0.3: TX(d, 390, "SON NOM EST", 84, WHITE, kn + 0.3)
    ku = kM(tg, "unite0")
    if ku > -0.3: hit = stamp(img, "UNE UNITÉ DE MESURE", (W / 2, 520), 104, -4, ku + 0.3, GOLD)
    km = kM(tg, "monde0")
    if km > -0.3: TX(ImageDraw.Draw(img), 670, "DANS LE MONDE ENTIER", 74, AMBER, km + 0.3)
    return dict(hit=hit, flash=0.5 * max(0, 1 - ka / 0.25))

def s_abonne(img, d, tg, k):
    img.paste(NY45_D); dim(img, 0.3); hit = 0.0; _H(img, "abonne", k, tg); topsh(img, 0.6); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8); bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 320 - bh / 2, W / 2 + bw / 2, 320 + bh / 2), int(40 * sc), fill=RED); text(d, (W / 2 - bw / 2 + 90 * sc, 320), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 320), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 500, "DEMAIN · ÉPISODE 46", 74, GOLD, kd); ka = kM(tg, "acteur"); kv = kM(tg, "changer"); kch = kM(tg, "oscar")
        s1, s1b, s2 = "L'ACTEUR À QUI ON A DEMANDÉ", "DE CHANGER DE NOM…", "ET QUI A GAGNÉ L'OSCAR"
        if ka > 0: text(d, (W / 2, 598), typew(s1, ka, 30), fit(s1, 66, 900), WHITE, BOLD, stroke=6, scol=BG)
        if kv > -0.3: text(d, (W / 2, 690), typew(s1b, kv + 0.3, 30), fit(s1b, 80, 900), RED2, BOLD, stroke=6, scol=BG)
        if kch > 0: text(d, (W / 2, 784), typew(s2, kch, 30), fit(s2, 72, 900), GOLD, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

def s_intro(img, d, tg, k):
    img.paste(LAB45_D); tp = proj(C, 3.6); arcs45(img, tp[0], tp[1] - 700 / 3.6 - 10, tg, 3, 220, 0.7)
    _H(img, "intro", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); kh = kM(tg, "hist")
    TX(d, 300, "ILS ONT FAILLI ABANDONNER", 74, WHITE, k); TX(d, 420, "ÉPISODE 45", 110, GOLD, kM(tg, "ep")); TX(d, 560, "L'HISTOIRE VRAIE", 90, WHITE, kh)
    TX(d, 670, "DE L'INVENTEUR", 64, AMBER, kh - 0.3); TX(d, 752, "QU'ON A MIS DEHORS", 64, AMBER, kh - 0.5)
    return dict(hit=0.0)

def s_idee(img, d, tg, k):
    kf = kM(tg, "folle"); km = kM(tg, "moteur"); img.paste(VIL45); hit = 0.0
    _H(img, "idee", k, tg); motor45(img, C + 200, 1140, 230, tg, km + 0.2); topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 260, "UNE IDÉE", 100, WHITE, k + 0.1)
    if kf > -0.3: hit = stamp(img, "FOLLE", (W / 2, 400), 160, -5, kf + 0.3, NE2)
    if km > -0.3: TX(ImageDraw.Draw(img), 560, "UN MOTEUR À", 72, WHITE, km + 0.3); TX(ImageDraw.Draw(img), 650, "COURANT ALTERNATIF", 76, GOLD, kM(tg, "alternatif") + 0.3)
    return dict(hit=hit * 0.6)

def s_paris(img, d, tg, k):
    kp = kM(tg, "personne"); img.paste(PARIS_N if kp <= 0 else PARIS_N); hit = 0.0
    for i, (x, z) in enumerate(((C + 200, 2.0), (C + 430, 2.3), (C + 660, 2.7))): MAN(img, x, z, 250 if kp <= 0 else 70, "idle" if kp <= 0 else "walk", tg + i)
    _H(img, "paris", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 260, "À PARIS", 110, WHITE, k + 0.1)
    TX(d, 380, "IL VEUT CONVAINCRE", 76, AMBER, k - 0.3)
    if kp > -0.3: hit = stamp(img, "PERSONNE N'EN VEUT", (W / 2, 540), 104, -4, kp + 0.3, RED2)
    return dict(hit=hit * 0.8, shake=hit * 0.5)

def s_ny(img, d, tg, k):
    ky = kM(tg, "y1884"); kn = kM(tg, "newyork"); img.paste(NY45); hit = 0.0
    for i, (x, z, th) in enumerate(((C - 520, 2.4, 0), (C + 560, 3.0, 180), (C + 300, 4.6, 0))): MAN(img, x + 120 * math.sin(tg * 0.4 + i), z, 90 + th, "walk", tg + i)
    _H(img, "ny", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); badge(d, W / 2, 260, "1884", ky + 0.2, GOLD, 110)
    if kn > -0.3: TX(d, 440, "IL ARRIVE À", 84, WHITE, kn + 0.3); hit = stamp(img, "NEW YORK", (W / 2, 580), 140, -3, kn + 0.1, NE2)
    return dict(hit=hit * 0.6)

def s_entreprise(img, d, tg, k):
    ki = kM(tg, "invest"); kp = kM(tg, "poussent"); img.paste(OFF45 if kp <= 0 else OFF45); hit = 0.0
    for i, (x, z) in enumerate(((C + 250, 2.1), (C + 480, 2.5), (C + 680, 2.9))): MAN(img, x, z, 250, "point" if (kp > 0 and i == 0) else "idle", tg + i)
    _H(img, "entreprise", k, tg, item="sheet" if kp > 0 else None)
    if kp > 0: gate_n(img, kp - 0.6)
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 250, "SON ENTREPRISE", 96, WHITE, k + 0.1)
    if ki > -0.3: TX(d, 360, "AVEC DES INVESTISSEURS", 70, AMBER, ki + 0.3)
    if kp > -0.3: hit = stamp(img, "POUSSÉ DEHORS", (W / 2, 520), 130, -5, kp + 0.3, RED2)
    return dict(hit=hit * 0.8, shake=hit * 0.6)

def s_fosses(img, d, tg, k):
    kd = kM(tg, "dollars"); kj = kM(tg, "jour"); img.paste(NY45_D); _H(img, "fosses", k, tg); ditch(img, tg, k + 2); hit = 0.0
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 260, "PRESQUE FAUCHÉ", 96, WHITE, k + 0.1); TX(d, 370, "IL CREUSE DES FOSSÉS", 78, AMBER, kM(tg, "creuse") + 0.2)
    if kd > -0.4: counter_big(d, 540, 2, kd + 0.4, RED2, 220, " $")
    if kj > -0.2: TX(d, 700, "PAR JOUR", 96, ICE, kj + 0.2); hit = 0.5 if 0 < kd < 0.25 else 0.0
    return dict(hit=hit, shake=hit * 0.4)

def s_doute(img, d, tg, k):
    kr = kM(tg, "abandonne0"); img.paste(NY45_D); dim(img, 0.25); _H(img, "doute", k, tg); topsh(img); d = ImageDraw.Draw(img); hit = 0.0
    TX(d, 290, "BEAUCOUP AURAIENT…", 92, WHITE, k)
    if kr > -0.2: hit = stamp(img, "ABANDONNÉ", (W / 2, 450), 140, -4, kr + 0.2, ICE)
    return dict(hit=hit * 0.6)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); kr = kM(tg, "allumer"); c = (W / 2, 700); r = eout(max(0, kr) / 0.6) * 2400 if kr > 0 else 0
    img.paste(reveal(NYD_ARR, NYG_ARR, c, r)); rays(img, min(1, max(0, kr) / 0.4))
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.1, 1.5); burst(ImageDraw.Draw(img), c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    if kr > 0: tunnel(img, tg, max(0, 1 - kr / 1.1)); arcs45(img, W / 2, 700, tg, 7, 420, max(0, 1 - kr / 1.6))
    _H(img, "cri", k, tg); topsh(img, 0.7); d = ImageDraw.Draw(img); hit = max(0, 1 - kk / 0.3) if kk > 0 else 0; e = eout(kk / 0.15) if kk > 0 else 0
    km = kM(tg, "monde2"); x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr + 0.35) / 0.15)); a_, a2_, b_ = "ALORS IL VA", "ALLUMER LE MONDE", "QUAND MÊME !"
    f1 = fit(a_, 130, 880); f2 = pop(km, fit(b_, 130, 900), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0); st = 9 if cc == WHITE else 0
        if kb_ > 0: text(d, (x1 + o, 290), a_, f1, cc, BOLD, stroke=st, scol=BG)
        if kr > -0.05: text(d, (x2 - o, 430), a2_, fit(a2_, 124, 900), cc if cc != WHITE else GOLD, BOLD, stroke=st, scol=BG)
        if km > 0.15: text(d, (W / 2 - o, 580), b_, f2, cc, BOLD, stroke=st, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_industriel(img, d, tg, k):
    kb = kM(tg, "brevets2"); img.paste(OFF45_G); hit = 0.0
    MAN(img, C + 260, 1.75, 260, "point", tg); _H(img, "industriel", k, tg)
    dd = ImageDraw.Draw(img)
    for i in range(int(min(5, max(0, kb + 0.3) * 8))): sheet(dd, 300 + i * 120, 1560 - (i % 2) * 30, 0.5, 0.1 * math.sin(i * 2), glow=True)
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 260, "UN GRAND INDUSTRIEL", 84, WHITE, k + 0.1)
    if kb > -0.3: hit = stamp(img, "MISE SUR SES BREVETS", (W / 2, 420), 100, -4, kb + 0.3, GOLD)
    return dict(hit=hit * 0.6)

def s_expo(img, d, tg, k):
    ky = kM(tg, "y1893"); ki = kM(tg, "illumine"); hit = 0.0
    if ki <= 0: img.paste(FAIR45)
    else:
        u = min(1, ki / 0.8); img.paste(Image.blend(FAIR45, FAIR45_L, u))
    public(img, tg, "raise" if ki > 0 else "idle", 8); _H(img, "expo", k, tg)
    if ki > 0.5: fireworks(ImageDraw.Draw(img), tg, 0.6)
    topsh(img, 0.85); d = ImageDraw.Draw(img); badge(d, W / 2, 250, "1893", ky + 0.2, GOLD, 110)
    if ki > -0.3: TX(d, 430, "SON SYSTÈME ILLUMINE", 80, WHITE, ki + 0.3); hit = stamp(img, "UNE EXPOSITION ENTIÈRE", (W / 2, 570), 92, -3, kM(tg, "universelle") + 0.2, GOLD)
    return dict(hit=hit * 0.7, flash=0.35 * max(0, 1 - ki / 0.25) if ki > 0 else 0)

def s_incendie(img, d, tg, k):
    kd = kM(tg, "detruit"); kn = kM(tg, "notes"); km = kM(tg, "machines"); hit = 0.0
    if kd <= 0: img.paste(LAB45); tp = proj(C, 3.6); arcs45(img, tp[0], tp[1] - 700 / 3.6 - 10, tg, 3, 200, 0.6)
    else: img.paste(BURNT45)
    _H(img, "incendie", k, tg)
    if kd > -0.4: flames45(img, tg, min(1, (kd + 0.4) / 0.5)); burning_sheets(img, tg, max(0, kd))
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 250, "PUIS UN INCENDIE", 96, WHITE, k + 0.1)
    if kd > -0.3: hit = stamp(img, "DÉTRUIT SON LABO", (W / 2, 400), 112, -4, kd + 0.3, RED2)
    if kn > -0.3: TX(ImageDraw.Draw(img), 560, "TOUTES SES NOTES", 76, AMBER, kn + 0.3)
    if km > -0.3: TX(ImageDraw.Draw(img), 650, "TOUTES SES MACHINES", 76, AMBER, km + 0.3)
    return dict(hit=hit * 0.9, shake=hit * 0.7 + 0.15 * (kd > 0))

def duo45(img, tg, kc, ka):
    for x, s_, kk, col in ((285, "ABANDONNE", kc, ICE), (795, "RECONSTRUIS", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 225 * p, 84 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(70 * p), 400 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "abandonnes1"); ka = kM(tg, "reconstruis1"); ke = kM(tg, "ecris"); hit = 0.0; img.paste(BURNT45 if ka <= 0 else LAB45_G); _H(img, "choix", k, tg)
    if ka <= 0: flames45(img, tg, 0.35)
    topsh(img, 0.9); duo45(img, tg, kc, ka); d = ImageDraw.Draw(img); text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG); kq = kM(tg, "fumee")
    if kq > -0.8: TX(d, 400, "QUAND TOUT PART EN FUMÉE…", 64, WHITE, kq + 0.8)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_reconstruit(img, d, tg, k):
    img.paste(LAB45_D if k < 0.6 else LAB45); u = min(1, max(0, k) / 1.4); dd = ImageDraw.Draw(img)
    tp = coil45(dd, C + 230, 2.4, 640, 255, max(0.05, u))
    if u >= 0.98: arcs45(img, tp[0], tp[1], tg, 5, 260, 1.0)
    _H(img, "reconstruit", k, tg); topsh(img, 0.85); hit = stamp(img, "IL RECONSTRUIT", (W / 2, 330), 130, -4, kM(tg, "reconstruit2") + 0.3, GOLD)
    return dict(hit=hit * 0.7)

def s_niagara(img, d, tg, k):
    kn = kM(tg, "niagara"); kc = kM(tg, "courant"); kb = kM(tg, "buffalo"); hit = 0.0
    img.paste(NIA45 if kb <= 0 else Image.blend(NIA45, NIA45_L, min(1, kb / 0.6))); niagara_live(img, tg, k, kc)
    _H(img, "niagara", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 250, "UN AN PLUS TARD", 84, WHITE, k + 0.1)
    if kn > -0.3: hit = stamp(img, "LES CHUTES DU NIAGARA", (W / 2, 380), 92, -3, kn + 0.3, ICE)
    if kc > -0.3: TX(ImageDraw.Draw(img), 530, "ENVOIENT LE COURANT", 76, WHITE, kc + 0.3)
    if kb > -0.3: TX(ImageDraw.Draw(img), 620, "JUSQU'À BUFFALO", 84, GOLD, kb + 0.3)
    km = kM(tg, "idees2")
    if km > -0.3: TX(ImageDraw.Draw(img), 720, "AVEC SES IDÉES", 64, AMBER, km + 0.3)
    return dict(hit=hit * 0.6, flash=0.3 * max(0, 1 - kb / 0.2) if kb > 0 else 0)

def s_legende(img, d, tg, k):
    ka = kM(tg, "donne") + 0.3; hit = 0.0
    if ka <= 0:
        img.paste(NY45_D); _H(img, "legende", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img)
        TX(d, 270, "L'HOMME QU'ON", 100, WHITE, k + 0.1); TX(d, 400, "AVAIT MIS DEHORS…", 92, RED2, kM(tg, "dehors3") + 0.2); return dict(hit=0.0)
    img.paste(LAB45_G); tp = proj(C, 3.6); arcs45(img, tp[0], tp[1] - 700 / 3.6 - 10, tg, 7, 320, 1.0)
    stars_crowd(img, tg); rays(img, min(1, ka / 0.4) * 0.6); _H(img, "legende", k, tg); confetti(ImageDraw.Draw(img), ka * 0.4, 1.0)
    topsh(img, 0.85); d = ImageDraw.Draw(img); strike_text(d, 250, "MIS DEHORS", 96, ka)
    hit = stamp(img, "UNE UNITÉ DE MESURE", (W / 2, 400), 104, -4, ka, GOLD); kt = kM(tg, "tesla2")
    if kt > -0.4:
        d = ImageDraw.Draw(img); TX(d, 560, "PORTE SON NOM :", 70, WHITE, kt + 0.4)
        text(d, (W / 2, 700), "LE TESLA", pop(kt + 0.1, 150, 0.2), GOLD, BOLD, stroke=9, scol=BG)
    return dict(hit=hit, shake=hit * 0.5, flash=0.5 * max(0, 1 - ka / 0.2))

def s_question(img, d, tg, k):
    img.paste(BURNT45); dim(img, 0.3); MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0)
    dd = ImageDraw.Draw(img); tp = coil45(dd, C + 330, 1.9, 520, 255, 1.0); arcs45(img, tp[0], tp[1], tg, 4, 200, 0.8)
    gx, gy = proj(C + 150, 1.5); PIC(img, gx, gy, HREF / 1.5, 200, "raise", 0, tg)
    return dict(hit=0.0)

SCENES.clear()
SCENES.update({"hook": s_hook, "abonne": s_abonne, "intro": s_intro, "idee": s_idee, "paris": s_paris, "ny": s_ny, "entreprise": s_entreprise,
               "fosses": s_fosses, "doute": s_doute, "cri": s_cri, "industriel": s_industriel, "expo": s_expo, "incendie": s_incendie,
               "choix": s_choix, "reconstruit": s_reconstruit, "niagara": s_niagara, "legende": s_legende, "question": s_question, "logo": s_logo})

def _CAMF45(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1)); dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "cri":
        kb = max(0.0, tg - M("allumer", 99)); orb = math.sin(min(1, kb / 1.2) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    T_ = {"hook": (1.14, 1.05, 40, -30, 0.05, -0.05, -0.03), "abonne": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.0), "intro": (1.06, 1.18, 60, -60, -0.1, 0.08, 0.05),
          "idee": (1.04, 1.16, 60, -50, 0.08, -0.07, 0.03), "paris": (1.04, 1.12, -30, 30, 0.05, -0.05, -0.03), "ny": (1.16, 1.04, 0, 0, -0.06, 0.05, 0.02),
          "entreprise": (1.04, 1.12, 50, -50, -0.06, 0.06, 0.02), "fosses": (1.1, 1.04, -40, 40, 0.06, -0.06, 0.03), "doute": (1.24, 1.1, 60, -40, -0.07, 0.05, -0.04),
          "industriel": (1.04, 1.12, -40, 40, 0.05, -0.05, 0.02), "expo": (1.04, 1.14, 0, 0, -0.08, 0.06, 0.02), "incendie": (1.04, 1.14, 40, -40, 0.06, -0.05, 0.04),
          "choix": (1.04, 1.12, 0, 0, -0.04, 0.05, 0.02), "reconstruit": (1.04, 1.12, 40, -40, -0.07, 0.07, 0.03), "niagara": (1.1, 1.03, -30, 30, 0.05, -0.05, 0.02),
          "legende": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.02)}
    if typ not in T_: return None
    z0, z1, x0, x1, y0, y1, p = T_[typ]

# =============================================================== ép. 46 (27/12/2026) — Leonardo DiCaprio « On t'a dit de changer qui tu es ? »
# STYLE DÉFINITIF (néon + pictogramme 3D). NOUVEAU : carte de NOM (nametag46 : le nom est barré, remplacé par « ??? »), PHOTO D'ACTEUR (photo46 : portrait
# en pictogramme, déchirée en deux par le père, les moitiés qui tombent), rue de Los Angeles modeste (n_la46 : petites maisons basses, palmiers, collines, fils
# électriques), salon familial (n_home46), couloir d'auditions avec des portes qui se ferment et un compteur jusqu'à 100 + cartes « NON », plateau télé (n_tvset),
# salle de cérémonie dorée. Aucune statuette, aucun logo, aucun titre de film ; le nom proposé par l'agent n'est dit qu'à l'oral.
def _palm37(d, x, y, h, col=NE, a=255):
    top = (x + h * 0.12, y - h)
    d.line(((x, y), (x + h * 0.05, y - h * 0.5), top), fill=col + (a,), width=max(2, int(h / 60)))
    for ang in (-150, -115, -70, -30, 10):
        r = math.radians(ang); e = (top[0] + h * 0.32 * math.cos(r), top[1] + h * 0.32 * math.sin(r) + h * 0.12)
        mid = ((top[0] + e[0]) / 2, min(top[1], e[1]) - h * 0.06)
        d.line((top, mid, e), fill=col + (a,), width=max(2, int(h / 80)))
_palm43 = _palm; _palm = _palm37
CAST = n_casting(); CAST_D = n_casting(dark=True); BLV = n_boulevard(); THG = n_theatre(True)
_palm = _palm43
CAST_G = CAST.copy(); _glow(CAST_G, (0, 0, W, H), NE, 60, 80)
_dg = ImageDraw.Draw(CAST_G); r_ = np.random.default_rng(46)
for _ in range(200): xx, yy = r_.uniform(0, W), r_.uniform(200, HOR); _dg.ellipse((xx - 4, yy - 4, xx + 4, yy + 4), fill=(255, 235, 170))
CD46_ARR = np.asarray(CAST_D.convert("RGB")).astype(np.float32); CG46_ARR = np.asarray(CAST_G.convert("RGB")).astype(np.float32)
BLV_D = BLV.copy(); dim(BLV_D, 0.4, (0, 0, 0))
TV46 = n_tvset(True); TV46_D = n_tvset(False)

def series_banner(d, tg):
    if tg > 3.75 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 3.4) / 0.35); y = -150 + 275 * e - 300 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 46", 40, GOLD, MONO)

# ---------------------------------------------------------------- objets
def nametag46(img, cx, cy, k, tg, kx=0.0, kq=0.0, s=1.0):
    """carte de nom : le nom (lignes abstraites) apparaît, une croix rouge le barre, puis « ??? » s'écrit dessous"""
    if k <= 0: return
    a = min(1, k / 0.3); sc = s * (1 + 0.25 * (1 - eout(k / 0.25))); w_, h_ = 330 * sc, 190 * sc
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle((cx - w_, cy - h_, cx + w_, cy + h_), int(26 * sc), fill=(16, 14, 16, int(240 * a)), outline=NWH + (int(255 * a),), width=max(3, int(8 * sc)))
    d.rectangle((cx - w_, cy - h_, cx + w_, cy - h_ + 70 * sc), fill=NE + (int(255 * a),))
    text(d, (cx, cy - h_ + 36 * sc), "MON NOM", int(46 * sc), BG, BOLD)
    for i, ln in enumerate((0.75, 0.55)):
        y = cy - 10 * sc + i * 70 * sc; d.line((cx - w_ * ln, y, cx + w_ * ln * (0.9 if i else 1), y), fill=(255, 235, 200, int(255 * a)), width=max(3, int(16 * sc)))
    if kx > 0:
        u = eout(kx / 0.25)
        for sgn in (1, -1):
            d.line((cx - w_ * 0.85, cy - sgn * 90 * sc, cx - w_ * 0.85 + 1.7 * w_ * u, cy - sgn * 90 * sc + sgn * 180 * sc * u), fill=RED2 + (255,), width=max(4, int(22 * sc)))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(10))); img.alpha_composite(L)
    if kq > 0:
        dd = ImageDraw.Draw(img); text(dd, (cx, cy + h_ + 80 * sc), "???", pop(kq, int(120 * sc), 0.3), GOLD, BOLD, stroke=7, scol=BG)

def photo46(img, cx, cy, s, k, kt=0.0, tg=0.0):
    """photo d'acteur (portrait en pictogramme) ; kt > 0 : déchirée en deux, les moitiés s'écartent et tombent"""
    if k <= 0: return
    a = min(1, k / 0.3); w_, h_ = 230 * s, 300 * s
    P = Image.new("RGBA", (int(2 * w_) + 4, int(2 * h_) + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(P); ox, oy = w_ + 2, h_ + 2
    d.rectangle((2, 2, 2 * w_, 2 * h_), fill=(240, 232, 214, 255), outline=(255, 255, 255, 255), width=max(3, int(8 * s)))
    d.rectangle((24 * s, 24 * s, 2 * w_ - 24 * s, 2 * h_ - 90 * s), fill=(40, 34, 40, 255))
    d.ellipse((ox - 70 * s, oy - 190 * s, ox + 70 * s, oy - 50 * s), fill=NE + (255,))
    d.pieslice((ox - 170 * s, oy - 30 * s, ox + 170 * s, oy + 300 * s), 180, 360, fill=NE + (255,))
    for i in range(3): d.line((60 * s, 2 * h_ - 66 * s + i * 20 * s, 2 * w_ - (60 + 60 * i) * s, 2 * h_ - 66 * s + i * 20 * s), fill=(120, 110, 100, 255), width=max(2, int(6 * s)))
    if a < 1: P.putalpha(P.getchannel("A").point(lambda v: int(v * a)))
    if kt <= 0:
        img.alpha_composite(P, (int(cx - w_), int(cy - h_))); return
    u = eout(min(1, kt / 0.5)); fall = max(0, kt - 0.3) ** 2 * 900
    mid = P.width // 2; jag = [(mid + (14 * s if i % 2 else -14 * s), i * P.height / 10) for i in range(11)]
    for side in (-1, 1):
        m = Image.new("L", P.size, 0); md = ImageDraw.Draw(m)
        poly = ([(0, 0)] + jag + [(0, P.height)]) if side < 0 else ([(P.width, 0)] + jag + [(P.width, P.height)])
        md.polygon(poly, fill=255); half = Image.new("RGBA", P.size, (0, 0, 0, 0)); half.paste(P, (0, 0), m)
        half = half.rotate(-side * 22 * u, expand=True, resample=Image.BICUBIC)
        x = cx + side * 120 * s * u - half.width / 2; y = cy + fall - half.height / 2
        if y < H: img.alpha_composite(half, (int(x), int(y)))

def nocards46(img, tg, k, n):
    """cartes « NON » qui tombent les unes sur les autres (auditions ratées)"""
    d = ImageDraw.Draw(img); rr = np.random.default_rng(100)
    for i in range(int(n)):
        x = rr.uniform(150, W - 150); y = rr.uniform(1240, 1640); rot = rr.uniform(-25, 25)
        L = Image.new("RGBA", (260, 120), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
        dl.rounded_rectangle((4, 4, 256, 116), 16, fill=(30, 10, 14, 235), outline=RED2 + (255,), width=6); text(dl, (130, 60), "NON", 64, RED2, BOLD)
        L = L.rotate(rot, expand=True, resample=Image.BICUBIC); img.alpha_composite(L, (int(x - L.width / 2), int(y - L.height / 2)))

def doors46(d, k):
    """couloir d'auditions : portes de chaque côté qui fuient vers le fond"""
    for sd in (-1, 1):
        for z in (1.3, 1.9, 2.8, 4.2, 6.3):
            b = proj(C + sd * 620, z); s = 1 / z; dw, dh = 150 * s, 560 * s
            d.rectangle((b[0] - dw, b[1] - dh, b[0] + dw, b[1]), outline=NE + (230,), width=max(2, int(6 * s)))
            d.ellipse((b[0] - sd * dw * 0.7 - 8 * s, b[1] - dh * 0.5 - 8 * s, b[0] - sd * dw * 0.7 + 8 * s, b[1] - dh * 0.5 + 8 * s), fill=NE2 + (255,))

def chairs46(img, k, kx):
    """4 fauteuils de cérémonie vides marqués 1..4, une croix sur chacun"""
    d = ImageDraw.Draw(img)
    for i in range(4):
        if k * 5 < i: continue
        x = 190 + i * 233; y = 1500
        d.rounded_rectangle((x - 80, y - 130, x + 80, y + 40), 22, outline=GOLD, width=7); d.rectangle((x - 95, y + 10, x + 95, y + 60), outline=GOLD, width=7)
        text(d, (x, y - 50), str(i + 1), 70, GOLD, BOLD)
        if kx * 5 > i:
            d.line((x - 90, y - 140, x + 90, y + 70), fill=ICE, width=12); d.line((x + 90, y - 140, x - 90, y + 70), fill=ICE, width=12)

# ---------------------------------------------------------------- décors
def n_la46(dark=False, gold=False):
    """Los Angeles, quartier modeste : collines au fond, petites maisons basses à toit plat, palmiers hauts, fils électriques, voiture garée"""
    img, L = _nbase(0.8); d = ImageDraw.Draw(L)
    pts = [(x, HOR - 150 - 110 * abs(math.sin(x * 0.004 + 0.6)) - 40 * math.sin(x * 0.013)) for x in range(-20, W + 40, 30)]
    d.line(pts, fill=NE + (150,), width=4)
    for sd in (-1, 1):
        for z in (1.4, 2.1, 3.1, 4.6, 6.8):
            x0 = C + sd * 380; x1 = C + sd * 860; P = lambda x, zz, h: (proj(x, zz)[0], proj(x, zz)[1] - h / zz)
            hh = 300; q = [P(x0, z, 0), P(x0, z + 0.55, 0), P(x0, z + 0.55, hh), P(x0, z, hh)]
            d.polygon(q, fill=(8, 6, 6, 255), outline=NE + (255,))
            c = P(x0, z + 0.27, hh * 0.5); rr_ = 26 / z
            d.rectangle((c[0] - rr_, c[1] - rr_, c[0] + rr_, c[1] + rr_), fill=(255, 205, 120, 190), outline=NE2 + (220,))
        for z in (1.6, 2.6, 4.2):
            p = proj(C + sd * 960, z); _palm37(d, p[0], p[1], 1500 / z, NE2)
    for sd in (-1, 1):
        d.line([(proj(C + sd * 300, z)[0], proj(C + sd * 300, z)[1] - 700 / z) for z in (1.2, 9)], fill=NWH + (120,), width=3)
    img = _nfin(img, L)
    if gold: _glow(img, (0, 0, W, H), NE, 50, 80)
    if dark: dim(img, 0.4, (0, 0, 0))
    return img

def n_home46(dark=False):
    """salon familial le soir : canapé, lampe, fenêtre, petite table, cadre au mur"""
    img, L = _nbase(0.6); d = ImageDraw.Draw(L)
    d.rectangle((640, 300, 980, 640), outline=NE + (230,), width=6); d.line((810, 300, 810, 640), fill=NE + (150,), width=4); d.line((640, 470, 980, 470), fill=NE + (150,), width=4)
    d.rectangle((140, 360, 360, 560), outline=NE2 + (220,), width=5)
    _box(d, C - 900, C - 300, 2.0, 2.5, 160, NE2, 5)
    b = proj(C + 640, 2.2); d.line((b[0], b[1], b[0], b[1] - 330), fill=NE + (255,), width=5); d.polygon([(b[0] - 60, b[1] - 330), (b[0] + 60, b[1] - 330), (b[0] + 36, b[1] - 410), (b[0] - 36, b[1] - 410)], outline=NE2 + (255,))
    img = _nfin(img, L); _glow(img, (b[0] - 90, b[1] - 440, b[0] + 90, b[1] - 300), (255, 210, 140), 110, 40)
    if dark: dim(img, 0.4, (0, 0, 0))
    return img

def n_hall46(dark=False):
    """couloir d'auditions : murs, portes de chaque côté, chaises d'attente, néon au plafond"""
    img, L = _nbase(0.8); d = ImageDraw.Draw(L); doors46(d, 1)
    for z in np.arange(1.4, 8, 0.9):
        a_, b_ = proj(C - 260, z), proj(C + 260, z); y = HOR - 700 / z
        d.line((a_[0], y, b_[0], y), fill=NWH + (int(200 / z ** 0.5),), width=max(2, int(6 / z)))
    img = _nfin(img, L)
    if dark: dim(img, 0.42, (0, 0, 0))
    return img

LA46 = n_la46(); LA46_D = n_la46(dark=True); HOME46 = n_home46(); HOME46_D = n_home46(True); HALL46 = n_hall46(); HALL46_D = n_hall46(True)
CERE46 = n_cere(); CERE46_G = CERE46.copy(); _glow(CERE46_G, (0, 0, W, H), NE, 50, 80)

def _H(img, typ, k, tg, hs=1.0, item=None):
    xw, z, th, act, ph = track(k, CHAR[typ](k)); gx, gy = proj(xw, z); hpx = HREF * hs / z
    J = PIC(img, gx, gy, hpx, th, act, ph, tg, skirt=False)
    return J

# ---------------------------------------------------------------- trajectoires
def ch_hook(k):
    a = RM("auj", "hook")
    if k < a: return [(0, C - 120, 1.7, "idle", 150), (RM("nom0", "hook"), C - 120, 1.7, "idle", 150), (RM("nom0", "hook") + 0.4, C - 120, 1.7, "sad_stand", 170), (30, C - 120, 1.7, "sad_stand", 170)]
    return [(a, C - 300, 2.4, None, 180), (a + 1.0, C, 1.6, "walk", None), (a + 1.1, C, 1.6, "raise", 180), (a + 30, C, 1.6, "raise", 180)]
def ch_abonne(k): return [(0, C - 760, 1.25, None, 90), (2.2, C - 300, 1.25, "walk", None), (2.4, C - 300, 1.25, "point", 120), (9, C - 300, 1.25, "point", 120)]
def ch_intro(k): return [(0, C, 4.0, None, 180), (3.0, C, 1.6, "walk", None), (3.1, C, 1.6, "idle", 180), (30, C, 1.6, "idle", 180)]
def ch_enfance(k): return [(0, C - 560, 2.6, None, 120), (3.0, C - 160, 1.5, "walk", None), (3.1, C - 160, 1.5, "idle", 160), (30, C - 160, 1.5, "idle", 160)]
def ch_agent(k):
    p = RM("autre", "agent")
    return [(0, C - 260, 1.6, "idle", 120), (max(0.3, p), C - 260, 1.6, "idle", 120), (p + 0.3, C - 260, 1.6, "sad_stand", 150), (30, C - 260, 1.6, "sad_stand", 150)]
def ch_pere(k):
    g = RM("garde", "pere")
    if k < g: return [(0, C - 300, 1.7, "sad_stand", 120), (30, C - 300, 1.7, "sad_stand", 120)]
    return [(g, C - 300, 1.7, "fist", 160), (g + 30, C - 300, 1.7, "fist", 160)]
def ch_auditions(k): return [(0, C - 300, 1.3, "walk", None), (0.01, C - 300, 1.3, "walk", None), (4.2, C + 120, 4.0, "walk", None), (30, C + 120, 4.0, "idle", 0)]
def ch_doute(k): return [(0, C - 100, 1.45, "sit", 170), (30, C - 100, 1.45, "sit", 170)]
def ch_cri(k):
    b = K["boom"] - SC["cri"]
    return [(0, C, 1.6, "sit", 180), (max(0.05, b), C, 1.6, "sit", 180), (b + 0.15, C, 1.6, "fist", 180), (b + 0.9, C, 1.6, "fist", 0), (b + 1.0, C, 1.7, "walk", None), (b + 3.0, C, 3.6, "walk", None), (30, C, 3.6, "idle", 0)]
def ch_serie(k): return [(0, C - 520, 2.2, None, 120), (1.6, C - 220, 1.55, "walk", None), (1.7, C - 220, 1.55, "wave", 160), (30, C - 220, 1.55, "wave", 160)]
def ch_nomination(k): return [(0, C, 3.4, None, 180), (2.2, C, 1.6, "walk", None), (2.3, C, 1.6, "raise", 180), (30, C, 1.6, "raise", 180)]
def ch_choix(k):
    c = RM("changes1", "choix"); a = RM("restes1", "choix")
    return [(0, C, 2.6, None, 180), (max(0.4, c - 0.3), C, 1.6, "walk", None), (c, C - 190, 1.5, "walk", None), (c + 0.1, C - 190, 1.5, "sad_stand", 200),
            (a - 0.4, C - 190, 1.5, "sad_stand", 200), (a, C + 190, 1.5, "run", None), (a + 0.1, C + 190, 1.5, "fist", 160), (30, C + 190, 1.5, "fist", 160)]
def ch_reste(k): return [(0, C, 3.0, None, 180), (1.4, C, 1.5, "walk", None), (1.5, C, 1.5, "fist", 180), (30, C, 1.5, "fist", 180)]
def ch_echecs(k): return [(0, C - 80, 1.9, "sad_stand", 170), (RM("vides", "echecs"), C - 80, 1.9, "sad_stand", 170), (RM("vides", "echecs") + 0.4, C - 80, 1.9, "idle", 180), (30, C - 80, 1.9, "idle", 180)]
def ch_leg(k):
    a = RM("gagne", "legende") - 0.2
    if k < a: return [(0, C - 400, 2.6, None, 160), (max(0.3, a), C, 1.6, "walk", None), (a + 0.05, C, 1.6, "idle", 180)]
    return [(a, C, 1.6, "raise", 180), (a + 30, C, 1.6, "raise", 180)]
CHAR.clear()
CHAR.update({"hook": ch_hook, "abonne": ch_abonne, "intro": ch_intro, "enfance": ch_enfance, "agent": ch_agent, "pere": ch_pere, "auditions": ch_auditions,
             "doute": ch_doute, "cri": ch_cri, "serie": ch_serie, "nomination": ch_nomination, "choix": ch_choix, "reste": ch_reste, "echecs": ch_echecs, "legende": ch_leg})

# ---------------------------------------------------------------- scènes
def s_hook(img, d, tg, k):
    ka = kM(tg, "auj"); kl = kM(tg, "lui0"); kt = kM(tg, "treize"); kn = kM(tg, "nom0"); kj = kM(tg, "jamais0"); hit = 0.0
    if ka <= 0:
        img.paste(CAST_D); MAN(img, C + 330, 2.0, 230, "point" if kn > 0 else "idle", tg); _H(img, "hook", k, tg)
        topsh(img); d = ImageDraw.Draw(img); series_banner(d, tg); sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
        if kl <= 0:
            text(d, (W / 2, 330), "ON T'A DIT DE CHANGER", fit("ON T'A DIT DE CHANGER", int(104 * sc), 920), WHITE, BOLD, stroke=10, scol=BG)
            if tg > 0.3: text(d, (W / 2, 480), "QUI TU ES ?", fit("QUI TU ES ?", int(pop(tg - 0.3, 130, 0.25)), 940), ORANGE, BOLD, stroke=10, scol=BG)
        else:
            badge(d, W / 2, 300 if tg > 3.8 else 1000, "13 ANS", kt + 0.2, GOLD, 100)
            nametag46(img, W / 2, 620, kn + 0.3, tg, kx=kj + 0.1)
            if kj > -0.2: hit = stamp(img, "NE PASSERA JAMAIS", (W / 2, 900), 96, -4, kj + 0.2, RED2)
        return dict(hit=max(hit, max(0, 1 - tg / 0.25)), shake=hit * 0.7)
    img.paste(THG); public(img, tg, "raise", 8); _H(img, "hook", k, tg); topsh(img, 0.8); d = ImageDraw.Draw(img)
    TX(d, 260, "AUJOURD'HUI…", 104, WHITE, ka); ko = kM(tg, "oscar0")
    if ko > -0.3: hit = stamp(img, "MEILLEUR ACTEUR", (W / 2, 420), 120, -4, kM(tg, "acteur0") + 0.3, GOLD)
    if ko > -0.3: TX(ImageDraw.Draw(img), 580, "RÉCOMPENSÉ", 84, AMBER, ko + 0.3)
    return dict(hit=hit, flash=0.5 * max(0, 1 - ka / 0.25))

def s_abonne(img, d, tg, k):
    img.paste(BLV_D); hit = 0.0; _H(img, "abonne", k, tg); topsh(img, 0.6); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8); bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 320 - bh / 2, W / 2 + bw / 2, 320 + bh / 2), int(40 * sc), fill=RED); text(d, (W / 2 - bw / 2 + 90 * sc, 320), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 320), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 500, "DEMAIN · ÉPISODE 47", 74, GOLD, kd); ka = kM(tg, "foot"); kv = kM(tg, "jamais1"); kch = kM(tg, "buteur")
        s1, s1b, s2 = "LE FOOTBALLEUR QUE SON GRAND CLUB", "N'A JAMAIS FAIT JOUER…", "DEVENU MEILLEUR BUTEUR"
        if ka > 0: text(d, (W / 2, 598), typew(s1, ka, 30), fit(s1, 62, 900), WHITE, BOLD, stroke=6, scol=BG)
        if kv > -0.3: text(d, (W / 2, 690), typew(s1b, kv + 0.3, 30), fit(s1b, 78, 900), RED2, BOLD, stroke=6, scol=BG)
        if kch > 0: text(d, (W / 2, 784), typew(s2, kch, 30), fit(s2, 72, 900), GOLD, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

def s_intro(img, d, tg, k):
    img.paste(BLV); _H(img, "intro", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); kh = kM(tg, "hist")
    TX(d, 300, "ILS ONT FAILLI ABANDONNER", 74, WHITE, k); TX(d, 420, "ÉPISODE 46", 110, GOLD, kM(tg, "ep")); TX(d, 560, "L'HISTOIRE VRAIE", 90, WHITE, kh)
    TX(d, 670, "DE L'ACTEUR", 64, AMBER, kh - 0.3); TX(d, 752, "QUI A GARDÉ SON NOM", 64, AMBER, kh - 0.5)
    return dict(hit=0.0)

def s_enfance(img, d, tg, k):
    kl = kM(tg, "los"); kg = kM(tg, "argent"); kr = kM(tg, "reve"); ku = kM(tg, "aucun"); hit = 0.0
    img.paste(LA46 if ku <= 0 else LA46_D); _H(img, "enfance", k, tg)
    if ku > 0: gate_n(img, ku - 0.2)
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 250, "LOS ANGELES", 110, WHITE, kl + 0.2)
    if kg > -0.3 and ku <= -0.3: TX(d, 380, "TRÈS PEU D'ARGENT", 80, AMBER, kg + 0.3)
    if kr > -0.3 and ku <= -0.3: TX(d, 500, "IL RÊVE D'ÊTRE ACTEUR", 74, GOLD, kr + 0.3)
    if ku > -0.3: hit = stamp(img, "AUCUN AGENT", (W / 2, 470), 130, -4, ku + 0.3, RED2)
    return dict(hit=hit * 0.8, shake=hit * 0.5)

def s_agent(img, d, tg, k):
    ka = kM(tg, "accepte"); ko = kM(tg, "autre"); kn = kM(tg, "lenny"); hit = 0.0
    img.paste(OFF45); MAN(img, C + 260, 1.9, 230, "point" if ko > 0 else ("wave" if ka > 0 else "idle"), tg); _H(img, "agent", k, tg)
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 250, "UN AGENT ACCEPTE…", 90, WHITE, ka + 0.2)
    if ko > -0.3:
        nametag46(img, W / 2, 560, ko + 0.3, tg, kx=ko + 0.1, kq=kn)
        hit = stamp(img, "CHANGE DE NOM", (W / 2, 900), 120, -4, ko + 0.1, RED2) if ko < 1.2 else 0.0
    return dict(hit=hit * 0.8, shake=hit * 0.5)

def s_pere(img, d, tg, k):
    kd = kM(tg, "dechire"); kp = kM(tg, "photo"); kg = kM(tg, "garde"); hit = 0.0
    img.paste(HOME46); MAN(img, C + 260, 1.8, 240, "hold" if kd <= 0 else "fist", tg, 1.08); _H(img, "pere", k, tg)
    photo46(img, W / 2 + 120, 1050, 0.7, k + 0.2, kd + 0.05, tg)
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 250, "SON PÈRE", 110, WHITE, k + 0.1)
    if kd > -0.2: hit = stamp(img, "DÉCHIRE LA PHOTO", (W / 2, 400), 112, -4, kd + 0.2, RED2)
    if kg > -0.3: TX(ImageDraw.Draw(img), 580, "IL GARDE SON NOM", 92, GOLD, kg + 0.3)
    return dict(hit=hit * 0.9, shake=hit * 0.6)

def s_auditions(img, d, tg, k):
    ka = kM(tg, "an"); kc = kM(tg, "cent"); ks = kM(tg, "seul"); hit = 0.0
    img.paste(HALL46 if ks <= 0 else HALL46_D); _H(img, "auditions", k, tg)
    nocards46(img, tg, k, min(14, max(0, (kc + 0.6)) * 9))
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 250, "1 AN ET DEMI", 104, WHITE, ka + 0.3)
    if kc > -0.5:
        v = int(min(100, max(0, (kc + 0.5) / 0.7) * 100)); counter_big(d, 450, v, kc + 0.5, GOLD, 200, "+" if v >= 100 else "")
        TX(d, 590, "AUDITIONS", 80, AMBER, kc + 0.3)
    if ks > -0.3: hit = stamp(img, "PAS UN SEUL RÔLE", (W / 2, 740), 110, -4, ks + 0.3, RED2)
    return dict(hit=hit * 0.8, shake=hit * 0.6)

def s_doute(img, d, tg, k):
    kp = kM(tg, "pret"); img.paste(HALL46_D); dim(img, 0.25); _H(img, "doute", k, tg); topsh(img); d = ImageDraw.Draw(img); hit = 0.0
    TX(d, 290, "IL EST PRÊT", 100, WHITE, k)
    if kp > -0.2: hit = stamp(img, "À TOUT ARRÊTER", (W / 2, 450), 130, -4, kp + 0.4, ICE)
    return dict(hit=hit * 0.6)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); kr = kM(tg, "retourne"); c = (W / 2, 700); r = eout(max(0, kr) / 0.6) * 2400 if kr > 0 else 0
    img.paste(reveal(CD46_ARR, CG46_ARR, c, r)); rays(img, min(1, max(0, kr) / 0.4))
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.1, 1.5); burst(ImageDraw.Draw(img), c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    if kr > 0: tunnel(img, tg, max(0, 1 - kr / 1.1))
    _H(img, "cri", k, tg); topsh(img, 0.7); d = ImageDraw.Draw(img); hit = max(0, 1 - kk / 0.3) if kk > 0 else 0; e = eout(kk / 0.15) if kk > 0 else 0
    ks = kM(tg, "suivante"); x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kr + 0.35) / 0.15)); a_, a2_, b_ = "MAIS IL RETOURNE", "À L'AUDITION", "SUIVANTE !"
    f1 = fit(a_, 124, 900); f2 = pop(ks, fit(b_, 150, 900), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0); st = 9 if cc == WHITE else 0
        if kb_ > 0: text(d, (x1 + o, 290), a_, f1, cc, BOLD, stroke=st, scol=BG)
        if kr > -0.05: text(d, (x2 - o, 430), a2_, fit(a2_, 124, 900), cc if cc != WHITE else GOLD, BOLD, stroke=st, scol=BG)
        if ks > 0.05: text(d, (W / 2 - o, 590), b_, f2, cc, BOLD, stroke=st, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_serie(img, d, tg, k):
    kc = kM(tg, "cinema"); hit = 0.0
    if kc <= 0: img.paste(TV46)
    else: img.paste(CAST_G); clap(ImageDraw.Draw(img), W / 2 + 230, 1080, 0.9, op=max(0, 1 - kc / 0.3))
    _H(img, "serie", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img)
    if kc <= 0:
        TX(d, 250, "UN PETIT RÔLE", 104, WHITE, kM(tg, "petit") + 0.2); TX(d, 380, "DANS UNE SÉRIE TÉLÉ", 80, AMBER, kM(tg, "serie") + 0.3)
    else:
        hit = stamp(img, "PUIS LE CINÉMA", (W / 2, 320), 120, -4, kc + 0.2, GOLD)
    return dict(hit=hit * 0.7, flash=0.3 * max(0, 1 - kc / 0.2) if kc > 0 else 0)

def s_nomination(img, d, tg, k):
    kd = kM(tg, "dixneuf"); kn = kM(tg, "nomin1"); hit = 0.0
    img.paste(THG); public(img, tg, "raise" if kn > 0 else "idle", 8); _H(img, "nomination", k, tg)
    topsh(img, 0.85); d = ImageDraw.Draw(img); badge(d, W / 2, 260, "19 ANS", kd + 0.2, GOLD, 110)
    if kn > -0.3: hit = stamp(img, "1RE NOMINATION", (W / 2, 470), 120, -4, kn + 0.3, GOLD)
    return dict(hit=hit * 0.7)

def duo46(img, tg, kc, ka):
    for x, s_, kk, col in ((285, "CHANGE", kc, ICE), (795, "RESTE", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 225 * p, 84 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(76 * p), 400 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "changes1"); ka = kM(tg, "restes1"); ke = kM(tg, "ecris"); hit = 0.0; img.paste(CAST_D if ka <= 0 else CAST_G); _H(img, "choix", k, tg)
    topsh(img, 0.9); duo46(img, tg, kc, ka); d = ImageDraw.Draw(img); text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    TX(d, 400, "ON VEUT TE CHANGER…", 66, WHITE, k - 0.3)
    if ke > 0: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = 1 - q / 0.25
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_reste(img, d, tg, k):
    img.paste(BLV); _H(img, "reste", k, tg); topsh(img, 0.85); hit = stamp(img, "IL RESTE LUI", (W / 2, 330), 130, -4, kM(tg, "reste2") + 0.3, GOLD)
    return dict(hit=hit * 0.7)

def s_echecs(img, d, tg, k):
    kq = kM(tg, "quatre2"); kv = kM(tg, "vides"); img.paste(TH_D); _H(img, "echecs", k, tg); chairs46(img, k + 0.3, kq)
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 250, "4 NOMINATIONS", 104, WHITE, k + 0.1); hit = 0.0
    if kv > -0.3: hit = stamp(img, "LES MAINS VIDES", (W / 2, 420), 116, -4, kv + 0.3, ICE)
    return dict(hit=hit * 0.7)

def s_legende(img, d, tg, k):
    kg = kM(tg, "gagne") + 0.2; hit = 0.0; kv = kM(tg, "vingt")
    if kg <= 0:
        img.paste(CERE46); _H(img, "legende", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img)
        badge(d, W / 2, 280, "22 ANS", kv + 0.3, GOLD, 120); TX(d, 460, "APRÈS SA 1RE NOMINATION", 70, WHITE, kM(tg, "nomination") + 0.3 if False else k - 0.6); return dict(hit=0.0)
    img.paste(CERE46_G); stars_crowd(img, tg); rays(img, min(1, kg / 0.4) * 0.6); _H(img, "legende", k, tg); confetti(ImageDraw.Draw(img), kg * 0.4, 1.0)
    dd = ImageDraw.Draw(img); _fstar(dd, C, 1.25, 260 * min(1, kg / 0.4) + 1, GOLD, 8)
    topsh(img, 0.85); hit = stamp(img, "MEILLEUR ACTEUR", (W / 2, 330), 124, -4, kg, GOLD); ka = kM(tg, "avec")
    if ka > -0.3:
        d = ImageDraw.Draw(img); TX(d, 500, "AVEC LE NOM", 90, WHITE, ka + 0.3); TX(d, 610, "QU'ON VOULAIT LUI ENLEVER", 70, AMBER, kM(tg, "enlever") + 0.3)
    return dict(hit=hit, shake=hit * 0.5, flash=0.5 * max(0, 1 - kg / 0.2))

def s_question(img, d, tg, k):
    img.paste(CAST_D); dim(img, 0.3); MAN(img, C - 330, 1.5, 180, "sad_stand", tg, 1.0)
    gx, gy = proj(C + 150, 1.5); PIC(img, gx, gy, HREF / 1.5, 200, "fist", 0, tg)
    return dict(hit=0.0)

SCENES.clear()
SCENES.update({"hook": s_hook, "abonne": s_abonne, "intro": s_intro, "enfance": s_enfance, "agent": s_agent, "pere": s_pere, "auditions": s_auditions,
               "doute": s_doute, "cri": s_cri, "serie": s_serie, "nomination": s_nomination, "choix": s_choix, "reste": s_reste, "echecs": s_echecs,
               "legende": s_legende, "question": s_question, "logo": s_logo})

def _CAMF46(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1)); dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "cri":
        kb = max(0.0, tg - M("retourne", 99)); orb = math.sin(min(1, kb / 1.2) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    T_ = {"hook": (1.14, 1.05, 40, -30, 0.05, -0.05, -0.03), "abonne": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.0), "intro": (1.16, 1.04, 0, 0, -0.08, 0.06, 0.02),
          "enfance": (1.04, 1.16, 60, -50, 0.08, -0.07, 0.03), "agent": (1.04, 1.12, -30, 30, 0.05, -0.05, -0.03), "pere": (1.04, 1.14, 50, -50, -0.06, 0.06, 0.02),
          "auditions": (1.12, 1.03, 0, 0, 0.06, -0.06, 0.03), "doute": (1.24, 1.1, 60, -40, -0.07, 0.05, -0.04), "serie": (1.04, 1.12, -40, 40, 0.05, -0.05, 0.02),
          "nomination": (1.04, 1.14, 0, 0, -0.08, 0.06, 0.02), "choix": (1.04, 1.12, 0, 0, -0.04, 0.05, 0.02), "reste": (1.16, 1.04, 0, 0, -0.07, 0.07, 0.03),
          "echecs": (1.1, 1.03, -30, 30, 0.05, -0.05, 0.02), "legende": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.02)}
    if typ not in T_: return None
    z0, z1, x0, x1, y0, y1, p = T_[typ]
    return (lerp(z0, z1, u), lerp(x0, x1, u) + hh[0], hh[1], lerp(y0, y1, u), p, 0.0)
def CAMF(typ, k, tg): return _follow(typ, k, _CAMF46(typ, k, tg))


# =============================================================== ép. 48 (29/12/2026) — Céline Dion « Pas d'argent ? Et en plus, on se moque de toi ? »
# STYLE DÉFINITIF (néon + pictogramme 3D, HÉROÏNE). NOUVEAU : frigo vide qui s'ouvre (fridge48), lit où dorment 4 enfants (bed48), rangée de 14 enfants (kids48),
# marche dans la neige à Montréal (n_montreal + snow), cassette qui vole jusqu'au producteur (cassette48), maison « HYPOTHÉQUÉE » (house48),
# loge au miroir + rires « HA HA » + tampon VAMPIRE, cri = la scène sombre devient dorée et la voix fait trembler la salle (waves_), micro (pose sing + mic_),
# plateau de concours, grande salle + foule immense (sea), compteur 0 -> 200 MILLIONS. Aucun titre de chanson / film, aucune statuette, aucun drapeau ni logo.
MONT48 = n_montreal(); MONT48_D = MONT48.copy(); dim(MONT48_D, 0.4, (0, 0, 0))
BED48 = n_bedroom(); BED48_D = n_bedroom(True); HOME48_D = HOME46_D
REC48 = n_record(); STU48 = n_studio(); CON48 = n_contest(); ARE48_G = n_arena(gold=True); MIR48 = MIR.copy(); dim(MIR48, 0.25, (0, 0, 0))
TH48_D = TH_D; TH48_G = THG
TD_ARR = np.asarray(TH48_D.convert("RGB")).astype(np.float32); TG_ARR = np.asarray(TH48_G.convert("RGB")).astype(np.float32)

def series_banner(d, tg):
    if tg > 3.75 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 3.4) / 0.35); y = -150 + 275 * e - 300 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 48", 40, GOLD, MONO)

def _H(img, typ, k, tg, hs=1.0, mic=False):
    xw, z, th, act, ph = track(k, CHAR[typ](k)); gx, gy = proj(xw, z); hpx = HREF * hs / z
    J = PIC(img, gx, gy, hpx, th, act, ph, tg, skirt=True); s = hpx / 560
    if mic and act == "sing": mic_(ImageDraw.Draw(img), J["handR"][0], J["handR"][1], 1.4 * s)
    return J

# ---------------------------------------------------------------- objets
def fridge48(img, cx, by, s, k, tg):
    """frigo en fil de fer dont la porte s'ouvre sur des étagères VIDES (lumière froide qui clignote)"""
    d = ImageDraw.Draw(img); w_, h_ = 300 * s, 620 * s; x0, y0 = cx - w_ / 2, by - h_
    d.rounded_rectangle((x0, y0, x0 + w_, by), int(26 * s), fill=(8, 8, 12, 255), outline=NWH + (255,), width=max(3, int(8 * s)))
    u = eout(min(1, max(0, k) / 0.5))
    if u > 0:
        fl = 0.75 + 0.25 * math.sin(tg * 23) * math.sin(tg * 7)
        _glow(img, (x0 + 10 * s, y0 + 10 * s, x0 + w_ - 10 * s, by - 10 * s), (190, 220, 255), int(120 * u * fl), int(30 * s)); d = ImageDraw.Draw(img)
        for j in range(1, 4): yy = y0 + h_ * j / 4; d.line((x0 + 20 * s, yy, x0 + w_ - 20 * s, yy), fill=ICE + (255,), width=max(2, int(6 * s)))
    dx = w_ * (1 - u) + 40 * s * u   # la porte pivote vers la gauche
    d.polygon([(x0, y0), (x0 - dx * 0.0 + (w_ if u == 0 else 0), y0), (x0 + (w_ if u == 0 else 0), by), (x0, by)], outline=NE2 + (255,))
    if u > 0:
        px = x0 - 230 * s * u
        d.polygon([(x0, y0), (px, y0 + 40 * s * u), (px, by - 40 * s * u), (x0, by)], fill=(10, 9, 12, 255), outline=NE2 + (255,))
        d.line((px + 30 * s * u, y0 + 220 * s, px + 30 * s * u, y0 + 320 * s), fill=NE2 + (255,), width=max(3, int(8 * s)))
    else:
        d.line((x0 + w_ - 40 * s, y0 + 220 * s, x0 + w_ - 40 * s, y0 + 320 * s), fill=NE2 + (255,), width=max(3, int(8 * s)))
        d.line((x0, y0 + h_ * 0.34, x0 + w_, y0 + h_ * 0.34), fill=NWH + (200,), width=max(2, int(5 * s)))

def bed48(img, cx, by, s, tg, n=4):
    """grand lit où dorment 3–4 enfants serrés (têtes sur l'oreiller, couverture qui respire)"""
    d = ImageDraw.Draw(img); w_ = 620 * s
    d.rounded_rectangle((cx - w_ / 2, by - 260 * s, cx - w_ / 2 + 40 * s, by), int(10 * s), outline=NE + (255,), width=max(3, int(8 * s)))
    d.rounded_rectangle((cx - w_ / 2, by - 120 * s, cx + w_ / 2, by - 40 * s), int(14 * s), fill=(10, 8, 8, 255), outline=NE + (255,), width=max(3, int(8 * s)))
    for i in range(n):
        x = cx - w_ / 2 + 110 * s + i * (w_ - 170 * s) / max(1, n - 1) * 0.92; br = 4 * s * math.sin(tg * 2.2 + i * 1.3)
        d.ellipse((x - 38 * s, by - 200 * s - br, x + 38 * s, by - 124 * s - br), fill=NWH + (255,))
    d.rounded_rectangle((cx - w_ / 2 + 60 * s, by - 150 * s, cx + w_ / 2, by - 70 * s), int(30 * s), fill=(28, 20, 16, 255), outline=NE2 + (255,), width=max(3, int(7 * s)))
    for sd in (-1, 1): d.line((cx + sd * (w_ / 2 - 20 * s), by - 40 * s, cx + sd * (w_ / 2 - 20 * s), by + 10 * s), fill=NE + (255,), width=max(3, int(8 * s)))

def kids48(img, tg, k, n=14, y=1150):
    """rangée de 14 enfants (pictogrammes blancs) qui apparaissent un par un"""
    for i in range(n):
        kk = k - i * 0.06
        if kk <= 0: continue
        x = 120 + i * (W - 240) / (n - 1); hs = 0.22 + 0.012 * (i % 5) + (0.02 if i == n - 1 else 0)
        PIC(img, x, y, HREF * hs, 180, "idle", i * 0.7, tg, col=(NE if i == n - 1 else NWH), glow=(i == n - 1), refl=False, skirt=(i % 3 != 1))

def cassette48(img, x0, y0, x1, y1, k, tg):
    """cassette qui vole de la mère vers le producteur"""
    if k <= 0: return
    u = min(1, k / 1.1); e = eout(u); x = lerp(x0, x1, e); y = lerp(y0, y1, e) - math.sin(u * math.pi) * 220
    L = Image.new("RGBA", (260, 180), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle((10, 10, 250, 170), 16, fill=(12, 10, 10, 255), outline=NE2 + (255,), width=7); d.rectangle((50, 40, 210, 100), outline=NWH + (255,), width=5)
    for cx_ in (90, 170):
        d.ellipse((cx_ - 22, 48, cx_ + 22, 92), outline=NWH + (255,), width=5); a = tg * 6
        d.line((cx_, 70, cx_ + 18 * math.cos(a), 70 + 18 * math.sin(a)), fill=NWH + (255,), width=4)
    d.polygon([(70, 170), (90, 130), (170, 130), (190, 170)], outline=NE + (255,))
    L = L.rotate(-12 + 24 * math.sin(u * 3), expand=True, resample=Image.BICUBIC)
    _glow(img, (x - 140, y - 100, x + 140, y + 100), NE, 90, 26); img.alpha_composite(L, (int(x - L.width / 2), int(y - L.height / 2)))

def house48(img, cx, by, s, k, tg):
    """maison du producteur (fil de fer) + panneau « HYPOTHÉQUÉE » qui se plante devant"""
    d = ImageDraw.Draw(img); w_, h_ = 520 * s, 330 * s
    d.rectangle((cx - w_ / 2, by - h_, cx + w_ / 2, by), fill=(8, 7, 8, 255), outline=NE2 + (255,), width=max(3, int(8 * s)))
    d.polygon([(cx - w_ / 2 - 40 * s, by - h_), (cx, by - h_ - 210 * s), (cx + w_ / 2 + 40 * s, by - h_)], fill=(8, 7, 8, 255), outline=NE + (255,))
    d.line([(cx - w_ / 2 - 40 * s, by - h_), (cx, by - h_ - 210 * s), (cx + w_ / 2 + 40 * s, by - h_)], fill=NE + (255,), width=max(3, int(9 * s)))
    for xx in (-150, 110): d.rectangle((cx + xx * s, by - h_ + 70 * s, cx + (xx + 90) * s, by - h_ + 160 * s), fill=(255, 214, 130, 120), outline=NE + (255,), width=max(2, int(5 * s)))
    d.rectangle((cx - 45 * s, by - 170 * s, cx + 45 * s, by), outline=NE + (255,), width=max(3, int(6 * s)))
    if k > 0:
        e = eout(min(1, k / 0.35)); sx, sy = cx, by + 60 * s - 80 * s * (1 - e)
        d.line((sx, sy, sx, sy - 260 * s), fill=NWH + (255,), width=max(3, int(10 * s)))
        d.rounded_rectangle((sx - 230 * s, sy - 380 * s, sx + 230 * s, sy - 250 * s), int(16 * s), fill=(250, 246, 236, 255), outline=RED2 + (255,), width=max(3, int(8 * s)))
        text(d, (sx, sy - 315 * s), "HYPOTHÉQUÉE", fit("HYPOTHÉQUÉE", int(64 * s), 420 * s), (170, 20, 30), BOLD)

def dollar48(img, tg, k, n=7):
    """pièces / billets qui s'envolent de la maison vers le studio (financement du disque)"""
    if k <= 0: return
    d = ImageDraw.Draw(img)
    for i in range(n):
        q = (k * 0.7 + i / n) % 1.0; x = lerp(300, 820, q) + 40 * math.sin(tg * 3 + i); y = lerp(1050, 520, q) - 120 * math.sin(q * math.pi)
        a = int(255 * math.sin(math.pi * q)); d.ellipse((x - 26, y - 26, x + 26, y + 26), fill=(255, 210, 90, a), outline=(255, 240, 190, a), width=4)

def abc48(img, x, y, k, tg):
    """tableau « ABC » : elle apprend l'anglais"""
    if k <= 0: return
    d = ImageDraw.Draw(img); e = eout(min(1, k / 0.3))
    d.rounded_rectangle((x - 230 * e, y - 130 * e, x + 230 * e, y + 130 * e), 18, fill=(10, 14, 12, 255), outline=NWH, width=6)
    if e > 0.5:
        s_ = "ABC"; text(d, (x, y - 20), s_[: max(1, int(min(3, k * 6)))], 120, NE2, BOLD)
        text(d, (x, y + 80), "HELLO !", 48, NWH, BOLD)

def laughs48(img, tg, k, n=6):
    """rieurs (pictogrammes blancs) autour d'elle qui la montrent du doigt"""
    for i in range(n):
        sd = 1 if i % 2 else -1; j = i // 2
        MAN(img, C + sd * (430 + 170 * j), 1.75 + 0.3 * j, 180 + (80 if sd > 0 else -80), ("point", "laugh")[(i + j) % 2], tg + i * 0.37, 0.9, skirt=(i in (1, 4)))

def counter48(d, y, k, vmax, k0, col=GOLD, size=230):
    v = int(min(vmax, max(0, (k - k0) / 1.0) * vmax)); counter_big(d, y, v, k, col, size)

# ---------------------------------------------------------------- trajectoires
def ch_hook(k):
    a = RM("auj", "hook")
    if k < a: return [(0, C + 120, 1.7, "sad_stand", 200), (30, C + 120, 1.7, "sad_stand", 200)]
    return [(a, C, 2.2, None, 180), (a + 0.8, C, 1.55, "walk", None), (a + 0.9, C, 1.55, "sing", 180), (a + 30, C, 1.55, "sing", 180)]
def ch_abonne(k): return [(0, C - 760, 1.25, None, 90), (2.2, C - 300, 1.25, "walk", None), (2.4, C - 300, 1.25, "point", 120), (9, C - 300, 1.25, "point", 120)]
def ch_intro(k): return [(0, C, 4.0, None, 180), (3.0, C, 1.6, "walk", None), (3.1, C, 1.6, "sing", 180), (30, C, 1.6, "sing", 180)]
def ch_origine(k): return [(0, C + 420, 2.8, None, 250), (2.4, C - 40, 1.7, "walk", None), (2.5, C - 40, 1.7, "idle", 180), (30, C - 40, 1.7, "idle", 180)]
def ch_maison(k): return [(0, C + 200, 2.8, "sad_stand", 200), (30, C + 200, 2.8, "sad_stand", 200)]
def ch_froid(k): return [(0, C - 700, 1.9, None, 100), (6.0, C + 520, 1.6, "cold", None), (30, C + 900, 1.6, "cold", None)]
def ch_cassette(k):
    p = RM("producteur", "cassette")
    return [(0, C - 330, 1.75, "idle", 160), (max(0.3, p), C - 330, 1.75, "idle", 160), (p + 0.2, C - 330, 1.75, "point", 110), (30, C - 330, 1.75, "point", 110)]
def ch_hypo(k): return [(0, C - 520, 1.7, "idle", 150), (30, C - 520, 1.7, "idle", 150)]
def ch_moq(k):
    v = RM("vampire", "moqueries")
    return [(0, C, 2.4, None, 180), (1.2, C, 1.75, "walk", None), (1.3, C, 1.75, "idle", 180), (max(1.4, v), C, 1.75, "idle", 180), (v + 0.2, C, 1.75, "sad_stand", 180), (30, C, 1.75, "sad_stand", 180)]
def ch_cri(k):
    b = K["boom"] - SC["cri"]
    return [(0, C, 1.6, "sad_stand", 180), (max(0.05, b), C, 1.6, "sad_stand", 180), (b + 0.15, C, 1.6, "fist", 180), (b + 0.6, C, 1.6, "fist", 180), (b + 0.75, C, 1.6, "sing", 180), (30, C, 1.6, "sing", 180)]
def ch_travail(k):
    a = RM("anglais", "travail")
    if k < a - 0.2: return [(0, C - 150, 1.7, "sing", 170), (30, C - 150, 1.7, "sing", 170)]
    return [(a - 0.2, C - 150, 1.7, "walk", None), (a + 0.6, C - 250, 1.55, "book", 160), (a + 30, C - 250, 1.55, "book", 160)]
def ch_choix(k):
    c = RM("caches1", "choix"); a = RM("brilles1", "choix")
    return [(0, C, 2.6, None, 180), (max(0.4, c - 0.3), C, 1.6, "walk", None), (c, C - 190, 1.5, "walk", None), (c + 0.1, C - 190, 1.5, "sit", 200),
            (a - 0.4, C - 190, 1.5, "sit", 200), (a, C + 190, 1.5, "run", None), (a + 0.1, C + 190, 1.5, "sing", 170), (30, C + 190, 1.5, "sing", 170)]
def ch_concours(k): return [(0, C, 2.8, None, 180), (2.0, C, 1.6, "walk", None), (2.1, C, 1.6, "sing", 180), (30, C, 1.6, "sing", 180)]
def ch_leg(k): return [(0, C, 1.7, "sing", 180), (30, C, 1.7, "sing", 180)]
def ch_fin(k): return [(0, C, 1.7, "raise", 180), (30, C, 1.7, "raise", 180)]
CHAR.clear()
CHAR.update({"hook": ch_hook, "abonne": ch_abonne, "intro": ch_intro, "origine": ch_origine, "maison": ch_maison, "froid": ch_froid, "cassette": ch_cassette,
             "hypotheque": ch_hypo, "moqueries": ch_moq, "cri": ch_cri, "travail": ch_travail, "choix": ch_choix, "concours": ch_concours, "legende": ch_leg, "fin": ch_fin})

# ---------------------------------------------------------------- scènes
def s_hook(img, d, tg, k):
    ka = kM(tg, "auj"); km = kM(tg, "moque0"); ke = kM(tg, "elle0"); kf = kM(tg, "frigo"); hit = 0.0
    if ka <= 0:
        img.paste(HOME48_D); fridge48(img, C - 230, 1330, 0.95, kM(tg, "rien0") + 0.3, tg)
        if km > -0.2 and ke <= 0: laughs48(img, tg, km)
        _H(img, "hook", k, tg); topsh(img); d = ImageDraw.Draw(img); series_banner(d, tg); sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
        if ke <= 0:
            text(d, (W / 2, 330), "PAS D'ARGENT ?", fit("PAS D'ARGENT ?", int(120 * sc), 920), WHITE, BOLD, stroke=10, scol=BG)
            if km > -0.4: text(d, (W / 2, 480), "ET ON SE MOQUE DE TOI ?", fit("ET ON SE MOQUE DE TOI ?", int(pop(km + 0.4, 96, 0.25)), 940), ORANGE, BOLD, stroke=10, scol=BG)
            if km > 0: haha(img, tg, km)
        else:
            TX(d, 300 if tg > 3.8 else 420, "PETITE, PARFOIS…", 90, WHITE, ke + 0.2)
            if kf > -0.4: hit = stamp(img, "PLUS RIEN DANS LE FRIGO", (W / 2, 560), 96, -4, kf + 0.4, RED2)
        return dict(hit=max(hit, max(0, 1 - tg / 0.25)), shake=hit * 0.6)
    img.paste(ARE48_G); sea(img, tg, ka + 1.0); _H(img, "hook", k, tg, mic=True); topsh(img, 0.8); d = ImageDraw.Draw(img)
    TX(d, 260, "AUJOURD'HUI…", 104, WHITE, ka); kmi = kM(tg, "millions0")
    if kmi > -0.6:
        counter48(d, 440, kmi + 0.6, 200, 0, GOLD, 220); TX(d, 600, "MILLIONS D'ALBUMS", 86, AMBER, kmi + 0.3)
    return dict(hit=hit, flash=0.5 * max(0, 1 - ka / 0.25))

def s_abonne(img, d, tg, k):
    img.paste(CAST_D); hit = 0.0; _H(img, "abonne", k, tg); topsh(img, 0.6); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8); bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 320 - bh / 2, W / 2 + bw / 2, 320 + bh / 2), int(40 * sc), fill=RED); text(d, (W / 2 - bw / 2 + 90 * sc, 320), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 320), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain")
    if kd > 0:
        TX(d, 500, "DEMAIN · ÉPISODE 49", 74, GOLD, kd); ka = kM(tg, "entre"); kf = kM(tg, "refuse"); kr = kM(tg, "gagner")
        s1, s1b, s2 = "UN ENTREPRENEUR", "QUE TOUT LE MONDE A REFUSÉ…", "ET QUI A FINI PAR GAGNER"
        if ka > 0: text(d, (W / 2, 598), typew(s1, ka, 30), fit(s1, 66, 900), WHITE, BOLD, stroke=6, scol=BG)
        if kf > -0.3: text(d, (W / 2, 690), typew(s1b, kf + 0.6, 30), fit(s1b, 70, 900), RED2, BOLD, stroke=6, scol=BG)
        if kr > 0: text(d, (W / 2, 784), typew(s2, kr, 30), fit(s2, 70, 900), GOLD, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

def s_intro(img, d, tg, k):
    img.paste(TH48_G); _H(img, "intro", k, tg, mic=True); notes(img, tg, k, C, 1000, 8); topsh(img, 0.85); d = ImageDraw.Draw(img); kh = kM(tg, "hist")
    TX(d, 300, "ILS ONT FAILLI ABANDONNER", 74, WHITE, k); TX(d, 420, "ÉPISODE 48", 110, GOLD, kM(tg, "ep")); TX(d, 560, "L'HISTOIRE VRAIE", 90, WHITE, kh)
    TX(d, 670, "DE LA PETITE FILLE", 64, AMBER, kh - 0.3); TX(d, 752, "QUI N'AVAIT RIEN", 64, AMBER, kh - 0.5)
    return dict(hit=0.0)

def s_origine(img, d, tg, k):
    kq = kM(tg, "quebec"); k14 = kM(tg, "quatorze"); hit = 0.0
    img.paste(MONT48); snow(ImageDraw.Draw(img), tg, 0.8); kids48(img, tg, k14 + 0.2)
    if k14 <= 0: _H(img, "origine", k, tg)
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 260, "QUÉBEC", 120, WHITE, kq + 0.3)
    if k14 > -0.3: hit = stamp(img, "LA DERNIÈRE DE 14 ENFANTS", (W / 2, 430), 84, -4, k14 + 0.3, GOLD)
    return dict(hit=hit * 0.7)

def s_maison(img, d, tg, k):
    kt = kM(tg, "trois"); kj = kM(tg, "jamais"); hit = 0.0
    img.paste(BED48_D if kj > 0 else BED48); _H(img, "maison", k, tg); bed48(img, C - 60, 1250, 1.0 if kt > 0 else 0.85, tg, 4 if kt > 0 else 0)
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 260, "UNE TOUTE PETITE MAISON", 80, WHITE, k + 0.1)
    if kj <= -0.3:
        if kt > -0.3: TX(d, 380, "3 OU 4 DANS LE MÊME LIT", 80, AMBER, kt + 0.3)
    else:
        TX(d, 380, "ELLE LE DIRA :", 74, AMBER, kM(tg, "jamais") + 0.6)
        hit = stamp(img, "« ON N'AVAIT JAMAIS D'ARGENT »", (W / 2, 540), 74, -4, kj + 0.3, RED2)
    return dict(hit=hit * 0.7, shake=hit * 0.4)

def s_froid(img, d, tg, k):
    kg = kM(tg, "glacee"); kv = kM(tg, "vingtcinq"); hit = 0.0
    img.paste(MONT48_D if kv <= 0 else MONT48); snow(ImageDraw.Draw(img), tg, 1.6); _H(img, "froid", k, tg)
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 260, "L'HIVER", 110, ICE, k + 0.1)
    if kg > -0.3 and kv <= -0.3: hit = stamp(img, "MAISON GLACÉE", (W / 2, 430), 110, -4, kg + 0.3, ICE)
    if kv > -0.3:
        badge(d, W / 2, 450, "25 MIN", kv + 0.3, GOLD, 120); TX(ImageDraw.Draw(img), 640, "DE MARCHE POUR L'ÉCOLE", 72, WHITE, kM(tg, "ecole") + 0.3)
    return dict(hit=hit * 0.6)

def s_cassette(img, d, tg, k):
    kd = kM(tg, "douze"); ke = kM(tg, "enreg"); kp = kM(tg, "producteur"); hit = 0.0
    img.paste(REC48); MAN(img, C + 360, 2.3, 200, "idle" if kp <= 0.6 else "point", tg, 0.97); _H(img, "cassette", k, tg)
    gx, gy = proj(C - 330, 1.75); g2 = proj(C + 360, 2.3); cassette48(img, gx + 60, gy - 420, g2[0] - 40, g2[1] - 330, ke + 0.1, tg)
    topsh(img, 0.85); d = ImageDraw.Draw(img); badge(d, W / 2, 280, "12 ANS", kd + 0.2, GOLD, 110)
    TX(d, 470, "SA MÈRE ENVOIE SA VOIX", 76, WHITE, kM(tg, "mere") + 0.3)
    if kp > -0.3: TX(d, 580, "À UN PRODUCTEUR", 76, AMBER, kp + 0.3)
    return dict(hit=hit)

def s_hypo(img, d, tg, k):
    kh = kM(tg, "hypo"); kpa = kM(tg, "payer"); hit = 0.0
    img.paste(MONT48_D); house48(img, C - 20, 1260, 0.9, kh + 0.1, tg); dollar48(img, tg, kh - 0.3); _H(img, "hypotheque", k, tg)
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 260, "POUR PAYER SON 1ER DISQUE", 76, WHITE, kpa + 0.3)
    if kh > -0.3: hit = stamp(img, "IL HYPOTHÈQUE SA MAISON", (W / 2, 420), 92, -4, kh + 0.3, GOLD)
    return dict(hit=hit * 0.7)

def s_moqueries(img, d, tg, k):
    kp = kM(tg, "physique"); kd = kM(tg, "dents"); kv = kM(tg, "vampire"); kb = kM(tg, "belle"); hit = 0.0
    img.paste(MIR48); laughs48(img, tg, kp); _H(img, "moqueries", k, tg); haha(img, tg, kp, ICE, 8)
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 250, "ON SE MOQUE DE SON PHYSIQUE", 70, WHITE, kp + 0.3)
    if kd > -0.3 and kv <= -0.3: TX(d, 360, "DE SES DENTS", 96, AMBER, kd + 0.3)
    if kv > -0.3 and kb <= -0.4: hit = stamp(img, "« VAMPIRE »", (W / 2, 420), 150, -6, kv + 0.3, RED2)
    if kb > -0.4: TX(d, 360, "ELLE LE DIRA :", 74, AMBER, kb + 0.6); TX(d, 470, "« JE N'ÉTAIS PAS BELLE »", 84, WHITE, kb + 0.4)
    return dict(hit=hit * 0.9, shake=hit * 0.6)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); kr = kM(tg, "chanter"); c = (W / 2, 700); r = eout(max(0, kr) / 0.6) * 2400 if kr > 0 else 0
    img.paste(reveal(TD_ARR, TG_ARR, c, r)); rays(img, min(1, max(0, kr) / 0.4))
    rings(img, c, kr, 6, GOLD, 1050, 16, 0.1, 1.5); burst(ImageDraw.Draw(img), c[0], c[1], kr, 26, 520, (255, 240, 190), 3, 10)
    if kr > 0: tunnel(img, tg, max(0, 1 - kr / 1.1)); waves_(img, W / 2, 900, tg, kr, GOLD)
    _H(img, "cri", k, tg, mic=True); topsh(img, 0.7); d = ImageDraw.Draw(img); hit = max(0, 1 - kk / 0.3) if kk > 0 else 0; e = eout(kk / 0.15) if kk > 0 else 0
    km = kM(tg, "moqueries"); kf = kM(tg, "fort"); x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, kf + 0.35) / 0.15)); a_, a2_, b_ = "ELLE VA CHANTER", "PLUS FORT QUE", "LES MOQUERIES !"
    f1 = fit(a_, 130, 900); f3 = pop(km, fit(b_, 120, 940), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0); st = 9 if cc == WHITE else 0
        if kb_ > 0: text(d, (x1 + o, 290), a_, f1, cc, BOLD, stroke=st, scol=BG)
        if kf > -0.6: text(d, (x2 - o, 430), a2_, fit(a2_, 110, 900), cc if cc != WHITE else GOLD, BOLD, stroke=st, scol=BG)
        if km > 0.05: text(d, (W / 2 - o, 570), b_, f3, cc, BOLD, stroke=st, scol=BG)
    hr = max(0, 1 - kr / 0.3) if kr > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - kr * 2.6) if kr > 0 else 0)

def s_travail(img, d, tg, k):
    ka = kM(tg, "anglais"); hit = 0.0
    img.paste(STU48 if ka <= -0.2 else REC48); J = _H(img, "travail", k, tg, mic=True)
    if ka <= -0.2: notes(img, tg, k + 0.5, C - 150, 1000, 9); waves_(img, W / 2 - 150, 820, tg, k, NE2, 4, 600)
    else: abc48(img, C + 230, 1010, ka + 0.2, tg)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    if ka <= -0.2: hit = stamp(img, "ELLE TRAVAILLE SA VOIX", (W / 2, 320), 96, -4, k + 0.2, GOLD)
    else: hit = stamp(img, "ELLE APPREND L'ANGLAIS", (W / 2, 320), 96, -4, ka + 0.3, GOLD)
    return dict(hit=hit * 0.6)

def duo48(img, tg, kc, ka):
    for x, s_, kk, col in ((285, "CACHE", kc, ICE), (795, "BRILLE", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 225 * p, 84 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(80 * p), 400 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "caches1"); ka = kM(tg, "brilles1"); ke = kM(tg, "ecris"); kb = kM(tg, "brille1"); hit = 0.0
    img.paste(TH48_D if ka <= 0 else TH48_G); _H(img, "choix", k, tg, mic=True)
    if ka > 0: notes(img, tg, ka, C + 190, 1000, 8)
    topsh(img, 0.9); duo48(img, tg, kc, ka); d = ImageDraw.Draw(img); text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    TX(d, 400, "QUAND ON SE MOQUE DE TOI…", 64, WHITE, k - 0.3)
    if ke > 0 and kb <= -0.3: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    if kb > -0.3: hit = stamp(img, "ELLE BRILLE", (W / 2, 790), 120, -4, kb + 0.3, GOLD)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = max(hit, 1 - q / 0.25)
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_concours(img, d, tg, k):
    kv = kM(tg, "vingt"); kc = kM(tg, "concours"); hit = 0.0
    img.paste(CON48); _H(img, "concours", k, tg, mic=True); topsh(img, 0.85); d = ImageDraw.Draw(img)
    badge(d, W / 2, 280, "20 ANS", kv + 0.2, GOLD, 110)
    if kc > -0.3: TX(d, 470, "GRAND CONCOURS EUROPÉEN", 74, WHITE, kc + 0.3); TX(d, 570, "DE LA CHANSON", 74, AMBER, kc + 0.1)
    ke = kM(tg, "europeen") + 0.6
    if ke > 0: hit = stamp(img, "1RE PLACE", (W / 2, 740), 130, -4, ke, GOLD); confetti(ImageDraw.Draw(img), ke * 0.4, 0.8)
    return dict(hit=hit * 0.8, flash=0.3 * max(0, 1 - ke / 0.2) if ke > 0 else 0)

def s_legende(img, d, tg, k):
    kc = kM(tg, "chansons"); ko = kM(tg, "oscars"); kp = kM(tg, "plus3"); hit = 0.0
    img.paste(ARE48_G); sea(img, tg, k + 0.5); _H(img, "legende", k, tg, mic=True); topsh(img, 0.85); d = ImageDraw.Draw(img)
    if kp <= -0.3:
        badge(d, W / 2, 290, "2", kc + 0.3, GOLD, 120); TX(d, 470, "CHANSONS RÉCOMPENSÉES", 78, WHITE, kc + 0.2)
        if ko > -0.3: TX(d, 570, "PAR LE CINÉMA", 70, AMBER, ko + 0.3)
    else:
        counter48(d, 330, kp + 0.3, 200, 0, GOLD, 230); TX(d, 500, "MILLIONS D'ALBUMS", 90, AMBER, kp + 0.2)
        kv = kM(tg, "vendus")
        if kv > -0.3: hit = stamp(img, "VENDUS", (W / 2, 660), 130, -4, kv + 0.3, GOLD)
    return dict(hit=hit * 0.8, shake=hit * 0.3)

def s_fin(img, d, tg, k):
    kq = kM(tg, "quatre2")
    img.paste(ARE48_G); sea(img, tg, 2.0); rays(img, 0.5); _H(img, "fin", k, tg); confetti(ImageDraw.Draw(img), k * 0.4, 1.0)
    bed48(img, C, 1700, 0.55, tg, 4); topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 280, "LA PETITE FILLE", 104, WHITE, k + 0.2); TX(d, 400, "QUI DORMAIT À 4", 80, AMBER, kM(tg, "dormait") + 0.3); TX(d, 500, "DANS UN LIT", 80, AMBER, kq + 0.3)
    return dict(hit=0.3 * max(0, 1 - k / 0.25), flash=0.4 * max(0, 1 - k / 0.2))

def s_question(img, d, tg, k):
    img.paste(TH48_D); dim(img, 0.2); MAN(img, C - 330, 1.6, 180, "sit", tg, 1.0, skirt=True)
    gx, gy = proj(C + 150, 1.5); J = PIC(img, gx, gy, HREF / 1.5, 180, "sing", 0, tg, skirt=True); mic_(ImageDraw.Draw(img), J["handR"][0], J["handR"][1], 1.4 * (HREF / 1.5) / 560)
    return dict(hit=0.0)

SCENES.clear()
SCENES.update({"hook": s_hook, "abonne": s_abonne, "intro": s_intro, "origine": s_origine, "maison": s_maison, "froid": s_froid, "cassette": s_cassette,
               "hypotheque": s_hypo, "moqueries": s_moqueries, "cri": s_cri, "travail": s_travail, "choix": s_choix, "concours": s_concours,
               "legende": s_legende, "fin": s_fin, "question": s_question, "logo": s_logo})

def _CAMF48(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1)); dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "cri":
        kb = max(0.0, tg - M("chanter", 99)); orb = math.sin(min(1, kb / 1.2) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    T_ = {"hook": (1.14, 1.05, 40, -30, 0.05, -0.05, -0.03), "abonne": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.0), "intro": (1.16, 1.04, 0, 0, -0.08, 0.06, 0.02),
          "origine": (1.04, 1.16, 60, -50, 0.08, -0.07, 0.03), "maison": (1.2, 1.06, -40, 30, -0.06, 0.05, -0.03), "froid": (1.04, 1.1, -60, 60, 0.05, -0.05, 0.02),
          "cassette": (1.04, 1.12, -30, 30, 0.05, -0.05, -0.03), "hypotheque": (1.1, 1.03, 30, -30, 0.04, -0.04, 0.02), "moqueries": (1.24, 1.08, 40, -40, -0.07, 0.05, -0.04),
          "travail": (1.04, 1.12, -40, 40, 0.05, -0.05, 0.02), "choix": (1.04, 1.12, 0, 0, -0.04, 0.05, 0.02), "concours": (1.16, 1.04, 0, 0, -0.07, 0.07, 0.03),
          "legende": (1.04, 1.14, 0, 0, -0.08, 0.06, 0.02), "fin": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.02)}
    if typ not in T_: return None
    z0, z1, x0, x1, y0, y1, p = T_[typ]
    return (lerp(z0, z1, u), lerp(x0, x1, u) + hh[0], hh[1], lerp(y0, y1, u), p, 0.0)
def CAMF(typ, k, tg): return _follow(typ, k, _CAMF48(typ, k, tg))


# =============================================================== ép. 51 (01/01/2027) — Viola Davis « On t'a dit que tu étais remplaçable ? »
# STYLE DÉFINITIF (néon + pictogramme 3D, HÉROÏNE). Base = render_dion48.py (héroïne skirt=True, frigo vide, rieurs, théâtre sombre -> doré).
# NOUVEAU : POUBELLE en fil de fer dont le couvercle s'ouvre (trash51) et qu'elle fouille (pose « wash »), RATS qui traversent le sol (rats51),
# immeuble CONDAMNÉ (planches en croix sur les fenêtres + panneau, planks51), rangée de 6 enfants, rideau de théâtre qui s'OUVRE, couloir d'auditions
# + cartes « MÊME RÔLE » (roles51), grand TÉLÉPHONE qui sonne et affiche « INTERCHANGEABLE » (phone51), cri = théâtre sombre -> doré + projecteur,
# 4 TROPHÉES génériques qui s'allument un par un (masques du théâtre, écran de télé, étoile, disque) (trophies51). Aucun logo, aucune statuette
# reconnaissable, aucun nom de prix ni d'école à l'écran.
HOME51_D = HOME48_D; TH51 = TH; TH51_D = TH_D; TH51_G = THG
T51D_ARR = np.asarray(TH51_D.convert("RGB")).astype(np.float32); T51G_ARR = np.asarray(TH51_G.convert("RGB")).astype(np.float32)

def series_banner(d, tg):
    if tg > 3.75 or tg < 0.5: return
    e = eout((tg - 0.5) / 0.25); o = ease((tg - 3.4) / 0.35); y = -150 + 275 * e - 300 * o
    d.rounded_rectangle((90, y, W - 90, y + 130), 22, fill=(96, 24, 40), outline=GOLD, width=5)
    text(d, (W / 2, y + 45), "ILS ONT FAILLI ABANDONNER", fit("ILS ONT FAILLI ABANDONNER", 60, 860), WHITE, BOLD)
    text(d, (W / 2, y + 98), "ÉPISODE 51", 40, GOLD, MONO)

def _H(img, typ, k, tg, hs=1.0):
    xw, z, th, act, ph = track(k, CHAR[typ](k)); gx, gy = proj(xw, z); hpx = HREF * hs / z
    return PIC(img, gx, gy, hpx, th, act, ph, tg, skirt=True)

# ---------------------------------------------------------------- objets
def trash51(img, cx, by, s, k, tg, gold=False):
    """grande poubelle (benne) en fil de fer ; le couvercle se soulève, sacs qui dépassent"""
    d = ImageDraw.Draw(img); col = GOLD if gold else NWH; w_, h_ = 460 * s, 300 * s
    d.polygon([(cx - w_ / 2, by - h_), (cx + w_ / 2, by - h_), (cx + w_ / 2 - 30 * s, by), (cx - w_ / 2 + 30 * s, by)], fill=(8, 8, 10, 255), outline=col + (255,))
    d.line([(cx - w_ / 2, by - h_), (cx + w_ / 2, by - h_), (cx + w_ / 2 - 30 * s, by), (cx - w_ / 2 + 30 * s, by), (cx - w_ / 2, by - h_)], fill=col + (255,), width=max(3, int(8 * s)))
    for j in (1, 2): d.line((cx - w_ / 2 + 20 * s * j, by - h_ + 70 * s * j, cx + w_ / 2 - 20 * s * j, by - h_ + 70 * s * j), fill=NE + (200,), width=max(2, int(5 * s)))
    for sd in (-1, 1): d.ellipse((cx + sd * (w_ / 2 - 60 * s) - 18 * s, by - 8 * s, cx + sd * (w_ / 2 - 60 * s) + 18 * s, by + 28 * s), outline=NE2 + (255,), width=max(2, int(5 * s)))
    u = eout(min(1, max(0, k) / 0.5)); a = math.radians(-lerp(0, 58, u) + 3 * math.sin(tg * 5) * u)
    hx, hy = cx - w_ / 2, by - h_                                   # charnière côté gauche
    px, py = hx + math.cos(a) * w_, hy + math.sin(a) * w_
    d.line((hx, hy, px, py), fill=NE2 + (255,), width=max(3, int(10 * s)))
    d.line((hx, hy - 14 * s, px + math.sin(a) * 14 * s, py - 14 * s), fill=NE2 + (170,), width=max(2, int(5 * s)))
    if u > 0.2:
        for i, (ox, r_) in enumerate(((-110, 60), (10, 72), (120, 55))):
            yy = by - h_ - r_ * 0.35 * u
            d.ellipse((cx + ox * s - r_ * s, yy - r_ * 0.8 * s, cx + ox * s + r_ * s, yy + r_ * 0.6 * s), fill=(14, 12, 12, 255), outline=NE + (230,), width=max(2, int(5 * s)))
            d.line((cx + ox * s - 10 * s, yy - r_ * 0.8 * s, cx + ox * s + 12 * s, yy - r_ * 0.8 * s - 20 * s), fill=NE + (230,), width=max(2, int(4 * s)))

def rats51(img, tg, k, n=5, y0=1380):
    """petits rats (fil de fer blanc) qui traversent le sol"""
    if k <= 0: return
    d = ImageDraw.Draw(img)
    for i in range(n):
        sp = 260 + 70 * i; sd = 1 if i % 2 else -1; q = ((tg * sp / 1300) + i * 0.29) % 1.0
        x = lerp(-120, W + 120, q) if sd > 0 else lerp(W + 120, -120, q); y = y0 + 90 * i; s = 0.9 + 0.15 * (i % 3)
        b = 4 * math.sin(tg * 24 + i)
        d.ellipse((x - 46 * s, y - 24 * s + b, x + 46 * s, y + 14 * s + b), fill=(10, 10, 12, 255), outline=NWH + (255,), width=4)
        hx = x + sd * 50 * s; d.polygon([(hx, y - 14 * s + b), (hx + sd * 34 * s, y - 2 * s + b), (hx, y + 8 * s + b)], fill=(10, 10, 12, 255), outline=NWH + (255,))
        d.ellipse((hx - 6 * s, y - 30 * s + b, hx + 10 * s, y - 14 * s + b), outline=NWH + (255,), width=3)
        d.ellipse((hx + sd * 14 * s - 3, y - 8 * s + b - 3, hx + sd * 14 * s + 3, y - 8 * s + b + 3), fill=RED2 + (255,))
        tx = x - sd * 46 * s; d.line([(tx - sd * 60 * s * t_, y + b - 20 * s * math.sin(t_ * 3 + tg * 8)) for t_ in np.linspace(0, 1, 8)], fill=NWH + (230,), width=3)
        for f in (-20, 20): ph = math.sin(tg * 30 + f + i); d.line((x + f * s, y + 10 * s + b, x + f * s + 10 * ph, y + 26 * s), fill=NWH + (220,), width=3)

def planks51(img, k):
    """fenêtres barrées de planches en croix + panneau « CONDAMNÉ »"""
    if k <= 0: return
    d = ImageDraw.Draw(img); e = eout(min(1, k / 0.4))
    for i, (x, y) in enumerate(((250, 470), (830, 470), (250, 700), (830, 700))):
        if e * 4 < i: continue
        w_, h_ = 150, 120
        d.line((x - w_, y - h_, x + w_, y + h_), fill=NE + (255,), width=16); d.line((x + w_, y - h_, x - w_, y + h_), fill=NE + (255,), width=16)
        for yy in (y - 60, y + 60): d.line((x - w_ - 10, yy, x + w_ + 10, yy + 8), fill=NE2 + (255,), width=12)
    if e > 0.5:
        sy = 600 - 60 * (1 - eout((e - 0.5) * 2))
        d.rounded_rectangle((C - 250, sy - 70, C + 250, sy + 70), 14, fill=(250, 246, 236, 255), outline=RED2 + (255,), width=8)
        text(d, (C, sy), "CONDAMNÉ", 86, (170, 20, 30), BOLD)

def roles51(img, tg, k, n):
    """cartes « MÊME RÔLE » qui tombent les unes sur les autres"""
    d = ImageDraw.Draw(img); rr = np.random.default_rng(51)
    for i in range(int(n)):
        x = rr.uniform(170, W - 170); y = rr.uniform(1250, 1650); rot = rr.uniform(-22, 22)
        L = Image.new("RGBA", (340, 130), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
        dl.rounded_rectangle((4, 4, 336, 126), 16, fill=(24, 18, 12, 235), outline=AMBER + (255,), width=6); text(dl, (170, 65), "MÊME RÔLE", 54, AMBER, BOLD)
        L = L.rotate(rot, expand=True, resample=Image.BICUBIC); img.alpha_composite(L, (int(x - L.width / 2), int(y - L.height / 2)))

def phone51(img, cx, cy, s, k, tg, word, kw):
    """téléphone générique qui vibre ; une bulle affiche le mot entendu"""
    if k <= 0: return
    a = eout(min(1, k / 0.4)); sh = 9 * math.sin(tg * 55) * (1 if kw <= 0 else max(0, 1 - kw / 0.3)); s = s * (0.7 + 0.3 * a)
    _glow(img, (cx - 240 * s, cy - 380 * s, cx + 240 * s, cy + 380 * s), (180, 220, 255), int(110 * a), 36); d = ImageDraw.Draw(img)
    d.rounded_rectangle((cx - 150 * s + sh, cy - 290 * s, cx + 150 * s + sh, cy + 290 * s), int(40 * s), fill=(12, 12, 16), outline=NWH, width=max(3, int(8 * s)))
    d.rounded_rectangle((cx - 128 * s + sh, cy - 250 * s, cx + 128 * s + sh, cy + 240 * s), int(18 * s), fill=(20, 30, 50))
    d.ellipse((cx - 50 * s + sh, cy - 150 * s, cx + 50 * s + sh, cy - 50 * s), outline=NWH, width=max(3, int(6 * s)))
    d.rounded_rectangle((cx - 80 * s + sh, cy - 40 * s, cx + 80 * s + sh, cy + 20 * s), int(28 * s), outline=NWH, width=max(3, int(6 * s)))
    text(d, (cx + sh, cy + 110 * s), "AGENT", int(46 * s), NE2, BOLD)
    for i in range(3):
        r = (70 + i * 45 + (tg * 140) % 45) * s
        d.arc((cx + 120 * s - r, cy - 290 * s - r, cx + 120 * s + r, cy - 290 * s + r), 290, 360, fill=NE2, width=max(3, int(6 * s)))
    if kw > -0.2:
        e = eout(min(1, max(0, kw + 0.2) / 0.3)); bw = 470 * e; by = cy - 420 * s
        if bw > 20:
            d.rounded_rectangle((C - bw, by - 80 * e, C + bw, by + 80 * e), 30, fill=(250, 246, 236), outline=RED2, width=8)
            d.polygon([(cx - 30 * s, by + 76 * e), (cx + 30 * s, by + 76 * e), (cx, by + 130 * e)], fill=(250, 246, 236))
            if e > 0.6: text(d, (C, by), word, fit(word, 86, 2 * bw - 60), (170, 20, 30), BOLD)

def bubble51(d, y, word, kw):
    if kw <= -0.2: return
    e = eout(min(1, (kw + 0.2) / 0.3)); bw = 440 * e
    if bw < 20: return
    d.rounded_rectangle((C - bw, y - 80 * e, C + bw, y + 80 * e), 30, fill=(250, 246, 236), outline=RED2, width=8)
    d.polygon([(C + 120, y + 76 * e), (C + 190, y + 76 * e), (C + 170, y + 140 * e)], fill=(250, 246, 236))
    if e > 0.6: text(d, (C, y), word, fit(word, 80, 2 * bw - 70), (170, 20, 30), BOLD)

def _icon51(d, i, x, y, s, col):
    if i == 0:   # masques du théâtre
        for sd, sm in ((-1, 1), (1, -1)):
            mx = x + sd * 26 * s; d.ellipse((mx - 30 * s, y - 36 * s, mx + 30 * s, y + 36 * s), outline=col, width=max(2, int(5 * s)))
            d.arc((mx - 16 * s, y - 2 * s + (0 if sm > 0 else 14 * s), mx + 16 * s, y + 22 * s + (0 if sm > 0 else 14 * s)), 20 if sm > 0 else 200, 160 if sm > 0 else 340, fill=col, width=max(2, int(4 * s)))
    elif i == 1:  # écran de télé
        d.rounded_rectangle((x - 46 * s, y - 32 * s, x + 46 * s, y + 30 * s), int(8 * s), outline=col, width=max(2, int(5 * s)))
        d.line((x - 20 * s, y - 52 * s, x, y - 32 * s), fill=col, width=max(2, int(4 * s))); d.line((x + 20 * s, y - 52 * s, x, y - 32 * s), fill=col, width=max(2, int(4 * s)))
    elif i == 2:  # étoile (cinéma)
        r = 42 * s; pts = [(x + (r if j % 2 == 0 else r * 0.42) * math.cos(-math.pi / 2 + j * math.pi / 5), y + (r if j % 2 == 0 else r * 0.42) * math.sin(-math.pi / 2 + j * math.pi / 5)) for j in range(10)]
        d.line(pts + [pts[0]], fill=col, width=max(2, int(5 * s)))
    else:        # disque (livre audio)
        d.ellipse((x - 40 * s, y - 40 * s, x + 40 * s, y + 40 * s), outline=col, width=max(2, int(5 * s))); d.ellipse((x - 10 * s, y - 10 * s, x + 10 * s, y + 10 * s), fill=col)

def trophies51(img, tg, ks, y=1500, s=1.0):
    """4 socles : chaque trophée générique s'allume quand son k > 0 (ks = liste de 4 k)"""
    for i, kk in enumerate(ks):
        x = 225 + i * 210; on = kk > 0; col = GOLD if on else (70, 60, 50)
        if on: _glow(img, (x - 120 * s, y - 330 * s, x + 120 * s, y + 60 * s), GOLD, int(150 * min(1, kk / 0.3)), 30)
        d = ImageDraw.Draw(img); p = 1 + (0.25 * math.exp(-kk * 7) if on else 0)
        d.rounded_rectangle((x - 95 * s, y - 20 * s, x + 95 * s, y + 50 * s), int(10 * s), fill=(10, 9, 8), outline=col, width=max(3, int(6 * s)))
        if on: _TR2(d, x, y - 150 * s * p, 0.55 * s * p, GOLD)
        else: d.rounded_rectangle((x - 50 * s, y - 250 * s, x + 50 * s, y - 40 * s), int(20 * s), outline=col, width=4)
        _icon51(d, i, x, y + 15 * s + 95 * s, 0.75 * s, col)

# ---------------------------------------------------------------- trajectoires
def ch_hook(k):
    a = RM("auj", "hook"); e = RM("elle0", "hook")
    if k < e: return [(0, C + 260, 1.75, "sad_stand", 200), (30, C + 260, 1.75, "sad_stand", 200)]
    if k < a: return [(e, C + 260, 1.75, "walk", None), (e + 0.6, C + 180, 1.7, "walk", None), (e + 0.7, C + 180, 1.7, "wash", 200), (30, C + 180, 1.7, "wash", 200)]
    return [(a, C, 2.6, None, 180), (a + 1.0, C, 1.6, "walk", None), (a + 1.1, C, 1.6, "raise", 180), (a + 30, C, 1.6, "raise", 180)]
def ch_abonne(k): return [(0, C - 760, 1.25, None, 90), (2.2, C - 300, 1.25, "walk", None), (2.4, C - 300, 1.25, "point", 120), (9, C - 300, 1.25, "point", 120)]
def ch_intro(k): return [(0, C, 4.0, None, 180), (3.0, C, 1.6, "walk", None), (3.1, C, 1.6, "wave", 180), (30, C, 1.6, "wave", 180)]
def ch_origine(k):
    c = RM("cinquieme", "origine")
    return [(0, C - 650, 2.2, None, 80), (max(1.0, c - 0.2), C - 120, 1.8, "walk", None), (c, C - 120, 1.8, "idle", 180), (30, C - 120, 1.8, "idle", 180)]
def ch_faim(k): return [(0, C + 260, 1.8, "sad_stand", 200), (30, C + 260, 1.8, "sad_stand", 200)]
def ch_ecole(k): return [(0, C, 2.4, None, 180), (1.0, C, 1.75, "walk", None), (1.1, C, 1.75, "sad_stand", 180), (30, C, 1.75, "sad_stand", 180)]
def ch_theatre(k):
    a = RM("accroche", "theatre")
    return [(0, C, 3.4, None, 180), (max(1.2, a - 0.4), C, 1.7, "walk", None), (max(1.3, a - 0.3), C, 1.7, "idle", 180), (max(1.4, a), C, 1.7, "idle", 180),
            (a + 0.1, C, 1.7, "dance", 180), (30, C, 1.7, "dance", 180)]
def ch_art(k): return [(0, C - 500, 1.5, None, 60), (2.6, C + 50, 2.9, "walk", None), (2.7, C + 50, 2.9, "book", 180), (30, C + 50, 2.9, "book", 180)]
def ch_aud(k): return [(0, C, 1.3, None, 0), (3.2, C, 3.3, "walk", None), (3.3, C, 3.3, "idle", 180), (4.2, C, 3.3, "idle", 180), (4.3, C, 3.3, "sad_stand", 180), (30, C, 3.3, "sad_stand", 180)]
def ch_casting(k):
    r = RM("rempl2", "casting")
    return [(0, C - 300, 1.7, "idle", 150), (max(0.2, r), C - 300, 1.7, "idle", 150), (r + 0.2, C - 300, 1.7, "sad_stand", 160), (30, C - 300, 1.7, "sad_stand", 160)]
def ch_cri(k):
    b = K["boom"] - SC["cri"]
    return [(0, C, 1.6, "sad_stand", 180), (max(0.05, b), C, 1.6, "sad_stand", 180), (b + 0.15, C, 1.6, "fist", 180), (b + 0.7, C, 1.6, "fist", 180), (b + 0.85, C, 1.6, "raise", 180), (30, C, 1.6, "raise", 180)]
def ch_choix(k):
    c = RM("tais1", "choix"); a = RM("prouves1", "choix")
    return [(0, C, 2.6, None, 180), (max(0.4, c - 0.3), C, 1.6, "walk", None), (c, C - 190, 1.5, "walk", None), (c + 0.1, C - 190, 1.5, "sad_stand", 200),
            (a - 0.4, C - 190, 1.5, "sad_stand", 200), (a, C + 190, 1.5, "run", None), (a + 0.1, C + 190, 1.5, "fist", 170), (30, C + 190, 1.5, "fist", 170)]
def ch_prix(k): return [(0, C - 420, 2.2, None, 100), (1.6, C, 2.0, "walk", None), (1.7, C, 2.0, "raise", 180), (30, C, 2.0, "raise", 180)]
def ch_dernier(k): return [(0, C, 2.0, "raise", 180), (30, C, 2.0, "raise", 180)]
def ch_fin(k): return [(0, C + 300, 2.2, None, 250), (1.6, C - 60, 1.75, "walk", None), (1.7, C - 60, 1.75, "wave", 180), (30, C - 60, 1.75, "wave", 180)]
CHAR.clear()
CHAR.update({"hook": ch_hook, "abonne": ch_abonne, "intro": ch_intro, "origine": ch_origine, "faim": ch_faim, "ecole": ch_ecole, "theatre": ch_theatre,
             "art": ch_art, "auditions": ch_aud, "casting": ch_casting, "cri": ch_cri, "choix": ch_choix, "prix": ch_prix, "dernier": ch_dernier, "fin": ch_fin})

# ---------------------------------------------------------------- scènes
def s_hook(img, d, tg, k):
    ka = kM(tg, "auj"); ke = kM(tg, "elle0"); kp = kM(tg, "poub"); hit = 0.0
    if ka <= 0:
        img.paste(HOME51_D); trash51(img, C - 20, 1330, 0.85, kp + 0.3, tg); rats51(img, tg, ke, 3, 1480)
        _H(img, "hook", k, tg); topsh(img); d = ImageDraw.Draw(img); series_banner(d, tg); sc = 1 + 0.3 * (1 - eout((tg + 0.12) / 0.2))
        if kp <= -0.45:
            text(d, (W / 2, 330), "ON T'A DIT QUE", fit("ON T'A DIT QUE", int(100 * sc), 920), WHITE, BOLD, stroke=10, scol=BG)
            text(d, (W / 2, 480), "TU ÉTAIS REMPLAÇABLE ?", fit("TU ÉTAIS REMPLAÇABLE ?", int(110 * sc), 940), ORANGE, BOLD, stroke=10, scol=BG)
        else:
            y0 = 300 if tg > 3.8 else 430
            TX(d, y0, "ELLE, PETITE…", 96, WHITE, kp + 0.45)
            if kp > -0.5: hit = stamp(img, "FOUILLAIT LES POUBELLES", (W / 2, y0 + 150), 92, -4, kp + 0.5, RED2)
            if kM(tg, "manger1") > -0.3: TX(ImageDraw.Draw(img), y0 + 290, "POUR MANGER", 90, WHITE, kM(tg, "manger1") + 0.3)
        return dict(hit=max(hit, max(0, 1 - tg / 0.25)), shake=hit * 0.6)
    img.paste(TH51_G); rays(img, 0.4); kq = kM(tg, "quatre")
    trophies51(img, tg, [kq + 0.3 - 0.18 * i for i in range(4)], 1560, 0.72); _H(img, "hook", k, tg); topsh(img, 0.8); d = ImageDraw.Draw(img)
    TX(d, 260, "AUJOURD'HUI…", 104, WHITE, ka); kr = kM(tg, "rares")
    if kr > -0.3: TX(d, 380, "L'UNE DES TRÈS RARES ARTISTES", 66, WHITE, kr + 0.3)
    if kq > -0.4: hit = stamp(img, "LES 4 PLUS GRANDS PRIX", (W / 2, 520), 100, -4, kq + 0.4, GOLD)
    if kM(tg, "americain") > -0.6: TX(ImageDraw.Draw(img), 660, "DU SPECTACLE AMÉRICAIN", 72, AMBER, kM(tg, "americain") + 0.6)
    return dict(hit=hit * 0.7, flash=0.5 * max(0, 1 - ka / 0.25))

def s_abonne(img, d, tg, k):
    img.paste(CAST_D); hit = 0.0; _H(img, "abonne", k, tg); topsh(img, 0.6); d = ImageDraw.Draw(img)
    sc = 1 + 0.35 * (1 - eout(k / 0.2)) + 0.03 * math.sin(tg * 8); bw, bh = 640 * sc, 170 * sc
    d.rounded_rectangle((W / 2 - bw / 2, 320 - bh / 2, W / 2 + bw / 2, 320 + bh / 2), int(40 * sc), fill=RED); text(d, (W / 2 - bw / 2 + 90 * sc, 320), "+", int(130 * sc), WHITE, BOLD)
    text(d, (W / 2 + 50 * sc, 320), "ABONNE-TOI", fit("ABONNE-TOI", int(96 * sc), bw - 200 * sc), WHITE, BOLD)
    if k < 0.25: hit = 1 - k / 0.25
    kd = kM(tg, "demain"); ks = kM(tg, "soir")
    if ks > 0 and kd <= 0:
        TX(d, 500, "CHAQUE SOIR 20H30", 84, GOLD, ks); TX(d, 610, "UNE LÉGENDE QUI A", 72, WHITE, kM(tg, "legende") + 0.2); TX(d, 700, "FAILLI ABANDONNER", 80, AMBER, kM(tg, "legende") - 0.1)
    if kd > 0:
        TX(d, 500, "DEMAIN · ÉPISODE 52", 80, GOLD, kd); kc = kM(tg, "champion"); kf = kM(tg, "faible")
        s1, s2 = "UN CHAMPION QUE TOUT LE MONDE", "TROUVAIT TROP FAIBLE"
        if kc > -0.3: text(d, (W / 2, 610), typew(s1, kc + 0.6, 30), fit(s1, 64, 920), WHITE, BOLD, stroke=6, scol=BG)
        if kf > -0.6: text(d, (W / 2, 710), typew(s2, kf + 1.0, 30), fit(s2, 86, 920), RED2, BOLD, stroke=6, scol=BG)
    return dict(hit=hit)

def s_intro(img, d, tg, k):
    img.paste(TH51_G); _H(img, "intro", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img); kh = kM(tg, "hist"); ke = kM(tg, "ep")
    TX(d, 300, "ILS ONT FAILLI ABANDONNER", 74, WHITE, k)
    if ke > -0.2: text(d, (W / 2, 440), "ÉPISODE 51", pop(ke, fit("ÉPISODE 51", 130, 900), 0.25), GOLD, BOLD, stroke=10, scol=BG)
    TX(d, 590, "L'HISTOIRE VRAIE", 90, WHITE, kh); TX(d, 700, "DE LA PETITE FILLE", 64, AMBER, kh - 0.3); TX(d, 782, "QU'ON CROYAIT REMPLAÇABLE", 60, AMBER, kh - 0.5)
    return dict(hit=0.3 * max(0, 1 - ke / 0.25) if ke > 0 else 0.0)

def s_origine(img, d, tg, k):
    kc = kM(tg, "condamne"); kr = kM(tg, "rats"); k5 = kM(tg, "cinquieme"); hit = 0.0
    img.paste(HOME51_D); planks51(img, kc + 0.3 if kr <= -0.4 else min(kc + 0.3, 0.45)); rats51(img, tg, kr + 0.3, 5, 1360)
    if k5 > -0.2: kids48(img, tg, k5 + 0.2, 6, 1700)
    _H(img, "origine", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img)
    if k5 <= -0.2:
        TX(d, 250, "UN IMMEUBLE CONDAMNÉ", 86, WHITE, k + 0.2)
        if kr > -0.4: hit = stamp(img, "ENVAHI PAR LES RATS", (W / 2, 390), 100, -4, kr + 0.4, RED2)
    else:
        hit = stamp(img, "5E DE 6 ENFANTS", (W / 2, 300), 120, -4, k5 + 0.2, GOLD)
    return dict(hit=hit * 0.7, shake=hit * 0.4)

def s_faim(img, d, tg, k):
    kj = kM(tg, "manger2"); hit = 0.0
    img.paste(HOME51_D); dim(img, 0.2, (0, 0, 0)); fridge48(img, C - 120, 1330, 0.9, k + 0.2, tg); _H(img, "faim", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 260, "À LA MAISON…", 100, WHITE, k + 0.2)
    if kj > -0.9: hit = stamp(img, "PRESQUE JAMAIS ASSEZ À MANGER", (W / 2, 410), 80, -4, kj + 0.9, RED2)
    return dict(hit=hit * 0.6, shake=hit * 0.3)

def s_ecole(img, d, tg, k):
    km = kM(tg, "moque"); hit = 0.0
    img.paste(YARD_D); laughs48(img, tg, km + 0.2); _H(img, "ecole", k, tg); haha(img, tg, km + 0.2, ICE, 8); topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 260, "À L'ÉCOLE", 110, WHITE, k + 0.2)
    if km > -0.3: hit = stamp(img, "ON SE MOQUE D'ELLE", (W / 2, 410), 110, -5, km + 0.3, RED2)
    return dict(hit=hit * 0.8, shake=hit * 0.5)

def s_theatre(img, d, tg, k):
    kt = kM(tg, "theatre"); ka = kM(tg, "accroche"); hit = 0.0
    img.paste(TH51 if kt > 0 else TH51_D); _H(img, "theatre", k, tg); curtain(img, 1 - eout(min(1, max(0, kt + 0.2) / 1.0)))
    if ka > 0: notes(img, tg, ka, C, 1000, 6)
    topsh(img, 0.85); d = ImageDraw.Draw(img); TX(d, 260, "MAIS UN JOUR…", 100, WHITE, k + 0.2)
    if kt > -0.4 and ka <= -0.3: hit = stamp(img, "LE THÉÂTRE", (W / 2, 410), 140, -4, kt + 0.4, GOLD)
    if ka > -0.3: hit = stamp(img, "ELLE S'ACCROCHE", (W / 2, 410), 120, -4, ka + 0.3, GOLD)
    return dict(hit=hit * 0.7)

def s_art(img, d, tg, k):
    kp = kM(tg, "prestig"); hit = 0.0
    img.paste(NYC); _H(img, "art", k, tg); topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 250, "ELLE ENTRE DANS L'UNE", 80, WHITE, k + 0.2); TX(d, 345, "DES ÉCOLES D'ART", 86, WHITE, kM(tg, "ecoles") + 0.3)
    if kp > -0.4: hit = stamp(img, "LES PLUS PRESTIGIEUSES", (W / 2, 490), 96, -4, kp + 0.4, GOLD); TX(ImageDraw.Draw(img), 625, "DU MONDE", 90, AMBER, kp)
    return dict(hit=hit * 0.6)

def s_auditions(img, d, tg, k):
    km = kM(tg, "memes"); kj = kM(tg, "jolie"); kp = kM(tg, "presque3"); hit = 0.0
    img.paste(HALL46_D); doors46(ImageDraw.Draw(img), k); _H(img, "auditions", k, tg)
    if km > -0.2: roles51(img, tg, km + 0.2, min(7, (km + 0.2) * 5))
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    if kj <= -0.3:
        TX(d, 260, "LES AUDITIONS", 104, WHITE, k + 0.2)
        if km > -0.4: TX(d, 380, "TOUJOURS LES MÊMES RÔLES", 76, AMBER, km + 0.4)
    else:
        TX(d, 260, "LES RÔLES DE JOLIE FEMME ?", 74, WHITE, kj + 0.3)
        if kp > -0.3: hit = stamp(img, "PRESQUE JAMAIS POUR ELLE", (W / 2, 410), 92, -5, kp + 0.3, RED2)
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_casting(img, d, tg, k):
    ki = kM(tg, "inter"); kr = kM(tg, "rempl2"); hit = 0.0
    img.paste(CAST_D); _H(img, "casting", k, tg); phone51(img, C + 170, 1060, 0.85, k + 0.3, tg, "", -9)
    topsh(img, 0.85); d = ImageDraw.Draw(img); bubble51(d, 660, "« INTERCHANGEABLE »", ki + 0.1)
    TX(d, 240, "SON AGENT LUI RÉPÈTE", 80, WHITE, k + 0.2); TX(d, 330, "LE MOT DU CASTING :", 72, AMBER, kM(tg, "agent") + 0.2)
    if kr > -0.3: hit = stamp(img, "REMPLAÇABLE", (W / 2, 480), 140, -6, kr + 0.3, RED2)
    return dict(hit=hit, shake=hit * 0.7)

def s_cri(img, d, tg, k):
    kb_ = tg - K["boom"]; kk = max(0.0, kb_ + 0.06); ki = kM(tg, "inoub"); c = (W / 2, 700); r = eout(max(0, ki) / 0.6) * 2400 if ki > 0 else 0
    img.paste(reveal(T51D_ARR, T51G_ARR, c, r)); rays(img, min(1, max(0, ki) / 0.4))
    rings(img, c, ki, 6, GOLD, 1050, 16, 0.1, 1.5); burst(ImageDraw.Draw(img), c[0], c[1], ki, 26, 520, (255, 240, 190), 3, 10)
    if ki > 0: tunnel(img, tg, max(0, 1 - ki / 1.1)); stars_crowd(img, tg, 6, "wave")
    _H(img, "cri", k, tg); topsh(img, 0.7); d = ImageDraw.Draw(img); hit = max(0, 1 - kk / 0.3) if kk > 0 else 0; e = eout(kk / 0.15) if kk > 0 else 0
    x1 = lerp(-600, W / 2, e); x2 = lerp(W + 600, W / 2, eout(max(0, ki + 0.35) / 0.15)); a_, b_ = "ALORS ELLE VA DEVENIR", "INOUBLIABLE !"
    f1 = fit(a_, 110, 920); f2 = pop(ki, fit(b_, 150, 940), 0.08)
    for off, cc in ((12, (255, 60, 80)), (-12, (80, 220, 255)), (0, WHITE)):
        o = off * (1 - e) + (off * 0.25 if off else 0); st = 9 if cc == WHITE else 0
        if kb_ > 0: text(d, (x1 + o, 300), a_, f1, cc, BOLD, stroke=st, scol=BG)
        if ki > -0.4: text(d, (x2 - o, 460), b_, f2, cc if cc != WHITE else GOLD, BOLD, stroke=st, scol=BG)
    hr = max(0, 1 - ki / 0.3) if ki > 0 else 0
    return dict(hit=max(hit, hr) * 1.6, shake=max(hit, hr) * 1.9, flash=max(0, 0.9 - ki * 2.6) if ki > 0 else 0)

def duo51(img, tg, kc, ka):
    for x, s_, kk, col in ((285, "TAIS", kc, ICE), (795, "PROUVE", ka, GOLD)):
        if kk <= -0.6: continue
        on = kk > 0; p = 1 + (0.16 * math.exp(-kk * 6) if on else 0) + (0.02 * math.sin(tg * 7) if on else 0); hw, hh = 225 * p, 84 * p
        if on: _glow(img, (x - hw, 600 - hh, x + hw, 600 + hh), col, 130, 34)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x - hw, 600 - hh, x + hw, 600 + hh), 30, fill=col if on else (18, 16, 18), outline=col, width=8)
        text(d, (x, 600), s_, fit(s_, int(80 * p), 400 * p), BG if on else col, BOLD)

def s_choix(img, d, tg, k):
    kc = kM(tg, "tais1"); ka = kM(tg, "prouves1"); ke = kM(tg, "ecris"); kb = kM(tg, "prouve"); hit = 0.0
    img.paste(TH51_D if ka <= 0 else TH51_G); _H(img, "choix", k, tg)
    topsh(img, 0.9); duo51(img, tg, kc, ka); d = ImageDraw.Draw(img); text(d, (W / 2, 260), "ET TOI ?", int(130 + 40 * (1 - eout(k / 0.2))), ORANGE, BOLD, stroke=8, scol=BG)
    TX(d, 400, "ON TE DIT QUE TU ES REMPLAÇABLE…", 60, WHITE, k - 0.3)
    if ke > 0 and kb <= -0.3: TX(d, 770, "ÉCRIS-LE EN COMMENTAIRE", 68, WHITE, ke)
    if kb > -0.3: hit = stamp(img, "ELLE, ELLE LE PROUVE", (W / 2, 790), 100, -4, kb + 0.3, GOLD)
    for q in (kc, ka):
        if 0 < q < 0.25: hit = max(hit, 1 - q / 0.25)
    return dict(hit=hit * 0.8, shake=hit * 0.4)

def s_prix(img, d, tg, k):
    kd = kM(tg, "deux"); kt = kM(tg, "tele"); ko = kM(tg, "oscar"); hit = 0.0
    img.paste(TH51_G); stars_crowd(img, tg, 6); _H(img, "prix", k, tg)
    trophies51(img, tg, [kd + 0.2, kt + 0.2, ko + 0.2, -1], 1560, 0.72); topsh(img, 0.85); d = ImageDraw.Draw(img)
    if kt <= -0.3: hit = stamp(img, "2 PRIX DU THÉÂTRE", (W / 2, 300), 96, -4, kd + 0.2, GOLD)
    elif ko <= -0.2: hit = stamp(img, "1 PRIX DE LA TÉLÉVISION", (W / 2, 300), 96, -4, kt + 0.3, GOLD)
    else: hit = stamp(img, "LE PLUS GRAND PRIX", (W / 2, 300), 110, -4, ko + 0.2, GOLD); TX(ImageDraw.Draw(img), 440, "DU CINÉMA", 96, AMBER, ko + 0.1)
    return dict(hit=hit * 0.8, shake=hit * 0.3, flash=0.3 * max(0, 1 - ko / 0.2) if ko > 0 else 0)

def s_dernier(img, d, tg, k):
    km = kM(tg, "manquait"); hit = 0.0
    img.paste(TH51_G); rays(img, 0.5); fireworks(ImageDraw.Draw(img), tg, 1.0); _H(img, "dernier", k, tg)
    trophies51(img, tg, [3, 3, 3, km + 0.4], 1560, 0.72); confetti(ImageDraw.Draw(img), max(0, km + 0.4) * 0.4, 1.0); topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 260, "ET ENFIN…", 100, WHITE, k + 0.2); TX(d, 370, "LE DERNIER GRAND PRIX", 80, WHITE, k - 0.1)
    if km > -0.4: hit = stamp(img, "4 SUR 4", (W / 2, 570), 160, -4, km + 0.4, GOLD)
    return dict(hit=hit, shake=hit * 0.5, flash=0.4 * max(0, 1 - (km + 0.4) / 0.2) if km > -0.4 else 0)

def s_fin(img, d, tg, k):
    img.paste(TH51_G); rays(img, 0.5); trash51(img, C + 300, 1250, 0.6, 0, tg, gold=True); _H(img, "fin", k, tg); confetti(ImageDraw.Draw(img), k * 0.4, 1.0)
    topsh(img, 0.85); d = ImageDraw.Draw(img)
    TX(d, 280, "LA PETITE FILLE", 104, WHITE, k + 0.2); TX(d, 400, "QUI FOUILLAIT", 84, AMBER, kM(tg, "fille") + 0.3); TX(d, 500, "LES POUBELLES", 90, GOLD, kM(tg, "poub2") + 0.3)
    return dict(hit=0.3 * max(0, 1 - k / 0.25), flash=0.4 * max(0, 1 - k / 0.2))

def s_question(img, d, tg, k):
    img.paste(TH51_D); dim(img, 0.2); MAN(img, C - 330, 1.6, 180, "sad_stand", tg, 1.0, skirt=True)
    gx, gy = proj(C + 150, 1.5); PIC(img, gx, gy, HREF / 1.5, 180, "fist", 0, tg, skirt=True)
    return dict(hit=0.0)

SCENES.clear()
SCENES.update({"hook": s_hook, "abonne": s_abonne, "intro": s_intro, "origine": s_origine, "faim": s_faim, "ecole": s_ecole, "theatre": s_theatre,
               "art": s_art, "auditions": s_auditions, "casting": s_casting, "cri": s_cri, "choix": s_choix, "prix": s_prix, "dernier": s_dernier,
               "fin": s_fin, "question": s_question, "logo": s_logo})

def _CAMF51(typ, k, tg):
    hh = (6 * math.sin(tg * 2.1), 5 * math.sin(tg * 1.7 + 1)); dur = 3.0
    for s_ in SCN:
        if s_["type"] == typ: dur = s_["end"] - s_["start"]
    u = ease(k / max(0.5, dur))
    if typ == "cri":
        kb = max(0.0, tg - M("inoub", 99)); orb = math.sin(min(1, kb / 1.2) * math.pi) * 0.13
        return (1.08 + 0.2 * math.exp(-kb * 3) if kb > 0 else 1.1, hh[0] * 2, hh[1], orb, 0.06 if kb > 0 else 0.0, 3 * math.sin(kb * 4) * math.exp(-kb * 2))
    T_ = {"hook": (1.14, 1.05, 40, -30, 0.05, -0.05, -0.03), "abonne": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.0), "intro": (1.16, 1.04, 0, 0, -0.08, 0.06, 0.02),
          "origine": (1.04, 1.14, 60, -50, 0.07, -0.06, 0.03), "faim": (1.2, 1.06, -40, 30, -0.06, 0.05, -0.03), "ecole": (1.22, 1.06, 40, -40, -0.07, 0.05, -0.04),
          "theatre": (1.04, 1.14, 0, 0, 0.05, -0.05, 0.02), "art": (1.18, 1.04, -30, 30, -0.06, 0.05, -0.03), "auditions": (1.04, 1.14, 0, 0, 0.04, -0.04, 0.02),
          "casting": (1.1, 1.03, 30, -30, 0.04, -0.04, 0.02), "choix": (1.04, 1.12, 0, 0, -0.04, 0.05, 0.02), "prix": (1.04, 1.14, 0, 0, -0.08, 0.06, 0.02),
          "dernier": (1.14, 1.04, 0, 0, -0.06, 0.05, -0.02), "fin": (1.04, 1.1, -20, 20, 0.03, -0.03, 0.02)}
    if typ not in T_: return None
    z0, z1, x0, x1, y0, y1, p = T_[typ]
    return (lerp(z0, z1, u), lerp(x0, x1, u) + hh[0], hh[1], lerp(y0, y1, u), p, 0.0)
def CAMF(typ, k, tg): return _follow(typ, k, _CAMF51(typ, k, tg))


if __name__ == "__main__":
    a = sys.argv
    main(a[1], a[2], float(a[3]) if len(a) > 3 else 0.0, float(a[4]) if len(a) > 4 else None, int(a[5]) if len(a) > 5 else 1)
