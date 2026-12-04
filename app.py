"""CV Arcade - main app: landing page, settings, leaderboards and the main loop."""
import math
import random
import time
import cv2
import numpy as np
import config
import leaderboard
import ui
from core import Inp, Scene, draw_board
from tracking import Services, PinchCursor, HAND_LINES
from ui import W, H, pal, text, rrect, Button, click_buttons, draw_buttons, clamp
from games_qr import QRQuiz, ScanAnswer
from game_fruit import FruitSlice
from game_mole import WhackMole
from game_react import ReactReaction
from fun_solar import SolarSystem
from fun_face import FaceMemes
from fun_periodic import PeriodicTable
from fun_sande import Sandevistan

WIN = "CV Arcade"

GAMES = [("1", "QR Quiz", "Scan, read, then type", "qr", QRQuiz),
         ("2", "Scan the Answer", "Show the right A-B-C-D card", "scan", ScanAnswer),
         ("3", "Fruit Slice", "Slice fruit, dodge bombs!", "fruit", FruitSlice),
         ("4", "Whack-a-Mole", "Pinch to whack the moles", "mole", WhackMole),
         ("5", "React Reaction", "Copy the face or hand pose", "react", ReactReaction)]
EXPLORE = [("6", "Solar System", "Pinch a planet to zoom in", "solar", SolarSystem),
           ("7", "The Face", "Your expressions become memes", "face", FaceMemes),
           ("8", "Periodic Table", "Zoom in, view atoms, build them", "table", PeriodicTable),
           ("9", "Sandevistan", "Pinch two corners, move fast", "sande", Sandevistan)]
BOARDS = [("qr_quiz", "QR Quiz"), ("scan_answer", "Scan the Answer"), ("fruit", "Fruit Slice"),
          ("mole", "Whack-a-Mole"), ("react", "React Reaction")]


