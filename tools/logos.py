"""Rasterise the three logos to binary masks, then sample traveller point sets."""
import re
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from svgpath import parse_path

# ---------------------------------------------------------------- rasterising

def fill_evenodd(subpaths, W, H):
    """Scanline even-odd fill of a set of closed subpaths onto a WxH bool grid.

    Even-odd is what SVG uses for these logos, so the Python eyes and any other
    counters punch through as holes without special-casing them.
    """
    edges = []
    for sp in subpaths:
        n = len(sp)
        for i in range(n):
            x0, y0 = sp[i]
            x1, y1 = sp[(i + 1) % n]
            if y0 != y1:
                edges.append((x0, y0, x1, y1))
    if not edges:
        return np.zeros((H, W), bool)
    e = np.array(edges)                      # (E,4)
    x0, y0, x1, y1 = e[:, 0], e[:, 1], e[:, 2], e[:, 3]
    ylo = np.minimum(y0, y1)
    yhi = np.maximum(y0, y1)
    slope = (x1 - x0) / (y1 - y0)

    mask = np.zeros((H, W), bool)
    xs_idx = np.arange(W) + 0.5
    for row in range(H):
        yc = row + 0.5
        hit = (ylo <= yc) & (yhi > yc)
        if not hit.any():
            continue
        xi = np.sort(x0[hit] + (yc - y0[hit]) * slope[hit])
        # fill between successive pairs
        for a, b in zip(xi[0::2], xi[1::2]):
            mask[row] |= (xs_idx >= a) & (xs_idx < b)
    return mask


def python_mask(W, H):
    """Official Python logo geometry, traced from the upstream SVG paths."""
    d1 = ("M55.023-0.077c-25.971,0-26.25,10.081-26.25,12.156c0,3.148,0,12.594,0,12.594h26.75v3.781"
          "c0,0-27.852,0-37.375,0c-7.949,0-17.938,4.833-17.938,26.25c0,19.673,7.792,27.281,15.656,27.281"
          "c2.335,0,9.344,0,9.344,0s0-9.765,0-13.125c0-5.491,2.721-15.656,15.406-15.656c15.91,0,19.971,0,26.531,0"
          "c3.902,0,14.906-1.696,14.906-14.406c0-13.452,0-17.89,0-24.219C82.054,11.426,81.515-0.077,55.023-0.077z"
          "M40.273,8.392c2.662,0,4.813,2.15,4.813,4.813c0,2.661-2.151,4.813-4.813,4.813s-4.813-2.151-4.813-4.813"
          "C35.46,10.542,37.611,8.392,40.273,8.392z")
    d2 = ("M55.397,109.923c25.959,0,26.282-10.271,26.282-12.156c0-3.148,0-12.594,0-12.594H54.897v-3.781"
          "c0,0,28.032,0,37.375,0c8.009,0,17.938-4.954,17.938-26.25c0-23.322-10.538-27.281-15.656-27.281"
          "c-2.336,0-9.344,0-9.344,0s0,10.216,0,13.125c0,5.491-2.631,15.656-15.406,15.656c-15.91,0-19.476,0-26.532,0"
          "c-3.892,0-14.906,1.896-14.906,14.406c0,14.475,0,18.265,0,24.219C28.366,100.497,31.562,109.923,55.397,109.923z"
          "M70.148,101.454c-2.662,0-4.813-2.151-4.813-4.813s2.15-4.813,4.813-4.813c2.661,0,4.813,2.151,4.813,4.813"
          "S72.809,101.454,70.148,101.454z")
    # viewBox "0.21 -0.077 110 110"
    vb_x, vb_y, vb_w, vb_h = 0.21, -0.077, 110.0, 110.0
    s = min(W / vb_w, H / vb_h)
    ox = (W - vb_w * s) / 2
    oy = (H - vb_h * s) / 2

    def xf(sp):
        return [((px - vb_x) * s + ox, (py - vb_y) * s + oy) for px, py in sp]

    m = np.zeros((H, W), bool)
    for d in (d1, d2):
        m |= fill_evenodd([xf(sp) for sp in parse_path(d)], W, H)
    return m


