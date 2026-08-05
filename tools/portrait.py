"""Portrait -> 1-bit serpentine Floyd-Steinberg dot grid."""
import numpy as np
from PIL import Image, ImageOps, ImageEnhance, ImageFilter
from scipy import ndimage

GW, GH = 300, 340          # dot grid


# ------------------------------------------------------------ segmentation

def _border_connected(close):
    """Restrict a background-candidate mask to what touches the frame edge."""
    lab, n = ndimage.label(close)
    if not n:
        return np.zeros_like(close)
    ids = set(lab[0].tolist()) | set(lab[-1].tolist()) | \
          set(lab[:, 0].tolist()) | set(lab[:, -1].tolist())
    ids.discard(0)
    return np.isin(lab, list(ids)) if ids else np.zeros_like(close)


def subject_mask(img, tol=46.0, chroma_tol=17.0):
    """Background = the region colour-connected to the frame edge.

    Flood-filling inward from the border (rather than thresholding globally)
    keeps dark clothing from being eaten along with a dark backdrop, and the
    chroma gate separates navy cloth from neutral grey at equal luminance.
    chroma_tol is deliberately independent of tol: tying them together meant
    raising tol to cover the backdrop's vignette also widened the chroma gate
    until it swallowed the shirt.
    """
    rgb = np.asarray(img.convert("RGB"), float)
    H, W, _ = rgb.shape

    chroma = rgb.max(axis=2) - rgb.min(axis=2)

    # --- pass 1: flat colour model from a border ring, generous tolerance
    r = max(2, int(min(H, W) * 0.02))
    ring = np.concatenate([
        rgb[:r].reshape(-1, 3), rgb[-r:].reshape(-1, 3),
        rgb[:, :r].reshape(-1, 3), rgb[:, -r:].reshape(-1, 3)])
    bg0 = np.median(ring, axis=0)
    rough = _border_connected(
        (np.linalg.norm(rgb - bg0, axis=2) < tol) &
        (np.abs(chroma - (bg0.max() - bg0.min())) < chroma_tol))

    # --- pass 2: the backdrop is a vignette, not one flat colour, so fit a
    # smooth per-pixel estimate from the pass-1 pixels (normalised convolution
    # extrapolates it in under the subject) and re-threshold against that.
    if rough.mean() > 0.05:
        sig = min(H, W) * 0.09
        w = ndimage.gaussian_filter(rough.astype(float), sig)
        est = np.dstack([
            ndimage.gaussian_filter(rgb[:, :, c] * rough, sig) / np.maximum(w, 1e-6)
            for c in range(3)])
        bg_chroma = est.max(axis=2) - est.min(axis=2)
        back = _border_connected(
            (np.linalg.norm(rgb - est, axis=2) < tol * 0.62) &
            (np.abs(chroma - bg_chroma) < chroma_tol))
    else:
        back = rough

    subj = ~back
    # a shadowed cheek against a dark backdrop bites a notch out of the jaw;
    # closing across a span wider than the notch re-bridges it, and the median
    # pass takes the ripple out of the hair edge without rounding the silhouette
    k = max(5, int(min(H, W) * 0.018)) | 1
    subj = ndimage.binary_closing(subj, np.ones((k, k)))
    subj = ndimage.binary_fill_holes(subj)
    subj = ndimage.median_filter(subj, size=max(5, k // 2) | 1)
    subj = ndimage.binary_opening(subj, np.ones((3, 3)))
    subj = ndimage.binary_fill_holes(subj)
    # largest blob only
    lab, n = ndimage.label(subj)
    if n > 1:
        sizes = ndimage.sum(subj, lab, range(1, n + 1))
        subj = lab == (int(np.argmax(sizes)) + 1)
    return subj


def head_shoulders_box(subj, W, H):
    """Head + shoulders crop from the subject silhouette.

    Anchored on the crown with generous headroom and taken down to mid-torso,
    so the result is a portrait rather than an over-zoomed face.
    """
    ys, xs = np.nonzero(subj)
    if len(ys) == 0:
        return (0, 0, W, H)
    top = ys.min()

    # horizontal centre measured across the head band only, so a turned
    # shoulder does not drag the framing sideways
    head_band = subj[top:top + int((ys.max() - top) * 0.34)]
    hx = np.nonzero(head_band.any(axis=0))[0]
    cx = (hx.min() + hx.max()) / 2 if len(hx) else W / 2
    head_w = (hx.max() - hx.min()) if len(hx) else W * 0.4

    # frame height from head width -> head+shoulders, not a face crop
    ar = GW / GH
    box_h = head_w * 3.05
    box_w = box_h * ar
    # shrink to fit rather than letting the clamp below square the box off:
    # cropping off-aspect and resizing to the grid would stretch the face
    if box_h > H:
        box_h, box_w = H, H * ar
    if box_w > W:
        box_w, box_h = W, W / ar
    y0 = top - box_h * 0.13                 # headroom above the crown
    x0 = cx - box_w / 2

    x0 = min(max(x0, 0), W - box_w)
    y0 = min(max(y0, 0), H - box_h)
    return (int(round(x0)), int(round(y0)),
            int(round(x0 + box_w)), int(round(y0 + box_h)))


# ------------------------------------------------------------ dithering

def serpentine_fs(a):
    """1-bit Floyd-Steinberg with serpentine (boustrophedon) traversal.

    Serpentine order cancels the directional worm artefacts that plain
    left-to-right FS leaves in smooth gradients like a cheek or a backdrop.
    """
    a = a.astype(np.float32).copy()
    H, W = a.shape
    out = np.zeros((H, W), np.uint8)
    for y in range(H):
        rng = range(W) if y % 2 == 0 else range(W - 1, -1, -1)
        step = 1 if y % 2 == 0 else -1
        for x in rng:
            old = a[y, x]
            new = 255.0 if old >= 128 else 0.0
            out[y, x] = 1 if new > 0 else 0
            err = old - new
            xf, xb = x + step, x - step
            if 0 <= xf < W:
                a[y, xf] += err * 7 / 16
            if y + 1 < H:
                if 0 <= xb < W:
                    a[y + 1, xb] += err * 3 / 16
                a[y + 1, x] += err * 5 / 16
                if 0 <= xf < W:
                    a[y + 1, xf] += err * 1 / 16
    return out


def prepare(path, mode, keep_backdrop=False):
    """Return (dots, subject) boolean grids at GW x GH for 'dark' or 'light'.

    keep_backdrop applies to light mode only. The spec's "keep the background"
    assumes a light-backdrop source; against this dark studio backdrop it
    dithers to a near-solid slab, so by default the subject is composited onto
    the light panel instead and the dots draw only the dark parts of him.
    """
    raw = Image.open(path)
    W, H = raw.size

    # a cut-out source already carries a perfect matte in its alpha channel;
    # segmenting it again would only re-introduce ragged hair edges
    alpha = raw.getchannel("A") if raw.mode in ("RGBA", "LA") else None
    if alpha is not None and np.asarray(alpha).min() < 250:
        subj = np.asarray(alpha) > 127
        img = Image.new("RGB", (W, H), (255, 255, 255) if mode == "light" else (0, 0, 0))
        img.paste(raw.convert("RGB"), (0, 0), alpha)
    else:
        img = raw.convert("RGB")
        subj = subject_mask(img)

    box = head_shoulders_box(subj, W, H)

    if mode == "light" and not keep_backdrop:
        flat = Image.new("RGB", (W, H), (255, 255, 255))
        flat.paste(img, (0, 0), Image.fromarray((subj * 255).astype(np.uint8)))
        img = flat

    crop = img.crop(box).resize((GW, GH), Image.LANCZOS)
    sub_c = Image.fromarray((subj * 255).astype(np.uint8)).crop(box) \
                 .resize((GW, GH), Image.LANCZOS)
    sub_g = np.asarray(sub_c) > 127

    g = crop.convert("L")
    g = ImageOps.autocontrast(g, cutoff=1)
    g = g.filter(ImageFilter.UnsharpMask(radius=3, percent=140, threshold=2))
    g = ImageEnhance.Contrast(g).enhance(1.3)
    a = np.asarray(g, np.float32)

    if mode == "dark":
        # dots are the lit subject; background is segmented away entirely
        d = serpentine_fs(a)
        dots = (d > 0) & sub_g
    else:
        # background kept; dots are the dark parts of the photo
        d = serpentine_fs(255.0 - a)
        dots = d > 0
    return dots, sub_g
