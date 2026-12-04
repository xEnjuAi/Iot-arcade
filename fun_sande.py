"""Interactive 4: Sandevistan (Cyberpunk: Edgerunners style speed trails).

A window on the camera picture. Inside it, anything that MOVES leaves a trail of
coloured afterimages (tan -> red -> purple -> blue -> cyan, like the anime).
Pinch the two glowing corners (top-right and bottom-left) and drag them; let go
and the window stays put until you change it again. Pinch inside the window to
move the whole thing. Tune everything in Settings (trail copies, glitch, colours).
"""
import math
import random
from collections import deque
import cv2
import numpy as np
import config
import ui
from core import Scene
from ui import W, H, pal, text, rrect, Button, click_buttons, draw_buttons, clamp

FW, FH = 640, 360                       # size the effect is calculated at (then scaled up)
HANDLE_R = 95                           # how close a pinch must be to grab a corner
PALETTES = {                            # age 0 (just left you) -> 1 (oldest)   RGB
    "edgerunners": [(0.0, (214, 160, 110)), (0.2, (205, 92, 84)), (0.4, (165, 82, 176)),
                    (0.6, (84, 84, 205)), (0.8, (98, 150, 226)), (1.0, (165, 224, 240))],
    "neon": [(0.0, (255, 70, 200)), (0.5, (150, 80, 255)), (1.0, (60, 240, 255))],
    "fire": [(0.0, (255, 240, 150)), (0.4, (255, 150, 40)), (0.75, (220, 50, 40)), (1.0, (110, 20, 60))],
}
GRADE = {"edgerunners": (0.55, 1.0, 0.75), "neon": (1.0, 0.62, 1.0), "fire": (1.0, 0.78, 0.55)}   # RGB multiplier


def pal_color(name, t):
    stops = PALETTES[name]
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if t <= b:
            u = (t - a) / (b - a + 1e-9)
            return (np.array(ca, np.float32) * (1 - u) + np.array(cb, np.float32) * u)[::-1]
    return np.array(stops[-1][1], np.float32)[::-1]


