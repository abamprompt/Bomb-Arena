"""BOMB ARENA 3D UI: frame layers (1376x768, transparent, same layout as the game code expects)
plus wide 3D backdrops (2400x768) that fill any screen."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit3d import *
import ui_generate as G   # icons

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out') + '/'
os.makedirs(OUT, exist_ok=True)
W, H = 1376, 768
BW = 2400
OX = (BW - W) // 2   # reference x=0 on a backdrop
SLOT_COLS = [(60, 170, 255), PURPLE, FIRE, GREEN]
LOGO = G.LOGO


def paste_logo(cv, cx, cy, size):
    G.paste_logo(cv, cx, cy, size)


# ------------------------------------------------------------------ backdrops (wide, RGB)
def back_menu():
    cv = Canvas(BW, H)
    arena3d(cv, ox=OX, horizon=330, seed=11)
    spotlights(cv, [(OX + 250, -20, OX + 560, 520, 40, 260), (OX + 1126, -20, OX + 816, 520, 40, 260)], strength=.3)
    return cv.finish('RGB')


def back_ui():
    cv = Canvas(BW, H)
    arena3d(cv, ox=OX, horizon=300, seed=21)
    return cv.finish('RGB')


def back_victory():
    cv = Canvas(BW, H)
    arena3d(cv, ox=OX, horizon=330, vx=862, seed=51, gold=True)
    spotlights(cv, [(OX + 862, -40, OX + 862, 540, 90, 380), (OX + 300, -40, OX + 760, 560, 40, 220), (OX + 1420, -40, OX + 960, 560, 40, 220)], (255, 210, 120), .5)
    rnd = random.Random(7)
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    for _ in range(320):
        x, y = rnd.uniform(0, BW), rnd.uniform(0, H * .9)
        c = rnd.choice([GOLD, FIRE, CYAN, PURPLE, (255, 255, 255), GREEN])
        a = rnd.uniform(0, math.pi); L = rnd.uniform(5, 12); w = L * .45
        pts = [(x + L * math.cos(a) - w * math.sin(a), y + L * math.sin(a) + w * math.cos(a)), (x + L * math.cos(a) + w * math.sin(a), y + L * math.sin(a) - w * math.cos(a)),
               (x - L * math.cos(a) + w * math.sin(a), y - L * math.sin(a) - w * math.cos(a)), (x - L * math.cos(a) - w * math.sin(a), y - L * math.sin(a) + w * math.cos(a))]
        d.polygon(cv.P(pts), fill=c + (rnd.randint(170, 255),))
    cv.put(lay)
    return cv.finish('RGB')


def back_arena():
    cv = Canvas(BW, H)
    arena3d(cv, ox=OX, horizon=250, seed=61)
    # darken so the board stays the focus
    lay = cv.layer(); ImageDraw.Draw(lay).rectangle([0, 0, lay.width, lay.height], fill=(2, 6, 16, 90)); cv.put(lay)
    return cv.finish('RGB')


# ------------------------------------------------------------------ frame layers (RGBA)
def header_wings(cv, cy, half_w, color=CYAN):
    for side in (-1, 1):
        x_in, x_out = 688 + side * 80, 688 + side * half_w
        pts = [(x_in, cy - 22), (x_out - side * 30, cy - 22), (x_out, cy), (x_out - side * 30, cy + 22), (x_in, cy + 22)]
        if side < 0: pts = pts[::-1]
        xs = [p[0] for p in pts]
        slab(cv, (min(xs), cy - 22, max(xs), cy + 22), c=20, depth=10, rim=5, accent=color, corners=(1, 1, 1, 1) if True else None,
             rivets=False, ticks=False, shadow=True)
        for k in range(3):
            sx = x_out - side * (70 + k * 24)
            glow_line(cv, [(sx, cy - 8), (sx - side * 12, cy - 8)], FIRE, width=2.4, blur=5, strength=.9, closed=False)


def menu():
    cv = Canvas(W, H)
    header_wings(cv, 140, 470)
    for x, y, col in ((207, 500, (60, 150, 255)), (545, 472, PURPLE), (830, 472, FIRE), (1098, 502, GREEN)):
        light_beam(cv, x, y - 300, x, y, 110, 230, col, strength=.55, blur=20)
        platform3d(cv, x, y, 128, 34, 30, col)
    # profile widget
    slab(cv, (110, 40, 320, 102), c=14, depth=8, rim=5, accent=CYAN, rivets=False, ticks=False)
    torus(cv, 88, 70, 36, CYAN, width=7)
    # PLAY + small buttons (labels drawn by the game)
    keycap(cv, (485, 545, 885, 648), FIRE, c=34, depth=12, rim=7, glow=1.4)
    keycap(cv, (465, 684, 672, 734), BLUE, c=14, depth=7, rim=5)
    keycap(cv, (700, 684, 907, 734), BLUE, c=14, depth=7, rim=5)
    return cv.finish()


def lobby():
    cv = Canvas(W, H)
    header_wings(cv, 92, 600)
    radial(cv, 688, 92, 150, FIRE, .45)
    paste_logo(cv, 688, 96, 182)
    for i, fr in enumerate([[130, 225, 670, 385], [705, 225, 1245, 385], [130, 420, 670, 580], [705, 420, 1245, 580]]):
        col = SLOT_COLS[i]
        slab(cv, fr, c=26, depth=10, rim=7, accent=col, fill_top=tuple(int(v * .2 + 10) for v in col), fill_bottom=(6, 12, 28))
        cx, cy = (255 if i % 2 == 0 else 830), (305 if i < 2 else 500)
        torus(cv, cx, cy, 58, col, width=8)
        rx, ry = fr[0] + 455, fr[3] - 14
        radial(cv, rx, ry, 70, col, .5, squash=.3)
        glow_line(cv, [(rx + 52 * math.cos(a), ry + 12 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 50)], col, width=1.8, blur=6, strength=1)
        px, py = fr[0] + 275, fr[3] - 12
        slab(cv, (px - 80, py - 16, px + 80, py + 14), c=10, depth=5, rim=4, accent=col, shadow=False, rivets=False, ticks=False)
    slab(cv, (60, 612, 450, 736), c=20, depth=10, rim=6, accent=CYAN)
    glow_line(cv, [(90, 672), (420, 672)], CYAN, width=1, blur=4, strength=.5, closed=False)
    keycap(cv, (512, 622, 828, 722), FIRE, c=26, depth=11, rim=7, glow=1.4, label='START GAME', label_size=34,
           label_color=(255, 248, 228), label_dark=(110, 40, 0))
    fx0, fy0, fx1, fy1 = keycap(cv, (868, 622, 1192, 722), PURPLE, c=26, depth=11, rim=7, glow=1.2)
    G.icon_plus_person(cv, 922, (fy0 + fy1) / 2 - 4, 22)
    text3d(cv, 1068, (fy0 + fy1) / 2 + 1, 'INVITE PLAYER', 27, (255, 255, 255), (60, 10, 110))
    torus(cv, 1284, 676, 44, CYAN, width=9, inner_fill=(14, 30, 62))
    G.icon_gear(cv, 1284, 676, 29, CYAN)
    return cv.finish()


def board():
    cv = Canvas(W, H)
    slab(cv, (178, 104, 1198, 718), c=34, depth=14, rim=10, accent=(80, 160, 255))
    slab(cv, (418, 150, 958, 220), c=18, depth=8, rim=6, accent=GOLD, fill_top=(70, 40, 8), fill_bottom=(20, 10, 2), rivets=False, ticks=False, shadow=False)
    radial(cv, 688, 92, 150, FIRE, .5)
    paste_logo(cv, 688, 84, 132)
    badge = [((255, 220, 100), (150, 96, 10)), ((240, 244, 250), (120, 130, 150)), ((240, 170, 110), (120, 60, 20)),
             ((130, 205, 255), (20, 70, 150)), ((205, 160, 255), (80, 30, 150))]
    edge = [GOLD, (210, 220, 235), (230, 140, 80), (80, 170, 255), PURPLE]
    for k, y in enumerate([297, 377, 457, 537, 617]):
        hi, lo = badge[k]
        bp = [(208, y - 25), (392, y - 25), (378, y), (392, y + 25), (208, y + 25), (222, y)]
        soft_shadow(cv, shift(bp, 0, 6), 6, (0, 2), 170)
        for dd in range(6, 0, -1):
            lay = cv.layer(); ImageDraw.Draw(lay).polygon(cv.P(shift(bp, 0, dd)), fill=darker(lo, .6) + (255,)); cv.put(lay)
        fill_poly_grad(cv, bp, hi, lo)
        bevel_edges(cv, bp, 1.8)
        torus(cv, 462, y, 28, edge[k], width=5)
        slab(cv, (515, y - 26, 985, y + 22), c=12, depth=5, rim=4, accent=edge[k], shadow=False, rivets=False, ticks=False,
             fill_top=tuple(int(v * .24 + 8) for v in edge[k]), fill_bottom=(6, 12, 26))
        slab(cv, (1000, y - 24, 1162, y + 20), c=12, depth=5, rim=4, accent=edge[k], shadow=False, rivets=False, ticks=False)
    keycap(cv, (565, 652, 810, 704), BLUE, c=14, depth=7, rim=5)
    return cv.finish()


def settings():
    cv = Canvas(W, H)
    slab(cv, (140, 84, 1236, 716), c=34, depth=14, rim=10, accent=(80, 160, 255), flat_fill=PANEL)
    torus(cv, 688, 86, 38, CYAN, width=8, inner_fill=(14, 30, 62))
    G.icon_gear(cv, 688, 86, 25, CYAN)
    glow_line(cv, [(688, 170), (688, 590)], (60, 120, 210), width=1, blur=4, strength=.4, closed=False)
    G.section_head(cv, 196, 190, 'SOUND', 440, G.icon_speaker)
    G.section_head(cv, 852, 190, 'GAME DISPLAY', 340, G.icon_monitor)
    G.section_head(cv, 196, 420, 'CONTROLS', 440, lambda c, x, y, col: G.icon_pad(c, x, y, col, .8))
    G.section_head(cv, 852, 420, 'ACCESSIBILITY', 340, G.icon_access)
    for y in (245, 300):
        G.icon_speaker(cv, 205, y, (110, 170, 230))
    kb = chamfer(220, 462, 420, 560, 10)
    for dd in range(7, 0, -1):
        lay = cv.layer(); ImageDraw.Draw(lay).polygon(cv.P(shift(kb, 0, dd)), fill=(10, 20, 40, 255)); cv.put(lay)
    fill_poly_grad(cv, kb, (26, 46, 86), (10, 20, 44))
    bevel_edges(cv, kb, 1.6)
    glow_line(cv, kb, CYAN, width=1.2, blur=4, strength=.7)
    for r in range(4):
        for c in range(10):
            x = 232 + c * 18.2; y = 472 + r * 20
            key = chamfer(x, y, x + 14, y + 13, 2)
            lay = cv.layer(); ImageDraw.Draw(lay).polygon(cv.P(shift(key, 0, 2.5)), fill=(8, 14, 30, 255)); cv.put(lay)
            fill_poly_grad(cv, key, (90, 120, 170), (34, 50, 86))
    G.icon_pad(cv, 545, 512, CYAN, 2.1)
    keycap(cv, (412, 632, 662, 690), BLUE, c=14, depth=7, rim=5, label='BACK', label_size=24)
    keycap(cv, (712, 632, 962, 690), GREEN, c=14, depth=7, rim=5, label='APPLY', label_size=24, label_dark=(8, 60, 30))
    return cv.finish()


def victory():
    cv = Canvas(W, H)
    radial(cv, 862, 520, 380, GOLD, .35, squash=.5)
    platform3d(cv, 862, 556, 240, 60, 46, GOLD, top=(180, 150, 80))
    platform3d(cv, 862, 520, 172, 44, 34, (255, 230, 140), top=(230, 200, 120))
    slab(cv, (95, 78, 640, 606), c=30, depth=14, rim=9, accent=GOLD)
    slab(cv, (120, 98, 610, 176), c=18, depth=8, rim=6, accent=GOLD, fill_top=(80, 46, 10), fill_bottom=(22, 12, 2), rivets=False, ticks=False, shadow=False)
    for k, (x0, y0, x1, y1) in enumerate([[150, 232, 585, 290], [150, 312, 585, 365], [150, 390, 585, 443], [150, 468, 585, 521]]):
        e = [GOLD, (210, 220, 235), (230, 140, 80), (80, 170, 255)][k]
        slab(cv, (x0 - 8, y0 - 4, x1 + 8, y1), c=12, depth=5, rim=4, accent=e, shadow=False, rivets=False, ticks=False,
             fill_top=tuple(int(v * .22 + 8) for v in e), fill_bottom=(6, 12, 26))
    keycap(cv, (200, 645, 545, 710), GOLD, c=22, depth=9, rim=6, glow=1.3)
    keycap(cv, (612, 655, 858, 702), BLUE, c=14, depth=7, rim=5)
    keycap(cv, (1155, 655, 1305, 702), BLUE, c=14, depth=7, rim=5)
    return cv.finish()


def pause_panel():
    cv = Canvas(W, H)
    slab(cv, (378, 52, 998, 700), c=36, depth=14, rim=10, accent=CYAN)
    hazard_stripes(cv, (560, 676, 816, 688), alpha=220)
    torus(cv, 688, 60, 32, CYAN, width=7, inner_fill=(14, 30, 62))
    G.icon_pause(cv, 688, 60, 19)
    slab(cv, (470, 150, 906, 220), c=18, depth=7, rim=6, accent=CYAN, fill_top=(16, 44, 90), fill_bottom=(6, 14, 34), rivets=False, ticks=False, shadow=False)
    for cy, col in ((318, BLUE), (448, BLUE), (578, (230, 70, 60))):
        keycap(cv, (492, cy - 44, 884, cy + 40), col, c=20, depth=9, rim=6)
    return cv.finish()


def math_panel():
    cv = Canvas(W, H)
    slab(cv, (166, 76, 1210, 690), c=40, depth=14, rim=11, accent=CYAN)
    fill_poly_grad(cv, chamfer(814, 139, 1026, 167, 6), STEEL_HI, STEEL_LO)
    bevel_edges(cv, chamfer(814, 139, 1026, 167, 6), 1.4)
    fill_poly_grad(cv, chamfer(818, 143, 1022, 163, 5), (4, 10, 22), (4, 10, 22))
    G.icon_bomb(cv, 1090, 152, 26)
    slab(cv, (330, 296, 1046, 490), c=24, depth=8, rim=8, accent=(80, 200, 255), fill_top=(6, 18, 42), fill_bottom=(3, 8, 20), rivets=False, shadow=False)
    hazard_stripes(cv, (200, 250, 300, 262), alpha=200)
    hazard_stripes(cv, (1076, 250, 1176, 262), alpha=200)
    for rect, col in (([262, 535, 518, 620], (40, 140, 255)), ([557, 535, 815, 620], (40, 200, 110)), ([857, 535, 1115, 620], FIRE)):
        keycap(cv, tuple(rect), col, c=20, depth=10, rim=6, glow=1.2)
    return cv.finish()


def hud_player():
    cv = Canvas(430, 185, ss=3)
    slab(cv, (128, 26, 424, 172), c=18, depth=6, rim=5, accent=CYAN, shadow=False, ticks=False)
    hazard_stripes(cv, (330, 32, 408, 40), alpha=180)
    torus(cv, 95, 90, 76, CYAN, width=9, inner_fill=(10, 22, 48))
    return cv.finish()


def hud_timer():
    cv = Canvas(222, 90, ss=3)
    slab(cv, (6, 6, 216, 78), c=16, depth=6, rim=5, accent=FIRE, shadow=False, ticks=False, rivets=False)
    return cv.finish()


def hud_info():
    cv = Canvas(360, 145, ss=3)
    slab(cv, (6, 12, 354, 132), c=18, depth=6, rim=5, accent=GOLD, shadow=False, ticks=False)
    star = [(330 + (16 if k % 2 == 0 else 7) * math.cos(-math.pi / 2 + k * math.pi / 5), 26 + (16 if k % 2 == 0 else 7) * math.sin(-math.pi / 2 + k * math.pi / 5)) for k in range(10)]
    for dd in range(4, 0, -1):
        lay = cv.layer(); ImageDraw.Draw(lay).polygon(cv.P(shift(star, 0, dd)), fill=(120, 50, 0, 255)); cv.put(lay)
    fill_poly_grad(cv, star, (255, 240, 170), FIRE)
    bevel_edges(cv, star, 1)
    glow_line(cv, star, GOLD, width=1, blur=5, strength=.9)
    return cv.finish()


def hud_slots():
    cv = Canvas(350, 157, ss=3)
    slab(cv, (6, 12, 344, 144), c=18, depth=6, rim=5, accent=GREEN, shadow=False, ticks=False)
    for cx in (90, 187, 284):
        slab(cv, (cx - 42, 50, cx + 42, 130), c=10, depth=4, rim=4, accent=(80, 200, 255), shadow=False, ticks=False, rivets=False)
    return cv.finish()


def touch_sheet():
    cv = Canvas(768, 192, ss=3)
    cx, cy = 96, 92
    torus(cv, cx, cy, 74, CYAN, width=10, inner_fill=(10, 24, 52))
    for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
        tip = (cx + 62 * math.cos(a), cy + 62 * math.sin(a))
        b1 = (cx + 46 * math.cos(a) + 12 * math.cos(a + math.pi / 2), cy + 46 * math.sin(a) + 12 * math.sin(a + math.pi / 2))
        b2 = (cx + 46 * math.cos(a) - 12 * math.cos(a + math.pi / 2), cy + 46 * math.sin(a) - 12 * math.sin(a + math.pi / 2))
        lay = cv.layer(); ImageDraw.Draw(lay).polygon(cv.P(shift([tip, b1, b2], 0, 3)), fill=(0, 60, 90, 255)); cv.put(lay)
        fill_poly_grad(cv, [tip, b1, b2], (210, 248, 255), CYAN)
        glow_line(cv, [tip, b1, b2], CYAN, width=1, blur=5, strength=.8)
    torus(cv, cx, cy, 22, (120, 220, 255), width=8, inner_fill=(40, 90, 150))
    cx = 288
    torus(cv, cx, cy, 74, FIRE, width=10, inner_fill=(90, 34, 6))
    radial(cv, cx, cy, 72, FIRE, .7)
    G.icon_bomb(cv, cx - 6, cy + 10, 36)
    cx = 480
    torus(cv, cx, cy, 74, PURPLE, width=10, inner_fill=(40, 16, 80))
    G.icon_bolt(cv, cx, cy, 42)
    cx = 672
    torus(cv, cx, cy, 74, CYAN, width=10, inner_fill=(10, 24, 52))
    G.icon_pause(cv, cx, cy, 44)
    return cv.finish()


JOBS = {
    'main_menu_bg': menu, 'lobby_bg': lobby, 'leaderboard_bg': board, 'settings_bg': settings, 'victory_bg': victory,
    'pause_panel': pause_panel, 'math_panel': math_panel,
    'hud_player': hud_player, 'hud_timer': hud_timer, 'hud_info': hud_info, 'hud_slots': hud_slots, 'touch_sheet': touch_sheet,
    'main_menu_bg_back': back_menu, 'ui_back': back_ui, 'victory_bg_back': back_victory, 'arena_bg': back_arena,
}

if __name__ == '__main__':
    for n in (sys.argv[1:] or list(JOBS)):
        im = JOBS[n]()
        im.save(OUT + n + '.png')
        print(n, im.size, im.mode, flush=True)
