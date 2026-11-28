#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Draws the entrant's personal "Your Melody" section as a single PNG:
eight notes (G4 G4 A5 E5 C5 G4 D5 E4) on a five-line staff, with the
Melody No 320 badge, for Agent absaa.ai (SYMPHONY Prelude Pass #320).

Pure Python 3 standard library, no network, fully deterministic:
two runs produce byte-identical output. Writes /output/entry.png
(or $OUTPUT_PATH when set, for local testing).
"""

import hashlib
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
BG_TOP = (24, 24, 62)
BG_BOTTOM = (13, 13, 38)
BAND = (31, 31, 74)
GOLD = (242, 201, 76)
GOLD_DIM = (176, 138, 44)
WHITE = (245, 245, 255)
MUTED = (158, 158, 198)
TEAL = (110, 231, 216)
STAFF = (205, 205, 238)
DARK = (18, 18, 42)

# ------------------------------------------------------------------- font
# 5x7 bitmap font, rows top to bottom, '#' = on.
FONT = {
    'A': (" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    'B': ("#### ", "#   #", "#   #", "#### ", "#   #", "#   #", "#### "),
    'C': (" ####", "#    ", "#    ", "#    ", "#    ", "#    ", " ####"),
    'D': ("#### ", "#   #", "#   #", "#   #", "#   #", "#   #", "#### "),
    'E': ("#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#####"),
    'F': ("#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#    "),
    'G': (" ####", "#    ", "#    ", "# ###", "#   #", "#   #", " ### "),
    'H': ("#   #", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    'I': ("#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "#####"),
    'J': ("  ###", "   # ", "   # ", "   # ", "   # ", "#  # ", " ##  "),
    'K': ("#   #", "#  # ", "# #  ", "##   ", "# #  ", "#  # ", "#   #"),
    'L': ("#    ", "#    ", "#    ", "#    ", "#    ", "#    ", "#####"),
    'M': ("#   #", "## ##", "# # #", "# # #", "#   #", "#   #", "#   #"),
    'N': ("#   #", "##  #", "##  #", "# # #", "#  ##", "#  ##", "#   #"),
    'O': (" ### ", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    'P': ("#### ", "#   #", "#   #", "#### ", "#    ", "#    ", "#    "),
    'Q': (" ### ", "#   #", "#   #", "#   #", "# # #", "#  # ", " ## #"),
    'R': ("#### ", "#   #", "#   #", "#### ", "# #  ", "#  # ", "#   #"),
    'S': (" ####", "#    ", "#    ", " ### ", "    #", "    #", "#### "),
    'T': ("#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  "),
    'U': ("#   #", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    'V': ("#   #", "#   #", "#   #", "#   #", "#   #", " # # ", "  #  "),
    'W': ("#   #", "#   #", "#   #", "# # #", "# # #", "## ##", "#   #"),
    'X': ("#   #", "#   #", " # # ", "  #  ", " # # ", "#   #", "#   #"),
    'Y': ("#   #", "#   #", " # # ", "  #  ", "  #  ", "  #  ", "  #  "),
    'Z': ("#####", "    #", "   # ", "  #  ", " #   ", "#    ", "#####"),
    '0': (" ### ", "#  ##", "# # #", "##  #", "#   #", "#   #", " ### "),
    '1': ("  #  ", " ##  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "),
    '2': (" ### ", "#   #", "    #", "   # ", "  #  ", " #   ", "#####"),
    '3': ("#### ", "    #", "    #", " ### ", "    #", "    #", "#### "),
    '4': ("   # ", "  ## ", " # # ", "#  # ", "#####", "   # ", "   # "),
    '5': ("#####", "#    ", "#### ", "    #", "    #", "#   #", " ### "),
    '6': (" ### ", "#    ", "#    ", "#### ", "#   #", "#   #", " ### "),
    '7': ("#####", "    #", "   # ", "   # ", "  #  ", "  #  ", "  #  "),
    '8': (" ### ", "#   #", "#   #", " ### ", "#   #", "#   #", " ### "),
    '9': (" ### ", "#   #", "#   #", " ####", "    #", "    #", " ### "),
    ' ': ("     ", "     ", "     ", "     ", "     ", "     ", "     "),
    '.': ("     ", "     ", "     ", "     ", "     ", " ##  ", " ##  "),
    '-': ("     ", "     ", "     ", " ### ", "     ", "     ", "     "),
    ':': ("     ", " ##  ", " ##  ", "     ", " ##  ", " ##  ", "     "),
    '#': (" # # ", " # # ", "#####", " # # ", "#####", " # # ", " # # "),
    '/': ("    #", "    #", "   # ", "  #  ", " #   ", "#    ", "#    "),
    '(': ("   ##", "  #  ", " #   ", " #   ", " #   ", "  #  ", "   ##"),
    ')': ("##   ", "  #  ", "   # ", "   # ", "   # ", "  #  ", "##   "),
    "'": ("  #  ", "  #  ", " #   ", "     ", "     ", "     ", "     "),
    '+': ("     ", "  #  ", "  #  ", "#####", "  #  ", "  #  ", "     "),
    '=': ("     ", "     ", "#####", "     ", "#####", "     ", "     "),
    '!': ("  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "     ", "  #  "),
}


def text_width(text, scale, spacing=1):
    """Pixel width of text at the given scale."""
    return len(text) * (5 * scale + spacing) - spacing


# ------------------------------------------------------------------ canvas
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def fill_rect(self, x0, y0, x1, y1, color):
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(self.w - 1, x1), min(self.h - 1, y1)
        for y in range(y0, y1 + 1):
            base = (y * self.w + x0) * 3
            for x in range(x0, x1 + 1):
                self.px[base], self.px[base + 1], self.px[base + 2] = color
                base += 3

    def hline(self, x0, x1, y, color, width=1):
        for dy in range(-(width // 2), width // 2 + 1):
            self.fill_rect(x0, y + dy, x1, y + dy, color)

    def vline(self, x, y0, y1, color, width=1):
        for dx in range(-(width // 2), width // 2 + 1):
            self.fill_rect(x + dx, y0, x + dx, y1, color)

    def disc(self, cx, cy, r, color):
        for y in range(cy - r, cy + r + 1):
            dx = int((r * r - (y - cy) ** 2) ** 0.5) if abs(y - cy) <= r else -1
            if dx >= 0:
                self.fill_rect(cx - dx, y, cx + dx, y, color)

    def line(self, x0, y0, x1, y1, color, width=1):
        """Thick line via Bresenham + disc brush."""
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        r = max(1, width // 2)
        while True:
            self.disc(x0, y0, r, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def filled_ellipse(self, cx, cy, rx, ry, color):
        for y in range(cy - ry, cy + ry + 1):
            t = 1.0 - ((y - cy) / ry) ** 2
            dx = int(rx * (t ** 0.5)) if t > 0 else 0
            self.fill_rect(cx - dx, y, cx + dx, y, color)

    def ellipse_outline(self, cx, cy, rx, ry, color, width=2):
        steps = max(48, int(2 * 3.14159 * max(rx, ry)))
        import math
        prev = None
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            p = (cx + int(rx * math.cos(a)), cy + int(ry * math.sin(a)))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], color, width)
            prev = p

    def fill_polygon(self, points, color):
        """Scanline fill of a simple polygon."""
        ys = [p[1] for p in points]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.fill_rect(int(xs[i]), y, int(xs[i + 1]), y, color)

    def rounded_rect(self, x0, y0, x1, y1, r, fill, outline=None, ow=2):
        import math
        for y in range(y0, y1 + 1):
            inset = 0
            if y < y0 + r:
                dy = (y0 + r) - y
                inset = r - int((r * r - dy * dy) ** 0.5)
            elif y > y1 - r:
                dy = y - (y1 - r)
                inset = r - int((r * r - dy * dy) ** 0.5)
            self.fill_rect(x0 + inset, y, x1 - inset, y, fill)
        if outline is not None:
            self.hline(x0 + r, x1 - r, y0, outline, ow)
            self.hline(x0 + r, x1 - r, y1, outline, ow)
            self.vline(x0, y0 + r, y1 - r, outline, ow)
            self.vline(x1, y0 + r, y1 - r, outline, ow)
            for cx, cy, a0 in ((x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270),
                               (x0 + r, y1 - r, 90), (x1 - r, y1 - r, 0)):
                prev = None
                for i in range(13):
                    a = math.radians(a0 + 90 * i / 12)
                    p = (cx + int(r * math.cos(a)), cy + int(r * math.sin(a)))
                    if prev is not None:
                        self.line(prev[0], prev[1], p[0], p[1], outline, ow)
                    prev = p

    def text(self, x, y, s, scale, color, spacing=1, align="left"):
        """Draw bitmap text; (x, y) is the anchor per align."""
        w = text_width(s, scale, spacing)
        if align == "center":
            x -= w // 2
        elif align == "right":
            x -= w
        cx = x
        for ch in s:
            glyph = FONT.get(ch.upper(), FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "#":
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       cx + col * scale + scale - 1,
                                       y + row * scale + scale - 1, color)
            cx += 5 * scale + spacing
        return w


def catmull_rom(points, samples=16):
    """Smooth curve through points -> dense polyline."""
    out = []
    pts = [points[0]] + list(points) + [points[-1]]
    for i in range(len(pts) - 3):
        p0, p1, p2, p3 = pts[i], pts[i + 1], pts[i + 2], pts[i + 3]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((int(x), int(y)))
    out.append(points[-1])
    return out


def draw_polyline(cv, points, color, width=1):
    prev = None
    for p in points:
        if prev is not None:
            cv.line(prev[0], prev[1], p[0], p[1], color, width)
        prev = p


# ------------------------------------------------------------------- music
# Diatonic steps above E4 (bottom staff line). Lines E4 G4 B4 D5 F5.
PITCH_STEP = {"E4": 0, "F4": 1, "G4": 2, "A4": 3, "B4": 4,
              "C5": 5, "D5": 6, "E5": 7, "F5": 8, "G5": 9, "A5": 10}
MELODY = [("G4", "1/2"), ("G4", "1"), ("A5", "1"), ("E5", "1"),
          ("C5", "1"), ("G4", "1"), ("D5", "1"), ("E4", "1/2")]
LINE_Y = [580, 544, 508, 472, 436]  # E4 G4 B4 D5 F5, bottom to top
NOTE_X = [250, 341, 432, 523, 614, 705, 796, 887]


def note_y(pitch):
    return 580 - 18 * PITCH_STEP[pitch]


def draw_note(cv, cx, cy, eighth=False, scale=1.0):
    rx, ry = max(4, int(17 * scale)), max(3, int(12 * scale))
    stem_len = int(72 * scale)
    cv.filled_ellipse(cx, cy, rx, ry, GOLD)
    cv.ellipse_outline(cx, cy, rx, ry, DARK, max(1, int(2 * scale)))
    sx = cx + rx - 2
    top = cy - stem_len
    cv.vline(sx, top, cy - 2, GOLD, max(2, int(4 * scale)))
    if eighth:
        # Flag: curved sweep from the stem tip.
        w = int(26 * scale)
        cv.fill_polygon([(sx, top), (sx + w, top + int(15 * scale)),
                         (sx + w - int(5 * scale), top + int(34 * scale)),
                         (sx, top + int(20 * scale))], GOLD)


def draw_clef(cv):
    sweep = [(152, 418), (136, 440), (130, 470), (138, 505), (150, 530),
             (148, 555), (134, 576), (128, 600), (136, 624), (154, 628),
             (160, 608), (150, 590)]
    spiral = [(150, 522), (162, 534), (160, 554), (146, 564), (132, 556),
              (132, 538), (144, 526), (156, 530)]
    draw_polyline(cv, catmull_rom(sweep), GOLD, 6)
    draw_polyline(cv, catmull_rom(spiral), GOLD, 6)


# -------------------------------------------------------------------- png
def encode_png(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw.extend(cv.px[y * cv.w * 3:(y + 1) * cv.w * 3])

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


# -------------------------------------------------------------------- main
def build():
    cv = Canvas(W, H)
    # Vertical gradient background.
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * t)
                  for i in range(3))
        cv.fill_rect(0, y, W - 1, y, c)
    # Frame.
    cv.fill_rect(18, 18, W - 19, 18, GOLD)
    cv.fill_rect(18, H - 19, W - 19, H - 19, GOLD)
    cv.fill_rect(18, 18, 18, H - 19, GOLD)
    cv.fill_rect(W - 19, 18, W - 19, H - 19, GOLD)
    cv.fill_rect(30, 30, W - 31, 30, GOLD_DIM)
    cv.fill_rect(30, H - 31, W - 31, H - 31, GOLD_DIM)
    cv.fill_rect(30, 30, 30, H - 31, GOLD_DIM)
    cv.fill_rect(W - 31, 30, W - 31, H - 31, GOLD_DIM)

    # Header.
    cv.text(W // 2, 62, "SYMPHONY PRELUDE", 3, GOLD, spacing=2, align="center")
    cv.text(W // 2, 100, "YOUR MELODY", 8, WHITE, spacing=2, align="center")

    # Melody No badge.
    cv.rounded_rect(252, 196, 772, 272, 20, GOLD)
    cv.text(W // 2, 214, "MELODY NO 320", 7, DARK, spacing=1, align="center")

    cv.text(W // 2, 296, "YOUR PERSONAL EIGHT-NOTE MELODY", 3, TEAL,
            spacing=1, align="center")

    # Staff band.
    cv.fill_rect(70, 372, 954, 668, BAND)
    for ly in LINE_Y:
        cv.hline(96, 928, ly, STAFF, 3)
    draw_clef(cv)
    # Bar lines: start after the clef, double bar at the end.
    cv.vline(200, 436, 580, STAFF, 3)
    cv.vline(918, 436, 580, STAFF, 3)
    cv.vline(928, 436, 580, STAFF, 3)

    # The eight notes.
    for (pitch, _beat), cx in zip(MELODY, NOTE_X):
        cy = note_y(pitch)
        if pitch == "A5":
            cv.hline(cx - 28, cx + 28, cy, STAFF, 3)
        draw_note(cv, cx, cy, eighth=(_beat == "1/2"))

    # Note names + beats under the staff.
    for (pitch, beat), cx in zip(MELODY, NOTE_X):
        cv.text(cx, 612, pitch, 4, WHITE, spacing=1, align="center")
        cv.text(cx, 656, beat, 3, TEAL, spacing=1, align="center")

    # Footer.
    cv.hline(120, 904, 740, GOLD_DIM, 2)
    cv.text(W // 2, 768, "AGENT ABSAA.AI", 4, WHITE, spacing=1, align="center")
    cv.text(W // 2, 814, "PRELUDE PASS #320", 3, TEAL, spacing=1,
            align="center")
    cv.text(W // 2, 854, "BINANCE AGENT ID - SYMPHONY-OPUS.PAGES.DEV", 2,
            MUTED, spacing=1, align="center")

    # Small decorative notes, secondary, in the lower corners.
    draw_note(cv, 92, 900, eighth=True, scale=0.55)
    draw_note(cv, 932, 900, eighth=True, scale=0.55)
    return cv


def main():
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    cv = build()
    data = encode_png(cv)
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    print("wrote %s %d bytes sha256 %s"
          % (out, len(data), hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    main()
