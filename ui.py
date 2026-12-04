"""UI toolkit: themes (Midnight Blue / Muted Yellow), cached Pillow text,
rounded shapes, buttons and procedurally drawn icons."""
import math
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import config

W, H = 1280, 720

PALETTES = {  # RGB
    "dark": dict(bg=(11, 18, 45), bg2=(24, 38, 88), card=(28, 42, 98), hover=(46, 68, 146),
                 text=(234, 240, 255), muted=(150, 165, 208), accent=(79, 209, 197),
                 accent2=(255, 184, 76), good=(72, 214, 128), bad=(255, 92, 108), line=(70, 92, 162)),
    "light": dict(bg=(236, 226, 170), bg2=(226, 212, 146), card=(248, 241, 206), hover=(255, 251, 228),
                  text=(58, 52, 30), muted=(122, 112, 72), accent=(176, 112, 10),
                  accent2=(30, 96, 150), good=(40, 140, 80), bad=(196, 56, 56), line=(176, 156, 86)),
}


def theme():
    return config.get("general", "theme")


def is_dark():
    return theme() == "dark"


def pal(name):
    r, g, b = PALETTES[theme()][name]
    return (b, g, r)


def bgr(rgb):
    return (rgb[2], rgb[1], rgb[0])


def contrast(bgr):
    lum = 0.114 * bgr[0] + 0.587 * bgr[1] + 0.299 * bgr[2]
    return (20, 20, 20) if lum > 150 else (255, 255, 255)


def lighten(c, k=0.25):
    return tuple(int(v + (255 - v) * k) for v in c)


def clamp(v, a, b):
    return max(a, min(b, v))


