#!/usr/bin/env python3
"""Shot library for the three S2 Storybook cutaway clips (2026-12-03).

Each shot is fn(c, t, d) -> camera kwargs, where t is seconds into the shot and d its length.
No shot depicts Jesus: he is shown only through symbols (a lamb in light, an empty cross, an empty tomb).

Preview stills:  python3 scripts/cartoon_shots.py sheet <out.png>
Render one shot: python3 scripts/cartoon_shots.py render <name> <seconds> <out.mp4>
"""
import math, subprocess, sys
from cartoon import *  # noqa: F401,F403
import cartoon as K

DAWN = [(0, (255, 168, 120)), (0.35, (255, 204, 150)), (0.62, (255, 232, 190)), (1, (255, 240, 210))]
DAY = [(0, (120, 182, 232)), (0.55, (190, 222, 240)), (1, (236, 240, 230))]
NIGHT = [(0, (16, 20, 52)), (0.5, (40, 44, 96)), (1, (70, 60, 110))]
HOT = [(0, (250, 160, 70)), (0.5, (255, 206, 120)), (1, (255, 226, 160))]
DUSK = [(0, (40, 26, 60)), (0.45, (110, 50, 80)), (0.75, (200, 100, 80)), (1, (240, 150, 90))]
GOLD = [(0, (255, 196, 110)), (0.5, (255, 226, 160)), (1, (255, 246, 214))]

ABRAHAM = dict(robe=(140, 84, 56), wrap=(236, 226, 196), beard=(238, 236, 230))
ISAAC = dict(robe=(70, 120, 170), wrap=(226, 200, 140))
SON = dict(robe=(96, 140, 86), wrap=(200, 170, 120))
FATHER = dict(robe=(120, 80, 140), wrap=(236, 230, 214), beard=(225, 225, 225))
DAVID = dict(robe=(170, 120, 70), wrap=None, hair=(110, 60, 30), skin=SKIN)
SOLDIER = dict(robe=(150, 70, 60), wrap=None, helmet=(170, 170, 176), shield=True)


def walk(t, speed=7.0):
    return t * speed


# ---------------- clip 1: Where is the lamb? ----------------

def moriah_walk(c, t, d):
    sky(c, DAWN)
    sun(c, 760, 760, 90)
    hill(c, 980, 260, (196, 130, 120), freq=0.003, phase=1.2, shift=t * 6)
    c.poly([(380, 1000), (620, 560), (700, 620), (900, 1000)], (170, 110, 110, 255))  # Moriah
    hill(c, 1240, 120, (214, 160, 110), freq=0.005, phase=0.3, shift=t * 14)
    hill(c, 1500, 60, (176, 124, 80), freq=0.006, phase=2.0, shift=t * 30)
    x = 330 + t * 30
    person(c, x + 170, 1560, k=1.25, f=1, phase=walk(t), arm_f=10, staff=True, **ABRAHAM)
    person(c, x - 60, 1580, k=0.95, f=1, phase=walk(t) + 1.3, carry='wood', arm_f=25, **ISAAC)
    bush(c, 980 - t * 30, 1640, 1.1)
    return dict(z=1.05 + t * 0.006, cx=540 + t * 8, cy=1050)


def isaac_asks(c, t, d):
    sky(c, DAWN)
    sun(c, 300, 600, 70)
    hill(c, 1200, 50, (196, 140, 100), freq=0.004)
    altar(c, 540, 1440, 1.1)
    person(c, 290, 1600, k=1.35, f=1, arm_f=5, staff=True, brow=1 if t > 3 else 0, look=-0.3, **ABRAHAM)
    person(c, 800, 1620, k=1.0, f=-1, arm_f=40 + 10 * math.sin(t * 3), look=1.2, mouth='o', **ISAAC)
    if t > 3.4:
        K.bubble(c, 740, 1150, 70, '?', t - 3.4)
    return dict(z=1.1 + t * 0.012, cx=540, cy=1250)


