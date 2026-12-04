"""Mini-game 3: Fruit Slice - swipe your index finger (or drag the mouse) to slice
fruit. Slice a bomb and it's game over. Gets harder as the clock runs down."""
import math
import random
from collections import deque
import cv2
import numpy as np
import config
import ui
from core import GameBase
from ui import W, H, pal, text, rrect, lerp, clamp

# name, skin BGR, flesh BGR, radius
FRUITS = [("apple", (60, 60, 225), (205, 235, 245), 42), ("orange", (35, 140, 250), (90, 190, 255), 45),
          ("lemon", (60, 225, 245), (170, 240, 250), 38), ("watermelon", (80, 150, 50), (80, 80, 235), 56),
          ("plum", (150, 60, 130), (190, 150, 235), 36), ("lime", (70, 200, 110), (140, 235, 170), 38)]
G = 1500.0


def seg_dist(p, a, b):
    ab = b - a
    t = clamp(float((p - a) @ ab) / (float(ab @ ab) + 1e-6), 0, 1)
    return float(np.linalg.norm(p - (a + t * ab)))


class Item:
    def __init__(self, x, y, vx, vy, g, kind, bomb):
        self.x, self.y, self.vx, self.vy, self.g = x, y, vx, vy, g
        self.kind, self.bomb = kind, bomb
        self.r = 34 if bomb else FRUITS[kind][3]
        self.ang, self.spin = random.uniform(0, 360), random.uniform(-200, 200)
        self.sliced = False


