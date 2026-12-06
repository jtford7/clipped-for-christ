#!/usr/bin/env python3
"""Hand-built 2D cartoon toolkit for the S2 "Storybook cutaway" sermon clips (2026-12-03).

Flat colours, ink outlines, simple rigs (people, sheep, pigs), parallax hills and a camera.
Everything is drawn in code with PIL at 2x and scaled down, so no AI and no stock art.
Rules (Jacob, 2026-12-03): never depict Jesus; symbols only (a lamb, an empty cross, an empty tomb, light).
Coordinates are in final 1080x1920 pixels; the Canvas scales them.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
HC = 2400  # canvas is taller than the frame so the camera can frame low
SS = 2
INK = (38, 26, 30, 255)
OL = 5
SKIN = (222, 170, 128, 255)
SKIN2 = (176, 122, 86, 255)
FONT = '/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf'
_cache = {}


def rgba(c, a=255):
    return tuple(c[:3]) + (a,)


def mix(a, b, u):
    return tuple(int(a[i] + (b[i] - a[i]) * u) for i in range(3)) + (255,)


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def seg(t, a, b):
    """0..1 progress of t through [a, b], eased."""
    return ease((t - a) / (b - a)) if b > a else float(t >= b)


class Canvas:
    def __init__(self):
        self.img = Image.new('RGB', (W * SS, HC * SS), (0, 0, 0))
        self.d = ImageDraw.Draw(self.img, 'RGBA')

    def P(self, pts):
        return [(x * SS, y * SS) for x, y in pts]

    def poly(self, pts, fill, ol=INK, w=OL):
        self.d.polygon(self.P(pts), fill=fill, outline=ol if ol else None, width=int(w * SS) if ol else 0)

    def ell(self, cx, cy, rx, ry, fill, ol=INK, w=OL):
        self.d.ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], fill=fill,
                       outline=ol if ol else None, width=int(w * SS) if ol else 0)

    def circ(self, cx, cy, r, fill, ol=INK, w=OL):
        self.ell(cx, cy, r, r, fill, ol, w)

    def line(self, pts, fill, w):
        self.d.line(self.P(pts), fill=fill, width=max(1, int(w * SS)), joint='curve')

    def rect(self, x0, y0, x1, y1, fill, ol=INK, w=OL, r=0):
        box = [x0 * SS, y0 * SS, x1 * SS, y1 * SS]
        if r:
            self.d.rounded_rectangle(box, r * SS, fill=fill, outline=ol if ol else None, width=int(w * SS) if ol else 0)
        else:
            self.d.rectangle(box, fill=fill, outline=ol if ol else None, width=int(w * SS) if ol else 0)

    def pie(self, cx, cy, rx, ry, a0, a1, fill, ol=INK, w=OL):
        self.d.pieslice([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], a0, a1, fill=fill,
                        outline=ol if ol else None, width=int(w * SS) if ol else 0)

    def chord(self, cx, cy, rx, ry, a0, a1, fill, ol=INK, w=OL):
        self.d.chord([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], a0, a1, fill=fill,
                     outline=ol if ol else None, width=int(w * SS) if ol else 0)

    def arc(self, cx, cy, rx, ry, a0, a1, fill=INK, w=OL):
        self.d.arc([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], a0, a1, fill=fill, width=max(1, int(w * SS)))

    def limb(self, p0, p1, w, fill):
        self.line([p0, p1], INK, w + 2 * OL)
        self.circ(p1[0], p1[1], (w + 2 * OL) / 2, INK, None)
        self.circ(p0[0], p0[1], (w + 2 * OL) / 2, INK, None)
        self.line([p0, p1], fill, w)
        self.circ(p1[0], p1[1], w / 2, fill, None)
        self.circ(p0[0], p0[1], w / 2, fill, None)

    def text(self, x, y, s, size, fill=INK):
        f = ImageFont.truetype(FONT, int(size * SS))
        bb = self.d.textbbox((0, 0), s, font=f)
        self.d.text((x * SS - (bb[2] - bb[0]) / 2 - bb[0], y * SS - (bb[3] - bb[1]) / 2 - bb[1]), s, font=f, fill=fill)

    def layer(self):
        c = Canvas.__new__(Canvas)
        c.img = Image.new('RGBA', self.img.size, (0, 0, 0, 0))
        c.d = ImageDraw.Draw(c.img, 'RGBA')
        return c

    def put(self, layer, angle=0, pivot=None, alpha=1.0):
        im = layer.img
        if angle:
            px, py = pivot
            im = im.rotate(angle, resample=Image.BICUBIC, center=(px * SS, py * SS))
        if alpha < 1:
            a = im.getchannel('A').point(lambda v: int(v * alpha))
            im = im.copy()
            im.putalpha(a)
        self.img.paste(im, (0, 0), im)


# ---------- backgrounds ----------

def gradient(stops):
    """Vertical gradient from [(y_frac, rgb), ...]; cached."""
    key = ('g', tuple((s, tuple(c[:3])) for s, c in stops))
    if key not in _cache:
        ys = np.linspace(0, 1, HC * SS)[:, None]
        out = np.zeros((HC * SS, 3))
        for i in range(3):
            out[:, i] = np.interp(ys[:, 0], [s for s, _ in stops], [c[i] for _, c in stops])
        arr = np.repeat(out[:, None, :], W * SS, axis=1).astype(np.uint8)
        im = Image.fromarray(arr, 'RGB')
        _cache[key] = im
    return _cache[key]


def sky(c, stops):
    c.img.paste(gradient(stops), (0, 0))


def glow(c, cx, cy, r, color, strength=0.55):
    """Soft radial glow (a cached gradient sprite), radius about 2.2 r."""
    R = int(r * 2.2 * SS)
    key = ('glow', R, tuple(color[:3]), round(strength, 2))
    if key not in _cache:
        yy, xx = np.mgrid[-R:R, -R:R]
        dist = np.sqrt(xx ** 2 + yy ** 2) / R
        a = np.clip(1 - dist, 0, 1) ** 2 * 255 * min(1.0, strength)
        arr = np.zeros((2 * R, 2 * R, 4), np.uint8)
        arr[..., :3] = color[:3]
        arr[..., 3] = a.astype(np.uint8)
        _cache[key] = Image.fromarray(arr, 'RGBA')
    sp = _cache[key]
    x0, y0 = int(cx * SS) - R, int(cy * SS) - R
    sx, sy = max(0, -x0), max(0, -y0)
    if sx >= 2 * R or sy >= 2 * R:
        return
    piece = sp.crop((sx, sy, 2 * R, 2 * R))
    if c.img.mode == 'RGBA':
        c.img.alpha_composite(piece, dest=(max(0, x0), max(0, y0)))
    else:
        c.img.paste(piece, (max(0, x0), max(0, y0)), piece)


def sun(c, cx, cy, r, color=(255, 214, 120)):
    glow(c, cx, cy, r, color)
    c.circ(cx, cy, r, rgba(color), None)


def rays(c, cx, cy, t, n=12, length=1800, color=(255, 235, 170), alpha=40, speed=4, width=7):
    for i in range(n):
        a = math.radians(i * 360 / n + t * speed)
        a0, a1 = a - math.radians(width / 2), a + math.radians(width / 2)
        c.poly([(cx, cy), (cx + math.cos(a0) * length, cy + math.sin(a0) * length),
                (cx + math.cos(a1) * length, cy + math.sin(a1) * length)], rgba(color, alpha), None)


def hill(c, base, amp, color, freq=0.004, phase=0.0, shift=0.0, ol=True):
    pts = []
    for i in range(-2, 60):
        x = i * 20
        u = (x + shift) * freq
        y = base - amp * (0.6 * math.sin(u + phase) + 0.4 * math.sin(u * 2.3 + phase * 1.7))
        pts.append((x, y))
    pts += [(1200, HC + 50), (-40, HC + 50)]
    c.poly(pts, color, INK if ol else None, 4)


def hill_y(x, base, amp, freq=0.004, phase=0.0, shift=0.0):
    u = (x + shift) * freq
    return base - amp * (0.6 * math.sin(u + phase) + 0.4 * math.sin(u * 2.3 + phase * 1.7))


def cloud(c, x, y, k=1.0, color=(255, 250, 240), a=235):
    for dx, dy, r in [(-60, 10, 42), (-20, -12, 55), (30, -5, 50), (70, 12, 38), (5, 20, 45)]:
        c.circ(x + dx * k, y + dy * k, r * k, rgba(color, a), INK, 3)
    for dx, dy, r in [(-60, 10, 42), (-20, -12, 55), (30, -5, 50), (70, 12, 38), (5, 20, 45)]:
        c.circ(x + dx * k, y + dy * k, r * k - 3, rgba(color, a), None)


def stars(c, t, seed=3, n=80, top=0, bottom=900):
    rnd = random.Random(seed)
    for _ in range(n):
        x, y, ph = rnd.uniform(0, W), rnd.uniform(top, bottom), rnd.uniform(0, 6.28)
        r = rnd.uniform(1.5, 3.5)
        a = int(140 + 110 * math.sin(t * 3 + ph))
        c.circ(x, y, r, (255, 250, 220, max(0, a)), None)


def sparkle(c, x, y, r, color=(255, 236, 150), a=255):
    pts = []
    for i in range(8):
        ang = math.radians(i * 45)
        rr = r if i % 2 == 0 else r * 0.3
        pts.append((x + math.cos(ang) * rr, y + math.sin(ang) * rr))
    c.poly(pts, rgba(color, a), None)


def dust(c, x, y, t, k=1.0, seed=1):
    rnd = random.Random(seed)
    for _ in range(9):
        ang = rnd.uniform(math.pi, 2 * math.pi)
        sp = rnd.uniform(60, 160) * k
        r = rnd.uniform(25, 50) * k * (1 + t)
        a = int(200 * max(0, 1 - t))
        c.circ(x + math.cos(ang) * sp * t * 2, y + math.sin(ang) * sp * t * 0.8, r, (214, 190, 150, a), None)


def bubble(c, x, y, r, s, t=1.0):
    k = 0.3 + 0.7 * ease(t * 1.0) + 0.08 * math.sin(t * 9) * max(0, 1 - t)
    c.poly([(x - 20 * k, y + r * 0.7 * k), (x - 50 * k, y + r * 1.5 * k), (x + 10 * k, y + r * 0.8 * k)], (255, 255, 255, 255))
    c.ell(x, y, r * 1.25 * k, r * k, (255, 255, 255, 255))
    c.text(x, y, s, r * 1.1 * k)


def note(c, x, y, k=1.0, color=(255, 230, 140, 255)):
    c.circ(x, y, 13 * k, color)
    c.line([(x + 12 * k, y), (x + 12 * k, y - 45 * k), (x + 32 * k, y - 35 * k)], INK, 5 * k)


# ---------- characters ----------

def person(c, x, y, k=1.0, f=1, robe=(150, 92, 60), skin=SKIN, wrap=(232, 222, 192), beard=None, hair=None,
           phase=None, arm_f=15, arm_b=-15, eyes='open', brow=0, carry=None, staff=False, mouth='smile',
           trim=None, look=0, helmet=None, shield=False, shaggy=False, sandals=True, belt=(110, 70, 40)):
    """A robed figure standing on (x, y). Arm angles in degrees: 0 hangs down, + swings forward, 180 points up."""
    bob = -abs(math.sin(phase)) * 7 * k if phase is not None else 0
    yb = y + bob
    if phase is not None:
        s = math.sin(phase)
        feet = [(x - f * s * 18 * k, y - max(0, math.cos(phase)) * 8 * k), (x + f * s * 18 * k, y - max(0, -math.cos(phase)) * 8 * k)]
    else:
        feet = [(x - 16 * k, y), (x + 16 * k, y)]
    sh_b = (x - f * 16 * k, yb - 182 * k)
    sh_f = (x + f * 8 * k, yb - 182 * k)
    L = 86 * k

    def hand(sh, a):
        r = math.radians(a)
        return (sh[0] + f * math.sin(r) * L, sh[1] + math.cos(r) * L)

    if carry == 'wood':
        for i, dy in enumerate([-10, 12, 34]):
            c.rect(x - f * 70 * k - 40 * k, yb - 190 * k + dy * k, x - f * 70 * k + 50 * k, yb - 172 * k + dy * k,
                   (140, 90, 50, 255), INK, 4, r=8 * k)
        c.line([(x - f * 74 * k, yb - 200 * k), (x - f * 74 * k, yb - 128 * k)], (90, 60, 35, 255), 6 * k)
    hb = hand(sh_b, arm_b)
    c.limb(sh_b, hb, 22 * k, mix(robe, (0, 0, 0), 0.18))
    c.circ(hb[0], hb[1], 11 * k, skin)
    for fx, fy in feet:
        col = (95, 60, 38, 255) if sandals else skin
        c.ell(fx + f * 6 * k, fy - 6 * k, 18 * k, 9 * k, col)
    # robe with a curved hem
    hem = [(x + u * 58 * k, yb - 28 * k + math.cos(u * 1.4) * 6 * k) for u in np.linspace(1, -1, 9)]
    pts = [(x - 34 * k, yb - 204 * k), (x + 34 * k, yb - 204 * k)] + hem
    if shaggy:
        hem = []
        for i, u in enumerate(np.linspace(1, -1, 13)):
            hem.append((x + u * 58 * k, yb - 28 * k + (12 * k if i % 2 else 0)))
        pts = [(x - 34 * k, yb - 204 * k), (x + 34 * k, yb - 204 * k)] + hem
    c.poly(pts, rgba(robe))
    if trim:
        c.line([(x - 52 * k, yb - 48 * k), (x + 52 * k, yb - 48 * k)], rgba(trim), 9 * k)
        c.line([(x, yb - 204 * k), (x, yb - 40 * k)], rgba(trim), 6 * k)
    if belt:
        c.line([(x - 42 * k, yb - 118 * k), (x + 42 * k, yb - 118 * k)], rgba(belt), 10 * k)
    if helmet:
        c.poly([(x - 40 * k, yb - 200 * k), (x + 40 * k, yb - 200 * k), (x + 46 * k, yb - 120 * k), (x - 46 * k, yb - 120 * k)], rgba(helmet))
        for j in range(3):
            for i in range(-2, 3):
                c.arc(x + i * 17 * k, yb - (185 - j * 22) * k, 9 * k, 7 * k, 0, 180, INK, 2.5 * k)
    # head
    hx, hy = x + f * look * 4 * k, yb - 240 * k
    c.rect(x - 11 * k, yb - 214 * k, x + 11 * k, yb - 198 * k, skin, INK, 4)
    if hair:
        for i in range(9):
            a = math.radians(150 + i * 30)
            c.circ(hx - f * 6 * k + math.cos(a) * 40 * k, hy - 6 * k + math.sin(a) * 38 * k, 17 * k, rgba(hair))
    c.circ(hx, hy, 42 * k, skin)
    c.circ(hx + f * 40 * k, hy + 4 * k, 9 * k, skin)  # nose
    c.circ(hx + f * 31 * k, hy + 4 * k, 8 * k, skin, None)
    if beard:
        c.chord(hx + f * 4 * k, hy - 1 * k, 44 * k, 60 * k, 10, 170, rgba(beard))
        c.arc(hx + f * 24 * k, hy + 26 * k, 9 * k, 5 * k, 20, 160, INK, 3.5 * k)
    elif mouth == 'smile':
        c.arc(hx + f * 22 * k, hy + 16 * k, 10 * k, 7 * k, 20, 160, INK, 3.5 * k)
    elif mouth == 'o':
        c.circ(hx + f * 22 * k, hy + 20 * k, 6 * k, (90, 30, 30, 255), INK, 3)
    elif mouth == 'sad':
        c.arc(hx + f * 22 * k, hy + 26 * k, 10 * k, 7 * k, 200, 340, INK, 3.5 * k)
    if helmet:
        c.chord(hx, hy - 2 * k, 46 * k, 46 * k, 180, 360, rgba(helmet))
        c.poly([(hx - 10 * k, hy - 46 * k), (hx + 10 * k, hy - 46 * k), (hx + 4 * k, hy - 78 * k), (hx - 4 * k, hy - 78 * k)], (190, 50, 40, 255))
    elif wrap:
        c.chord(hx, hy - 12 * k, 46 * k, 40 * k, 175, 365, rgba(wrap))
        c.poly([(hx - f * 30 * k, hy - 20 * k), (hx - f * 52 * k, hy + 40 * k), (hx - f * 34 * k, hy + 44 * k), (hx - f * 14 * k, hy - 8 * k)], rgba(wrap))
        c.line([(hx - 44 * k, hy - 16 * k), (hx + 44 * k, hy - 16 * k)], mix(wrap, (80, 40, 30), 0.4), 7 * k)
    ey = hy - 1 * k - look * 6 * k
    for ex in (hx + f * 8 * k, hx + f * 26 * k):
        if eyes == 'closed':
            c.arc(ex, ey, 6 * k, 4 * k, 20, 160, INK, 3.5 * k)
        else:
            c.ell(ex, ey, 4.8 * k, 6.2 * k, INK, None)
        if brow:
            c.line([(ex - 7 * k, ey - 14 * k - brow * f * 3 * k), (ex + 7 * k, ey - 14 * k + brow * f * 3 * k)], INK, 3.5 * k)
    hf = hand(sh_f, arm_f)
    c.limb(sh_f, hf, 22 * k, rgba(robe))
    if staff:
        c.line([(hf[0], hf[1] - 70 * k), (hf[0] + f * 4 * k, y)], INK, 13 * k)
        c.line([(hf[0], hf[1] - 70 * k), (hf[0] + f * 4 * k, y)], (130, 90, 50, 255), 8 * k)
    if shield:
        c.circ(x + f * 34 * k, yb - 120 * k, 52 * k, (176, 128, 60, 255))
        c.circ(x + f * 34 * k, yb - 120 * k, 14 * k, (220, 190, 110, 255))
    c.circ(hf[0], hf[1], 11 * k, skin)
    return dict(hand_f=hf, hand_b=hb, head=(hx, hy))


def sheep(c, x, y, k=1.0, f=1, body=(250, 246, 236), face=(70, 58, 58), horns=False, bounce=0.0, glow_a=0, blink=False):
    y = y - abs(math.sin(bounce)) * 10 * k
    if glow_a:
        glow(c, x, y - 60 * k, 90 * k, (255, 240, 190), glow_a)
    for lx in (-38, -14, 18, 40):
        c.line([(x + lx * k, y - 40 * k), (x + lx * k, y)], INK, 9 * k)
    blobs = [(-45, -60, 32), (-15, -78, 36), (20, -74, 34), (45, -58, 30), (0, -48, 38), (-30, -42, 28), (30, -42, 28)]
    for dx, dy, r in blobs:
        c.circ(x + dx * k, y + dy * k, r * k, rgba(body))
    for dx, dy, r in blobs:
        c.circ(x + dx * k, y + dy * k, r * k - 4, rgba(body), None)
    hx, hy = x + f * 68 * k, y - 82 * k
    c.ell(hx - f * 18 * k, hy - 6 * k, 18 * k, 9 * k, rgba(face))  # ear
    c.ell(hx, hy + 6 * k, 24 * k, 30 * k, rgba(face))
    c.circ(hx - f * 4 * k, hy - 18 * k, 14 * k, rgba(body))
    if horns:
        c.arc(hx - f * 10 * k, hy - 4 * k, 26 * k, 24 * k, 0, 300, (120, 95, 70, 255), 9 * k)
    if blink:
        c.arc(hx + f * 8 * k, hy + 2 * k, 5 * k, 3 * k, 20, 160, (255, 255, 255, 255), 3 * k)
    else:
        c.circ(hx + f * 8 * k, hy + 2 * k, 4.5 * k, (255, 255, 255, 255), None)


def pig(c, x, y, k=1.0, f=1, phase=0.0):
    pink, dark = (240, 160, 170, 255), (200, 110, 125, 255)
    y = y - abs(math.sin(phase)) * 8 * k
    for lx in (-42, -18, 18, 42):
        c.rect(x + lx * k - 8 * k, y - 32 * k, x + lx * k + 8 * k, y, dark, INK, 4, r=4 * k)
    c.arc(x - f * 78 * k, y - 66 * k, 14 * k, 14 * k, 0, 300, INK, 5 * k)
    c.ell(x, y - 52 * k, 74 * k, 44 * k, pink)
    hx, hy = x + f * 66 * k, y - 62 * k
    c.poly([(hx - 20 * k, hy - 22 * k), (hx - 2 * k, hy - 52 * k), (hx + 8 * k, hy - 20 * k)], dark)
    c.circ(hx, hy, 32 * k, pink)
    c.ell(hx + f * 28 * k, hy + 6 * k, 13 * k, 16 * k, dark)
    c.circ(hx + f * 26 * k, hy + 1 * k, 3 * k, INK, None)
    c.circ(hx + f * 31 * k, hy + 11 * k, 3 * k, INK, None)
    c.circ(hx + f * 6 * k, hy - 10 * k, 4.5 * k, INK, None)


# ---------- objects ----------

def house(c, x, y, w=300, h=260, wall=(214, 168, 112), door=(98, 62, 40), lit=False, blood=0.0, window=True):
    c.rect(x - w / 2, y - h, x + w / 2, y, rgba(wall))
    c.rect(x - w / 2 - 12, y - h - 18, x + w / 2 + 12, y - h + 4, mix(wall, (0, 0, 0), 0.15))
    for i in range(5):
        c.line([(x - w / 2 + 20, y - h + 40 + i * 48), (x - w / 2 + 50, y - h + 40 + i * 48)], mix(wall, (0, 0, 0), 0.2), 3)
    dw, dh = w * 0.32, h * 0.62
    c.rect(x - dw / 2 - 14, y - dh - 16, x + dw / 2 + 14, y, mix(wall, (60, 30, 10), 0.3))
    c.rect(x - dw / 2, y - dh, x + dw / 2, y, (255, 196, 100, 255) if lit else rgba(door))
    if window:
        c.rect(x + w * 0.24, y - h * 0.78, x + w * 0.42, y - h * 0.55, (255, 200, 110, 255) if lit else (60, 40, 40, 255))
    if blood > 0:
        red = (178, 24, 30, 235)
        lx0, lx1 = x - dw / 2 - 14, x + dw / 2 + 14
        p = min(1, blood * 3)
        c.rect(lx0 + 4, y - dh - 14, lx0 + 4 + (lx1 - lx0 - 8) * p, y - dh - 2, red, None)
        if blood > 0.33:
            q = min(1, (blood - 0.33) * 3)
            c.rect(lx0 + 3, y - dh - 2, lx0 + 13, y - dh - 2 + dh * q, red, None)
        if blood > 0.66:
            q = min(1, (blood - 0.66) * 3)
            c.rect(lx1 - 13, y - dh - 2, lx1 - 3, y - dh - 2 + dh * q, red, None)


def pyramid(c, x, y, s, color=(214, 176, 110)):
    c.poly([(x - s, y), (x, y - s * 0.9), (x + s, y)], rgba(color))
    c.poly([(x, y - s * 0.9), (x + s, y), (x + s * 0.25, y)], mix(color, (0, 0, 0), 0.22), None)


def cross(c, x, y, s=1.0, color=(88, 58, 40)):
    c.rect(x - 16 * s, y - 380 * s, x + 16 * s, y, rgba(color), INK, 5, r=4)
    c.rect(x - 120 * s, y - 300 * s, x + 120 * s, y - 268 * s, rgba(color), INK, 5, r=4)


def bush(c, x, y, k=1.0, color=(84, 120, 60)):
    for dx, dy, r in [(-50, -30, 40), (0, -50, 50), (50, -30, 40), (-20, -10, 35), (25, -10, 35)]:
        c.circ(x + dx * k, y + dy * k, r * k, rgba(color))
    for i in range(7):
        a = i * 0.9
        c.line([(x + math.cos(a) * 20 * k, y - 40 * k), (x + math.cos(a) * 70 * k, y - 40 * k - math.sin(a) * 50 * k)], (70, 50, 30, 255), 4 * k)


def altar(c, x, y, k=1.0, wood=True):
    rnd = random.Random(7)
    for row in range(3):
        for i in range(4 - row):
            cx = x + (i - (3 - row) / 2) * 62 * k
            c.ell(cx, y - 26 * k - row * 46 * k, 33 * k, 25 * k, mix((150, 140, 128), (110, 100, 90), rnd.random()))
    if wood:
        for i in range(3):
            c.rect(x - 95 * k, y - 160 * k - i * 20 * k, x + 95 * k, y - 142 * k - i * 20 * k, (140, 90, 50, 255), INK, 4, r=8)


def tomb(c, x, y, opening_light=0.0, t=0):
    c.poly([(x - 330, y), (x - 300, y - 300), (x - 160, y - 430), (x + 60, y - 450), (x + 260, y - 340), (x + 340, y)], (140, 132, 122, 255))
    c.ell(x - 20, y - 130, 110, 130, (34, 28, 30, 255))
    if opening_light:
        rays(c, x - 20, y - 130, t, n=10, length=900, color=(255, 236, 170), alpha=int(70 * opening_light), speed=6, width=9)
        glow(c, x - 20, y - 130, 90, (255, 240, 190), 0.8 * opening_light)
        c.ell(x - 20, y - 130, 100, 120, (255, 244, 205, int(230 * opening_light)), None)
    c.circ(x + 230, y - 120, 125, (160, 152, 142, 255))
    c.circ(x + 230, y - 120, 70, None if False else (150, 142, 132, 255), None)
    c.arc(x + 230, y - 120, 70, 70, 200, 330, INK, 4)


def fence(c, y, x0=-20, x1=1100):
    for x in range(int(x0), int(x1), 120):
        c.rect(x - 9, y - 170, x + 9, y + 10, (120, 82, 50, 255), INK, 4)
    for dy in (-140, -80):
        c.rect(x0, y + dy, x1, y + dy + 20, (140, 98, 60, 255), INK, 4)


def mist(c, x, y, t, k=1.0, a=70, seed=5):
    rnd = random.Random(seed)
    for i in range(26):
        ox, oy = rnd.uniform(-260, 260), rnd.uniform(-120, 120)
        r = rnd.uniform(60, 130)
        ph = rnd.uniform(0, 6.28)
        c.circ(x + (ox + 30 * math.sin(t * 1.3 + ph)) * k, y + (oy + 20 * math.cos(t * 1.7 + ph)) * k, r * k, (40, 20, 60, a), None)


# ---------- camera ----------

def camera(img, z=1.0, cx=540, cy=960, shake=0.0, t=0.0):
    if shake:
        cx += math.sin(t * 53) * shake
        cy += math.cos(t * 41) * shake
    w, h = W / z, H / z
    cx = min(max(cx, w / 2), W - w / 2)
    cy = min(max(cy, h / 2), HC - h / 2)
    box = ((cx - w / 2) * SS, (cy - h / 2) * SS, (cx + w / 2) * SS, (cy + h / 2) * SS)
    return img.resize((W, H), Image.LANCZOS, box=box, reducing_gap=2.0).convert('RGB')