def provide_lamb(c, t, d):
    sky(c, GOLD)
    rays(c, 540, -100, t, n=14, alpha=int(50 * seg(t, 0, 2)))
    hill(c, 1250, 40, (200, 150, 100), freq=0.004)
    altar(c, 300, 1450, 0.9)
    person(c, 520, 1640, k=1.4, f=1, arm_f=20, arm_b=135 + 8 * math.sin(t * 2), look=2.5, eyes='open', **ABRAHAM)
    u = seg(t, 4.5, 6.0)
    if u > 0:
        bush(c, 860, 1700, 1.4, (70, 110, 50))
        sheep(c, 860, 1680 + (1 - u) * 120, k=1.15, f=-1, body=(214, 200, 180), face=(90, 70, 60), horns=True, bounce=t * 4)
        bush(c, 820, 1760, 0.9, (90, 130, 60))
        for i in range(4):
            K.sparkle(c, 860 + 120 * math.cos(t * 2 + i * 1.6), 1500 + 80 * math.sin(t * 2 + i * 1.6), 22 * u, a=int(220 * u))
    return dict(z=1.05 + t * 0.01, cx=600, cy=1250)


def egypt_night(c, t, d):
    sky(c, NIGHT)
    stars(c, t)
    glow(c, 820, 420, 70, (240, 240, 210), 0.35)
    c.circ(820, 420, 70, (248, 244, 222, 255), None)
    pyramid(c, 260, 1150, 260, (120, 100, 110))
    pyramid(c, 640, 1150, 180, (110, 92, 104))
    hill(c, 1160, 20, (60, 52, 80), freq=0.003, ol=False)
    for i, x in enumerate([130, 470, 810, 1150]):
        house(c, x - t * 6, 1700, w=300, h=300, wall=(130, 104, 110), lit=True, window=True)
    c.rect(-20, 1700, 1100, 2460, (70, 58, 80, 255), None)
    return dict(z=1.0 + t * 0.012, cx=540, cy=1150)


def passover_lamb(c, t, d):
    sky(c, [(0, (60, 44, 70)), (1, (120, 84, 80))])
    glow(c, 540, 1300, 300, (255, 190, 110), 0.5)
    house(c, 540, 1500, w=820, h=900, wall=(176, 132, 96), lit=True, window=False)
    c.rect(-20, 1500, 1100, 2460, (120, 90, 70, 255), None)
    sheep(c, 520, 1700, k=1.7, f=1, bounce=t * 3, blink=(t % 2.2) < 0.15)
    return dict(z=1.15 + t * 0.03, cx=540, cy=1450)


def destroyer_passes(c, t, d):
    sky(c, NIGHT)
    stars(c, t, seed=8)
    for i, x in enumerate([180, 540, 900]):
        house(c, x, 1560, w=330, h=380, wall=(150, 118, 110), blood=1.0, lit=False)
    c.rect(-20, 1560, 1100, 2460, (64, 52, 70, 255), None)
    mx = -400 + t * (1900 / d)
    my = 1000 + 120 * math.sin(t * 0.9)
    mist(c, mx, my, t, k=1.3, a=60)
    for i, x in enumerate([180, 540, 900]):  # warm glow under each marked door: the household is safe
        if abs(mx - x) < 300:
            K.glow(c, x, 1450, 60, (255, 200, 120), 0.4)
    return dict(z=1.05, cx=540, cy=1200, shake=2 * (abs(mx - 540) < 400), t=t)


def marking_door(c, t, d):
    sky(c, NIGHT)
    house(c, 540, 1700, w=900, h=1100, wall=(190, 150, 112), blood=seg(t, 1.0, d - 1.5), window=False)
    c.rect(-20, 1700, 1100, 2460, (100, 80, 70, 255), None)
    p = seg(t, 1.0, d - 1.5)
    dw, dh = 900 * 0.32, 1100 * 0.62
    lx0, lx1, ly = 540 - dw / 2 - 14, 540 + dw / 2 + 14, 1700 - dh - 8
    if p < 0.33:
        bx, by = lx0 + (lx1 - lx0) * p * 3, ly
    elif p < 0.66:
        bx, by = lx0 + 8, ly + dh * (p - 0.33) * 3
    else:
        bx, by = lx1 - 8, ly + dh * (p - 0.66) * 3
    # a forearm reaching in from the right with a hyssop bunch
    c.limb((1200, by + 220), (bx + 60, by + 40), 60, (140, 84, 56, 255))
    c.circ(bx + 50, by + 30, 30, SKIN)
    c.line([(bx + 50, by + 30), (bx, by)], (90, 70, 40, 255), 10)
    for i in range(7):
        a = i * 0.9
        c.circ(bx + 18 * math.cos(a), by + 18 * math.sin(a), 16, (90, 140, 70, 255), INK, 3)
    c.ell(bx, by + 6, 16, 10, (178, 24, 30, 255), None)
    return dict(z=1.0 + t * 0.008, cx=540, cy=1150)