class FruitSlice(GameBase):
    key, name = "fruit", "Fruit Slice"
    needs = {"camera": True, "hands": True, "face": False}

    def play_reset(self):
        self.t_left = float(config.get("fruit", "duration"))
        self.items, self.halves, self.parts, self.pops = [], [], [], []
        self.state, self.ready = "ready", 3.0
        self.spawn_t, self.boom_t = 0.5, 0.0
        self.trails, self.prev = {}, {}

    # ------------------------------------------------------------- helpers
    def difficulty(self):
        return clamp(1 - self.t_left / config.get("fruit", "duration"), 0, 1)

    def spawn(self):
        c = config
        p = self.difficulty()
        for _ in range(1 + (random.random() < p * 0.7) + (random.random() < p * 0.35)):
            bomb = random.random() < lerp(c.get("fruit", "bomb_start"), c.get("fruit", "bomb_max"), p)
            speed = lerp(c.get("fruit", "speed_start"), c.get("fruit", "speed_max"), p)
            x = random.uniform(160, W - 160)
            g = G * speed
            apex = random.uniform(0.5, 0.85) * H
            vy = -math.sqrt(2 * g * apex)
            vx = (W / 2 - x) * random.uniform(0.15, 0.5) * math.sqrt(speed) + random.uniform(-80, 80)
            self.items.append(Item(x, H + 50, vx, vy, g, random.randrange(len(FRUITS)), bomb))

    def pop(self, x, y, s, col, size=34):
        self.pops.append([x, y, s, col, 0.0, size])

    def slice_item(self, it):
        it.sliced = True
        name, skin, flesh, r = FRUITS[it.kind]
        for side in (0, 180):
            d = 1 if side == 0 else -1
            self.halves.append(dict(x=it.x, y=it.y, vx=it.vx + d * random.uniform(80, 200), vy=it.vy - 120,
                                    ang=it.ang + side, spin=d * random.uniform(120, 360), kind=it.kind, r=it.r, t=0))
        for _ in range(14):
            a = random.uniform(0, 6.28)
            s = random.uniform(80, 380)
            self.parts.append([it.x, it.y, math.cos(a) * s, math.sin(a) * s - 120, 0.6, flesh])
        pts = config.get("fruit", "points")
        self.score += pts
        self.pop(it.x, it.y - 30, f"+{pts}", pal("text"))

    def pointers(self, inp):
        p = {f"h{i}": np.array(h.lm[8], np.float32) for i, h in enumerate(inp.hands)}
        if inp.mouse_down:
            p["m"] = np.array(inp.mouse, np.float32)
        return p

    # -------------------------------------------------------------- update
    def play_update(self, inp):
        dt = inp.dt
        if self.state == "ready":
            self.ready -= dt
            if self.ready <= 0:
                self.state = "play"
            return
        if self.state == "boom":
            self.step_world(dt)
            if inp.t - self.boom_t > 1.3:
                self.finish("BOOM! GAME OVER")
            return
        self.t_left -= dt
        if self.t_left <= 0:
            self.finish("TIME'S UP!")
            return
        self.spawn_t -= dt
        if self.spawn_t <= 0:
            self.spawn()
            self.spawn_t = lerp(config.get("fruit", "spawn_start"), config.get("fruit", "spawn_min"), self.difficulty()) * random.uniform(0.8, 1.2)
        # blades
        pts = self.pointers(inp)
        thr = config.get("fruit", "min_swipe_speed") * dt * 30
        for k in list(self.prev):
            if k not in pts:
                del self.prev[k]
        for k, pos in pts.items():
            tr = self.trails.setdefault(k, deque(maxlen=16))
            tr.append((pos.copy(), inp.t))
            prev = self.prev.get(k)
            self.prev[k] = pos
            if prev is None or float(np.linalg.norm(pos - prev)) < thr:
                continue
            cuts = 0
            for it in self.items:
                if it.sliced or seg_dist(np.array([it.x, it.y], np.float32), prev, pos) > it.r:
                    continue
                if it.bomb:
                    self.state, self.boom_t = "boom", inp.t
                    it.sliced = True
                    self.bx, self.by = it.x, it.y
                    return
                self.slice_item(it)
                cuts += 1
            if cuts >= 3:
                bonus = config.get("fruit", "combo_bonus") * (cuts - 2)
                self.score += bonus
                self.pop(float(pos[0]), float(pos[1]) - 60, f"COMBO x{cuts}  +{bonus}", pal("accent2"), 40)
        self.step_world(dt)

    def step_world(self, dt):
        for it in self.items:
            it.vy += it.g * dt
            it.x += it.vx * dt
            it.y += it.vy * dt
            it.ang += it.spin * dt
        self.items = [i for i in self.items if not i.sliced and not (i.y > H + 90 and i.vy > 0)]
        for h in self.halves:
            h["vy"] += G * dt
            h["x"] += h["vx"] * dt
            h["y"] += h["vy"] * dt
            h["ang"] += h["spin"] * dt
            h["t"] += dt
        self.halves = [h for h in self.halves if h["y"] < H + 100]
        for p in self.parts:
            p[3] += 900 * dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
        self.parts = [p for p in self.parts if p[4] > 0]
        for p in self.pops:
            p[1] -= 50 * dt
            p[4] += dt
        self.pops = [p for p in self.pops if p[4] < 0.9]

    # ---------------------------------------------------------------- draw
    def draw_bomb(self, canvas, it):
        x, y, r = int(it.x), int(it.y), int(it.r)
        ui.sphere(canvas, x, y, r, (70, 70, 80))
        a = math.radians(it.ang * 0.2 - 40)
        fx, fy = x + int(math.cos(a) * r), y + int(math.sin(a) * r)
        cv2.line(canvas, (fx, fy), (fx + 6, fy - 16), (60, 130, 190), 4, cv2.LINE_AA)
        cv2.circle(canvas, (fx + 6, fy - 18), 6 + int(3 * math.sin(it.ang)), (60, 220, 255), -1, cv2.LINE_AA)
        cv2.circle(canvas, (x - r // 3, y - r // 3), max(3, r // 6), (200, 200, 210), -1, cv2.LINE_AA)

    def play_draw(self, canvas, inp):
        ui.camera_bg(canvas, inp.frame, 0.55)
        ox, oy = 0, 0
        if self.state == "boom":
            k = clamp(1 - (inp.t - self.boom_t) / 0.6, 0, 1)
            ox, oy = int(random.uniform(-12, 12) * k), int(random.uniform(-12, 12) * k)
        view = np.roll(canvas, (oy, ox), (0, 1)) if (ox or oy) else canvas
        for it in self.items:
            if it.bomb:
                self.draw_bomb(view, it)
            else:
                name, skin, flesh, r = FRUITS[it.kind]
                ui.sphere(view, it.x, it.y, it.r, skin)
                cv2.ellipse(view, (int(it.x), int(it.y - it.r)), (6, 3), -30, 0, 360, (60, 190, 80), -1, cv2.LINE_AA)
        for h in self.halves:
            name, skin, flesh, r = FRUITS[h["kind"]]
            c = (int(h["x"]), int(h["y"]))
            cv2.ellipse(view, c, (int(h["r"]), int(h["r"])), h["ang"], 0, 180, skin, -1, cv2.LINE_AA)
            cv2.ellipse(view, c, (int(h["r"] - 5), int(h["r"] - 5)), h["ang"], 0, 180, flesh, -1, cv2.LINE_AA)
        for p in self.parts:
            cv2.circle(view, (int(p[0]), int(p[1])), 4, p[5], -1, cv2.LINE_AA)
        if view is not canvas:
            canvas[:] = view
        # blades
        for k, tr in self.trails.items():
            pts = [(p, t) for p, t in tr if inp.t - t < 0.28]
            for j in range(1, len(pts)):
                a = j / len(pts)
                cv2.line(canvas, tuple(int(v) for v in pts[j - 1][0]), tuple(int(v) for v in pts[j][0]),
                         (255, 255, 255), int(2 + 9 * a), cv2.LINE_AA)
                cv2.line(canvas, tuple(int(v) for v in pts[j - 1][0]), tuple(int(v) for v in pts[j][0]),
                         pal("accent"), int(1 + 4 * a), cv2.LINE_AA)
        for p in self.pops:
            ui.shadow_text(canvas, p[2], p[0], p[1], p[5], p[3], True, "c", alpha=clamp(1 - p[4] / 0.9, 0, 1))
        # HUD
        rrect(canvas, 20, 16, 250, 86, pal("bg"), 18, 0.7)
        text(canvas, f"{self.score}", 40, 51, 40, pal("text"), True)
        text(canvas, "SCORE", 235, 51, 16, pal("muted"), True, "r")
        left = max(0, self.t_left)
        rrect(canvas, W - 200, 16, W - 20, 86, pal("bg"), 18, 0.7)
        text(canvas, f"{int(left // 60)}:{int(left % 60):02d}", W - 110, 51, 40, pal("accent2") if left > 10 else pal("bad"), True, "c")
        ui.progress_bar(canvas, W // 2 - 220, 38, 440, 14, left / config.get("fruit", "duration"), pal("accent"), pal("bg"))
        if self.state == "ready":
            rrect(canvas, 300, 220, 980, 500, pal("card"), 28, 0.92, pal("accent"), 3)
            text(canvas, "FRUIT SLICE", W // 2, 275, 44, pal("accent"), True, "c")
            text(canvas, "Swipe your index finger (or drag the mouse) to slice fruit.", W // 2, 330, 24, pal("text"), False, "c")
            text(canvas, "Never slice a bomb!", W // 2, 366, 28, pal("bad"), True, "c")
            text(canvas, str(max(1, math.ceil(self.ready))), W // 2, 440, 80, pal("accent2"), True, "c")
        if self.state == "boom":
            k = clamp(1 - (inp.t - self.boom_t) / 1.0, 0, 1)
            cv2.circle(canvas, (int(self.bx), int(self.by)), int(60 + 500 * (1 - k)), (255, 255, 255), -1)
            text(canvas, "BOOM!", W // 2, H // 2, 120, (40, 40, 220), True, "c", alpha=clamp(k + 0.3, 0, 1))
