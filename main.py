#!/usr/bin/env python3
"""Wordless Standoff: robot vacuum vs one stubborn sock.
Pure-stdlib cartoon renderer (supersampled scanline rasterizer) -> PNG.
No text anywhere in the picture: the joke is staging, hats, eyes, dust.
"""
import math, os, struct, zlib

W = H = 1024
SS = 2                      # supersample factor, box-downsampled at the end
CW, CH = W * SS, H * SS

def C(hexs, a=255):
    h = hexs.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)

INK    = C('#2b1a12')
CREAM  = C('#f7e3bd')
WALL_T = C('#f9d976')
WALL_B = C('#f2a65a')
FLOOR  = C('#9c5a2e')
FLOOR_D= C('#7c421f')
RUG    = C('#b23a2e')
RUG_D  = C('#8c2a20')
RUG_L  = C('#d95f43')
TEAL   = C('#14535c')
TEAL_L = C('#1f7a85')
TEAL_D = C('#0b343c')
ORANGE = C('#ff8c2e')
SOCK   = C('#f4ead8')
SOCK_S = C('#ddd0b8')
RED    = C('#d93a2b')
BLUE   = C('#2e6fb7')
BROWN  = C('#6b3a1e')
HAT    = C('#8a5527')
HAT_D  = C('#5f3a18')
DUST   = C('#e8d3a8')
WHITE  = C('#fffdf6')
GREY   = C('#8d99a6')

class Canvas:
    def __init__(self):
        self.buf = bytearray(CW * CH * 3)

    def span(self, y, x0, x1, col):
        if y < 0 or y >= CH:
            return
        x0 = max(0, int(x0)); x1 = min(CW - 1, int(x1))
        if x1 < x0:
            return
        r, g, b, a = col
        row = y * CW * 3
        if a >= 255:
            self.buf[row + x0*3: row + (x1+1)*3] = bytes((r, g, b)) * (x1 - x0 + 1)
        else:
            ia = 255 - a
            for x in range(x0, x1 + 1):
                i = row + x * 3
                self.buf[i]   = (r * a + self.buf[i]   * ia) // 255
                self.buf[i+1] = (g * a + self.buf[i+1] * ia) // 255
                self.buf[i+2] = (b * a + self.buf[i+2] * ia) // 255

    def poly(self, pts, col):
        """Scanline even-odd polygon fill; pts in 1024-space."""
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        y0, y1 = max(0, int(min(ys))), min(CH - 1, int(max(ys)))
        n = len(p)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x1, yy1 = p[i]; x2, yy2 = p[(i + 1) % n]
                if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                    xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, math.ceil(xs[i]), math.floor(xs[i+1]), col)

    def ellipse(self, cx, cy, rx, ry, col, rot=0.0):
        pts = []
        cr, sr = math.cos(rot), math.sin(rot)
        for i in range(72):
            t = 2 * math.pi * i / 72
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
        self.poly(pts, col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def capsule(self, p1, p2, width, col):
        (x1, y1), (x2, y2) = p1, p2
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L * width / 2, dx / L * width / 2
        self.poly([(x1+nx, y1+ny), (x2+nx, y2+ny), (x2-nx, y2-ny), (x1-nx, y1-ny)], col)
        self.circle(x1, y1, width / 2, col)
        self.circle(x2, y2, width / 2, col)

    def stroke(self, pts, width, col, closed=False):
        seq = list(pts) + ([pts[0]] if closed else [])
        for a, b in zip(seq, seq[1:]):
            self.capsule(a, b, width, col)

    def arc(self, cx, cy, rx, ry, a0, a1, width, col, rot=0.0):
        pts = []
        cr, sr = math.cos(rot), math.sin(rot)
        steps = max(8, int(abs(a1 - a0) * 40))
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
        self.stroke(pts, width, col)

def bez(p0, p1, p2, p3, n=28):
    pts = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        pts.append((u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0],
                    u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]))
    return pts

def lerp_col(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)) + (255,)

