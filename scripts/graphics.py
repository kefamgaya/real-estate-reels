"""Draw pink and white, screen-fixed kinetic type and vector marks for zoom.py.

The drawing surface is a 1080 x 1920 BGR frame. Use one Graphics object
per timeline, with a JSON event list as in references/motion.md.
"""
import math
import pathlib
import functools

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parents[1] / 'assets' / 'fonts' / 'libass'

W, H = (1080, 1920)
P = (151, 64, 255)
B = (255, 255, 255)
D = (21, 8, 24)

def clamp(x):
    return min(1, max(0, x))

def ease(x):
    return 1 - (1 - clamp(x)) ** 3

def spring(x):
    u = clamp(x) - 1
    return 1 + 2.19 * u ** 3 + 1.19 * u ** 2

def mix(bg, m, c, alpha=1):
    a = cv2.cvtColor(m, cv2.COLOR_GRAY2BGR)
    if alpha < 0.995:
        a = cv2.convertScaleAbs(a, alpha=alpha)
    fore = cv2.multiply(a, (*c, 0), scale=1 / 255.0)
    cv2.add(cv2.multiply(bg, cv2.bitwise_not(a), scale=1 / 255.0), fore, dst=bg)

def maskput(bg, mask, x, y, c, alpha=1):
    x = int(round(x - mask.shape[1] / 2))
    y = int(round(y - mask.shape[0] / 2))
    x1 = max(0, x)
    y1 = max(0, y)
    x2 = min(W, x + mask.shape[1])
    y2 = min(H, y + mask.shape[0])
    if x1 >= x2 or y1 >= y2:
        return
    mix(bg[y1:y2, x1:x2], mask[y1 - y:y2 - y, x1 - x:x2 - x], c, alpha)

@functools.lru_cache(40)
def asset(label, style, size, limit):
    fname = {'i': 'InstrumentSerif-Italic', 'b': 'Montserrat-ExtraBold', 'r': 'Montserrat-Bold'}[style]
    font = ImageFont.truetype(str(ROOT / (fname + '.ttf')), size * 2)
    spacing = size * 2 * {'i': -0.014, 'b': -0.034, 'r': -0.023}[style]
    width = font.getlength(label) + spacing * (len(label) - 1)
    im = Image.new('L', (int(width + size * 3), int(size * 4)))
    draw = ImageDraw.Draw(im)
    for j, s in enumerate(label):
        xpos = size + font.getlength(label[:j + 1]) - font.getlength(s) + spacing * j
        draw.text((xpos, 0), s, font=font, fill=255, stroke_width=max(0, round(size * 0.012)) if style == 'i' else 0)
    im = im.crop(im.getbbox())
    scale = min(0.5, limit / im.width)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.Resampling.LANCZOS)
    border = 64
    base = Image.new('L', (im.width + 2 * border, im.height + 2 * border))
    base.paste(im, (border, border))
    shadow = base.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(4))
    halo = base.filter(ImageFilter.GaussianBlur(20))
    m = np.array(base)
    shadow = np.maximum(np.array(shadow) * 0.5, np.clip(np.array(halo) * 1.27, 0, 178)).astype('uint8')
    return (m, shadow, im.width, im.height)


