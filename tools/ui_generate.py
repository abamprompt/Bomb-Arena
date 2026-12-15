import sys, os; sys.path.insert(0, __import__('os').path.dirname(__file__))
from ui_kit import *
import gen_menu

OUT = '/home/claude/uikit/out/'
W, H = 1376, 768
LOGO = Image.open('/home/claude/bomb-arena/assets/brand/logo.webp').convert('RGBA')
SLOT_COLS = [(60, 170, 255), PURPLE, FIRE, GREEN]


def paste_logo(cv, cx, cy, size):
    im = LOGO.resize((int(cv.S(size)), int(cv.S(size))), Image.LANCZOS)
    cv.img.alpha_composite(im, (int(cv.S(cx - size / 2)), int(cv.S(cy - size / 2))))


# ---------------------------------------------------------------- icons
def icon_gear(cv, cx, cy, r, color):
    pts = []
    for k in range(48):
        a = k / 48 * 2 * math.pi
        rr = r if (k // 3) % 2 == 0 else r * .78
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    fill_poly_grad(cv, pts, STEEL_HI, STEEL_LO)
    glow_line(cv, pts, color, width=1.2, blur=5, strength=.8)
    hole = [(cx + r * .38 * math.cos(a), cy + r * .38 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)]
    fill_poly_grad(cv, hole, (8, 16, 36), (8, 16, 36))
    glow_line(cv, hole, color, width=1.4, blur=5, strength=1)


def icon_bomb(cv, cx, cy, r, spark=True):
    S = cv.S
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    d.ellipse([S(cx - r), S(cy - r), S(cx + r), S(cy + r)], fill=(28, 32, 44, 255))
    cv.put(lay)
    radial(cv, cx - r * .35, cy - r * .35, r * .7, (170, 190, 220), .55)
    cap = chamfer(cx + r * .35, cy - r * 1.08, cx + r * .85, cy - r * .62, 3)
    fill_poly_grad(cv, cap, STEEL_HI, STEEL_LO)
    fuse = [(cx + r * .62, cy - r * .95), (cx + r * .8, cy - r * 1.3), (cx + r * 1.05, cy - r * 1.42)]
    lay = cv.layer(); ImageDraw.Draw(lay).line(cv.P(fuse), fill=(200, 160, 110, 255), width=int(S(r * .14)), joint='curve'); cv.put(lay)
    if spark:
        radial(cv, cx + r * 1.08, cy - r * 1.45, r * .7, (255, 200, 60), 1.4)
        radial(cv, cx + r * 1.08, cy - r * 1.45, r * .3, (255, 255, 220), 1.6)
    # angry eyes (from the logo's bomb)
    for sgn in (-1, 1):
        ex = cx + sgn * r * .34
        eye = [(ex - r * .2, cy - r * .02), (ex + r * .2, cy - r * .02), (ex + sgn * r * .2, cy - r * .2)]
        lay = cv.layer(); ImageDraw.Draw(lay).polygon(cv.P(eye), fill=(255, 170, 40, 255)); cv.put(lay)
        radial(cv, ex, cy - r * .06, r * .35, (255, 140, 20), .8)


def icon_bolt(cv, cx, cy, r, color=(255, 230, 60)):
    pts = [(cx + r * .15, cy - r), (cx - r * .55, cy + r * .1), (cx - r * .02, cy + r * .1), (cx - r * .2, cy + r),
           (cx + r * .55, cy - r * .15), (cx + r * .05, cy - r * .15)]
    fill_poly_grad(cv, pts, (255, 250, 200), color)
    glow_line(cv, pts, color, width=1.5, blur=8, strength=1)


def icon_pause(cv, cx, cy, r, color=CYAN):
    for sx in (-1, 1):
        bar = chamfer(cx + sx * r * .38 - r * .17, cy - r * .55, cx + sx * r * .38 + r * .17, cy + r * .55, r * .08)
        fill_poly_grad(cv, bar, (220, 250, 255), color)
        glow_line(cv, bar, color, width=1, blur=6, strength=.8)


def icon_plus_person(cv, cx, cy, r, color=(255, 255, 255)):
    S = cv.S
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    d.ellipse([S(cx - r * .35), S(cy - r * .85), S(cx + r * .35), S(cy - r * .15)], fill=color + (255,))
    d.chord([S(cx - r * .7), S(cy - r * .05), S(cx + r * .7), S(cy + r * 1.2)], 180, 360, fill=color + (255,))
    px, py = cx + r * .85, cy + r * .1
    d.rectangle([S(px - r * .32), S(py - r * .09), S(px + r * .32), S(py + r * .09)], fill=color + (255,))
    d.rectangle([S(px - r * .09), S(py - r * .32), S(px + r * .09), S(py + r * .32)], fill=color + (255,))
    cv.put(lay)


def icon_line(cv, pts_list, color, width=2):
    for pts in pts_list:
        glow_line(cv, pts, color, width=width, blur=4, strength=.9, closed=False)


def icon_speaker(cv, x, y, color=CYAN):
    icon_line(cv, [[(x - 12, y - 5), (x - 5, y - 5), (x + 4, y - 13), (x + 4, y + 13), (x - 5, y + 5), (x - 12, y + 5), (x - 12, y - 5)]], color)
    for k, rr in enumerate((9, 15)):
        arc = [(x + 6 + rr * math.cos(a), y + rr * math.sin(a)) for a in np.linspace(-.9, .9, 12)]
        icon_line(cv, [arc], color, 1.6)


def icon_monitor(cv, x, y, color=CYAN):
    icon_line(cv, [chamfer(x - 16, y - 12, x + 16, y + 9, 2) + [(x - 14, y - 12)], [(x - 7, y + 15), (x + 7, y + 15)], [(x, y + 9), (x, y + 15)]], color)


def icon_pad(cv, x, y, color=CYAN, s=1):
    body = [(x - 20 * s, y - 6 * s), (x + 20 * s, y - 6 * s), (x + 26 * s, y + 10 * s), (x + 18 * s, y + 14 * s), (x + 10 * s, y + 6 * s),
            (x - 10 * s, y + 6 * s), (x - 18 * s, y + 14 * s), (x - 26 * s, y + 10 * s), (x - 20 * s, y - 6 * s)]
    icon_line(cv, [body, [(x - 15 * s, y + 1 * s), (x - 7 * s, y + 1 * s)], [(x - 11 * s, y - 3 * s), (x - 11 * s, y + 5 * s)]], color, 1.8)
    for dx, dy in ((10, -1), (15, 3)):
        lay = cv.layer(); ImageDraw.Draw(lay).ellipse([cv.S(x + dx * s - 2.2 * s), cv.S(y + dy * s - 2.2 * s), cv.S(x + dx * s + 2.2 * s), cv.S(y + dy * s + 2.2 * s)], fill=FIRE + (255,)); cv.put(lay)


def icon_access(cv, x, y, color=CYAN):
    circ = [(x + 15 * math.cos(a), y + 15 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)]
    icon_line(cv, [circ, [(x - 8, y - 3), (x + 8, y - 3)], [(x, y - 3), (x, y + 4)], [(x - 5, y + 11), (x, y + 4), (x + 5, y + 11)]], color, 1.6)
    lay = cv.layer(); ImageDraw.Draw(lay).ellipse([cv.S(x - 2.5), cv.S(y - 10), cv.S(x + 2.5), cv.S(y - 5)], fill=color + (255,)); cv.put(lay)


def section_head(cv, x, y, label, width, icon=None, color=CYAN):
    if icon:
        icon(cv, x + 14, y, color)
    text(cv, x + 40, y + 1, label, 24, (235, 246, 255), anchor='lm', glow=color, glow_blur=5)
    glow_line(cv, [(x, y + 20), (x + width, y + 20)], color, width=1, blur=4, strength=.5, closed=False)
    hazard_stripes(cv, (x + width - 46, y - 6, x + width, y + 6), alpha=190)


# ---------------------------------------------------------------- screens
def lobby():
    cv = Canvas(W, H)
    base_bg(cv, seed=21, glow_center=(688, 380))
    wing_bar(cv, 688, 92, 600, 44, CYAN)
    radial(cv, 688, 92, 160, FIRE, .45)
    paste_logo(cv, 688, 96, 180)
    for i, fr in enumerate([[130, 225, 670, 390], [705, 225, 1245, 390], [130, 420, 670, 585], [705, 420, 1245, 585]]):
        col = SLOT_COLS[i]
        steel_panel(cv, fr, c=26, rim=7, accent=col, fill_top=tuple(int(v * .18 + 10) for v in col), fill_bottom=(7, 14, 30))
        cx, cy = (255, 305) if i % 2 == 0 else (830, 305)
        if i >= 2: cy = 500
        ring(cv, cx, cy, 60, col, width=7)
        # robot pad on the right of the slot
        rx, ry = fr[0] + 455, fr[3] - 12
        radial(cv, rx, ry, 70, col, .5, squash=.3)
        glow_line(cv, [(rx + 52 * math.cos(a), ry + 12 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 50)], col, width=1.6, blur=5, strength=.9)
        # ready pill seat
        px, py = fr[0] + 275, fr[3] - 15
        steel_panel(cv, (px - 80, py - 17, px + 80, py + 17), c=10, rim=4, accent=col, shadow=False, rivets=False, ticks=False)
    # bottom bar
    steel_panel(cv, (60, 612, 450, 740), c=20, rim=6, accent=CYAN)
    glow_line(cv, [(90, 672), (420, 672)], CYAN, width=1, blur=4, strength=.5, closed=False)
    for sx in (430, 80):
        tri = [(sx - 8, 700), (sx + 8, 700), (sx, 690)] if False else None
    button(cv, (512, 622, 828, 728), FIRE, c=26, rim=7, glow=1.4, label='START GAME', label_size=34,
           label_color=(255, 248, 225), label_stroke=((110, 40, 0), 2))
    ir = button(cv, (868, 622, 1192, 728), PURPLE, c=26, rim=7, glow=1.2)
    icon_plus_person(cv, 925, 668, 24)
    text(cv, 1068, 676, 'INVITE PLAYER', 27, (255, 255, 255), stroke=2, stroke_color=(60, 10, 110))
    # settings round button [1228,622,1340,734]
    ring(cv, 1284, 678, 46, CYAN, width=8, inner_fill=(14, 30, 62))
    icon_gear(cv, 1284, 678, 30, CYAN)
    return cv.finish('RGB')


def board():
    cv = Canvas(W, H)
    base_bg(cv, seed=31, glow_center=(688, 330))
    spotlights(cv, [(688, -40, 688, 300, 60, 520)], (255, 190, 90), .22)
    steel_panel(cv, (178, 104, 1198, 722), c=34, rim=9, accent=(80, 160, 255))
    # title plate (text drawn by the game at y 186)
    steel_panel(cv, (418, 150, 958, 222), c=18, rim=6, accent=GOLD, fill_top=(60, 34, 6), fill_bottom=(20, 10, 2), rivets=False, ticks=False)
    radial(cv, 688, 92, 150, FIRE, .5)
    paste_logo(cv, 688, 84, 132)
    rows = [297, 377, 457, 537, 617]
    badge = [((255, 214, 90), (150, 96, 10)), ((236, 240, 248), (120, 130, 150)), ((236, 160, 100), (120, 60, 20)),
             ((120, 200, 255), (20, 70, 150)), ((200, 150, 255), (80, 30, 150))]
    edge = [GOLD, (210, 220, 235), (230, 140, 80), (80, 170, 255), PURPLE]
    for k, y in enumerate(rows):
        hi, lo = badge[k]
        bp = [(208, y - 26), (392, y - 26), (378, y), (392, y + 26), (208, y + 26), (222, y)]
        soft_shadow(cv, bp, 6, (0, 4), 150)
        fill_poly_grad(cv, bp, hi, lo)
        glow_line(cv, bp, edge[k], width=1.2, blur=5, strength=.6)
        ring(cv, 462, y, 30, edge[k], width=5)
        steel_panel(cv, (515, y - 27, 985, y + 27), c=12, rim=4, accent=edge[k], shadow=False, rivets=False, ticks=False,
                    fill_top=tuple(int(v * .22 + 8) for v in edge[k]), fill_bottom=(6, 12, 26))
        steel_panel(cv, (1000, y - 24, 1162, y + 24), c=12, rim=4, accent=edge[k], shadow=False, rivets=False, ticks=False)
    button(cv, (565, 652, 810, 708), BLUE, c=14, rim=5)
    return cv.finish('RGB')


def settings():
    cv = Canvas(W, H)
    base_bg(cv, seed=41, glow_center=(688, 360))
    steel_panel(cv, (140, 84, 1236, 720), c=34, rim=9, accent=(80, 160, 255), flat_fill=PANEL)
    ring(cv, 688, 86, 40, CYAN, width=7, inner_fill=(14, 30, 62))
    icon_gear(cv, 688, 86, 26, CYAN)
    # column divider
    glow_line(cv, [(688, 170), (688, 590)], (60, 120, 210), width=1, blur=4, strength=.4, closed=False)
    section_head(cv, 196, 190, 'SOUND', 440, icon_speaker)
    section_head(cv, 852, 190, 'GAME DISPLAY', 340, icon_monitor)
    section_head(cv, 196, 420, 'CONTROLS', 440, lambda c, x, y, col: icon_pad(c, x, y, col, .8))
    section_head(cv, 852, 420, 'ACCESSIBILITY', 340, icon_access)
    # small speaker glyphs beside the two sliders
    for y in (245, 300):
        icon_speaker(cv, 205, y, (110, 170, 230))
    # controls illustration (keyboard + gamepad)
    kb = chamfer(220, 462, 420, 560, 10)
    fill_poly_grad(cv, kb, (16, 34, 70), (8, 18, 40))
    glow_line(cv, kb, CYAN, width=1.2, blur=4, strength=.7)
    for r in range(4):
        for c in range(10):
            x = 232 + c * 18.2; y = 474 + r * 20
            key = chamfer(x, y, x + 14, y + 14, 2)
            fill_poly_grad(cv, key, (60, 90, 140), (22, 36, 66))
    icon_pad(cv, 545, 512, CYAN, 2.1)
    button(cv, (412, 632, 662, 694), BLUE, c=14, rim=5, label='BACK', label_size=24)
    button(cv, (712, 632, 962, 694), GREEN, c=14, rim=5, label='APPLY', label_size=24, label_stroke=((10, 60, 30), 1))
    return cv.finish('RGB')


def victory():
    cv = Canvas(W, H)
    base_bg(cv, seed=51, glow_center=(862, 360))
    spotlights(cv, [(862, -40, 862, 540, 90, 360), (420, -40, 760, 560, 40, 200), (1300, -40, 960, 560, 40, 200)], (255, 210, 120), .45)
    radial(cv, 862, 520, 380, GOLD, .45, squash=.5)
    # confetti
    rnd = random.Random(7)
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    for _ in range(170):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H * .85)
        c = rnd.choice([GOLD, FIRE, CYAN, PURPLE, (255, 255, 255), GREEN])
        a = rnd.uniform(0, math.pi); L = rnd.uniform(5, 11); w = L * .45
        pts = [(x + L * math.cos(a) - w * math.sin(a), y + L * math.sin(a) + w * math.cos(a)), (x + L * math.cos(a) + w * math.sin(a), y + L * math.sin(a) - w * math.cos(a)),
               (x - L * math.cos(a) + w * math.sin(a), y - L * math.sin(a) - w * math.cos(a)), (x - L * math.cos(a) - w * math.sin(a), y - L * math.sin(a) + w * math.cos(a))]
        d.polygon(cv.P(pts), fill=c + (rnd.randint(170, 255),))
    cv.put(lay)
    # podium (winner robot stands at 862,520)
    x, y = 862, 528
    for rx, ry, depth, top, colr in ((230, 58, 46, (110, 90, 40), GOLD), (170, 42, 34, (200, 170, 80), (255, 230, 140))):
        side = [(x - rx, y)] + [(x + rx * math.cos(a), y + depth + ry * math.sin(a)) for a in np.linspace(math.pi, 0, 50)] + [(x + rx, y)]
        fill_poly_grad(cv, side, (120, 96, 40), (40, 30, 10))
        band = [(x + rx * .98 * math.cos(a), y + depth * .5 + ry * math.sin(a)) for a in np.linspace(math.pi * .97, math.pi * .03, 50)]
        glow_line(cv, band, colr, width=2.4, blur=8, strength=1.1, closed=False)
        topp = [(x + rx * math.cos(a), y + ry * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 90)]
        fill_poly_grad(cv, topp, top, tuple(int(v * .4) for v in top))
        glow_line(cv, topp, colr, width=2, blur=8, strength=1)
        y -= 26
    # left results panel
    steel_panel(cv, (95, 78, 640, 610), c=30, rim=8, accent=GOLD)
    steel_panel(cv, (120, 98, 610, 178), c=18, rim=6, accent=GOLD, fill_top=(70, 40, 8), fill_bottom=(22, 12, 2), rivets=False, ticks=False)
    for k, (x0, y0, x1, y1) in enumerate([[150, 232, 585, 290], [150, 312, 585, 365], [150, 390, 585, 443], [150, 468, 585, 521]]):
        e = [GOLD, (210, 220, 235), (230, 140, 80), (80, 170, 255)][k]
        steel_panel(cv, (x0 - 8, y0 - 4, x1 + 8, y1 + 4), c=12, rim=4, accent=e, shadow=False, rivets=False, ticks=False,
                    fill_top=tuple(int(v * .2 + 8) for v in e), fill_bottom=(6, 12, 26))
    button(cv, (200, 645, 545, 715), GOLD, c=22, rim=6, glow=1.3)
    button(cv, (612, 655, 858, 705), BLUE, c=14, rim=5)
    button(cv, (1155, 655, 1305, 705), BLUE, c=14, rim=5)
    return cv.finish('RGB')


