"""3D components on top of kit.py: extruded slabs, keycap buttons, torus rings, embossed text,
and a perspective arena backdrop."""
from ui_kit import *


def shift(pts, dx, dy):
    return [(x + dx, y + dy) for x, y in pts]


def darker(c, k):
    return tuple(max(0, int(v * k)) for v in c)


def lighter(c, k):
    return tuple(min(255, int(v + (255 - v) * k)) for v in c)


def bevel_edges(cv, pts, width=2.0, light=(255, 255, 255, 170), dark=(0, 0, 0, 170)):
    """Light the top/left edges and shade the bottom/right edges of a polygon (light from top-left)."""
    n = len(pts)
    cxm = sum(p[0] for p in pts) / n; cym = sum(p[1] for p in pts) / n
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        mx, my = (a[0] + b[0]) / 2 - cxm, (a[1] + b[1]) / 2 - cym
        facing = (-mx * .6 - my) / (abs(mx) * .6 + abs(my) + 1e-6)   # +1 top-left, -1 bottom-right
        if facing > .15:
            col = light[:3] + (int(light[3] * min(1, facing)),)
        elif facing < -.15:
            col = dark[:3] + (int(dark[3] * min(1, -facing)),)
        else:
            continue
        d.line(cv.P([a, b]), fill=col, width=max(1, int(cv.S(width))))
    cv.put(lay.filter(ImageFilter.GaussianBlur(cv.S(.6))))


def inner_shadow(cv, pts, depth=14, alpha=170):
    """Recessed look: dark band falling from the top edge inside the polygon."""
    m = mask_poly(cv, pts)
    ys = [p[1] for p in pts]; y0 = min(ys)
    lay = cv.layer()
    band = vgrad((lay.width, int(cv.S(depth)) + 1), (0, 0, 0, alpha), (0, 0, 0, 0))
    tmp = cv.layer(); tmp.paste(band, (0, int(cv.S(y0))))
    lay.paste(tmp, (0, 0), m)
    cv.put(lay)
    # thin bright lip at the bottom inside edge
    ys_sorted = sorted(pts, key=lambda p: -p[1])
    bottom = [p for p in pts if p[1] >= max(ys) - 1]
    if len(bottom) >= 2:
        lay = cv.layer(); ImageDraw.Draw(lay).line(cv.P(sorted(bottom)), fill=(150, 200, 255, 70), width=max(1, int(cv.S(1.5))))
        cv.put(lay)