class Graphics:
    def drawtext(self, s, x, y, style, size, c, limit=870, scale=1, op=1, blur=0, tilt=0):
        if op < 0.005:
            return
        m, sh, _, _ = asset(s, style, size, limit)
        if abs(scale - 1) > 0.003 or tilt:
            h, w = m.shape
            if tilt:
                mat = cv2.getRotationMatrix2D((w / 2, h / 2), tilt, scale)
                m = cv2.warpAffine(m, mat, (w, h))
                sh = cv2.warpAffine(sh, mat, (w, h))
            else:
                m = cv2.resize(m, None, fx=scale, fy=scale)
                sh = cv2.resize(sh, None, fx=scale, fy=scale)
        if blur > 1:
            m = cv2.blur(m, (1, int(blur)))
        maskput(self.F, sh, x, y + 6, D, 0.97 * op)
        maskput(self.F, m, x, y, c, op)

    def text(self, a, b, s, y=1198, size=105, c=B, style='b', mode='word', limit=868, x=535, tilt=0):
        if not a <= self.t < b:
            return
        p = clamp((self.t - a) / min(0.245, (b - a) * 0.46))
        q = clamp((self.t - b + 0.098) / 0.098) if mode != 'word' else 0
        v = ease(p)
        d = 1 - v
        a1 = clamp((self.t - a + 0.018) / 0.072) * (1 - q * q)
        z = 1
        if mode == 'word':
            y += 21 * d
            z = 0.96 + 0.04 * v
            a1 = clamp((self.t - a + 0.03) / 0.048)
        if mode == 'rise':
            y += 165 * (1 - spring(p))
            z = 0.95 + 0.05 * v
        if mode == 'left':
            x -= 245 * d
        if mode == 'right':
            x += 235 * d
        if mode == 'drop':
            y -= 90 * d
        if mode == 'hero':
            z = 0.62 + 0.38 * spring(p)
            y += 57 * d
        if mode == 'pop':
            z = 0.89 + 0.11 * spring(p)
        if mode == 'shrink':
            z = 1.2 - 0.2 * ease((self.t - a) / 0.34)
        self.drawtext(s, x, y - 34 * q * q, style, size, c, limit, z, a1, d * 13 + q * q * 26 if mode != 'word' else 0, tilt)

    def path(self, points, col=B, thick=7, alpha=1, reveal=1, glow=True):
        if reveal <= 0 or alpha <= 0:
            return
        pts = np.array(points[:max(2, int(len(points) * reveal))], np.float32)
        lo = (pts.min(0) - thick - 21).astype(int)
        hi = (pts.max(0) + thick + 21).astype(int)
        mask = np.zeros((hi[1] - lo[1], hi[0] - lo[0]), np.uint8)
        cv2.polylines(mask, [((pts - lo) * 4).astype('int32')], False, 255, thick, cv2.LINE_AA, 2)
        center = (lo + hi) / 2
        if glow:
            maskput(self.F, cv2.GaussianBlur(mask, (19, 19), 4), center[0], center[1] + 4, D, alpha * 0.7)
        maskput(self.F, mask, *center, col, alpha)

    def gleam(self, x, y, rad, alpha=1, col=B):
        if rad < 1:
            return
        r = math.ceil(rad + 3)
        m = np.zeros((2 * r, 2 * r), np.uint8)
        p = np.linspace(0, 2 * math.pi, 65)
        points = np.array([r + rad * 0.72 * np.cos(p) ** 3, r + rad * np.sin(p) ** 3]).T
        cv2.fillPoly(m, [np.int32(4 * points)], 255, cv2.LINE_AA, 2)
        maskput(self.F, m, x, y, col, alpha)

    def swoosh(self, x, y, half, p, alpha=1, c=P):
        u = np.linspace(0, 1, 110)
        q = list(zip(x - half + u * 2 * half, y - 58 * u + 41 * u ** 2))
        self.path(q, c, 9, alpha, ease(p))
        if p > 0.34:
            self.path(list(zip(x - half * 0.78 + u * 1.31 * half, y + 12 - 26 * u + 8 * u * u)), c, 4, alpha * 0.87, ease((p - 0.34) * 1.5))

    def burst(self, x, y, start, end, size=1):
        u = ease((self.t - start) / 0.2)
        z = clamp((end - self.t) / 0.18)
        for i, ang in enumerate([-0.12, -0.73, -1.29]):
            r = np.linspace(15 + (1 - z) * 63, 15 + u * [46, 74, 46][i], 16) * size
            if z > 0.02:
                self.path(list(zip(x + r * math.cos(ang), y + r * math.sin(ang))), B, 8, u * z)

    def ordinal(self, start, end, num):
        if not start <= self.t < end:
            return
        k = clamp((self.t - start) / 0.32)
        q = clamp((end - self.t) / 0.19)
        u = spring(k)
        op = clamp(k * 3) * q
        x = 166 - 180 * (1 - ease(k)) - 50 * (1 - q) ** 2
        y = 713 + 33 * (1 - u)
        self.drawtext(str(num), x, y, 'b', 214, B, 186, 0.8 + 0.2 * u, op, 0, 5)
        ang = np.linspace(2.23, 8.84, 134)
        self.path(list(zip(x + 115 * np.cos(ang) + 17 * np.sin(ang), y + 125 * np.sin(ang) - 38 * np.cos(ang))), P, 10, op, ease((self.t - start - 0.06) / 0.44))
        self.gleam(x + 94, y - 101, 33 * max(0, math.sin(math.pi * clamp((self.t - start - 0.1) / 0.75))), op)

    def amount(self, a, b, number, currency):
        if not a <= self.t < b:
            return
        y = 1209
        target = 694 if len(number) > 6 else 632 if len(number) == 6 else 556
        _, _, width, height = asset(number, 'b', 206, target)
        prefix = asset(currency, 'i', 144, 134)[2]
        start = 536 - (width + prefix + 28) / 2
        q = clamp((b - self.t) / 0.1)
        k = clamp((self.t - a) / 0.245)
        op = clamp((self.t - a + 0.024) / 0.09) * q
        self.drawtext(currency, start + prefix / 2 - 50 * (1 - ease(k)), y + 20, 'i', 144, B, 134, 1, op)
        self.drawtext(number, start + prefix + 28 + width / 2, y + 80 * (1 - spring(k)), 'b', 206, P, target, 1.035 - 0.035 * spring(k), op, 19 * (1 - ease(k)))
        if self.t > a + 0.095:
            u = (self.t - a - 0.095) / 0.39
            self.swoosh(start + prefix + 28 + width / 2, y + height / 2 + 42, width * 0.45, u, op, B)
        if self.t > a + 0.12:
            self.gleam(start + width + prefix + 27, y - height * 0.5 - 10, 43 * math.sin(math.pi * clamp((self.t - a - 0.12) / 0.58)), op)

    def paper(self, a, b, kind):
        if not a <= self.t < b:
            return
        k = clamp((self.t - a) / 0.25)
        q = clamp((b - self.t) / 0.15)
        u = spring(k)
        op = clamp(k * 2.7) * q
        cx = 168 - 100 * (1 - u)
        cy = 712 - 40 * (1 - q)

        def stroke(p, co=B, w=8):
            arr = []
            for m, n in zip(p, p[1:]):
                for v in np.linspace(0, 1, 12):
                    x, y = (1 - v) * np.array(m) + v * np.array(n)
                    arr.append((cx + u * (x + 0.115 * y), cy + u * (y - 0.115 * x)))
            self.path(arr, co, w, op)
        if kind == 'doc':
            stroke([(-62, -85), (27, -85), (65, -49), (65, 87), (-62, 87), (-62, -85)])
            stroke([(27, -85), (27, -49), (65, -49)])
            for b0 in [-36, -10, 15]:
                stroke([(-34, b0), (16 if b0 == -36 else 39, b0)], B, 6)
            stroke([(-32, 49), (-19, 61), (19, 30)], P, 11)
        elif kind == 'hall':
            stroke([(-87, -34), (0, -85), (87, -34), (-87, -34)], P, 11)
            for px in [-64, -21, 21, 64]:
                stroke([(px, -15), (px, 60)], B, 10)
            stroke([(-78, 67), (78, 67)], B, 9)
            stroke([(-94, 84), (94, 84)], P, 9)
        elif kind == 'plane':
            stroke([(-93, -17), (85, -86), (27, 86), (-14, 29), (-93, -17)], B, 10)
            stroke([(85, -86), (-14, 29), (-22, 73), (5, 51)], P, 9)
        elif kind == 'pin':
            coords = [(0, 98), (-55, 4)] + [(61 * math.cos(x), 61 * math.sin(x) - 25) for x in np.linspace(2.7, 6.72, 42)] + [(0, 98)]
            stroke(coords, P, 13)
            stroke([(21 * math.cos(x), 21 * math.sin(x) - 25) for x in np.linspace(0, 6.29, 36)], B, 8)
        self.gleam(cx + 79, cy - 83, 26 * math.sin(math.pi * clamp((self.t - a - 0.15) / 0.66)), op)

    def __init__(self, events):
        """Validate the full timeline before encoding any frames."""
        self.events = []
        for i, (start, end, kind, *args) in enumerate(events):
            if not (0 <= start < end and math.isfinite(end)):
                raise ValueError(f"Invalid interval at event {i}")
            if kind == "number":
                n, = args
                if type(n) is not int or not 1 <= n <= 99:
                    raise ValueError("Use an integer list number, 1 to 99.")
            elif kind == "icon":
                icon, = args
                if icon not in ("pin", "hall", "doc", "plane"):
                    raise ValueError("Unknown icon.")
            elif kind == "amount":
                value, prefix = args
                if not all(isinstance(v, str) and v.strip() for v in args):
                    raise ValueError("Specify both the number and currency as strings.")
            elif kind == "text":
                value, face, color, y, size, motion = args
                if not isinstance(value, str) or not value.strip() or "\n" in value:
                    raise ValueError("Each text cue should be a single, nonempty line.")
                if type(size) is not int or not 20 <= size <= 300 or not 0 <= y < H:
                    raise ValueError("Check the vertical center and font size.")
                if motion not in ("word", "rise", "left", "right", "drop", "hero", "pop", "shrink"):
                    raise ValueError("Unknown text movement.")
                style = {"bold":"r", "extra":"b", "italic":"i"}[face]
                ink = {"white":B, "pink":P}[color]
                args = [value, y, size, ink, style, motion]
            elif kind in ("rays", "underline"):
                x, y = args[:2]
                if not (0 <= x < W and 0 <= y < H):
                    raise ValueError("Keep the mark inside the frame.")
                if kind == "underline":
                    x, y, half = args
                    if not 0 < half <= min(x, W-x):
                        raise ValueError("Invalid underline half-width.")
                elif len(args) != 2:
                    raise ValueError("Rays need x and y coordinates.")
            else:
                raise ValueError(f"Unknown effect {kind!r} at event {i}")
            self.events.append((start, end, kind, args))

    def apply(self, frame, time):
        """Draw in place, in timeline order, after the camera transform."""
        self.F, self.t = frame, time
        for start, end, kind, args in self.events:
            if not start <= time < end:
                continue
            if kind == "number":
                self.ordinal(start, end, *args)
            elif kind == "amount":
                self.amount(start, end, *args)
            elif kind == "icon":
                self.paper(start, end, *args)
            elif kind == "text":
                self.text(start, end, *args)
            elif kind == "rays":
                self.burst(*args, start, end)
            elif kind == "underline":
                self.swoosh(*args, (time-start)/0.39, clamp((end-time)/0.1), B)
        return frame