def safe_home(c, t, d):
    sky(c, [(0, (70, 44, 36)), (1, (120, 78, 54))])
    fl = 1 + 0.06 * math.sin(t * 13) + 0.04 * math.sin(t * 7.3)
    glow(c, 540, 1080, 180 * fl, (255, 200, 120), 0.55)
    c.rect(-20, 1500, 1100, 2460, (96, 64, 46, 255), None)
    # the door behind them, marked
    c.rect(780, 820, 1020, 1500, (98, 62, 40, 255))
    c.rect(760, 790, 1040, 820, (178, 24, 30, 255), None)
    c.rect(760, 820, 780, 1500, (178, 24, 30, 255), None)
    c.rect(1020, 820, 1040, 1500, (178, 24, 30, 255), None)
    person(c, 300, 1660, k=1.15, f=1, arm_f=60, eyes='closed', **ABRAHAM)
    person(c, 480, 1680, k=0.8, f=1, arm_f=50, eyes='closed', robe=(200, 120, 80), wrap=(240, 220, 190))
    person(c, 680, 1680, k=0.85, f=-1, arm_f=50, eyes='closed', robe=(90, 120, 160), wrap=(230, 210, 170))
    c.rect(230, 1560, 800, 1620, (130, 86, 50, 255), r=12)  # table
    c.ell(440, 1550, 70, 22, (230, 196, 130, 255))  # bread
    c.ell(600, 1550, 40, 18, (230, 196, 130, 255))
    c.rect(520, 1030, 560, 1080, (160, 110, 70, 255), r=6)  # lamp
    c.poly([(540, 1030 - 40 * fl), (525, 1030), (555, 1030)], (255, 210, 100, 255), None)
    return dict(z=1.05 + t * 0.01, cx=540, cy=1250)


def john_jordan(c, t, d):
    sky(c, DAY)
    cloud(c, 260 + t * 8, 520, 1.1)
    cloud(c, 820 + t * 5, 380, 0.8)
    hill(c, 1050, 160, (210, 176, 120), freq=0.004, phase=1)
    hill(c, 1250, 60, (150, 170, 90), freq=0.006, phase=2)
    c.rect(-20, 1420, 1100, 2460, (90, 160, 190, 255), None)
    for i in range(6):
        y = 1480 + i * 70
        c.line([(-20 + ((t * 30 + i * 90) % 300), y), (180 + ((t * 30 + i * 90) % 300), y)], (200, 230, 240, 200), 5)
        c.line([(560 + ((t * 25 + i * 70) % 300), y + 30), (760 + ((t * 25 + i * 70) % 300), y + 30)], (200, 230, 240, 200), 5)
    for x in (60, 120, 980, 1040):
        for j in range(4):
            c.line([(x + j * 10, 1440), (x + j * 10 + 20 * math.sin(t + j), 1260 - j * 20)], (90, 120, 60, 255), 6)
    point = seg(t, 5.0, 6.0)
    person(c, 420, 1640, k=1.45, f=1, robe=(150, 110, 70), wrap=None, hair=(80, 50, 30), beard=(90, 56, 34),
           shaggy=True, belt=(80, 50, 30), arm_f=20 + 75 * point, arm_b=-10, staff=False, look=0)
    c.rect(-20, 1560, 1100, 2460, (90, 160, 190, 150), None)  # water over his legs
    return dict(z=1.05 + t * 0.008, cx=520, cy=1200)


def behold_lamb(c, t, d):
    sky(c, GOLD)
    rays(c, 540, 1150, t, n=16, length=1600, alpha=60, speed=6)
    sun(c, 540, 1150, 120, (255, 236, 170))
    hill(c, 1450, 120, (220, 170, 100), freq=0.003, phase=1.5)
    sheep(c, 540, 1380, k=1.5, f=1, glow_a=0.5, blink=(t % 3) < 0.15)
    return dict(z=1.0 + t * 0.03, cx=540, cy=1250)


# ---------------- clip 2: Will the Father take you back? ----------------