def slab(cv, rect, c=24, depth=12, rim=8, accent=CYAN, fill_top=(16, 34, 72), fill_bottom=(6, 14, 32),
         corners=(1, 1, 1, 1), flat_fill=None, rivets=True, ticks=True, glow=1.0, shadow=True, side_color=None):
    """Thick steel slab with an extruded side, bevelled rim and a recessed glass face."""
    x0, y0, x1, y1 = rect
    top = chamfer(x0, y0, x1, y1, c, corners)
    if shadow:
        soft_shadow(cv, shift(top, 0, depth + 6), blur=18, offset=(0, 8), alpha=220)
    # extruded side: stack of shifted silhouettes
    sc = side_color or (34, 42, 58)
    for k in range(int(depth), 0, -1):
        t = k / depth
        col = darker(sc, .55 + .45 * (1 - t))
        lay = cv.layer(); ImageDraw.Draw(lay).polygon(cv.P(shift(top, 0, k)), fill=col + (255,)); cv.put(lay)
    # neon strip around the side
    bottom_edge = [p for p in shift(top, 0, depth * .55) if p[1] > (y0 + y1) / 2]
    glow_line(cv, sorted(bottom_edge, key=lambda p: p[0]) if len(bottom_edge) < 3 else shift(top, 0, depth * .55)[3:7],
              accent, width=1.6, blur=7, strength=.9 * glow, closed=False)
    # outer halo
    glow_line(cv, top, accent, width=2, blur=16, strength=.3 * glow, core=False)
    # rim (two-step bevel)
    fill_poly_grad(cv, top, (214, 224, 238), (70, 80, 98))
    bevel_edges(cv, top, 2.2)
    mid = chamfer(*inset(rect, rim * .5), c - rim * .22, corners)
    fill_poly_grad(cv, mid, (92, 104, 126), (30, 36, 50))
    bevel_edges(cv, mid, 1.4, light=(0, 0, 0, 140), dark=(255, 255, 255, 90))   # inverted: groove
    inner_r = inset(rect, rim)
    inner = chamfer(*inner_r, max(4, c - rim * .6), corners)
    if flat_fill:
        fill_poly_grad(cv, inner, flat_fill, flat_fill)
    else:
        fill_poly_grad(cv, inner, fill_top, fill_bottom)
        ix0, iy0, ix1, iy1 = inner_r
        sh = [(ix0, iy0), (ix0 + (ix1 - ix0) * .5, iy0), (ix0 + (ix1 - ix0) * .3, iy1), (ix0, iy1)]
        lay = cv.layer(); ImageDraw.Draw(lay).polygon(cv.P(sh), fill=(140, 190, 255, 14))
        m = mask_poly(cv, inner); lay2 = cv.layer(); lay2.paste(lay, (0, 0), m); cv.put(lay2)
    inner_shadow(cv, inner, depth=min(18, (inner_r[3] - inner_r[1]) * .35), alpha=150 if not flat_fill else 90)
    glow_line(cv, chamfer(*inset(inner_r, 3), max(3, c - rim * .6 - 2), corners), accent, width=1.6, blur=5, strength=.95 * glow)
    if ticks:
        tx = (x0 + x1) / 2; w = min(150, (x1 - x0) * .3)
        tick = [(tx - w / 2, y0 - 2), (tx + w / 2, y0 - 2), (tx + w / 2 - 12, y0 + rim + 2), (tx - w / 2 + 12, y0 + rim + 2)]
        fill_poly_grad(cv, tick, lighter(accent, .35), darker(accent, .45))
        bevel_edges(cv, tick, 1.2)
        glow_line(cv, tick, accent, width=1, blur=7, strength=.7, core=False)
    if rivets:
        for (px, py) in [(x0 + c * .55 + 4, y0 + rim * .5 + 2), (x1 - c * .55 - 4, y0 + rim * .5 + 2),
                         (x0 + c * .55 + 4, y1 - rim * .5 - 2), (x1 - c * .55 - 4, y1 - rim * .5 - 2)]:
            rivet(cv, px, py, r=max(3, rim * .5))
    return inner_r


def keycap(cv, rect, color, shape='chamfer', c=16, depth=9, rim=5, label=None, label_size=None,
           label_color=(255, 255, 255), label_dark=None, glow=1.0):
    """Chunky 3D button: steel base, coloured extruded body, glossy face."""
    x0, y0, x1, y1 = rect
    mk = (lambda r, cc: pill(*r)) if shape == 'pill' else (lambda r, cc: chamfer(*r, cc))
    top = mk(rect, c)
    soft_shadow(cv, shift(top, 0, depth + 4), blur=12, offset=(0, 6), alpha=210)
    glow_line(cv, shift(top, 0, depth * .5), color, width=3, blur=14, strength=.5 * glow, core=False)
    # steel base extrusion
    for k in range(int(depth), 0, -1):
        lay = cv.layer(); ImageDraw.Draw(lay).polygon(cv.P(shift(top, 0, k)), fill=darker((60, 70, 88), .6 + .4 * (1 - k / depth)) + (255,)); cv.put(lay)
    fill_poly_grad(cv, top, (222, 232, 245), (72, 82, 100))
    bevel_edges(cv, top, 2)
    ir = inset(rect, rim)
    face = mk(ir, max(3, c - rim * .6))
    # coloured body extrusion inside the rim (gives the face its thickness)
    body_d = max(3, depth * .45)
    lay = cv.layer(); ImageDraw.Draw(lay).polygon(cv.P(shift(face, 0, body_d * .5)), fill=darker(color, .35) + (255,)); cv.put(lay)
    fface = mk((ir[0], ir[1] - 1, ir[2], ir[3] - body_d * .5), max(3, c - rim * .6))
    fill_poly_grad(cv, fface, lighter(color, .45), darker(color, .62))
    bevel_edges(cv, fface, 1.6, light=(255, 255, 255, 200), dark=(0, 0, 0, 120))
    fx0, fy0, fx1, fy1 = ir[0], ir[1] - 1, ir[2], ir[3] - body_d * .5
    gloss = mk((fx0 + 6, fy0 + 3, fx1 - 6, fy0 + (fy1 - fy0) * .46), max(2, c - rim - 2))
    fill_poly_grad(cv, gloss, (255, 255, 255), lighter(color, .3), alpha=95)
    radial(cv, (fx0 + fx1) / 2, fy1, (fx1 - fx0) * .4, lighter(color, .3), .45, squash=.22)
    if label:
        ls = label_size or (fy1 - fy0) * .46
        text3d(cv, (fx0 + fx1) / 2, (fy0 + fy1) / 2 + 1, label, ls, label_color, label_dark or darker(color, .3))
    return (fx0, fy0, fx1, fy1)


