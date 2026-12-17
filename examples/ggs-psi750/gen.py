#!/usr/bin/env python3
"""Usage: python3 gen.py > ggs_psi750.forma   (needs `cargo build --release`; set FORMA= to override)

Generate a Forma-Pipe script for the 'GGS / PSI-750' inflatable gadget.

Outlines are traced from the reference image in display pixels (1932 px),
converted to model units: X = (px-966)/100, Y = (966-py)/100 (1 unit = 1 cm).
Everything is built lying in XY with depth along Z (front face = +Z), then the
assembled model is stood up with rot(90,0,0) so the reference view is "Front".
"""
import math

S = 100.0
def P(px, py):
    return ((px - 966) / S, (966 - py) / S)

def Pc(cx, cy):
    """Point from the 700x700 trigger crop (orig offset x=760, y=1060)."""
    return P((cx + 760) / 1.035, (cy + 1060) / 1.035)

def f2(pts):
    return "[" + ", ".join(f"({x:.3f},{y:.3f})" for x, y in pts) + "]"

def f3(pts):
    return "[" + ", ".join(f"({x:.3f},{y:.3f},{z:.3f})" for x, y, z in pts) + "]"

def catmull(pts, n=4, closed=True):
    out, m = [], len(pts)
    for i in (range(m) if closed else range(m - 1)):
        p0 = pts[(i - 1) % m] if (closed or i > 0) else pts[i]
        p1, p2 = pts[i], pts[(i + 1) % m]
        p3 = pts[(i + 2) % m] if (closed or i + 2 < m) else p2
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2*p1[j] + (-p0[j]+p2[j])*t
                                    + (2*p0[j]-5*p1[j]+4*p2[j]-p3[j])*t*t
                                    + (-p0[j]+3*p1[j]-3*p2[j]+p3[j])*t**3) for j in range(2)))
    if not closed:
        out.append(pts[-1])
    return out

def rounded_rect(cx, cy, w, h, r, ang_deg, n=6):
    a = math.radians(ang_deg); ca, sa = math.cos(a), math.sin(a)
    pts = []
    for qx, qy, a0 in [(w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)]:
        for k in range(n + 1):
            t = math.radians(a0 + 90*k/n)
            x, y = qx + r*math.cos(t), qy + r*math.sin(t)
            pts.append((cx + x*ca - y*sa, cy + x*sa + y*ca))
    return pts

def ccw(pts):
    a = sum(pts[i][0]*pts[(i+1) % len(pts)][1] - pts[(i+1) % len(pts)][0]*pts[i][1] for i in range(len(pts)))
    return pts if a > 0 else pts[::-1]

# ------------------------------------------------------------ stroke font
def arc(cx, cy, rx, ry, a0, a1, n=None):
    n = n or max(4, int(abs(a1 - a0) / 15))
    return [(cx + rx*math.cos(math.radians(a0 + (a1-a0)*k/n)),
             cy + ry*math.sin(math.radians(a0 + (a1-a0)*k/n))) for k in range(n + 1)]

