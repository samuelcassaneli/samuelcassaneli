"""Build dark.svg / light.svg - animated terminal banner."""
import numpy as np
from xml.sax.saxutils import escape
from portrait import prepare, GW, GH
from logos import python_mask, glyph_mask, vercel_mask, sample_points, order_for_morph

SRC = "src/portrait_src.png"

W, H = 1180, 610
BAR = 42
LP_X, LP_Y, LP_W, LP_H = 26, 60, 444, 524          # left panel  (~38%)
RP_X, RP_Y, RP_W, RP_H = 486, 60, 668, 524         # right panel
PITCH = 1.3
PX, PY = 53, 106                                   # portrait origin
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace"

# timeline (seconds)
INTRO = 3.2
LOOP = 14.2
T_PORTRAIT, T_LOGO, T_TRANS = 3.0, 2.0, 1.3

THEME = {
    "dark":  dict(bg="#0A101F", panel="#0E1626", stroke="#1B2A44", portrait="#A78BFA",
                  chrome="#22D3EE", accent="#108981", text="#C7D6EC", dim="#5C7292",
                  pill_text="#E9FBF6", trav="#22D3EE"),
    "light": dict(bg="#F2F6FB", panel="#FFFFFF", stroke="#D3DFEC", portrait="#7C3AED",
                  chrome="#089182", accent="#108981", text="#22334D", dim="#7C90AB",
                  pill_text="#FFFFFF", trav="#089182"),
}

ROWS = [
    ("Subject",        "Samuel Cassaneli"),
    ("Role",           "IT Infrastructure Analyst · Python Backend Dev"),
    ("Origin",         "Jacareí, SP · Brazil"),
    ("Education",      "ADS (Estácio) · Matemática (UFF)"),
    ("Status",         "Building, Learning + Shipping"),
    ("ToolChain",      "VS Code, Git, Python, Bash, Vercel, Supabase"),
    ("Core.Lang",      "Python, JavaScript/TypeScript"),
    ("Core.Frontend",  "Next.js"),
    ("Core.Backend",   "Python (FastAPI/Flask)"),
    ("Core.Database",  "Supabase, PostgreSQL"),
    ("Core.Infra",     "Linux, Windows Server, Networking, WireGuard"),
    ("Grid.Mail",      "samuelcassaneli@proton.me"),
    ("Grid.Portfolio", "www.focsmart.com.br"),
    ("Grid.LinkedIn",  "/in/devsamuelcassaneli"),
    ("Grid.GitHub",    "@samuelcassaneli"),
    ("Grid.Instagram", "@samuelcassaneli"),
]

ADV = 0.60          # monospace advance / font-size


def adv(text, size):
    return round(len(text) * size * ADV, 1)


def locked(x, y, text, size, fill, weight=None, extra=""):
    """A text run pinned to an exact width.

    textLength + spacingAndGlyphs makes the row render identically whether or
    not the viewer resolves the intended monospace font, which is the whole
    point on GitHub where the font stack is not ours to control.
    """
    w = adv(text, size)
    wt = f' font-weight="{weight}"' if weight else ""
    return (f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}"'
            f'{wt} fill="{fill}" textLength="{w}" lengthAdjust="spacingAndGlyphs"'
            f'{extra}>{escape(text)}</text>')


# ---------------------------------------------------------------- dot runs

def runs_from(dots, rng, groups=60, bands=12, chunk=6):
    """Split the dot grid into `bands` drift bands x 5 interleaved subgroups.

    Runs of horizontally adjacent dots collapse into one path command, so the
    grid costs a few thousand path segments instead of 17k. Assigning whole
    chunks (not single pixels) to subgroups keeps those runs intact while the
    intro still resolves in scattered pieces rather than in visible stripes.
    """
    per_band = groups // bands
    out = [[] for _ in range(groups)]
    edges = np.linspace(0, GH, bands + 1).astype(int)
    for b in range(bands):
        for y in range(edges[b], edges[b + 1]):
            row = np.nonzero(dots[y])[0]
            if len(row) == 0:
                continue
            # maximal horizontal runs
            brk = np.nonzero(np.diff(row) != 1)[0]
            for seg in np.split(row, brk + 1):
                for i in range(0, len(seg), chunk):
                    piece = seg[i:i + chunk]
                    g = b * per_band + rng.integers(per_band)
                    out[g].append((int(piece[0]), y, len(piece)))
    return out, edges