def pause_panel():
    cv = Canvas(W, H)
    steel_panel(cv, (378, 52, 998, 712), c=36, rim=9, accent=CYAN)
    hazard_stripes(cv, (560, 690, 816, 702), alpha=220)
    ring(cv, 688, 60, 34, CYAN, width=6, inner_fill=(14, 30, 62))
    icon_pause(cv, 688, 60, 20)
    steel_panel(cv, (470, 150, 906, 222), c=18, rim=6, accent=CYAN, fill_top=(16, 44, 90), fill_bottom=(6, 14, 34), rivets=False, ticks=False)
    for cy, col in ((318, BLUE), (448, BLUE), (578, (230, 70, 60))):
        button(cv, (492, cy - 46, 884, cy + 46), col, c=20, rim=6)
    return cv.finish('RGBA')


def math_panel():
    cv = Canvas(W, H)
    steel_panel(cv, (166, 76, 1210, 700), c=40, rim=10, accent=CYAN)
    # timer bar slot (bar drawn by the game at 822,146 196x14)
    fill_poly_grad(cv, chamfer(814, 139, 1026, 167, 6), STEEL_HI, STEEL_LO)
    fill_poly_grad(cv, chamfer(818, 143, 1022, 163, 5), (4, 10, 22), (4, 10, 22))
    icon_bomb(cv, 1090, 152, 26)
    # question window
    steel_panel(cv, (330, 296, 1046, 496), c=24, rim=7, accent=(80, 200, 255), fill_top=(8, 22, 48), fill_bottom=(4, 10, 24), rivets=False)
    hazard_stripes(cv, (200, 250, 300, 262), alpha=200)
    hazard_stripes(cv, (1076, 250, 1176, 262), alpha=200)
    for rect, col in (([262, 535, 518, 625], (40, 140, 255)), ([557, 535, 815, 625], (40, 200, 110)), ([857, 535, 1115, 625], FIRE)):
        button(cv, tuple(rect), col, c=20, rim=6, glow=1.2)
    return cv.finish('RGBA')


