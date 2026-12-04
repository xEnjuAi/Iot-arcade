"""Interactive 3: Periodic Table - click an element to zoom in, view its atom,
then try the Experiment: drag protons, neutrons and electrons to build elements."""
import math
import random
import cv2
import numpy as np
import config
import ui
from core import Scene
from data_elements import ELEMENTS, BY_Z, CATEGORIES, CAT_TEXT, shells, config_string
from ui import W, H, pal, text, rrect, Button, click_buttons, draw_buttons, lerp, clamp, ease

TX, TY, TW, TH, GAP = 46, 122, 64, 54, 2
PROTON, NEUTRON, ELECTRON = (80, 80, 235), (170, 170, 175), (255, 170, 60)   # BGR
ACX, ACY = 520, 385                                                           # atom centre
LCX = 668                                                                     # lab atom centre


def tile_rect(e):
    y = TY + e.row * (TH + GAP) + (14 if e.row >= 7 else 0)
    return TX + e.col * (TW + GAP), y, TW, TH


def cat_col(e):
    return CATEGORIES[e.category][1]


def period_group(e):
    period = e.row + 1 if e.row <= 6 else (6 if e.row == 7 else 7)
    return period, (e.col + 1 if e.row <= 6 else None)


def nucleus_image(p, n, seed=1):
    """Pre-rendered BGRA picture of a nucleus (red protons, grey neutrons)."""
    a = max(1, p + n)
    pr = int(clamp(70 / math.sqrt(a) * 0.55, 3, 16))
    c = pr * 1.75
    rad = int(c * math.sqrt(a) + pr * 2 + 4)
    img = np.zeros((rad * 2, rad * 2, 4), np.uint8)
    kinds = [PROTON] * p + [NEUTRON] * n
    random.Random(seed).shuffle(kinds)
    for i, col in enumerate(kinds):
        r_ = c * math.sqrt(i + 0.5)
        ang = i * 2.39996
        x, y = int(rad + r_ * math.cos(ang)), int(rad + r_ * math.sin(ang))
        cv2.circle(img, (x, y), pr, (*col, 255), -1, cv2.LINE_AA)
        cv2.circle(img, (x, y), pr, (30, 30, 40, 255), 1, cv2.LINE_AA)
        cv2.circle(img, (x - pr // 3, y - pr // 3), max(1, pr // 3), (255, 255, 255, 255), -1, cv2.LINE_AA)
    return img, rad


def draw_atom(canvas, cx, cy, p, n, e, t, z_for_shells, nuc_cache, max_r=250):
    """Bohr-style atom: nucleus + shells + orbiting electrons."""
    key = (p, n)
    if nuc_cache.get("key") != key:
        nuc_cache["key"], (nuc_cache["img"], nuc_cache["rad"]) = key, nucleus_image(p, n, p * 31 + n)
    rn = nuc_cache["rad"]
    sh = shells(e, z_for_shells) if e > 0 else []
    if sh:
        gap = min(52, (max_r - rn - 24) / max(1, len(sh) - 1) if len(sh) > 1 else 52)
        gap = max(16, gap)
    for k, cnt in enumerate(sh):
        r = rn + 30 + k * gap
        cv2.circle(canvas, (cx, cy), int(r), pal("line"), 1, cv2.LINE_AA)
        sp = 1.4 / (k + 1) ** 0.7
        for j in range(cnt):
            a = t * sp + j * 2 * math.pi / cnt + k
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            ui.sphere(canvas, x, y, 7, ELECTRON)
    if p + n > 0:
        ui.blit(canvas, nuc_cache["img"], cx, cy, 1.0 + 0.015 * math.sin(t * 3))
    return sh


class PeriodicTable(Scene):
    needs = {"camera": True, "hands": True, "face": False}

    def enter(self):
        self.mode, self.sel, self.zt, self.t = "table", None, 0.0, 0.0
        self.layer, self.layer_theme, self.hover = None, None, None
        self.nuc = {}
        self.lab_reset()
        self.build_buttons()

    def build_buttons(self):
        self.menu = Button(16, 14, 118, 48, "Menu", self.app.home, size=20)
        self.back_tbl = Button(16, 14, 118, 48, "Table", self.to_table, size=20)
        self.d_btns = [Button(510, 565, 190, 54, "View Atom", lambda: self.set_mode("atom"), "accent", 22),
                       Button(715, 565, 190, 54, "Experiment", lambda: self.set_mode("lab"), "good", 22),
                       Button(920, 565, 78, 54, "<", lambda: self.step(-1), size=26),
                       Button(1006, 565, 78, 54, ">", lambda: self.step(1), size=26),
                       Button(1100, 104, 60, 46, "X", self.to_table, "danger", 22)]
        self.a_btns = [Button(900, 560, 330, 54, "Experiment", lambda: self.set_mode("lab"), "good", 22),
                       Button(900, 624, 330, 54, "Back to element", lambda: self.set_mode("detail"), size=20)]
        self.l_btns = [Button(40, 640, 150, 48, "Reset", self.lab_reset, size=20),
                       Button(200, 640, 190, 48, "New challenge", self.new_challenge, "accent", 19),
                       Button(400, 640, 150, 48, "Free play", self.free_play, size=19)]

    def set_mode(self, m):
        self.mode = m
        if m == "atom":
            self.nuc = {}

    def to_table(self):
        self.mode = "table"

    def step(self, d):
        z = (self.sel.z - 1 + d) % 118 + 1
        self.sel = BY_Z[z]

    # ------------------------------------------------------------ lab state
    def lab_reset(self):
        self.p = self.n = self.e = 0
        self.held, self.target, self.success, self.confetti = None, None, False, []
        self.lab_nuc = {}

    def new_challenge(self):
        self.lab_reset()
        self.target = random.randint(2, min(config.get("periodic", "max_particles"), 36))

    def free_play(self):
        self.lab_reset()

    def bins(self):
        return {"p": (940, 110), "n": (940, 250), "e": (940, 390)}

    # ----------------------------------------------------------- update
    def update(self, inp):
        self.t += inp.dt
        if self.mode == "table":
            click_buttons([self.menu], inp)
            self.hover = None
            if inp.cursor is not None:
                cx, cy = inp.cursor
                for e in ELEMENTS:
                    x, y, w, h = tile_rect(e)
                    if x <= cx <= x + w and y <= cy <= y + h:
                        self.hover = e
                        break
            if inp.clicked and self.hover is not None and not self.menu.hit(inp.cursor):
                self.sel, self.zt, self.mode = self.hover, 0.0, "zoom"
        elif self.mode == "zoom":
            self.zt += inp.dt / 0.4
            if self.zt >= 1:
                self.mode = "detail"
        elif self.mode == "detail":
            click_buttons([self.back_tbl] + self.d_btns, inp)
        elif self.mode == "atom":
            click_buttons([self.back_tbl] + self.a_btns, inp)
        elif self.mode == "lab":
            self.lab_update(inp)

    def counts(self):
        return {"p": self.p, "n": self.n, "e": self.e}

    def add(self, k, d=1):
        cap = config.get("periodic", "max_particles")
        v = clamp(getattr(self, k) + d, 0, cap if k != "n" else cap + 12)
        if v != getattr(self, k):
            setattr(self, k, v)
            self.lab_nuc = {}
            self.check_success()

    def check_success(self):
        if self.target and self.p == self.target and self.e == self.target and not self.success:
            self.success = True
            for _ in range(80):
                a = random.uniform(0, 6.28)
                s = random.uniform(100, 500)
                self.confetti.append([LCX, ACY, math.cos(a) * s, math.sin(a) * s - 200, random.choice((PROTON, NEUTRON, ELECTRON, (90, 220, 120))), 1.6])

    def lab_update(self, inp):
        for c in self.confetti:
            c[3] += 700 * inp.dt
            c[0] += c[2] * inp.dt
            c[1] += c[3] * inp.dt
            c[5] -= inp.dt
        self.confetti = [c for c in self.confetti if c[5] > 0]
        if self.held is None:
            if click_buttons([self.back_tbl] + self.l_btns, inp):
                return
            if inp.clicked and inp.cursor is not None:
                cx, cy = inp.cursor
                for k, (x, y) in self.bins().items():
                    if x + 190 <= cx <= x + 300 and y + 60 <= cy <= y + 100:
                        self.add(k, -1)
                        return
                    if x <= cx <= x + 300 and y <= cy <= y + 100:
                        self.held = [k, cx, cy, 0.0, (cx, cy)]
                        return
        else:
            if inp.cursor is not None:
                px, py = self.held[4]
                self.held[1], self.held[2] = inp.cursor
                self.held[3] = max(self.held[3], math.hypot(inp.cursor[0] - px, inp.cursor[1] - py))
            if inp.released or not inp.pressed:
                k, x, y, travel, _ = self.held
                if travel < 18 or math.hypot(x - LCX, y - ACY) < 270:
                    self.add(k, 1)
                self.held = None

    # ------------------------------------------------------------- draw
    def table_layer(self):
        if self.layer is None or self.layer_theme != ui.theme():
            lay = np.zeros((H, W, 3), np.uint8)
            ui.background(lay)
            for e in ELEMENTS:
                x, y, w, h = tile_rect(e)
                self.draw_tile(lay, e, x, y, w, h, small=True)
            for row, label in ((5, "57-71"), (6, "89-103")):
                x, y = TX + 2 * (TW + GAP), TY + row * (TH + GAP)
                rrect(lay, x, y, x + TW, y + TH, None, 8, outline=pal("line"), th=1)
                text(lay, label, x + TW // 2, y + TH // 2, 13, pal("muted"), False, "c")
            self.layer, self.layer_theme = lay, ui.theme()
        return self.layer

    def draw_tile(self, img, e, x, y, w, h, small=False):
        col = cat_col(e)
        rrect(img, x, y, x + w, y + h, col, 8 if small else 24)
        tc = ui.contrast(col)
        if small:
            text(img, str(e.z), x + 5, y + 10, 11, tc)
            text(img, e.symbol, x + w // 2, y + h // 2 + 6, 24, tc, True, "c")
        else:
            text(img, str(e.z), x + w * 0.07, y + h * 0.09, int(h * 0.075), tc, True)
            text(img, f"{e.mass:g}", x + w * 0.93, y + h * 0.09, int(h * 0.06), tc, False, "r")
            text(img, e.symbol, x + w // 2, y + h * 0.46, int(h * 0.42), tc, True, "c")
            text(img, e.name, x + w // 2, y + h * 0.84, int(h * 0.1), tc, True, "c")

    def draw(self, canvas, inp):
        m = self.mode
        if m in ("table", "zoom", "detail"):
            canvas[:] = self.table_layer()
            text(canvas, "PERIODIC TABLE", 150, 38, 28, pal("accent"), True)
            # legend
            x = 40
            for key, (name, col) in CATEGORIES.items():
                rrect(canvas, x, 80, x + 14, 94, col, 4)
                w = text(canvas, name, x + 20, 87, 13, pal("muted"), False)
                x += w + 40
            if m == "table":
                if self.hover is not None:
                    e = self.hover
                    x, y, w, h = tile_rect(e)
                    cx, cy = x + w / 2, y + h / 2
                    rrect(canvas, cx - w * 0.75, cy - h * 0.75, cx + w * 0.75, cy + h * 0.75, cat_col(e), 12, 1.0, pal("text"), 2)
                    tc = ui.contrast(cat_col(e))
                    text(canvas, str(e.z), cx - w * 0.68, cy - h * 0.55, 11, tc)
                    text(canvas, e.symbol, cx, cy + 2, 34, tc, True, "c")
                    info = f"{e.z}  {e.name}   -   mass {e.mass:g}   -   {CATEGORIES[e.category][0]}"
                    text(canvas, info, W // 2, 690, 22, pal("text"), True, "c")
                else:
                    text(canvas, "Point at an element and pinch (or click) to zoom in", W // 2, 690, 20, pal("muted"), False, "c")
                draw_buttons(canvas, [self.menu], inp)
                return
            # dim table behind the zoomed card
            ov = np.full_like(canvas, pal("bg"))
            cv2.addWeighted(ov, 0.8 if m == "detail" else 0.8 * ease(self.zt), canvas, 1 - (0.8 if m == "detail" else 0.8 * ease(self.zt)), 0, canvas)
            e = self.sel
            if m == "zoom":
                k = ease(self.zt)
                x0, y0, w0, h0 = tile_rect(e)
                x, y, w, h = lerp(x0, 110, k), lerp(y0, 130, k), lerp(w0, 360, k), lerp(h0, 360, k)
                self.draw_tile(canvas, e, int(x), int(y), int(w), int(h), small=k < 0.15)
                return
            self.draw_detail(canvas, inp)
        elif m == "atom":
            self.draw_atom_view(canvas, inp)
        elif m == "lab":
            self.draw_lab(canvas, inp)

    def draw_detail(self, canvas, inp):
        e = self.sel
        rrect(canvas, 80, 90, 1200, 650, pal("card"), 30, 0.97, cat_col(e), 3)
        self.draw_tile(canvas, e, 110, 130, 360, 360)
        text(canvas, e.name, 510, 140, 50, pal("text"), True)
        text(canvas, CATEGORIES[e.category][0], 510, 188, 24, cat_col(e) if ui.is_dark() else pal("accent2"), True)
        period, group = period_group(e)
        rows = [("Atomic number", str(e.z)), ("Atomic mass", f"{e.mass:g}"),
                ("Protons / Neutrons / Electrons", f"{e.z} / {e.neutrons} / {e.z}"),
                ("Period / Group", f"{period} / {group if group else '-'}"), ("At room temperature", e.state),
                ("Electron shells", " , ".join(str(v) for v in shells(e.z, e.z)))]
        for i, (a, v) in enumerate(rows):
            y = 235 + i * 36
            text(canvas, a, 510, y, 19, pal("muted"), True)
            text(canvas, v, 880, y, 21, pal("text"), True)
        ui.text_block(canvas, "Fun fact: " + e.fact, 510, 455, 21, 660, pal("text"))
        draw_buttons(canvas, [self.back_tbl] + self.d_btns, inp)

    def draw_atom_view(self, canvas, inp):
        ui.background(canvas)
        e = self.sel
        text(canvas, f"{e.name} atom", 150, 38, 28, pal("accent"), True)
        sh = draw_atom(canvas, ACX, ACY, e.z, e.neutrons, e.z, self.t, e.z, self.nuc)
        rrect(canvas, 880, 90, 1255, 540, pal("card"), 24, 0.93, pal("accent"), 2)
        text(canvas, e.symbol, 920, 150, 64, pal("accent"), True)
        text(canvas, f"#{e.z}  {e.name}", 1010, 150, 24, pal("text"), True)
        for i, (lab, val, col) in enumerate((("Protons", e.z, PROTON), ("Neutrons", e.neutrons, NEUTRON), ("Electrons", e.z, ELECTRON))):
            y = 225 + i * 52
            ui.sphere(canvas, 915, y, 13, col)
            text(canvas, lab, 945, y, 24, pal("text"), True)
            text(canvas, str(val), 1230, y, 28, pal("accent2"), True, "r")
        text(canvas, "Electrons per shell", 905, 395, 18, pal("muted"), True)
        text(canvas, " , ".join(str(v) for v in sh), 905, 428, 24, pal("text"), True)
        ui.text_block(canvas, "Protons (+) and neutrons sit in the nucleus. Electrons (-) whiz around in shells.", 905, 458, 17, 330, pal("muted"))
        draw_buttons(canvas, [self.back_tbl] + self.a_btns, inp)

    def draw_lab(self, canvas, inp):
        ui.background(canvas)
        text(canvas, "ATOM LAB", 150, 38, 28, pal("accent"), True)
        cv2.circle(canvas, (LCX, ACY), 255, pal("line"), 2, cv2.LINE_AA)
        text(canvas, "drop particles inside the circle", LCX, 122, 17, pal("muted"), False, "c")
        el = BY_Z.get(self.p)
        sh = draw_atom(canvas, LCX, ACY, self.p, self.n, self.e, self.t, self.p if self.e == self.p else None, self.lab_nuc, 240)
        # bins
        labels = {"p": ("Proton", "+1", PROTON), "n": ("Neutron", "0", NEUTRON), "e": ("Electron", "-1", ELECTRON)}
        for k, (x, y) in self.bins().items():
            name, ch, col = labels[k]
            rrect(canvas, x, y, x + 300, y + 100, pal("card"), 20, 0.95, pal("line"), 2)
            ui.sphere(canvas, x + 48, y + 50, 26, col)
            text(canvas, name, x + 90, y + 32, 24, pal("text"), True)
            text(canvas, f"charge {ch}", x + 90, y + 68, 18, pal("muted"), True)
            text(canvas, str(getattr(self, k)), x + 285, y + 32, 34, pal("accent2"), True, "r")
            rrect(canvas, x + 232, y + 60, x + 292, y + 94, pal("bg"), 10, 1.0, pal("line"), 1)
            text(canvas, "-1", x + 262, y + 77, 18, pal("text"), True, "c")
        text(canvas, "Tap a box, or drag a particle into the circle", 1090, 530, 16, pal("muted"), False, "c")
        # readout
        rrect(canvas, 30, 90, 400, 360, pal("card"), 24, 0.93, pal("accent"), 2)
        if el is None:
            text(canvas, "?", 215, 190, 90, pal("muted"), True, "c")
            text(canvas, "Add protons to make an element", 215, 290, 18, pal("text"), True, "c")
        else:
            text(canvas, el.symbol, 215, 180, 96, pal("accent"), True, "c")
            text(canvas, el.name, 215, 250, 34, pal("text"), True, "c")
            text(canvas, f"{el.name}-{self.p + self.n}  (mass number {self.p + self.n})", 215, 292, 18, pal("muted"), True, "c")
            ch = self.p - self.e
            kind = "neutral atom" if ch == 0 else (f"ion  {'+' if ch > 0 else ''}{ch}")
            text(canvas, kind, 215, 322, 20, pal("good") if ch == 0 else pal("accent2"), True, "c")
            if el and self.n == el.neutrons and ch == 0:
                text(canvas, "most common form", 215, 345, 16, pal("good"), False, "c")
        if self.target:
            t = BY_Z[self.target]
            rrect(canvas, 30, 380, 400, 500, pal("card"), 20, 0.93, pal("accent2"), 2)
            if self.success:
                text(canvas, "You built it!", 215, 425, 32, pal("good"), True, "c")
                text(canvas, f"{t.name} ({t.symbol}) has {t.z} protons and {t.z} electrons", 215, 470, 15, pal("text"), False, "c")
            else:
                text(canvas, "CHALLENGE", 215, 408, 18, pal("muted"), True, "c")
                text(canvas, f"Build {t.name}", 215, 450, 34, pal("accent2"), True, "c")
                text(canvas, "same number of protons and electrons", 215, 482, 14, pal("muted"), False, "c")
        for c in self.confetti:
            cv2.circle(canvas, (int(c[0]), int(c[1])), 6, c[4], -1, cv2.LINE_AA)
        if self.held is not None:
            ui.sphere(canvas, self.held[1], self.held[2], 18, labels[self.held[0]][2])
        draw_buttons(canvas, [self.back_tbl] + self.l_btns, inp)
