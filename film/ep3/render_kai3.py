# -*- coding: utf-8 -*-
"""FILM « KAÏ » — Épisode 1, style manga animé (14/11/2026).
Décors (bg_*.jpg) + personnages détourés (cut/*.png, rembg isnet-anime) qui BOUGENT sur les décors :
entrées, courses, sauts, perspective (petit au loin -> grand), parallaxe, caméra (zoom, panoramique, secousse),
traits de vitesse, poussière de sable, flashs, onomatopées, sous-titres karaoké. Usage : python3 render_film.py sortie.mp4"""
import json, math, subprocess, sys, time
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W, H, FPS = 1080, 1920, 30
WORDS = json.load(open("words.json"))["words"]
END = WORDS[-1]["end"] + 1.3
BOLD = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
OR = (255, 132, 30); YEL = (255, 206, 40); RED = (226, 54, 54); WHITE = (255, 255, 255); NAVY = (10, 16, 42)
_F = {}
def F(sz):
    sz = max(8, int(sz))
    if sz not in _F: _F[sz] = ImageFont.truetype(BOLD, sz)
    return _F[sz]
def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def eout(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3
def back(x): x = min(1, max(0, x)); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, u): return a + (b - a) * u

def norm(s): return "".join(ch for ch in s.lower() if ch.isalnum() or ch in "éèàùêâîôûçëïü")
def T(word, n=1):
    k = 0
    for w in WORDS:
        if norm(w["text"]) == norm(word):
            k += 1
            if k == n: return w["start"]
    raise KeyError(word)

CUT = {}

def cover(img, zoom=1.0, fx=0.5, fy=0.5, w=W, h=H):
    iw, ih = img.size; s = max(w / iw, h / ih) * zoom
    nw, nh = int(iw * s + 0.5), int(ih * s + 0.5)
    r = img.resize((nw, nh), Image.BILINEAR)
    x0 = int(min(max(fx * nw - w / 2, 0), nw - w)); y0 = int(min(max(fy * nh - h / 2, 0), nh - h))
    return r.crop((x0, y0, x0 + w, y0 + h)).convert("RGBA")

def put(img, name, cx, by, h, alpha=1.0, flip=False, dark=0.0, rot=0.0, glow=None):
    """pose un personnage détouré : centre x = cx, pieds à by, hauteur h"""
    c = CUT[name]; s = h / c.height
    L = c.resize((max(2, int(c.width * s)), max(2, int(h))), Image.BILINEAR)
    if flip: L = L.transpose(Image.FLIP_LEFT_RIGHT)
    if dark:
        a = L.getchannel("A"); L = ImageEnhance.Brightness(L.convert("RGB")).enhance(1 - dark).convert("RGBA"); L.putalpha(a)
    if rot: L = L.rotate(rot, expand=True, resample=Image.BICUBIC)
    if glow:
        g = Image.new("RGBA", L.size, glow + (0,)); g.putalpha(L.getchannel("A").filter(ImageFilter.GaussianBlur(18)))
        img.alpha_composite(g, (int(cx - L.width / 2), int(by - L.height)))
    if alpha < 1: L.putalpha(Image.eval(L.getchannel("A"), lambda v: int(v * max(0, alpha))))
    img.alpha_composite(L, (int(cx - L.width / 2), int(by - L.height)))

def shade(img, a, col=(0, 0, 0)): img.alpha_composite(Image.new("RGBA", img.size, col + (int(max(0, min(255, a))),)))
def tint(img, col, a): shade(img, a, col)

