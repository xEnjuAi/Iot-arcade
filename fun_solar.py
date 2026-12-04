"""Interactive 1: Solar System (JARVIS style).
Spread two hands apart (or scroll / Expand button) to expand the orbits.
Pinch or click a planet to ZOOM IN to it; spread two hands to zoom further."""
import math
import numpy as np
import cv2
import config
import planet_render
import ui
from core import Scene
from data_space import BODIES
from ui import W, H, pal, text, rrect, Button, click_buttons, draw_buttons, lerp, clamp, ease

CX, CY = 460, 385
RBIG = 165                       # planet radius in the zoomed view (before the zoom scale)
SPIN = {"Venus": -0.12, "Uranus": -0.25, "Jupiter": 0.8, "Saturn": 0.7, "Sun": 0.1, "Mercury": 0.15}
# name: [(orbit radius x planet, size x planet, speed, label)]
MOONS = {"Earth": [(1.95, 0.27, 0.9, "Moon")],
         "Mars": [(1.6, 0.07, 2.2, "Phobos"), (2.1, 0.05, 1.3, "Deimos")],
         "Jupiter": [(1.45, 0.08, 2.4, "Io"), (1.75, 0.07, 1.8, "Europa"), (2.1, 0.11, 1.3, "Ganymede"), (2.5, 0.10, 0.9, "Callisto")]}


def draw_rings(canvas, cx, cy, r, front):
    a0, a1 = (0, 180) if front else (180, 360)
    k = 0.3
    for rad in np.arange(1.35, 2.1, 0.018):
        if 1.74 < rad < 1.8:           # the gap in Saturn's rings
            continue
        shade = 0.75 + 0.25 * math.sin(rad * 40)
        col = (int(150 * shade), int(190 * shade), int(225 * shade))
        cv2.ellipse(canvas, (int(cx), int(cy)), (int(rad * r), int(rad * r * k)), -16, a0, a1, col, 2, cv2.LINE_AA)