def countdown_ring():
    cv = Canvas(W, H, bg=(0, 0, 0, 255))
    cx, cy = 688, 384
    for r, col, wdt, blur, st in ((318, FIRE, 6, 20, 1.0), (300, GOLD, 2.4, 7, 1.1), (272, CYAN, 3.5, 12, 1.0), (254, (180, 240, 255), 1.6, 4, .9)):
        pts = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 160)]
        glow_line(cv, pts, col, width=wdt, blur=blur, strength=st)
    for k in range(24):
        a0 = k / 24 * 2 * math.pi
        seg = [(cx + 346 * math.cos(a), cy + 346 * math.sin(a)) for a in np.linspace(a0, a0 + .16, 8)]
        glow_line(cv, seg, CYAN if k % 3 else FIRE, width=3, blur=6, strength=.9, closed=False)
    embers(cv, 140, (cx - 380, cy - 370, cx + 380, cy + 370), seed=9)
    return cv.finish('RGB')


def hud_player():
    cv = Canvas(430, 185, ss=3)
    steel_panel(cv, (128, 26, 426, 178), c=18, rim=5, accent=CYAN, shadow=False, ticks=False)
    hazard_stripes(cv, (330, 32, 410, 40), alpha=180)
    ring(cv, 95, 92, 80, CYAN, width=8, inner_fill=(10, 22, 48))
    return cv.finish()


