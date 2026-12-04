"""Interactive 2: The Face - every expression shows a meme picture on the right.
Replace the pictures in assets/memes (same file names) with your own memes."""
import cv2
import numpy as np
import config
import expressions as ex
import tracking
import ui
from core import Scene
from ui import W, H, pal, text, rrect, Button, click_buttons, draw_buttons, ease, clamp

ORDER = [ex.ACTUALLY, ex.HAPPY, ex.SAD, ex.ANGRY, ex.MOGGING, ex.UWU, ex.SHOCKED, ex.THINKER, ex.NO_FACE, ex.NEUTRAL, ex.SUS]
FILES = {ex.ACTUALLY: "actually", ex.HAPPY: "happy", ex.SAD: "sad", ex.ANGRY: "angry", ex.MOGGING: "mogging", ex.UWU: "uwu",
         ex.SHOCKED: "shocked", ex.THINKER: "thinker", ex.NO_FACE: "noface", ex.NEUTRAL: "neutral", ex.SUS: "sus"}
NAMES = {ex.ACTUALLY: "Erm, actually", ex.HAPPY: "Happy", ex.SAD: "Sad", ex.ANGRY: "Angry", ex.MOGGING: "Mogging", ex.UWU: "UwU",
         ex.SHOCKED: "Shocked", ex.THINKER: "The Thinker", ex.NO_FACE: "No face found", ex.NEUTRAL: "Neutral", ex.SUS: "Sus"}
BG = {ex.ACTUALLY: (230, 230, 230), ex.HAPPY: (120, 220, 255), ex.SAD: (230, 180, 120), ex.ANGRY: (120, 120, 240), ex.MOGGING: (150, 150, 150),
      ex.UWU: (200, 170, 255), ex.SHOCKED: (150, 235, 190), ex.THINKER: (190, 200, 150), ex.NO_FACE: (120, 120, 120),
      ex.NEUTRAL: (210, 210, 200), ex.SUS: (140, 190, 235)}


def placeholder(label, size=360):
    img = np.full((size, size, 3), BG[label], np.uint8)
    c, r = size // 2, int(size * 0.3)
    kind = {ex.MOGGING: "NEUTRAL", ex.UWU: "HAPPY", ex.THINKER: "NEUTRAL", ex.ACTUALLY: "NEUTRAL"}.get(label, label)
    ui.face_icon(img, c, c - 20, r, "NOFACE" if label == ex.NO_FACE else kind)
    if label == ex.MOGGING:
        cv2.line(img, (c + r - 10, c + r + 60), (c + int(r * 0.55), c + int(r * 0.55)), (70, 205, 255), 16, cv2.LINE_AA)
    elif label == ex.UWU:
        for s in (-1, 1):
            cv2.line(img, (c + s * 70, c + r + 55), (c + s * 6, c + r - 5), (70, 205, 255), 14, cv2.LINE_AA)
    elif label == ex.ACTUALLY:
        cv2.line(img, (c + r + 40, c + r + 70), (c + r + 40, c + 20), (70, 205, 255), 16, cv2.LINE_AA)
    elif label == ex.THINKER:
        cv2.circle(img, (c, c + r + 8), 34, (70, 205, 255), -1, cv2.LINE_AA)
    ui.text(img, "put your own meme here", c, size - 22, 16, (60, 60, 60), False, "c")
    return img


def load_memes():
    folder = config.BASE_DIR / config.get("face", "memes_folder")
    folder.mkdir(parents=True, exist_ok=True)
    out = {}
    for label, stem in FILES.items():
        img = None
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            p = folder / (stem + ext)
            if p.exists():
                img = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
                break
        if img is None:
            img = placeholder(label)
            cv2.imwrite(str(folder / (stem + ".png")), img)
        out[label] = img
    return out


class FaceMemes(Scene):
    needs = {"camera": True, "hands": True, "face": True}

    def enter(self):
        self.memes = load_memes()
        self.engine = ex.ExpressionEngine()
        self.label, self.t_change, self.cal = ex.NO_FACE, 0.0, 0.0
        self.btns = [Button(16, 14, 118, 48, "Menu", self.app.home, size=20),
                     Button(W - 200, 14, 180, 48, "Recalibrate", self.engine.reset_calibration, size=18)]

    def update(self, inp):
        click_buttons(self.btns, inp)
        if not self.engine.calibrated:
            self.cal = self.engine.calibrate(inp.face)
            return
        lab = self.engine.classify(inp.face, inp.hands)
        if lab != self.label:
            self.label, self.t_change = lab, inp.t

    def draw(self, canvas, inp):
        ui.background(canvas)
        rrect(canvas, 0, 0, W, 76, pal("bg"), 0, 0.6)
        text(canvas, "THE FACE", 150, 38, 30, pal("accent"), True)
        pw = 840
        rect = ui.pip(canvas, inp.frame, 30, 100, pw)
        k = pw / W
        if config.get("face", "show_dots") and inp.face is not None:
            for i in ex.MOUTH_OUTLINE + ex.BROWS + ex.EYES + ex.JAW:
                cv2.circle(canvas, (int(30 + inp.face[i][0] * k), int(100 + inp.face[i][1] * k)), 2, pal("accent"), -1, cv2.LINE_AA)
        for h in inp.hands:
            for a, b in tracking.HAND_LINES:
                cv2.line(canvas, (int(30 + h.lm[a][0] * k), int(100 + h.lm[a][1] * k)),
                         (int(30 + h.lm[b][0] * k), int(100 + h.lm[b][1] * k)), pal("accent2"), 2, cv2.LINE_AA)
        text(canvas, "Try: smile, frown, angry, shocked, one eyebrow up, finger on jaw,", 450, 624, 17, pal("muted"), False, "c")
        text(canvas, "fingers together, hand on chin, or one finger up (erm, actually)", 450, 652, 17, pal("muted"), False, "c")
        # meme card
        rrect(canvas, 900, 100, 1255, 640, pal("card"), 26, 0.95, pal("accent"), 3)
        if not self.engine.calibrated:
            text(canvas, "Relax your face...", 1077, 330, 26, pal("text"), True, "c")
            text(canvas, "calibrating", 1077, 365, 20, pal("muted"), False, "c")
            ui.progress_bar(canvas, 940, 410, 275, 18, self.cal)
        else:
            s = 0.78 + 0.22 * ease((inp.t - self.t_change) / 0.25)
            img = self.memes[self.label]
            sc = min(310 / img.shape[1], 310 / img.shape[0]) * s
            ui.blit(canvas, img, 1077, 330, sc)
            text(canvas, NAMES[self.label], 1077, 560, 34, pal("accent"), True, "c")
            text(canvas, "expression detected", 1077, 598, 16, pal("muted"), False, "c")
        draw_buttons(canvas, self.btns, inp)
