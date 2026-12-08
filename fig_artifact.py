# -*- coding: utf-8 -*-
"""PERSONNAGE + ANIMATIONS de l'artefact « Mindset 24 Coach » (https://claude.ai/artifact/6A3THedpzvmicFnsYFY8M5)
portés en Python/PIL pour les vidéos (décision utilisateur du 08/12/2026 : même personnage, même manière d'animer,
pour le football ET le business). Silhouette de profil crème (#fff6d8) articulée : cuisse + tibia, bras + avant-bras,
tronc, tête ; chaque articulation suit une suite d'angles (comme les animateTransform SVG) interpolée en boucle.
Angles : 0 = vers le bas, négatif = vers l'avant (le personnage regarde à droite ; flip=True pour la gauche).
Usage : from fig_artifact import fig, ball_at, PRESETS, draw_preset
    draw_preset(img, "mur", t, x0, y0, s)   # dessine la scène « passes contre un mur » à l'instant t (s)
"""
import math
from PIL import Image, ImageDraw, ImageFilter

CREAM = (255, 246, 216); GOLDC = (246, 192, 60); ORG = (255, 138, 22)

def _vals(v):
    return [float(a) for a in str(v).split(";")]

def interp(v, t, d):
    """valeur d'une suite « a;b;c » (interpolation linéaire, boucle de durée d) à l'instant t"""
    xs = _vals(v)
    if len(xs) == 1 or d <= 0: return xs[0]
    u = (t % d) / d * (len(xs) - 1); i = min(int(u), len(xs) - 2); f = u - i
    return xs[i] + (xs[i + 1] - xs[i]) * f

def interp2(v, t, d):
    """suite de points « x y;x y » -> (x, y) interpolé"""
    pts = [tuple(float(c) for c in q.split()) + ((0.0,) if len(q.split()) == 1 else ()) for q in str(v).split(";")]
    if len(pts) == 1: return pts[0][:2]
    u = (t % d) / d * (len(pts) - 1); i = min(int(u), len(pts) - 2); f = u - i
    return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f)

def _rot(px, py, a):
    r = math.radians(a); return (px * math.cos(r) - py * math.sin(r), px * math.sin(r) + py * math.cos(r))

def fig_segments(o, t):
    """liste de (p0, p1, largeur, opacité) + tête (centre, rayon) dans le repère du personnage (hanche = 0,0)"""
    d = o.get("d", 0.6); L = interp(o.get("lean", 0), t, d)
    segs = []
    def limb(base, ang0, ang1, l0, l1, w0, w1, alpha, frame=0.0):
        a0 = frame + interp(ang0, t, d); a1 = a0 + interp(ang1, t, d)
        k = (base[0] + _rot(0, l0, a0)[0], base[1] + _rot(0, l0, a0)[1])
        e = (k[0] + _rot(0, l1, a1)[0], k[1] + _rot(0, l1, a1)[1])
        segs.append((base, k, w0, alpha)); segs.append((k, e, w1, alpha))
    # jambe arrière, puis corps (bras arrière, tronc, tête, bras avant), puis jambe avant
    limb((0, 0), o.get("lt", "6"), o.get("lk", "0"), 19, 19, 9, 9, 0.55)
    sh = _rot(0, -32, L)
    limb(sh, o.get("la", "20"), o.get("le", "0"), 15, 14, 8, 8, 0.55, L)
    top = _rot(0, -36, L); segs.append(((0, 0), top, 11, 1.0))
    head = (_rot(0, -47, L), 9)
    arm_front = len(segs)
    limb(sh, o.get("ra", "-20"), o.get("re", "0"), 15, 14, 8, 8, 1.0, L)
    limb((0, 0), o.get("rt", "-6"), o.get("rk", "0"), 19, 19, 9, 9, 1.0)
    return segs, head

def fig(img, x, y, s, o, t, col=CREAM, glow=True):
    """dessine le personnage de l'artefact. (x, y) = hanche à l'écran ; s = échelle (1 = 66 px de haut environ)."""
    d = o.get("d", 0.6)
    if o.get("mv"):
        dx, dy = interp2(o["mv"], t, o.get("md", 3)); x += dx * s; y += dy * s
    if o.get("bob"):
        bx, by = interp2(o["bob"], t, d); x += bx * s; y += by * s
    fl = -1 if o.get("flip") else 1
    segs, (hc, hr) = fig_segments(o, t)
    pad = int(80 * s); w = h = int(200 * s)
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    ox, oy = w / 2, h * 0.6
    P = lambda p: (ox + fl * p[0] * s, oy + p[1] * s)
    for alpha in (0.55, 1.0):   # membres arrière d'abord
        for p0, p1, wd, a in segs:
            if a != alpha: continue
            c = col + (int(255 * a),); r = wd * s / 2
            dl.line((P(p0), P(p1)), fill=c, width=max(1, int(wd * s)))
            for q in (P(p0), P(p1)): dl.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=c)
        if alpha == 0.55:
            q = P(hc); dl.ellipse((q[0] - hr * s, q[1] - hr * s, q[0] + hr * s, q[1] + hr * s), fill=col + (255,))
    if glow:
        g = lay.filter(ImageFilter.GaussianBlur(max(2, 6 * s / 6)))
        img.alpha_composite(g, (int(x - ox), int(y - oy)))
    img.alpha_composite(lay, (int(x - ox), int(y - oy)))

def ball_at(mv, t, dur):
    return interp2(mv, t, dur)

