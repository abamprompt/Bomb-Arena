"""BOMB ARENA UI kit: procedural sci-fi / fire / steel art drawn with Pillow + numpy.

All drawing functions take reference coordinates (the game's 1376x768 layout space) and
draw at SS x resolution for anti-aliasing; Canvas.finish() downsamples.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

FONT_DIR = '/home/claude/vendor/gfonts/ofl/'
RUSSO = FONT_DIR + 'russoone/RussoOne-Regular.ttf'
EXO = FONT_DIR + 'exo2/Exo2[wght].ttf'

# Palette (from the official logo: gunmetal steel, fire orange, electric blue)
NAVY0 = (4, 8, 20)
NAVY1 = (9, 20, 46)
PANEL = (10, 26, 58)          # 0x0a1a3a: the settings code paints this colour over controls
CYAN = (41, 211, 255)
BLUE = (60, 130, 255)
FIRE = (255, 122, 24)
GOLD = (255, 196, 60)
PURPLE = (168, 85, 255)
GREEN = (60, 230, 120)
STEEL_HI = (196, 208, 224)
STEEL_MID = (104, 118, 140)
STEEL_LO = (38, 46, 62)


def font(path, size, weight=None):
    f = ImageFont.truetype(path, int(size))
    if weight is not None:
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
    return f


class Canvas:
    def __init__(self, w, h, ss=2, bg=(0, 0, 0, 0)):
        self.w, self.h, self.ss = w, h, ss
        self.img = Image.new('RGBA', (w * ss, h * ss), bg)

    # coordinate helpers ------------------------------------------------------------
    def S(self, v):
        return v * self.ss

    def P(self, pts):
        return [(x * self.ss, y * self.ss) for x, y in pts]

    def layer(self):
        return Image.new('RGBA', self.img.size, (0, 0, 0, 0))

    def put(self, layer, alpha=1.0):
        if alpha < 1:
            a = layer.getchannel('A').point(lambda v: int(v * alpha))
            layer = layer.copy(); layer.putalpha(a)
        self.img.alpha_composite(layer)

    def add(self, layer, strength=1.0):
        """Additive blend (glows, light)."""
        base = np.asarray(self.img).astype(np.float32)
        lay = np.asarray(layer).astype(np.float32)
        a = lay[..., 3:4] / 255.0 * strength
        base[..., :3] = np.clip(base[..., :3] + lay[..., :3] * a, 0, 255)
        base[..., 3:4] = np.clip(base[..., 3:4] + lay[..., 3:4] * strength, 0, 255)
        self.img = Image.fromarray(base.astype(np.uint8), 'RGBA')

    def finish(self, mode='RGBA'):
        out = self.img.resize((self.w, self.h), Image.LANCZOS)
        return out.convert(mode) if mode != 'RGBA' else out


# geometry ----------------------------------------------------------------------------
def chamfer(x0, y0, x1, y1, c, corners=(1, 1, 1, 1)):
    """Rectangle with cut corners (tl, tr, br, bl)."""
    tl, tr, br, bl = [c * k for k in corners]
    return [(x0 + tl, y0), (x1 - tr, y0), (x1, y0 + tr), (x1, y1 - br), (x1 - br, y1),
            (x0 + bl, y1), (x0, y1 - bl), (x0, y0 + tl)]


def pill(x0, y0, x1, y1, n=24):
    r = (y1 - y0) / 2
    pts = []
    for i in range(n + 1):
        a = -math.pi / 2 + math.pi * i / n
        pts.append((x1 - r + r * math.cos(a), y0 + r + r * math.sin(a)))
    for i in range(n + 1):
        a = math.pi / 2 + math.pi * i / n
        pts.append((x0 + r + r * math.cos(a), y0 + r + r * math.sin(a)))
    return pts


def inset(rect, d):
    x0, y0, x1, y1 = rect
    return (x0 + d, y0 + d, x1 - d, y1 - d)


def mask_poly(cv, pts):
    m = Image.new('L', cv.img.size, 0)
    ImageDraw.Draw(m).polygon(cv.P(pts), fill=255)
    return m


def vgrad(size, top, bottom):
    w, h = size
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top, np.float32)[None, None, :]
    b = np.array(bottom, np.float32)[None, None, :]
    g = a + (b - a) * t
    g = np.repeat(g, w, axis=1)
    if g.shape[2] == 3:
        g = np.concatenate([g, np.full((h, w, 1), 255, np.float32)], axis=2)
    return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), 'RGBA')


def fill_poly_grad(cv, pts, top, bottom, alpha=255):
    ys = [p[1] for p in pts]
    y0, y1 = min(ys) * cv.ss, max(ys) * cv.ss
    g = Image.new('RGBA', cv.img.size, (0, 0, 0, 0))
    band = vgrad((cv.img.width, max(1, int(y1 - y0) + 1)), top, bottom)
    g.paste(band, (0, int(y0)))
    m = mask_poly(cv, pts)
    if alpha < 255:
        m = m.point(lambda v: v * alpha // 255)
    lay = Image.new('RGBA', cv.img.size, (0, 0, 0, 0))
    lay.paste(g, (0, 0), m)
    cv.put(lay)


def glow_line(cv, pts, color, width=2, blur=6, strength=1.0, closed=True, core=True):
    lay = cv.layer()
    d = ImageDraw.Draw(lay)
    P = cv.P(pts + ([pts[0]] if closed else []))
    d.line(P, fill=color + (255,), width=int(cv.S(width) * 2.2), joint='curve')
    g = lay.filter(ImageFilter.GaussianBlur(cv.S(blur)))
    cv.add(g, strength * 2.4)
    g2 = lay.filter(ImageFilter.GaussianBlur(cv.S(max(1, blur * .3))))
    cv.add(g2, strength * 1.1)
    if core:
        lay2 = cv.layer()
        d2 = ImageDraw.Draw(lay2)
        c2 = tuple(min(255, int(v * 0.5 + 255 * 0.5)) for v in color)
        d2.line(P, fill=c2 + (255,), width=max(1, int(cv.S(width))), joint='curve')
        cv.put(lay2)


def soft_shadow(cv, pts, blur=14, offset=(0, 8), alpha=170):
    lay = cv.layer()
    ImageDraw.Draw(lay).polygon(cv.P([(x + offset[0], y + offset[1]) for x, y in pts]), fill=(0, 0, 0, alpha))
    cv.put(lay.filter(ImageFilter.GaussianBlur(cv.S(blur))))


def rivet(cv, x, y, r=4):
    lay = cv.layer()
    d = ImageDraw.Draw(lay)
    S = cv.S
    d.ellipse([S(x - r), S(y - r), S(x + r), S(y + r)], fill=(30, 36, 48, 255))
    d.ellipse([S(x - r * .7), S(y - r * .75), S(x + r * .55), S(y + r * .5)], fill=(150, 164, 184, 255))
    d.ellipse([S(x - r * .45), S(y - r * .55), S(x), S(y - r * .1)], fill=(230, 238, 248, 255))
    cv.put(lay)


def text(cv, x, y, s, size, color=(255, 255, 255), path=RUSSO, anchor='mm', stroke=0, stroke_color=(0, 0, 0),
         glow=None, glow_blur=6, weight=None, shadow=True, spacing=0):
    f = font(path, cv.S(size), weight)
    if spacing:
        # manual letter spacing
        widths = [f.getlength(ch) for ch in s]
        total = sum(widths) + cv.S(spacing) * (len(s) - 1)
        ax = {'l': 0, 'm': total / 2, 'r': total}[anchor[0]]
        cx = cv.S(x) - ax
        for ch, wv in zip(s, widths):
            text(cv, (cx + wv / 2) / cv.ss, y, ch, size, color, path, 'm' + anchor[1], stroke, stroke_color, glow, glow_blur, weight, shadow)
            cx += wv + cv.S(spacing)
        return
    if glow:
        lay = cv.layer()
        ImageDraw.Draw(lay).text((cv.S(x), cv.S(y)), s, font=f, fill=glow + (255,), anchor=anchor,
                                 stroke_width=int(cv.S(stroke + 2)), stroke_fill=glow + (255,))
        cv.add(lay.filter(ImageFilter.GaussianBlur(cv.S(glow_blur))), 1.4)
    if shadow:
        lay = cv.layer()
        ImageDraw.Draw(lay).text((cv.S(x), cv.S(y + 3)), s, font=f, fill=(0, 0, 0, 190), anchor=anchor,
                                 stroke_width=int(cv.S(stroke)), stroke_fill=(0, 0, 0, 190))
        cv.put(lay.filter(ImageFilter.GaussianBlur(cv.S(2))))
    lay = cv.layer()
    ImageDraw.Draw(lay).text((cv.S(x), cv.S(y)), s, font=f, fill=color + (255,), anchor=anchor,
                             stroke_width=int(cv.S(stroke)), stroke_fill=stroke_color + (255,))
    cv.put(lay)


# components ------------------------------------------------------------------------
def steel_panel(cv, rect, c=22, rim=7, accent=CYAN, fill_top=(14, 30, 64), fill_bottom=(7, 15, 34),
                corners=(1, 1, 1, 1), shadow=True, rivets=True, glow=1.0, flat_fill=None, ticks=True, sheen=True):
    """Bevelled steel frame with dark glass inside and a neon inner edge."""
    x0, y0, x1, y1 = rect
    outer = chamfer(x0, y0, x1, y1, c, corners)
    if shadow:
        soft_shadow(cv, outer, blur=16, offset=(0, 10), alpha=200)
    # outer glow halo
    glow_line(cv, outer, accent, width=2, blur=14, strength=0.35 * glow, core=False)
    # steel rim
    fill_poly_grad(cv, outer, STEEL_HI, STEEL_LO)
    mid = chamfer(*inset(rect, rim * .45), c - rim * .2, corners)
    fill_poly_grad(cv, mid, (70, 82, 102), (24, 30, 42))
    inner_r = inset(rect, rim)
    inner = chamfer(*inner_r, max(4, c - rim * .6), corners)
    if flat_fill:
        fill_poly_grad(cv, inner, flat_fill, flat_fill)
    else:
        fill_poly_grad(cv, inner, fill_top, fill_bottom)
        if sheen:
            # diagonal glass sheen
            ix0, iy0, ix1, iy1 = inner_r
            sh = [(ix0, iy0), (ix0 + (ix1 - ix0) * .55, iy0), (ix0 + (ix1 - ix0) * .35, iy1), (ix0, iy1)]
            lay = cv.layer(); ImageDraw.Draw(lay).polygon(cv.P(sh), fill=(120, 180, 255, 16))
            m = mask_poly(cv, inner); lay2 = cv.layer(); lay2.paste(lay, (0, 0), m); cv.put(lay2)
    # bright top edge highlight on the rim
    hl = [outer[7], outer[0], outer[1], outer[2]]
    lay = cv.layer(); ImageDraw.Draw(lay).line(cv.P(hl), fill=(235, 244, 255, 200), width=int(cv.S(1.4)))
    cv.put(lay)
    # neon edge
    glow_line(cv, chamfer(*inset(inner_r, 3), max(3, c - rim * .6 - 2), corners), accent, width=1.6, blur=5, strength=0.9 * glow)
    if ticks:
        # small tech ticks on top edge
        tx = x0 + (x1 - x0) * 0.5
        w = min(140, (x1 - x0) * 0.28)
        tick = [(tx - w / 2, y0 + 1), (tx + w / 2, y0 + 1), (tx + w / 2 - 10, y0 + rim + 3), (tx - w / 2 + 10, y0 + rim + 3)]
        fill_poly_grad(cv, tick, accent, tuple(int(v * .5) for v in accent))
        glow_line(cv, tick, accent, width=1, blur=6, strength=0.6, core=False)
    if rivets:
        for (px, py) in [(x0 + c * .55 + 4, y0 + rim * .5 + 2), (x1 - c * .55 - 4, y0 + rim * .5 + 2),
                         (x0 + c * .55 + 4, y1 - rim * .5 - 2), (x1 - c * .55 - 4, y1 - rim * .5 - 2)]:
            rivet(cv, px, py, r=max(2.5, rim * .42))
    return inner_r


def button(cv, rect, color, shape='chamfer', c=16, label=None, label_size=None, label_color=(255, 255, 255),
           label_stroke=None, glow=1.0, rim=5):
    x0, y0, x1, y1 = rect
    pts = pill(x0, y0, x1, y1) if shape == 'pill' else chamfer(x0, y0, x1, y1, c)
    soft_shadow(cv, pts, blur=10, offset=(0, 7), alpha=190)
    glow_line(cv, pts, color, width=3, blur=12, strength=0.55 * glow, core=False)
    fill_poly_grad(cv, pts, STEEL_HI, STEEL_LO)
    ir = inset(rect, rim)
    ipts = pill(*ir) if shape == 'pill' else chamfer(*ir, max(3, c - rim * .6))
    light = tuple(min(255, int(v * .6 + 255 * .4)) for v in color)
    dark = tuple(int(v * .32) for v in color)
    hx0_, hy0_, hx1_, hy1_ = ir
    mid_y = hy0_ + (hy1_ - hy0_) * .55
    fill_poly_grad(cv, ipts, light, color)
    lower = [(hx0_ - 2, mid_y), (hx1_ + 2, mid_y), (hx1_ + 2, hy1_ + 2), (hx0_ - 2, hy1_ + 2)]
    m1 = mask_poly(cv, ipts); m2 = mask_poly(cv, lower)
    lay = cv.layer(); band = vgrad((lay.width, max(1, int(cv.S(hy1_ - mid_y)) + 2)), color, dark)
    tmp = cv.layer(); tmp.paste(band, (0, int(cv.S(mid_y))))
    lay.paste(tmp, (0, 0), ImageChops.multiply(m1, m2)); cv.put(lay)
    radial(cv, (hx0_ + hx1_) / 2, hy1_, (hx1_ - hx0_) * .45, light, .35, squash=.25)
    # glossy top half
    hx0, hy0, hx1, hy1 = ir
    top = pill(hx0 + 4, hy0 + 2, hx1 - 4, hy0 + (hy1 - hy0) * .5) if shape == 'pill' else \
        chamfer(hx0 + 4, hy0 + 2, hx1 - 4, hy0 + (hy1 - hy0) * .48, max(2, c - rim))
    fill_poly_grad(cv, top, (255, 255, 255), light, alpha=70)
    glow_line(cv, ipts, light, width=1.2, blur=3, strength=0.5)
    if label:
        ls = label_size or (y1 - y0) * .42
        text(cv, (x0 + x1) / 2, (y0 + y1) / 2 + 1, label, ls, label_color, stroke=label_stroke[1] if label_stroke else 0,
             stroke_color=label_stroke[0] if label_stroke else (0, 0, 0))
    return ir


def ring(cv, cx, cy, r, color, width=6, inner_fill=(8, 16, 36)):
    S = cv.S
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    d.ellipse([S(cx - r - width), S(cy - r - width), S(cx + r + width), S(cy + r + width)], fill=(0, 0, 0, 160))
    cv.put(lay.filter(ImageFilter.GaussianBlur(S(6))))
    # steel ring
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    d.ellipse([S(cx - r - width), S(cy - r - width), S(cx + r + width), S(cy + r + width)], fill=STEEL_MID + (255,))
    cv.put(lay)
    g = vgrad((int(S(2 * (r + width))) + 1, int(S(2 * (r + width))) + 1), STEEL_HI, STEEL_LO)
    m = Image.new('L', g.size, 0)
    ImageDraw.Draw(m).ellipse([0, 0, g.size[0] - 1, g.size[1] - 1], fill=255)
    lay = cv.layer(); lay.paste(g, (int(S(cx - r - width)), int(S(cy - r - width))), m); cv.put(lay)
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    d.ellipse([S(cx - r), S(cy - r), S(cx + r), S(cy + r)], fill=inner_fill + (255,))
    cv.put(lay)
    # neon circle
    pts = [(cx + (r - 2) * math.cos(a), cy + (r - 2) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 72)]
    glow_line(cv, pts, color, width=1.8, blur=6, strength=1.0)


# backgrounds ---------------------------------------------------------------------------
def hex_grid(cv, size=34, color=(40, 90, 160), alpha=40, center=None, radius=None):
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    W, H = cv.w, cv.h
    hw = size * math.sqrt(3)
    for row in range(int(H / (size * 1.5)) + 3):
        for col in range(int(W / hw) + 3):
            cx = col * hw + (hw / 2 if row % 2 else 0) - hw
            cy = row * size * 1.5 - size
            pts = [(cx + size * math.cos(math.pi / 6 + k * math.pi / 3), cy + size * math.sin(math.pi / 6 + k * math.pi / 3)) for k in range(6)]
            a = alpha
            if center is not None:
                dist = math.hypot(cx - center[0], cy - center[1])
                a = int(alpha * max(0, 1 - dist / radius))
            if a > 0:
                d.line(cv.P(pts + [pts[0]]), fill=color + (a,), width=max(1, int(cv.S(1))))
    cv.put(lay)


def radial(cv, cx, cy, r, color, strength=1.0, squash=1.0):
    S = cv.S
    size = (int(S(2 * r)), int(S(2 * r * squash)))
    yy, xx = np.mgrid[0:size[1], 0:size[0]]
    dx = (xx - size[0] / 2) / (size[0] / 2)
    dy = (yy - size[1] / 2) / (size[1] / 2)
    t = np.clip(1 - np.sqrt(dx * dx + dy * dy), 0, 1) ** 2
    arr = np.zeros((size[1], size[0], 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = color
    arr[..., 3] = (t * 255).astype(np.uint8)
    lay = cv.layer()
    lay.paste(Image.fromarray(arr, 'RGBA'), (int(S(cx - r)), int(S(cy - r * squash))))
    cv.add(lay, strength)


def embers(cv, n=160, area=None, seed=1, colors=(FIRE, GOLD, (255, 80, 30)), rise=True):
    rnd = random.Random(seed)
    x0, y0, x1, y1 = area or (0, 0, cv.w, cv.h)
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    for _ in range(n):
        x = rnd.uniform(x0, x1); y = rnd.uniform(y0, y1)
        # more embers lower down
        if rnd.random() < (y - y0) / max(1, (y1 - y0)) * 0.6:
            pass
        r = rnd.choice([0.8, 1, 1.2, 1.6, 2.2])
        col = rnd.choice(colors)
        a = rnd.randint(120, 255)
        if rise and rnd.random() < .45:
            L = rnd.uniform(4, 14)
            d.line(cv.P([(x, y), (x - L * .25, y + L)]), fill=col + (int(a * .6),), width=max(1, int(cv.S(r * .9))))
        d.ellipse([cv.S(x - r), cv.S(y - r), cv.S(x + r), cv.S(y + r)], fill=col + (a,))
    cv.add(lay.filter(ImageFilter.GaussianBlur(cv.S(2.5))), 1.2)
    cv.put(lay)


def smoke(cv, seed=3, color=(60, 70, 90), alpha=70, scale=90, area=None):
    rnd = np.random.RandomState(seed)
    w, h = max(2, cv.w // scale), max(2, cv.h // scale)
    noise = rnd.rand(h + 2, w + 2)
    img = Image.fromarray((noise * 255).astype(np.uint8), 'L').resize((cv.img.width, cv.img.height), Image.BICUBIC)
    img = img.filter(ImageFilter.GaussianBlur(cv.S(scale * .35)))
    arr = np.asarray(img).astype(np.float32) / 255
    arr = np.clip((arr - .45) * 2.2, 0, 1)
    if area:
        m = np.zeros_like(arr); x0, y0, x1, y1 = [int(cv.S(v)) for v in area]; m[y0:y1, x0:x1] = 1
        m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(cv.S(60)))).astype(np.float32) / 255
        arr *= m
    out = np.zeros(arr.shape + (4,), np.uint8)
    out[..., 0], out[..., 1], out[..., 2] = color
    out[..., 3] = (arr * alpha).astype(np.uint8)
    cv.put(Image.fromarray(out, 'RGBA'))


def floor_grid(cv, horizon, color=CYAN, alpha=70, vanish=None, lines=22, rows=9):
    W, H = cv.w, cv.h
    vx = vanish if vanish is not None else W / 2
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    for i in range(-lines, lines + 1):
        x_bottom = vx + i * (W / lines) * 1.6
        d.line(cv.P([(vx + (x_bottom - vx) * .02, horizon), (x_bottom, H + 40)]), fill=color + (alpha,), width=max(1, int(cv.S(1.2))))
    for j in range(1, rows + 1):
        t = (j / rows) ** 2.1
        y = horizon + (H - horizon) * t
        d.line(cv.P([(0, y), (W, y)]), fill=color + (int(alpha * (0.35 + .65 * t)),), width=max(1, int(cv.S(1.2))))
    # fade toward horizon
    m = vgrad((lay.width, lay.height), (0, 0, 0, 0), (0, 0, 0, 255)).getchannel('A')
    arr = np.asarray(m).astype(np.float32)
    hz = int(cv.S(horizon))
    arr[:hz] = 0
    ramp = np.clip((np.arange(arr.shape[0]) - hz) / max(1, (arr.shape[0] - hz) * .6), 0, 1)[:, None]
    arr = (ramp * 255).repeat(arr.shape[1], axis=1)
    a = np.asarray(lay.getchannel('A')).astype(np.float32) * arr / 255
    lay.putalpha(Image.fromarray(a.astype(np.uint8)))
    cv.add(lay.filter(ImageFilter.GaussianBlur(cv.S(1.2))), 1.0)
    cv.put(lay, .6)


def light_beam(cv, top_x, top_y, bottom_x, bottom_y, w_top, w_bottom, color, strength=0.5, blur=18):
    lay = cv.layer()
    pts = [(top_x - w_top / 2, top_y), (top_x + w_top / 2, top_y), (bottom_x + w_bottom / 2, bottom_y), (bottom_x - w_bottom / 2, bottom_y)]
    ImageDraw.Draw(lay).polygon(cv.P(pts), fill=color + (150,))
    # fade along the beam
    g = vgrad(lay.size, (0, 0, 0, 255), (0, 0, 0, 0)).getchannel('A')
    ys = int(cv.S(min(top_y, bottom_y))); ye = int(cv.S(max(top_y, bottom_y)))
    arr = np.zeros((lay.height, lay.width), np.float32)
    ramp = np.clip(1 - (np.arange(lay.height) - ys) / max(1, ye - ys), 0, 1)
    if top_y > bottom_y:
        ramp = 1 - ramp
    arr[:] = ramp[:, None]
    a = np.asarray(lay.getchannel('A')).astype(np.float32) * arr
    lay.putalpha(Image.fromarray(a.astype(np.uint8)))
    cv.add(lay.filter(ImageFilter.GaussianBlur(cv.S(blur))), strength)


def base_bg(cv, seed=1, fire=True, hexes=True, floor=None, glow_center=(688, 330)):
    fill_poly_grad(cv, [(0, 0), (cv.w, 0), (cv.w, cv.h), (0, cv.h)], (6, 12, 30), (3, 6, 16))
    radial(cv, glow_center[0], glow_center[1], 720, (24, 60, 150), 0.55, squash=.7)
    if hexes:
        hex_grid(cv, 30, (50, 110, 200), 46, center=glow_center, radius=760)
    smoke(cv, seed=seed, color=(70, 80, 105), alpha=55)
    if floor:
        floor_grid(cv, floor, CYAN, 80)
    if fire:
        radial(cv, 688, cv.h + 60, 760, (255, 90, 10), 0.55, squash=.45)
        radial(cv, 120, cv.h + 40, 360, (255, 120, 20), 0.35, squash=.6)
        radial(cv, cv.w - 120, cv.h + 40, 360, (255, 120, 20), 0.35, squash=.6)
        embers(cv, 190, (0, cv.h * .35, cv.w, cv.h), seed=seed)
        embers(cv, 50, (0, 0, cv.w, cv.h * .4), seed=seed + 7, colors=(FIRE, GOLD))
    # vignette
    lay = cv.layer()
    yy, xx = np.mgrid[0:lay.height, 0:lay.width]
    dx = (xx / lay.width - .5) * 2; dy = (yy / lay.height - .5) * 2
    v = np.clip((np.sqrt(dx * dx * .8 + dy * dy) - .65) / .6, 0, 1)
    arr = np.zeros((lay.height, lay.width, 4), np.uint8); arr[..., 3] = (v * 200).astype(np.uint8)
    cv.put(Image.fromarray(arr, 'RGBA'))


def hazard_stripes(cv, rect, color=(255, 190, 40), dark=(20, 20, 26), step=16, alpha=255):
    x0, y0, x1, y1 = rect
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    d.rectangle(cv.P([(x0, y0), (x1, y1)])[0] + cv.P([(x1, y1)])[0], fill=dark + (alpha,))
    h = y1 - y0
    x = x0 - h
    while x < x1:
        d.polygon(cv.P([(x, y1), (x + h, y0), (x + h + step / 2, y0), (x + step / 2, y1)]), fill=color + (alpha,))
        x += step
    m = Image.new('L', lay.size, 0); ImageDraw.Draw(m).rectangle(cv.P([(x0, y0)])[0] + cv.P([(x1, y1)])[0], fill=255)
    out = cv.layer(); out.paste(lay, (0, 0), m); cv.put(out)


def wing_bar(cv, cx, cy, half_w, h, color=CYAN):
    """Decorative steel wings (header bars) left and right of a centre point."""
    for side in (-1, 1):
        x_in = cx + side * 70
        x_out = cx + side * half_w
        pts = [(x_in, cy - h / 2), (x_out - side * 26, cy - h / 2), (x_out, cy), (x_out - side * 26, cy + h / 2), (x_in, cy + h / 2)]
        if side < 0:
            pts = pts[::-1]
        soft_shadow(cv, pts, blur=10, offset=(0, 6))
        fill_poly_grad(cv, pts, STEEL_HI, STEEL_LO)
        ip = [(x_in, cy - h / 2 + 5), (x_out - side * 30, cy - h / 2 + 5), (x_out - side * 8, cy), (x_out - side * 30, cy + h / 2 - 5), (x_in, cy + h / 2 - 5)]
        fill_poly_grad(cv, ip, (20, 38, 78), (8, 16, 36))
        glow_line(cv, [(x_in, cy), (x_out - side * 22, cy)], color, width=2.2, blur=7, strength=1.0, closed=False)
        for k in range(3):
            sx = x_out - side * (60 + k * 22)
            glow_line(cv, [(sx, cy - h / 2 + 9), (sx - side * 10, cy - h / 2 + 9)], FIRE, width=2, blur=4, strength=.8, closed=False)


def spotlights(cv, pairs, color=(150, 200, 255), strength=.35):
    for (tx, ty, bx, by, wt, wb) in pairs:
        light_beam(cv, tx, ty, bx, by, wt, wb, color, strength=strength, blur=26)


def crowd(cv, y, height=70, seed=5, color=(12, 18, 34)):
    """Dark stadium stands with tiny lights."""
    rnd = random.Random(seed)
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    for tier in range(3):
        ty = y + tier * height * .34
        pts = [(0, ty + 30)]
        for x in range(0, cv.w + 40, 40):
            pts.append((x, ty + rnd.uniform(-4, 4)))
        pts += [(cv.w, ty + 60), (0, ty + 60)]
        shade = tuple(int(v * (1 + tier * .25)) for v in color)
        d.polygon(cv.P(pts), fill=shade + (235,))
    a = np.asarray(lay.getchannel('A')).astype(np.float32)
    ramp = np.clip((np.arange(a.shape[0]) - cv.S(y - 10)) / cv.S(40), 0, 1)[:, None]
    lay.putalpha(Image.fromarray((a * ramp).astype(np.uint8)))
    cv.put(lay)
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    for _ in range(420):
        x = rnd.uniform(0, cv.w); yy = rnd.uniform(y, y + height)
        c = rnd.choice([(120, 200, 255), (255, 170, 80), (255, 255, 255), (180, 120, 255)])
        r = rnd.choice([.6, .8, 1.0])
        d.ellipse([cv.S(x - r), cv.S(yy - r), cv.S(x + r), cv.S(yy + r)], fill=c + (rnd.randint(60, 200),))
    cv.add(lay.filter(ImageFilter.GaussianBlur(cv.S(1.2))), 1.3)
    cv.put(lay, .7)