def hud_timer():
    cv = Canvas(222, 90, ss=3)
    steel_panel(cv, (6, 8, 216, 84), c=16, rim=5, accent=FIRE, shadow=False, ticks=False, rivets=False)
    return cv.finish()


def hud_info():
    cv = Canvas(360, 145, ss=3)
    steel_panel(cv, (6, 14, 354, 138), c=18, rim=5, accent=GOLD, shadow=False, ticks=False)
    star = [(330 + (16 if k % 2 == 0 else 7) * math.cos(-math.pi / 2 + k * math.pi / 5), 28 + (16 if k % 2 == 0 else 7) * math.sin(-math.pi / 2 + k * math.pi / 5)) for k in range(10)]
    fill_poly_grad(cv, star, (255, 240, 170), FIRE)
    glow_line(cv, star, GOLD, width=1, blur=5, strength=.9)
    return cv.finish()


def hud_slots():
    cv = Canvas(350, 157, ss=3)
    steel_panel(cv, (6, 14, 344, 150), c=18, rim=5, accent=GREEN, shadow=False, ticks=False)
    for cx in (90, 187, 284):
        steel_panel(cv, (cx - 42, 50, cx + 42, 134), c=10, rim=4, accent=(80, 200, 255), shadow=False, ticks=False, rivets=False)
    return cv.finish()


