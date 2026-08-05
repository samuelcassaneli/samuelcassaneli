"""Minimal SVG path parser + flattener -> polygons (list of point lists)."""
import re

NUM = re.compile(r'[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?')
CMD = re.compile(r'([MmZzLlHhVvCcSsQqTtAa])')


def _tokenize(d):
    parts = CMD.split(d)
    out = []
    i = 1
    while i < len(parts):
        cmd = parts[i]
        args = [float(x) for x in NUM.findall(parts[i + 1])]
        out.append((cmd, args))
        i += 2
    return out


def _cubic(p0, p1, p2, p3, n=24):
    pts = []
    for i in range(1, n + 1):
        t = i / n
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def _quad(p0, p1, p2, n=20):
    pts = []
    for i in range(1, n + 1):
        t = i / n
        mt = 1 - t
        x = mt**2 * p0[0] + 2 * mt * t * p1[0] + t**2 * p2[0]
        y = mt**2 * p0[1] + 2 * mt * t * p1[1] + t**2 * p2[1]
        pts.append((x, y))
    return pts


def parse_path(d):
    """Return list of subpaths, each a list of (x, y) points."""
    subs, cur = [], []
    x = y = sx = sy = 0.0
    prev_c2 = None   # reflection point for S
    prev_q1 = None   # reflection point for T
    last_cmd = ''

    for cmd, a in _tokenize(d):
        rel = cmd.islower()
        c = cmd.upper()

        if c == 'M':
            for j in range(0, len(a) - 1, 2):
                nx, ny = a[j], a[j + 1]
                if rel:
                    nx, ny = x + nx, y + ny
                if j == 0:
                    if len(cur) > 1:
                        subs.append(cur)
                    cur = [(nx, ny)]
                    sx, sy = nx, ny
                else:
                    cur.append((nx, ny))
                x, y = nx, ny
            prev_c2 = prev_q1 = None

        elif c == 'L':
            for j in range(0, len(a) - 1, 2):
                nx, ny = a[j], a[j + 1]
                if rel:
                    nx, ny = x + nx, y + ny
                cur.append((nx, ny)); x, y = nx, ny
            prev_c2 = prev_q1 = None

        elif c == 'H':
            for v in a:
                nx = x + v if rel else v
                cur.append((nx, y)); x = nx
            prev_c2 = prev_q1 = None

        elif c == 'V':
            for v in a:
                ny = y + v if rel else v
                cur.append((x, ny)); y = ny
            prev_c2 = prev_q1 = None

        elif c == 'C':
            for j in range(0, len(a) - 5, 6):
                p1 = (a[j], a[j + 1]); p2 = (a[j + 2], a[j + 3]); p3 = (a[j + 4], a[j + 5])
                if rel:
                    p1 = (x + p1[0], y + p1[1]); p2 = (x + p2[0], y + p2[1]); p3 = (x + p3[0], y + p3[1])
                cur += _cubic((x, y), p1, p2, p3)
                prev_c2 = p2; x, y = p3
            prev_q1 = None

        elif c == 'S':
            for j in range(0, len(a) - 3, 4):
                p2 = (a[j], a[j + 1]); p3 = (a[j + 2], a[j + 3])
                if rel:
                    p2 = (x + p2[0], y + p2[1]); p3 = (x + p3[0], y + p3[1])
                if prev_c2 is not None and last_cmd in 'CS':
                    p1 = (2 * x - prev_c2[0], 2 * y - prev_c2[1])
                else:
                    p1 = (x, y)
                cur += _cubic((x, y), p1, p2, p3)
                prev_c2 = p2; x, y = p3
            prev_q1 = None

        elif c == 'Q':
            for j in range(0, len(a) - 3, 4):
                p1 = (a[j], a[j + 1]); p2 = (a[j + 2], a[j + 3])
                if rel:
                    p1 = (x + p1[0], y + p1[1]); p2 = (x + p2[0], y + p2[1])
                cur += _quad((x, y), p1, p2)
                prev_q1 = p1; x, y = p2
            prev_c2 = None

        elif c == 'T':
            for j in range(0, len(a) - 1, 2):
                p2 = (a[j], a[j + 1])
                if rel:
                    p2 = (x + p2[0], y + p2[1])
                if prev_q1 is not None and last_cmd in 'QT':
                    p1 = (2 * x - prev_q1[0], 2 * y - prev_q1[1])
                else:
                    p1 = (x, y)
                cur += _quad((x, y), p1, p2)
                prev_q1 = p1; x, y = p2
            prev_c2 = None

        elif c == 'Z':
            if len(cur) > 1:
                cur.append((sx, sy))
                subs.append(cur)
            cur = [(sx, sy)]
            x, y = sx, sy
            prev_c2 = prev_q1 = None

        last_cmd = c

    if len(cur) > 1:
        subs.append(cur)
    return subs