def draw(cv):
    # ---- wall: high-noon gradient + sunburst through window light ----
    for y in range(0, 640, 4):
        cv.poly([(0, y), (W, y), (W, y + 4), (0, y + 4)],
                lerp_col(WALL_T, WALL_B, y / 640))
    # radiating light wedges from centre-top (sun behind the clock)
    for i in range(12):
        a = i * math.pi / 6
        if i % 2 == 0:
            cv.poly([(512, 210),
                     (512 + 900*math.cos(a), 210 + 900*math.sin(a)),
                     (512 + 900*math.cos(a + 0.16), 210 + 900*math.sin(a + 0.16))],
                    C('#ffffff', 26))
    # baseboard
    cv.poly([(0, 606), (W, 606), (W, 646), (0, 646)], C('#e8c184'))
    cv.stroke([(0, 606), (W, 606)], 5, INK)

    # ---- clock at noon, slightly crooked picture frames ----
    cv.circle(512, 168, 92, INK)
    cv.circle(512, 168, 82, WHITE)
    for i in range(12):
        a = i * math.pi / 6
        r1 = 64 if i % 3 else 56
        cv.capsule((512 + r1*math.sin(a), 168 - r1*math.cos(a)),
                   (512 + 74*math.sin(a), 168 - 74*math.cos(a)), 6, INK)
    cv.capsule((512, 168), (512, 104), 11, INK)          # both hands up: noon
    cv.capsule((512, 168), (520, 112), 7, RED)
    cv.circle(512, 168, 11, RED)
    # sun halo behind clock
    cv.arc(512, 168, 118, 118, 0, 2*math.pi, 10, C('#fff3b0', 160))

    for (x, y, w, h, tilt, inner) in [(96, 120, 150, 190, -0.05, C('#7fb3d5')),
                                      (782, 110, 150, 190, 0.06, C('#a8c686'))]:
        cr, sr = math.cos(tilt), math.sin(tilt)
        def R(px, py, x=x, y=y, cr=cr, sr=sr):
            return (x + px*cr - py*sr, y + px*sr + py*cr)
        cv.poly([R(0,0), R(w,0), R(w,h), R(0,h)], BROWN)
        cv.poly([R(14,14), R(w-14,14), R(w-14,h-14), R(14,h-14)], inner)
        # tiny landscape in frame: hill + sun, no words
        cv.circle(*R(w*0.68, h*0.3), 20, C('#ffd23f'))
        cv.poly([R(14, h-14), R(w*0.45, h*0.45), R(w*0.75, h*0.72),
                 R(w-14, h*0.55), R(w-14, h-14)], C('#4e7a3a'))

    # ---- floorboards ----
    cv.poly([(0, 646), (W, 646), (W, H), (0, H)], FLOOR)
    for i in range(9):
        y = 646 + i * i * 5.2
        if y < H:
            cv.stroke([(0, y), (W, y)], 4, FLOOR_D)
    for i in range(-4, 9):
        cv.stroke([(512 + i*70, 646), (512 + i*210, H)], 4, FLOOR_D)

    # ---- rug = dusty main street ----
    rug = [(196, 652), (828, 652), (968, 1024), (56, 1024)]
    cv.poly(rug, RUG)
    cv.stroke(rug, 10, INK, closed=True)
    inner = [(232, 684), (792, 684), (900, 1024), (124, 1024)]
    cv.stroke(inner, 7, C('#f2c14e'), closed=True)
    inner2 = [(262, 714), (762, 714), (848, 1024), (176, 1024)]
    cv.stroke(inner2, 5, C('#f7e3bd'), closed=True)
    # rug diamonds down the middle street
    for (cx, cy, s) in [(512, 742, 26), (512, 830, 34), (512, 942, 44)]:
        cv.poly([(cx, cy-s), (cx+s*0.72, cy), (cx, cy+s), (cx-s*0.72, cy)],
                C('#f2c14e', 200))
        cv.poly([(cx, cy-s*0.5), (cx+s*0.36, cy), (cx, cy+s*0.5), (cx-s*0.36, cy)],
                RUG_D)
    # fringe at near edge
    for i in range(26):
        x = 84 + i * 34
        cv.capsule((x, 1012), (x - 8, 1024), 6, CREAM)

    # long noon shadows raking toward camera
    cv.poly([(210, 800), (430, 800), (560, 1024), (180, 1024)], C('#3a1608', 70))
    cv.poly([(660, 820), (790, 820), (900, 1024), (700, 1024)], C('#3a1608', 70))

    # ---- saloon swinging doors in the back wall, between the rivals ----
    cv.poly([(408, 606), (408, 372), (616, 372), (616, 606)], C('#7a4a22'))
    cv.poly([(424, 606), (424, 388), (600, 388), (600, 606)], C('#ffe9b0'))
    for dx, flip in [(424, 1), (600, -1)]:
        door = [(dx, 606), (dx, 452), (dx + flip*44, 428), (dx + flip*84, 452),
                (dx + flip*84, 606)]
        cv.poly(door, C('#a06a35'))
        cv.stroke(door, 7, INK, closed=True)
        for i in range(4):
            y = 478 + i * 32
            cv.stroke([(dx + flip*10, y), (dx + flip*74, y)], 7, C('#7a4a22'))
    cv.stroke([(408, 372), (616, 372)], 9, INK)

    # ---- floor lamp (left) + cactus-like houseplant (right) ----
    cv.capsule((72, 646), (72, 430), 10, INK)
    cv.poly([(28, 430), (116, 430), (96, 348), (48, 348)], C('#f2c14e'))
    cv.stroke([(28, 430), (116, 430), (96, 348), (48, 348)], 7, INK, closed=True)
    cv.ellipse(72, 652, 46, 12, INK)
    # plant pot + cactus arms: the desert is indoors now
    cv.poly([(906, 646), (922, 560), (990, 560), (1006, 646)], C('#c1552f'))
    cv.stroke([(906, 646), (922, 560), (990, 560), (1006, 646)], 7, INK, closed=True)
    cv.capsule((956, 566), (956, 420), 44, C('#3e8e4f'))
    cv.capsule((940, 500), (900, 500), 30, C('#3e8e4f'))
    cv.capsule((900, 500), (900, 452), 30, C('#3e8e4f'))
    cv.capsule((972, 478), (1010, 478), 30, C('#3e8e4f'))
    cv.capsule((1010, 478), (1010, 436), 30, C('#3e8e4f'))
    for (x, y) in [(956, 452), (900, 470), (1010, 456), (948, 520)]:
        cv.circle(x, y, 5, C('#dff2c8'))

    # vacuum's curved track marks across the rug: it rolled in for this
    cv.arc(210, 900, 210, 92, -1.25, -0.35, 9, C('#7c241a', 160))
    cv.arc(210, 900, 168, 70, -1.25, -0.35, 9, C('#7c241a', 130))

    draw_vacuum(cv)
    draw_sock(cv)

    # tension sparkle midway between the two locked eyes
    gx, gy = 528, 636
    cv.poly([(gx, gy-30), (gx+8, gy-8), (gx+30, gy), (gx+8, gy+8),
             (gx, gy+30), (gx-8, gy+8), (gx-30, gy), (gx-8, gy-8)],
            C('#fff3b0'))
    cv.stroke([(gx, gy-30), (gx+8, gy-8), (gx+30, gy), (gx+8, gy+8),
               (gx, gy+30), (gx-8, gy+8), (gx-30, gy), (gx-8, gy-8)],
              4, ORANGE, closed=True)

    # ---- lint tumbleweed rolling between them ----
    tx, ty = 522, 884
    cv.ellipse(tx, ty + 44, 58, 14, C('#3a1608', 80))
    for i in range(18):
        a = i * 2.39
        r = 26 + (i * 13) % 30
        ox, oy = ((i * 29) % 25) - 12, ((i * 17) % 21) - 10
        cv.arc(tx + ox, ty + oy, r, r * 0.88, a, a + 1.7 + (i % 3) * 0.5,
               7, C('#cbb98f') if i % 3 else C('#a98f63'))
    for i in range(8):   # loose lint strands sticking out
        a = i * 0.83 + 0.4
        cv.capsule((tx + 38*math.cos(a), ty + 36*math.sin(a)),
                   (tx + 58*math.cos(a + 0.3), ty + 54*math.sin(a + 0.3)),
                   5, C('#d9c69c'))
    cv.circle(tx, ty, 11, C('#b7a276'))
    # motion ticks + dust trail
    for (x, y, s) in [(430, 912, 20), (392, 928, 14), (604, 916, 16)]:
        cv.ellipse(x, y, s, s*0.55, C('#e8d3a8', 170))
    cv.stroke([(452, 856), (420, 856)], 6, C('#fff3b0'))
    cv.stroke([(458, 884), (414, 884)], 6, C('#fff3b0'))

    # dust puffs at both rivals' feet / wheels
    for (x, y, s) in [(176, 838, 30), (452, 852, 24), (640, 856, 26), (812, 838, 22)]:
        for dx, dy, r in [(0, 0, s), (-s*0.7, 6, s*0.65), (s*0.7, 6, s*0.6)]:
            cv.ellipse(x + dx, y + dy, r, r*0.55, C('#eed9ae', 185))

    # floating dust motes in the sunbeam
    for (x, y, r) in [(300,300,5),(420,220,4),(640,260,5),(730,380,4),
                      (250,470,4),(800,500,5),(560,420,4),(380,540,3)]:
        cv.circle(x, y, r, C('#fff8d6', 200))