def touch_sheet():
    cv = Canvas(768, 192, ss=3)
    # 0: joystick base
    cx, cy = 96, 96
    ring(cv, cx, cy, 80, CYAN, width=8, inner_fill=(10, 24, 52))
    for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
        tip = (cx + 66 * math.cos(a), cy + 66 * math.sin(a))
        b1 = (cx + 50 * math.cos(a) + 12 * math.cos(a + math.pi / 2), cy + 50 * math.sin(a) + 12 * math.sin(a + math.pi / 2))
        b2 = (cx + 50 * math.cos(a) - 12 * math.cos(a + math.pi / 2), cy + 50 * math.sin(a) - 12 * math.sin(a + math.pi / 2))
        fill_poly_grad(cv, [tip, b1, b2], (200, 245, 255), CYAN)
        glow_line(cv, [tip, b1, b2], CYAN, width=1, blur=5, strength=.8)
    ring(cv, cx, cy, 26, (120, 220, 255), width=6, inner_fill=(30, 70, 120))
    # 1: bomb button
    cx = 288
    ring(cv, cx, cy, 82, FIRE, width=8, inner_fill=(70, 26, 4))
    radial(cv, cx, cy, 80, FIRE, .7)
    icon_bomb(cv, cx - 6, cy + 10, 38)
    # 2: power (bolt)
    cx = 480
    ring(cv, cx, cy, 82, PURPLE, width=8, inner_fill=(36, 14, 70))
    icon_bolt(cv, cx, cy, 44)
    # 3: pause
    cx = 672
    ring(cv, cx, cy, 82, CYAN, width=8, inner_fill=(10, 24, 52))
    icon_pause(cv, cx, cy, 46)
    return cv.finish()


