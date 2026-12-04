"""Shared building blocks: per-frame input, Scene base class and the
GameBase class that gives every mini-game the same end-of-game flow
(score -> 'add to leaderboard?' -> name -> leaderboard)."""
import cv2
import config
import leaderboard
import ui
from ui import W, H, pal, text, rrect, Button, click_buttons, draw_buttons


class Inp:
    """Everything a scene needs to know about this frame."""

    def __init__(self):
        self.dt = 0.033
        self.t = 0.0
        self.frame = None        # mirrored camera frame (canvas size) or None
        self.raw = None          # un-mirrored camera frame (for QR reading)
        self.hands = []
        self.face = None
        self.cursor = None       # (x, y) from mouse or pinching hand
        self.pressed = False     # mouse button / pinch is held
        self.clicked = False     # mouse click / pinch started this frame
        self.released = False
        self.wheel = 0
        self.keys = []
        self.using_hand = False
        self.mouse = (0, 0)
        self.mouse_down = False
        self.mouse_click = False
        self.mouse_up = False
        self.pinches = []        # per-hand pinch slots (pos, pinching, down, up)
        self.pinch_amount = 0.0  # 0 = open hand ... 1 = fully pinched


class Scene:
    needs = {"camera": False, "hands": False, "face": False}
    text_mode = False            # True while the scene wants typed letters

    def __init__(self, app):
        self.app = app

    def get_needs(self):
        return self.needs

    def enter(self):
        pass

    def exit(self):
        pass

    def update(self, inp):
        pass

    def draw(self, canvas, inp):
        pass

    def escape(self):
        self.app.home()