def cowboy_hat(cv, cx, cy, scale, tilt, band):
    cr, sr = math.cos(tilt), math.sin(tilt)
    def R(px, py):
        return (cx + (px*cr - py*sr) * scale, cy + (px*sr + py*cr) * scale)
    # brim (curved up at sides)
    brim = [R(-118, 6), R(-70, -16), R(0, -6), R(70, -16), R(118, 6),
            R(76, 26), R(0, 34), R(-76, 26)]
    cv.poly(brim, HAT)
    cv.stroke(brim, 7 * scale, INK, closed=True)
    # crown
    crown = [R(-58, 4), R(-52, -58), R(-24, -82), R(0, -66), R(24, -82),
             R(52, -58), R(58, 4)]
    cv.poly(crown, HAT)
    cv.stroke(crown, 7 * scale, INK, closed=True)
    # band
    cv.poly([R(-57, -12), R(57, -12), R(58, 4), R(-58, 4)], band)
    cv.circle(*R(0, -4), 9 * scale, C('#f2c14e'))

def draw_vacuum(cv):
    cx, cy = 316, 742
    # body shadow + chunky round body (perspective ellipse)
    cv.ellipse(cx, cy + 92, 196, 40, C('#3a1608', 90))
    cv.ellipse(cx, cy + 34, 198, 96, TEAL_D)                 # skirt
    cv.ellipse(cx, cy, 198, 104, TEAL)                       # main shell
    cv.stroke([(cx-198, cy), ], 1, INK)                      # noop keep order
    # outline via arcs
    cv.arc(cx, cy, 198, 104, 0, 2*math.pi, 9, INK)
    cv.arc(cx, cy + 34, 198, 96, 0.15*math.pi, 0.85*math.pi, 9, INK)
    # top plate + highlight
    cv.ellipse(cx - 6, cy - 26, 148, 66, TEAL_L)
    cv.arc(cx - 6, cy - 26, 148, 66, 0, 2*math.pi, 6, TEAL_D)
    cv.ellipse(cx - 84, cy - 62, 58, 20, C('#bfe8ec', 150), rot=-0.35)
    # bumper stripe facing the sock
    cv.arc(cx, cy + 10, 190, 94, -0.34, 0.34, 11, ORANGE)
    # sensor turret = head, on top right of shell
    tx, ty = cx + 62, cy - 96
    cv.ellipse(tx, ty + 30, 64, 30, TEAL_D)
    cv.ellipse(tx, ty, 62, 50, C('#e8eef2'))
    cv.arc(tx, ty, 62, 50, 0, 2*math.pi, 8, INK)
    # one narrowed gunslinger eye, locked on the sock
    cv.ellipse(tx + 16, ty + 10, 28, 22, WHITE)
    cv.arc(tx + 16, ty + 10, 28, 22, 0, 2*math.pi, 5, INK)
    cv.circle(tx + 32, ty + 12, 11, INK)
    cv.circle(tx + 36, ty + 8, 4, WHITE)
    # heavy lowered lid + slanted brow
    cv.capsule((tx-16, ty-16), (tx+52, ty+0), 13, INK)
    # grim vent mouth on shell front, clear of the brush
    for i in range(4):
        x = cx + 58 + i * 20
        cv.capsule((x, cy + 58), (x + 6, cy + 82), 8, TEAL_D)
    # power button + status dots (no text)
    cv.circle(cx - 118, cy - 30, 17, ORANGE)
    cv.arc(cx - 118, cy - 30, 17, 17, 0, 2*math.pi, 5, INK)
    for i, col in enumerate([C('#7ee081'), C('#ffd23f'), RED]):
        cv.circle(cx - 150 + i * 26, cy + 34, 8, col)
    # cowboy hat perched on the turret, tilted, clear of the eye
    cowboy_hat(cv, tx - 10, ty - 52, 0.88, -0.10, RED)
    # side brush = gun hand hovering at its side, bristles twitching
    hx, hy = cx + 202, cy + 44
    cv.circle(hx, hy, 24, ORANGE)
    cv.arc(hx, hy, 24, 24, 0, 2*math.pi, 6, INK)
    for i, a in enumerate([-0.5, -0.12, 0.28, 0.68, 1.05]):
        ex, ey = hx + 62*math.cos(a), hy + 62*math.sin(a)
        cv.capsule((hx, hy), (ex, ey), 11, C('#ffd23f'))
        cv.circle(ex, ey, 8, ORANGE)
    # twitch lines by the brush hand
    cv.stroke([(hx+58, hy-52), (hx+76, hy-70)], 6, INK)
    cv.stroke([(hx+74, hy-30), (hx+96, hy-38)], 6, INK)
    # sweat drop of pure nerves
    sx, sy = tx - 104, ty - 6
    cv.poly(bez((sx, sy-30), (sx+20, sy+2), (sx+16, sy+26), (sx, sy+28)) +
            bez((sx, sy+28), (sx-16, sy+26), (sx-20, sy+2), (sx, sy-30)),
            C('#7fd4f7'))
    cv.stroke(bez((sx, sy-30), (sx+20, sy+2), (sx+16, sy+26), (sx, sy+28)) +
              bez((sx, sy+28), (sx-16, sy+26), (sx-20, sy+2), (sx, sy-30)),
              5, INK, closed=True)

