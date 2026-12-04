"""
CV ARCADE - settings.

Every number you might want to change lives in DEFAULTS below, and the same
values can be changed live in the app (Landing page -> gear icon).  Changes
made in the app are saved to settings.json and override DEFAULTS.
"""
import copy
import json
from pathlib import Path

BASE_DIR = Path(__file__).parent
SETTINGS_FILE = BASE_DIR / "settings.json"

DEFAULTS = {
    # ---------------------------------------------------------------- general
    "general": {
        "camera_source": 0,        # 0 = laptop webcam, or "http://localhost:8080/video" (phone)
        "theme": "dark",           # "dark" (Midnight Blue) or "light" (Muted Yellow)
        "hand_control": True,      # hand tracking on the landing page (pinch to click)
        "fullscreen": False,
        "leaderboard": True,       # ask to save scores after each mini-game
        "leaderboard_size": 10,    # rows shown on a leaderboard
        "name_max_len": 12,        # longest player name
        "pinch_close": 0.32,       # thumb-index distance (vs hand size) that counts as a pinch (higher = easier)
        "pinch_open": 0.50,        # distance at which the pinch is released
        "cursor_smooth": 0.35,     # 0..1, base cursor smoothing (it speeds up automatically when you move fast)
        "track_width": 768,        # picture width given to hand tracking (bigger = finds small/far hands, slower)
    },
    # ---------------------------------------------------------------- QR files
    "qr": {
        "folder": "QR Quiz Questionnaires",   # holds question files + generated QR cards
    },
    # ------------------------------------------------------------ 1. QR Quiz
    "qr_quiz": {
        "questions": 5,            # questions per round
        "answer_seconds": 20,      # time to type an answer
        "points": 100,             # points for a correct answer
        "time_bonus": True,        # extra points for fast answers
        "scan_cooldown": 1.0,      # seconds before the same card can be re-read
    },
    # ------------------------------------------------------ 2. Scan the Answer
    "scan_answer": {
        "questions": 5,
        "question_seconds": 10,    # how long each question stays on screen (min 10)
        "points": 100,
        "speed_bonus": True,
        "reveal_seconds": 2.5,     # how long the right answer is shown
    },
    # ------------------------------------------------------- 3. Fruit Slice
    "fruit": {
        "duration": 60,            # seconds per session
        "spawn_start": 1.1,        # seconds between throws at the start...
        "spawn_min": 0.40,         # ...shrinking to this at the end
        "speed_start": 1.0,        # throw-speed multiplier at the start...
        "speed_max": 1.5,          # ...growing to this
        "bomb_start": 0.08,        # chance that a thrown item is a bomb at the start...
        "bomb_max": 0.28,          # ...growing to this
        "points": 10,              # points per fruit
        "combo_bonus": 5,          # extra points per fruit beyond 2 in a single swipe
        "min_swipe_speed": 14,     # pixels per frame needed for a swipe to cut
    },
    # ------------------------------------------------------ 4. Whack-a-Mole
    "mole": {
        "duration": 45,
        "rows": 3,
        "cols": 3,
        "up_start": 1.5,           # seconds a mole stays up at the start...
        "up_min": 0.65,            # ...shrinking to this
        "spawn_start": 1.0,        # seconds between new moles at the start...
        "spawn_min": 0.40,         # ...shrinking to this
        "max_moles": 3,            # most moles up at once (reached near the end)
        "points": 10,
        "miss_penalty": 0,         # points lost for whacking an empty hole
        "images_folder": "assets/moles",   # drop your own PNG/JPG moles here
    },
    # --------------------------------------------------- 5. React Reaction
    "react": {
        "rounds": 10,
        "round_seconds": 2.0,      # time to make each pose
        "hold_seconds": 0.30,      # how long the pose must be held
        "points": 100,
        "speed_bonus": 50,         # extra points for being quick
        "targets": ["SMILE", "SHOCKED", "ANGRY", "SUS", "OPEN_PALM", "FIST", "THUMBS_UP", "PEACE"],
    },
    # -------------------------------------------------------- Interactives
    "solar": {
        "orbit_speed": 1.0,        # how fast planets orbit
        "type_speed": 70,          # typewriter speed of the description (characters / second)
    },
    "face": {
        "memes_folder": "assets/memes",    # happy.png, sad.png, angry.png ... (see README)
        "smooth_frames": 6,        # higher = steadier but slower to react
        "show_dots": True,         # draw face dots on screen
    },
    "sande": {
        "trail_count": 20,         # number of afterimage copies
        "trail_step": 2,           # camera frames between copies (bigger = longer, more spaced trail)
        "trail_alpha": 0.80,       # strength of the afterimages
        "palette": "edgerunners",  # edgerunners | neon | fire
        "tint": 0.60,              # colour grade of the picture inside the box
        "glitch": 0.60,            # colour split + glitch slices while you move
        "sensitivity": 1.0,        # how much movement it takes to "go fast"
    },
    "periodic": {
        "max_particles": 36,       # most protons / electrons you can add in the experiment
    },
    # --------------------------------------------- expression sensitivity
    # All values are in "eye-distance" units, measured against your calm face.
    "expression": {
        "smile_width": 0.07,       # mouth gets this much wider  -> HAPPY
        "smile_lift": 0.035,       # mouth corners rise by this  -> HAPPY
        "frown_lift": 0.03,        # mouth corners drop by this  -> SAD
        "open_mouth": 0.22,        # mouth opens this much       -> SHOCKED
        "brow_down": 0.035,        # both brows drop             -> ANGRY
        "brow_up_one": 0.06,       # one brow higher than other  -> SUS
        "jaw_touch": 0.35,         # finger-to-jaw distance      -> MOGGING
        "chin_touch": 0.75,        # hand-to-chin distance       -> THINKER
        "uwu_touch": 0.60,         # fingertip-to-fingertip      -> UWU
        "point_up_far": 1.00,      # raised finger this far from the nose -> ERM, ACTUALLY
    },
}