def far_country(c, t, d):
    sky(c, HOT)
    sun(c, 820, 420, 110, (255, 240, 170))
    hill(c, 1100, 60, (210, 150, 90), freq=0.004, ol=False)
    c.rect(-20, 1200, 1100, 2460, (214, 150, 90, 255), None)
    rnd = K.random.Random(4)
    for _ in range(26):
        x, y = rnd.uniform(0, 1080), rnd.uniform(1260, 1900)
        c.line([(x, y), (x + rnd.uniform(-60, 60), y + rnd.uniform(10, 40)), (x + rnd.uniform(-90, 90), y + rnd.uniform(30, 70))], (150, 96, 60, 255), 4)
    # dead tree
    c.line([(880, 1300), (870, 980)], INK, 34)
    c.line([(880, 1300), (870, 980)], (110, 74, 50, 255), 24)
    for a, b in [((870, 1080), (780, 990)), ((872, 1030), (960, 950)), ((870, 990), (840, 900))]:
        c.line([a, b], (110, 74, 50, 255), 12)
    # circling bird
    bx, by = 600 + 120 * math.cos(t * 0.8), 560 + 40 * math.sin(t * 0.8)
    c.line([(bx - 40, by - 10), (bx, by + 5), (bx + 40, by - 10)], INK, 6)
    x = 800 - t * 40
    shake = seg(t, 5, 6) * (1 - seg(t, 8, 9))
    hf = person(c, x, 1640, k=1.25, f=-1, phase=walk(t, 5) if t < 5 else None, arm_f=20 + 70 * shake, eyes='open', mouth='sad', brow=-1, **SON)['hand_f']
    if shake:
        c.ell(hf[0] - 10 + 6 * math.sin(t * 30), hf[1] + 30, 26, 32, (150, 110, 70, 255))
    return dict(z=1.05, cx=540, cy=1250)


def pig_field(c, t, d):
    sky(c, [(0, (150, 170, 180)), (1, (210, 210, 190))])
    hill(c, 1050, 60, (140, 150, 90), freq=0.004)
    c.rect(-20, 1200, 1100, 2460, (120, 90, 60, 255), None)
    for i in range(8):
        c.ell(150 + i * 130, 1500 + (i % 3) * 100, 90, 20, (96, 70, 46, 255), None)
    fence(c, 1260)
    for i, (x, y) in enumerate([(240, 1600), (560, 1720), (860, 1620)]):
        pig(c, x + 10 * math.sin(t + i), y, k=1.1, f=1 if i % 2 else -1, phase=t * 3 + i)
    person(c, 640, 1500, k=1.1, f=-1, arm_f=60 + 40 * abs(math.sin(t * 2)), mouth='sad', brow=-1, **SON)
    for i in range(3):
        u = ((t * 0.9 + i / 3) % 1)
        px, py = 560 - u * 280, 1360 + (u - 0.5) ** 2 * 900 - 220
        c.ell(px, py, 18, 8, (120, 150, 60, 255))
    for i in range(3):
        fx, fy = 300 + 60 * math.sin(t * 6 + i), 1450 + 30 * math.cos(t * 7 + i * 2)
        c.circ(fx, fy, 5, INK, None)
    return dict(z=1.02 + t * 0.006, cx=540, cy=1300)


def longing(c, t, d):
    sky(c, [(0, (120, 130, 150)), (1, (180, 180, 170))])
    c.rect(-20, 1250, 1100, 2460, (110, 84, 58, 255), None)
    fence(c, 1330)
    pig(c, 300, 1720, k=1.3, f=1, phase=t * 4)
    for i in range(3):
        c.ell(430 + i * 30, 1720, 20, 9, (120, 150, 60, 255))
    person(c, 760, 1760, k=1.3, f=-1, arm_f=40, arm_b=30, mouth='sad', brow=-1, look=0.6, **SON)
    for i in range(3):
        a = t * 4 + i
        c.arc(760, 1600, 40 + i * 14 + 6 * math.sin(a), 20, 200, 340, INK, 3)
    c.ell(880, 1360 + (t * 40) % 60, 8, 12, (140, 190, 240, 255), INK, 3)  # sweat drop
    cloud(c, 560, 600, 1.2, (170, 170, 180))
    return dict(z=1.1 + t * 0.01, cx=600, cy=1450)


