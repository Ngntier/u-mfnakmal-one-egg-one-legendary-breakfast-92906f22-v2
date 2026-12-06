#!/usr/bin/env python3
"""The Golden Tornado -- one egg, one legendary breakfast.

A tornado omelette swirled like a golden volcano over a mound of golden
fried rice, in a terracotta bowl on a linen napkin. One egg, stretched by
plain kitchen staples (rice, spring onion, chilli, sesame) into a generous
plate. Warm morning light, steam, chopsticks, a glass of orange juice, and the empty
shell on the napkin: proof there was only ever one egg.

Drawn entirely in code with the Python standard library only.
Deterministic: two runs produce byte-identical output.
Writes $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png),
exactly 1024 x 1024, well under 1 MiB.
"""

import hashlib
import math
import os
import random
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def put(x, y, r, g, b):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = r
        buf[i + 1] = g
        buf[i + 2] = b


def blend(x, y, r, g, b, a):
    """Alpha-blend a colour over the pixel at (x, y). a in [0, 1]."""
    if 0 <= x < W and 0 <= y < H and a > 0.0:
        i = (y * W + x) * 3
        buf[i] = int(buf[i] * (1.0 - a) + r * a)
        buf[i + 1] = int(buf[i + 1] * (1.0 - a) + g * a)
        buf[i + 2] = int(buf[i + 2] * (1.0 - a) + b * a)


def fill_circle(cx, cy, rad, color):
    r, g, b = color
    for y in range(max(0, cy - rad), min(H, cy + rad + 1)):
        dy = y - cy
        dx = int(math.sqrt(max(0, rad * rad - dy * dy)))
        x0 = max(0, cx - dx)
        x1 = min(W - 1, cx + dx)
        for x in range(x0, x1 + 1):
            i = (y * W + x) * 3
            buf[i] = r
            buf[i + 1] = g
            buf[i + 2] = b


def blend_circle(cx, cy, rad, color, a):
    r, g, b = color
    for y in range(max(0, cy - rad), min(H, cy + rad + 1)):
        dy = y - cy
        dx = int(math.sqrt(max(0, rad * rad - dy * dy)))
        for x in range(max(0, cx - dx), min(W - 1, cx + dx) + 1):
            blend(x, y, r, g, b, a)


def blend_ellipse(cx, cy, rx, ry, color, a):
    r, g, b = color
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        dy = (y - cy) / ry
        dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
        for x in range(max(0, cx - dx), min(W - 1, cx + dx) + 1):
            blend(x, y, r, g, b, a)


def paint_ellipse(cx, cy, rx, ry, fn):
    """Call fn(x, y, nx, ny) for every pixel in the ellipse; fn returns
    an (r, g, b) tuple or None to leave the pixel alone."""
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        dy = (y - cy) / ry
        dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
        x0 = max(0, int(cx - dx))
        x1 = min(W - 1, int(cx + dx))
        ny = dy
        for x in range(x0, x1 + 1):
            c = fn(x, y, (x - cx) / rx, ny)
            if c is not None:
                i = (y * W + x) * 3
                buf[i], buf[i + 1], buf[i + 2] = c


def line(x0, y0, x1, y1, rad, color):
    dist = int(math.hypot(x1 - x0, y1 - y0)) + 1
    for i in range(dist + 1):
        t = i / dist
        fill_circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), rad, color)


def hash_noise(x, y):
    """Deterministic per-pixel pseudo-random int in [0, 999]."""
    h = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) & 0xFFFFFFFF
    h = (h * 1274126177) & 0xFFFFFFFF
    h = (h ^ (h >> 16)) & 0xFFFFFFFF
    return h % 1000