class GameBase(Scene):
    key = "game"
    name = "Game"
    needs = {"camera": True, "hands": True, "face": False}

    def __init__(self, app):
        super().__init__(app)
        self.reset()

    # ---- to override -----------------------------------------------------
    def play_reset(self):
        pass

    def play_update(self, inp):
        pass

    def play_draw(self, canvas, inp):
        pass

    # ---- shared ----------------------------------------------------------
    def reset(self):
        self.phase = "play"
        self.score = 0
        self.end_state = "over"
        self.name_buf = ""
        self.new_rank = None
        self.end_btns = []
        self.play_reset()

    def enter(self):
        self.reset()

    @property
    def text_mode(self):
        return self.phase == "end" and self.end_state == "name"

    def finish(self, headline="GAME OVER"):
        self.phase, self.headline, self.end_state = "end", headline, "over"
        self.build_buttons()

    def escape(self):
        if self.phase == "end" and self.end_state in ("name", "board"):
            self.end_state = "choice"
            self.build_buttons()
        else:
            self.app.home()

    def update(self, inp):
        if self.phase != "end":
            self.play_update(inp)
            return
        if self.end_state == "name":
            for k in inp.keys:
                if k in (13, 10):
                    self.new_rank = leaderboard.add(self.key, self.name_buf.strip(), self.score)
                    self.end_state = "board"
                    self.build_buttons()
                elif k in (8, 127):
                    self.name_buf = self.name_buf[:-1]
                elif 32 <= k < 127 and len(self.name_buf) < config.get("general", "name_max_len"):
                    self.name_buf += chr(k)
        click_buttons(self.end_btns, inp)

    def build_buttons(self):
        cx, y = W // 2, 505
        again = Button(cx - 330, y, 200, 56, "Play again", self.reset, "accent")
        menu = Button(cx + 130, y, 200, 56, "Menu", self.app.home)
        board = Button(cx - 100, y, 200, 56, "Leaderboard", self.show_board)
        if self.end_state == "over" and config.get("general", "leaderboard") and self.score > 0:
            self.end_btns = [Button(cx - 220, y, 200, 56, "Yes, add me!", self.ask_name, "good"),
                             Button(cx + 20, y, 200, 56, "No thanks", self.skip_board)]
        elif self.end_state == "board":
            self.end_btns = [Button(cx - 220, 600, 200, 56, "Play again", self.reset, "accent"),
                             Button(cx + 20, 600, 200, 56, "Menu", self.app.home)]
        else:
            self.end_state = "choice" if self.end_state == "over" else self.end_state
            lb = config.get("general", "leaderboard")
            self.end_btns = [again, board, menu] if lb else [Button(cx - 220, y, 200, 56, "Play again", self.reset, "accent"),
                                                              Button(cx + 20, y, 200, 56, "Menu", self.app.home)]

    def ask_name(self):
        self.end_state, self.name_buf, self.end_btns = "name", "", []

    def skip_board(self):
        self.end_state = "choice"
        self.build_buttons()

    def show_board(self):
        self.end_state = "board"
        self.build_buttons()

    def draw(self, canvas, inp):
        if self.phase != "end":
            self.play_draw(canvas, inp)
            return
        ui.camera_bg(canvas, inp.frame, 0.75)
        if self.end_state == "board":
            draw_board(canvas, self.key, self.name, self.new_rank, self.score)
        else:
            rrect(canvas, 330, 90, 950, 590, pal("card"), 26, 0.94, pal("accent"), 3)
            text(canvas, self.headline, W // 2, 150, 46, pal("accent"), True, "c")
            text(canvas, self.name, W // 2, 195, 22, pal("muted"), False, "c")
            text(canvas, "YOUR SCORE", W // 2, 255, 22, pal("muted"), True, "c")
            text(canvas, str(self.score), W // 2, 330, 96, pal("text"), True, "c")
            best = leaderboard.best(self.key)
            if best:
                text(canvas, f"Top score: {best}", W // 2, 395, 22, pal("accent2"), True, "c")
            if self.end_state == "over":
                text(canvas, "Add your score to the leaderboard?", W // 2, 450, 28, pal("text"), True, "c")
            elif self.end_state == "name":
                text(canvas, "Type your name, then press Enter", W // 2, 440, 26, pal("text"), True, "c")
                rrect(canvas, 440, 470, 840, 540, pal("bg"), 14, 1.0, pal("accent"), 3)
                cur = "_" if int(inp.t * 2) % 2 == 0 else " "
                text(canvas, self.name_buf + cur, W // 2, 505, 34, pal("text"), True, "c")
            else:
                text(canvas, "What next?", W // 2, 450, 28, pal("text"), True, "c")
        draw_buttons(canvas, self.end_btns, inp)


def draw_board(canvas, game_key, title, highlight_rank=None, highlight_score=None, x=330, y=40, w=620):
    rrect(canvas, x, y, x + w, 680, pal("card"), 26, 0.95, pal("accent"), 3)
    text(canvas, "LEADERBOARD", x + w // 2, y + 50, 40, pal("accent"), True, "c")
    text(canvas, title, x + w // 2, y + 92, 22, pal("muted"), False, "c")
    rows = leaderboard.top(game_key, config.get("general", "leaderboard_size"))
    if not rows:
        text(canvas, "No scores yet - be the first!", x + w // 2, 330, 26, pal("muted"), False, "c")
    rh = min(44, 440 // max(1, len(rows)))
    for i, r in enumerate(rows):
        yy = y + 135 + i * rh
        me = highlight_rank == i + 1 and r["score"] == highlight_score
        if me:
            rrect(canvas, x + 20, yy - rh // 2 + 2, x + w - 20, yy + rh // 2 - 2, pal("accent"), 10, 0.25)
        medal = [(60, 200, 255), (200, 200, 200), (60, 140, 210)][i] if i < 3 else pal("muted")
        text(canvas, f"{i + 1}.", x + 60, yy, 26, medal, True, "r")
        text(canvas, r["name"], x + 85, yy, 26, pal("text"), me)
        text(canvas, str(r["score"]), x + w - 60, yy, 26, pal("accent2"), True, "r")