def arise(c, t, d):
    sky(c, [(0, (150, 180, 220)), (0.7, (250, 210, 170)), (1, (255, 230, 190))])
    hill(c, 1000, 40, (120, 170, 90), freq=0.004, phase=0.5)
    house(c, 300, 960, w=90, h=80, lit=True)
    glow(c, 300, 930, 40, (255, 220, 140), 0.5)
    c.rect(-20, 1250, 1100, 2460, (110, 84, 58, 255), None)
    fence(c, 1330)
    up = seg(t, 0.5, 2.5)
    person(c, 760, 1760 - 0 * up, k=1.3 + 0.1 * up, f=-1, arm_f=40 + 100 * seg(t, 3, 4), look=1.2 * up, mouth='smile' if up > 0.8 else 'sad', **SON)
    if t > 3:
        u = seg(t, 3, 4)
        c.circ(600, 1370, 14 * u, (255, 255, 255, 255))
        c.circ(560, 1310, 24 * u, (255, 255, 255, 255))
        c.ell(420, 1180, 170 * u, 120 * u, (255, 255, 255, 255))
        if u > 0.8:
            house(c, 420, 1240, w=150, h=120, lit=True, window=True)
    return dict(z=1.05, cx=560, cy=1300)


def road_home(c, t, d):
    sky(c, [(0, (250, 150, 110)), (0.6, (255, 210, 160)), (1, (255, 236, 200))])
    sun(c, 200, 820, 80)
    hill(c, 1000, 120, (120, 160, 90), freq=0.004, phase=0.2)
    house(c, 820, 900, w=120, h=100, lit=True)
    hill(c, 1300, 80, (100, 150, 80), freq=0.005, phase=1.5)
    road = [(540 + 200 * math.sin(u * 3.2), 2460 - u * 1060) for u in [i / 40 for i in range(41)]]
    for i in range(40):
        w = 260 * (1 - i / 44)
        (x0, y0), (x1, y1) = road[i], road[i + 1]
        c.poly([(x0 - w, y0), (x0 + w, y0), (x1 + w * 0.97, y1), (x1 - w * 0.97, y1)], (214, 186, 130, 255), None)
    u = 0.25 + t / d * 0.35
    i = int(u * 40)
    x, y = road[i]
    person(c, x, y, k=1.1 * (1 - u * 0.9), f=1, phase=walk(t, 6), **SON)
    return dict(z=1.0, cx=540, cy=1150)


def father_runs(c, t, d):
    sky(c, [(0, (250, 160, 120)), (0.6, (255, 214, 170)), (1, (255, 236, 200))])
    hill(c, 1150, 60, (120, 170, 90), freq=0.004)
    house(c, 960, 1300, w=280, h=240, lit=True)
    c.rect(-20, 1300, 1100, 2460, (110, 160, 80, 255), None)
    c.poly([(-20, 1700), (1100, 1560), (1100, 1640), (-20, 1800)], (214, 186, 130, 255), None)
    see = t < 2.6
    meet = seg(t, 2.6, 6.0)
    fx = 860 - 380 * meet
    sx = 160 + 140 * seg(t, 0, 6.0)
    person(c, sx, 1760, k=1.2, f=1, phase=walk(t, 5) if meet < 1 else None, arm_f=20 if meet < 1 else 85, mouth='sad' if meet < 1 else 'smile', eyes='closed' if meet >= 1 else 'open', **SON)
    person(c, fx, 1700, k=1.3, f=-1, phase=walk(t, 13) if 0 < meet < 1 else None,
           arm_f=150 if see else (60 if meet < 1 else 90), arm_b=-40 if 0 < meet < 1 else (80 if meet >= 1 else -10),
           eyes='closed' if meet >= 1 else 'open', **FATHER)
    if meet >= 1:
        for i in range(3):
            a = t * 2 + i * 2
            K.sparkle(c, 380 + 80 * math.cos(a), 1300 + 60 * math.sin(a), 24)
    return dict(z=1.05 + 0.1 * meet, cx=540 - 150 * meet, cy=1350)