def text(img, s, cx, cy, size, col=WHITE, k=1.0, stroke=8, pop=True, alpha=1.0, maxw=1000, rot=0):
    if k < 0: return
    while F(size).getlength(s) > maxw and size > 30: size -= 4
    sc = (0.6 + 0.4 * back(k / 0.3)) if pop else 1.0; f = F(size * sc)
    L = Image.new("RGBA", (W, int(size * sc * 1.7) + 2 * stroke + 10), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.text((W / 2, L.height / 2), s, font=f, fill=col + (255,), anchor="mm", stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
    if rot: L = L.rotate(rot, expand=False, resample=Image.BICUBIC)
    a = ease(k / 0.12) * alpha
    if a < 1: L.putalpha(Image.eval(L.getchannel("A"), lambda v: int(v * a)))
    img.alpha_composite(L, (int(cx - W / 2), int(cy - L.height / 2)))

def stamp(img, s, cx, cy, k, size=90, col=RED, ang=-7):
    if k < 0: return
    sc = 1 + 1.3 * (1 - eout(k / 0.16)); f = F(size); tw = f.getlength(s)
    L = Image.new("RGBA", (int(tw + 90), int(size * 1.9)), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle((6, 6, L.width - 7, L.height - 7), 20, fill=(255, 255, 255, 230), outline=col + (255,), width=12)
    d.text((L.width / 2, L.height / 2), s, font=f, fill=col + (255,), anchor="mm")
    L = L.rotate(ang, expand=True, resample=Image.BICUBIC); L = L.resize((int(L.width * sc), int(L.height * sc)))
    img.alpha_composite(L, (int(cx - L.width / 2), int(cy - L.height / 2)))

def tag(img, s, k, y=170):
    """étiquette de lieu façon film"""
    if k < 0: return
    f = F(40); tw = f.getlength(s); a = ease(k / 0.3)
    L = Image.new("RGBA", (int(tw + 60), 76), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rectangle((0, 0, 8, 75), fill=OR + (255,)); d.rectangle((8, 0, L.width, 75), fill=(10, 12, 20, 200))
    d.text((34, 38), s, font=f, fill=WHITE, anchor="lm")
    L.putalpha(Image.eval(L.getchannel("A"), lambda v: int(v * a)))
    img.alpha_composite(L, (int(60 - 40 * (1 - eout(k / 0.4))), y))

def speed_radial(img, tg, a, cx=W / 2, cy=H * 0.45, col=(255, 255, 255)):
    if a <= 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); rng = np.random.default_rng(int(tg * 15))
    for _ in range(46):
        an = rng.uniform(0, 2 * math.pi); r1 = rng.uniform(420, 750); r2 = r1 + rng.uniform(200, 600)
        d.line((cx + math.cos(an) * r1, cy + math.sin(an) * r1, cx + math.cos(an) * r2, cy + math.sin(an) * r2), fill=col + (int(220 * a),), width=6)
    img.alpha_composite(L)

def speed_h(img, tg, a, y0=500, y1=1600, dirn=1):
    if a <= 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); rng = np.random.default_rng(int(tg * 20))
    for _ in range(30):
        y = rng.uniform(y0, y1); x = rng.uniform(-200, W); ln = rng.uniform(150, 500)
        d.line((x, y, x + ln, y), fill=(255, 255, 255, int(170 * a)), width=4)
    img.alpha_composite(L)

def dust(img, tg, x, y, k, n=40, col=(235, 225, 205), seed=0):
    if k < 0 or k > 1.6: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); rng = np.random.default_rng(seed)
    for _ in range(n):
        vx = rng.uniform(-420, 420); vy = rng.uniform(-520, -80); r = rng.uniform(4, 13)
        px = x + vx * k; py = y + vy * k + 600 * k * k; a = int(230 * max(0, 1 - k / 1.6))
        d.ellipse((px - r, py - r, px + r, py + r), fill=col + (a,))
    img.alpha_composite(L)

def confetti(img, tg, k, n=70):
    if k < 0: return
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); rng = np.random.default_rng(9)
    for _ in range(n):
        x = rng.uniform(0, W) + 40 * math.sin(tg * 3 + rng.uniform(0, 6)); y = (rng.uniform(-H, 0) + 520 * k) % (H + 100) - 50
        c = [OR, YEL, WHITE][int(rng.integers(0, 3))]; s = rng.uniform(8, 16)
        d.rectangle((x, y, x + s, y + s * 0.6), fill=c + (230,))
    img.alpha_composite(L)

def flash(img, k, dur=0.25, a0=235):
    if 0 <= k < dur: shade(img, a0 * (1 - k / dur), (255, 248, 230))

def window_light(img, tg):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.polygon([(140, 120), (420, 120), (900, 1700), (260, 1700)], fill=(255, 150, 60, 70))
    d.rectangle((150, 110, 410, 380), outline=(255, 190, 110, 200), width=10); d.line((280, 110, 280, 380), fill=(255, 190, 110, 200), width=8)
    L = L.filter(ImageFilter.GaussianBlur(22)); img.alpha_composite(L)
    rng = np.random.default_rng(4); d2 = ImageDraw.Draw(img)
    for _ in range(60):
        x = rng.uniform(250, 850) + 30 * math.sin(tg * 0.7 + rng.uniform(0, 6)); y = (rng.uniform(200, 1700) - 25 * tg) % 1500 + 200
        r = rng.uniform(2, 5); d2.ellipse((x - r, y - r, x + r, y + r), fill=(255, 210, 160, 160))

def ballx(img, x, y, r=34, a=1.0):
    d = ImageDraw.Draw(img)
    d.ellipse((x - r, y - r, x + r, y + r), fill=(245, 242, 235, int(255 * a)), outline=(20, 20, 20, int(255 * a)), width=5)
    d.polygon([(x, y - r * 0.45), (x + r * 0.42, y - r * 0.12), (x + r * 0.27, y + r * 0.38), (x - r * 0.27, y + r * 0.38), (x - r * 0.42, y - r * 0.12)], fill=(25, 25, 25, int(255 * a)))

def night(img, a):  # assombrit vers la nuit bleue
    tint(img, (8, 14, 48), int(max(0, min(1, a)) * 170))

def stars(img, tg, a):
    if a <= 0: return
    d = ImageDraw.Draw(img); rng = np.random.default_rng(3)
    for _ in range(90):
        x, y = rng.uniform(0, W), rng.uniform(0, H * 0.4); r = rng.uniform(1.5, 3.5)
        tw = 0.6 + 0.4 * math.sin(tg * rng.uniform(2, 5) + rng.uniform(0, 6))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 240, int(220 * a * tw)))

def xmark(img, cx, cy, k, s=150):
    if k < 0: return
    u = eout(k / 0.18); d = ImageDraw.Draw(img); w = 26
    d.line((cx - s * u, cy - s * u, cx + s * u, cy + s * u), fill=RED + (235,), width=w)
    d.line((cx + s * u, cy - s * u, cx - s * u, cy + s * u), fill=RED + (235,), width=w)