def text3d(cv, x, y, s, size, color=(255, 255, 255), side=(40, 20, 0), depth=4, path=RUSSO, anchor='mm', glow=None):
    f = font(path, cv.S(size))
    if glow:
        lay = cv.layer(); ImageDraw.Draw(lay).text((cv.S(x), cv.S(y)), s, font=f, fill=glow + (255,), anchor=anchor, stroke_width=int(cv.S(4)), stroke_fill=glow + (255,))
        cv.add(lay.filter(ImageFilter.GaussianBlur(cv.S(7))), 1.3)
    lay = cv.layer(); ImageDraw.Draw(lay).text((cv.S(x), cv.S(y + depth + 3)), s, font=f, fill=(0, 0, 0, 200), anchor=anchor, stroke_width=int(cv.S(2)), stroke_fill=(0, 0, 0, 200))
    cv.put(lay.filter(ImageFilter.GaussianBlur(cv.S(2.5))))
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    for k in range(int(cv.S(depth)), 0, -1):
        d.text((cv.S(x), cv.S(y) + k), s, font=f, fill=side + (255,), anchor=anchor, stroke_width=int(cv.S(1.5)), stroke_fill=side + (255,))
    cv.put(lay)
    lay = cv.layer(); ImageDraw.Draw(lay).text((cv.S(x), cv.S(y)), s, font=f, fill=color + (255,), anchor=anchor, stroke_width=int(cv.S(1.5)), stroke_fill=side + (255,))
    cv.put(lay)
    # soft highlight on the upper half of the letters
    hl = cv.layer(); ImageDraw.Draw(hl).text((cv.S(x), cv.S(y)), s, font=f, fill=(255, 255, 255, 90), anchor=anchor)
    m = Image.new('L', hl.size, 0); ImageDraw.Draw(m).rectangle([0, 0, hl.width, int(cv.S(y - size * .02))], fill=255)
    out = cv.layer(); out.paste(hl, (0, 0), ImageChops.multiply(hl.getchannel('A'), m)); cv.put(out)


def torus(cv, cx, cy, r, color, width=8, inner_fill=(8, 18, 40), glow=1.0):
    """Raised metal ring with a recessed centre."""
    S = cv.S
    R = r + width
    lay = cv.layer(); ImageDraw.Draw(lay).ellipse([S(cx - R - 2), S(cy - R + 6), S(cx + R + 2), S(cy + R + 12)], fill=(0, 0, 0, 200))
    cv.put(lay.filter(ImageFilter.GaussianBlur(S(8))))
    # side thickness
    for k in range(6, 0, -1):
        lay = cv.layer(); ImageDraw.Draw(lay).ellipse([S(cx - R), S(cy - R + k), S(cx + R), S(cy + R + k)], fill=darker((60, 70, 88), .5 + .08 * (6 - k)) + (255,)); cv.put(lay)
    g = vgrad((int(S(2 * R)) + 1, int(S(2 * R)) + 1), (236, 242, 252), (58, 66, 84))
    m = Image.new('L', g.size, 0); ImageDraw.Draw(m).ellipse([0, 0, g.size[0] - 1, g.size[1] - 1], fill=255)
    lay = cv.layer(); lay.paste(g, (int(S(cx - R)), int(S(cy - R))), m); cv.put(lay)
    # specular arc top-left
    arc = [(cx + (R - width * .45) * math.cos(a), cy + (R - width * .45) * math.sin(a)) for a in np.linspace(math.pi * 1.05, math.pi * 1.55, 20)]
    lay = cv.layer(); ImageDraw.Draw(lay).line(cv.P(arc), fill=(255, 255, 255, 230), width=int(S(width * .3)), joint='curve')
    cv.put(lay.filter(ImageFilter.GaussianBlur(S(1.2))))
    # recessed centre
    g = vgrad((int(S(2 * r)) + 1, int(S(2 * r)) + 1), darker(inner_fill, .6), lighter(inner_fill, .12))
    m = Image.new('L', g.size, 0); ImageDraw.Draw(m).ellipse([0, 0, g.size[0] - 1, g.size[1] - 1], fill=255)
    lay = cv.layer(); lay.paste(g, (int(S(cx - r)), int(S(cy - r))), m); cv.put(lay)
    sh = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 40)]
    lay = cv.layer(); ImageDraw.Draw(lay).line(cv.P(sh), fill=(0, 0, 0, 170), width=int(S(5)), joint='curve')
    cv.put(lay.filter(ImageFilter.GaussianBlur(S(3))))
    pts = [(cx + (r - 2) * math.cos(a), cy + (r - 2) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 80)]
    glow_line(cv, pts, color, width=1.8, blur=6, strength=1.0 * glow)


