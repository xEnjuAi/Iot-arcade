"""QR question/answer files + printable QR cards, and the live QR reader.

Everything lives in the folder  "QR Quiz Questionnaires/":
    questions.json          typed-answer questions     (QR Quiz)
    scan_the_answer.json    multiple-choice questions  (Scan the Answer)
    qr_cards/Q01.png ...    one QR card per quiz question
    answer_cards/A.png ...  A / B / C / D answer cards
Edit the two .json files to use your own questions, then press "Make QR cards".
"""
import json
import cv2
import numpy as np
from PIL import Image, ImageDraw
import config
import ui
from ui import W, H

# -------------------- EASY (7) --------------------

EASY_QUIZ = [
    ("Who is known as the Father of Computers?",
     ["charles babbage", "babbage"]),

    ("What is the main brain of a computer?",
     ["cpu", "central processing unit"]),

    ("What computer component is responsible for rendering graphics?",
     ["gpu", "graphics processing unit"]),

    ("What does IBM stand for?",
     ["international business machines"]),

    ("What does HCI stand for?",
     ["human computer interaction"]),

    ("What does MHz measure?",
     ["frequency", "processor frequency", "megahertz"]),

    ("What does HTML stand for?",
     ["hypertext markup language"]),
]


# -------------------- MEDIUM (7) --------------------

MEDIUM_QUIZ = [
    ("What was the name of the first general-purpose electronic digital computer?",
     ["eniac", "electronic numerical integrator and computer"]),

    ("What type of memory temporarily stores data while programs are running?",
     ["ram", "random access memory"]),

    ("What does BIOS stand for?",
     ["basic input output system", "basic input/output system"]),

    ("What symbol is used to write a comment in Python?",
     ["#", "hash", "hashtag"]),

    ("What Python function is used to display output?",
     ["print", "print()"]),

    ("What language is used to style and design web pages?",
     ["css", "cascading style sheets"]),

    ("What HTML tag is used to create a hyperlink?",
     ["a", "<a>", "anchor", "anchor tag"]),
]


# -------------------- HARD (6) --------------------

HARD_QUIZ = [
    ("Who developed the theoretical concept of the Turing Machine?",
     ["alan turing", "turing"]),

    ("What computer component connects the CPU, RAM, GPU, and other hardware?",
     ["motherboard", "mainboard"]),

    ("What does API stand for?",
     ["application programming interface"]),

    ("In Python, what data type is returned by type(10.5)?",
     ["float"]),

    ("What is the output of print(2 ** 3) in Python?",
     ["8", "eight"]),

    ("What CSS property controls the space between an element's content and border?",
     ["padding"]),
]


# Combine all typed-answer questions
DEFAULT_QUIZ = EASY_QUIZ + MEDIUM_QUIZ + HARD_QUIZ


# ============================================================
# MULTIPLE-CHOICE QUIZ (SCAN THE ANSWER)
# 20 QUESTIONS TOTAL
# ============================================================

  # -------------------- EASY (7) --------------------
  
EASY_CHOICE = [
      ("Who is known as the Father of Computers?",
       ["Bill Gates", "Charles Babbage", "Steve Jobs", "Alan Turing"], "B"),
  
      ("Which component is considered the brain of the computer?",
       ["RAM", "GPU", "CPU", "SSD"], "C"),
  
      ("Which component is responsible for rendering graphics?",
       ["GPU", "PSU", "RAM", "HDD"], "A"),
  
      ("What does IBM stand for?",
       ["International Business Machines", "Internet Based Management",
        "Integrated Binary Machine", "International Board of Memory"], "A"),
  
      ("What does HCI stand for?",
       ["Human Computer Interaction", "Hardware Computer Integration",
        "High Computing Interface", "Human Communication Internet"], "A"),
  
      ("What does MHz measure?",
       ["Storage capacity", "Frequency", "Screen resolution", "File size"], "B"),
  
      ("What does HTML stand for?",
       ["HyperText Markup Language", "HighText Machine Language",
        "Hyper Transfer Main Language", "Home Tool Markup Language"], "A"),
  ]
  
  
  # -------------------- MEDIUM (7) --------------------
  