RUN = lambda d: dict(d=d, lean=14, lt="-40;35;-40", lk="15;75;15", rt="35;-40;35", rk="75;15;75", la="40;-45;40", le="-70",
                     ra="-45;40;-45", re="-70", bob="0 0;0 -4;0 0;0 -4;0 0")

# Préréglages = ANIM de l'artefact (coordonnées du viewBox 320x170, sol à y=140, hanche à y=104)
PRESETS = {
    "mur":      dict(figs=[dict(x=90, y=104, d=1.2, lean="0;8;0;0", rt="10;-55;10;10", rk="40;10;40;40", la="20", ra="-30")],
                     ball=("112 133;270 133;112 133", 1.2), wall=(276, 44, 30, 96)),
    "jongle":   dict(figs=[dict(x=150, y=104, d=.8, rt="-6;-45;-6", rk="0;10;0", la="30", ra="-30")], ball=("174 118;178 60;174 118", .8)),
    "controle": dict(figs=[dict(x=120, y=104, d=1.6, lean="0;0;10;0", rt="0;0;-55;0", rk="0;0;15;0", la="15", ra="-15")],
                     ball=("300 133;140 133;135 133;60 133;60 133", 1.6)),
    "sprint":   dict(figs=[dict(x=0, y=104, mv="45 0;270 0;270 0", md=2.2, **RUN(.34))]),
    "slalom":   dict(figs=[dict(x=0, y=104, mv="30 0;260 0", md=4, **dict(RUN(.5), lean=18))],
                     ball=("52 133;84 125;105 133;134 125;155 133;184 125;205 133;234 125;282 133", 4), cones=[80, 130, 180, 230]),
    "match":    dict(figs=[dict(x=80, y=104, d=1.4, rt="-6;-50;-6;-6", la="20", ra="-20"),
                           dict(x=240, y=104, d=1.4, flip=True, rt="-6;-6;-6;-50", la="20", ra="-20")], ball=("100 133;220 133;220 133;100 133", 1.4)),
    "genoux":   dict(figs=[dict(x=160, y=104, d=.4, lt="-85;5;-85", lk="90;5;90", rt="5;-85;5", rk="5;90;5", la="40;-50;40", le="-80", ra="-50;40;-50", re="-80", bob="0 0;0 -4;0 0")]),
    "depart":   dict(figs=[dict(x=0, y=104, d=.34, lean="55;14;14", lt="-80;35;-40", lk="120;75;15", rt="30;-40;35", rk="100;15;75", la="60;-45;40", ra="-30;40;-45", mv="50 14;50 0;250 0;250 0", md=2.4)]),
    "stretch":  dict(figs=[dict(x=160, y=104, d=3, lean="0;-20;0;20;0", la="180;200;180;160;180", ra="180;200;180;160;180", lt="8", rt="-8")]),
    "respire":  dict(figs=[dict(x=160, y=104, d=8, la="15;30;15", ra="-15;-30;-15")]),
    # business
    "parler":   dict(figs=[dict(x=70, y=104, d=1.2, ra="-60;-80;-60", re="-20", la="20")] + [dict(x=xx, y=104, flip=True, la="15", ra="-15") for xx in (150, 200, 250)]),
    "vente":    dict(figs=[dict(x=100, y=104, d=2, ra="-20;-70;-70;-20", re="0", la="15"), dict(x=220, y=104, flip=True, d=2, ra="-20;-20;-70;-20", la="15")]),
    "cible":    dict(figs=[dict(x=70, y=104, d=2, ra="-60;-90;-90", re="0", la="20")]),
    "offre":    dict(figs=[dict(x=230, y=104, d=1, flip=True, la="-60", le="-40", ra="-70;-60;-70", re="-50")]),
    "carnet":   dict(figs=[dict(x=120, y=112, d=1, lt="-80", lk="80", rt="-80", rk="80", la="-40", le="-60", ra="-50;-40;-50", re="-70")]),
    "debout":   dict(figs=[dict(x=160, y=104, d=2, la="15;20;15", ra="-15;-20;-15")]),
    "tete_basse": dict(figs=[dict(x=160, y=104, d=3, lean="-14;-18;-14", la="10", ra="-6", le="10", re="10")]),
    "victoire": dict(figs=[dict(x=160, y=104, d=.8, la="170;160;170", ra="190;200;190", bob="0 0;0 -8;0 0")]),
}

def draw_preset(img, name, t, x0, y0, s, col=CREAM):
    """dessine le préréglage `name` ; (x0, y0) = coin haut-gauche du « viewBox » 320x170 à l'écran, s = échelle"""
    pr = PRESETS[name]; d = ImageDraw.Draw(img)
    if "wall" in pr:
        wx, wy, ww, wh = pr["wall"]; d.rectangle((x0 + wx * s, y0 + wy * s, x0 + (wx + ww) * s, y0 + (wy + wh) * s), fill=(107, 90, 74))
    for cx in pr.get("cones", []):
        d.polygon([(x0 + (cx - 7) * s, y0 + 140 * s), (x0 + cx * s, y0 + 125 * s), (x0 + (cx + 7) * s, y0 + 140 * s)], fill=ORG)
    for o in pr["figs"]:
        fig(img, x0 + o["x"] * s, y0 + o["y"] * s, s, o, t, col)
    if "ball" in pr:
        bx, by = ball_at(pr["ball"][0], t, pr["ball"][1]); d = ImageDraw.Draw(img)
        d.ellipse((x0 + (bx - 7) * s, y0 + (by - 7) * s, x0 + (bx + 7) * s, y0 + (by + 7) * s), fill=GOLDC)