# glyph: (width, [(polyline, closed), ...]) in cap-height units
GLYPHS = {
    'G': (0.66, [(arc(0.33, 0.5, 0.33, 0.5, 42, 360) + [(0.36, 0.5)], False)]),
    'S': (0.6, [(arc(0.3, 0.75, 0.29, 0.25, 15, 270) + arc(0.3, 0.25, 0.3, 0.25, 90, -165)[1:], False)]),
    '-': (0.4, [([(0.0, 0.5), (0.4, 0.5)], False)]),
    '2': (0.6, [(arc(0.3, 0.7, 0.3, 0.3, 165, -40) + [(0.0, 0.0), (0.62, 0.0)], False)]),
    'C': (0.62, [(arc(0.33, 0.5, 0.33, 0.5, 45, 315), False)]),
    'M': (0.7, [([(0, 0), (0, 1), (0.35, 0.42), (0.7, 1), (0.7, 0)], False)]),
    'K': (0.6, [([(0, 0), (0, 1)], False), ([(0.6, 1), (0.03, 0.47), (0.62, 0)], False)]),
    'O': (0.66, [(arc(0.33, 0.5, 0.33, 0.5, 0, 360, 28)[:-1], True)]),
    'Π': (0.6, [([(0, 0), (0, 1), (0.6, 1), (0.6, 0)], False)]),
    'A': (0.66, [([(0, 0), (0.33, 1), (0.66, 0)], False), ([(0.12, 0.36), (0.54, 0.36)], False)]),
    'T': (0.64, [([(0, 1), (0.64, 1)], False), ([(0.32, 1), (0.32, 0)], False)]),
    'P': (0.55, [([(0, 0), (0, 1), (0.3, 1)] + arc(0.3, 0.75, 0.25, 0.25, 90, -90)[1:] + [(0.0, 0.5)], False)]),
    'I': (0.0, [([(0, 0), (0, 1)], False)]),
    '7': (0.6, [([(0, 1), (0.6, 1), (0.18, 0)], False)]),
    '5': (0.6, [([(0.58, 1), (0.06, 1), (0.03, 0.6)] + arc(0.3, 0.32, 0.3, 0.32, 128, -150), False)]),
    '0': (0.6, [(arc(0.3, 0.5, 0.3, 0.5, 0, 360, 28)[:-1], True)]),
}

def text_strokes(text, h, cx, cy, ang, z, wscale=1.0, gap=0.35, space=0.5):
    """Lay out text centered at (cx,cy), rotated ang deg; returns [(pts3d, closed)]."""
    layout, x = [], 0.0
    for ch in text:
        if ch == ' ':
            x += space; continue
        w, strokes = GLYPHS[ch]
        for pts, closed in strokes:
            layout.append((round_corners([(x + px*wscale, py) for px, py in pts], 0.12, closed), closed))
        x += w*wscale + gap
    total = x - gap
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    out = []
    for pts, closed in layout:
        q = []
        for px, py in pts:
            lx, ly = (px - total/2)*h, (py - 0.5)*h
            q.append((cx + lx*ca - ly*sa, cy + lx*sa + ly*ca, z))
        out.append((q, closed))
    return out

def tubes_expr(strokes, r, segs=10):
    parts = []
    for pts, closed in strokes:
        c = ", closed=true" if closed else ""
        parts.append(f"tube({f3(pts)}, r={r}, segs={segs}{c})")
    return parts