# ------------------------------------------------------------------ KAÏ ÉPISODE 3 (29/11/2026) : choisi en dernier, le banc, la passe
# Images : les 7 illustrations FLUX de l'ép. 2 (quota d'images du jour épuisé), recadrées / retournées / étalonnées autrement,
# + éléments dessinés NOUVEAUX : liste qui se remplit, compteur de matchs sur le banc, TABLEAU TACTIQUE à la craie (flèches qui se tracent),
# trajectoire de la PASSE lumineuse, tableau de score 0-1 -> 1-1, silhouette de l'homme en costume (cliffhanger).
IA = {n: Image.open(f"ia/{n}.png").convert("RGB") for n in ("01_ville", "02_vestiaire", "03_portrait", "04_duel", "05_ruelle", "06_tir", "07_coach")}
def Ta(word, after=0.0):
    for w in WORDS:
        if norm(w["text"]) == norm(word) and w["start"] >= after - 1e-6: return w["start"]
    raise KeyError(word)
def kb(img, name, k, dur, z0=1.0, z1=1.12, fx0=0.5, fy0=0.5, fx1=0.5, fy1=0.5, flip=False):
    u = ease(min(1, max(0, k / max(0.1, dur))))
    src = IA[name].transpose(Image.FLIP_LEFT_RIGHT) if flip else IA[name]
    img.paste(cover(src, lerp(z0, z1, u), lerp(fx0, fx1, u), lerp(fy0, fy1, u)))

t_mind = T("mindset"); t_prec = T("précédemment"); t_coach = T("coach"); t_bako = T("bako"); t_tomi = T("tomi"); t_trois = T("troisième")
t_kai_pris = Ta("kaï", T("silence")); t_pris = T("pris"); t_mais = T("mais"); t_prem2 = T("premier", 2); t_90 = T("quatrevingtdix")
t_m2 = T("deuxième", 2); t_m3 = T("troisième", 2); t_aurait = T("aurait"); t_regarde = T("regarde"); t_note = T("note"); t_nuit = T("nuit")
t_q = T("quatrième"); t_perd = T("perd"); t_reste = T("reste", 2); t_coach2 = T("coach", 2); t_petit = T("petit"); t_cri = T("son", 2)
t_entre = T("entre"); t_vu = T("vu"); t_passe = T("passe"); t_marque = T("marque"); t_partout = T("partout"); t_bako3 = T("bako", 3)
t_main = T("main"); t_mais2 = T("mais", 2); t_costume = T("costume"); t_ab = T("abonnetoi"); t_dem = T("demain"); t_toi = T("toi")
t_sur = T("sur", 2); t_mind2 = T("mindset", 2)
S = [("cold", 0.0), ("titre", t_mind - 0.1), ("prec", t_prec - 0.1), ("liste", t_coach - 0.3), ("vestiaire", t_mais - 0.1), ("banc", t_prem2 - 0.1),
     ("observe", t_aurait - 0.1), ("nuit", t_nuit - 0.4), ("match", t_q - 0.1), ("appel", t_coach2 - 0.3), ("cri", t_cri - 0.08), ("vision", t_entre - 0.1),
     ("passe", t_passe - 0.3), ("check", Ta("et", t_partout) - 0.1), ("costume", t_mais2 - 0.1), ("abonne", t_ab - 0.1), ("question", t_toi - 0.3), ("logo", t_mind2 - 0.1)]
SC = dict(S)
def dur(n):
    i = [x for x, _ in S].index(n); return (S[i + 1][1] if i + 1 < len(S) else END) - S[i][1]

def series_band(img, tg):
    L = Image.new("RGBA", (W, 110), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rectangle((0, 0, W, 110), fill=(10, 12, 24, 215)); d.rectangle((0, 104, W, 110), fill=OR + (255,))
    d.text((W / 2, 55), "KAÏ  ·  ÉPISODE 3", font=F(54), fill=WHITE + (255,), anchor="mm")
    img.alpha_composite(L, (0, 60))

def board(img, k, cx=W / 2, cy=1050, mode="study", t_arrows=0.0):
    """tableau tactique à la craie : terrain, ronds (adversaires), croix (coéquipiers), flèches qui se tracent"""
    if k < 0: return
    a = ease(k / 0.3); w, h = 860, 640
    L = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 26, fill=(22, 44, 34, 235), outline=(140, 100, 60, 255), width=16)
    ch = (235, 235, 225, 255)
    d.rectangle((50, 50, w - 50, h - 50), outline=ch, width=4); d.line((w / 2, 50, w / 2, h - 50), fill=ch, width=4)
    d.ellipse((w / 2 - 70, h / 2 - 70, w / 2 + 70, h / 2 + 70), outline=ch, width=4)
    d.rectangle((w - 50 - 110, h / 2 - 150, w - 50, h / 2 + 150), outline=ch, width=4)
    opp = [(560, 200), (600, 330), (560, 460), (690, 270), (690, 400)]
    for x, y in opp: d.ellipse((x - 22, y - 22, x + 22, y + 22), outline=(255, 120, 90, 255), width=6)
    mates = [(330, 330), (430, 200), (470, 470)]
    for x, y in mates:
        d.line((x - 20, y - 20, x + 20, y + 20), fill=ch, width=7); d.line((x + 20, y - 20, x - 20, y + 20), fill=ch, width=7)
    u = min(1, max(0, t_arrows))
    if u > 0:   # la passe dans l'espace : de la croix du milieu vers l'espace entre deux défenseurs
        x0, y0, x1, y1 = 330, 330, 760, 335
        xe = lerp(x0, x1, u); ye = lerp(y0, y1, u) - 90 * math.sin(math.pi * u)
        pts = [(lerp(x0, x1, v), lerp(y0, y1, v) - 90 * math.sin(math.pi * v)) for v in np.linspace(0, u, 30)]
        d.line(pts, fill=(255, 190, 60, 255), width=9)
        if u > 0.95: d.polygon([(xe + 26, ye), (xe - 8, ye - 22), (xe - 8, ye + 22)], fill=(255, 190, 60, 255))
        if mode == "study": d.ellipse((620, 290, 720, 380), outline=(255, 206, 40, 255), width=6)
    L = L.resize((int(w * (0.85 + 0.15 * back(k / 0.35))), int(h * (0.85 + 0.15 * back(k / 0.35)))))
    L.putalpha(Image.eval(L.getchannel("A"), lambda v: int(v * a)))
    img.alpha_composite(L, (int(cx - L.width / 2), int(cy - L.height / 2)))

