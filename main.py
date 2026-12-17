#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

Procedural Pillow illustration, drawn fresh at 3x supersample and
downsampled to exactly 1024x1024. A grey tabby sprawls over a chunky
keyboard in front of a glowing monitor full of typed gibberish. One
paw is still planted on a lit, pressed key; the other is raised
pads-out in denial while huge innocent eyes stare at the viewer.
No real words, captions, or logos anywhere.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

SS = 3
W = H = 1024
OUT = "/output/entry.png"

# palette
WALL_TOP = (38, 62, 78)
WALL_BOT = (20, 36, 50)
DESK = (96, 62, 42)
DESK_DARK = (74, 46, 30)
SCREEN = (168, 232, 238)
SCREEN_DARK = (96, 178, 196)
GIB = (28, 84, 104)
BEZEL = (34, 38, 48)
FUR = (148, 152, 160)
FUR_LIGHT = (196, 198, 202)
FUR_DARK = (92, 96, 108)
CREAM = (240, 236, 226)
PINK = (242, 150, 160)
PINK_DARK = (214, 104, 122)
EYE_GREEN = (88, 178, 92)
KEY = (232, 230, 222)
KEY_SHADE = (178, 176, 168)
KEY_GLOW = (255, 196, 64)
KB_BODY = (52, 56, 70)
INK = (30, 32, 40)


def s(v):
    return v * SS


def box(x0, y0, x1, y1):
    return [s(x0), s(y0), s(x1), s(y1)]


def pts(seq):
    return [(s(x), s(y)) for x, y in seq]


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W * SS, H * SS), WALL_BOT)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def ell(self, x0, y0, x1, y1, **kw):
        self.d.ellipse(box(x0, y0, x1, y1), **kw)

    def rr(self, x0, y0, x1, y1, r, **kw):
        self.d.rounded_rectangle(box(x0, y0, x1, y1), radius=s(r), **kw)

    def poly(self, seq, **kw):
        self.d.polygon(pts(seq), **kw)

    def line(self, seq, fill, width=4, joint="curve"):
        self.d.line(pts(seq), fill=fill, width=int(s(width)), joint=joint)

    def arc(self, x0, y0, x1, y1, a0, a1, fill, width=4):
        self.d.arc(box(x0, y0, x1, y1), a0, a1, fill=fill, width=int(s(width)))


def background(c):
    # vertical wall gradient, painted row by row at full res
    for y in range(H * SS):
        t = y / (H * SS)
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        c.d.line([(0, y), (W * SS, y)], fill=col)
    # soft glow pooled behind the monitor
    glow = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse(box(90, 10, 934, 560), fill=(140, 220, 230, 70))
    c.img.paste(Image.alpha_composite(c.img.convert("RGBA"),
                                      glow.filter(ImageFilter.GaussianBlur(s(60)))).convert("RGB"),
                (0, 0))
    c.d = ImageDraw.Draw(c.img, "RGBA")
    # desk slab across the bottom
    c.d.rectangle(box(0, 812, W, H), fill=DESK)
    c.d.rectangle(box(0, 812, W, 830), fill=DESK_DARK)
    for x in range(40, W, 170):  # faint plank seams
        c.line([(x, 836), (x - 26, H)], (84, 54, 36, 120), 3)


def monitor(c, rng):
    # stand peeking out either side of the cat
    c.poly([(462, 478), (562, 478), (596, 560), (428, 560)], fill=BEZEL)
    c.rr(398, 548, 626, 576, 12, fill=BEZEL)
    # bezel + screen
    c.rr(158, 58, 866, 492, 26, fill=BEZEL)
    c.rr(182, 82, 842, 468, 14, fill=SCREEN)
    # screen sheen
    c.poly([(182, 468), (520, 82), (700, 82), (360, 468)],
           fill=(255, 255, 255, 36))
    # gibberish: rows of little word-shaped bars, denser near the bottom
    # where the cat's paw has been mashing, plus one blinking block cursor
    y = 112
    row = 0
    while y < 428:
        x = 212 + (18 if row % 3 == 0 else 0)
        limit = 812 - rng.choice([0, 0, 60, 170, 300])
        while x < limit:
            wlen = rng.randint(22, 74)
            c.rr(x, y, min(x + wlen, 812), y + 13, 6,
                 fill=GIB + (235,) if row > 2 else GIB + (150,))
            x += wlen + rng.randint(12, 22)
        y += 34
        row += 1
    c.rr(772, 108, 800, 138, 3, fill=(214, 84, 84))  # cursor block
    # tiny power dot, no logo
    c.ell(500, 474, 514, 488, fill=(120, 230, 160))