MEDIUM_CHOICE = [
      ("What was the name of the first general-purpose electronic digital computer?",
       ["ENIAC", "UNIVAC", "IBM PC", "Apple I"], "A"),
  
      ("Which type of memory temporarily stores data while programs are running?",
       ["ROM", "SSD", "RAM", "HDD"], "C"),
  
      ("What does BIOS stand for?",
       ["Basic Input/Output System", "Binary Internal Operating Software",
        "Basic Internet Operating System", "Built-in Input Online Service"], "A"),
  
      ("In Python, which symbol is used to write comments?",
       ["//", "<!-- -->", "#", "/* */"], "C"),
  
      ("Which Python function is used to display output?",
       ["input()", "print()", "display()", "output()"], "B"),
  
      ("What is the main purpose of CSS?",
       ["Store website data", "Style and design web pages",
        "Create databases", "Manage servers"], "B"),
  
      ("Which HTML tag is used to create a hyperlink?",
       ["<link>", "<a>", "<href>", "<url>"], "B"),
  ]
  
  
  # -------------------- HARD (6) --------------------
  
HARD_CHOICE = [
      ("Who developed the theoretical concept of the Turing Machine?",
       ["Charles Babbage", "Alan Turing",
        "John von Neumann", "Dennis Ritchie"], "B"),
  
      ("Which component connects the CPU, RAM, GPU, and other hardware?",
       ["Power Supply", "Motherboard", "SSD", "Cooling Fan"], "B"),
  
      ("What is the purpose of an API in software development?",
       ["Connect physical computer components",
        "Allow different software systems to communicate",
        "Increase CPU clock speed",
        "Store operating system files"], "B"),
  
      ("In Python, what is the output of print(type(10.5))?",
       ["<class 'int'>", "<class 'float'>",
        "<class 'str'>", "<class 'bool'>"], "B"),
  
      ("What will this Python code output? x = [1, 2, 3]; print(x[1])",
       ["1", "2", "3", "Error"], "B"),
  
      ("In CSS, which property controls the space between content and border?",
       ["margin", "padding", "spacing", "border-spacing"], "B"),
  ]
  
  
DEFAULT_CHOICE = EASY_CHOICE + MEDIUM_CHOICE + HARD_CHOICE

LETTER_COLORS = {"A": (235, 87, 87), "B": (47, 128, 237), "C": (242, 153, 74), "D": (39, 174, 96)}  # RGB


def folder():
    p = config.BASE_DIR / config.get("qr", "folder")
    p.mkdir(parents=True, exist_ok=True)
    return p


def load_quiz():
    f = folder() / "questions.json"
    if not f.exists():
        data = [{"id": f"Q{i + 1:02d}", "question": q, "answers": a} for i, (q, a) in enumerate(DEFAULT_QUIZ)]
        f.write_text(json.dumps(data, indent=2), "utf-8")
    return json.loads(f.read_text("utf-8"))


def load_choice():
    f = folder() / "scan_the_answer.json"
    if not f.exists():
        data = [{"question": q, "choices": c, "correct": r} for q, c, r in DEFAULT_CHOICE]
        f.write_text(json.dumps(data, indent=2), "utf-8")
    return json.loads(f.read_text("utf-8"))


def qr_image(payload, size=420):
    try:
        import qrcode
        qr = qrcode.QRCode(box_size=12, border=2, error_correction=qrcode.constants.ERROR_CORRECT_M)
        qr.add_data(payload)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    except ImportError:  # fall back to OpenCV's own encoder
        m = cv2.QRCodeEncoder.create().encode(payload)
        m = cv2.copyMakeBorder(m, 24, 24, 24, 24, cv2.BORDER_CONSTANT, value=255)
        img = Image.fromarray(m).convert("RGB")
    return img.resize((size, size), Image.NEAREST)


