"""Forges every picture in Cold Slab from nothing: iron, bone, ruby glass and stone.
Run it to make the pictures again. Needs numpy, scipy and Pillow."""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ni
S = 2
rng = np.random.default_rng(7)

def unit(*v):
    v = np.array(v, float); return v / np.linalg.norm(v)

def noise(h, w, s, wrap=False):
    n = ni.gaussian_filter(rng.standard_normal((h, w)), s, mode='wrap' if wrap else 'reflect')
    return n / (n.std() + 1e-9)

IRON = [(5, 4, 5), (30, 23, 21), (84, 62, 46), (176, 134, 94), (255, 226, 186)]
BONE = [(10, 6, 5), (52, 38, 31), (124, 98, 78), (196, 168, 138), (255, 240, 214)]

class Work:
    """A height map being built up, in points."""
    def __init__(self, w, h):
        self.W, self.H = int(w * S), int(h * S)
        self.z = np.full((self.H, self.W), -1.0)
        self.y, self.x = np.mgrid[0:self.H, 0:self.W] / S
    def dome(self, d, r, lift=0.0, flat=0.0):
        """Raises everything within `r` of distance field `d` as a rounded ridge."""
        t = np.clip(1 - d / r, 0, 1)
        k = np.clip(t / (1 - flat + 1e-6), 0, 1)
        z = np.sqrt(np.clip(1 - (1 - k) ** 2, 0, 1)) * r * (1 - flat * .5) + lift
        self.z = np.where(d < r, np.maximum(self.z, z), self.z)
    def path(self, pts, r0, r1, lift=0.0, power=1.0, n=90):
        """A tapering limb along a smooth curve through `pts`."""
        p = np.array(pts, float)
        t = np.linspace(0, 1, len(p)); u = np.linspace(0, 1, n)
        if len(p) > 2:
            from scipy.interpolate import CubicSpline
            q = CubicSpline(t, p)(u)
        else: q = p[0] + (p[1] - p[0]) * u[:, None]
        for (x, y), k in zip(q, u):
            r = r0 + (r1 - r0) * k ** power
            a, b = int(max((y - r - 1) * S, 0)), int(min((y + r + 1) * S + 1, self.H))
            c, d = int(max((x - r - 1) * S, 0)), int(min((x + r + 1) * S + 1, self.W))
            if a >= b or c >= d: continue
            dd = np.hypot(self.x[a:b, c:d] - x, self.y[a:b, c:d] - y)
            z = np.sqrt(np.clip(r * r - dd ** 2, 0, None)) + lift
            v = self.z[a:b, c:d]; v[:] = np.where(dd < r, np.maximum(v, z), v)
    def ball(self, x, y, r, lift=0.0, sx=1.0, sy=1.0):
        self.dome(np.hypot((self.x - x) / sx, (self.y - y) / sy), r, lift)
    def rope(self, x0, y0, x1, y1, r, pitch, lift=0.0):
        L = np.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L
        a = (self.x - x0) * ux + (self.y - y0) * uy; b = -(self.x - x0) * uy + (self.y - y0) * ux
        inside = (np.abs(b) < r) & (a >= 0) & (a <= L)
        z = np.sqrt(np.clip(r * r - b * b, 0, None)) * (.72 + .28 * np.sin((a + b * .9) * 2 * np.pi / pitch)) + lift
        self.z = np.where(inside, np.maximum(self.z, z), self.z)
    def bar(self, d, half, lift, bevel):
        z = np.clip((half - d) / bevel, 0, 1) * bevel + lift
        self.z = np.where(d < half, np.maximum(self.z, z), self.z)
    def lit(self, ramp=IRON, rough=.35, glow=None, shine=1.0):
        on = self.z >= 0
        a = ni.gaussian_filter(on.astype(float), .45)
        z = np.where(on, self.z, 0) * S
        z = ni.gaussian_filter(z, .55) + noise(*z.shape, 1.1) * rough * .22 + noise(*z.shape, 5) * rough * .5
        gy, gx = np.gradient(z)
        n = np.dstack([-gx, -gy, np.full_like(gx, .85)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
        key = np.clip(n @ unit(-.55, -.75, .62), 0, 1); fill = np.clip(n @ unit(.8, .35, .4), 0, 1)
        sp = np.clip(n @ unit(-.35, -.62, 1.0), 0, 1) ** 26 * shine
        occ = np.clip(ni.gaussian_filter(np.where(on, 1., 0.), 5) * 1.5 - .4, .25, 1)
        v = (.04 + key ** 1.5 * .55 + sp * .62 + noise(*z.shape, 3) * .025) * occ
        v = np.clip(v, 0, 1); r = np.array(ramp, float); xs = [0, .16, .42, .74, 1]
        c = np.dstack([np.interp(v, xs, r[:, i]) for i in range(3)])
        c += (fill ** 3)[..., None] * np.array([120, 16, 12.]) * .55       # red light from the glass
        if glow is not None: c += glow
        return np.dstack([np.clip(c, 0, 255), np.clip(a * 1.15, 0, 1) * 255])

def over(base, top, x=0, y=0):
    x, y = int(x * S), int(y * S); h, w = top.shape[:2]
    b = base[y:y + h, x:x + w]; t = top[:b.shape[0], :b.shape[1]]
    ta, ba = t[..., 3:] / 255, b[..., 3:] / 255; oa = ta + ba * (1 - ta)
    b[..., :3] = np.where(oa > 0, (t[..., :3] * ta + b[..., :3] * ba * (1 - ta)) / np.maximum(oa, 1e-6), 0); b[..., 3:] = oa * 255
    return base

def shadow(img, blur=5, dy=3, a=.8):
    s = np.zeros_like(img); s[..., 3] = ni.shift(ni.gaussian_filter(img[..., 3], blur * S), (dy * S, 0)) * a
    return over(s, img)

def ruby(w, h, lit=1.0, seam=True):
    """Dark red glass with liquid moving in it, brightest at the bottom."""
    H, W = int(h * S), int(w * S); y = np.linspace(0, 1, H)[:, None]; x = np.linspace(-1, 1, W)[None]
    swirl = noise(H, W, (5 * S, 22 * S)) * .5 + noise(H, W, (2 * S, 9 * S)) * .25
    v = (.16 + .75 * np.clip(y + swirl * .12, 0, 1) ** 2.2) * (1 - .35 * x ** 2) + swirl * .05
    v = np.clip(v * lit, 0, 1); c = np.dstack([np.interp(v, [0, .3, .65, 1], q) for q in [(12, 74, 150, 226), (1, 3, 8, 34), (3, 7, 12, 26)]])
    top = np.exp(-((y - .09) / .035) ** 2) * (1 - x ** 2) * .5 * lit
    c += top[..., None] * np.array([255, 150, 140]) * .5
    return np.dstack([np.clip(c, 0, 255), np.full((H, W), 255.)])

def gem(r):
    g = Work(r * 2 + 8, r * 2 + 8); c = r + 4
    d = np.hypot(g.x - c, g.y - c)
    ring = Work(r * 2 + 8, r * 2 + 8); ring.dome(np.abs(d - r), 1.9, 1)
    v = np.clip(.25 + .75 * ((g.y - c) / r * .5 + .5) ** 2, 0, 1); inside = np.clip((r - d) * S, 0, 1)
    col = np.dstack([40 + 200 * v, 2 + 22 * v, 6 + 18 * v])
    hi = np.exp(-(((g.x - c + r * .3) / (r * .28)) ** 2 + ((g.y - c + r * .42) / (r * .17)) ** 2))
    col += hi[..., None] * np.array([255, 205, 195])
    return over(np.dstack([np.clip(col, 0, 255), inside * 255]), ring.lit())

def box(g, x0, y0, x1, y1, cut=0.0):
    """Distance inward from the edge of a rectangle with cut corners."""
    d = np.minimum(np.minimum(g.x - x0, x1 - g.x), np.minimum(g.y - y0, y1 - g.y))
    if cut:
        for cx, cy, sx, sy in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
            d = np.minimum(d, ((g.x - cx) * sx + (g.y - cy) * sy - cut) / 1.414)
    return d

OUT = {}
def save(name, img):
    img = np.clip(img, 0, 255).astype(np.uint8); img[img[..., 3] == 0] = 0
    Image.fromarray(img).save(name + '.png', optimize=True); OUT[name] = img.shape

def ground():
    w, h = 1680, 1050; W, H = w, h                        # one pixel a point: it is soft anyway
    v = noise(H, W, 60) * .5 + noise(H, W, 14) * .3 + noise(H, W, 2) * .18
    base = np.clip(13 + v * 2.6, 3, 40)
    n = 95; p = np.column_stack([rng.uniform(0, W, n), rng.uniform(0, H, n)])
    from scipy.spatial import cKDTree
    yy, xx = np.mgrid[0:H, 0:W].astype(float); xx += noise(H, W, 9) * 7; yy += noise(H, W, 9) * 7
    d, _ = cKDTree(p).query(np.column_stack([xx.ravel(), yy.ravel()]), k=2)
    e = (d[:, 1] - d[:, 0]).reshape(H, W)
    some = np.clip(noise(H, W, 70) * .8 + .15, 0, 1)
    crack = np.exp(-(e / 1.5) ** 2) * some
    ember = np.exp(-(e / 20) ** 2) * np.clip(noise(H, W, 90) - .25, 0, 1.4)
    c = np.dstack([base * .98, base * .86, base * .9]) * (1 - crack * .85)[..., None]
    c += ember[..., None] * np.array([46, 3, 5.])
    save('ground', np.dstack([c, np.full((H, W), 255.)]))

def spine():
    """The sides of the window: a backbone, one vertebra every 20 points."""
    h = 1080; g = Work(34, h)
    for i in range(h // 20 + 1):
        y = i * 20 + 10
        g.ball(17, y, 6.6, 2, 1, 1.2); g.ball(17, y - 6, 7.4, 1, 1.12, .5); g.ball(17, y + 6, 7.4, 1, 1.12, .5)
        g.path([(17, y - 1), (9, y + 1), (3, y + 7)], 3.2, .4, 2); g.path([(17, y - 1), (25, y + 1), (31, y + 7)], 3.2, .4, 2)
        g.path([(17, y - 4), (17, y + 9)], 2.4, .7, 6.5)
    img = shadow(g.lit(BONE, .5), 3, 2); save('spine', img)

def rail():
    g = Work(2000, 24); w = 2000
    for y, r in [(5, 2.2), (19, 2.2)]: g.dome(np.abs(g.y - y), r, 1)
    g.bar(np.abs(g.y - 12), 5.5, 0, 1.5); g.rope(0, 12, w, 12, 3.4, 8, 2)
    save('rail', shadow(g.lit(), 3, 2))

def corner():
    g = Work(150, 150); c = 30
    g.ball(c, c, 13, 2); 
    for a in np.linspace(0, 2 * np.pi, 12, endpoint=False): g.path([(c + 11 * np.cos(a), c + 11 * np.sin(a)), (c + 25 * np.cos(a + .25), c + 25 * np.sin(a + .25))], 3, .2, 1)
    for k, (ln, b) in enumerate([(112, 12), (84, 26), (56, 34)]):
        g.path([(c + 8, c + 4), (c + ln * .5, c + b * .35), (c + ln, c + b * (.2 + k * .5))], 4.6 - k * .7, .25, 3 - k)
        g.path([(c + 4, c + 8), (c + b * .35, c + ln * .5), (c + b * (.2 + k * .5), c + ln)], 4.6 - k * .7, .25, 3 - k)
        for t in (.35, .6): 
            g.path([(c + ln * t, c + b * .35), (c + ln * t + 9, c + b * .35 - 11)], 1.8, .15, 1); g.path([(c + b * .35, c + ln * t), (c + b * .35 - 11, c + ln * t + 9)], 1.8, .15, 1)
    img = shadow(g.lit(), 4, 3); over(img, gem(8), c - 12, c - 12); save('corner', img)
    save('corner_r', img[:, ::-1]); save('corner_b', img[::-1]); save('corner_br', img[::-1, ::-1])

def crest():
    w, h = 520, 160; g = Work(w, h); m = w / 2; py = 92
    for s in (-1, 1):
        for k in range(5):                                  # ribs, opening upward behind the plate
            x = 40 + k * 26
            g.path([(m + s * 26, py - 26 + k * 4), (m + s * (x + 18), py - 58 + k * 9), (m + s * (x + 44), py - 30 + k * 9)], 4.2 - k * .3, .4, 1)
        g.path([(m + s * 110, py), (m + s * 180, py - 7), (m + s * 252, py + 2)], 6, .3, 2); g.path([(m + s * 120, py + 6), (m + s * 170, py + 16), (m + s * 214, py + 30)], 3.6, .2, 1)
        for t in (150, 178, 206): g.path([(m + s * t, py - 5), (m + s * (t + 8), py - 18)], 2, .15, 1)
    base = shadow(g.lit(), 4, 3)
    p = Work(w, h); d = box(p, m - 128, py - 25, m + 128, py + 27, 14)
    p.dome(np.abs(d - 3.5), 4, 2); p.z = np.where((d > 5) & (d < 7), .5, p.z)
    glass = np.zeros_like(base); r = ruby(256, 52, .62); glass[int((py - 25) * S):int((py + 27) * S), int((m - 128) * S):int((m + 128) * S)] = r
    glass[..., 3] = np.clip((d - 3) * S, 0, 1) * 255
    over(base, glass); over(base, p.lit())
    t = Image.new('L', (w * S, h * S)); f = ImageFont.truetype('fonts/GrenzeGotisch.ttf', 40 * S); f.set_variation_by_axes([640])
    ImageDraw.Draw(t).text((m * S, (py + 0) * S), 'Cold Slab', font=f, fill=255, anchor='mm')
    t = np.asarray(t).astype(float); ink = np.zeros_like(base); ink[..., :3] = (250, 232, 212); ink[..., 3] = t
    sh = np.zeros_like(base); sh[..., 3] = ni.gaussian_filter(t, 2 * S) * 1.1; over(base, np.clip(sh, 0, 255)); over(base, ink)
    k = skull(78); over(base, k, m - 39, 0); save('crest', base)
    for s in (-1, 1): pass

CARVED = {}
def carve():
    """A skull, 1000 pixels tall, carved as one height map."""
    if 'skull' in CARVED: return CARVED['skull']
    N = 1000; Y, X0 = np.mgrid[0:N, 0:N] / 10.0; X = X0 - 50; A = np.abs(X)
    # Half-width of the outline from the crown to the chin.
    prof = np.interp(Y, [3, 5, 9, 15, 24, 34, 43, 49, 54, 60, 65, 70, 76, 84, 91, 95, 96.5], [0, 13, 22, 29.5, 34.5, 35.5, 33.5, 31.5, 33, 32.5, 27, 21.5, 20.5, 19.5, 16, 10, 0])
    prof = ni.gaussian_filter1d(prof, 14, axis=0); m = (A < prof) & (Y > 3) & (Y < 96.5)
    d = ni.distance_transform_edt(m) / 10.0
    z = np.sqrt(np.clip(1 - (1 - np.clip(d / 27, 0, 1)) ** 2, 0, 1)) * 25
    def bump(x, y, sx, sy, h, rot=0.0):
        c, q = np.cos(rot), np.sin(rot); u = (A - x) * c + (Y - y) * q; w = -(A - x) * q + (Y - y) * c
        return h * np.exp(-(u / sx) ** 2 - (w / sy) ** 2)
    z += bump(14, 38.5, 13, 3.8, 6.5, .22)                 # brow, angled down to the nose
    z += bump(26, 58, 10, 4.2, 7.5, -.38)                  # cheekbones
    z -= bump(32, 41, 5, 10, 7)                            # temples
    z -= bump(19, 71, 6.5, 8, 9)                           # hollow under the cheek
    z += bump(0, 72, 14, 9, 5)                             # the bone that holds the teeth
    z += bump(8, 91, 9, 5, 3)
    z += bump(0, 47, 3.2, 8, 3)                            # bridge of the nose
    sock = np.hypot((A - 15.2) / (11.2 + (Y - 48) * .10), (Y - 48.5 - (A - 15) * -.20) / 9.4)
    nose = np.hypot(A / np.clip(.8 + (Y - 57) * .52, .6, 6.2), np.clip(np.abs(Y - 62) / 7.4, 0, 9)); nose = np.maximum(nose, 1.2 - np.hypot(X / 1.5, (Y - 69) / 5.5))
    for hole, deep in ((sock, 26), (nose, 17)): z -= deep * (1 / (1 + np.exp(np.clip((hole - .93) / .05, -40, 40))))
    # Two rows of teeth.
    for y0, y1, wide, row in ((74.5, 81.2, 4.5, 0), (82.0, 88.0, 4.1, 1)):
        u = (X / wide + .5 * row) - np.round(X / wide + .5 * row); t = np.clip(1 - (np.abs(u) / .47) ** 4, 0, 1) * np.clip(1 - (np.abs(Y - (y0 + y1) / 2) / ((y1 - y0) / 2)) ** 4, 0, 1)
        inside = 1 / (1 + np.exp((A - 17.5) / .4)); band = (Y > y0 - .6) & (Y < y1 + .6)
        z = np.where(band, z * (1 - inside) + inside * (z - 4.5 + 6.5 * np.sqrt(t)), z)
    crack = np.abs(X - 9 - ni.gaussian_filter1d(rng.standard_normal(N), 9)[:, None] * 16 - (Y - 8) * .32); z -= 2.6 * np.exp(-(crack / .32) ** 2) * ((Y > 6) & (Y < 31))
    z = ni.gaussian_filter(z, 3.2) + noise(N, N, 7) * .10 + noise(N, N, 28) * .32
    gy, gx = np.gradient(z * 10); n = np.dstack([-gx, -gy, np.full_like(gx, 1.0)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    key = np.clip(n @ unit(-.5, -.75, .8), 0, 1); sp = np.clip(n @ unit(-.35, -.6, 1.1), 0, 1) ** 24; under = np.clip(n @ unit(.35, .85, .45), 0, 1) ** 2
    occ = np.clip(1 - (ni.gaussian_filter(z, 45) - z) / 13, .06, 1.05)
    v = np.clip((.05 + key ** 1.45 * .60 + sp * .30 + noise(N, N, 16) * .02) * occ, 0, 1)
    ramp = [(6, 3, 3), (44, 28, 22), (120, 92, 72), (204, 176, 146), (255, 244, 222)]
    c = np.dstack([np.interp(v, [0, .16, .42, .74, 1], [q[i] for q in ramp]) for i in range(3)]) + (under * occ)[..., None] * np.array([64, 7, 7.])
    c *= (1 - .93 / (1 + np.exp(np.clip((sock - .86) / .07, -40, 40))))[..., None]
    glow = np.exp(-(np.hypot((A - 14.6) / 3.7, (Y - 50) / 3.3)) ** 2) + .16 * np.exp(-(np.hypot((A - 14.6) / 9.5, (Y - 50) / 8.4)) ** 2)
    c += glow[..., None] * np.array([255, 24, 16.]) + (np.exp(-(np.hypot(A - 14.6, Y - 50) / 1.7) ** 2))[..., None] * np.array([60, 170, 130.])
    CARVED['skull'] = np.dstack([np.clip(c, 0, 255), np.clip(ni.gaussian_filter(m.astype(float), 1.6), 0, 1) * 255]); return CARVED['skull']

def skull(n):
    img = Image.fromarray(carve().astype(np.uint8)).resize((n * S, n * S), Image.Resampling.LANCZOS)
    return shadow(np.asarray(img).astype(float), n / 24, n / 28)

DW, DH = 236, 132
def drawer(name, state):
    w, h = DW + 12, DH + 14; base = np.zeros((h * S, w * S, 4)); g = Work(w, h); d = box(g, 6, 4, 6 + DW, 4 + DH, 9)
    H, W = h * S, w * S
    face = np.zeros_like(base)
    v = 17 + noise(H, W, (1.2, 40)) * 1.6 + noise(H, W, 12) * 2.2 + 12 * (1 - g.y / h)
    if state == 'empty': v *= .55
    face[..., :3] = np.dstack([v, v * .87, v * .87]); face[..., 3] = np.clip(d * S, 0, 1) * 255
    over(base, face)
    if state == 'on':
        r = ruby(DW, DH, 1.0); f = np.zeros_like(base); f[4 * S:(4 + DH) * S, 6 * S:(6 + DW) * S] = r; f[..., 3] = np.clip((d - 3) * S, 0, 1) * 255; over(base, f)
    g.dome(np.abs(d - 3), 3.1, 1.5); g.dome(np.abs(d - 9), .9, .4)
    for x in (18, w - 18):
        for y in (16, h - 22): g.ball(x, y, 2.6, 1.5)
    if state != 'empty':
        for sx in (-1, 1):
            for sy in (-1, 1):
                cx, cy = w / 2 + sx * (DW / 2 - 4), 4 + DH / 2 + sy * (DH / 2 - 4)
                g.path([(cx, cy), (cx - sx * 14, cy - sy * 1), (cx - sx * 30, cy - sy * 7)], 3, .2, 2); g.path([(cx, cy), (cx - sx * 1, cy - sy * 12), (cx - sx * 7, cy - sy * 24)], 3, .2, 2)
    cx, cy = w / 2, h - 36                                   # a ring to pull
    g.path([(cx - 34, cy - 4), (cx + 34, cy - 4)], 3.4, 3.4, 2); g.ball(cx - 34, cy - 4, 5, 2); g.ball(cx + 34, cy - 4, 5, 2)
    rr = np.hypot((g.x - cx) / 1.7, g.y - cy - 2); g.dome(np.abs(rr - 10), 2.2, 4)
    m = g.lit(IRON if state != 'empty' else [tuple(c * .42 for c in q) for q in IRON]); over(base, m)
    if state == 'on':
        gl = np.exp(-(np.clip(-d, 0, None) / 3.2) ** 2) * (d < 0); f = np.zeros_like(base); f[..., :3] = (230, 24, 22); f[..., 3] = gl * 150; base = over(f, base)
    else: base = shadow(base, 3, 2, .7)
    save(name, base)

def panel():
    w = 410
    for name, h in [('panel_top', 96), ('panel_mid', 900), ('panel_foot', 60)]:
        g = Work(w, h); base = np.zeros((h * S, w * S, 4)); y0, y1 = {'panel_top': (26, 999), 'panel_mid': (-99, 1999), 'panel_foot': (-99, 50)}[name]
        d = box(g, 10, y0, w - 10, y1, 0)
        n = noise(h * S, w * S, 20) * 1.1 + noise(h * S, w * S, 2) * .5; f = np.zeros_like(base); v = 8 + n
        f[..., :3] = np.dstack([v * 1.1, v * .72, v * .8]); f[..., 3] = np.clip(d * S, 0, 1) * 244; over(base, f)
        g.dome(np.abs(d - 2), 2.6, 1.5); g.dome(np.abs(d - 7), .8, .4)
        m = w / 2
        def horns(y, up):
            for s in (-1, 1):
                x = m + s * (w / 2 - 12)
                g.path([(x, y), (x - s * 26, y + up * 3), (x - s * 58, y - up * 4)], 4, .2, 2); g.path([(x, y), (x + s * 1, y - up * 9), (x + s * 9, y - up * 18)], 3, .2, 2); g.path([(x, y), (x - s * 2, y + up * 24), (x + s * 3, y + up * 48)], 3.6, .2, 2)
        if name == 'panel_top':
            horns(28, 1)
            for s in (-1, 1):
                for k in range(3): g.path([(m, 27), (m + s * (20 + k * 14), 22 - k * 2), (m + s * (36 + k * 20), 12 + k * 7)], 3.2, .2, 2)
            g.path([(m, 27), (m, 5)], 3.4, .2, 2)
        if name == 'panel_foot': horns(48, -1)
        img = over(base, g.lit())
        if name == 'panel_top': over(img, gem(5.5), m - 9.5, 27 - 9.5)
        save(name, img)

def rule():
    g = Work(330, 18); m = 165
    for s in (-1, 1):
        g.path([(m + s * 164, 9), (m + s * 60, 9)], .35, 1.0, 1); g.path([(m + s * 62, 9), (m + s * 48, 9)], 2.4, .2, 1)
        for u in (-1, 1): g.path([(m + s * 72, 9), (m + s * 64, 9 + u * 2), (m + s * 57, 9 + u * 6.5)], 1.6, .2, 1)
    save('rule', g.lit())

def button(name, w, lit):
    h = 44; g = Work(w, h); d = box(g, 9, 4, w - 9, h - 4, 6); base = np.zeros((h * S, w * S, 4))
    f = np.zeros_like(base); r = ruby(w - 18, h - 8, lit) if lit else np.dstack([np.full((int((h - 8) * S), int((w - 18) * S)), c) for c in (17., 13., 14., 255.)])
    f[4 * S:(h - 4) * S, 9 * S:(w - 9) * S] = r; f[..., 3] = np.clip((d - 1) * S, 0, 1) * 255; over(base, f)
    g.dome(np.abs(d - 2), 2.4, 1.5)
    for s in (-1, 1):
        x = w / 2 + s * (w / 2 - 9); g.path([(x - s * 4, h / 2 - 12), (x + s * 3, h / 2), (x - s * 4, h / 2 + 12)], 2.4, 2.4, 2); g.path([(x + s * 1, h / 2), (x + s * 8, h / 2)], 3, .2, 2)
    save(name, over(base, g.lit()))

def leak(n, count, edge, seam):
    """Blood from the seam under a drawer. Long runs keep to the edges, clear of the tags below."""
    w, h = DW, 150; H, W = h * S, w * S; y, x = np.mgrid[0:H, 0:W] / S
    line = seam + ni.gaussian_filter1d(rng.standard_normal(W), 10 * S) * 26
    f = 1 / (1 + np.exp(np.clip((y - line) / .5, -40, 40)))
    runs = [(26 + (i + .5 + rng.uniform(-.35, .35)) * (w - 52) / count, 6 + 21 * rng.random() ** 2, rng.uniform(1.2, 2.9)) for i in range(count)]
    for i in range(edge):
        for s in (0, 1): runs.append(((3.5 + i * 4.2) if s else w - 3.5 - i * 4.2, rng.uniform(50, 142), rng.uniform(1.5, 2.3)))
    for cx, L, r in runs:
        dx = np.abs(x - cx - np.sin(y / 23 + cx) * .5); t = np.clip(y / L, 0, 1)
        b = r * (1.35 - .8 * t ** .5) + r * 1.9 * np.exp(-np.clip(y - seam * .6, 0, None) / 3.6)
        f = np.maximum(f, (y < L) / (1 + np.exp(np.clip((dx - b) / .27, -40, 40)))); f = np.maximum(f, 1 / (1 + np.exp(np.clip((np.hypot(x - cx, (y - L + r) * .8) - r * 1.15) / .27, -40, 40))))
    f = ni.gaussian_filter(f, .8); d = ni.distance_transform_edt(np.pad(f > .5, ((20, 0), (0, 0)), mode='edge'))[20:]
    t = np.clip(d / (4.5 * S), 0, 1); z = ni.gaussian_filter(np.sqrt(1 - (1 - t) ** 2) * 4.5 * S, 1.6)
    gy, gx = np.gradient(z); nn = np.dstack([-gx, -gy, np.full_like(gx, 1.1)]); nn /= np.linalg.norm(nn, axis=2, keepdims=True)
    k = np.clip(nn @ unit(-.45, -.7, .75) * 1.2 - .2, 0, 1)[..., None]; sp = np.clip(nn @ unit(-.4, -.6, 1.1), 0, 1) ** 60
    c = np.array([26, 0, 3.]) + k * np.array([134, 6, 12.]) + (sp * t)[..., None] * np.array([255, 170, 160.]) * .7
    save(f'leak{n}', shadow(np.dstack([np.clip(c, 0, 255), np.clip((f - .4) / .2, 0, 1) * 255]), 2, 2, .6))

def frost():
    """Rime over a drawer: thick at the edges, thinning to feathers, clear where the words go."""
    w, h = DW + 12, DH + 14; g = Work(w, h); d = box(g, 6, 4, 6 + DW, 4 + DH, 9); H, W = h * S, w * S
    c = Work(w, h)
    for _ in range(150):                                     # feathers growing in from the edge
        side = rng.integers(4); u = rng.uniform(0, 1); L = rng.uniform(8, 30) * (1.25 if side == 2 else .8)
        x, y, a = [(8 + u * (DW - 4), 6, np.pi / 2), (8, 6 + u * (DH - 4), 0), (8 + u * (DW - 4), 2 + DH, -np.pi / 2), (4 + DW, 6 + u * (DH - 4), np.pi)][side]
        a += rng.normal(0, .5); ex, ey = x + np.cos(a) * L, y + np.sin(a) * L
        c.path([(x, y), (ex, ey)], .8, .15, 1, n=40)
        for k in np.arange(.15, .95, .13):
            for s in (-1, 1):
                l = L * .34 * (1 - k); px, py = x + (ex - x) * k, y + (ey - y) * k
                c.path([(px, py), (px + np.cos(a + s * .95) * l, py + np.sin(a + s * .95) * l)], .5, .1, .6, n=14)
    feather = ni.gaussian_filter((c.z >= 0).astype(float), .55)
    rime = np.clip(np.exp(-np.clip(d, 0, None) / 6.5) * (1.05 + noise(H, W, 5) * .3 + noise(H, W, 1.3) * .2), 0, 1)
    a = np.clip(np.maximum(rime * .8, feather * .75) + np.exp(-np.clip(d, 0, None) / 26) * .03, 0, .92) * np.clip(d * S, 0, 1)
    words = np.clip((g.x - 14) / 9, 0, 1) * np.clip((g.y - 9) / 8, 0, 1) * np.clip((92 - g.y) / 14, 0, 1) * np.clip((w - 24 - g.x) / 14, 0, 1)
    a *= 1 - .9 * words
    v = np.clip(.72 + noise(H, W, 1.2) * .1 + noise(H, W, 7) * .06, 0, 1)
    save('frost', np.dstack([150 + 95 * v, 168 + 80 * v, 178 + 76 * v, a * 255]))

def ice(n, count, longest):
    """Blood that froze on its way down."""
    w, h = 236, 150; g = Work(w, h)
    for i in range(count):
        x = 14 + (i + rng.uniform(.2, .8)) * (w - 28) / count; L = longest * rng.uniform(.35, 1); r = rng.uniform(2.6, 5.2) * (.7 + .3 * L / longest)
        lean = rng.normal(0, .8)
        g.path([(x, 0), (x + lean, L)], r, .2, 1, .75); g.path([(x, 0), (x + lean * .3, L * .3)], r * 1.9, r * .7, 1, .6)
    g.path([(9, 0), (w - 9, 0)], 2.6, 2.6, 1)               # where it ran along the edge
    ramp = [(24, 0, 4), (92, 4, 12), (168, 16, 26), (232, 92, 92), (255, 240, 240)]
    img = g.lit(ramp, .12, shine=1.7); img[..., 3] *= .95
    save(f'ice{n}', shadow(img, 2, 2, .6))

def pool():
    """The floor: blood with light under it. Its two ends meet, so it can repeat."""
    w, h = 1000, 84; H, W = h * S, w * S; y = np.arange(H)[:, None] / S
    top = 16 + noise(1, W, (0, 60 * S), True) * 3.6 + noise(1, W, (0, 17 * S), True) * 1.2
    d = y - top; a = np.clip(d * S + .5, 0, 1); k = np.clip(d / (h - 16), 0, 1)
    sw = noise(H, W, (4 * S, 40 * S), True) * .16 + noise(H, W, (2 * S, 14 * S), True) * .09
    v = np.clip(.26 + .42 * np.exp(-((k - .55) / .3) ** 2) + sw - .25 * k, 0, 1)
    c = np.dstack([np.interp(v, [0, .3, .65, 1], q) for q in [(9, 58, 118, 176), (1, 2, 5, 14), (3, 6, 9, 16)]])
    c += (np.exp(-((d - 1.6) / 1.1) ** 2) * .5 + np.exp(-((d - 5) / 3) ** 2) * .16)[..., None] * np.array([255, 70, 66.])
    mist = np.exp(-(np.clip(-d, 0, None) / 6) ** 2) * (d < 0) * 95
    save('pool', np.dstack([np.clip(np.where(a[..., None] > 0, c, [150, 8, 10]), 0, 255), np.maximum(a * 255, mist)]))

def icon():
    """The app icon, 1024 pixels: the skull on lit glass, in an iron frame."""
    n = 512; g = Work(n, n); x0, x1, r = 50, n - 50, 92
    q = np.maximum(np.hypot(np.maximum(np.abs(g.x - n / 2) - (n / 2 - 50 - r), 0), np.maximum(np.abs(g.y - n / 2) - (n / 2 - 50 - r), 0)), 0)
    d = r - q; d = np.where((np.abs(g.x - n / 2) <= n / 2 - 50 - r) & (np.abs(g.y - n / 2) <= n / 2 - 50 - r), 99, d)
    base = np.zeros((n * S, n * S, 4)); f = ruby(n, n, 1.0); f[..., 3] = np.clip(d * S, 0, 1) * 255
    rr = np.hypot(g.x - n / 2, g.y - n * .52); f[..., :3] = f[..., :3] * (.30 + .8 * np.exp(-(rr / 190) ** 2))[..., None]; over(base, f)
    g.dome(np.abs(d - 9), 10, 3); g.dome(np.abs(d - 25), 2.4, 1)
    for a in range(4):
        c, s = np.cos(a * np.pi / 2), np.sin(a * np.pi / 2)
        def at(px, py): return (n / 2 + px * c - py * s, n / 2 + px * s + py * c)
        for u in (-1, 1): g.path([at(172, 172), at(172 - (18 if u > 0 else 88), 172 - (88 if u > 0 else 18)), at(172 - (8 if u > 0 else 140), 172 - (140 if u > 0 else 8))], 9, .6, 3)
        g.path([at(196, 0), at(176, 0), at(150, 0)], 9, .6, 4)
    over(base, g.lit()); over(base, skull(322), n / 2 - 161, n / 2 - 158)
    save('icon', shadow(base, 9, 6, .55))

if __name__ == '__main__':
    for f in (ground, spine, rail, corner, crest, panel, rule, pool, icon): f()
    for n, s in (('drawer', 'full'), ('drawer_on', 'on'), ('drawer_empty', 'empty')): drawer(n, s)
    button('button_red', 176, .85); button('button_red_on', 176, 1.25); button('button', 150, 0)
    for n, a in enumerate([(6, 0, 1.8), (9, 1, 3), (12, 2, 4.4), (15, 3, 6)]): leak(n + 1, *a)
    frost(); ice(1, 7, 34); ice(2, 12, 62)
    print({k: v[1::-1] for k, v in OUT.items()})