def platform3d(cv, x, y, rx, ry, depth, col, top=(160, 172, 192)):
    """Round hover pad (top centre at x,y)."""
    S = cv.S
    lay = cv.layer(); ImageDraw.Draw(lay).ellipse([S(x - rx - 8), S(y - ry + depth + 8), S(x + rx + 8), S(y + ry + depth + 28)], fill=(0, 0, 0, 190))
    cv.put(lay.filter(ImageFilter.GaussianBlur(S(12))))
    side = [(x - rx, y)] + [(x + rx * math.cos(a), y + depth + ry * math.sin(a)) for a in np.linspace(math.pi, 0, 60)] + [(x + rx, y)]
    fill_poly_grad(cv, side, (96, 106, 124), (14, 18, 26))
    # vertical ribs on the side
    for a in np.linspace(math.pi * .92, math.pi * .08, 11):
        xx = x + rx * math.cos(a)
        lay = cv.layer(); ImageDraw.Draw(lay).line(cv.P([(xx, y + ry * math.sin(a) + 2), (xx, y + depth + ry * math.sin(a) - 2)]), fill=(0, 0, 0, 120), width=int(S(2))); cv.put(lay)
    band = [(x + rx * .985 * math.cos(a), y + depth * .55 + ry * math.sin(a)) for a in np.linspace(math.pi * .97, math.pi * .03, 60)]
    glow_line(cv, band, col, width=2.6, blur=9, strength=1.2, closed=False)
    tp = [(x + rx * math.cos(a), y + ry * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 100)]
    fill_poly_grad(cv, tp, lighter(top, .2), darker(top, .35))
    rim_in = [(x + rx * .86 * math.cos(a), y + ry * .86 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 100)]
    fill_poly_grad(cv, rim_in, (40, 48, 64), (20, 26, 38))
    inner = [(x + rx * .76 * math.cos(a), y + ry * .76 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 100)]
    fill_poly_grad(cv, inner, darker(col, .18), darker(col, .45))
    radial(cv, x, y, rx * .7, col, .55, squash=ry / rx)
    glow_line(cv, inner, col, width=2.6, blur=9, strength=1.3)
    for k, rr in enumerate((.5, .28)):
        ring_pts = [(x + rx * rr * math.cos(a), y + ry * rr * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 70)]
        glow_line(cv, ring_pts, lighter(col, .3), width=1.3, blur=5, strength=.8)
    for a in np.linspace(0, 2 * math.pi, 13)[:-1]:
        rivet(cv, x + rx * .93 * math.cos(a), y + ry * .93 * math.sin(a), 2.8)


