"""Mini-game 1: QR Quiz (scan a card -> read the question -> type the answer)
   Mini-game 2: Scan the Answer (question on screen -> scan the A/B/C/D card)"""
import os
import random
import subprocess
import sys
import cv2
import numpy as np
import config
import qr_cards as qr
import ui
from core import GameBase
from ui import W, H, pal, text, rrect, Button, click_buttons, draw_buttons


def open_folder(path):
    try:
        if hasattr(os, "startfile"):
            os.startfile(str(path))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except Exception:
        pass


def top_bar(canvas, title, left, right, back_cb, inp, btns):
    rrect(canvas, 0, 0, W, 76, pal("bg"), 0, 0.8)
    text(canvas, title, 150, 38, 30, pal("accent"), True)
    text(canvas, left, W // 2, 38, 26, pal("text"), True, "c")
    text(canvas, right, W - 30, 38, 26, pal("accent2"), True, "r")


def to_rect(pts, rect):
    x, y, w, h = rect
    return None if pts is None else np.stack([x + pts[:, 0] / W * w, y + pts[:, 1] / H * h], 1)


class QRBase(GameBase):
    needs = {"camera": True, "hands": False, "face": False}
    reader = None

    def enter(self):
        self.reader = qr.QRReader()
        super().enter()

    def exit(self):
        self.reader = None

    def common_buttons(self):
        self.menu_btn = Button(16, 14, 118, 48, "Menu", self.app.home, size=20)
        self.make_btn = Button(40, 640, 220, 52, "Make QR cards", self.make_cards, size=20)
        self.open_btn = Button(275, 640, 200, 52, "Open folder", lambda: open_folder(qr.folder()), size=20)
        self.note = ""

    def make_cards(self):
        n = qr.generate_all()
        self.note = f"Saved {n} cards in '{config.get('qr', 'folder')}'"


# ====================================================================== 1
class QRQuiz(QRBase):
    key, name = "qr_quiz", "QR Quiz"

    def play_reset(self):
        self.bank = {q["id"]: q for q in qr.load_quiz()}
        self.total = max(1, min(config.get("qr_quiz", "questions"), len(self.bank)))
        self.done, self.q, self.state = set(), None, "scan"
        self.typed, self.t0, self.fb, self.t_fb, self.msg, self.t_msg = "", 0.0, None, 0.0, "", 0.0
        self.pts, self.data = None, ""
        self.common_buttons()

    @property
    def text_mode(self):
        return (self.phase == "play" and self.state == "ask") or (self.phase == "end" and self.end_state == "name")

    def submit(self, now, timeout=False):
        q = self.q
        secs = config.get("qr_quiz", "answer_seconds")
        left = max(0.0, secs - (now - self.t0))
        ok = (not timeout) and qr.norm(self.typed) in [qr.norm(a) for a in q["answers"]]
        pts = 0
        if ok:
            pts = config.get("qr_quiz", "points")
            if config.get("qr_quiz", "time_bonus"):
                pts += int(pts * 0.5 * left / secs)
        self.score += pts
        self.done.add(q["id"])
        self.fb = (ok, pts, q["answers"][0].title(), timeout)
        self.state, self.t_fb = "feedback", now

    def play_update(self, inp):
        now = inp.t
        click_buttons([self.menu_btn] + ([self.make_btn, self.open_btn] if self.state == "scan" else []), inp)
        self.data, self.pts = self.reader.read(inp.raw) if self.reader else ("", None)
        if self.state == "scan":
            if self.data.startswith("QUIZ|"):
                qid = self.data.split("|", 1)[1]
                if qid in self.done:
                    self.msg, self.t_msg = "You already answered that one - try another card!", now
                elif qid in self.bank:
                    self.q, self.state, self.typed, self.t0 = self.bank[qid], "ask", "", now
                else:
                    self.msg, self.t_msg = "That card is not in the question list.", now
            elif self.data:
                self.msg, self.t_msg = "That QR code is not a quiz card.", now
        elif self.state == "ask":
            for k in inp.keys:
                if k in (13, 10) and self.typed.strip():
                    self.submit(now)
                elif k in (8, 127):
                    self.typed = self.typed[:-1]
                elif 32 <= k < 127 and len(self.typed) < 40:
                    self.typed += chr(k)
            if self.state == "ask" and now - self.t0 >= config.get("qr_quiz", "answer_seconds"):
                self.submit(now, timeout=True)
        elif self.state == "feedback" and now - self.t_fb > 2.4:
            self.state = "scan"
            if len(self.done) >= self.total:
                self.finish("ROUND COMPLETE!")

    def play_draw(self, canvas, inp):
        now = inp.t
        ui.camera_bg(canvas, inp.frame, 0.45 if self.state == "scan" else 0.78)
        top_bar(canvas, "QR QUIZ", f"Question {min(len(self.done) + 1, self.total)} of {self.total}",
                f"Score {self.score}", None, inp, None)
        if self.state == "scan":
            qr.draw_guide(canvas, (240, 100, 800, 460), now)
            if self.pts is not None:
                qr.draw_outline(canvas, self.pts, pal("good") if self.data.startswith("QUIZ|") else pal("accent2"), "Reading...")
            rrect(canvas, 290, 560, 990, 630, pal("card"), 18, 0.9, pal("accent"), 2)
            text(canvas, "Show a QR question card to the camera", W // 2, 595, 30, pal("text"), True, "c")
            if now - self.t_msg < 3 and self.msg:
                text(canvas, self.msg, W // 2, 668, 22, pal("accent2"), True, "c")
            elif self.note:
                text(canvas, self.note, W // 2, 668, 22, pal("good"), True, "c")
            elif not qr.cards_exist():
                text(canvas, "No QR cards yet - click 'Make QR cards', then print or show them on a phone.", W // 2, 668, 21, pal("accent2"), True, "c")
            draw_buttons(canvas, [self.make_btn, self.open_btn], inp)
        elif self.state == "ask":
            secs = config.get("qr_quiz", "answer_seconds")
            left = max(0.0, secs - (now - self.t0))
            rrect(canvas, 130, 110, 1150, 610, pal("card"), 28, 0.96, pal("accent"), 3)
            text(canvas, f"QUESTION  -  {self.q['id']}", 170, 160, 24, pal("muted"), True)
            ui.text_block(canvas, self.q["question"], 170, 200, 44, 940, pal("text"), True)
            rrect(canvas, 170, 440, 1110, 520, pal("bg"), 16, 1.0, pal("accent"), 3)
            cur = "|" if int(now * 2) % 2 == 0 else " "
            text(canvas, self.typed + cur, 195, 480, 38, pal("text"), True)
            text(canvas, "Type your answer, then press Enter", 170, 552, 22, pal("muted"), False)
            ui.progress_bar(canvas, 170, 575, 940, 16, left / secs, pal("accent") if left > 5 else pal("bad"))
            text(canvas, f"{int(left) + 1}s", 1110, 552, 26, pal("accent2"), True, "r")
        else:
            ok, pts, ans, timeout = self.fb
            col = pal("good") if ok else pal("bad")
            rrect(canvas, 280, 180, 1000, 540, pal("card"), 28, 0.96, col, 4)
            cv2.circle(canvas, (W // 2, 290), 56, col, -1, cv2.LINE_AA)
            if ok:
                cv2.line(canvas, (W // 2 - 26, 292), (W // 2 - 8, 312), (255, 255, 255), 8, cv2.LINE_AA)
                cv2.line(canvas, (W // 2 - 8, 312), (W // 2 + 28, 268), (255, 255, 255), 8, cv2.LINE_AA)
            else:
                ui.icon("exit", canvas, W // 2, 290, 36, (255, 255, 255))
            text(canvas, "Correct!" if ok else ("Time's up!" if timeout else "Not quite!"), W // 2, 395, 52, col, True, "c")
            text(canvas, f"+{pts} points" if ok else f"Answer: {ans}", W // 2, 460, 34, pal("text"), True, "c")
        draw_buttons(canvas, [self.menu_btn], inp)


# ====================================================================== 2
class ScanAnswer(QRBase):
    key, name = "scan_answer", "Scan the Answer"

    def play_reset(self):
        bank = qr.load_choice()
        n = max(1, min(config.get("scan_answer", "questions"), len(bank)))
        self.items = random.sample(bank, n)
        self.idx, self.state, self.lock, self.lock_t = 0, "intro", None, 0.0
        self.t0, self.t1, self.last = 0.0, 0.0, None
        self.pts, self.data = None, ""
        self.common_buttons()
        self.start_btn = Button(W // 2 - 130, 520, 260, 64, "Start!", self.start, "accent", 28)

    @property
    def secs(self):
        return max(10, config.get("scan_answer", "question_seconds"))

    def start(self):
        self.state, self.t0, self.lock = "show", self.app.now, None

    def play_update(self, inp):
        now = inp.t
        click_buttons([self.menu_btn] + ([self.start_btn, self.make_btn, self.open_btn] if self.state == "intro" else []), inp)
        self.data, self.pts = self.reader.read(inp.raw) if self.reader else ("", None)
        item = self.items[self.idx]
        if self.state == "show":
            if self.lock is None and self.data.startswith("ANS|"):
                letter = self.data.split("|", 1)[1]
                if letter in "ABCD"[:len(item["choices"])]:
                    self.lock, self.lock_t = letter, now - self.t0
            if now - self.t0 >= self.secs:
                ok = self.lock == item["correct"]
                pts = 0
                if ok:
                    pts = config.get("scan_answer", "points")
                    if config.get("scan_answer", "speed_bonus"):
                        pts += int(pts * 0.5 * (1 - self.lock_t / self.secs))
                self.score += pts
                self.last = (ok, pts)
                self.state, self.t1 = "reveal", now
        elif self.state == "reveal" and now - self.t1 > config.get("scan_answer", "reveal_seconds"):
            if self.idx + 1 >= len(self.items):
                self.finish("ALL DONE!")
            else:
                self.idx += 1
                self.state, self.t0, self.lock = "show", now, None

    def play_draw(self, canvas, inp):
        now = inp.t
        ui.background(canvas)
        item = self.items[self.idx]
        top_bar(canvas, "SCAN THE ANSWER", f"Question {self.idx + 1} of {len(self.items)}", f"Score {self.score}", None, inp, None)
        if self.state == "intro":
            rrect(canvas, 240, 110, 1040, 640, pal("card"), 28, 0.95, pal("accent"), 3)
            text(canvas, "How to play", W // 2, 165, 42, pal("accent"), True, "c")
            lines = ["1.  A question appears and stays on screen.",
                     "2.  Pick the right answer: A, B, C or D.",
                     "3.  Hold the matching QR answer card up to the camera.",
                     "4.  Your first scanned card is your locked-in answer.",
                     "Faster answers earn bonus points!"]
            for i, ln in enumerate(lines):
                text(canvas, ln, 300, 235 + i * 52, 28, pal("text"), i == 4)
            draw_buttons(canvas, [self.start_btn, self.make_btn, self.open_btn], inp)
            if self.note:
                text(canvas, self.note, W // 2, 610, 20, pal("good"), True, "c")
            elif not qr.cards_exist():
                text(canvas, "Click 'Make QR cards' first, then print the A-D cards.", W // 2, 610, 20, pal("accent2"), True, "c")
            draw_buttons(canvas, [self.menu_btn], inp)
            return
        left = max(0.0, self.secs - (now - self.t0)) if self.state == "show" else 0.0
        ui.progress_bar(canvas, 0, 76, W, 10, left / self.secs, pal("accent") if left > 3 else pal("bad"), pal("bg"))
        rrect(canvas, 40, 110, 800, 690, pal("card"), 26, 0.95, pal("line"), 2)
        text(canvas, "QUESTION", 80, 150, 22, pal("muted"), True)
        y = ui.text_block(canvas, item["question"], 80, 175, 38, 690, pal("text"), True)
        for i, ch in enumerate(item["choices"]):
            letter = "ABCD"[i]
            ry = 330 + i * 86
            col = ui.bgr(qr.LETTER_COLORS[letter])
            fill, outline = pal("bg"), pal("line")
            if self.state == "reveal":
                if letter == item["correct"]:
                    fill, outline = tuple(int(c * 0.5) for c in pal("good")), pal("good")
                elif letter == self.lock:
                    fill, outline = tuple(int(c * 0.5) for c in pal("bad")), pal("bad")
            elif letter == self.lock:
                outline = pal("accent")
            rrect(canvas, 80, ry, 760, ry + 72, fill, 16, 1.0, outline, 3)
            cv2.circle(canvas, (122, ry + 36), 26, col, -1, cv2.LINE_AA)
            text(canvas, letter, 122, ry + 36, 30, (255, 255, 255), True, "c")
            text(canvas, ch, 170, ry + 36, 32, pal("text"), True)
        rect = ui.pip(canvas, inp.frame, 830, 110, 410)
        qr.draw_guide(canvas, rect, now)
        if self.pts is not None and self.state == "show":
            qr.draw_outline(canvas, to_rect(self.pts, rect), pal("good") if self.data.startswith("ANS|") else pal("accent2"))
        text(canvas, f"{int(left) + 1 if self.state == 'show' else 0}", 1035, 380, 90, pal("accent2") if left > 3 else pal("bad"), True, "c")
        text(canvas, "seconds left", 1035, 440, 22, pal("muted"), False, "c")
        if self.state == "show":
            msg = f"Locked in: {self.lock}" if self.lock else "Hold an answer card up to the camera"
            col = pal("good") if self.lock else pal("text")
            text(canvas, msg, 1035, 520, 26 if self.lock else 21, col, True, "c")
        else:
            ok, pts = self.last
            text(canvas, "Correct!" if ok else ("Missed it!" if self.lock else "No answer"), 1035, 520, 36, pal("good") if ok else pal("bad"), True, "c")
            text(canvas, f"+{pts}" if ok else f"Answer: {item['correct']}", 1035, 575, 30, pal("text"), True, "c")
        draw_buttons(canvas, [self.menu_btn], inp)