def path_d(cells):
    return "".join(f"M{x} {y}h{n}v1h-{n}z" for x, y, n in cells)


# ---------------------------------------------------------------- travellers

def traveller_sets(n=900, seed=11):
    box = 200
    ox, oy = (GW - box) / 2, (GH - box) / 2
    sets = []
    for fn, sd in ((python_mask, 3), (glyph_mask, 5), (vercel_mask, 9)):
        p = order_for_morph(sample_points(fn(box, box), n, sd))
        sets.append(p + np.array([ox, oy]))
    return sets


# ---------------------------------------------------------------- assembly

def build(mode):
    c = THEME[mode]
    rng = np.random.default_rng(4242)
    dots, _ = prepare(SRC, mode)
    groups, edges = runs_from(dots, rng)
    py_p, gl_p, vc_p = traveller_sets()

    s = []
    s.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
             f'viewBox="0 0 {W} {H}" role="img" '
             f'aria-label="Samuel Cassaneli - IT Infrastructure Analyst and Python Backend Developer">')

    # ---- window chrome
    s.append(f'<rect width="{W}" height="{H}" rx="14" fill="{c["bg"]}"/>')
    s.append(f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="13.5" '
             f'fill="none" stroke="{c["stroke"]}"/>')
    s.append(f'<path d="M0 {BAR}H{W}" stroke="{c["stroke"]}"/>')
    for i, col in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
        s.append(f'<circle cx="{26+i*20}" cy="{BAR/2}" r="6" fill="{col}"/>')
    s.append(locked(100, BAR / 2 + 4.5, "profile.sh-live", 13, c["dim"]))

    # ---- left panel : VISUAL.MAP
    s.append(f'<rect x="{LP_X}" y="{LP_Y}" width="{LP_W}" height="{LP_H}" rx="10" '
             f'fill="{c["panel"]}" stroke="{c["stroke"]}"/>')
    s.append(locked(LP_X + 20, LP_Y + 28, "VISUAL.MAP", 13, c["chrome"], "600",
                    ' letter-spacing="1.6"'))

    # ---- portrait + travellers share one grid transform
    s.append(f'<g transform="translate({PX} {PY}) scale({PITCH})" '
             f'shape-rendering="crispEdges">')

    # portrait layer: loop opacity, begins after the intro completes
    s.append(f'<g fill="{c["portrait"]}">')
    s.append(f'<animate attributeName="opacity" begin="{INTRO}s" dur="{LOOP}s" '
             f'repeatCount="indefinite" calcMode="spline" '
             f'keyTimes="0;{T_PORTRAIT/LOOP:.4f};{(T_PORTRAIT+T_TRANS)/LOOP:.4f};'
             f'{(LOOP-T_TRANS)/LOOP:.4f};1" values="1;1;0;0;1" '
             f'keySplines="0 0 1 1;.4 0 .2 1;0 0 1 1;.4 0 .2 1"/>')

    per_band = 60 // 12
    order = rng.permutation(60)                      # interleaved intro order
    for b in range(12):
        # drift bands: slow, tiny, out of phase - parallax without a grid
        amp = round(0.7 + 0.9 * rng.random(), 2)
        dur = round(7.5 + 5.0 * rng.random(), 1)
        s.append(f'<g><animateTransform attributeName="transform" type="translate" '
                 f'dur="{dur}s" repeatCount="indefinite" calcMode="spline" '
                 f'keyTimes="0;0.25;0.5;0.75;1" '
                 f'values="0 0;{amp} 0;0 0;{-amp} 0;0 0" '
                 f'keySplines=".4 0 .6 1;.4 0 .6 1;.4 0 .6 1;.4 0 .6 1"/>')
        for k in range(per_band):
            gi = b * per_band + k
            cells = groups[gi]
            if not cells:
                continue
            begin = round(float(order[gi]) / 60.0 * 2.0, 2)   # staggered over ~2s
            s.append(f'<path opacity="0" d="{path_d(cells)}">'
                     f'<animate attributeName="opacity" from="0" to="1" '
                     f'begin="{begin}s" dur="1.2s" fill="freeze"/></path>')
        s.append('</g>')
    s.append('</g>')

    # traveller layer
    kt = [0, (T_PORTRAIT + T_TRANS) / LOOP, (T_PORTRAIT + T_TRANS + T_LOGO) / LOOP,
          (T_PORTRAIT + 2 * T_TRANS + T_LOGO) / LOOP,
          (T_PORTRAIT + 2 * T_TRANS + 2 * T_LOGO) / LOOP,
          (T_PORTRAIT + 3 * T_TRANS + 2 * T_LOGO) / LOOP,
          (T_PORTRAIT + 3 * T_TRANS + 3 * T_LOGO) / LOOP, 1]
    kt_s = ";".join(f"{v:.4f}" for v in kt)
    spl = ";".join([".4 0 .2 1"] * 7)
    s.append(f'<g fill="{c["trav"]}" opacity="0">')
    s.append(f'<animate attributeName="opacity" begin="{INTRO}s" dur="{LOOP}s" '
             f'repeatCount="indefinite" calcMode="spline" '
             f'keyTimes="0;{T_PORTRAIT/LOOP:.4f};{(T_PORTRAIT+T_TRANS)/LOOP:.4f};'
             f'{(LOOP-T_TRANS)/LOOP:.4f};1" values="0;0;1;1;0" '
             f'keySplines="0 0 1 1;.4 0 .2 1;0 0 1 1;.4 0 .2 1"/>')
    for i in range(len(py_p)):
        seq = [py_p[i], py_p[i], py_p[i], gl_p[i], gl_p[i], vc_p[i], vc_p[i], py_p[i]]
        vals = ";".join(f"{p[0]:.1f} {p[1]:.1f}" for p in seq)
        s.append(f'<rect width="2.6" height="2.6">'
                 f'<animateTransform attributeName="transform" type="translate" '
                 f'begin="{INTRO}s" dur="{LOOP}s" repeatCount="indefinite" '
                 f'calcMode="spline" keyTimes="{kt_s}" values="{vals}" '
                 f'keySplines="{spl}"/></rect>')
    s.append('</g>')
    s.append('</g>')

    # ---- right panel : SYSTEM.INFO
    s.append(f'<rect x="{RP_X}" y="{RP_Y}" width="{RP_W}" height="{RP_H}" rx="10" '
             f'fill="{c["panel"]}" stroke="{c["stroke"]}"/>')
    ix = RP_X + 22
    right = RP_X + RP_W - 22
    s.append(locked(ix, RP_Y + 32, "SYSTEM.INFO", 13, c["chrome"], "600",
                    ' letter-spacing="1.6"'))

    # LIVE badge (pulsing)
    bw = 62
    bx = right - bw
    s.append(f'<rect x="{bx}" y="{RP_Y+18}" width="{bw}" height="20" rx="10" '
             f'fill="#FF4D4D" opacity="0.14"/>')
    s.append(f'<circle cx="{bx+13}" cy="{RP_Y+28}" r="3.5" fill="#FF4D4D">'
             f'<animate attributeName="opacity" values="1;0.25;1" dur="1.4s" '
             f'repeatCount="indefinite" calcMode="spline" keyTimes="0;0.5;1" '
             f'keySplines=".4 0 .6 1;.4 0 .6 1"/></circle>')
    s.append(locked(bx + 23, RP_Y + 32, "LIVE", 12, "#FF4D4D", "700"))

    # handle pill
    handle = "@samuelcassaneli"
    pw = adv(handle, 14) + 26
    s.append(f'<rect x="{ix}" y="{RP_Y+50}" width="{pw}" height="28" rx="14" '
             f'fill="{c["accent"]}"/>')
    s.append(locked(ix + 13, RP_Y + 69, handle, 14, c["pill_text"], "600"))

    # rows with dotted leaders
    y = RP_Y + 116
    lab_w = adv("Grid.Portfolio", 14)
    for label, value in ROWS:
        vw = adv(value, 14)
        vx = right - vw
        s.append(locked(ix, y, label, 14, c["dim"]))
        s.append(locked(vx, y, value, 14, c["text"]))
        x1 = ix + adv(label, 14) + 10
        x2 = vx - 10
        if x2 > x1:
            s.append(f'<path d="M{x1} {y-4.5}H{x2}" stroke="{c["dim"]}" '
                     f'stroke-width="1.3" stroke-linecap="round" '
                     f'stroke-dasharray="0.1 5" opacity="0.55"/>')
        y += 23

    s.append('</svg>')
    return "".join(s)


if __name__ == "__main__":
    import os
    os.makedirs("out", exist_ok=True)
    for m in ("dark", "light"):
        svg = build(m)
        with open(f"out/{m}.svg", "w", encoding="utf-8") as f:
            f.write(svg)
        print(m, f"{len(svg)/1024:.0f} KB")
