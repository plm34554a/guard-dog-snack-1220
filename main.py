#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.

Pure-stdlib cartoon renderer: a proud, dopey guard dog (cap askew, badge
shining) happily boosts a smug little raccoon up to the kitchen counter so
it can raid the cookie jar, loot sack and all. No words anywhere; the joke
is all in the dog's delighted face and wagging tail.

Writes a 1024x1024 PNG to /output/entry.png (gate: <= 1 MiB).
Rendered at 2x and box-downsampled for smooth edges.
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024
w = h = W * S
buf = bytearray(w * h * 3)

INK = (58, 38, 30)         # warm dark outline
CREAM = (255, 243, 214)
WALL = (250, 214, 160)
WALL2 = (244, 196, 138)
FLOOR = (196, 130, 84)
TEAL = (43, 128, 128)
TEAL_D = (32, 102, 104)
COUNTER = (255, 236, 199)
GOLD = (232, 164, 76)      # dog coat
GOLD_D = (196, 124, 52)
EAR = (146, 90, 48)
PINK = (244, 130, 150)
RED = (205, 62, 58)
NAVY = (44, 62, 110)
GREY = (128, 132, 140)     # raccoon
GREY_D = (86, 90, 100)
GREY_L = (205, 208, 214)
COOKIE = (214, 150, 84)
CHOC = (96, 54, 32)
GLASS = (178, 220, 224)


def span(y, x0, x1, col):
    if y < 0 or y >= h:
        return
    x0 = max(0, int(x0)); x1 = min(w - 1, int(x1))
    if x1 < x0:
        return
    i = (y * w + x0) * 3
    n = x1 - x0 + 1
    buf[i:i + n * 3] = bytes(col) * n


def rect(x, y, rw, rh, col):
    for yy in range(int(y * S), int((y + rh) * S)):
        span(yy, x * S, (x + rw) * S - 1, col)


def ellipse(cx, cy, rx, ry, col, rot=0.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    cr, sr = math.cos(rot), math.sin(rot)
    ext = math.sqrt((rx * cr) ** 2 + (ry * sr) ** 2)
    exty = math.sqrt((rx * sr) ** 2 + (ry * cr) ** 2)
    for yy in range(int(cy - exty), int(cy + exty) + 1):
        dy = yy - cy
        # solve |rotated point| <= 1 along this row (quadratic in dx)
        a = (cr / rx) ** 2 + (sr / ry) ** 2
        b = 2 * dy * (cr * sr / rx ** 2 - sr * cr / ry ** 2)
        c = (sr * dy / rx) ** 2 + (cr * dy / ry) ** 2 - 1
        disc = b * b - 4 * a * c
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        span(yy, cx + (-b - sq) / (2 * a), cx + (-b + sq) / (2 * a), col)


def poly(pts, col):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i], xs[i + 1], col)


def capsule(x1, y1, x2, y2, r, col):
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln * r, dx / ln * r
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
    ellipse(x1, y1, r, r, col)
    ellipse(x2, y2, r, r, col)


def arc(cx, cy, rx, ry, a0, a1, thick, col):
    steps = max(24, int(abs(a1 - a0) * 40))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            capsule(prev[0], prev[1], p[0], p[1], thick / 2, col)
        prev = p


def outlined_ellipse(cx, cy, rx, ry, col, rot=0.0, ow=6):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, col, rot)


def outlined_capsule(x1, y1, x2, y2, r, col, ow=6):
    capsule(x1, y1, x2, y2, r + ow, INK)
    capsule(x1, y1, x2, y2, r, col)


def cookie(cx, cy, r, rot=0.0):
    outlined_ellipse(cx, cy, r, r * 0.92, COOKIE, rot, 4)
    for dx, dy in [(-0.4, -0.3), (0.35, -0.45), (0.05, 0.1),
                   (-0.45, 0.4), (0.45, 0.35), (-0.05, -0.65)]:
        ellipse(cx + dx * r, cy + dy * r, r * 0.14, r * 0.14, CHOC)