def smoothstep(a, b, t):
    t = max(0.0, min(1.0, (t - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------- table
def draw_table():
    plank_tints = [1.00, 0.94, 1.03, 0.97, 1.00, 0.93, 1.02, 0.96]
    for y in range(H):
        f = 1.0 - 0.18 * (y / H)
        pt = plank_tints[(y // 146) % len(plank_tints)]
        r = int(172 * f * pt)
        g = int(120 * f * pt)
        b = int(74 * f * pt)
        buf[y * W * 3:(y + 1) * W * 3] = bytes((r, g, b)) * W
    # plank separators
    for k in range(1, 8):
        y = k * 146
        for x in range(W):
            i = (y * W + x) * 3
            buf[i] = int(buf[i] * 0.72)
            buf[i + 1] = int(buf[i + 1] * 0.72)
            buf[i + 2] = int(buf[i + 2] * 0.72)
    # wood grain: wavy darker lines
    rng = random.Random(11)
    for _ in range(30):
        y0 = rng.randint(20, H - 20)
        amp = rng.uniform(3.0, 9.0)
        wl = rng.uniform(0.006, 0.014)
        ph = rng.uniform(0.0, 6.28)
        for x in range(0, W, 3):
            y = y0 + int(amp * math.sin(x * wl + ph))
            for yy in (y, y + 1):
                if 0 <= yy < H:
                    i = (yy * W + x) * 3
                    buf[i] = int(buf[i] * 0.88)
                    buf[i + 1] = int(buf[i + 1] * 0.88)
                    buf[i + 2] = int(buf[i + 2] * 0.88)


# ---------------------------------------------------------------- napkin
def draw_napkin():
    x0, y0, x1, y1 = 150, 700, 874, 958
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            # faint linen weave
            weave = 0.97 if ((x // 8) + (y // 8)) % 2 == 0 else 1.0
            put(x, y, int(238 * weave), int(230 * weave), int(210 * weave))
    # stitched border (dashed)
    sx, sy = 164, 714
    ex, ey = 860, 944
    sc = (190, 165, 130)
    for x in range(sx, ex + 1, 12):
        for dx in range(6):
            put(x + dx, sy, *sc)
            put(x + dx, ey, *sc)
    for y in range(sy, ey + 1, 12):
        for dy in range(6):
            put(sx, y + dy, *sc)
            put(ex, y + dy, *sc)


# ---------------------------------------------------------------- orange juice
def draw_juice():
    # tall glass of orange juice, top-left: unmistakably a drink, not an egg
    gx, gy = 150, 120          # glass top-left
    gw, gh = 110, 190
    # glass shadow on the table
    blend_ellipse(gx + gw // 2 + 12, gy + gh + 6, 70, 14, (40, 20, 10), 0.18)
    # glass body (pale translucent outline)
    for y in range(gy, gy + gh + 1):
        for x in range(gx, gx + gw + 1):
            put(x, y, 250, 244, 228)
    # juice inside, slightly inset, with a meniscus
    for y in range(gy + 18, gy + gh - 6):
        for x in range(gx + 8, gx + gw - 8):
            # pulp flecks
            h = hash_noise(x, y)
            if h < 30:
                put(x, y, 245, 150, 30)
            elif h < 45:
                put(x, y, 255, 205, 90)
            else:
                put(x, y, 250, 168, 40)
    # juice top surface
    paint_ellipse(gx + gw // 2, gy + 18, gw // 2 - 8, 9,
                  lambda x, y, nx, ny: (255, 196, 70))
    # glass highlight stripe
    for y in range(gy + 10, gy + gh - 10):
        for x in range(gx + 14, gx + 26):
            blend(x, y, 255, 255, 255, 0.35)
    # orange slice on the rim
    fill_circle(gx + gw - 6, gy + 6, 20, (250, 160, 40))
    fill_circle(gx + gw - 6, gy + 6, 14, (255, 210, 110))
    # striped straw leaning out of the glass
    line(gx + 78, gy - 28, gx + 58, gy + 60, 5, (220, 60, 60))
    line(gx + 78, gy - 28, gx + 70, gy + 20, 5, (255, 255, 255))


# ---------------------------------------------------------------- chopsticks
def draw_chopsticks():
    line(700, 858, 958, 748, 8, (96, 58, 32))
    line(706, 892, 962, 786, 8, (96, 58, 32))
    line(697, 854, 955, 744, 3, (150, 100, 60))
    line(703, 888, 959, 782, 3, (150, 100, 60))


# ---------------------------------------------------------------- bowl + rice
def draw_bowl_and_rice():
    # soft shadow under the bowl
    blend_ellipse(528, 792, 300, 46, (40, 20, 10), 0.14)
    # terracotta bowl, outer
    paint_ellipse(512, 560, 332, 212, lambda x, y, nx, ny: (198, 98, 58))
    # rim highlight, top-left arc
    for deg in range(185, 305, 4):
        a = math.radians(deg)
        hx = int(512 + 322 * math.cos(a))
        hy = int(560 + 202 * math.sin(a))
        blend_circle(hx, hy, 5, (235, 150, 100), 0.55)
    # cream inner rim
    paint_ellipse(512, 552, 300, 186, lambda x, y, nx, ny: (244, 233, 208))

    def rice_fn(x, y, nx, ny):
        r2 = nx * nx + ny * ny
        bright = 1.0 - 0.10 * r2 - 0.08 * max(0.0, ny)
        h = hash_noise(x, y)
        if h < 16:
            base = (228, 128, 48)      # carrot dice
        elif h < 28:
            base = (118, 168, 58)      # pea
        elif h < 42:
            base = (252, 224, 130)     # pale egg fleck
        else:
            j = (h % 21) - 10
            base = (236 + j, 178 + j, 88 + j)
        return (max(0, min(255, int(base[0] * bright))),
                max(0, min(255, int(base[1] * bright))),
                max(0, min(255, int(base[2] * bright))))

    paint_ellipse(512, 548, 282, 162, rice_fn)


# ---------------------------------------------------------------- tornado omelette
def draw_omelette():
    def omelette_fn(x, y, nx, ny):
        r = math.sqrt(nx * nx + ny * ny)
        theta = math.atan2(ny, nx)
        phase = theta * 3.0 + r * 11.0
        s = math.sin(phase)
        t = 0.5 + 0.5 * s
        tt = t * t * (3.0 - 2.0 * t)          # smoothstep band
        # fold bands: deep gold valleys, bright gold ridges
        cr = 212 + (252 - 212) * tt
        cg = 138 + (206 - 138) * tt
        cb = 26 + (82 - 26) * tt
        # glossy sheen on ridge tops
        sheen = max(0.0, math.sin(phase + 0.7)) ** 6
        cr += 42 * sheen
        cg += 38 * sheen
        cb += 26 * sheen
        # valley shadow
        valley = max(0.0, -s) ** 3 * 0.28
        cr *= (1.0 - valley)
        cg *= (1.0 - valley)
        cb *= (1.0 - valley)
        # darker spiral hub at the centre
        hub = smoothstep(0.20, 0.0, r)
        cr *= (1.0 - 0.18 * hub)
        cg *= (1.0 - 0.18 * hub)
        cb *= (1.0 - 0.18 * hub)
        # edge darkening where the egg meets the rice
        edge = smoothstep(0.80, 1.0, r)
        cr *= (1.0 - 0.22 * edge)
        cg *= (1.0 - 0.22 * edge)
        cb *= (1.0 - 0.22 * edge)
        # fine texture
        j = (hash_noise(x, y) % 13) - 6
        return (max(0, min(255, int(cr + j))),
                max(0, min(255, int(cg + j))),
                max(0, min(255, int(cb + j))))

    paint_ellipse(512, 520, 238, 130, omelette_fn)
    # glossy highlights on the swirl
    blend_ellipse(430, 468, 70, 22, (255, 240, 170), 0.16)
    blend_ellipse(612, 486, 55, 16, (255, 240, 170), 0.12)
    blend_ellipse(512, 512, 26, 12, (255, 245, 190), 0.20)


def draw_garnish():
    rng = random.Random(20261206)
    # spring-onion rings on the omelette
    for _ in range(18):
        while True:
            nx = rng.uniform(-0.85, 0.85)
            ny = rng.uniform(-0.85, 0.85)
            if nx * nx + ny * ny < 0.72:
                break
        cx = int(512 + nx * 238)
        cy = int(520 + ny * 130)
        fill_circle(cx, cy, 9, (96, 168, 62))
        fill_circle(cx, cy, 5, (60, 120, 40))
        fill_circle(cx, cy, 2, (190, 225, 140))
    # red chilli threads
    for _ in range(8):
        while True:
            nx = rng.uniform(-0.7, 0.7)
            ny = rng.uniform(-0.7, 0.7)
            if nx * nx + ny * ny < 0.5:
                break
        cx = int(512 + nx * 238)
        cy = int(520 + ny * 130)
        ang = rng.uniform(0.0, 6.28)
        ln = rng.uniform(26.0, 40.0)
        line(cx, cy,
             int(cx + ln * math.cos(ang)), int(cy + ln * math.sin(ang)),
             2, (206, 48, 32))
    # sesame seeds on the rice ring
    for _ in range(18):
        while True:
            ang = rng.uniform(0.0, 6.28)
            rr = rng.uniform(0.86, 0.97)
            nx = rr * math.cos(ang)
            ny = rr * math.sin(ang)
            if nx * nx + ny * ny < 1.0:
                break
        cx = int(512 + nx * 282)
        cy = int(548 + ny * 162)
        fill_circle(cx, cy, 3, (250, 240, 210))


def draw_eggshell():
    """The empty shell on the napkin: proof there was only one egg."""
    blend_ellipse(255, 862, 40, 8, (40, 20, 10), 0.18)
    paint_ellipse(255, 838, 36, 24, lambda x, y, nx, ny: (252, 246, 236))
    paint_ellipse(255, 840, 26, 16, lambda x, y, nx, ny: (250, 222, 132))
    # a couple of shell fragments beside it
    fill_circle(300, 852, 6, (252, 246, 236))
    fill_circle(212, 856, 5, (246, 240, 228))


# ---------------------------------------------------------------- steam
def draw_steam():
    rng = random.Random(99)
    for x0 in (400, 470, 560, 620):
        ph = rng.uniform(0.0, 6.28)
        ph2 = rng.uniform(0.0, 6.28)
        for y in range(140, 392, 3):
            frac = (y - 140) / 252.0
            x = x0 + 16 * math.sin(y * 0.018 + ph) + 7 * math.sin(y * 0.043 + ph2)
            rad = int(12 + 8 * math.sin(frac * math.pi))
            a = 0.13 * math.sin(frac * math.pi)
            if a > 0.005:
                blend_circle(int(x), y, rad, (255, 255, 255), a)


# ---------------------------------------------------------------- light + vignette
def draw_light():
    for y in range(H):
        dy = (y - 200) / 1000.0
        for x in range(W):
            dx = (x - 320) / 1000.0
            d2 = dx * dx + dy * dy
            f = 1.07 - 0.30 * d2
            if f < 0.72:
                f = 0.72
            elif f > 1.07:
                f = 1.07
            i = (y * W + x) * 3
            buf[i] = min(255, int(buf[i] * f))
            buf[i + 1] = min(255, int(buf[i + 1] * f))
            buf[i + 2] = min(255, int(buf[i + 2] * f))


# ---------------------------------------------------------------- caption
FONT = {
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "·": ["00000", "00000", "00000", "01100", "01100", "00000", "00000"],
}


def draw_caption():
    text = "ONE EGG · ONE TORNADO · ONE LEGEND"
    scale = 3
    advance = 5 * scale + 3
    total = len(text) * advance - 3
    x0 = (W - total) // 2
    y0 = 978
    color = (246, 238, 220)
    for ci, ch in enumerate(text):
        glyph = FONT[ch]
        cx = x0 + ci * advance
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    for dy in range(scale):
                        for dx in range(scale):
                            put(cx + col * scale + dx, y0 + row * scale + dy,
                                *color)


# ---------------------------------------------------------------- PNG output
def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return c

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", comp) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw_table()
    draw_napkin()
    draw_juice()
    draw_chopsticks()
    draw_bowl_and_rice()
    draw_omelette()
    draw_garnish()
    draw_eggshell()
    draw_steam()
    draw_light()
    draw_caption()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path)
    digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
    print(f"wrote {path} {size} bytes sha256={digest}")


if __name__ == "__main__":
    main()