import os, subprocess, sys
FORMA = os.environ.get("FORMA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "target", "release", "forma"))

def resample(pts, n):
    m = len(pts); cum = [0.0]
    for i in range(m):
        a, b = pts[i], pts[(i+1) % m]
        cum.append(cum[-1] + math.hypot(b[0]-a[0], b[1]-a[1]))
    tot, out, j = cum[-1], [], 0
    for k in range(n):
        s = tot*k/n
        while cum[j+1] < s:
            j += 1
        t = (s - cum[j]) / max(cum[j+1] - cum[j], 1e-12)
        a, b = pts[j], pts[(j+1) % m]
        out.append((a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t))
    return out

def smooth_closed(pts, it=2, lam=0.5):
    for _ in range(it):
        m = len(pts)
        pts = [(pts[i][0] + lam*((pts[i-1][0] + pts[(i+1) % m][0])/2 - pts[i][0]),
                pts[i][1] + lam*((pts[i-1][1] + pts[(i+1) % m][1])/2 - pts[i][1])) for i in range(m)]
    return pts

def inward_normals(pts):
    m, out = len(pts), []
    for i in range(m):
        a, b = pts[i-1], pts[(i+1) % m]
        tx, ty = b[0]-a[0], b[1]-a[1]; l = math.hypot(tx, ty) or 1
        out.append((-ty/l, tx/l))  # CCW polygon -> left normal points inward
    return out

def half_widths(pts, nrm):
    m, hw = len(pts), []
    for i in range(m):
        px, py = pts[i]; nx, ny = nrm[i]; best = 1e9
        for j in range(m):
            if j in (i, (i-1) % m):
                continue
            ax, ay = pts[j]; bx, by = pts[(j+1) % m]
            ex, ey = bx-ax, by-ay
            den = nx*ey - ny*ex
            if abs(den) < 1e-12:
                continue
            t = ((ax-px)*ey - (ay-py)*ex) / den
            u = ((ax-px)*ny - (ay-py)*nx) / den
            if t > 1e-6 and -1e-9 <= u <= 1+1e-9:
                best = min(best, t)
        hw.append(best/2)
    return hw

def _seg_x(a, b, c, d):
    def o(p, q, r): return (q[0]-p[0])*(r[1]-p[1]) - (q[1]-p[1])*(r[0]-p[0])
    d1, d2, d3, d4 = o(a, b, c), o(a, b, d), o(c, d, a), o(c, d, b)
    if d1*d2 < 0 and d3*d4 < 0:
        t = d3 / (d3 - d4)
        return (a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t)
    return None

def remove_loops(sec):
    """Cut swallowtail loops out of an inset polygon so it stays simple."""
    changed = True
    while changed:
        changed = False
        m = len(sec)
        for i in range(m):
            for j in range(i + 2, m):
                if i == 0 and j == m - 1:
                    continue
                X = _seg_x(sec[i], sec[(i+1) % m], sec[j], sec[(j+1) % m])
                if X is None:
                    continue
                if (j - i) <= m - (j - i):
                    sec = sec[:i+1] + [X] + sec[j+1:]
                else:
                    sec = [X] + sec[i+1:j+1]
                changed = True
                break
            if changed:
                break
    return sec

def pillow_loft(outline, H, R, n=128, steps=(-90, -72, -54, -36, -18, 0, 18, 36, 54, 72, 90)):
    base = ccw(resample(outline, n))
    nrm = inward_normals(base)
    hw = half_widths(base, nrm)
    secs = []
    for th in steps:
        t = math.radians(th)
        d = R*(1 - math.cos(t)); z = H*math.sin(t)
        sec = [(p[0] + nv[0]*min(d, 0.8*w), p[1] + nv[1]*min(d, 0.8*w)) for p, nv, w in zip(base, nrm, hw)]
        secs.append((z, remove_loops(smooth_closed(sec, 2))))
    return "loft([" + ", ".join(f"({z:.4f}, {f2(s)})" for z, s in secs) + f"], segs={n})"

L = []
LOG = []
def run_ok(lines):
    r = subprocess.run([FORMA, "eval", "--strict", "-"], input="\n".join(lines), capture_output=True, text=True)
    return r.returncode == 0 and r.stdout.startswith("OK"), (r.stdout + r.stderr).strip().splitlines()[0:1]

def emit(s=""):
    L.append(s)

def step(label, variants):
    """Append the first variant that keeps the scene strictly watertight."""
    for i, v in enumerate(variants):
        ok, msg = run_ok(L + [v])
        if ok:
            L.append(v)
            if i:
                LOG.append(f"{label}: variant {i}")
            return True
    LOG.append(f"{label}: SKIPPED ({msg})")
    return False

def round_corners(pts, d, closed=False):
    if closed or len(pts) < 3:
        return pts
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = pts[i-1], pts[i], pts[i+1]
        a = (p1[0]-p0[0], p1[1]-p0[1]); b = (p2[0]-p1[0], p2[1]-p1[1])
        la, lb = math.hypot(*a), math.hypot(*b)
        if la < 1e-9 or lb < 1e-9:
            continue
        cosang = (a[0]*b[0] + a[1]*b[1]) / (la*lb)
        if cosang > 0.94:
            out.append(p1); continue
        dd = min(d, la/2.2, lb/2.2)
        s = (p1[0]-a[0]/la*dd, p1[1]-a[1]/la*dd); e = (p1[0]+b[0]/lb*dd, p1[1]+b[1]/lb*dd)
        for k in range(5):
            t = k/4
            out.append(((1-t)**2*s[0] + 2*(1-t)*t*p1[0] + t*t*e[0], (1-t)**2*s[1] + 2*(1-t)*t*p1[1] + t*t*e[1]))
    out.append(pts[-1])
    return out

def label_part(name, strokes, r, z0, label, tail=""):
    """Union of tube strokes as its own part; each stroke validated with jitter fallbacks."""
    for n, (pts, closed) in enumerate(strokes):
        variants = []
        for dz, segs in [(0, 8), (-0.004, 10), (0.003, 12), (-0.008, 8)]:
            q = [(x, y, z0 + dz) for x, y, _ in pts]
            c = ", closed=true" if closed else ""
            t = f"tube({f3(q)}, r={r}, segs={segs}{c})"
            variants.append(f"{name} = {t}{tail}" if n == 0 else f"{name} = {name} | add({t}{tail})")
        step(f"{label}[{n}]", variants)

def stroke_steps(target, op, strokes, r, z0, label, tail=""):
    """One validated boolean step per stroke, with depth/segment jitter fallbacks."""
    for n, (pts, closed) in enumerate(strokes):
        variants = []
        for dz, segs in [(0, 8), (-0.006, 10), (0.004, 12), (-0.012, 8), (0.008, 10), (-0.018, 12)]:
            q = [(x, y, z0 + dz) for x, y, _ in pts]
            c = ", closed=true" if closed else ""
            variants.append(f"{target} = {target} | {op}(tube({f3(q)}, r={r}, segs={segs}{c}){tail})")
        step(f"{label}[{n}]", variants)

PSI_Z = 0.95 - 0.012
T = 0.36  # frame half-thickness (frame is 0.72 cm thick)

# ------------------------------------------------------------ frame body
frame_px = [
    (318, 412), (360, 405), (478, 405), (478, 500), (440, 502), (418, 520),
    (416, 700), (420, 765), (450, 790), (560, 795), (620, 815), (690, 800),
    (760, 768), (850, 778), (950, 815), (1040, 870), (1120, 935), (1210, 972),
    (1300, 968), (1390, 925), (1460, 850), (1510, 760), (1535, 680), (1548, 648),
    (1575, 638), (1665, 638), (1690, 660), (1693, 820), (1692, 1000),
    (1650, 1045), (1540, 1085), (1505, 1120),
    (1530, 1300), (1560, 1480), (1572, 1600), (1555, 1648), (1420, 1668),
    (1250, 1700), (1180, 1700), (1160, 1670), (1155, 1560), (1148, 1480),
    (1200, 1360), (1210, 1250), (1160, 1160), (1060, 1120), (940, 1080),
    (880, 1052), (700, 1050), (612, 1060),
    (605, 1100), (605, 1365), (585, 1400), (340, 1530), (290, 1532),
    (262, 1518), (250, 1490),
    (248, 790), (256, 755), (300, 712), (305, 690), (305, 440),
]
emit(f"frame = extrude2d({f2(ccw([P(*p) for p in frame_px]))}, {-T}, {T})")
emit("  | bevel(outer_rim, 0.12, segs=3)")
emit('  | mat("cast_alu", color=(0.82, 0.82, 0.80), metallic=0.3, roughness=0.85)')

DARK = '| mat("engrave_dark", color=(0.10, 0.10, 0.11), metallic=0.2, roughness=0.6)'

# Finger grooves across the grip, front and back
gx = P(1365, 0)[0]
for y in [P(0, 1500)[1], P(0, 1582)[1]]:
    for s in (1, -1):
        step(f"groove{y:.2f}{s}", [f"frame = frame | cut(cyl(0.3, 5.0, segs={sg}, axis=x, at=({gx:.3f},{y:.3f},{s*(T + 0.2 + dz):.3f})))"
                                   for sg, dz in [(28, 0), (30, 0.007), (26, -0.006)]])

# Screw counterbores
scr = [P(411, 816), P(411, 1391)]
for i, (x, y) in enumerate(scr):
    step(f"cbore{i}", [f"frame = frame | cut(cyl(0.31, 0.3, segs={sg}, at=({x:.3f},{y:.3f},{T + 0.1 + dz:.3f})))"
                       for sg, dz in [(28, 0), (30, 0.004), (26, -0.006)]])

# Engraved chevron + 7-dot vent pattern
chev = ccw([P(998, 980), P(986, 902), P(1020, 942), P(1080, 928)])
step("chevron", [f"frame = frame | cut(extrude2d({f2(chev)}, {T - 0.07 + dz:.3f}, {T + 0.2:.3f}) {DARK})" for dz in (0, 0.006, -0.008)])
dc = P(962, 856)
dots = [(dc[0], dc[1])] + [(dc[0] + 0.3*math.cos(math.radians(30 + 60*k)), dc[1] + 0.3*math.sin(math.radians(30 + 60*k))) for k in range(6)]
step("vents", [f"frame = frame | cut(cyl(0.065, 0.16, segs={sg}, at={f3([(x, y, T + dz) for x, y in dots])}) {DARK})"
               for sg, dz in [(12, 0), (10, 0.005), (14, -0.007)]])

# Engraved "GGS" (reads bottom->top, letter tops to the left)
label_part("lbl_ggs", text_strokes("GGS", 1.12, *P(425, 1095), 90, 0, gap=0.28), 0.085, T - 0.072, "GGS", " " + DARK)
# Raised lettering
label_part("lbl_s2", text_strokes("S-2 CM", 0.42, *P(762, 962), -1.5, 0, gap=0.5, space=0.6), 0.05, T - 0.012, "S-2CM", " | mat(\"cast_alu\", color=(0.82, 0.82, 0.80), metallic=0.3, roughness=0.85)")
label_part("lbl_kom", text_strokes("KOMΠAKT", 0.52, *P(1462, 1108), 29, 0, gap=0.42), 0.055, T - 0.012, "KOMPAKT", " | mat(\"cast_alu\", color=(0.82, 0.82, 0.80), metallic=0.3, roughness=0.85)")

# ------------------------------------------------------------ screws (torx)
star = []
for k in range(12):
    rr = 0.11 if k % 2 == 0 else 0.065
    a = math.radians(30*k)
    star.append((rr*math.cos(a), rr*math.sin(a)))
for i, (x, y) in enumerate(scr):
    emit(f"screw{i} = cyl(0.24, 0.24, segs=28, at=({x:.3f},{y:.3f},{T - 0.17:.3f})) | bevel(top_rim, 0.04, segs=2)")
    emit(f"  | cut(extrude2d({f2([(x+sx, y+sy) for sx, sy in star])}, {T - 0.12:.3f}, {T + 0.2:.3f}))")
    emit('  | mat("black_oxide", color=(0.04, 0.04, 0.05), metallic=0.6, roughness=0.35)')

# ------------------------------------------------------------ bladder
blad_px = [
    (470, 412), (560, 395), (650, 385), (740, 350), (810, 300), (870, 250),
    (878, 180), (900, 140), (1000, 150), (1100, 140), (1200, 150), (1320, 135),
    (1440, 140), (1510, 125), (1522, 160), (1497, 260), (1502, 380), (1497, 520),
    (1502, 680), (1492, 780), (1455, 870), (1380, 928), (1290, 958), (1210, 954),
    (1120, 912), (1035, 848), (950, 793), (860, 758), (765, 746), (690, 778),
    (620, 790), (597, 768), (592, 650), (587, 560), (560, 518), (470, 498),
]
BH = 0.95
emit(f"bladder = {pillow_loft(catmull([P(*p) for p in blad_px], n=4), BH, 0.9)}")
emit('  | mat("pearl_vinyl", color=(0.88, 0.82, 0.64), metallic=0.0, roughness=0.28)')
SILVER = '| mat("silver_ink", color=(0.93, 0.93, 0.95), metallic=0.8, roughness=0.2)'
label_part("lbl_psi", text_strokes("PSI-750", 1.38, *P(1130, 437), 0, 0, wscale=0.62, gap=0.2), 0.03, PSI_Z, "PSI-750", " " + SILVER)

# ------------------------------------------------------------ knurled valve nut (blue)
nx, ny0 = P(475, 0)[0], P(0, 510)[1]
emit("nut = cyl(0.31, 1.25, segs=48, axis=y)")
emit("  | add(cyl(0.035, 1.17, segs=8, axis=y) | radial(24, r=0.31, axis=y))")
emit(f"  | move({nx:.3f}, {ny0 + 0.625:.3f}, 0)")
emit('  | mat("blue_anodized", color=(0.10, 0.42, 0.95), metallic=0.4, roughness=0.35)')

# ------------------------------------------------------------ trigger guard plate + trigger
pc = P(1042, 1283)
hc = P(1024, 1285)
emit(f"plate = extrude2d({f2(ccw(rounded_rect(pc[0], pc[1], 4.4, 4.5, 0.7, 28, n=7)))}, {-T - 0.06:.3f}, {T + 0.22:.3f})")
emit("  | bevel(outer_rim, 0.08, segs=2)")
emit(f"  | cut(cyl(1.47, 2.0, segs=56, at=({hc[0]:.3f},{hc[1]:.3f},0)))")
emit('  | mat("cast_alu_dark", color=(0.52, 0.53, 0.54), metallic=0.3, roughness=0.85)')
trig = [Pc(*p) for p in [(190, 105), (300, 88), (420, 140), (490, 225), (500, 300),
                         (372, 298), (358, 252), (325, 192), (262, 146), (200, 128)]]
emit(f"trigger = extrude2d({f2(ccw(trig))}, -0.22, 0.22)")
emit("  | bevel(outer_rim, 0.05, segs=2)")
emit('  | mat("signal_red", color=(0.85, 0.12, 0.08), metallic=0.1, roughness=0.35)')

# ------------------------------------------------------------ side buttons
yx, yc = P(222, 0)[0], P(0, 1285)[1]
emit(f"ybtn = cyl(0.52, 2.3, segs=40, axis=y) | bevel(outer_rim, 0.08, segs=2) | scale(1, 1, 0.6) | move({yx:.3f}, {yc:.3f}, 0)")
emit('  | mat("yellow_soft", color=(0.98, 0.88, 0.12), metallic=0.0, roughness=0.6)')
gxr, gyc = P(1690, 0)[0], P(0, 942)[1]
prof = [(0.0, 0.0), (0.56, 0.0), (0.56, 0.12), (0.13, 0.2), (0.12, 0.72), (0.46, 0.76),
        (0.5, 0.82), (0.5, 0.95), (0.44, 1.0), (0.0, 1.0)]
emit(f"gbtn = revolve({f2(prof)}, segs=40) | rot(0, 90, 0) | move({gxr - 0.05:.3f}, {gyc:.3f}, 0)")
emit('  | mat("green_soft", color=(0.13, 0.75, 0.33), metallic=0.0, roughness=0.5)')

# ------------------------------------------------------------ assembly (separate watertight parts)
PARTS = ["frame", "lbl_ggs", "lbl_s2", "lbl_kom", "screw0", "screw1", "plate", "trigger",
         "nut", "bladder", "lbl_psi", "ybtn", "gbtn"]
for p in PARTS:
    emit(f"{p} = {p} | rot(90, 0, 0)")

print("\n".join(L))
for m in LOG:
    print("#", m, file=sys.stderr)
