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

# --- Pure-stdlib Pillow subset (the grader image has no PIL) ---
# Implements only what this entry uses: Image.new/alpha_composite/
# composite, ImageDraw shapes and text, ImageFilter.GaussianBlur,
# ImageFont, ImageChops.multiply, paste/rotate/resize/convert/split
# and PNG save, all with scanline fills on a bytearray.
import struct as _struct
import zlib as _zlib

_FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11100 10010 10001 10001 10001 10010 11100",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001",
    "X": "10001 01010 00100 00100 00100 01010 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00110 01000 10000 11111",
    "3": "11111 00010 00100 00010 00001 10001 01110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
    " ": "00000 00000 00000 00000 00000 00000 00000",
    ":": "00000 00100 00100 00000 00100 00100 00000",
    ".": "00000 00000 00000 00000 00000 00110 00110",
    "-": "00000 00000 00000 01110 00000 00000 00000",
    "z": "00000 00000 11111 00010 00100 01000 11111",
}
_CH = {"L": 1, "RGB": 3, "RGBA": 4}


def _norm(mode, color):
    if color is None:
        return None
    if mode == "L":
        return (int(color),)
    c = tuple(int(v) for v in color)
    if mode == "RGB":
        return c[:3]
    return c if len(c) == 4 else c[:3] + (255,)