def robe_ring(c, t, d):
    sky(c, [(0, (250, 170, 120)), (1, (255, 226, 180))])
    house(c, 540, 1500, w=900, h=700, wall=(214, 172, 120), lit=True, window=True)
    c.rect(-20, 1500, 1100, 2460, (180, 140, 100, 255), None)
    r = seg(t, 0.5, 2.5)
    robe = (96, 140, 86) if r < 1 else (176, 40, 52)
    hand = person(c, 540, 1760, k=1.45, f=1, arm_f=30 + 60 * seg(t, 4, 5), mouth='smile', robe=robe, wrap=(200, 170, 120),
                  trim=(232, 190, 90) if r >= 1 else None, sandals=t > 6.8)['hand_f']
    if r < 1:  # the robe coming down onto him
        y = 700 + r * 760
        c.poly([(470, y), (610, y), (650, y + 300), (430, y + 300)], (176, 40, 52, 255))
        c.line([(440, y + 280), (640, y + 280)], (232, 190, 90, 255), 10)
    person(c, 150, 1700, k=1.0, f=1, arm_f=70, robe=(200, 190, 170), wrap=(240, 236, 220))
    person(c, 930, 1700, k=1.0, f=-1, arm_f=70 if t < 6.8 else 20, robe=(200, 190, 170), wrap=(240, 236, 220))
    if 4.5 < t:
        u = seg(t, 4.5, 5.5)
        c.circ(hand[0], hand[1], 12, (240, 196, 70, 255), INK, 3)
        K.sparkle(c, hand[0] + 10, hand[1] - 10, 40 * u * (1 + 0.2 * math.sin(t * 8)))
    if 6.8 < t:
        u = seg(t, 6.8, 7.8)
        for x in (520, 560):
            K.sparkle(c, x + 10, 1750, 30 * u)
    return dict(z=1.05 + t * 0.01, cx=540, cy=1350)


def feast(c, t, d):
    sky(c, NIGHT)
    stars(c, t, seed=11, bottom=700)
    for row, y in enumerate([1060, 1180]):
        pts = [(x, y + 60 * math.sin(x / 200 + row) + 10 * math.sin(t * 2)) for x in range(-20, 1120, 40)]
        c.line(pts, INK, 4)
        for i, (x, yy) in enumerate(pts[1::4]):
            col = [(255, 200, 90), (255, 140, 90), (255, 230, 140)][i % 3]
            glow(c, x, yy + 30, 26, col, 0.5)
            c.circ(x, yy + 30, 22, rgba(col))
    c.rect(-20, 1500, 1100, 2460, (90, 66, 70, 255), None)
    for i, (x, rob) in enumerate([(130, (200, 120, 80)), (330, (90, 140, 190)), (750, (210, 170, 90)), (950, (120, 160, 110))]):
        hop = abs(math.sin(t * 5 + i)) * 30
        person(c, x, 1700 - hop, k=0.95, f=1 if x < 540 else -1, arm_f=150 + 20 * math.sin(t * 6 + i), arm_b=140, robe=rob, wrap=(240, 230, 210))
    person(c, 470, 1720, k=1.15, f=1, arm_f=80, arm_b=80, eyes='closed', **FATHER)
    person(c, 610, 1720, k=1.1, f=-1, arm_f=80, eyes='closed', robe=(176, 40, 52), wrap=(200, 170, 120), trim=(232, 190, 90))
    c.rect(100, 1760, 980, 1830, (130, 86, 50, 255), r=14)
    for i in range(6):
        u = (t * 0.4 + i / 6) % 1
        note(c, 150 + i * 160 + 30 * math.sin(t + i), 1400 - u * 600, 1.0, (255, 230, 140, int(255 * (1 - u))))
    return dict(z=1.0 + t * 0.02, cx=540, cy=1250)


# ---------------- clip 3: Who will face death for you? ----------------

def valley(c, t, shift=0.0):
    sky(c, DAY)
    cloud(c, 200 + t * 10, 420, 1.0)
    cloud(c, 860 + t * 6, 300, 0.8)
    hill(c, 1150, 260, (150, 170, 100), freq=0.0058, phase=-0.6, shift=shift)
    c.rect(-20, 1380, 1100, 2460, (190, 170, 110, 255), None)


def giant_valley(c, t, d):
    valley(c, t)
    step = math.sin(t * 2.2)
    x = 420 + t * 30
    person(c, x, 1800, k=2.9, f=1, phase=t * 2.2, arm_f=40, arm_b=-20, beard=(126, 84, 52), helmet=(196, 150, 70),
           wrap=None, robe=(120, 90, 70), mouth=None, brow=1)
    hf = (x + 2.9 * 8 + math.sin(math.radians(40)) * 86 * 2.9, 1800 - 182 * 2.9 + math.cos(math.radians(40)) * 86 * 2.9)
    c.line([(hf[0] - 40, hf[1] + 300), (hf[0] + 60, hf[1] - 700)], INK, 22)
    c.line([(hf[0] - 40, hf[1] + 300), (hf[0] + 60, hf[1] - 700)], (120, 84, 50, 255), 14)
    c.poly([(hf[0] + 60, hf[1] - 700), (hf[0] + 40, hf[1] - 640), (hf[0] + 90, hf[1] - 650)], (200, 200, 210, 255))
    if abs(step) > 0.97:
        dust(c, x, 1800, 0.4, 1.2, seed=int(t * 2))
    return dict(z=1.0, cx=540, cy=1100, shake=6 * (abs(step) > 0.9), t=t)