def draw_sock(cv):
    # One lone sock standing its ground: leg up, toe planted toward vacuum.
    # Outline path (clockwise): cuff top -> back of leg -> heel -> sole -> toe -> front
    body = (bez((648, 470), (642, 580), (648, 680), (664, 748)) +          # front leg
            bez((664, 748), (630, 786), (584, 806), (566, 834)) +          # into toe top
            bez((566, 834), (556, 868), (596, 888), (656, 888)) +          # toe cap round
            bez((656, 888), (750, 888), (804, 884), (812, 848)) +          # sole
            bez((812, 848), (818, 802), (786, 774), (764, 728)) +          # heel back
            bez((764, 728), (750, 640), (750, 548), (752, 470)) +          # back leg
            bez((752, 470), (716, 448), (680, 448), (648, 470)))           # cuff top
    cv.ellipse(706, 892, 128, 26, C('#3a1608', 90))
    cv.poly(body, SOCK)
    # shading stripe down the back + heel patch + toe cap
    cv.poly(bez((752, 470), (750, 548), (748, 640), (762, 726)) +
            bez((762, 726), (782, 772), (816, 800), (812, 846)) +
            bez((812, 846), (806, 868), (776, 878), (742, 882)) +
            bez((742, 882), (724, 760), (722, 600), (724, 462)) +
            bez((724, 462), (738, 458), (746, 462), (752, 470)), SOCK_S)
    cv.poly(bez((566, 834), (556, 868), (596, 888), (656, 888)) +
            bez((656, 888), (646, 848), (618, 820), (588, 810)) +
            bez((588, 810), (574, 818), (568, 826), (566, 834)), RED)
    cv.poly(bez((762, 726), (782, 772), (816, 800), (812, 846)) +
            bez((812, 846), (790, 852), (764, 838), (750, 806)) +
            bez((750, 806), (744, 764), (750, 740), (762, 726)), BLUE)
    cv.stroke(body, 9, INK, closed=True)
    # cuff stripes (classic athletic sock)
    for i, col in enumerate([RED, BLUE, RED]):
        y = 492 + i * 30
        cv.poly([(646, y), (754, y), (754, y + 18), (646, y + 18)], col)
    cv.stroke([(646, 492), (754, 492)], 5, INK)
    cv.stroke([(646, 570), (754, 570)], 5, INK)
    # knit chevrons on the leg, below the face
    for y in (682, 722):
        cv.stroke([(676, y), (702, y + 18), (728, y)], 7, C('#c9b896'))
    # face below the cuff stripes: one furious eye staring left
    ex, ey = 684, 622
    cv.ellipse(ex, ey, 27, 30, WHITE)
    cv.arc(ex, ey, 27, 30, 0, 2*math.pi, 5, INK)
    cv.circle(ex - 13, ey + 2, 11, INK)
    cv.circle(ex - 16, ey - 2, 4, WHITE)
    cv.capsule((ex - 34, ey - 40), (ex + 26, ey - 24), 13, INK)   # slanted brow
    # stitched mouth: zigzag thread
    pts = [(660 + i * 13, 758 + (10 if i % 2 else -2)) for i in range(6)]
    cv.stroke(pts, 6, RED)
    # tiny clenched "fist" of bunched fabric at its side, trembling
    fx, fy = 622, 688
    cv.capsule((656, 676), (fx + 8, fy), 26, SOCK)
    cv.stroke([(656, 662), (fx + 14, fy - 12)], 6, INK)
    cv.stroke([(656, 692), (fx + 14, fy + 12)], 6, INK)
    cv.circle(fx, fy, 30, SOCK)
    cv.arc(fx, fy, 30, 30, 0, 2*math.pi, 7, INK)
    for dx in (-14, 0, 14):
        cv.arc(fx + dx, fy - 6, 9, 12, math.pi, 2*math.pi, 5, SOCK_S)
    cv.stroke([(fx-44, fy-34), (fx-60, fy-50)], 6, INK)
    cv.stroke([(fx-50, fy+2), (fx-70, fy+2)], 6, INK)
    # spur on the heel: little star
    sx, sy = 826, 822
    for i in range(6):
        a = i * math.pi / 3
        cv.capsule((sx, sy), (sx + 24*math.cos(a), sy + 24*math.sin(a)), 7,
                   C('#f2c14e'))
    cv.circle(sx, sy, 9, C('#c98f1b'))
    cv.arc(sx, sy, 9, 9, 0, 2*math.pi, 4, INK)
    # its own cowboy hat, smaller, defiant tilt the other way
    cowboy_hat(cv, 702, 452, 0.78, 0.12, BLUE)
    # sweat drop too: neither will blink
    sx, sy = 788, 540
    cv.poly(bez((sx, sy-26), (sx+17, sy+2), (sx+13, sy+22), (sx, sy+24)) +
            bez((sx, sy+24), (sx-13, sy+22), (sx-17, sy+2), (sx, sy-26)),
            C('#7fd4f7'))

def downsample(cv):
    out = bytearray(W * H * 3)
    src = cv.buf
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            s = ((y*SS) * CW + x*SS) * 3
            s2 = s + CW * 3
            out[i]   = (src[s]   + src[s+3]   + src[s2]   + src[s2+3])   // 4
            out[i+1] = (src[s+1] + src[s+4]   + src[s2+1] + src[s2+4])   // 4
            out[i+2] = (src[s+2] + src[s+5]   + src[s2+2] + src[s2+5])   // 4
    return bytes(out)

def write_png(path, rgb):
    raw = b''.join(b'\x00' + rgb[y*W*3:(y+1)*W*3] for y in range(H))
    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)

def main():
    cv = Canvas()
    draw(cv)
    rgb = downsample(cv)
    out = '/output/entry.png'
    try:
        os.makedirs('/output', exist_ok=True)
    except OSError:
        out = 'entry.png'
    try:
        n = write_png(out, rgb)
    except OSError:
        out = 'entry.png'
        n = write_png(out, rgb)
    print(f'wrote {out} {W}x{H} {n} bytes')

if __name__ == '__main__':
    main()