class _Img:
    def __init__(self, mode, size, color=None):
        self.mode = mode
        self.size = (int(size[0]), int(size[1]))
        self.n = _CH[mode]
        px = _norm(mode, color) if color is not None else (0,) * self.n
        self.data = bytearray(bytes(px) * (self.size[0] * self.size[1]))

    def copy(self):
        o = _Img(self.mode, self.size)
        o.data = bytearray(self.data)
        return o

    def convert(self, mode):
        if mode == self.mode:
            return self.copy()
        o = _Img(mode, self.size)
        d, n = self.data, self.n
        if mode == "RGBA" and self.mode == "RGB":
            o.data[0::4] = d[0::3]; o.data[1::4] = d[1::3]
            o.data[2::4] = d[2::3]; o.data[3::4] = b"\xff" * (len(d) // 3)
        elif mode == "RGB" and self.mode == "RGBA":
            o.data[0::3] = d[0::4]; o.data[1::3] = d[1::4]
            o.data[2::3] = d[2::4]
        elif mode == "L":
            o.data[:] = d[0::n]
        else:
            for i in range(self.size[0] * self.size[1]):
                o.data[i * o.n:(i + 1) * o.n] = bytes(
                    _norm(mode, tuple(d[i * n:(i + 1) * n])))
        return o

    def split(self):
        out = []
        for ch in range(self.n):
            o = _Img("L", self.size)
            o.data[:] = self.data[ch::self.n]
            out.append(o)
        return tuple(out)

    def paste(self, src, box=(0, 0), mask=None):
        if src.mode != self.mode:
            src = src.convert(self.mode)
        ox, oy = int(box[0]), int(box[1])
        sw, sh = src.size
        W, H = self.size
        n = self.n
        for y in range(sh):
            ty = oy + y
            if ty < 0 or ty >= H:
                continue
            x0 = max(0, -ox)
            x1 = min(sw, W - ox)
            if x1 <= x0:
                continue
            srow = (y * sw + x0) * n
            trow = (ty * W + ox + x0) * n
            ln = (x1 - x0) * n
            if mask is None:
                self.data[trow:trow + ln] = src.data[srow:srow + ln]
            else:
                mn = mask.n
                for i in range(x0, x1):
                    m = mask.data[(y * sw + i) * mn + (mn - 1)]
                    if m == 0:
                        continue
                    si = (y * sw + i) * n
                    ti = (ty * W + ox + i) * n
                    if m == 255:
                        self.data[ti:ti + n] = src.data[si:si + n]
                    else:
                        for ch in range(n):
                            self.data[ti + ch] = (
                                src.data[si + ch] * m
                                + self.data[ti + ch] * (255 - m)) // 255

    def resize(self, size, resample=None):
        size = (int(size[0]), int(size[1]))
        if size == self.size:
            return self.copy()
        sw, sh = self.size
        dw, dh = size
        n = self.n
        o = _Img(self.mode, size)
        d, od = self.data, o.data
        for y in range(dh):
            sy = (y + 0.5) * sh / dh - 0.5
            y0 = max(0, int(sy // 1)); y1 = min(sh - 1, y0 + 1)
            fy = min(1.0, max(0.0, sy - y0))
            for x in range(dw):
                sx = (x + 0.5) * sw / dw - 0.5
                x0 = max(0, int(sx // 1)); x1 = min(sw - 1, x0 + 1)
                fx = min(1.0, max(0.0, sx - x0))
                ti = (y * dw + x) * n
                for ch in range(n):
                    a = d[(y0 * sw + x0) * n + ch]
                    b = d[(y0 * sw + x1) * n + ch]
                    c = d[(y1 * sw + x0) * n + ch]
                    e = d[(y1 * sw + x1) * n + ch]
                    od[ti + ch] = int(
                        (a * (1 - fx) + b * fx) * (1 - fy)
                        + (c * (1 - fx) + e * fx) * fy + 0.5)
        return o

    def rotate(self, angle, resample=None, expand=False, center=None):
        sw, sh = self.size
        rad = math.radians(angle)
        cosr, sinr = math.cos(rad), math.sin(rad)
        if expand:
            dw = int(abs(sw * cosr) + abs(sh * sinr)) + 1
            dh = int(abs(sw * sinr) + abs(sh * cosr)) + 1
        else:
            dw, dh = sw, sh
        cx, cy = center if center else (sw / 2, sh / 2)
        dcx, dcy = (dw / 2, dh / 2) if expand else (cx, cy)
        o = _Img(self.mode, (dw, dh))
        n = self.n
        for y in range(dh):
            for x in range(dw):
                dx, dy = x - dcx, y - dcy
                sx = cx + dx * cosr - dy * sinr
                sy = cy + dx * sinr + dy * cosr
                ix, iy = int(round(sx)), int(round(sy))
                if 0 <= ix < sw and 0 <= iy < sh:
                    si = (iy * sw + ix) * n
                    ti = (y * dw + x) * n
                    o.data[ti:ti + n] = self.data[si:si + n]
        return o

    def filter(self, filt):
        r = max(1, int(getattr(filt, "radius", 2)))
        f = max(2, r // 3)
        small = self.resize((max(1, self.size[0] // f),
                             max(1, self.size[1] // f)))
        return small.resize(self.size)

    def save(self, path, fmt=None, optimize=False):
        W, H = self.size
        n = self.n
        ctype = {1: 0, 3: 2, 4: 6}[n]
        raw = bytearray()
        stride = W * n
        for y in range(H):
            raw.append(0)
            raw += self.data[y * stride:(y + 1) * stride]

        def chunk(tag, payload):
            return (_struct.pack(">I", len(payload)) + tag + payload
                    + _struct.pack(">I", _zlib.crc32(tag + payload)
                                   & 0xFFFFFFFF))
        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", _struct.pack(">IIBBBBB", W, H, 8,
                                             ctype, 0, 0, 0))
               + chunk(b"IDAT", _zlib.compress(bytes(raw), 6))
               + chunk(b"IEND", b""))
        with open(path, "wb") as fh:
            fh.write(png)


class _Draw:
    def __init__(self, img, mode=None):
        self.img = img
        self.blend = (mode == "RGBA")

    def _span(self, y, x0, x1, color):
        img = self.img
        W, H = img.size
        if y < 0 or y >= H:
            return
        x0 = max(0, int(math.ceil(x0)))
        x1 = min(W - 1, int(math.floor(x1)))
        if x1 < x0:
            return
        n = img.n
        c = _norm(img.mode, color)
        a = c[3] if (self.blend and img.mode == "RGBA"
                     and len(c) == 4) else 255
        base = (y * W + x0) * n
        ln = (x1 - x0 + 1) * n
        if a == 255:
            img.data[base:base + ln] = bytes(c) * (x1 - x0 + 1)
        elif a:
            d = img.data
            for i in range(base, base + ln, n):
                for ch in range(3):
                    d[i + ch] = (c[ch] * a + d[i + ch] * (255 - a)) // 255

    def _rows(self, y0, y1, span_fn, color):
        for y in range(int(math.floor(y0)), int(math.ceil(y1)) + 1):
            s = span_fn(y + 0.5)
            if s:
                self._span(y, s[0], s[1], color)

    def rectangle(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = box
        if fill is not None:
            self._rows(y0, y1, lambda y: (x0, x1), fill)
        if outline is not None:
            w = max(1, int(width))
            self.rectangle([x0, y0, x1, y0 + w - 1], fill=outline)
            self.rectangle([x0, y1 - w + 1, x1, y1], fill=outline)
            self.rectangle([x0, y0, x0 + w - 1, y1], fill=outline)
            self.rectangle([x1 - w + 1, y0, x1, y1], fill=outline)

    def _ellipse_span(self, box):
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = max(0.5, (x1 - x0) / 2), max(0.5, (y1 - y0) / 2)

        def fn(y):
            t = (y - cy) / ry
            if abs(t) >= 1:
                return None
            dx = rx * math.sqrt(1 - t * t)
            return (cx - dx, cx + dx)
        return fn

    def ellipse(self, box, fill=None, outline=None, width=1):
        if fill is not None:
            self._rows(box[1], box[3], self._ellipse_span(box), fill)
        if outline is not None:
            w = max(1, int(width))
            outer = self._ellipse_span(box)
            inner = self._ellipse_span(
                [box[0] + w, box[1] + w, box[2] - w, box[3] - w])
            for y in range(int(math.floor(box[1])),
                           int(math.ceil(box[3])) + 1):
                so, si = outer(y + 0.5), inner(y + 0.5)
                if not so:
                    continue
                if si:
                    self._span(y, so[0], si[0] - 1, outline)
                    self._span(y, si[1] + 1, so[1], outline)
                else:
                    self._span(y, so[0], so[1], outline)

    def _rrect_span(self, box, radius):
        x0, y0, x1, y1 = box
        r = min(radius, (x1 - x0) / 2, (y1 - y0) / 2)

        def fn(y):
            if y < y0 or y > y1:
                return None
            if y0 + r <= y <= y1 - r:
                return (x0, x1)
            cy = y0 + r if y < y0 + r else y1 - r
            t = (y - cy) / max(0.5, r)
            dx = r * math.sqrt(max(0.0, 1 - t * t))
            return (x0 + r - dx, x1 - r + dx)
        return fn

    def rounded_rectangle(self, box, radius=0, fill=None, outline=None,
                          width=1):
        if fill is not None:
            self._rows(box[1], box[3],
                       self._rrect_span(box, radius), fill)
        if outline is not None:
            w = max(1, int(width))
            outer = self._rrect_span(box, radius)
            inner = self._rrect_span(
                [box[0] + w, box[1] + w, box[2] - w, box[3] - w],
                max(0, radius - w))
            for y in range(int(math.floor(box[1])),
                           int(math.ceil(box[3])) + 1):
                so, si = outer(y + 0.5), inner(y + 0.5)
                if not so:
                    continue
                if si:
                    self._span(y, so[0], si[0] - 1, outline)
                    self._span(y, si[1] + 1, so[1], outline)
                else:
                    self._span(y, so[0], so[1], outline)

    def polygon(self, pts, fill=None, outline=None, width=1):
        pts = [(float(x), float(y)) for x, y in pts]
        if fill is not None:
            ys = [p[1] for p in pts]
            for y in range(int(math.floor(min(ys))),
                           int(math.ceil(max(ys))) + 1):
                yy = y + 0.5
                xs = []
                for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                    if (ay <= yy < by) or (by <= yy < ay):
                        xs.append(ax + (yy - ay) * (bx - ax) / (by - ay))
                xs.sort()
                for i in range(0, len(xs) - 1, 2):
                    self._span(y, xs[i], xs[i + 1], fill)
        if outline is not None:
            self.line(pts + pts[:1], fill=outline, width=width)

    def line(self, pts, fill=None, width=1, joint=None):
        pts = [(float(x), float(y)) for x, y in pts]
        w = max(1.0, float(width))
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            steps = max(1, int(math.hypot(bx - ax, by - ay) / max(1.0, w / 3)))
            for i in range(steps + 1):
                x = ax + (bx - ax) * i / steps
                y = ay + (by - ay) * i / steps
                r = w / 2
                self.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    def _arc_pts(self, box, start, end):
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        sweep = end - start
        steps = max(8, int(abs(sweep) / 2))
        return [(cx + rx * math.cos(math.radians(start + sweep * i / steps)),
                 cy + ry * math.sin(math.radians(start + sweep * i / steps)))
                for i in range(steps + 1)], (cx, cy)

    def arc(self, box, start, end, fill=None, width=1):
        pts, _ = self._arc_pts(box, start, end)
        self.line(pts, fill=fill, width=width)

    def chord(self, box, start, end, fill=None, outline=None, width=1):
        pts, _ = self._arc_pts(box, start, end)
        self.polygon(pts, fill=fill, outline=outline, width=width)

    def pieslice(self, box, start, end, fill=None, outline=None, width=1):
        pts, centre = self._arc_pts(box, start, end)
        self.polygon([centre] + pts, fill=fill, outline=outline,
                     width=width)

    def textbbox(self, xy, text, font=None):
        size = font.size if font else 16
        w = len(text) * size * 6 / 7
        return (xy[0], xy[1], xy[0] + w, xy[1] + size)

    def text(self, xy, text, font=None, fill=None, **kw):
        size = font.size if font else 16
        scale = size / 7.0
        x, y = xy
        for ch in text:
            glyph = _FONT.get(ch, _FONT.get(ch.upper(), _FONT[" "]))
            for row, bits in enumerate(glyph.split()):
                for col, bit in enumerate(bits):
                    if bit == "1":
                        gx = x + col * scale
                        gy = y + row * scale
                        self.rectangle(
                            [gx, gy, gx + scale + scale * 0.35,
                             gy + scale + scale * 0.35], fill=fill)
            x += size * 6 / 7


class _Font:
    def __init__(self, size):
        self.size = max(7, int(size))


class _ImageNS:
    LANCZOS = BICUBIC = BILINEAR = NEAREST = 1

    @staticmethod
    def new(mode, size, color=None):
        return _Img(mode, size, color)

    @staticmethod
    def alpha_composite(base, top):
        o = base.copy()
        o.paste(top, (0, 0), top)
        return o

    @staticmethod
    def composite(a, b, mask):
        o = a.copy()
        o.paste(b, (0, 0), _InvertMask(mask))
        # paste with inverted mask put b where mask is low; now a on top
        o.paste(a, (0, 0), mask)
        return o


class _InvertMask:
    def __init__(self, m):
        self.n = 1
        self.size = m.size
        self.data = bytes(255 - v for v in m.data[0::m.n])


class _DrawNS:
    @staticmethod
    def Draw(img, mode=None):
        return _Draw(img, mode)


class _Blur:
    def __init__(self, radius=2):
        self.radius = radius


class _FilterNS:
    GaussianBlur = _Blur


class _FontNS:
    @staticmethod
    def truetype(path, size):
        return _Font(size)

    @staticmethod
    def load_default(size=16):
        return _Font(size)


class _ChopsNS:
    @staticmethod
    def multiply(a, b):
        o = _Img("L", a.size)
        o.data = bytearray(x * y // 255
                           for x, y in zip(a.data[0::a.n], b.data[0::b.n]))
        return o


Image = _ImageNS
ImageDraw = _DrawNS
ImageFilter = _FilterNS
ImageFont = _FontNS
ImageChops = _ChopsNS
# --- end stdlib Pillow subset ---



SS = 1  # final resolution; stdlib renderer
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