def vercel_mask(W, H):
    """Official Vercel triangle: viewBox 0 0 1155 1000, M577.3 0L1154.7 1000H0L577.3 0z"""
    vb_w, vb_h = 1155.0, 1000.0
    s = min(W / vb_w, H / vb_h) * 0.94
    ox = (W - vb_w * s) / 2
    oy = (H - vb_h * s) / 2
    sp = [((px) * s + ox, (py) * s + oy)
          for px, py in [(577.3, 0), (1154.7, 1000), (0, 1000)]]
    return fill_evenodd([sp], W, H)


def glyph_mask(W, H):
    """`</>` traced from the DejaVu Sans Mono Bold outlines, not hand-drawn."""
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
    # oversample then downsample for clean coverage
    S = 4
    size = 10
    # grow the point size until the glyph run fills the box width
    while True:
        f = ImageFont.truetype(font_path, size * S)
        bb = f.getbbox("</>")
        if bb[2] - bb[0] >= W * S * 0.92 or size > 400:
            break
        size += 2
    f = ImageFont.truetype(font_path, size * S)
    img = Image.new("L", (W * S, H * S), 0)
    d = ImageDraw.Draw(img)
    bb = f.getbbox("</>")
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text(((W * S - tw) / 2 - bb[0], (H * S - th) / 2 - bb[1]), "</>", font=f, fill=255)
    img = img.resize((W, H), Image.LANCZOS)
    return np.array(img) > 110


# ---------------------------------------------------------------- sampling

def sample_points(mask, n, seed, jitter=0.45):
    """Pick ~n well-spread points inside a mask via jittered-grid dart throwing.

    jitter < 1 keeps the samples near a lattice. Fully random placement buries
    a logo's negative space -- the Python eye-holes, the gap between the two
    snakes -- in sampling noise, and the shape stops reading at 900 dots.
    Rows are offset half a cell for a hex-ish packing.
    """
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        raise ValueError("empty mask")
    # jittered grid whose cell area matches the mask area / n
    cell = max(1.0, np.sqrt(len(xs) / n))
    H, W = mask.shape
    pts = []
    gy = int(np.ceil(H / cell))
    gx = int(np.ceil(W / cell))
    for j in range(gy):
        for i in range(gx):
            for _ in range(6):                      # a few darts per cell
                jx = 0.5 + (rng.random() - 0.5) * jitter
                jy = 0.5 + (rng.random() - 0.5) * jitter
                px = (i + jx + (0.5 if j % 2 else 0.0)) * cell
                py = (j + jy) * cell
                ix, iy = int(px), int(py)
                if 0 <= ix < W and 0 <= iy < H and mask[iy, ix]:
                    pts.append((px, py))
                    break
    pts = np.array(pts, float)
    # trim / pad to exactly n
    if len(pts) > n:
        pts = pts[rng.choice(len(pts), n, replace=False)]
    elif len(pts) < n:
        extra = []
        while len(pts) + len(extra) < n:
            px, py = rng.random() * W, rng.random() * H
            if mask[int(py), int(px)]:
                extra.append((px, py))
        pts = np.vstack([pts, np.array(extra, float)]) if extra else pts
    return pts


def order_for_morph(pts):
    """Stable ordering so travellers keep their relative arrangement between
    shapes: sort by angle around the centroid, then radius. Two different
    shapes ordered this way map onto each other with little crossing."""
    c = pts.mean(axis=0)
    v = pts - c
    ang = np.arctan2(v[:, 1], v[:, 0])
    rad = np.hypot(v[:, 0], v[:, 1])
    rad = rad / (rad.max() + 1e-9)
    key = np.lexsort((rad, np.round(ang * 24).astype(int)))
    return pts[key]