def tail(c):
    # striped tail curling up on the right, sampled smooth curve
    ctrl = [(820, 810), (950, 700), (946, 540), (856, 470)]
    path = []
    for i in range(41):
        u = i / 40
        x = ((1-u)**3*ctrl[0][0] + 3*(1-u)**2*u*ctrl[1][0]
             + 3*(1-u)*u*u*ctrl[2][0] + u**3*ctrl[3][0])
        y = ((1-u)**3*ctrl[0][1] + 3*(1-u)**2*u*ctrl[1][1]
             + 3*(1-u)*u*u*ctrl[2][1] + u**3*ctrl[3][1])
        path.append((x, y))
    c.line(path, FUR, 62)
    c.line(path, FUR_LIGHT, 40)
    for idx in (10, 19, 28):  # soft bands across the tail
        x, y = path[idx]
        c.line([(x - 24, y + 14), (x + 22, y - 16)], FUR_DARK, 13)
    c.ell(826, 440, 886, 500, fill=FUR)  # rounded tip, same fur


def ears(c):
    # left ear, slightly flattened sideways in alarm
    c.poly([(300, 430), (252, 252), (452, 332)], fill=FUR)
    c.poly([(312, 402), (286, 296), (420, 346)], fill=PINK)
    # right ear upright
    c.poly([(724, 430), (772, 246), (572, 332)], fill=FUR)
    c.poly([(712, 402), (738, 292), (604, 346)], fill=PINK)
    # ear tufts
    for x, y, dx in [(262, 262, -22), (762, 256, 22)]:
        c.line([(x, y), (x + dx, y - 34)], FUR_DARK, 6)
        c.line([(x + 14, y + 6), (x + dx + 10, y - 24)], FUR_DARK, 5)


def head(c):
    # big round head dominating the frame
    c.ell(258, 300, 766, 756, fill=FUR)
    # cheek fluff points
    for side in (-1, 1):
        cx = 512 + side * 238
        for i, dy in enumerate((-30, 26, 82)):
            c.poly([(cx, 560 + dy),
                    (cx + side * 62, 588 + dy),
                    (cx - side * 6, 624 + dy)], fill=FUR)
    # pale muzzle + chin
    c.ell(386, 586, 638, 738, fill=CREAM)
    # tabby forehead stripes (the classic M)
    for dx, tilt in [(-96, -18), (-34, -6), (34, 6), (96, 18)]:
        c.line([(512 + dx, 330), (512 + dx + tilt, 424)], FUR_DARK, 17)
    # cheek stripes
    for side in (-1, 1):
        for i in range(3):
            y = 540 + i * 44
            c.line([(512 + side * 244, y), (512 + side * 168, y + 14)],
                   FUR_DARK, 12)