def make_card(payload, title, big, sub, color):
    cw, ch = 600, 820
    card = Image.new("RGB", (cw, ch), "white")
    d = ImageDraw.Draw(card)
    d.rectangle([0, 0, cw, 110], fill=(24, 39, 71))
    d.rectangle([0, 110, cw, 118], fill=color)

    def centred(y, s, f, fill):
        d.text(((cw - d.textlength(s, font=f)) / 2, y), s, font=f, fill=fill)

    centred(30, title, ui.font(36, True), "white")
    card.paste(qr_image(payload), ((cw - 420) // 2, 150))
    centred(590, big, ui.font(64 if len(big) < 4 else 44, True), color)
    centred(690, sub, ui.font(26), (110, 110, 110))
    d.rectangle([0, ch - 50, cw, ch], fill=(24, 39, 71))
    centred(ch - 38, "CV Arcade", ui.font(18), (190, 200, 220))
    d.rectangle([0, 0, cw - 1, ch - 1], outline=(200, 200, 200), width=2)
    return card


def generate_all():
    """(Re)make every QR card. Returns the number of files written."""
    n = 0
    qdir, adir = folder() / "qr_cards", folder() / "answer_cards"
    qdir.mkdir(exist_ok=True)
    adir.mkdir(exist_ok=True)
    for q in load_quiz():
        make_card(f"QUIZ|{q['id']}", "QR QUIZ", q["id"], "Scan me to get a question!", (0, 150, 136)).save(qdir / f"{q['id']}.png")
        n += 1
    for letter, col in LETTER_COLORS.items():
        make_card(f"ANS|{letter}", "SCAN THE ANSWER", letter, "Hold up to lock in your answer", col).save(adir / f"{letter}.png")
        n += 1
    load_choice()
    return n


def cards_exist():
    return (folder() / "qr_cards").exists() and (folder() / "answer_cards" / "A.png").exists()


def norm(s):
    return "".join(ch for ch in str(s).casefold() if ch.isalnum() or ch == " ").strip()


class QRReader:
    """Wraps OpenCV's QR detector. Only exists while a QR game is open."""

    def __init__(self):
        self.det = cv2.QRCodeDetector()
        self.n = 0
        self.data, self.pts = "", None

    def read(self, raw):
        """raw = un-mirrored frame. Returns (text, corners in mirrored canvas coords)."""
        if raw is None:
            return "", None
        self.n += 1
        if self.n % 2:
            return self.data, self.pts
        try:
            data, pts, _ = self.det.detectAndDecode(raw)
        except cv2.error:
            data, pts = "", None
        self.data = data
        if pts is not None and len(pts):
            p = pts.reshape(-1, 2).astype(np.float32).copy()
            h, w = raw.shape[:2]
            p[:, 0] = (w - 1 - p[:, 0]) * W / w
            p[:, 1] = p[:, 1] * H / h
            self.pts = p
        else:
            self.pts = None
        return self.data, self.pts


def draw_outline(canvas, pts, color, label=""):
    if pts is None:
        return
    p = pts.astype(int)
    cv2.polylines(canvas, [p], True, color, 4, cv2.LINE_AA)
    for q in p:
        cv2.circle(canvas, tuple(int(v) for v in q), 7, color, -1, cv2.LINE_AA)
        cv2.circle(canvas, tuple(int(v) for v in q), 7, (255, 255, 255), 2, cv2.LINE_AA)
    if label:
        tl = p[np.argmin(p.sum(axis=1))]
        w = ui.text_w(label, 22, True) + 20
        ui.rrect(canvas, tl[0], max(tl[1] - 44, 4), tl[0] + w, max(tl[1] - 44, 4) + 34, color, 8)
        ui.text(canvas, label, tl[0] + 10, max(tl[1] - 44, 4) + 17, 22, ui.contrast(color), True)


def draw_guide(canvas, rect, t):
    """Corner brackets + moving scan line inside rect=(x,y,w,h)."""
    x, y, w, h = rect
    s = int(min(w, h) * 0.62)
    cx, cy = x + w // 2, y + h // 2
    x1, y1, x2, y2 = cx - s // 2, cy - s // 2, cx + s // 2, cy + s // 2
    arm = s // 5
    for (px, py), (dx, dy) in (((x1, y1), (1, 1)), ((x2, y1), (-1, 1)), ((x1, y2), (1, -1)), ((x2, y2), (-1, -1))):
        cv2.line(canvas, (px, py), (px + dx * arm, py), (255, 255, 255), 3, cv2.LINE_AA)
        cv2.line(canvas, (px, py), (px, py + dy * arm), (255, 255, 255), 3, cv2.LINE_AA)
    sweep = int((t * 120) % (s - 8))
    cv2.line(canvas, (x1 + 8, y1 + 4 + sweep), (x2 - 8, y1 + 4 + sweep), ui.pal("accent"), 2, cv2.LINE_AA)