def heart(cx, cy, s, col):
    ellipse(cx - s * 0.42, cy - s * 0.25, s * 0.48, s * 0.48, col)
    ellipse(cx + s * 0.42, cy - s * 0.25, s * 0.48, s * 0.48, col)
    poly([(cx - s * 0.85, cy - s * 0.05), (cx + s * 0.85, cy - s * 0.05),
          (cx, cy + s * 0.95)], col)


def draw():
    # ---- kitchen backdrop -------------------------------------------------
    rect(0, 0, W, H, WALL)
    for i in range(0, W, 128):                     # subtle wall stripes
        rect(i, 0, 64, 820, WALL2)
    rect(0, 820, W, 204, FLOOR)
    for i in range(6):                             # floor boards
        capsule(0, 856 + i * 34, W, 856 + i * 34, 2, (170, 108, 66))
    # window with night sky, top-left
    rect(56, 52, 252, 300, INK)
    rect(68, 64, 228, 276, (38, 52, 96))
    ellipse(238, 128, 34, 34, (250, 240, 190))
    ellipse(222, 118, 30, 30, (38, 52, 96))
    for sx, sy in [(110, 110), (150, 190), (96, 260), (262, 240), (190, 300)]:
        ellipse(sx, sy, 5, 5, (255, 250, 220))
    rect(176, 64, 10, 276, INK)
    rect(68, 196, 228, 10, INK)
    # shelf with jars, top-right (blank jars, no labels)
    rect(636, 196, 356, 18, (150, 96, 58))
    rect(636, 196, 356, 6, INK)
    for jx, jc in [(676, (222, 120, 96)), (762, (120, 180, 160)),
                   (848, (240, 190, 90)), (928, (170, 140, 210))]:
        rect(jx, 116, 62, 80, INK)
        rect(jx + 5, 121, 52, 70, jc)
        rect(jx + 2, 104, 58, 16, INK)
        rect(jx + 12, 132, 12, 46, (255, 255, 255))
    # hanging lamp
    capsule(512, 0, 512, 66, 5, INK)
    poly([(452, 128), (572, 128), (536, 64), (488, 64)], RED)
    poly([(452, 128), (572, 128), (566, 140), (458, 140)], INK)
    ellipse(512, 146, 26, 14, (255, 226, 140))

    # ---- counter (right half) --------------------------------------------
    rect(508, 584, 516, 440, TEAL_D)
    rect(508, 584, 516, 440, TEAL)
    for cx0 in (540, 716, 892):                    # cabinet doors
        rect(cx0, 640, 150, 300, TEAL_D)
        rect(cx0 + 8, 648, 134, 284, TEAL)
        ellipse(cx0 + 128, 790, 9, 9, (250, 214, 120))
    rect(488, 548, 536, 44, INK)                   # countertop slab
    rect(488, 548, 536, 34, COUNTER)
    rect(488, 548, 536, 8, (255, 250, 232))

    # ---- dog tail, wagging hard (motion arcs) -----------------------------
    arc(150, 760, 118, 150, math.radians(120), math.radians(215), 9, INK)
    arc(150, 760, 152, 186, math.radians(125), math.radians(208), 9, INK)
    outlined_capsule(238, 800, 128, 668, 34, GOLD_D)

    # ---- dog body: upright, chest puffed with pride -----------------------
    outlined_ellipse(356, 700, 178, 252, GOLD, rot=0.06)
    ellipse(356, 742, 118, 188, CREAM, rot=0.06)   # belly
    # hind feet planted wide
    outlined_ellipse(238, 962, 86, 36, GOLD)
    outlined_ellipse(478, 962, 86, 36, GOLD)
    for tx in (196, 238, 280, 436, 478, 520):      # toes
        capsule(tx, 940, tx, 972, 4, INK)
    # collar + shiny guard badge (a plain star disc, no lettering)
    arc(356, 508, 128, 62, math.radians(15), math.radians(165), 30, RED)
    outlined_ellipse(356, 580, 34, 34, (250, 204, 84), ow=5)
    ellipse(356, 580, 15, 15, (255, 232, 150))

    # ---- dog arms: both paws boosting the raccoon upward ------------------
    outlined_capsule(478, 620, 648, 512, 42, GOLD)
    outlined_capsule(452, 688, 636, 560, 42, GOLD_D)
    outlined_ellipse(662, 506, 46, 30, GOLD, rot=-0.3)   # top paw platform
    outlined_ellipse(650, 556, 46, 30, GOLD_D, rot=-0.3)

    # ---- dog head: pure dopey joy -----------------------------------------
    outlined_ellipse(196, 330, 62, 128, EAR, rot=0.35)    # floppy ears
    outlined_ellipse(528, 322, 62, 128, EAR, rot=-0.4)
    outlined_ellipse(362, 336, 196, 172, GOLD)
    outlined_ellipse(362, 412, 118, 82, CREAM)           # muzzle
    ellipse(362, 372, 46, 32, INK)                        # nose
    ellipse(346, 360, 14, 9, (255, 255, 255))
    # huge open grin with tongue lolling out sideways
    arc(362, 420, 86, 58, math.radians(18), math.radians(162), 11, INK)
    outlined_ellipse(438, 486, 34, 58, PINK, rot=0.5, ow=5)
    capsule(424, 452, 452, 516, 4, (214, 96, 118))
    # blissfully shut happy eyes + raised brows
    arc(278, 316, 40, 30, math.radians(200), math.radians(340), 12, INK)
    arc(448, 316, 40, 30, math.radians(200), math.radians(340), 12, INK)
    arc(278, 268, 44, 26, math.radians(205), math.radians(335), 9, EAR)
    arc(448, 268, 44, 26, math.radians(205), math.radians(335), 9, EAR)
    ellipse(232, 398, 34, 20, (248, 170, 150))            # blush
    ellipse(494, 398, 34, 20, (248, 170, 150))
    # guard cap, worn at a hopelessly jaunty angle
    ellipse(330, 178, 128, 62, INK, rot=-0.28)
    ellipse(330, 172, 122, 56, NAVY, rot=-0.28)
    ellipse(452, 206, 74, 20, INK, rot=-0.28)             # brim
    ellipse(452, 202, 70, 16, (30, 44, 82), rot=-0.28)
    outlined_ellipse(330, 158, 20, 20, (250, 204, 84), ow=4)  # cap badge
    heart(586, 238, 30, PINK)                             # adoration
    heart(640, 168, 22, (244, 100, 130))
    heart(150, 470, 20, (244, 100, 130))

    # ---- cookie jar on the counter, lid already off -----------------------
    rect(824, 398, 168, 156, INK)
    rect(832, 406, 152, 148, GLASS)
    cookie(872, 512, 40); cookie(942, 516, 38); cookie(906, 462, 40)
    rect(832, 406, 26, 148, (225, 245, 246))              # glass shine
    rect(816, 384, 184, 26, INK)
    rect(816, 384, 184, 18, (240, 170, 90))               # jar rim
    outlined_ellipse(792, 540, 52, 16, (240, 170, 90), ow=5)  # lid, discarded
    ellipse(792, 532, 14, 10, INK)
    cookie(756, 536, 30, 0.4)                             # spilled cookies
    cookie(706, 546, 26, -0.3)
    cookie(968, 540, 28, 0.2)
    # a whole snack trail across the counter
    for tx, ty in [(620, 534), (664, 540), (716, 528)]:
        cookie(tx, ty, 17)

    # ---- raccoon: tiny, smug, mid-heist -----------------------------------
    # striped tail curling behind, rings drawn across it
    outlined_capsule(668, 452, 586, 392, 30, GREY, ow=5)
    for t in (0.3, 0.55, 0.8):
        tx, ty = 668 - 82 * t, 452 - 60 * t
        capsule(tx - 14, ty + 19, tx + 14, ty - 19, 9, GREY_D)
    outlined_ellipse(724, 442, 76, 92, GREY, rot=-0.12)   # body
    ellipse(730, 468, 48, 62, GREY_L, rot=-0.12)          # belly
    # feet standing ON the dog's paws (paws redrawn so the boost reads)
    outlined_ellipse(686, 536, 48, 26, GOLD, rot=-0.15)
    outlined_ellipse(760, 528, 48, 26, GOLD_D, rot=-0.15)
    outlined_ellipse(692, 518, 30, 16, GREY_D, ow=4)
    outlined_ellipse(756, 510, 30, 16, GREY_D, ow=4)
    # one arm deep in the cookie jar
    outlined_capsule(782, 402, 884, 404, 24, GREY, ow=5)
    cookie(898, 392, 30, 0.3)                             # the prize, lifted out
    # other arm clutching an overflowing loot sack, swung low and clear
    # of the dog's boosting paws so the lift stays readable
    outlined_capsule(676, 420, 566, 522, 24, GREY, ow=5)
    poly([(500, 528), (608, 528), (634, 656), (590, 712), (516, 712),
          (474, 648)], INK)
    poly([(506, 536), (602, 536), (626, 652), (586, 704), (522, 704),
          (482, 648)], (176, 132, 92))
    capsule(506, 536, 602, 536, 8, (140, 100, 64))        # sack tie
    cookie(536, 522, 28, 0.2); cookie(584, 518, 26, -0.4)  # loot poking out
    outlined_ellipse(566, 528, 22, 22, GREY_D, ow=4)      # gripping paw
    # head: bandit mask, delighted grin
    poly([(672, 300), (700, 238), (736, 292)], INK)       # ears
    poly([(772, 292), (812, 240), (826, 306)], INK)
    poly([(682, 292), (702, 256), (726, 290)], GREY)
    poly([(780, 288), (806, 258), (816, 300)], GREY)
    outlined_ellipse(748, 344, 84, 72, GREY_L, ow=6)
    ellipse(748, 330, 80, 34, GREY_D, rot=0.05)           # mask band
    ellipse(716, 330, 17, 20, (255, 255, 255))            # wide gleeful eyes
    ellipse(782, 330, 17, 20, (255, 255, 255))
    ellipse(722, 334, 8, 10, INK)                         # pupils toward jar
    ellipse(788, 334, 8, 10, INK)
    ellipse(748, 372, 16, 11, INK)                        # nose
    arc(748, 384, 40, 26, math.radians(25), math.radians(155), 8, INK)
    outlined_ellipse(748, 410, 20, 14, PINK, ow=4)        # tongue tip
    ellipse(688, 376, 18, 11, (248, 170, 150))
    ellipse(808, 376, 18, 11, (248, 170, 150))
    # crumbs raining down, paw prints on the counter
    for cx0, cy0 in [(860, 470), (812, 500), (700, 580), (640, 620)]:
        ellipse(cx0, cy0, 6, 6, COOKIE)
    for px, py in [(566, 532), (600, 520)]:
        ellipse(px, py, 11, 8, (214, 182, 140))


def png_bytes():
    # box-downsample 2x -> 1024x1024
    rows = []
    for y in range(H):
        row = bytearray(b"\x00")
        r0 = (2 * y) * w * 3
        r1 = (2 * y + 1) * w * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for c in range(3):
                row.append((buf[i0 + c] + buf[i0 + 3 + c] +
                            buf[i1 + c] + buf[i1 + 3 + c]) // 4)
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes()
    assert len(data) <= 1024 * 1024, len(data)
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as f:
        f.write(data)
    os.chmod("/output/entry.png", 0o644)
    print("wrote /output/entry.png", len(data), "bytes, 1024x1024")


if __name__ == "__main__":
    main()
