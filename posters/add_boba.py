import sys, numpy as np, random
from PIL import Image
from scipy.ndimage import gaussian_filter

src_path, out_path = sys.argv[1], sys.argv[2]
a = np.asarray(Image.open(src_path).convert('RGB')).astype(np.float32)


def sprite(cx, cy, r):
    """A real pearl from the photo as two grey maps: how dark it is, and where it glints."""
    R = r + 9
    patch = a[cy-R:cy+R, cx-R:cx+R]
    yy, xx = np.mgrid[-R:R, -R:R]; d = np.hypot(xx, yy)
    lum = patch.mean(-1)
    bg = np.median(lum[(d > r+3) & (d < R)])
    core = d < r - 4
    dark = np.clip(1 - lum / bg, 0, 1)
    dark /= np.percentile(dark[core], 90)                     # 1 = fully pearl-coloured
    edge = np.clip((r + 2 - d) / 6, 0, 1)
    glint = np.clip((lum - np.percentile(lum[core], 80) - 15) / 50, 0, 1) * np.clip((r - 6 - d) / 3, 0, 1)
    dark = np.where(glint > 0, np.maximum(dark, .85), dark)   # glints sit on top of the dark pearl
    return np.clip(dark, 0, 1) ** .55 * edge, glint


sprites = [sprite(440, 1358, 26), sprite(600, 1348, 24)]
# boba colour, sampled from the darkest part of the real pearls
_px = a[1345:1371, 428:452].reshape(-1, 3)
PEARL = np.median(_px[_px.mean(1) < 90], axis=0)

# only paint inside the cup: smooth feather at the inner walls and above the base rim
H, W = a.shape[:2]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
inside = np.clip((xx - 300) / 14, 0, 1) * np.clip((644 - xx) / 14, 0, 1) * np.clip((1430 - yy) / 6, 0, 1)


def xform(arr, nw, nh, angle, mirror):
    if mirror: arr = arr[:, ::-1]
    img = Image.fromarray(np.ascontiguousarray(arr, dtype=np.float32), mode='F').rotate(angle, Image.BICUBIC, fillcolor=0.0)
    return gaussian_filter(np.asarray(img.resize((nw, nh), Image.BICUBIC)), .6)


def stamp(dark, glint, cx, cy, sx, sy, strength, angle, mirror):
    h, w = dark.shape
    nw, nh = max(6, int(w*sx)), max(6, int(h*sy))
    D = np.clip(xform(dark, nw, nh, angle, mirror), 0, 1)
    G = np.clip(xform(glint, nw, nh, angle, mirror), 0, 1)
    y0, x0 = int(cy - nh/2), int(cx - nw/2)
    m = inside[y0:y0+nh, x0:x0+nw]
    k = (D * strength * m)[..., None]
    reg = a[y0:y0+nh, x0:x0+nw]
    reg[:] = reg * (1 - k) + PEARL * k
    reg += (G * m * strength)[..., None] * np.array([120, 110, 95])  # warm-white glint, as through the shake
    # soft key-light reflection, upper left (the photo's light comes from there)
    hy, hx = np.mgrid[0:nh, 0:nw].astype(np.float32)
    hl = np.exp(-(((hx - nw*.38)/(nw*.09))**2 + ((hy - nh*.36)/(nh*.07))**2))
    hl += .5 * np.exp(-(((hx - nw*.6)/(nw*.06))**2 + ((hy - nh*.32)/(nh*.05))**2))
    reg += (hl * m * strength * random.uniform(.6, 1))[..., None] * np.array([150, 120, 85])


existing = [(440, 1358), (357, 1398), (600, 1348), (517, 1402)]
CX, HALF = 467, 195
random.seed(11)
spots = []
for cy, xs in [(1342, [322, 398, 492, 548]),
               (1376, [310, 352, 396, 488, 538, 580, 626]),
               (1410, [318, 404, 452, 474, 566, 612])]:
    for x in xs:
        x += random.uniform(-7, 7); y = cy + random.uniform(-5, 5)
        if any(np.hypot(x-ex, y-ey) < 34 for ex, ey in existing):
            continue
        spots.append((x, y))
n = 0
for x, y in sorted(spots, key=lambda p: p[1]):          # back rows first
    dx = (x - CX) / HALF
    fore = np.sqrt(max(0, 1 - dx*dx))                    # cup curvature squeezes edge pearls
    if fore < .62: continue
    s = random.uniform(.84, 1.04)
    dark, glint = random.choice(sprites)
    stamp(dark, glint, x, y, s*fore, s, random.uniform(.9, .98) * (.8 + .2*fore),
          random.uniform(-30, 30), random.random() < .5)
    n += 1
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(out_path)
print(n, 'pearls added; pearl colour', PEARL.round())