# -------------------------------------------------------------- perspective arena backdrop
def arena3d(cv, ox=0, horizon=330, vx=None, seed=1, fire=True, gold=False):
    """Wide 3D arena: perspective floor of steel plates, back wall with pillars, lights.
    ox = where reference x=0 sits on this (wider) canvas."""
    W, H = cv.w, cv.h
    vx = (vx if vx is not None else 688) + ox
    sky_top, sky_bot = ((14, 10, 6), (40, 26, 10)) if gold else ((5, 10, 26), (12, 24, 56))
    fill_poly_grad(cv, [(0, 0), (W, 0), (W, horizon), (0, horizon)], sky_top, sky_bot)
    fill_poly_grad(cv, [(0, horizon), (W, horizon), (W, H), (0, H)], (14, 22, 42), (4, 7, 16))
    radial(cv, vx, horizon, 900, (255, 170, 60) if gold else (30, 80, 200), .55, squash=.45)
    # back wall: stadium tiers + big screens
    crowd(cv, horizon - 150, 120, seed=seed + 3)
    hex_grid(cv, 26, (60, 120, 220) if not gold else (200, 150, 60), 40, center=(vx, horizon - 120), radius=1100)
    for k in range(-6, 7):
        px = vx + k * 300
        # pillar (front face + side face toward the centre = depth)
        w = 46; side = 20 * (1 if k < 0 else -1) if k else 0
        face = [(px - w / 2, horizon - 300), (px + w / 2, horizon - 300), (px + w / 2, horizon + 4), (px - w / 2, horizon + 4)]
        if side:
            sx = px + (w / 2 if side > 0 else -w / 2)
            sd = [(sx, horizon - 300), (sx + side, horizon - 290), (sx + side, horizon), (sx, horizon + 4)]
            fill_poly_grad(cv, sd, (22, 28, 40), (8, 10, 16))
        fill_poly_grad(cv, face, (70, 82, 104), (20, 26, 38))
        bevel_edges(cv, face, 1.4)
        glow_line(cv, [(px, horizon - 280), (px, horizon - 20)], FIRE if k % 2 else CYAN, width=2, blur=8, strength=.8, closed=False)
    glow_line(cv, [(0, horizon - 2), (W, horizon - 2)], CYAN if not gold else GOLD, width=2.2, blur=10, strength=.9, closed=False)
    hazard_stripes(cv, (0, horizon, W, horizon + 9), alpha=220)
    # perspective floor plates
    f = 260.0
    zs = [1.0 + i * 0.55 for i in range(0, 26)]
    def P(X, z):
        return (vx + X * f / z, horizon + 9 + (H - horizon) * 1.25 / z)
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    for zi in range(len(zs) - 1):
        z0, z1 = zs[zi], zs[zi + 1]
        for X in range(-16, 16):
            q = [P(X * 1.0, z0), P(X + 1.0, z0), P(X + 1.0, z1), P(X * 1.0, z1)]
            shade = 34 if (X + zi) % 2 == 0 else 26
            col = (shade - 6, shade, shade + 18) if not gold else (shade + 10, shade + 2, shade - 8)
            d.polygon(cv.P(q), fill=col + (255,))
    cv.put(lay)
    # seams
    lay = cv.layer(); d = ImageDraw.Draw(lay)
    seam = (80, 160, 255) if not gold else (255, 200, 90)
    for X in range(-16, 17):
        d.line(cv.P([P(X, zs[0]), P(X, zs[-1])]), fill=seam + (90,), width=max(1, int(cv.S(1.2))))
    for z in zs:
        d.line(cv.P([P(-16, z), P(16, z)]), fill=seam + (70,), width=max(1, int(cv.S(1.2))))
    cv.add(lay.filter(ImageFilter.GaussianBlur(cv.S(2))), 1.2)
    cv.put(lay, .8)
    # fade floor into the distance
    fill_poly_grad(cv, [(0, horizon + 9), (W, horizon + 9), (W, horizon + 90), (0, horizon + 90)], (0, 0, 0, 170) if False else (10, 16, 32), (10, 16, 32), alpha=0)
    lay = cv.layer()
    band = vgrad((lay.width, int(cv.S(110))), (8, 14, 30, 220), (8, 14, 30, 0))
    lay.paste(band, (0, int(cv.S(horizon + 9)))); cv.put(lay)
    # ceiling light rig
    for k in range(-5, 6):
        lx = vx + k * 220
        light_beam(cv, lx, -20, lx + k * 60, horizon + 200, 30, 220, (170, 210, 255) if not gold else (255, 220, 140), strength=.16, blur=24)
        radial(cv, lx, 8, 50, (200, 230, 255) if not gold else (255, 230, 160), .6)
    if fire:
        radial(cv, vx, H + 80, 1000, (255, 90, 10), .5, squash=.35)
        embers(cv, 300, (0, H * .3, W, H), seed=seed)
    smoke(cv, seed=seed, color=(80, 90, 115), alpha=50)
    # vignette (edges only, keep centre bright)
    lay = cv.layer()
    yy, xx = np.mgrid[0:lay.height, 0:lay.width]
    dx = (xx / lay.width - .5) * 2; dy = (yy / lay.height - .5) * 2
    v = np.clip((np.sqrt(dx * dx * .5 + dy * dy) - .75) / .5, 0, 1)
    arr = np.zeros((lay.height, lay.width, 4), np.uint8); arr[..., 3] = (v * 190).astype(np.uint8)
    cv.put(Image.fromarray(arr, 'RGBA'))