def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    t = clamp(t, 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------- text
_FILES = {False: ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"],
          True: ["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"]}
_fonts, _sprites = {}, {}


def font(size, bold=False):
    key = (int(size), bold)
    if key not in _fonts:
        f = None
        for name in _FILES[bold]:
            try:
                f = ImageFont.truetype(name, int(size))
                break
            except OSError:
                continue
        if f is None:
            f = ImageFont.load_default(size=int(size))
        _fonts[key] = f
    return _fonts[key]


def text_w(s, size=22, bold=False):
    return int(font(size, bold).getlength(s))


def _sprite(s, size, bold):
    key = (s, size, bold)
    sp = _sprites.get(key)
    if sp is None:
        if len(_sprites) > 2000:
            _sprites.clear()
        f = font(size, bold)
        asc, desc = f.getmetrics()
        w, h = int(f.getlength(s)) + 6, asc + desc + 4
        im = Image.new("L", (w, h), 0)
        ImageDraw.Draw(im).text((3, 1), s, font=f, fill=255)
        sp = np.asarray(im, dtype=np.float32) / 255.0
        _sprites[key] = sp
    return sp


def blend_mask(img, a, x0, y0, color, alpha=1.0):
    h, w = a.shape[:2]
    ih, iw = img.shape[:2]
    x1, y1, x2, y2 = max(x0, 0), max(y0, 0), min(x0 + w, iw), min(y0 + h, ih)
    if x1 >= x2 or y1 >= y2:
        return
    m = a[y1 - y0:y2 - y0, x1 - x0:x2 - x0, None] * alpha
    roi = img[y1:y2, x1:x2]
    roi[:] = (roi * (1 - m) + np.array(color, np.float32) * m).astype(np.uint8)


def text(img, s, x, y, size=22, color=None, bold=False, anchor="l", alpha=1.0):
    """Draw text; y is the vertical centre. anchor: l / c / r. Returns the width."""
    if not s:
        return 0
    s = str(s)
    color = color or pal("text")
    sp = _sprite(s, int(size), bold)
    h, w = sp.shape
    x0 = int(x - 3 if anchor == "l" else x - w / 2 if anchor == "c" else x - w + 3)
    blend_mask(img, sp, x0, int(y - h / 2), color, alpha)
    return w - 6


def shadow_text(img, s, x, y, size=30, color=None, bold=True, anchor="c", alpha=1.0):
    """Text with a dark outline so it stays readable over the camera picture."""
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        text(img, s, x + dx, y + dy, size, (15, 15, 15), bold, anchor, alpha)
    return text(img, s, x, y, size, color, bold, anchor, alpha)


def wrap(s, size, max_w, bold=False):
    f = font(size, bold)
    lines, cur = [], ""
    for word in str(s).split():
        t = (cur + " " + word).strip()
        if f.getlength(t) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text_block(img, s, x, y, size, max_w, color=None, bold=False, gap=1.35, anchor="l"):
    """Wrapped paragraph; returns the y just below it."""
    for ln in wrap(s, size, max_w, bold):
        text(img, ln, x, y + size / 2, size, color, bold, anchor)
        y += int(size * gap)
    return y


# ------------------------------------------------------------------ shapes
def _rr(im, x1, y1, x2, y2, r, color, th):
    if th < 0:
        cv2.rectangle(im, (x1 + r, y1), (x2 - r, y2), color, -1)
        cv2.rectangle(im, (x1, y1 + r), (x2, y2 - r), color, -1)
        for cx, cy in ((x1 + r, y1 + r), (x2 - r, y1 + r), (x1 + r, y2 - r), (x2 - r, y2 - r)):
            cv2.circle(im, (cx, cy), r, color, -1, cv2.LINE_AA)
    else:
        cv2.line(im, (x1 + r, y1), (x2 - r, y1), color, th, cv2.LINE_AA)
        cv2.line(im, (x1 + r, y2), (x2 - r, y2), color, th, cv2.LINE_AA)
        cv2.line(im, (x1, y1 + r), (x1, y2 - r), color, th, cv2.LINE_AA)
        cv2.line(im, (x2, y1 + r), (x2, y2 - r), color, th, cv2.LINE_AA)
        for (cx, cy), a in (((x1 + r, y1 + r), 180), ((x2 - r, y1 + r), 270),
                            ((x2 - r, y2 - r), 0), ((x1 + r, y2 - r), 90)):
            cv2.ellipse(im, (cx, cy), (r, r), 0, a, a + 90, color, th, cv2.LINE_AA)


def rrect(img, x1, y1, x2, y2, color, r=14, alpha=1.0, outline=None, th=2):
    x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
    if x2 - x1 < 2 or y2 - y1 < 2:
        return
    r = int(max(1, min(r, (x2 - x1) // 2, (y2 - y1) // 2)))
    ih, iw = img.shape[:2]
    rx1, ry1, rx2, ry2 = max(x1 - 3, 0), max(y1 - 3, 0), min(x2 + 4, iw), min(y2 + 4, ih)
    if rx1 >= rx2 or ry1 >= ry2:
        return
    roi = img[ry1:ry2, rx1:rx2]
    ox, oy = -rx1, -ry1
    if color is not None:
        layer = roi if alpha >= 1 else roi.copy()
        _rr(layer, x1 + ox, y1 + oy, x2 + ox, y2 + oy, r, color, -1)
        if alpha < 1:
            cv2.addWeighted(layer, alpha, roi, 1 - alpha, 0, roi)
    if outline is not None:
        _rr(roi, x1 + ox, y1 + oy, x2 + ox, y2 + oy, r, outline, th)


_bg = {}


def background(canvas):
    key = theme()
    if key not in _bg:
        top, bot = np.array(pal("bg2"), np.float32), np.array(pal("bg"), np.float32)
        t = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        _bg[key] = np.repeat(top * (1 - t) + bot * t, W, axis=1).astype(np.uint8)
    canvas[:] = _bg[key]


_tints = {}


def camera_bg(canvas, frame, dim=0.5):
    if frame is None:
        background(canvas)
        return
    key = (theme(), frame.shape)
    if key not in _tints:
        _tints[key] = np.empty(frame.shape, np.uint8)
        _tints[key][:] = np.array(pal("bg"), np.uint8)
    cv2.addWeighted(frame, 1 - dim, _tints[key], dim, 0, canvas)


def pip(canvas, frame, x, y, w, border=None):
    """Draw a small camera preview with a rounded border; returns its rect."""
    h = int(w * H / W)
    if frame is not None:
        canvas[y:y + h, x:x + w] = cv2.resize(frame, (w, h), interpolation=cv2.INTER_AREA)
    else:
        rrect(canvas, x, y, x + w, y + h, pal("card"), 8)
        text(canvas, "No camera", x + w // 2, y + h // 2, 20, pal("muted"), False, "c")
    rrect(canvas, x, y, x + w, y + h, None, 8, outline=border or pal("accent"), th=3)
    return (x, y, w, h)


def sphere(canvas, cx, cy, r, color, light=(-0.4, -0.45)):
    """Shaded ball (cached sprites)."""
    r = max(2, int(r))
    key = (r, tuple(color), light)
    sp = _balls.get(key)
    if sp is None:
        if len(_balls) > 300:
            _balls.clear()
        yy, xx = np.mgrid[-r - 1:r + 2, -r - 1:r + 2].astype(np.float32)
        d = np.sqrt(xx ** 2 + yy ** 2)
        nz = np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))
        shade = np.clip(0.35 + 0.75 * (-(xx / r * light[0] + yy / r * light[1]) * 0.9 + nz * 0.6), 0.15, 1.25)
        col = np.array(color, np.float32)[None, None, :] * shade[:, :, None]
        a = np.clip(r + 1 - d, 0, 1)
        sp = (np.clip(col, 0, 255).astype(np.uint8), a)
        _balls[key] = sp
    col, a = sp
    h, w = a.shape
    x0, y0 = int(cx - w // 2), int(cy - h // 2)
    ih, iw = canvas.shape[:2]
    x1, y1, x2, y2 = max(x0, 0), max(y0, 0), min(x0 + w, iw), min(y0 + h, ih)
    if x1 >= x2 or y1 >= y2:
        return
    m = a[y1 - y0:y2 - y0, x1 - x0:x2 - x0, None]
    roi = canvas[y1:y2, x1:x2]
    roi[:] = (roi * (1 - m) + col[y1 - y0:y2 - y0, x1 - x0:x2 - x0] * m).astype(np.uint8)


_balls = {}


def blit(canvas, img, cx, cy, scale=1.0):
    """Draw a BGR/BGRA image centred at cx,cy."""
    if scale != 1.0:
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    h, w = img.shape[:2]
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    ih, iw = canvas.shape[:2]
    x1, y1, x2, y2 = max(x0, 0), max(y0, 0), min(x0 + w, iw), min(y0 + h, ih)
    if x1 >= x2 or y1 >= y2:
        return
    src = img[y1 - y0:y2 - y0, x1 - x0:x2 - x0]
    roi = canvas[y1:y2, x1:x2]
    if src.shape[2] == 4:
        a = src[:, :, 3:4].astype(np.float32) / 255.0
        roi[:] = (roi * (1 - a) + src[:, :, :3] * a).astype(np.uint8)
    else:
        roi[:] = src


# ----------------------------------------------------------------- widgets
class Button:
    def __init__(self, x, y, w, h, label="", cb=None, kind="normal", size=22, icon=None, enabled=True):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.label, self.cb, self.kind, self.size, self.icon = label, cb, kind, size, icon
        self.enabled = enabled

    def hit(self, p):
        return p is not None and self.x <= p[0] <= self.x + self.w and self.y <= p[1] <= self.y + self.h

    def draw(self, img, cursor):
        hov = self.enabled and self.hit(cursor)
        base = {"normal": pal("card"), "accent": pal("accent"), "danger": pal("bad"),
                "good": pal("good")}[self.kind]
        if hov:
            base = pal("hover") if self.kind == "normal" else lighten(base, 0.22)
        if not self.enabled:
            base = tuple(int(v * 0.6 + 40) for v in base)
        rrect(img, self.x, self.y, self.x + self.w, self.y + self.h, base, 14,
              outline=pal("accent") if hov else pal("line"), th=2)
        tc = pal("text") if self.kind == "normal" else contrast(base)
        cx, cy = self.x + self.w // 2, self.y + self.h // 2
        if self.icon:
            icon(self.icon, img, cx if not self.label else self.x + 30, cy, min(self.h * 0.32, 20), tc, tc)
            if self.label:
                text(img, self.label, self.x + 56, cy, self.size, tc, True)
        else:
            text(img, self.label, cx, cy, self.size, tc, True, "c")


def click_buttons(buttons, inp):
    if inp.clicked:
        for b in buttons:
            if b.enabled and b.cb and b.hit(inp.cursor):
                b.cb()
                return True
    return False


def draw_buttons(img, buttons, inp):
    for b in buttons:
        b.draw(img, inp.cursor)


def progress_bar(img, x, y, w, h, frac, color=None, back=None):
    rrect(img, x, y, x + w, y + h, back or pal("card"), h // 2)
    if frac > 0.01:
        rrect(img, x, y, x + max(h, int(w * clamp(frac, 0, 1))), y + h, color or pal("accent"), h // 2)


# ------------------------------------------------------------------ icons
def face_icon(img, cx, cy, r, kind="HAPPY", skin=(70, 205, 255)):
    ink = (30, 40, 80)
    th = max(2, r // 14)
    if kind == "ANGRY":
        skin = (90, 110, 245)
    cv2.circle(img, (cx, cy), r, skin, -1, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), r, (40, 90, 150), max(2, r // 16), cv2.LINE_AA)
    dx, ey, er = int(r * 0.38), cy - int(r * 0.15), max(2, int(r * 0.09))
    if kind == "SHOCKED":
        for s in (-1, 1):
            cv2.circle(img, (cx + s * dx, ey), int(r * 0.14), (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(img, (cx + s * dx, ey), er, ink, -1, cv2.LINE_AA)
        cv2.ellipse(img, (cx, cy + int(r * 0.45)), (int(r * 0.15), int(r * 0.24)), 0, 0, 360, ink, -1, cv2.LINE_AA)
        return
    if kind == "SUS":
        cv2.line(img, (cx - dx - er * 3, ey - er * 3), (cx - dx + er * 3, ey - er * 3), ink, th, cv2.LINE_AA)
        cv2.ellipse(img, (cx + dx, ey - int(r * 0.2)), (er * 4, er * 2), 0, 200, 340, ink, th, cv2.LINE_AA)
        for s in (-1, 1):
            cv2.ellipse(img, (cx + s * dx, ey + 2), (er * 3, er * 2), 0, 0, 360, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(img, (cx + s * dx + 2, ey + 2), er, ink, -1, cv2.LINE_AA)
        cv2.line(img, (cx - int(r * 0.3), cy + int(r * 0.45)), (cx + int(r * 0.3), cy + int(r * 0.45)), ink, th, cv2.LINE_AA)
        return
    for s in (-1, 1):
        cv2.circle(img, (cx + s * dx, ey), er, ink, -1, cv2.LINE_AA)
    if kind == "HAPPY":
        cv2.ellipse(img, (cx, cy + int(r * 0.1)), (int(r * 0.5), int(r * 0.4)), 0, 15, 165, ink, th, cv2.LINE_AA)
    elif kind == "SAD":
        cv2.ellipse(img, (cx, cy + int(r * 0.62)), (int(r * 0.4), int(r * 0.28)), 0, 200, 340, ink, th, cv2.LINE_AA)
    elif kind == "ANGRY":
        for s in (-1, 1):
            cv2.line(img, (cx + s * (dx + int(r * 0.18)), ey - int(r * 0.26)),
                     (cx + s * (dx - int(r * 0.16)), ey - int(r * 0.1)), ink, th + 1, cv2.LINE_AA)
        cv2.ellipse(img, (cx, cy + int(r * 0.62)), (int(r * 0.32), int(r * 0.2)), 0, 200, 340, ink, th, cv2.LINE_AA)
    elif kind == "NOFACE":
        text(img, "?", cx, cy, int(r * 1.2), ink, True, "c")
    else:
        cv2.line(img, (cx - int(r * 0.3), cy + int(r * 0.45)), (cx + int(r * 0.3), cy + int(r * 0.45)), ink, th, cv2.LINE_AA)


def hand_icon(img, cx, cy, r, kind="OPEN_PALM", col=(70, 205, 255)):
    ink, th = (40, 90, 150), max(2, r // 10)
    fw = int(r * 0.2)
    palm = (cx - int(r * 0.45), cy - int(r * 0.05), cx + int(r * 0.45), cy + int(r * 0.75))
    if kind in ("OPEN_PALM", "PEACE", "POINT"):
        ups = {"OPEN_PALM": (0, 1, 2, 3), "PEACE": (1, 2), "POINT": (1,)}[kind]
        for i in range(4):
            x = cx - int(r * 0.33) + i * int(r * 0.22)
            top = cy - int(r * (0.85 if i in (1, 2) else 0.7)) if i in ups else cy - int(r * 0.1)
            cv2.line(img, (x, cy), (x, top), col, fw * 2, cv2.LINE_AA)
        if kind == "OPEN_PALM":
            cv2.line(img, (cx - int(r * 0.45), cy + int(r * 0.35)), (cx - int(r * 0.85), cy - int(r * 0.1)), col, fw * 2, cv2.LINE_AA)
    cv2.rectangle(img, palm[:2], palm[2:], col, -1)
    cv2.circle(img, (cx, cy + int(r * 0.2)), int(r * 0.5), col, -1, cv2.LINE_AA)
    if kind == "THUMBS_UP":
        cv2.line(img, (cx - int(r * 0.3), cy), (cx - int(r * 0.3), cy - int(r * 0.75)), col, fw * 2, cv2.LINE_AA)
        cv2.circle(img, (cx - int(r * 0.3), cy - int(r * 0.75)), fw, col, -1, cv2.LINE_AA)
    if kind in ("FIST", "THUMBS_UP", "PEACE", "POINT"):
        for i in range(4):
            cv2.line(img, (cx - int(r * 0.3) + i * int(r * 0.2), cy + int(r * 0.12)),
                     (cx - int(r * 0.3) + i * int(r * 0.2), cy + int(r * 0.3)), ink, 2, cv2.LINE_AA)


def icon(name, img, cx, cy, s, a, b=None):
    """Small procedurally drawn icons. a = main colour, b = second colour."""
    b = b or a
    s = int(s)
    cx, cy = int(cx), int(cy)
    L = cv2.LINE_AA
    t = max(2, s // 8)
    if name == "qr":
        for dx, dy in ((-1, -1), (1, -1), (-1, 1)):
            x, y = cx + dx * s // 2, cy + dy * s // 2
            cv2.rectangle(img, (x - s // 3, y - s // 3), (x + s // 3, y + s // 3), a, t)
            cv2.rectangle(img, (x - s // 9, y - s // 9), (x + s // 9, y + s // 9), a, -1)
        for dx, dy in ((1, 1), (0, 1), (1, 0)):
            cv2.rectangle(img, (cx + dx * s // 2 - s // 10, cy + dy * s // 2 - s // 10),
                          (cx + dx * s // 2 + s // 10, cy + dy * s // 2 + s // 10), b, -1)
    elif name == "scan":
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = cx + sx * s, cy + sy * s
                cv2.line(img, (x, y), (x - sx * s // 2, y), a, t + 1, L)
                cv2.line(img, (x, y), (x, y - sy * s // 2), a, t + 1, L)
        cv2.line(img, (cx - s, cy), (cx + s, cy), b, t, L)
    elif name == "fruit":
        cv2.circle(img, (cx, cy + s // 6), int(s * 0.8), (60, 70, 235), -1, L)
        cv2.ellipse(img, (cx + s // 4, cy - int(s * 0.7)), (s // 3, s // 6), -35, 0, 360, (80, 200, 90), -1, L)
        cv2.line(img, (cx - s, cy + s // 2), (cx + s, cy - s // 2), (255, 255, 255), t, L)
    elif name == "mole":
        cv2.ellipse(img, (cx, cy + int(s * 0.75)), (int(s * 1.1), s // 3), 0, 0, 360, (40, 40, 60), -1, L)
        cv2.circle(img, (cx, cy), int(s * 0.75), (70, 110, 160), -1, L)
        for e in (-1, 1):
            cv2.circle(img, (cx + e * s // 3, cy - s // 6), s // 8, (255, 255, 255), -1, L)
            cv2.circle(img, (cx + e * s // 3, cy - s // 6), s // 16, (20, 20, 20), -1, L)
        cv2.circle(img, (cx, cy + s // 8), s // 7, (150, 130, 240), -1, L)
    elif name == "react":
        face_icon(img, cx, cy, int(s * 0.95), "HAPPY")
    elif name == "solar":
        cv2.ellipse(img, (cx, cy), (s, int(s * 0.45)), -20, 0, 360, a, max(1, t - 1), L)
        cv2.ellipse(img, (cx, cy), (int(s * 0.6), int(s * 0.27)), -20, 0, 360, a, max(1, t - 1), L)
        cv2.circle(img, (cx, cy), s // 3, (60, 190, 255), -1, L)
        cv2.circle(img, (cx + int(s * 0.7), cy - int(s * 0.25)), s // 6, (255, 190, 90), -1, L)
    elif name == "face":
        cv2.ellipse(img, (cx, cy), (int(s * 0.7), s), 0, 0, 360, a, t, L)
        for e in (-1, 1):
            cv2.circle(img, (cx + e * s // 3, cy - s // 5), s // 10, b, -1, L)
        cv2.ellipse(img, (cx, cy + s // 4), (s // 3, s // 5), 0, 20, 160, b, t, L)
    elif name == "table":
        for i in range(3):
            for j in range(3):
                x, y = cx + (i - 1) * int(s * 0.7), cy + (j - 1) * int(s * 0.7)
                cv2.rectangle(img, (x - s // 4, y - s // 4), (x + s // 4, y + s // 4), a if (i + j) % 2 else b, -1)
    elif name == "trophy":
        cv2.rectangle(img, (cx - s // 2, cy - s), (cx + s // 2, cy), a, -1)
        cv2.ellipse(img, (cx, cy), (s // 2, s // 2), 0, 0, 180, a, -1, L)
        cv2.rectangle(img, (cx - s // 12, cy + s // 3), (cx + s // 12, cy + s // 2 + s // 4), a, -1)
        cv2.rectangle(img, (cx - s // 2, cy + int(s * 0.75)), (cx + s // 2, cy + s), a, -1)
    elif name == "gear":
        cv2.circle(img, (cx, cy), int(s * 0.65), a, -1, L)
        for k in range(8):
            ang = k * math.pi / 4
            cv2.line(img, (cx + int(math.cos(ang) * s * 0.7), cy + int(math.sin(ang) * s * 0.7)),
                     (cx + int(math.cos(ang) * s), cy + int(math.sin(ang) * s)), a, t + 2, L)
        cv2.circle(img, (cx, cy), int(s * 0.28), (0, 0, 0) if sum(a) > 380 else (255, 255, 255), -1, L)
    elif name == "sun":
        cv2.circle(img, (cx, cy), int(s * 0.5), a, -1, L)
        for k in range(8):
            ang = k * math.pi / 4
            cv2.line(img, (cx + int(math.cos(ang) * s * 0.75), cy + int(math.sin(ang) * s * 0.75)),
                     (cx + int(math.cos(ang) * s), cy + int(math.sin(ang) * s)), a, t, L)
    elif name == "moon":
        cv2.circle(img, (cx, cy), int(s * 0.8), a, -1, L)
        cv2.circle(img, (cx + int(s * 0.4), cy - int(s * 0.25)), int(s * 0.62), pal("card"), -1, L)
    elif name == "exit":
        cv2.line(img, (cx - s // 2, cy - s // 2), (cx + s // 2, cy + s // 2), a, t + 1, L)
        cv2.line(img, (cx - s // 2, cy + s // 2), (cx + s // 2, cy - s // 2), a, t + 1, L)
    elif name == "back":
        cv2.arrowedLine(img, (cx + s // 2, cy), (cx - s // 2, cy), a, t + 1, L, tipLength=0.5)
    elif name == "full":
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = cx + sx * s // 2, cy + sy * s // 2
                cv2.line(img, (x, y), (x - sx * s // 3, y), a, t, L)
                cv2.line(img, (x, y), (x, y - sy * s // 3), a, t, L)
    elif name == "sande":
        cols = [(110, 160, 214), (84, 92, 205), (176, 82, 165), (205, 84, 84), (240, 224, 165)]
        for k, cc in enumerate(cols):
            x = cx - s + k * int(s * 0.45)
            cv2.rectangle(img, (x, cy - s // 2 + (4 - k) * 2), (x + s // 3, cy + s // 2), cc, -1)
        cv2.rectangle(img, (cx + int(s * 0.72), cy - s // 2 - 4), (cx + int(s * 0.72) + s // 3, cy + s // 2), (255, 255, 255), -1)
    elif name == "atom":
        for ang in (0, 60, 120):
            cv2.ellipse(img, (cx, cy), (s, s // 3), ang, 0, 360, a, max(1, t - 1), L)
        cv2.circle(img, (cx, cy), s // 5, b, -1, L)