def face(c):
    # raised innocent brows
    c.arc(330, 428, 478, 520, 205, 335, FUR_DARK, 13)
    c.arc(546, 428, 694, 520, 205, 335, FUR_DARK, 13)
    # huge round eyes, pupils slid up-and-away: "who, me?"
    for cx in (404, 620):
        c.ell(cx - 74, 452, cx + 74, 600, fill=(252, 252, 248))
        c.ell(cx - 52, 466, cx + 52, 590, fill=EYE_GREEN)
        c.ell(cx - 24, 478, cx + 24, 578, fill=INK)          # pupil
        c.ell(cx - 34, 482, cx - 4, 514, fill=(255, 255, 255))  # glint
        c.ell(cx + 12, 540, cx + 30, 558, fill=(255, 255, 255, 200))
        c.arc(cx - 74, 452, cx + 74, 600, 0, 360, INK, 7)     # rim
    # nose + tiny flat "nope" mouth
    c.poly([(486, 622), (538, 622), (512, 650)], fill=PINK_DARK)
    c.line([(512, 650), (512, 668)], INK, 6)
    c.arc(462, 640, 512, 692, 20, 160, INK, 7)
    c.arc(512, 640, 562, 692, 20, 160, INK, 7)
    # whiskers fanned wide
    for side in (-1, 1):
        for i, dy in enumerate((-26, 4, 34)):
            x0 = 512 + side * 92
            c.line([(x0, 636 + dy // 2),
                    (512 + side * 300, 612 + dy)], (245, 245, 240, 220), 5)
    # guilty sweat drops flying off
    for x, y, sc in [(116, 356, 1.0), (908, 330, 0.85)]:
        c.poly([(x, y - 34 * sc), (x - 17 * sc, y + 12 * sc),
                (x + 17 * sc, y + 12 * sc)], fill=(150, 216, 240))
        c.ell(x - 17 * sc, y - 2 * sc, x + 17 * sc, y + 30 * sc,
              fill=(150, 216, 240))


def keyboard(c):
    # chunky trapezoid board the cat is sprawled across
    c.poly([(96, 756), (928, 756), (986, 972), (38, 972)], fill=KB_BODY)
    c.poly([(96, 756), (928, 756), (940, 800), (84, 800)], fill=(70, 76, 92))
    # keycap grid in loose perspective: rows widen toward the viewer
    rows = [(776, 34, 13), (820, 40, 13), (870, 47, 12), (926, 40, 9)]
    glow_at = {(2, 9), (2, 10), (3, 7)}  # mashed keys under the planted paw
    for r, (y, h, n) in enumerate(rows):
        margin = 108 - r * 14
        span = W - 2 * margin
        kw = span / n
        for i in range(n):
            x = margin + i * kw
            if r == 3 and i in (3, 4, 5):   # long spacebar-ish key
                if i > 3:
                    continue
                wdt = kw * 3 - 10
            else:
                wdt = kw - 10
            pressed = (r, i) in glow_at
            drop = 7 if pressed else 0
            c.rr(x + 5, y + 6 + drop, x + 5 + wdt, y + h + drop, 8,
                 fill=KEY_SHADE)
            c.rr(x + 5, y + drop, x + 5 + wdt, y + h - 6 + drop, 8,
                 fill=KEY_GLOW if pressed else KEY)
            if not pressed:  # blank legend dot, never a letter
                cx, cy = x + 5 + wdt / 2, y + h / 2 - 3
                c.ell(cx - 4, cy - 4, cx + 4, cy + 4, fill=(150, 148, 140))
    # amber light spilling from the mashed keys
    spill = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    sd = ImageDraw.Draw(spill)
    sd.ellipse(box(640, 800, 940, 990), fill=(255, 190, 60, 90))
    base = c.img.convert("RGBA")
    c.img = Image.alpha_composite(
        base, spill.filter(ImageFilter.GaussianBlur(s(28)))).convert("RGB")
    c.d = ImageDraw.Draw(c.img, "RGBA")


def paws(c):
    # raised left paw, pads out: the universal "wasn't me"
    c.line([(330, 720), (216, 596)], FUR, 86)
    c.line([(330, 720), (216, 596)], FUR_LIGHT, 58)
    c.ell(150, 478, 286, 618, fill=FUR_LIGHT)
    c.ell(150, 478, 286, 618, outline=FUR_DARK, width=int(s(5)))
    c.ell(186, 540, 250, 596, fill=PINK)               # main pad
    for dx, dy in [(-42, -6), (-15, -26), (15, -26), (42, -6)]:
        c.ell(218 + dx - 15, 512 + dy - 19, 218 + dx + 15, 512 + dy + 19,
              fill=PINK)                                # toe beans
    # denial wave arcs beside the raised paw
    for r in (86, 122):
        c.arc(218 - r, 548 - r, 218 + r, 548 + r, 140, 235,
              (255, 255, 255, 190), 8)
    # planted right foreleg reaching down onto the glowing keys
    c.line([(664, 706), (792, 858)], FUR, 92)
    c.line([(664, 706), (792, 858)], FUR_LIGHT, 62)
    for t in (0.38, 0.62):  # leg stripes across the foreleg
        x = 664 + 128 * t
        y = 706 + 152 * t
        c.line([(x - 24, y + 20), (x + 24, y - 20)], FUR_DARK, 10)
    # paw squashed flat over the lit keys, toes splayed
    c.ell(712, 828, 896, 942, fill=FUR_LIGHT)
    c.ell(712, 828, 896, 942, outline=FUR_DARK, width=int(s(5)))
    for i in range(4):  # splayed toes along the front edge of the paw
        x = 742 + i * 42
        c.arc(x - 19, 872, x + 19, 936, 15, 165, FUR_DARK, 5)  # toe curve


def popped_keycaps(c):
    # three keycaps launched into the air, tumbling, with motion ticks
    for x, y, ang, sc in [(128, 700, -24, 1.0), (884, 668, 30, 0.85),
                          (806, 756, 12, 0.7)]:
        cap = Image.new("RGBA", (int(s(96 * sc)), int(s(96 * sc))), (0, 0, 0, 0))
        cd = ImageDraw.Draw(cap)
        cd.rounded_rectangle([s(6), s(14), s(90 * sc), s(90 * sc)],
                             radius=s(14), fill=KEY_SHADE)
        cd.rounded_rectangle([s(6), s(6), s(90 * sc), s(80 * sc)],
                             radius=s(14), fill=KEY)
        cd.ellipse([s(40 * sc), s(34 * sc), s(56 * sc), s(50 * sc)],
                   fill=(150, 148, 140))
        cap = cap.rotate(ang, expand=True, resample=Image.BICUBIC)
        c.img.paste(cap, (int(s(x)), int(s(y))), cap)
        c.d = ImageDraw.Draw(c.img, "RGBA")
        for dx in (-16, 22):
            c.line([(x + 40 + dx, y + 104), (x + 34 + dx, y + 140)],
                   (255, 255, 255, 170), 7)


def main():
    rng = random.Random(20261217)
    c = Canvas()
    background(c)
    monitor(c, rng)
    tail(c)
    # body mass behind the keyboard, chest spilling over its top edge
    c.ell(286, 612, 738, 856, fill=FUR)
    c.ell(404, 668, 620, 842, fill=FUR_LIGHT)
    ears(c)
    head(c)
    face(c)
    keyboard(c)
    paws(c)
    popped_keycaps(c)
    img = c.img.resize((W, H), Image.LANCZOS)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT, optimize=True)
    print(f"wrote {OUT}: {img.size[0]}x{img.size[1]}, "
          f"{os.path.getsize(OUT)} bytes")


if __name__ == "__main__":
    main()