class Sandevistan(Scene):
    needs = {"camera": True, "hands": True, "face": False}

    def enter(self):
        self.reset_box()
        self.reset_fx()
        self.grab, self.energy, self.tick, self.cur, self.moved_once = {}, 0.0, 0, None, False
        self.kernel = np.ones((5, 5), np.uint8)
        self.btns = [Button(16, 14, 118, 48, "Menu", self.app.home, size=20),
                     Button(16, 660, 150, 46, "Reset box", self.reset_box, size=17),
                     Button(176, 660, 170, 46, "Reset effect", self.reset_fx, size=17),
                     Button(356, 660, 270, 46, "Colours: " + config.get("sande", "palette"), self.next_palette, size=17)]

    def reset_box(self):
        self.tr = np.array([W / 2 + 270, H / 2 - 165], np.float32)
        self.bl = np.array([W / 2 - 270, H / 2 + 165], np.float32)

    def reset_fx(self):
        self.mog = cv2.createBackgroundSubtractorMOG2(history=150, varThreshold=28, detectShadows=False)
        self.snaps, self.frames = deque(maxlen=config.get("sande", "trail_count")), 0

    def next_palette(self):
        names = list(PALETTES)
        config.set("sande", "palette", names[(names.index(config.get("sande", "palette")) + 1) % len(names)])
        config.save()
        self.btns[3].label = "Colours: " + config.get("sande", "palette")

    # ---------------------------------------------------------- the window
    def rect(self):
        x1, x2 = sorted((float(self.tr[0]), float(self.bl[0])))
        y1, y2 = sorted((float(self.tr[1]), float(self.bl[1])))
        return x1, y1, x2, y2

    def small_rect(self):
        x1, y1, x2, y2 = self.rect()
        s = FW / W
        a, b = int(clamp(x1 * s, 0, FW - 24)), int(clamp(y1 * s, 0, FH - 16))
        return a, b, int(clamp(x2 * s, a + 24, FW)), int(clamp(y2 * s, b + 16, FH))

    def shift(self, d):
        x1, y1, x2, y2 = self.rect()
        dx = clamp(d[0], -x1, W - x2)
        dy = clamp(d[1], -y1, H - y2)
        self.tr += (dx, dy)
        self.bl += (dx, dy)

    def handle_pointers(self, inp):
        ptrs = [(f"h{i}", s.pos, s.pinching, s.down, s.up) for i, s in enumerate(inp.pinches) if s.active]
        if inp.mouse_down or inp.mouse_click or inp.mouse_up:
            ptrs.append(("m", inp.mouse, inp.mouse_down, inp.mouse_click, inp.mouse_up))
        seen = set()
        for key, pos, pressed, down, up in ptrs:
            pos = np.array(pos, np.float32)
            seen.add(key)
            if down and key not in self.grab:
                taken = {g["what"] for g in self.grab.values()}
                cands = [(float(np.linalg.norm(pos - p)), w) for w, p in (("tr", self.tr), ("bl", self.bl))
                         if w not in taken]
                cands = [c for c in cands if c[0] < HANDLE_R]
                x1, y1, x2, y2 = self.rect()
                if cands:
                    self.grab[key] = {"what": min(cands)[1], "last": pos.copy()}
                elif x1 < pos[0] < x2 and y1 < pos[1] < y2 and "move" not in taken:
                    self.grab[key] = {"what": "move", "last": pos.copy()}
            g = self.grab.get(key)
            if g:
                if pressed:
                    if g["what"] == "move":
                        self.shift(pos - g["last"])
                    else:
                        p = self.tr if g["what"] == "tr" else self.bl
                        p[:] = (clamp(pos[0], 0, W), clamp(pos[1], 0, H))
                    g["last"] = pos.copy()
                    self.moved_once = True
                if up or not pressed:
                    del self.grab[key]
        for key in list(self.grab):
            if key not in seen:
                del self.grab[key]

    # ---------------------------------------------------------- the effect
    def fx_update(self, inp):
        small = cv2.resize(inp.frame, (FW, FH), interpolation=cv2.INTER_AREA)
        mask = self.mog.apply(small)
        self.frames += 1
        if self.frames < 20:
            mask[:] = 0
        fg = cv2.GaussianBlur(cv2.dilate(cv2.medianBlur(mask, 5), self.kernel), (5, 5), 0)
        self.cur = (small, fg)
        x1, y1, x2, y2 = self.small_rect()
        frac = float(fg[y1:y2, x1:x2].mean()) / 255.0
        target = clamp(frac * 9 * config.get("sande", "sensitivity"), 0, 1)
        self.energy += (target - self.energy) * min(1.0, inp.dt * (9 if target > self.energy else 2.5))
        count = config.get("sande", "trail_count")
        if self.snaps.maxlen != count:
            self.snaps = deque(self.snaps, maxlen=count)
        if self.tick % config.get("sande", "trail_step") == 0:
            edge = cv2.morphologyEx((fg > 110).astype(np.uint8) * 255, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
            self.snaps.append((cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), fg, edge))

    def compose(self):
        c = config.get
        name = c("sande", "palette")
        x1, y1, x2, y2 = self.small_rect()
        small, fg_now = self.cur
        cur = small[y1:y2, x1:x2].astype(np.float32)
        fgn = fg_now[y1:y2, x1:x2].astype(np.float32)[:, :, None] / 255
        g = cv2.cvtColor(small[y1:y2, x1:x2], cv2.COLOR_BGR2GRAY).astype(np.float32)[:, :, None]
        out = g + (cur - g) * 0.55                                           # slightly washed-out base
        k = c("sande", "tint") * (0.45 + 0.55 * self.energy)
        tint = np.array(GRADE[name][::-1], np.float32)
        out = out * ((1 - k) + tint * k * 1.1)
        out = np.clip((out - 100) * 1.12 + 100, 0, 255)                      # a bit more contrast
        snaps = list(self.snaps)
        n = len(snaps)
        alpha = c("sande", "trail_alpha")
        boost = 0.45 + 0.55 * clamp(self.energy * 1.4, 0, 1)
        for i, (gr, fgk, edk) in enumerate(snaps):                                # oldest first, newest on top
            fk = fgk[y1:y2, x1:x2]
            _, m = cv2.threshold(fk, 8, 255, cv2.THRESH_BINARY)
            bx, by, bw, bh = cv2.boundingRect(m)                              # only blend where something moved
            if bw == 0 or bh == 0:
                continue
            sl = (slice(by, by + bh), slice(bx, bx + bw))
            age = (n - 1 - i) / max(1, n - 1)
            gk = gr[y1:y2, x1:x2][sl].astype(np.float32)[:, :, None] * (1 / 255)
            col = pal_color(name, age)
            ed = edk[y1:y2, x1:x2][sl].astype(np.float32)[:, :, None] * (1 / 255)
            ghost = col * (0.30 + 0.95 * gk) + (col * 0.5 + 128) * ed * 0.8      # flat tint + bright outline
            m = np.clip((fk[sl].astype(np.float32)[:, :, None] * (1 / 255) - 0.2) * 2.0, 0, 1)   # crisper cut-out
            a = m * (1 - fgn[sl]) * (alpha * (0.45 + 0.55 * (1 - age)) * boost)
            o = out[sl]
            o += (ghost - o) * a
        out = out * (1 - fgn * 0.9) + np.clip(cur * 1.08, 0, 255) * fgn * 0.9    # you stay sharp and bright
        return np.clip(out, 0, 255).astype(np.uint8)

    def glitch(self, img, t):
        g = config.get("sande", "glitch") * self.energy
        if g > 0.02:
            s = int(1 + 10 * g)
            b, gc, r = cv2.split(img)
            img = cv2.merge((np.roll(b, s, 1), gc, np.roll(r, -s, 1)))
            rng = random.Random(int(t * 12))
            h = img.shape[0]
            for _ in range(int(1 + 4 * g)):
                y = rng.randrange(0, max(1, h - 8))
                hh = rng.randrange(4, max(5, int(8 + 30 * g)))
                img[y:y + hh] = np.roll(img[y:y + hh], rng.randrange(-int(10 + 60 * g), int(10 + 60 * g) + 1), 1)
        img[::3] = (img[::3] * 0.9).astype(np.uint8)                          # faint scan-lines
        return img

    # ---------------------------------------------------------- scene hooks
    def update(self, inp):
        self.tick += 1
        if click_buttons(self.btns, inp):
            return
        self.handle_pointers(inp)
        if inp.frame is not None:
            self.fx_update(inp)

    def draw(self, canvas, inp):
        ui.camera_bg(canvas, inp.frame, 0.6)
        x1, y1, x2, y2 = (int(v) for v in self.rect())
        x1, y1, x2, y2 = max(x1, 0), max(y1, 0), min(x2, W), min(y2, H)
        if self.cur is not None and x2 - x1 > 30 and y2 - y1 > 20:
            eff = cv2.resize(self.compose(), (x2 - x1, y2 - y1), interpolation=cv2.INTER_CUBIC)
            canvas[y1:y2, x1:x2] = self.glitch(eff, inp.t)
        elif inp.frame is None:
            text(canvas, "No camera picture - connect a camera to see the effect", W // 2, H // 2, 24, pal("muted"), True, "c")
        # neon frame
        col = ui.bgr(PALETTES[config.get("sande", "palette")][-2][1])
        hot = ui.bgr(PALETTES[config.get("sande", "palette")][1][1])
        for th, cc in ((7, tuple(int(v * 0.35) for v in col)), (3, col), (1, (255, 255, 255))):
            cv2.rectangle(canvas, (x1, y1), (x2, y2), cc, th, cv2.LINE_AA)
        arm = 30
        for (px, py), (dx, dy) in (((x1, y1), (1, 1)), ((x2, y1), (-1, 1)), ((x1, y2), (1, -1)), ((x2, y2), (-1, -1))):
            cv2.line(canvas, (px, py), (px + dx * arm, py), hot, 4, cv2.LINE_AA)
            cv2.line(canvas, (px, py), (px, py + dy * arm), hot, 4, cv2.LINE_AA)
        label = "SANDEVISTAN  //  OVERDRIVE" if self.energy > 0.55 else "SANDEVISTAN  //  STANDBY"
        text(canvas, label, x1 + 6, max(y1 - 16, 96), 18, hot if self.energy > 0.55 else col, True)
        ui.progress_bar(canvas, x2 - 170, max(y1 - 24, 88), 164, 10, self.energy, hot, pal("bg"))
        # handles
        taken = {g["what"] for g in self.grab.values()}
        for what, p in (("tr", self.tr), ("bl", self.bl)):
            near = inp.cursor is not None and math.hypot(inp.cursor[0] - p[0], inp.cursor[1] - p[1]) < HANDLE_R
            grabbed = what in taken
            r = 18 + (5 if near else 0) + int(3 * math.sin(inp.t * 5))
            cv2.circle(canvas, (int(p[0]), int(p[1])), r + 8, col, 2, cv2.LINE_AA)
            cv2.circle(canvas, (int(p[0]), int(p[1])), r, pal("accent2") if grabbed else hot, -1 if grabbed else 4, cv2.LINE_AA)
            cv2.circle(canvas, (int(p[0]), int(p[1])), 4, (255, 255, 255), -1, cv2.LINE_AA)
        if not self.moved_once:
            text(canvas, "Pinch the two glowing corners and drag - let go and the window stays. Then move fast!",
                 W // 2, 628, 20, pal("text"), True, "c")
        draw_buttons(canvas, self.btns, inp)
