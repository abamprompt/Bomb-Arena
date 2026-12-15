import sys; sys.path.insert(0, __import__('os').path.dirname(__file__))
from ui_kit import *

W, H = 1376, 768
PADS = {'blue': (207, 498, (60, 150, 255)), 'purple': (545, 470, PURPLE), 'orange': (830, 470, FIRE), 'green': (1098, 500, GREEN)}


def pad(cv, x, y, col):
    """Hover platform; the robot stands at (x, y)."""
    rx, ry, depth = 128, 34, 30
    S = cv.S
    # light column
    light_beam(cv, x, y - 300, x, y, 120, 230, col, strength=.7, blur=20)
    radial(cv, x, y - 60, 170, col, .35, squash=1.2)
    radial(cv, x, y + 10, 190, col, .45, squash=.35)
    # body
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    d.ellipse([S(x - rx - 6), S(y - ry + depth + 6), S(x + rx + 6), S(y + ry + depth + 22)], fill=(0, 0, 0, 170))
    cv.put(lay.filter(ImageFilter.GaussianBlur(S(10))))
    side = [(x - rx, y)] + [(x + rx * math.cos(a), y + depth + ry * math.sin(a)) for a in np.linspace(math.pi, 0, 40)] + [(x + rx, y)]
    fill_poly_grad(cv, side, (70, 80, 98), (18, 22, 30))
    # glowing band on the side
    band = [(x + rx * .98 * math.cos(a), y + depth * .55 + ry * math.sin(a)) for a in np.linspace(math.pi * .97, math.pi * .03, 40)]
    glow_line(cv, band, col, width=2.4, blur=7, strength=1.1, closed=False)
    top = [(x + rx * math.cos(a), y + ry * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 80)]
    fill_poly_grad(cv, top, (150, 162, 182), (44, 52, 68))
    inner = [(x + rx * .78 * math.cos(a), y + ry * .78 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 80)]
    fill_poly_grad(cv, inner, (16, 26, 50), (8, 14, 28))
    glow_line(cv, inner, col, width=2.4, blur=8, strength=1.2)
    core = [(x + rx * .42 * math.cos(a), y + ry * .42 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 60)]
    glow_line(cv, core, col, width=1.4, blur=5, strength=.8)
    # rim bolts
    for a in np.linspace(0, 2 * math.pi, 9)[:-1]:
        rivet(cv, x + rx * .9 * math.cos(a), y + ry * .9 * math.sin(a), 2.6)


def build():
    cv = Canvas(W, H)
    base_bg(cv, seed=11, floor=430, glow_center=(688, 300))
    crowd(cv, 330, 90, seed=4)
    spotlights(cv, [(150, -20, 560, 520, 40, 260), (1226, -20, 816, 520, 40, 260), (688, -40, 688, 470, 60, 420)], strength=.28)
    radial(cv, 688, 360, 520, (40, 110, 255), .35, squash=.5)
    # arena arch / back wall
    arch = [(688 + 640 * math.cos(a), 470 - 420 * math.sin(a)) for a in np.linspace(0.05, math.pi - .05, 90)]
    glow_line(cv, arch, BLUE, width=3, blur=12, strength=.6, closed=False)
    arch2 = [(688 + 600 * math.cos(a), 470 - 390 * math.sin(a)) for a in np.linspace(0.08, math.pi - .08, 90)]
    glow_line(cv, arch2, FIRE, width=1.5, blur=8, strength=.45, closed=False)
    for k in range(9):
        a = 0.2 + k * (math.pi - .4) / 8
        x0, y0 = 688 + 600 * math.cos(a), 470 - 390 * math.sin(a)
        x1, y1 = 688 + 660 * math.cos(a), 470 - 440 * math.sin(a)
        glow_line(cv, [(x0, y0), (x1, y1)], CYAN, width=2, blur=6, strength=.6, closed=False)
    # stage floor plate
    stage = [(40, 560), (1336, 560), (1376, 768), (0, 768)]
    fill_poly_grad(cv, stage, (18, 28, 52), (5, 8, 18))
    # floor plates: perspective seams + pad colour reflections
    for i in range(-8, 9):
        glow_line(cv, [(688 + i * 80, 560), (688 + i * 150, 768)], (60, 120, 210), width=1, blur=3, strength=.25, closed=False, core=False)
    for yy in (600, 652, 716):
        glow_line(cv, [(0, yy), (1376, yy)], (60, 120, 210), width=1, blur=3, strength=.18, closed=False, core=False)
    for name, (x, y, col) in PADS.items():
        radial(cv, x, 590, 160, col, .35, squash=.22)
    radial(cv, 688, 780, 520, FIRE, .45, squash=.3)
    hazard_stripes(cv, (0, 556, 1376, 564), alpha=200)
    glow_line(cv, [(0, 552), (1376, 552)], FIRE, width=2, blur=8, strength=.8, closed=False)
    # header: wings behind the logo
    wing_bar(cv, 688, 140, 470, 46, CYAN)
    for k, (name, (x, y, col)) in enumerate(PADS.items()):
        pad(cv, x, y + 2, col)
    # profile widget (top-left) [35,30,315,110]
    steel_panel(cv, (112, 40, 318, 102), c=14, rim=5, accent=CYAN, rivets=False, ticks=False)
    ring(cv, 88, 70, 38, CYAN, width=6)
    # PLAY [485,545,885,655]
    button(cv, (485, 545, 885, 655), FIRE, shape='chamfer', c=34, rim=7, glow=1.4)
    glow_line(cv, chamfer(470, 532, 900, 668, 40), GOLD, width=1.4, blur=8, strength=.7)
    # RANKINGS / SETTINGS
    button(cv, (465, 684, 672, 738), BLUE, c=14, rim=5)
    button(cv, (700, 684, 907, 738), BLUE, c=14, rim=5)
    return cv.finish('RGB')


if __name__ == '__main__':
    im = build()
    im.save('/home/claude/uikit/out/main_menu_bg.png')