def soldiers_fear(c, t, d):
    valley(c, t)
    for i, x in enumerate([260, 430, 600, 770]):
        jit = 4 * math.sin(t * 40 + i)
        person(c, x + jit, 1760 - (i % 2) * 30, k=1.1, f=1, arm_f=30, mouth='o', brow=-1, **SOLDIER)
        if (t * 2 + i) % 3 < 1.5:
            c.ell(x + 44, 1450, 8, 12, (140, 190, 240, 255), INK, 3)
    c.rect(-20, 1740, 1100, 2460, (150, 140, 90, 255))
    sh = seg(t, 0.5, d)
    c.rect(-20, 0, 1100, 2460, (20, 10, 30, int(110 * sh)), None)  # the giant's shadow falls over them
    return dict(z=1.05, cx=540, cy=1350)


def boy_between(c, t, d):
    valley(c, t)
    for i in range(14):  # armies on the far hills
        c.circ(40 + i * 18, hill_y(40 + i * 18, 1150, 260, 0.0058, -0.6) - 10, 9, (180, 60, 50, 255), INK, 2)
    for i in range(14):
        c.circ(820 + i * 18, hill_y(820 + i * 18, 1150, 260, 0.0058, -0.6) - 10, 9, (60, 70, 120, 255), INK, 2)
    person(c, 700, 1560, k=1.9, f=-1, arm_f=20, beard=(126, 84, 52), helmet=(196, 150, 70), wrap=None, robe=(120, 90, 70), mouth=None, brow=1)
    x = 60 + seg(t, 0, d * 0.75) * 380
    person(c, x, 1720, k=0.95, f=1, phase=walk(t, 6) if t < d * 0.75 else None, arm_f=20, staff=True, **DAVID)
    sheep(c, x - 160, 1760, k=0.6, f=1, bounce=t * 5)
    return dict(z=1.0 + t * 0.01, cx=540, cy=1350)


def five_stones(c, t, d):
    sky(c, DAY)
    c.rect(-20, 1100, 1100, 2460, (140, 170, 100, 255), None)
    c.poly([(-20, 1500), (1100, 1380), (1100, 1600), (-20, 1720)], (110, 170, 200, 255))
    for i in range(5):
        c.line([(100 + i * 220 + (t * 50) % 100, 1520 - i * 22), (160 + i * 220 + (t * 50) % 100, 1515 - i * 22)], (220, 240, 250, 255), 5)
    sling = t > 5
    if not sling:
        person(c, 540, 1800, k=1.35, f=-1, arm_f=80 + 20 * math.sin(t * 3), look=-1.5, **DAVID)
        n = min(5, int(t / 0.9))
        for i in range(n):
            c.ell(700 + i * 34, 1560, 15, 12, (190, 186, 176, 255), INK, 3)
    else:
        a = (t - 5) * 900
        hf = person(c, 540, 1800, k=1.35, f=1, arm_f=170, arm_b=-30, look=1, brow=1, **DAVID)['hand_f']
        ex, ey = hf[0] + 90 * math.cos(math.radians(a)), hf[1] - 30 + 40 * math.sin(math.radians(a))
        c.line([hf, (ex, ey)], (110, 70, 40, 255), 5)
        c.circ(ex, ey, 12, (190, 186, 176, 255), INK, 3)
        for k in range(3):
            c.arc(hf[0], hf[1] - 30, 100 + k * 10, 45, 0, 360, (255, 255, 255, 80), 3)
    return dict(z=1.05, cx=540, cy=1400)


def cross_hill(c, t, d):
    sky(c, DUSK)
    for i in range(4):
        cloud(c, (i * 330 + t * 25) % 1400 - 150, 380 + i * 60, 1.3, (70, 50, 80), 220)
    if 4.0 < t < 4.25:
        c.rect(-20, 0, 1100, 2460, (255, 255, 255, 90), None)
    hill(c, 1400, 160, (50, 36, 50), freq=0.003, phase=1.5)
    cross(c, 540, hill_y(540, 1400, 160, 0.003, 1.5) + 20, 1.1, (60, 40, 34))
    return dict(z=1.0 + t * 0.02, cx=540, cy=1150)