# What appears on the in-app Settings page: (section, key, label, kind, min, max, step)
SCHEMA = [
    ("general", "theme", "Theme", "choice", ["dark", "light"], None, None),
    ("general", "hand_control", "Hand control on menu", "bool", None, None, None),
    ("general", "leaderboard", "Leaderboards", "bool", None, None, None),
    ("general", "leaderboard_size", "Leaderboard rows", "int", 3, 20, 1),
    ("general", "pinch_close", "Pinch sensitivity (higher = easier)", "float", 0.15, 0.60, 0.02),
    ("qr_quiz", "questions", "QR Quiz: questions", "int", 1, 10, 1),
    ("qr_quiz", "answer_seconds", "QR Quiz: seconds to answer", "int", 5, 90, 5),
    ("qr_quiz", "points", "QR Quiz: points per answer", "int", 10, 500, 10),
    ("qr_quiz", "time_bonus", "QR Quiz: time bonus", "bool", None, None, None),
    ("scan_answer", "questions", "Scan Answer: questions", "int", 1, 10, 1),
    ("scan_answer", "question_seconds", "Scan Answer: seconds / question", "int", 10, 30, 1),
    ("scan_answer", "points", "Scan Answer: points", "int", 10, 500, 10),
    ("scan_answer", "speed_bonus", "Scan Answer: speed bonus", "bool", None, None, None),
    ("fruit", "duration", "Fruit: seconds", "int", 15, 180, 5),
    ("fruit", "spawn_start", "Fruit: start throw gap (s)", "float", 0.4, 2.0, 0.1),
    ("fruit", "spawn_min", "Fruit: fastest throw gap (s)", "float", 0.2, 1.0, 0.05),
    ("fruit", "speed_max", "Fruit: max speed", "float", 1.0, 2.2, 0.1),
    ("fruit", "bomb_max", "Fruit: max bomb chance", "float", 0.0, 0.6, 0.02),
    ("fruit", "points", "Fruit: points per fruit", "int", 1, 50, 1),
    ("mole", "duration", "Mole: seconds", "int", 15, 180, 5),
    ("mole", "rows", "Mole: rows", "int", 2, 4, 1),
    ("mole", "cols", "Mole: columns", "int", 2, 5, 1),
    ("mole", "up_start", "Mole: start up-time (s)", "float", 0.6, 3.0, 0.1),
    ("mole", "up_min", "Mole: fastest up-time (s)", "float", 0.3, 2.0, 0.05),
    ("mole", "max_moles", "Mole: most at once", "int", 1, 5, 1),
    ("mole", "miss_penalty", "Mole: miss penalty", "int", 0, 20, 1),
    ("react", "rounds", "React: rounds", "int", 3, 30, 1),
    ("react", "round_seconds", "React: seconds / pose", "float", 1.0, 6.0, 0.5),
    ("react", "hold_seconds", "React: hold time (s)", "float", 0.1, 1.0, 0.1),
    ("solar", "orbit_speed", "Solar: orbit speed", "float", 0.0, 4.0, 0.25),
    ("sande", "trail_count", "Sandevistan: trail copies", "int", 4, 40, 2),
    ("sande", "trail_step", "Sandevistan: frames between copies", "int", 1, 6, 1),
    ("sande", "trail_alpha", "Sandevistan: trail strength", "float", 0.2, 1.0, 0.05),
    ("sande", "palette", "Sandevistan: colours", "choice", ["edgerunners", "neon", "fire"], None, None),
    ("sande", "tint", "Sandevistan: colour grade", "float", 0.0, 1.0, 0.1),
    ("sande", "glitch", "Sandevistan: glitch", "float", 0.0, 1.0, 0.1),
    ("sande", "sensitivity", "Sandevistan: motion needed", "float", 0.3, 3.0, 0.1),
    ("face", "smooth_frames", "Face: smoothing", "int", 1, 15, 1),
    ("face", "show_dots", "Face: show dots", "bool", None, None, None),
    ("periodic", "max_particles", "Lab: max particles", "int", 10, 60, 2),
]

_cfg = copy.deepcopy(DEFAULTS)


def load():
    """Merge settings.json (if any) on top of the defaults."""
    try:
        data = json.loads(SETTINGS_FILE.read_text("utf-8"))
    except (OSError, ValueError):
        return
    for sec, vals in data.items():
        if sec in _cfg and isinstance(vals, dict):
            for k, v in vals.items():
                if k in _cfg[sec]:
                    _cfg[sec][k] = v


def save():
    SETTINGS_FILE.write_text(json.dumps(_cfg, indent=2), "utf-8")


def get(section, key):
    return _cfg[section][key]


def set(section, key, value):
    _cfg[section][key] = value


def reset():
    _cfg.clear()
    _cfg.update(copy.deepcopy(DEFAULTS))


load()
