"""Mini-game 4: Whack-a-Mole - pinch (thumb + index) or click to whack the moles.
Put your own PNG/JPG pictures in assets/moles to use them instead of the drawn mole."""
import math
import random
import cv2
import numpy as np
import config
import ui
from core import GameBase
from ui import W, H, pal, text, rrect, lerp, clamp

BODY = (70, 110, 165)


def draw_mole(img, cx, cy, r, dizzy=False):
    ui.sphere(img, cx, cy, r, BODY)
    cv2.ellipse(img, (cx, cy + int(r * 0.28)), (int(r * 0.5), int(r * 0.38)), 0, 0, 360, (150, 190, 225), -1, cv2.LINE_AA)
    for s in (-1, 1):
        ex, ey = cx + int(s * r * 0.36), cy - int(r * 0.2)
        if dizzy:
            d = int(r * 0.1)
            cv2.line(img, (ex - d, ey - d), (ex + d, ey + d), (20, 20, 20), 3, cv2.LINE_AA)
            cv2.line(img, (ex - d, ey + d), (ex + d, ey - d), (20, 20, 20), 3, cv2.LINE_AA)
        else:
            cv2.circle(img, (ex, ey), int(r * 0.13), (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(img, (ex, ey), int(r * 0.065), (20, 20, 20), -1, cv2.LINE_AA)
    cv2.ellipse(img, (cx, cy + int(r * 0.12)), (int(r * 0.13), int(r * 0.09)), 0, 0, 360, (140, 120, 240), -1, cv2.LINE_AA)
    cv2.rectangle(img, (cx - int(r * 0.09), cy + int(r * 0.33)), (cx + int(r * 0.09), cy + int(r * 0.5)), (255, 255, 255), -1)


class Mole:
    def __init__(self, cell, t0, up, img):
        self.cell, self.t0, self.up, self.img = cell, t0, up, img
        self.hit_t = None

    def offset(self, now):
        age = now - self.t0
        if self.hit_t is not None:
            return clamp(1 - (now - self.hit_t) / 0.3, 0, 1) * clamp(age / 0.15, 0, 1)
        if age < 0.15:
            return age / 0.15
        if age < self.up:
            return 1.0
        return clamp(1 - (age - self.up) / 0.15, 0, 1)

    def dead(self, now):
        return (now - self.t0 > self.up + 0.15) or (self.hit_t is not None and now - self.hit_t > 0.3)


class WhackMole(GameBase):
    key, name = "mole", "Whack-a-Mole"
    needs = {"camera": True, "hands": True, "face": False}
    images = []

    def enter(self):
        self.images = []
        folder = config.BASE_DIR / config.get("mole", "images_folder")
        folder.mkdir(parents=True, exist_ok=True)
        readme = folder / "PUT_MOLE_IMAGES_HERE.txt"
        if not readme.exists():
            readme.write_text("Drop PNG (transparent works best) or JPG pictures here.\nEach mole that pops up uses one of them at random.\n")
        for f in sorted(folder.iterdir()):
            if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
                im = cv2.imread(str(f), cv2.IMREAD_UNCHANGED)
                if im is not None:
                    self.images.append(im)
        self._sprites = {}
        super().enter()

    def play_reset(self):
        rows, cols = config.get("mole", "rows"), config.get("mole", "cols")
        sx, sy = min(250, 1000 / cols), min(190, 480 / rows)
        self.r = int(min(sx * 0.36, sy * 0.42, 80))
        self.cells = [(W / 2 + (c - (cols - 1) / 2) * sx, H / 2 + 50 + (r - (rows - 1) / 2) * sy)
                      for r in range(rows) for c in range(cols)]
        self.t_left = float(config.get("mole", "duration"))
        self.moles, self.pops, self.swings, self.state, self.ready = [], [], [], "ready", 3.0
        self.spawn_t = 0.4
        self.hits = self.misses = 0

    def difficulty(self):
        return clamp(1 - self.t_left / config.get("mole", "duration"), 0, 1)

    def sprite(self, idx, r):
        key = (idx, r)
        if key not in self._sprites:
            im = self.images[idx]
            h, w = im.shape[:2]
            s = (r * 2.3) / max(h, w)
            self._sprites[key] = cv2.resize(im, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA)
        return self._sprites[key]

    def head(self, m, now):
        x, y = self.cells[m.cell]
        return x, y + self.r * (0.55 - 1.45 * m.offset(now))

    def play_update(self, inp):
        dt, now = inp.dt, inp.t
        if self.state == "ready":
            self.ready -= dt
            if self.ready <= 0:
                self.state = "play"
            return
        self.t_left -= dt
        if self.t_left <= 0:
            self.finish("TIME'S UP!")
            return
        p, c = self.difficulty(), config
        self.moles = [m for m in self.moles if not m.dead(now)]
        self.spawn_t -= dt
        maxm = max(1, round(lerp(1, c.get("mole", "max_moles"), p)))
        busy = {m.cell for m in self.moles}
        if self.spawn_t <= 0 and len(self.moles) < maxm and len(busy) < len(self.cells):
            cell = random.choice([i for i in range(len(self.cells)) if i not in busy])
            up = lerp(c.get("mole", "up_start"), c.get("mole", "up_min"), p) * random.uniform(0.85, 1.15)
            img = random.randrange(len(self.images)) if self.images else None
            self.moles.append(Mole(cell, now, up, img))
            self.spawn_t = lerp(c.get("mole", "spawn_start"), c.get("mole", "spawn_min"), p) * random.uniform(0.7, 1.2)
        if inp.clicked and inp.cursor is not None:
            cx, cy = inp.cursor
            self.swings.append((cx, cy, now))
            hit = None
            for m in self.moles:
                hx, hy = self.head(m, now)
                if m.hit_t is None and m.offset(now) > 0.25 and math.hypot(cx - hx, cy - hy) < self.r * 1.2:
                    hit = m
                    break
            if hit:
                hit.hit_t = now
                pts = c.get("mole", "points")
                self.score += pts
                self.hits += 1
                self.pops.append([cx, cy - 30, f"+{pts}", pal("good"), now])
            else:
                self.misses += 1
                pen = c.get("mole", "miss_penalty")
                if pen:
                    self.score = max(0, self.score - pen)
                    self.pops.append([cx, cy - 30, f"-{pen}", pal("bad"), now])
        self.pops = [q for q in self.pops if now - q[4] < 0.8]
        self.swings = [s for s in self.swings if now - s[2] < 0.3]

    def play_draw(self, canvas, inp):
        now, r = inp.t, self.r
        ui.camera_bg(canvas, inp.frame, 0.5)
        xs, ys = [x for x, _ in self.cells], [y for _, y in self.cells]
        rrect(canvas, min(xs) - r * 1.6, min(ys) - r * 1.8, max(xs) + r * 1.6, max(ys) + r * 1.1, (40, 90, 50), 36, 0.45)
        moles = {m.cell: m for m in self.moles}
        for i, (hx, hy) in enumerate(self.cells):
            hx, hy, ry = int(hx), int(hy), int(r * 0.42)
            cv2.ellipse(canvas, (hx, hy), (r, ry), 0, 0, 360, (25, 30, 45), -1, cv2.LINE_AA)
            m = moles.get(i)
            if m is not None:
                off = m.offset(now)
                cy = int(hy + r * 1.2 - 1.6 * r * off)
                view = canvas[:int(hy + ry * 0.3)]
                if m.img is None:
                    draw_mole(view, hx, cy, r, m.hit_t is not None)
                else:
                    ui.blit(view, self.sprite(m.img, r), hx, cy)
            cv2.ellipse(canvas, (hx, hy), (r, ry), 0, 0, 180, (50, 110, 150), max(4, r // 8), cv2.LINE_AA)
        for cx, cy, t in self.swings:
            k = (now - t) / 0.3
            ang = lerp(-55, 25, ui.ease(k * 1.5))
            a = math.radians(ang - 90)
            ex, ey = cx + math.cos(a) * 90, cy + math.sin(a) * 90
            cv2.line(canvas, (int(cx), int(cy)), (int(ex), int(ey)), (60, 110, 170), 10, cv2.LINE_AA)
            cv2.circle(canvas, (int(ex), int(ey)), 26, (70, 80, 200), -1, cv2.LINE_AA)
            cv2.circle(canvas, (int(cx), int(cy)), int(30 * (0.4 + k)), (255, 255, 255), 3, cv2.LINE_AA)
        for q in self.pops:
            ui.shadow_text(canvas, q[2], q[0], q[1] - 70 * (now - q[4]), 36, q[3], True, "c", alpha=clamp(1 - (now - q[4]) / 0.8, 0, 1))
        rrect(canvas, 20, 16, 250, 86, pal("bg"), 18, 0.7)
        text(canvas, f"{self.score}", 40, 51, 40, pal("text"), True)
        text(canvas, "SCORE", 235, 51, 16, pal("muted"), True, "r")
        left = max(0, self.t_left)
        rrect(canvas, W - 200, 16, W - 20, 86, pal("bg"), 18, 0.7)
        text(canvas, f"{int(left // 60)}:{int(left % 60):02d}", W - 110, 51, 40, pal("accent2") if left > 10 else pal("bad"), True, "c")
        ui.progress_bar(canvas, W // 2 - 220, 38, 440, 14, left / config.get("mole", "duration"), pal("accent"), pal("bg"))
        if self.state == "ready":
            rrect(canvas, 300, 200, 980, 500, pal("card"), 28, 0.92, pal("accent"), 3)
            text(canvas, "WHACK-A-MOLE", W // 2, 255, 44, pal("accent"), True, "c")
            text(canvas, "Pinch your thumb and index finger over a mole to whack it!", W // 2, 312, 23, pal("text"), False, "c")
            text(canvas, "(or just click with the mouse)", W // 2, 346, 20, pal("muted"), False, "c")
            text(canvas, str(max(1, math.ceil(self.ready))), W // 2, 430, 80, pal("accent2"), True, "c")