# ===================================================================== Landing
class Landing(Scene):
    def get_needs(self):
        on = config.get("general", "hand_control")
        return {"camera": on, "hands": on, "face": False}

    def enter(self):
        rng = random.Random(4)
        self.bubbles = [[rng.uniform(0, W), rng.uniform(0, H), rng.uniform(8, 40), rng.uniform(8, 26)] for _ in range(16)]
        self.cards = []
        for i, it in enumerate(GAMES):
            self.cards.append(((40 + i * 244, 170, 224, 210), it, 44))
        for i, it in enumerate(EXPLORE):
            self.cards.append(((40 + i * 305, 440, 285, 190), it, 46))
        top = 16
        self.tools = [Button(W - 70, top, 54, 54, "", self.app.quit, "danger", icon="exit"),
                      Button(W - 134, top, 54, 54, "", self.app.toggle_fullscreen, icon="full"),
                      Button(W - 198, top, 54, 54, "", lambda: self.app.goto(Settings), icon="gear"),
                      Button(W - 262, top, 54, 54, "", self.app.toggle_theme, icon="sun" if ui.is_dark() else "moon"),
                      Button(40, 652, 270, 54, "Leaderboards", lambda: self.app.goto(Boards), "accent", 21, icon="trophy")]

    def escape(self):
        self.app.quit()

    def update(self, inp):
        self.tools[3].icon = "sun" if ui.is_dark() else "moon"
        if click_buttons(self.tools, inp):
            return
        for k in inp.keys:
            for num, name, sub, ic, cls in GAMES + EXPLORE:
                if k == ord(num):
                    self.app.goto(cls)
                    return
        if inp.clicked and inp.cursor is not None:
            for rect, it, _ in self.cards:
                x, y, w, h = rect
                if x <= inp.cursor[0] <= x + w and y <= inp.cursor[1] <= y + h:
                    self.app.goto(it[4])
                    return
        for b in self.bubbles:
            b[1] -= inp.dt * b[3]
            if b[1] < -50:
                b[0], b[1] = random.uniform(0, W), H + 50

    def draw(self, canvas, inp):
        ui.background(canvas)
        for x, y, r, _ in self.bubbles:
            cv2.circle(canvas, (int(x), int(y)), int(r), pal("line"), 1, cv2.LINE_AA)
        text(canvas, "CV ARCADE", 40, 52, 52, pal("accent"), True)
        text(canvas, "Computer Vision & IoT  -  games and discoveries you control with your hands", 42, 100, 20, pal("muted"), False)
        text(canvas, "MINI-GAMES", 42, 148, 20, pal("accent2"), True)
        text(canvas, "EXPLORE", 42, 418, 20, pal("accent2"), True)
        for rect, (num, name, sub, ic, cls), isz in self.cards:
            x, y, w, h = rect
            hov = inp.cursor is not None and x <= inp.cursor[0] <= x + w and y <= inp.cursor[1] <= y + h
            dy = -6 if hov else 0
            rrect(canvas, x, y + dy, x + w, y + h + dy, pal("hover") if hov else pal("card"), 24, 1.0,
                  pal("accent") if hov else pal("line"), 3 if hov else 2)
            ui.icon(ic, canvas, x + w // 2, y + int(h * 0.36) + dy, isz, pal("accent"), pal("accent2"))
            text(canvas, name, x + w // 2, y + int(h * 0.72) + dy, 25 if w > 300 else 21, pal("text"), True, "c")
            text(canvas, sub, x + w // 2, y + int(h * 0.88) + dy, 15 if w < 300 else 17, pal("muted"), False, "c")
            cv2.circle(canvas, (x + 26, y + 26 + dy), 15, pal("accent"), -1, cv2.LINE_AA)
            text(canvas, num, x + 26, y + 26 + dy, 16, ui.contrast(pal("accent")), True, "c")
        draw_buttons(canvas, self.tools, inp)
        text(canvas, "Pinch your thumb and index finger over a card - or just click it", 340, 679, 19, pal("muted"), False)
        for h in inp.hands:
            for a, b in HAND_LINES:
                cv2.line(canvas, tuple(int(v) for v in h.lm[a]), tuple(int(v) for v in h.lm[b]), pal("accent"), 2, cv2.LINE_AA)
            for p in h.lm:
                cv2.circle(canvas, (int(p[0]), int(p[1])), 4, pal("accent2"), -1, cv2.LINE_AA)


# ==================================================================== Settings
class Settings(Scene):
    PER = 12

    def enter(self):
        self.page = 0
        self.build()

    def escape(self):
        config.save()
        self.app.home()

    def build(self):
        self.rows = []
        items = config.SCHEMA[self.page * self.PER:(self.page + 1) * self.PER]
        for i, it in enumerate(items):
            y = 104 + i * 45
            self.rows.append((it, y, Button(870, y - 17, 56, 36, "-", lambda it=it: self.change(it, -1), size=22),
                              Button(936, y - 17, 56, 36, "+", lambda it=it: self.change(it, 1), size=22)))
        pages = math.ceil(len(config.SCHEMA) / self.PER)
        self.nav = [Button(16, 650, 150, 52, "Save & back", self.escape, "accent", 19),
                    Button(180, 650, 110, 52, "< Prev", lambda: self.goto_page(-1), size=19, enabled=self.page > 0),
                    Button(300, 650, 110, 52, "Next >", lambda: self.goto_page(1), size=19, enabled=self.page < pages - 1),
                    Button(W - 230, 650, 210, 52, "Reset defaults", self.reset, "danger", 19)]

    def goto_page(self, d):
        self.page += d
        self.build()

    def reset(self):
        config.reset()
        self.build()

    def change(self, it, d):
        sec, key, label, kind, lo, hi, step = it
        v = config.get(sec, key)
        if kind == "bool":
            v = not v
        elif kind == "choice":
            v = lo[(lo.index(v) + d) % len(lo)]
        else:
            v = clamp(v + d * step, lo, hi)
            v = int(round(v)) if kind == "int" else round(v, 3)
        config.set(sec, key, v)
        config.save()

    def update(self, inp):
        btns = list(self.nav)
        for it, y, m, p in self.rows:
            btns += [m, p]
        click_buttons(btns, inp)

    def draw(self, canvas, inp):
        ui.background(canvas)
        text(canvas, "SETTINGS", 40, 40, 36, pal("accent"), True)
        text(canvas, "Change the games on the fly - saved automatically", 260, 44, 18, pal("muted"), False)
        for it, y, m, p in self.rows:
            sec, key, label, kind, lo, hi, step = it
            rrect(canvas, 220, y - 20, 1010, y + 20, pal("card"), 12, 0.7)
            text(canvas, label, 240, y, 21, pal("text"), True)
            v = config.get(sec, key)
            vs = ("ON" if v else "OFF") if kind == "bool" else str(v)
            text(canvas, vs, 840, y, 21, pal("accent2"), True, "r")
            if kind == "bool":
                m.label = p.label = "~"
            m.draw(canvas, inp.cursor)
            p.draw(canvas, inp.cursor)
        draw_buttons(canvas, self.nav, inp)
        pages = math.ceil(len(config.SCHEMA) / self.PER)
        text(canvas, f"page {self.page + 1} / {pages}", 480, 676, 18, pal("muted"), False)
        text(canvas, "More options: open config.py in any text editor", W // 2, 710, 14, pal("muted"), False, "c")


# =================================================================== Leaderboards
class Boards(Scene):
    def enter(self):
        self.i, self.armed = 0, 0.0
        self.build()

    def build(self):
        self.btns = [Button(16, 14, 118, 48, "Menu", self.app.home, size=20)]
        for k, (key, name) in enumerate(BOARDS):
            self.btns.append(Button(40, 150 + k * 66, 260, 54, name, lambda k=k: self.pick(k), "accent" if k == self.i else "normal", 20))
        self.btns.append(Button(40, 560, 260, 50, "Clear this board", self.clear, "danger", 18))

    def pick(self, k):
        self.i = k
        self.build()

    def clear(self):
        if time.time() - self.armed < 3:
            leaderboard.clear(BOARDS[self.i][0])
            self.armed = 0.0
            self.btns[-1].label = "Clear this board"
        else:
            self.armed = time.time()
            self.btns[-1].label = "Press again to confirm"

    def update(self, inp):
        click_buttons(self.btns, inp)
        if self.armed and time.time() - self.armed > 3:
            self.armed = 0.0
            self.btns[-1].label = "Clear this board"

    def draw(self, canvas, inp):
        ui.background(canvas)
        draw_board(canvas, BOARDS[self.i][0], BOARDS[self.i][1])
        draw_buttons(canvas, self.btns, inp)


# ========================================================================== App
class App:
    def __init__(self):
        self.canvas = np.zeros((H, W, 3), np.uint8)
        self.svc = Services()
        self.pinch = PinchCursor()
        self.scenes, self.scene, self.running = {}, None, True
        self.now = time.time()
        self.mouse, self.mouse_down, self.mouse_click, self.mouse_up = (W // 2, H // 2), False, False, False
        self.mouse_t, self.wheel, self.keys, self._fs = 0.0, 0, [], None

    # ---- navigation
    def goto(self, cls):
        if self.scene is not None:
            self.scene.exit()
        self.scene = self.scenes.get(cls) or self.scenes.setdefault(cls, cls(self))
        self.scene.enter()

    def home(self):
        self.goto(Landing)

    def quit(self):
        self.running = False

    def toggle_theme(self):
        config.set("general", "theme", "light" if ui.is_dark() else "dark")
        config.save()

    def toggle_fullscreen(self):
        config.set("general", "fullscreen", not config.get("general", "fullscreen"))
        config.save()

    def apply_window(self):
        fs = config.get("general", "fullscreen")
        if fs != self._fs:
            self._fs = fs
            cv2.setWindowProperty(WIN, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN if fs else cv2.WINDOW_NORMAL)

    # ---- input
    def on_mouse(self, event, x, y, flags, _):
        self.mouse, self.mouse_t = (x, y), self.now
        if event == cv2.EVENT_LBUTTONDOWN:
            self.mouse_down = self.mouse_click = True
        elif event == cv2.EVENT_LBUTTONUP:
            self.mouse_down, self.mouse_up = False, True
        elif event == cv2.EVENT_MOUSEWHEEL:
            try:
                d = cv2.getMouseWheelDelta(flags)
            except AttributeError:
                d = flags
            self.wheel += 1 if d > 0 else -1

    def build_input(self, dt, needs):
        inp = Inp()
        inp.dt, inp.t = dt, self.now
        raw = self.svc.cam.read() if needs.get("camera") else None
        if raw is not None:
            inp.raw, inp.frame = raw, cv2.flip(raw, 1)
            if self.svc.hand is not None:
                inp.hands = self.svc.hand.process(inp.frame)
            if self.svc.face is not None:
                inp.face = self.svc.face.process(inp.frame)
        self.pinch.update(inp.hands)
        mouse_recent = self.now - self.mouse_t < 1.5 or self.mouse_down
        if self.pinch.pos is not None and not mouse_recent:
            inp.cursor, inp.using_hand = (float(self.pinch.pos[0]), float(self.pinch.pos[1])), True
        else:
            inp.cursor = self.mouse
        inp.mouse, inp.mouse_down = self.mouse, self.mouse_down
        inp.mouse_click, inp.mouse_up = self.mouse_click, self.mouse_up
        inp.pinches, inp.pinch_amount = self.pinch.slots, self.pinch.amount
        inp.pressed = self.pinch.pinching or self.mouse_down
        inp.clicked = self.pinch.down or self.mouse_click
        inp.released = self.pinch.up or self.mouse_up
        inp.wheel, inp.keys = self.wheel, self.keys
        self.mouse_click = self.mouse_up = False
        self.wheel, self.keys = 0, []
        return inp

    def draw_overlay(self, inp, needs):
        c = self.canvas
        if inp.cursor is not None:
            p = (int(inp.cursor[0]), int(inp.cursor[1]))
            col = pal("accent2") if inp.pressed or inp.pinch_amount > 0.8 else pal("accent")
            ring = 10 if inp.pressed else int(10 + 14 * (1 - inp.pinch_amount)) if inp.using_hand else 18
            cv2.circle(c, p, ring, col, -1 if inp.pressed else 3, cv2.LINE_AA)
            cv2.circle(c, p, 3, (255, 255, 255), -1, cv2.LINE_AA)
        msg = ""
        if needs.get("camera") and self.svc.cam.failed:
            msg = self.svc.cam.error
        elif needs.get("hands") and "hands" in self.svc.errors:
            msg = "Hand tracking unavailable - using the mouse. " + self.svc.errors["hands"].splitlines()[0][:90]
        elif needs.get("face") and "face" in self.svc.errors:
            msg = "Face tracking unavailable. " + self.svc.errors["face"].splitlines()[0][:90]
        if msg:
            rrect(c, 20, H - 40, 20 + ui.text_w(msg, 16, True) + 24, H - 8, pal("bad"), 10, 0.9)
            text(c, msg, 32, H - 24, 16, (255, 255, 255), True)

    # ---- main loop
    def run(self):
        cv2.namedWindow(WIN, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(WIN, W, H)
        cv2.setMouseCallback(WIN, self.on_mouse)
        self.home()
        last = time.time()
        try:
            while self.running:
                self.now = time.time()
                dt, last = min(self.now - last, 0.1), self.now
                self.apply_window()
                needs = self.scene.get_needs()
                self.svc.ensure(needs)
                inp = self.build_input(dt, needs)
                self.scene.update(inp)
                if not self.running:
                    break
                self.scene.draw(self.canvas, inp)
                self.draw_overlay(inp, needs)
                cv2.imshow(WIN, self.canvas)
                k = cv2.waitKey(1)
                if k != -1:
                    k &= 0xFF
                    if k == 27:
                        self.scene.escape()
                    else:
                        self.keys.append(k)
                if cv2.getWindowProperty(WIN, cv2.WND_PROP_VISIBLE) < 1:
                    break
        finally:
            self.svc.close()
            cv2.destroyAllWindows()