JOBS = {
    'main_menu_bg': lambda: gen_menu.build(), 'lobby_bg': lobby, 'leaderboard_bg': board, 'settings_bg': settings,
    'victory_bg': victory, 'pause_panel': pause_panel, 'math_panel': math_panel, 'countdown_ring': countdown_ring,
    'hud_player': hud_player, 'hud_timer': hud_timer, 'hud_info': hud_info, 'hud_slots': hud_slots, 'touch_sheet': touch_sheet,
}

if __name__ == '__main__':
    names = sys.argv[1:] or list(JOBS)
    for n in names:
        im = JOBS[n]()
        im.save(OUT + n + '.png')
        print(n, im.size, im.mode, flush=True)


def arena_bg():
    cv = Canvas(W, H)
    base_bg(cv, seed=61, floor=470, glow_center=(688, 300))
    crowd(cv, 250, 110, seed=8)
    spotlights(cv, [(100, -30, 420, 620, 40, 220), (1276, -30, 956, 620, 40, 220)], (140, 190, 255), .25)
    # side machinery towers (left and right of the board)
    for side in (-1, 1):
        x = 688 + side * 560
        tower = chamfer(x - 110, 180, x + 110, 760, 30)
        fill_poly_grad(cv, tower, (36, 46, 66), (10, 14, 24))
        glow_line(cv, tower, (60, 120, 210), width=1.4, blur=6, strength=.5)
        for k in range(6):
            y = 240 + k * 85
            fill_poly_grad(cv, chamfer(x - 80, y, x + 80, y + 50, 10), (20, 30, 50), (8, 12, 22))
            glow_line(cv, [(x - 60, y + 25), (x + 60, y + 25)], FIRE if k % 2 else CYAN, width=2, blur=7, strength=.8, closed=False)
        hazard_stripes(cv, (x - 110, 170, x + 110, 182), alpha=210)
        radial(cv, x, 720, 200, FIRE, .5, squash=.4)
    return cv.finish('RGB')


JOBS['arena_bg'] = arena_bg
