#!/usr/bin/env python3
"""news-image-20261203 - "The World in One Day", Thursday 3 December 2026.

Draws a 1024x1024 newspaper front page with a hand-built 5x7 bitmap font.
Python 3.13, standard library only, no network access, deterministic output
(two runs produce byte-identical PNG files).

Layout: dark-navy masthead naming the day, then a 2 x 3 grid of six story
panels, each with a flat vector-style pictogram, a bold headline and a short
body so every story is clear from the image alone.
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
NAVY = (13, 27, 62)        # masthead
NAVY_DARK = (9, 19, 44)
PAPER = (250, 247, 240)    # page background
PANEL = (255, 255, 255)
INK = (18, 22, 32)
GOLD = (212, 160, 32)
RED = (178, 34, 34)
AMBER = (232, 151, 23)
GREY = (110, 116, 128)
LIGHT_GREY = (226, 228, 232)
BLUE = (31, 90, 160)
GREEN = (46, 139, 55)
TEAL = (14, 122, 120)

# ---------------------------------------------------------------- 5x7 font
# Each glyph is 7 rows of 5 cells; '#' is a set pixel. Written fresh here.
FONT = {
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '0': (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ',': (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    '-': (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    '(': ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ')': ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    '/': ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    '%': ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    '+': (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    '&': (".###.", "#...#", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    '$': ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    '=': (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '_': (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    '<': ("...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."),
    '>': (".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."),
    '*': (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
}

BLANK = (".....",) * 7


def glyph(ch):
    return FONT.get(ch, BLANK)


def text_width(text, scale):
    """Pixel width of text at the given scale (1px gap between glyphs)."""
    if not text:
        return 0
    return len(text) * (5 * scale + scale) - scale


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def fill_rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b

    def hline(self, x0, x1, y, color):
        if x0 > x1:
            x0, x1 = x1, x0
        self.fill_rect(x0, y, x1 - x0 + 1, 1, color)

    def vline(self, x, y0, y1, color):
        if y0 > y1:
            y0, y1 = y1, y0
        self.fill_rect(x, y0, 1, y1 - y0 + 1, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.fill_rect(x0 - thick // 2, y0 - thick // 2, thick, thick, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            half = int((r * r - dy * dy) ** 0.5)
            self.hline(cx - half, cx + half, yy, color)

    def ring(self, cx, cy, r, color, thick=3):
        for t in range(thick):
            rr = r - t
            for a in range(360):
                import math
                x = int(cx + rr * math.cos(math.radians(a)))
                y = int(cy + rr * math.sin(math.radians(a)))
                self.set(x, y, color)

    def fill_poly(self, pts, color):
        """Scanline polygon fill (pts = list of (x, y))."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    x = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
                    xs.append(x)
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(int(xs[i]), int(xs[i + 1]), y, color)

    # ------------------------------------------------------------ text
    def text(self, x, y, s, scale, color):
        s = s.upper()
        cx = x
        for ch in s:
            g = glyph(ch)
            for row in range(7):
                bits = g[row]
                for col in range(5):
                    if bits[col] == '#':
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, color)
            cx += 6 * scale
        return cx

    def text_centered(self, y, s, scale, color):
        x = (self.w - text_width(s.upper(), scale)) // 2
        return self.text(x, y, s, scale, color)

    def wrap(self, s, scale, max_w):
        """Word-wrap text to lines fitting max_w pixels."""
        words = s.upper().split(' ')
        lines, cur = [], ''
        for word in words:
            trial = (cur + ' ' + word).strip()
            if text_width(trial, scale) <= max_w:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines


# ---------------------------------------------------------------- pictograms
def pic_bitcoin(c, x, y, s):
    """Orange coin with a B."""
    c.disc(x + s // 2, y + s // 2, s // 2 - 4, (247, 147, 26))
    c.ring(x + s // 2, y + s // 2, s // 2 - 10, (255, 255, 255), 3)
    bx = x + (s - text_width('B', 7)) // 2
    by = y + (s - 7 * 7) // 2
    c.text(bx, by, 'B', 7, (255, 255, 255))


def pic_kyiv(c, x, y, s):
    """Building under a blast starburst."""
    c.fill_rect(x, y, s, s, (90, 30, 34))
    # blast star
    cx, cy = x + s // 2, y + 24
    for dx, dy in [(0, -18), (14, -12), (18, 0), (14, 12), (0, 18),
                   (-14, 12), (-18, 0), (-14, -12)]:
        c.line(cx, cy, cx + dx, cy + dy, GOLD, 4)
    c.disc(cx, cy, 7, GOLD)
    # building
    bx, by = x + 16, y + 46
    c.fill_rect(bx, by, s - 32, s - 46 - 6, (210, 205, 195))
    c.fill_rect(bx, by, s - 32, 6, RED)
    for wy in range(by + 12, y + s - 12, 14):
        for wx in range(bx + 8, x + s - 16, 14):
            c.fill_rect(wx, wy, 7, 8, GOLD)


def pic_nvidia(c, x, y, s):
    """Green chip with pins."""
    c.fill_rect(x, y, s, s, (18, 60, 22))
    cx, cy = x + s // 2, y + s // 2
    # pins
    for i in range(4):
        off = -27 + i * 18
        c.fill_rect(cx + off - 2, y + 6, 4, 14, (200, 200, 200))
        c.fill_rect(cx + off - 2, y + s - 20, 4, 14, (200, 200, 200))
        c.fill_rect(x + 6, cy + off - 2, 14, 4, (200, 200, 200))
        c.fill_rect(x + s - 20, cy + off - 2, 14, 4, (200, 200, 200))
    # chip body
    c.fill_rect(cx - 30, cy - 30, 60, 60, (118, 185, 0))
    c.fill_rect(cx - 22, cy - 22, 44, 44, (30, 30, 30))
    c.text(cx - text_width('AI', 3) // 2, cy - 10, 'AI', 3, (255, 255, 255))


def pic_tanker(c, x, y, s):
    """Tanker hull, mine blast and waves."""
    c.fill_rect(x, y, s, s, (16, 68, 110))
    cx, cy = x + s // 2, y + 30
    for dx, dy in [(0, -20), (16, -14), (20, 0), (16, 14), (0, 20),
                   (-16, 14), (-20, 0), (-16, -14)]:
        c.line(cx, cy, cx + dx, cy + dy, (255, 190, 40), 4)
    c.disc(cx, cy, 8, (255, 210, 60))
    # hull
    c.fill_poly([(x + 10, y + 58), (x + s - 10, y + 58),
                 (x + s - 22, y + 78), (x + 22, y + 78)], (40, 40, 44))
    c.fill_rect(x + 14, y + 48, 26, 10, (200, 60, 50))
    c.fill_rect(x + s - 40, y + 44, 22, 14, (220, 220, 220))
    # waves
    for wy in (y + s - 12, y + s - 6):
        for wx in range(x + 6, x + s - 6, 16):
            c.line(wx, wy, wx + 8, wy - 3, (140, 200, 240), 2)
            c.line(wx + 8, wy - 3, wx + 16, wy, (140, 200, 240), 2)


def pic_israel(c, x, y, s):
    """Parliament building with dome and flag poles."""
    c.fill_rect(x, y, s, s, (214, 228, 240))
    cx = x + s // 2
    # dome
    c.disc(cx, y + 34, 16, NAVY)
    c.fill_rect(cx - 16, y + 34, 32, 6, NAVY)
    # columns
    c.fill_rect(x + 14, y + 40, s - 28, 8, NAVY)
    for i in range(5):
        c.fill_rect(x + 18 + i * 15, y + 48, 8, 34, NAVY)
    c.fill_rect(x + 14, y + 82, s - 28, 6, NAVY)
    # flags planted on the roofline, flanking the dome
    c.vline(x + 8, y + 26, y + 42, RED)
    c.fill_rect(x + 8, y + 26, 14, 8, RED)
    c.vline(x + s - 8, y + 26, y + 42, BLUE)
    c.fill_rect(x + s - 22, y + 26, 14, 8, BLUE)


def pic_elnino(c, x, y, s):
    """Blazing sun over rising waves."""
    c.fill_rect(x, y, s, s, (240, 170, 40))
    cx, cy = x + s // 2, y + 34
    for a in range(0, 360, 30):
        import math
        x1 = int(cx + 24 * math.cos(math.radians(a)))
        y1 = int(cy + 24 * math.sin(math.radians(a)))
        x2 = int(cx + 34 * math.cos(math.radians(a)))
        y2 = int(cy + 34 * math.sin(math.radians(a)))
        c.line(x1, y1, x2, y2, (255, 240, 180), 4)
    c.disc(cx, cy, 20, (255, 220, 90))
    # waves
    for wy in (y + 68, y + 78, y + 88):
        for wx in range(x + 4, x + s - 4, 18):
            c.line(wx, wy, wx + 9, wy - 4, (16, 90, 160), 3)
            c.line(wx + 9, wy - 4, wx + 18, wy, (16, 90, 160), 3)


# ------------------------------------------------------------------- stories
STORIES = [
    {
        "tag": "MARKETS",
        "accent": AMBER,
        "pic": pic_bitcoin,
        "headline": "BITCOIN CRASHES",
        "fact": "BTC -12-14% IN 24H - CLOUDFLARE +12%",
        "body": ("Bitcoin hits a two-year low near $52,000, down 12-14% in a day, "
                 "after the US NSA warns AI could break crypto encryption. "
                 "Amazon, Anthropic and Google back a switch to post-quantum "
                 "security. Cloudflare jumps 12%."),
    },
    {
        "tag": "WAR IN UKRAINE",
        "accent": RED,
        "pic": pic_kyiv,
        "headline": "KYIV MALL HIT",
        "fact": "6 DEAD - 53 INJURED IN KYIV",
        "body": ("A Russian strike on a shopping centre in Kyiv's Obolon district "
                 "kills at least 6 and injures 53. Central Kyiv and the opera "
                 "house area are also hit. Germany summons Russia's ambassador "
                 "after its Kyiv embassy is damaged."),
    },
    {
        "tag": "TECH",
        "accent": GREEN,
        "pic": pic_nvidia,
        "headline": "HUANG TESTIFIES",
        "fact": "NVIDIA SHARES FALL ABOUT 3%",
        "body": ("Nvidia CEO Jensen Huang tells the US Senate he believes Nvidia "
                 "chips are being smuggled, and apologises for his affairs. "
                 "Nvidia shares fall about 3%."),
    },
    {
        "tag": "ENERGY",
        "accent": BLUE,
        "pic": pic_tanker,
        "headline": "HORMUZ TANKER MINE",
        "fact": "TANKER ABLAZE AFTER MINE BLAST",
        "body": ("An oil tanker explodes and catches fire after hitting a sea mine "
                 "while leaving the Strait of Hormuz. Iran's Revolutionary Guard "
                 "says it took an unauthorised southern route under US air cover."),
    },
    {
        "tag": "ISRAEL",
        "accent": TEAL,
        "pic": pic_israel,
        "headline": "EISENKOT CLOSER",
        "fact": "NETANYAHU COALITION UNDER THREAT",
        "body": ("PM-elect Gadi Eisenkot moves closer to ousting Benjamin Netanyahu "
                 "after a mutiny inside Naftali Bennett's party clears a "
                 "coalition bid."),
    },
    {
        "tag": "CLIMATE",
        "accent": (200, 90, 20),
        "pic": pic_elnino,
        "headline": "EL NINO RECORD",
        "fact": "STRONGEST EL NINO SINCE THE 1950S",
        "body": ("The UN weather agency confirms this year's El Nino is the "
                 "strongest since records began in the 1950s. Nepal confirms "
                 "nearly 4,000 people missing after August floods are dead, "
                 "lifting that toll to 5,366."),
    },
]


def draw_panel(c, px, py, pw, ph, story):
    c.fill_rect(px, py, pw, ph, PANEL)
    # accent top bar
    c.fill_rect(px, py, pw, 8, story["accent"])
    # thin border
    c.fill_rect(px, py, pw, 1, INK)
    c.fill_rect(px, py + ph - 1, pw, 1, INK)
    c.fill_rect(px, py, 1, ph, INK)
    c.fill_rect(px + pw - 1, py, 1, ph, INK)

    # pictogram, top-left
    pic_x, pic_y, pic_s = px + 16, py + 20, 96
    story["pic"](c, pic_x, pic_y, pic_s)

    # tag + headline to the right of the pictogram
    tx = px + 16 + pic_s + 14
    c.text(tx, py + 24, story["tag"], 2, story["accent"])
    head_lines = c.wrap(story["headline"], 3, pw - (tx - px) - 16)
    hy = py + 48
    for line in head_lines:
        c.text(tx, hy, line, 3, INK)
        hy += 24

    # body text, full width below the pictogram row
    body_lines = c.wrap(story["body"], 2, pw - 32)
    by = py + 20 + pic_s + 14
    for line in body_lines[:6]:
        c.text(px + 16, by, line, 2, INK)
        by += 17

    # key-fact strip pinned to the panel bottom
    c.fill_rect(px + 16, py + ph - 28, pw - 32, 2, story["accent"])
    c.text(px + 16, py + ph - 22, story["fact"], 2, story["accent"])


def main():
    c = Canvas(W, H, PAPER)

    # ------------------------------------------------------------ masthead
    c.fill_rect(0, 0, W, 160, NAVY)
    c.fill_rect(0, 160, W, 8, RED)
    c.text_centered(26, "THE WORLD IN ONE DAY", 5, (255, 255, 255))
    c.fill_rect(312, 86, 400, 3, GOLD)
    c.text_centered(102, "THURSDAY 3 DECEMBER 2026", 4, GOLD)
    c.text_centered(138, "SIX STORIES  -  ONE DAY  -  AROUND THE GLOBE",
                    1, (200, 205, 220))

    # ------------------------------------------------------------ grid
    margin, gap = 16, 12
    pw = (W - 2 * margin - gap) // 2
    ph = 264
    top = 180
    for i, story in enumerate(STORIES):
        row, col = divmod(i, 2)
        px = margin + col * (pw + gap)
        py = top + row * (ph + gap)
        draw_panel(c, px, py, pw, ph, story)

    # ------------------------------------------------------------ footer
    c.text_centered(1000,
                    "SOURCES: JUST SECURITY - INVESTOPEDIA - MORNINGSTAR - "
                    "OPENCHRONICLE - THIS.GUIDE",
                    1, GREY)

    # ------------------------------------------------------------ PNG out
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += c.px[y * W * 3:(y + 1) * W * 3]
    png = bytearray(b"\x89PNG\r\n\x1a\n")

    def chunk(ctype, data):
        png.extend(struct.pack(">I", len(data)))
        png.extend(ctype)
        png.extend(data)
        png.extend(struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF))

    chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    chunk(b"IEND", b"")

    # The grader runs with cwd "/" on a read-only filesystem and a writable
    # output dir (MAKEFUN_OUTPUT_DIR, usually /output): never write a bare
    # relative path, or the first open() fails and the run exits 1.
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or (
        "/output" if os.path.isdir("/output")
        else os.path.dirname(os.path.abspath(__file__)))
    out_path = os.path.join(out_dir, "entry.png")
    with open(out_path, "wb") as f:
        f.write(bytes(png))
    # The grader reads /output as another user: make the file world-readable.
    os.chmod(out_path, 0o644)
    print("wrote %s (%d bytes)" % (out_path, len(png)))


if __name__ == "__main__":
    main()