class SolarSystem(Scene):
    needs = {"camera": True, "hands": True, "face": False}

    def enter(self):
        rng = np.random.RandomState(7)
        self.stars = [(rng.randint(0, 930), rng.randint(0, H), rng.uniform(0.5, 2.0), rng.uniform(0, 6.28)) for _ in range(150)]
        self.phase = [rng.uniform(0, 6.28) for _ in BODIES]
        self.t, self.expand, self.tgt, self.sel, self.sel_t, self.paused = 0.0, 0.6, 0.6, None, 0.0, False
        self.focus, self.zt, self.zscale, self.zgoal = None, 0.0, 1.0, 1.0
        self.btns = [Button(16, 14, 118, 48, "Menu", self.app.home, size=20),
                     Button(16, 660, 170, 46, "Expand / Shrink", self.toggle, size=17),
                     Button(196, 660, 120, 46, "Pause", self.pause, size=17)]
        self.zbtns = [Button(16, 660, 190, 46, "Back to system", self.unzoom, "accent", 17),
                      Button(216, 660, 100, 46, "< Prev", lambda: self.step(-1), size=17),
                      Button(326, 660, 100, 46, "Next >", lambda: self.step(1), size=17)]

    def escape(self):
        if self.focus is not None:
            self.unzoom()
        else:
            self.app.home()

    def active_btns(self):
        return [self.btns[0]] + self.zbtns if self.focus is not None else self.btns

    def toggle(self):
        self.tgt = 0.6 if self.tgt > 0.9 else 1.15

    def pause(self):
        self.paused = not self.paused
        self.btns[2].label = "Play" if self.paused else "Pause"

    def zoom_to(self, i):
        self.focus, self.sel, self.sel_t, self.zscale, self.zgoal = i, i, 0.0, 1.0, 1.0

    def unzoom(self):
        self.focus = None

    def step(self, d):
        self.zoom_to((self.focus + d) % len(BODIES))

    def positions(self):
        out = [(0, CX, CY, BODIES[0]["r"] * (0.7 + self.expand * 0.5))]
        zoom = 0.75 + self.expand * 0.35
        for i in range(1, len(BODIES)):
            rx = (78 + (i - 1) * 46) * self.expand
            a = self.phase[i] + self.t * (1.1 / i ** 0.85)
            out.append((i, CX + rx * math.cos(a), CY + rx * 0.42 * math.sin(a), BODIES[i]["r"] * zoom))
        return out

    def update(self, inp):
        if not self.paused:
            self.t += inp.dt * config.get("solar", "orbit_speed")
        two = len(inp.hands) == 2
        spread = clamp((float(np.linalg.norm(inp.hands[0].lm[9] - inp.hands[1].lm[9])) - 150) / 650, 0, 1) if two else None
        if self.focus is None:
            if spread is not None:
                self.tgt = lerp(0.5, 1.2, spread)
            if inp.wheel:
                self.tgt = clamp(self.tgt + 0.08 * inp.wheel, 0.45, 1.25)
        else:
            if spread is not None:
                self.zgoal = lerp(0.7, 1.4, spread)
            if inp.wheel:
                self.zgoal = clamp(self.zgoal + 0.08 * inp.wheel, 0.7, 1.4)
        self.zscale += (self.zgoal - self.zscale) * min(1, inp.dt * 6)
        self.expand += (self.tgt - self.expand) * min(1, inp.dt * 5)
        self.zt = clamp(self.zt + inp.dt * (2.2 if self.focus is not None else -2.6), 0, 1)
        self.sel_t += inp.dt
        if click_buttons(self.active_btns(), inp):
            return
        if inp.clicked and inp.cursor is not None and self.focus is None:
            best = None
            for i, x, y, r in self.positions():
                d = math.hypot(inp.cursor[0] - x, inp.cursor[1] - y)
                if d < r + 16 and (best is None or d < best[0]):
                    best = (d, i)
            if best:
                self.zoom_to(best[1])

    # ---------------------------------------------------------------- draw
    def draw_system(self, canvas, inp, pos):
        acc, tw = pal("accent"), inp.t
        for x, y, s, ph in self.stars:
            b = int(120 + 100 * math.sin(tw * 1.5 + ph))
            cv2.circle(canvas, (x, y), int(s), (b, b, b) if ui.is_dark() else (b // 2, b // 2, b // 3), -1)
        for k, rad in enumerate((120, 215, 330, 440)):
            ang = (tw * (20 + k * 6) * (1 if k % 2 else -1)) % 360
            rr = rad * self.expand * 0.95 + 20
            for seg in range(0, 360, 30):
                cv2.ellipse(canvas, (CX, CY), (int(rr), int(rr * 0.42)), 0, seg + ang, seg + ang + 14, acc, 1, cv2.LINE_AA)
        for i, x, y, r in pos[1:]:
            rx = (78 + (i - 1) * 46) * self.expand
            cv2.ellipse(canvas, (CX, CY), (int(rx), int(rx * 0.42)), 0, 0, 360, acc, 1, cv2.LINE_AA)
        sr = pos[0][3]
        for k in range(6, 0, -1):
            ov = canvas.copy()
            cv2.circle(ov, (CX, CY), int(sr * (1 + k * 0.28)), (40, 170, 255), -1, cv2.LINE_AA)
            cv2.addWeighted(ov, 0.07, canvas, 0.93, 0, canvas)
        ui.sphere(canvas, CX, CY, sr, BODIES[0]["color"], (0, 0))
        hover = None
        for i, x, y, r in pos[1:]:
            if i == 6:
                cv2.ellipse(canvas, (int(x), int(y)), (int(r * 2.1), int(r * 0.7)), -18, 180, 360, (170, 210, 235), 3, cv2.LINE_AA)
            ui.sphere(canvas, x, y, r, BODIES[i]["color"])
            if i == 6:
                cv2.ellipse(canvas, (int(x), int(y)), (int(r * 2.1), int(r * 0.7)), -18, 0, 180, (170, 210, 235), 3, cv2.LINE_AA)
            if inp.cursor is not None and math.hypot(inp.cursor[0] - x, inp.cursor[1] - y) < r + 16:
                hover = (i, x, y, r)
        if hover and self.focus is None:
            i, x, y, r = hover
            text(canvas, BODIES[i]["name"], x, y - r - 22, 20, pal("accent2"), True, "c")

    def draw_zoomed(self, canvas, inp, pos):
        k = ease(self.zt)
        i = self.focus
        _, ox, oy, orad = pos[i]
        b = BODIES[i]
        name = b["name"]
        R = lerp(orad, RBIG * self.zscale, k)
        cx, cy = lerp(ox, CX, k), lerp(oy, CY - 5, k)
        phi = inp.t * 0.4 * SPIN.get(name, 0.45)
        if name == "Saturn":
            draw_rings(canvas, cx, cy, R, front=False)
        moons = []
        for orad_f, size_f, speed, label in MOONS.get(name, []):
            a = inp.t * speed + orad_f * 2
            mx, my = cx + math.cos(a) * orad_f * R, cy + math.sin(a) * orad_f * R * 0.34
            moons.append((math.sin(a), mx, my, size_f * R, label, orad_f))
            cv2.ellipse(canvas, (int(cx), int(cy)), (int(orad_f * R), int(orad_f * R * 0.34)), 0, 0, 360, pal("line"), 1, cv2.LINE_AA)
        for s_, mx, my, mr, label, _ in moons:
            if s_ < 0:
                ui.sphere(canvas, mx, my, max(2, mr), (190, 190, 195))
        ui.blit(canvas, planet_render.render(name, phi), cx, cy, max(0.02, R / planet_render.R))
        if name == "Saturn":
            draw_rings(canvas, cx, cy, R, front=True)
        for s_, mx, my, mr, label, _ in moons:
            if s_ >= 0:
                ui.sphere(canvas, mx, my, max(2, mr), (190, 190, 195))
            if k > 0.9:
                text(canvas, label, mx, my - mr - 12, 15, pal("accent2"), True, "c", alpha=0.9)
        if k > 0.5:
            a = clamp((k - 0.5) * 2, 0, 1)
            for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                px, py = int(CX + sx * 410), int(CY - 5 + sy * 300)
                cv2.line(canvas, (px, py), (px - sx * 30, py), pal("accent"), 2, cv2.LINE_AA)
                cv2.line(canvas, (px, py), (px, py - sy * 30), pal("accent"), 2, cv2.LINE_AA)
            text(canvas, f"ZOOM  x{self.zscale:.1f}", 150, 76, 18, pal("accent2"), True, alpha=a)
            text(canvas, "Spread both hands to zoom more", 640, 684, 18, pal("muted"), False, "c", alpha=a)

    def draw(self, canvas, inp):
        ui.camera_bg(canvas, inp.frame, 0.86)
        acc = pal("accent")
        pos = self.positions()
        self.draw_system(canvas, inp, pos)
        if self.zt > 0.01:
            shade = canvas.copy()
            shade[:] = np.array(pal("bg"), np.uint8)
            cv2.addWeighted(shade, 0.9 * ease(self.zt), canvas, 1 - 0.9 * ease(self.zt), 0, canvas)
            self.draw_zoomed(canvas, inp, pos)
        text(canvas, "SOLAR SYSTEM  //  HOLO-SCAN", 150, 38, 26, acc, True)
        if self.focus is None:
            text(canvas, "Spread both hands apart to expand  -  pinch a planet to zoom in", 640, 684, 18, pal("muted"), False, "c")
        # info panel
        px = 930
        rrect(canvas, px, 90, 1255, 700, pal("bg"), 20, 0.82, acc, 2)
        if self.sel is None:
            text(canvas, "NO TARGET", px + 28, 140, 22, pal("muted"), True)
            ui.text_block(canvas, "Pinch your thumb and index finger on a planet - or click it - to zoom in and see what it is.",
                          px + 28, 175, 22, 270, pal("text"))
        else:
            b = BODIES[self.sel]
            text(canvas, b["name"].upper(), px + 28, 140, 42, acc, True)
            text(canvas, b["kind"], px + 28, 182, 20, pal("accent2"), True)
            rows = [("Diameter", b["diameter"]), ("From Sun", b["dist"]), ("Year", b["year"]),
                    ("Day", b["day"]), ("Moons", b["moons"]), ("Temp", b["temp"])]
            for k, (a, v) in enumerate(rows):
                y = 225 + k * 34
                text(canvas, a, px + 28, y, 18, pal("muted"), True)
                text(canvas, v, px + 130, y, 18, pal("text"), True)
                cv2.line(canvas, (px + 28, y + 17), (px + 300, y + 17), pal("line"), 1)
            n = int(self.sel_t * config.get("solar", "type_speed"))
            shown, y = 0, 450
            for ln in ui.wrap(b["text"], 21, 275):
                text(canvas, ln[:max(0, n - shown)], px + 28, y, 21, pal("text"))
                shown += len(ln) + 1
                y += 30
        draw_buttons(canvas, self.active_btns(), inp)
