"""Mini-game 5: React Reaction - copy the face or hand pose on screen before time runs out."""
import math
import random
import cv2
import config
import expressions as ex
import ui
from core import GameBase
from ui import W, H, pal, text, rrect, clamp

# target key: (prompt, kind, what to detect, icon kind)
TARGETS = {
    "SMILE": ("Smile!", "face", ex.HAPPY, "HAPPY"),
    "SHOCKED": ("Look shocked!", "face", ex.SHOCKED, "SHOCKED"),
    "ANGRY": ("Look angry!", "face", ex.ANGRY, "ANGRY"),
    "SAD": ("Look sad", "face", ex.SAD, "SAD"),
    "SUS": ("Raise ONE eyebrow", "face", ex.SUS, "SUS"),
    "OPEN_PALM": ("Show an open palm", "hand", "OPEN_PALM", "OPEN_PALM"),
    "FIST": ("Make a fist", "hand", "FIST", "FIST"),
    "THUMBS_UP": ("Thumbs up!", "hand", "THUMBS_UP", "THUMBS_UP"),
    "PEACE": ("Peace sign", "hand", "PEACE", "PEACE"),
    "POINT": ("Point one finger", "hand", "POINT", "POINT"),
}


class ReactReaction(GameBase):
    key, name = "react", "React Reaction"
    needs = {"camera": True, "hands": True, "face": True}

    def play_reset(self):
        self.engine = ex.ExpressionEngine(smooth=3)
        self.state, self.cal, self.ready = "calib", 0.0, 3.0
        self.round, self.last_target, self.target = 0, None, None
        self.t0, self.hold, self.result, self.t_res, self.cur = 0.0, 0.0, None, 0.0, ""
        self.face_ok = True

    def targets(self):
        t = [k for k in config.get("react", "targets") if k in TARGETS]
        if "face" in self.app.svc.errors:
            t = [k for k in t if TARGETS[k][1] == "hand"]
        return t or ["OPEN_PALM", "FIST", "THUMBS_UP"]

    def next_round(self, now):
        pool = [k for k in self.targets() if k != self.last_target] or self.targets()
        self.target = self.last_target = random.choice(pool)
        self.round += 1
        self.t0, self.hold, self.state = now, 0.0, "round"

    def play_update(self, inp):
        now, dt = inp.t, inp.dt
        label = self.engine.classify(inp.face, inp.hands) if self.engine.calibrated else ""
        gesture = ex.hand_gesture(inp.hands)
        self.label_now = label
        self.cur = label if label not in ("", ex.NEUTRAL, ex.NO_FACE) else gesture or label
        face_needed = any(TARGETS[k][1] == "face" for k in self.targets())
        if self.state == "calib":
            if not face_needed or self.engine.calibrated:
                self.state = "ready"
            else:
                self.cal = self.engine.calibrate(inp.face)
                if self.engine.calibrated:
                    self.state = "ready"
            return
        if self.state == "ready":
            self.ready -= dt
            if self.ready <= 0:
                self.next_round(now)
            return
        if self.state == "round":
            _, kind, want, _ = TARGETS[self.target]
            seen = (label == want) if kind == "face" else (gesture == want)
            self.hold = self.hold + dt if seen else 0.0
            window = config.get("react", "round_seconds")
            if self.hold >= config.get("react", "hold_seconds"):
                pts = config.get("react", "points") + int(config.get("react", "speed_bonus") * clamp(1 - (now - self.t0) / window, 0, 1))
                self.score += pts
                self.result, self.state, self.t_res = ("ok", pts), "result", now
            elif now - self.t0 >= window:
                self.result, self.state, self.t_res = ("miss", 0), "result", now
        elif self.state == "result" and now - self.t_res > 0.9:
            if self.round >= config.get("react", "rounds"):
                self.finish("ROUND COMPLETE!")
            else:
                self.next_round(now)

    def play_draw(self, canvas, inp):
        now = inp.t
        ui.camera_bg(canvas, inp.frame, 0.3)
        total = config.get("react", "rounds")
        rrect(canvas, 0, 0, W, 76, pal("bg"), 0, 0.75)
        text(canvas, "REACT REACTION", 30, 38, 30, pal("accent"), True)
        text(canvas, f"Round {min(self.round, total)} / {total}", W // 2, 38, 26, pal("text"), True, "c")
        text(canvas, f"Score {self.score}", W - 30, 38, 26, pal("accent2"), True, "r")
        if config.get("face", "show_dots") and inp.face is not None:
            for i in ex.MOUTH_OUTLINE + ex.BROWS + ex.EYES:
                cv2.circle(canvas, (int(inp.face[i][0]), int(inp.face[i][1])), 2, pal("accent"), -1, cv2.LINE_AA)
        if self.state == "calib":
            rrect(canvas, 330, 200, 950, 520, pal("card"), 28, 0.94, pal("accent"), 3)
            text(canvas, "Get ready!", W // 2, 260, 44, pal("accent"), True, "c")
            text(canvas, "Look at the camera with a calm, relaxed face", W // 2, 325, 26, pal("text"), True, "c")
            if inp.face is None:
                text(canvas, "I can't see your face yet - move closer", W // 2, 385, 22, pal("accent2"), True, "c")
            ui.progress_bar(canvas, 400, 430, 480, 22, self.cal)
            return
        if self.state == "ready":
            rrect(canvas, 380, 220, 900, 500, pal("card"), 28, 0.94, pal("accent"), 3)
            text(canvas, "Copy the pose on screen", W // 2, 275, 34, pal("text"), True, "c")
            text(canvas, str(max(1, math.ceil(self.ready))), W // 2, 400, 110, pal("accent2"), True, "c")
            return
        prompt, kind, want, icon = TARGETS[self.target]
        window = config.get("react", "round_seconds")
        frac = clamp(1 - (now - self.t0) / window, 0, 1) if self.state == "round" else 0
        cx, cy, R = 250, 330, 150
        rrect(canvas, 40, 110, 460, 620, pal("card"), 30, 0.9, pal("line"), 2)
        cv2.ellipse(canvas, (cx, cy), (R, R), -90, 0, 360, pal("bg"), 12, cv2.LINE_AA)
        col = pal("good") if (self.state == "result" and self.result[0] == "ok") else pal("bad") if self.state == "result" else (pal("accent") if frac > 0.3 else pal("bad"))
        cv2.ellipse(canvas, (cx, cy), (R, R), -90, 0, 360 * (1 if self.state == "result" else frac), col, 12, cv2.LINE_AA)
        if kind == "face":
            ui.face_icon(canvas, cx, cy, 105, icon)
        else:
            ui.hand_icon(canvas, cx, cy, 100, icon)
        ui.text_block(canvas, prompt, cx, 520, 32, 360, pal("text"), True, anchor="c")
        if self.state == "round":
            ui.progress_bar(canvas, 80, 590, 340, 12, self.hold / max(0.05, config.get("react", "hold_seconds")), pal("good"))
        else:
            ok, pts = self.result
            text(canvas, f"+{pts}" if ok == "ok" else "Missed!", cx, 590, 34, pal("good") if ok == "ok" else pal("bad"), True, "c")
        shown = self.cur or "..."
        rrect(canvas, W - 330, 650, W - 20, 704, pal("bg"), 16, 0.8)
        text(canvas, f"I see: {shown.replace('_', ' ').title()}", W - 175, 677, 22, pal("text"), True, "c")