def roster(img, tg, k, cx=W / 2, cy=1160):
    if k < 0: return
    u = back(min(1, k / 0.5)); P = Image.new("RGBA", (620, 560), (0, 0, 0, 0)); d = ImageDraw.Draw(P)
    d.rounded_rectangle((0, 0, 619, 559), 16, fill=(245, 242, 230, 245), outline=(0, 0, 0, 255), width=8)
    d.text((310, 70), "LES 3 CHOISIS", font=F(48), fill=(20, 20, 30), anchor="mm")
    names = [("BAKO", t_bako), ("TOMI", t_tomi), ("KAÏ", t_kai_pris)]
    for i, (nm, tt) in enumerate(names):
        y = 200 + i * 120; d.text((50, y), f"{i + 1}.", font=F(60), fill=(60, 60, 70), anchor="lm")
        if tg >= tt - 0.05: d.text((150, y), nm, font=F(72), fill=OR if i == 2 else (30, 30, 40), anchor="lm")
        elif i == 2 and tg >= t_trois: d.text((150, y), "." * (int((tg * 4) % 3) + 1), font=F(72), fill=(120, 120, 130), anchor="lm")
        else: d.rectangle((150, y - 30, 560, y + 30), fill=(30, 30, 40, 255))
    P = P.resize((max(4, int(620 * u)), max(4, int(560 * u)))).rotate(-3, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(P, (int(cx - P.width / 2), int(cy - P.height / 2)))

def scoreboard(img, k, a, b, mins, cy=330):
    if k < 0: return
    L = Image.new("RGBA", (640, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle((0, 0, 639, 199), 24, fill=(8, 10, 18, 230), outline=OR + (255,), width=6)
    d.text((320, 70), f"{a}  -  {b}", font=F(96), fill=WHITE + (255,), anchor="mm")
    d.text((320, 158), mins, font=F(46), fill=YEL + (255,), anchor="mm")
    L.putalpha(Image.eval(L.getchannel("A"), lambda v: int(v * ease(k / 0.2))))
    img.alpha_composite(L, (int(W / 2 - 320), int(cy - 100)))

def suit_man(img, tg, k, x=760, by=1500, h=900):
    """silhouette générique d'un homme en long manteau / costume, en contre-jour (cliffhanger)"""
    if k < 0: return
    a = ease(k / 0.6); s = h / 900; L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    c = (8, 8, 14, int(255 * a)); top = by - h
    d.ellipse((x - 52 * s, top, x + 52 * s, top + 120 * s), fill=c)                                   # tête
    d.rectangle((x - 22 * s, top + 100 * s, x + 22 * s, top + 150 * s), fill=c)                       # cou
    d.rounded_rectangle((x - 150 * s, top + 140 * s, x + 150 * s, top + 260 * s), int(60 * s), fill=c)  # épaules
    d.polygon([(x - 150 * s, top + 190 * s), (x + 150 * s, top + 190 * s), (x + 175 * s, by - 250 * s), (x - 175 * s, by - 250 * s)], fill=c)  # long manteau
    for sg in (-1, 1):   # bras le long du corps
        d.polygon([(x + sg * 140 * s, top + 180 * s), (x + sg * 185 * s, top + 200 * s), (x + sg * 200 * s, top + 560 * s), (x + sg * 160 * s, top + 570 * s)], fill=c)
        d.polygon([(x + sg * 20 * s, by - 260 * s), (x + sg * 95 * s, by - 260 * s), (x + sg * 85 * s, by - 10 * s), (x + sg * 35 * s, by - 10 * s)], fill=c)   # jambes
        d.ellipse((x + sg * 60 * s - 55 * s, by - 34 * s, x + sg * 60 * s + 55 * s, by + 4 * s), fill=c)   # chaussures
    d.polygon([(x - 30 * s, top + 150 * s), (x + 30 * s, top + 150 * s), (x, top + 300 * s)], fill=(225, 225, 230, int(240 * a)))   # col de chemise
    d.polygon([(x - 9 * s, top + 160 * s), (x + 9 * s, top + 160 * s), (x + 14 * s, top + 290 * s), (x, top + 320 * s), (x - 14 * s, top + 290 * s)], fill=(190, 40, 40, int(255 * a)))   # cravate
    rim = L.filter(ImageFilter.GaussianBlur(10)); halo = Image.new("RGBA", (W, H), (255, 200, 130, 0)); halo.putalpha(rim.getchannel("A").point(lambda v: int(v * 0.5)))
    img.alpha_composite(halo); img.alpha_composite(L)

def p_cold(img, tg, k):
    kb(img, "03_portrait", k, dur("cold"), 1.4, 1.1, 0.5, 0.33, 0.5, 0.4)
    shade(img, 50); series_band(img, tg)
    stamp(img, "CHOISI EN DERNIER ?", W / 2, 1150, k - 0.05, 92)
    text(img, "3e SUR 3", W / 2, 1330, 90, OR, k - (T("darriver") - SC["cold"]), stroke=8)

def p_titre(img, tg, k):
    img.paste(Image.new("RGBA", (W, H), NAVY + (255,)))
    bg = cover(IA["04_duel"], 1.1 + 0.03 * k, 0.5, 0.45); bg.putalpha(80); img.alpha_composite(bg)
    text(img, "MINDSET 24 PRÉSENTE", W / 2, 520, 50, (240, 190, 70), k - 0.05, stroke=5, pop=False)
    text(img, "KAÏ", W / 2, 840, 320, OR, k - (T("kaï", 2) - SC["titre"]), stroke=12)
    text(img, "ÉPISODE 3", W / 2, 1070, 96, WHITE, k - (T("épisode") - SC["titre"]), stroke=7)
    text(img, "LE BANC", W / 2, 1200, 60, (220, 220, 230), k - (T("épisode") - SC["titre"]) - 0.3, stroke=5, pop=False)

def p_prec(img, tg, k):
    kb(img, "01_ville", k, dur("prec"), 1.2, 1.05, 0.5, 0.7, 0.5, 0.45); night(img, 0.35)
    tag(img, "PRÉCÉDEMMENT…", k - 0.05)
    text(img, "40 JOUEURS", W / 2, 420, 110, WHITE, k - (T("quarante") - SC["prec"]), stroke=9)
    text(img, "3 PLACES", W / 2, 560, 120, OR, k - (T("trois") - SC["prec"]), stroke=10)

def p_liste(img, tg, k):
    kk = t_kai_pris - SC["liste"]
    kb(img, "07_coach", k, dur("liste"), 1.05, 1.35, 0.5, 0.35, 0.45, 0.4)
    if tg < t_kai_pris: shade(img, 40 + 60 * ease((tg - t_trois) / 0.8) if tg > t_trois else 40)
    roster(img, tg, k - 0.2)
    if tg >= t_kai_pris:
        flash(img, tg - t_kai_pris, 0.3); confetti(img, tg, tg - t_kai_pris)
        text(img, "IL EST PRIS !", W / 2, 360, 120, OR, tg - t_pris, stroke=10)
    else:
        text(img, "LE COACH LIT LA LISTE", W / 2, 360, 70, WHITE, k - 0.1, stroke=7)
        if tg > t_trois: text(img, "SILENCE…", W / 2, 500, 80, (200, 200, 210), tg - T("silence"), stroke=7)

def p_vestiaire(img, tg, k):
    kb(img, "02_vestiaire", k, dur("vestiaire"), 1.3, 1.1, 0.5, 0.25, 0.5, 0.4, flip=True); tint(img, (20, 30, 80), 60)
    for i, x in enumerate((240, 840)):
        text(img, "psst…", x, 470 + 14 * math.sin(tg * 7 + i), 64, (220, 220, 230), k - 0.1 - 0.25 * i, stroke=6, rot=[-8, 8][i])
    stamp(img, "« PAR CHANCE »", W / 2, 320, k - (T("chance") - SC["vestiaire"]), 84)

def p_banc(img, tg, k):
    kb(img, "04_duel", k, dur("banc"), 1.25, 1.05, 0.5, 0.5, 0.5, 0.5); shade(img, 120)
    kb2 = cover(IA["03_portrait"], 1.6, 0.5, 0.36); kb2 = kb2.resize((W // 2, H // 2)); m = Image.new("L", kb2.size, 0)
    ImageDraw.Draw(m).ellipse((40, 60, W // 2 - 40, H // 2 - 60), fill=255); m = m.filter(ImageFilter.GaussianBlur(20))
    kb2.putalpha(m); img.alpha_composite(kb2, (W // 4, 900))
    tag(img, "L'ACADÉMIE · SUR LE BANC", k - 0.05)
    ms = [(t_prem2, "MATCH 1"), (t_m2, "MATCH 2"), (t_m3, "MATCH 3")]
    for i, (tt, s) in enumerate(ms):
        kk = tg - tt
        if kk > 0:
            y = 360 + i * 130; text(img, s + " :", 380, y, 74, WHITE, kk, stroke=7, pop=False)
            text(img, "BANC", 740, y, 84, RED, kk - 0.3, stroke=7)
    if tg > t_90 and tg < t_m2: text(img, "90 MIN", W / 2, 780, 90, YEL, tg - t_90, stroke=8)

def p_observe(img, tg, k):
    kr = t_regarde - SC["observe"]
    if k < kr:
        kb(img, "03_portrait", k, kr, 1.15, 1.35, 0.5, 0.42, 0.5, 0.32); tint(img, (40, 60, 140), 70)
        text(img, "IL AURAIT PU BOUDER.", W / 2, 1250, 72, WHITE, k - 0.1, stroke=7)
        text(img, "IL FAIT AUTRE CHOSE.", W / 2, 1380, 72, OR, k - (T("fait") - SC["observe"]), stroke=7)
        return
    kb(img, "03_portrait", k, dur("observe"), 2.2, 2.4, 0.5, 0.25, 0.5, 0.25); shade(img, 90)
    text(img, "IL REGARDE.", W / 2, 260, 96, WHITE, k - kr, stroke=8)
    text(img, "IL NOTE TOUT.", W / 2, 390, 96, OR, tg - t_note, stroke=8)
    board(img, tg - t_note + 0.2, cy=1080, mode="study", t_arrows=(tg - T("souvrent")) / 1.2)

def p_nuit(img, tg, k):
    kb(img, "05_ruelle", k, dur("nuit"), 1.3, 1.1, 0.5, 0.25, 0.5, 0.45); stars(img, tg, 0.6)
    tag(img, "LA NUIT · SOUS LE LAMPADAIRE", k - 0.05)
    text(img, "IL RÉPÈTE", W / 2, 400, 104, WHITE, tg - T("répète"), stroke=9)
    text(img, "CHAQUE DÉPLACEMENT", W / 2, 530, 80, OR, tg - T("déplacement"), stroke=8)
    speed_h(img, tg, 0.4 * ease((tg - T("répète")) / 0.5), 1250, 1700)

def p_match(img, tg, k):
    kb(img, "04_duel", k, dur("match"), 1.0, 1.15, 0.5, 0.4, 0.55, 0.45); tag(img, "4e MATCH", k - 0.05)
    km = tg - t_reste
    scoreboard(img, tg - t_perd, 0, 1, f"{max(0, 5 - int(max(0, km) * 0.8))}:00 À JOUER" if km > 0 else "2e MI-TEMPS")
    if tg > t_perd: stamp(img, "ON PERD", W / 2, 560, tg - t_perd, 80)

def p_appel(img, tg, k):
    kb(img, "07_coach", k, dur("appel"), 1.5, 1.7, 0.5, 0.25, 0.5, 0.22, flip=True); tint(img, (255, 130, 30), 30)
    text(img, "LE COACH SE RETOURNE…", W / 2, 1250, 66, WHITE, k - 0.1, stroke=7)
    text(img, "« LE PETIT,", W / 2, 1380, 96, OR, tg - t_petit, stroke=8)
    text(img, "ÉCHAUFFE-TOI. »", W / 2, 1500, 96, OR, tg - T("échauffetoi"), stroke=8)

def p_cri(img, tg, k):
    kb(img, "03_portrait", k, dur("cri"), 1.5, 1.2, 0.5, 0.33, 0.5, 0.33); tint(img, (255, 140, 30), 70)
    flash(img, k, 0.3); speed_radial(img, tg, max(0, 1 - k / 2))
    text(img, "SON HEURE", W / 2, 1230, 130, WHITE, k, stroke=10)
    text(img, "EST ARRIVÉE !", W / 2, 1390, 130, OR, k - 0.15, stroke=11)

def p_vision(img, tg, k):
    kb(img, "06_tir", k, dur("vision"), 1.5, 1.25, 0.5, 0.3, 0.5, 0.4, flip=True); shade(img, 60)
    text(img, "KAÏ ENTRE.", W / 2, 300, 110, WHITE, k - 0.05, stroke=9)
    text(img, "IL A TOUT VU.", W / 2, 430, 90, OR, tg - t_vu + 0.3, stroke=8)
    board(img, tg - T("sait") + 0.2, cy=1050, mode="study", t_arrows=(tg - T("lespace")) / 1.0)

def p_passe(img, tg, k):
    km = t_marque - SC["passe"]
    if k < km:
        kb(img, "04_duel", k, km, 1.5, 1.2, 0.35, 0.65, 0.5, 0.55); speed_h(img, tg, 0.5, 900, 1700)
        u = ease((k - 0.25) / 0.9); d = ImageDraw.Draw(img)
        if u > 0:
            L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
            pts = [(lerp(140, 980, v), lerp(1500, 900, v) - 260 * math.sin(math.pi * v)) for v in np.linspace(0, u, 40)]
            dl.line(pts, fill=(255, 190, 60, 255), width=18); g = L.filter(ImageFilter.GaussianBlur(16)); img.alpha_composite(g); img.alpha_composite(L)
            ballx(img, pts[-1][0], pts[-1][1], 40)
        text(img, "UNE PASSE.", W / 2, 330, 120, WHITE, k - 0.25, stroke=10)
        text(img, "UNE SEULE.", W / 2, 470, 96, OR, tg - T("seule"), stroke=8)
        return
    kk = k - km
    kb(img, "06_tir", kk, dur("passe") - km, 1.1, 1.3, 0.5, 0.6, 0.6, 0.55); flash(img, kk, 0.3); confetti(img, tg, kk)
    text(img, "BUT !", W / 2, 420, 220, OR, kk, stroke=12)
    scoreboard(img, tg - t_partout + 0.2, 1, 1, "BAKO MARQUE", cy=1350)

def p_check(img, tg, k):
    kb(img, "02_vestiaire", k, dur("check"), 1.15, 1.35, 0.6, 0.35, 0.65, 0.3); tint(img, (255, 150, 60), 50)
    text(img, "CELUI QUI RIAIT DE LUI…", W / 2, 330, 70, WHITE, tg - T("riait") + 0.3, stroke=7)
    km = tg - t_main
    if km > -0.6: flash(img, km + 0.6, 0.2, 160); stamp(img, "CHECK !", W / 2, 520, km + 0.6, 120, OR)

def p_costume(img, tg, k):
    kb(img, "01_ville", k, dur("costume"), 1.05, 1.2, 0.5, 0.35, 0.5, 0.5); night(img, 0.9); stars(img, tg, 0.5)
    tag(img, "SORTIE DU STADE", k - 0.05)
    kl = tg - T("sortie")
    if kl > 0:   # porte de sortie éclairée derrière lui (contre-jour)
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L); a_ = int(235 * ease(kl / 0.5))
        dl.rectangle((470, 640, 1010, 1660), fill=(255, 200, 130, a_)); dl.rectangle((450, 620, 1030, 1660), outline=(40, 30, 30, a_), width=26); g = L.filter(ImageFilter.GaussianBlur(70))
        img.alpha_composite(g); img.alpha_composite(g); img.alpha_composite(L)
    suit_man(img, tg, tg - T("homme") + 0.2, x=740, by=1630, h=820)
    text(img, "UN HOMME EN COSTUME", W / 2, 360, 76, WHITE, tg - T("homme"), stroke=7)
    text(img, "ATTEND KAÏ…", W / 2, 480, 96, OR, tg - T("attend"), stroke=8)
    text(img, "QUI EST-IL ?", W / 2, 1150, 80, YEL, tg - T("attend") - 0.6, stroke=8)

def p_abonne(img, tg, k):
    kb(img, "03_portrait", k, dur("abonne"), 1.05, 1.15, 0.5, 0.45, 0.5, 0.4); shade(img, 110)
    sc = back(k / 0.35) + 0.03 * math.sin(tg * 8)
    L = Image.new("RGBA", (720, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle((0, 0, 719, 189), 50, fill=RED + (255,)); d.text((360, 95), "+  ABONNE-TOI", font=F(84), fill=WHITE, anchor="mm")
    L = L.resize((max(4, int(720 * sc)), max(4, int(190 * sc)))); img.alpha_composite(L, (int(W / 2 - L.width / 2), int(300 - L.height / 2)))
    text(img, "KAÏ · ÉPISODE 4", W / 2, 500, 64, OR, k - (T("suite") - SC["abonne"]), stroke=6)
    text(img, "DIMANCHE PROCHAIN", W / 2, 600, 58, WHITE, k - (T("dimanche") - SC["abonne"]), stroke=6)
    kd = tg - t_dem
    if kd > 0:
        L2 = Image.new("RGBA", (960, 150), (0, 0, 0, 0)); d2 = ImageDraw.Draw(L2)
        d2.rounded_rectangle((0, 0, 959, 149), 34, fill=(10, 12, 20, 220), outline=OR + (255,), width=6)
        d2.text((480, 48), "DEMAIN · ILS ONT FAILLI ABANDONNER · ÉP. 22", font=F(38), fill=OR + (255,), anchor="mm")
        d2.text((480, 106), "RETIRÉE DU JOURNAL TÉLÉVISÉ…", font=F(44), fill=WHITE + (255,), anchor="mm")
        a2 = ease(kd / 0.25); L2.putalpha(Image.eval(L2.getchannel("A"), lambda v: int(v * a2)))
        img.alpha_composite(L2, (int(W / 2 - 480), 665))

def ring(img, cx, cy, r, u):
    d = ImageDraw.Draw(img); d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(60, 66, 90), width=22)
    d.arc((cx - r, cy - r, cx + r, cy + r), -90, -90 + 360 * u, fill=OR, width=22)

def p_question(img, tg, k):
    img.paste(Image.new("RGBA", (W, H), NAVY + (255,)))
    v = 1 + int(tg * 2.2) % 10; ring(img, W / 2, 1000, 260, v / 10); text(img, f"{v}/10", W / 2, 1000, 150, WHITE, 1, pop=False)
    text(img, "ET TOI ?", W / 2, 240, 90, OR, k, stroke=8)
    text(img, "SUR 10, TA PATIENCE", W / 2, 370, 78, WHITE, tg - t_sur, stroke=6)
    text(img, "QUAND TU ES", W / 2, 480, 60, WHITE, tg - Ta("quand", t_sur), stroke=6)
    text(img, "SUR LE BANC ?", W / 2, 590, 96, OR, tg - Ta("banc", t_sur), stroke=8)
    kc = tg - T("écris") + 0.2
    if kc > 0:
        L = Image.new("RGBA", (720, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        d.rounded_rectangle((0, 0, 719, 129), 40, fill=OR + (255,)); d.text((360, 65), "ÉCRIS TON CHIFFRE", font=F(62), fill=(15, 15, 20), anchor="mm")
        img.alpha_composite(L, (int(W / 2 - 360), int(1440 + 10 * math.sin(tg * 9))))

def p_logo(img, tg, k):
    img.paste(Image.new("RGBA", (W, H), NAVY + (255,)))
    fade = 1 - ease((tg - (END - 0.7)) / 0.7)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
    sc = 1 + 0.15 * (1 - eout(k / 0.5)); g = tuple(int(c * fade) for c in (240, 190, 70))
    dl.text((W / 2, 690), "MINDSET", font=F(150 * sc), fill=g + (255,), anchor="mm"); dl.text((W / 2, 900), "24", font=F(300 * sc), fill=g + (255,), anchor="mm")
    gl = L.filter(ImageFilter.GaussianBlur(26)); img.alpha_composite(gl); img.alpha_composite(gl); img.alpha_composite(L)
    text(img, "Change ton mental.", W / 2, 1180, 64, WHITE, k - (T("change", 1) - SC["logo"]), pop=False, alpha=fade, stroke=0)
    text(img, "Change ta vie.", W / 2, 1270, 64, WHITE, k - (T("change", 2) - SC["logo"]), pop=False, alpha=fade, stroke=0)

PLANS = {n: globals()["p_" + n] for n, _ in S}
# karaoké
CH = []; cur = []
for w in WORDS:
    cur.append(w)
    if len(cur) == 3 or w["text"][-1] in ".?!,:…»": CH.append(cur); cur = []
if cur: CH.append(cur)
def karaoke(img, tg):
    if tg >= SC["question"] - 0.05: return
    for ch in CH:
        if ch[0]["start"] - 0.02 <= tg < ch[-1]["end"] + 0.1: break
    else: return
    ws = [w["text"].upper() for w in ch]; size = 66
    while sum(F(size).getlength(x) for x in ws) + 22 * (len(ws) - 1) > 960: size -= 4
    f = F(size); tw = sum(f.getlength(x) for x in ws) + 22 * (len(ws) - 1)
    L = Image.new("RGBA", (W, int(size * 1.7)), (0, 0, 0, 0)); d = ImageDraw.Draw(L); x = (W - tw) / 2
    for w, s in zip(ch, ws):
        on = w["start"] <= tg < w["end"] + 0.05
        d.text((x, size * 0.25), s, font=f, fill=(YEL if on else WHITE) + (255,), stroke_width=8, stroke_fill=(0, 0, 0, 255)); x += f.getlength(s) + 22
    img.alpha_composite(L, (0, int(H * 0.86)))

def render(tg):
    i = max(j for j, (_, s) in enumerate(S) if s <= tg + 1e-6); n, s = S[i]
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255)); PLANS[n](img, tg, tg - s)
    return img, i

def main():
    out = sys.argv[1]; t_from = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0; t_to = float(sys.argv[3]) if len(sys.argv) > 3 else END
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vign = (1 - 0.45 * (((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2)).clip(0.45, 1)[..., None]
    grain = np.random.default_rng(1).normal(0, 6, (H // 2, W // 2)).astype(np.float32)
    t0 = time.time()
    for n, fi in enumerate(range(int(t_from * FPS), int(math.ceil(t_to * FPS)))):
        tg = fi / FPS
        img, i = render(tg); lt = tg - S[i][1]
        if i > 0 and lt < 0.12 and S[i][0] not in ("cri", "passe", "check"):   # coupe franche + petit fondu
            prev = Image.new("RGBA", (W, H), (0, 0, 0, 255)); PLANS[S[i - 1][0]](prev, tg, tg - S[i - 1][1]); img = Image.blend(prev, img, lt / 0.12)
        karaoke(img, tg)
        a = np.asarray(img.convert("RGB")).astype(np.float32)
        # caméra : dérive + secousse sur les temps forts
        sh = 0.0
        for key in ("cri", "cold", "passe"):
            if key not in SC: continue
            kk = tg - SC[key]
            if 0 <= kk < 1.2: sh = max(sh, 16 * math.exp(-kk * 3))
        for word in ("marque", "main", "perd"):
            kk = tg - T(word)
            if 0 <= kk < 1.0: sh = max(sh, 22 * math.exp(-kk * 4))
        Mx = cv2.getRotationMatrix2D((W / 2, H / 2), 0.3 * math.sin(tg * 0.5) + 0.5 * math.sin(tg * 41) * sh / 16, 1.02 + 0.01 * math.sin(tg * 0.7))
        Mx[0, 2] += sh * math.sin(tg * 63); Mx[1, 2] += sh * math.sin(tg * 51)
        a = cv2.warpAffine(a, Mx, (W, H), borderMode=cv2.BORDER_REFLECT)
        g = np.roll(grain, (fi * 37) % (H // 2), axis=0)
        a = a * vign + cv2.resize(g, (W, H), interpolation=cv2.INTER_NEAREST)[..., None]
        ff.stdin.write(np.clip(a, 0, 255).astype(np.uint8).tobytes())
        if n % 150 == 0: print(f"t={tg:.1f}s {time.time() - t0:.0f}s", flush=True)
    ff.stdin.close(); ff.wait()

if __name__ == "__main__":
    main()