def empty_tomb(c, t, d):
    sky(c, [(0, (250, 180, 140)), (0.5, (255, 220, 180)), (1, (255, 240, 210))])
    sun(c, 860, 900, 90)
    hill(c, 1300, 50, (120, 160, 90), freq=0.004)
    tomb(c, 460, 1600, opening_light=seg(t, 0.5, 3), t=t)
    c.rect(-20, 1600, 1100, 2460, (110, 160, 80, 255), None)
    for i in range(7):
        x = 80 + i * 150
        c.line([(x, 1680), (x, 1620)], (60, 110, 50, 255), 5)
        c.circ(x, 1610, 14, [(250, 240, 120, 255), (255, 255, 255, 255), (240, 160, 190, 255)][i % 3])
    for i in range(2):
        bx, by = (200 + t * 70 + i * 160) % 1200, 600 + i * 80 + 20 * math.sin(t * 5 + i)
        wing = 12 * math.sin(t * 14 + i)
        c.line([(bx - 26, by - wing), (bx, by + 6), (bx + 26, by - wing)], INK, 5)
    return dict(z=1.0 + t * 0.012, cx=500, cy=1250)


def giant_falls(c, t, d):
    valley(c, t)
    fall = seg(t, 1.6, 3.2)
    g = c.layer()
    person(g, 520, 1800, k=2.6, f=-1, arm_f=20, beard=(126, 84, 52), helmet=(196, 150, 70), wrap=None, robe=(120, 90, 70),
           eyes='closed' if fall > 0 else 'open', mouth='o' if fall > 0 else None, brow=1)
    c.put(g, angle=-85 * fall, pivot=(560, 1800))
    if t < 1.6:  # the stone in flight
        u = t / 1.6
        c.circ(-20 + u * 480, 1500 - u * 260 - math.sin(u * math.pi) * 120, 16, (190, 186, 176, 255), INK, 3)
    elif t < 2.2:
        K.sparkle(c, 470, 1180, 70, (255, 255, 200))
    if 3.0 < t < 4.5:
        dust(c, 760, 1780, (t - 3.0) / 1.5, 2.0, seed=2)
    run = seg(t, 4.0, d)
    for i in range(6):
        x = -300 + run * 900 + i * 110
        y = 1800 - (i % 2) * 40
        person(c, x, y, k=0.9, f=1, phase=t * 12 + i, arm_f=160, mouth='o', **SOLDIER)
    return dict(z=1.0, cx=540, cy=1300, shake=10 * (3.0 < t < 3.6), t=t)


SHOTS = {f.__name__: f for f in [moriah_walk, isaac_asks, provide_lamb, egypt_night, passover_lamb, destroyer_passes,
                                 marking_door, safe_home, john_jordan, behold_lamb, far_country, pig_field, longing,
                                 arise, road_home, father_runs, robe_ring, feast, giant_valley, soldiers_fear,
                                 boy_between, five_stones, cross_hill, empty_tomb, giant_falls]}


FRAME_Z, FRAME_DY = 1.4, 280


def frame(name, t, d):
    c = Canvas()
    cam = SHOTS[name](c, t, d)
    cam.pop('t', None)
    # Global framing: shots are laid out for a wide view; push in so figures fill the 9:16 frame and the
    # ground sits at the caption line, clear of the platform UI.
    cam['z'] = cam.get('z', 1.0) * FRAME_Z
    cam['cy'] = cam.get('cy', 960) + FRAME_DY
    return camera(c.img, t=t, **cam)


def render(name, d, out, fps=15):
    n = max(1, int(round(d * fps)))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', str(out)],
                         stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(frame(name, i / fps, d).tobytes())
    p.stdin.close()
    p.wait()


if __name__ == '__main__':
    if sys.argv[1] == 'sheet':
        names = sys.argv[3:] or list(SHOTS)
        thumbs = []
        for nm in names:
            im = frame(nm, 3.5, 7.0).resize((270, 480))
            thumbs.append(im)
        cols = 7
        sheet = Image.new('RGB', (270 * cols, 480 * ((len(thumbs) + cols - 1) // cols)), 'white')
        for i, im in enumerate(thumbs):
            sheet.paste(im, ((i % cols) * 270, (i // cols) * 480))
        sheet.save(sys.argv[2])
    elif sys.argv[1] == 'render':
        render(sys.argv[2], float(sys.argv[3]), sys.argv[4])
