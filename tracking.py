"""Camera + MediaPipe hand / face tracking.

Works with both the old MediaPipe ("solutions") and the new one ("tasks").
The new one needs two small model files; they are downloaded once into ./models
(internet needed the first time only).
"""
import math
import time
import urllib.request
from collections import deque
import cv2
import numpy as np
import config
from ui import W, H

MODEL_DIR = config.BASE_DIR / "models"
HAND_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
FACE_URL = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"

HAND_LINES = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11),
              (11, 12), (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17)]


def ensure_model(fname, url):
    MODEL_DIR.mkdir(exist_ok=True)
    path = MODEL_DIR / fname
    if not path.exists():
        print(f"Downloading {fname} (one time only, needs internet)...")
        tmp = path.with_suffix(".part")
        try:
            urllib.request.urlretrieve(url, str(tmp))
            tmp.rename(path)
        except Exception as e:
            if tmp.exists():
                tmp.unlink()
            raise RuntimeError(f"Could not download {fname}. Download it from\n{url}\nand put it in the 'models' folder.") from e
    return str(path)


# ------------------------------------------------------------------ camera
class Camera:
    def __init__(self):
        self.cap = None
        self.failed = False
        self.error = ""

    @property
    def is_open(self):
        return self.cap is not None

    def open(self):
        src = config.get("general", "camera_source")
        if isinstance(src, int):
            cap = cv2.VideoCapture(src, cv2.CAP_DSHOW)
            if not cap.isOpened():
                cap = cv2.VideoCapture(src)
        else:
            cap = cv2.VideoCapture(src)
        if not cap.isOpened():
            self.failed, self.error = True, "Camera not found - mouse mode only (check camera_source in config.py)"
            return False
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, W)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, H)
        self.cap = cap
        return True

    def read(self):
        """Returns an unmirrored 16:9 frame at canvas size, or None."""
        if self.cap is None:
            return None
        ok, f = self.cap.read()
        if not ok:
            return None
        h, w = f.shape[:2]
        target = W / H
        if w / h > target + 0.01:
            nw = int(h * target)
            f = f[:, (w - nw) // 2:(w - nw) // 2 + nw]
        elif w / h < target - 0.01:
            nh = int(w / target)
            f = f[(h - nh) // 2:(h - nh) // 2 + nh]
        if f.shape[1] != W or f.shape[0] != H:
            f = cv2.resize(f, (W, H))
        return f

    def release(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None


# ------------------------------------------------------------------- hands
class Hand:
    def __init__(self, lm, label="", z=None):
        self.lm = lm                   # 21 x 2 pixel coordinates (canvas space)
        self.z = z                     # 21 depth values (same scale), or None
        self.label = label

    @property
    def size(self):
        """Hand size that survives tilting: the larger of palm length and (scaled) palm width."""
        lm = self.lm
        return max(float(np.linalg.norm(lm[0] - lm[9])), 1.25 * float(np.linalg.norm(lm[5] - lm[17]))) + 1e-6

    def pinch_ratio(self):
        d = self.lm[4] - self.lm[8]
        dz = (self.z[4] - self.z[8]) * 0.5 if self.z is not None else 0.0
        return math.sqrt(float(d @ d) + dz * dz) / self.size

    def pinch_point(self):
        return (self.lm[4] + self.lm[8]) / 2

    def fingers(self):
        """[thumb, index, middle, ring, pinky] extended?"""
        lm, w = self.lm, self.lm[0]
        out = [np.linalg.norm(lm[4] - lm[9]) > np.linalg.norm(lm[3] - lm[9]) * 1.2]
        for tip, pip in ((8, 6), (12, 10), (16, 14), (20, 18)):
            out.append(np.linalg.norm(lm[tip] - w) > np.linalg.norm(lm[pip] - w) * 1.15)
        return [bool(v) for v in out]

    def gesture(self):
        t, i, m, r, p = self.fingers()
        n = sum((i, m, r, p))
        if n == 4:
            return "OPEN_PALM"
        if n == 0:
            return "THUMBS_UP" if (t and self.lm[4][1] < self.lm[0][1] - 0.7 * self.size) else "FIST"
        if i and m and not r and not p:
            return "PEACE"
        if i and not m and not r and not p:
            return "POINT"
        return ""


GRACE = 5   # frames a hand may disappear before a held pinch is let go


class PinchSlot:
    """One hand's pinch state: smoothed ratio, hysteresis, click-where-you-aimed."""

    def __init__(self):
        self.clear()

    def clear(self):
        self.pos, self.ratio, self.lost = None, None, 0
        self.pinching = self.down = self.up = False
        self.amount = 0.0
        self.hist = deque(maxlen=6)

    @property
    def active(self):
        return self.pos is not None

    @staticmethod
    def thresholds():
        close = config.get("general", "pinch_close")
        return close, max(config.get("general", "pinch_open"), close + 0.14)

    def feed(self, hand):
        self.lost = 0
        p, r = hand.pinch_point(), hand.pinch_ratio()
        self.ratio = r if self.ratio is None else self.ratio * 0.4 + r * 0.6
        close, open_ = self.thresholds()
        if self.pos is None:
            self.pos = p.copy()
        else:                                           # smooth when slow, follow quickly when fast
            a = min(0.9, config.get("general", "cursor_smooth") + float(np.linalg.norm(p - self.pos)) * 0.006)
            self.pos = self.pos * (1 - a) + p * a
        self.hist.append(self.pos.copy())
        if not self.pinching and self.ratio < close:
            self.pinching = self.down = True
            if len(self.hist) >= 4:                     # the click lands where the fingers were BEFORE they closed
                self.pos = self.hist[-4].copy()
        elif self.pinching and self.ratio > open_:
            self.pinching, self.up = False, True
        self.amount = min(1.0, max(0.0, (open_ - self.ratio) / (open_ - close)))

    def miss(self):
        if not self.active:
            return
        self.lost += 1
        if self.lost > GRACE:
            was = self.pinching
            self.clear()
            self.up = was


class MultiPinch:
    """Tracks up to two hands separately (so each hand can hold its own pinch)."""

    def __init__(self):
        self.slots = [PinchSlot(), PinchSlot()]

    def update(self, hands):
        for s in self.slots:
            s.down = s.up = False
        hands = list(hands)[:2]
        pairs = sorted((float(np.linalg.norm(h.pinch_point() - s.pos)), si, hi)
                       for si, s in enumerate(self.slots) if s.active for hi, h in enumerate(hands))
        assign, used_s, used_h = {}, set(), set()
        for d, si, hi in pairs:
            if si not in used_s and hi not in used_h and d < 350:
                assign[si] = hi
                used_s.add(si)
                used_h.add(hi)
        for hi in range(len(hands)):
            if hi not in used_h:
                free = [si for si, s in enumerate(self.slots) if not s.active and si not in used_s]
                if free:
                    assign[free[0]] = hi
                    used_s.add(free[0])
                    used_h.add(hi)
        for si, s in enumerate(self.slots):
            if si in assign:
                s.feed(hands[assign[si]])
            else:
                s.miss()


class PinchCursor:
    """Turns the main hand into a mouse-like cursor: pinch = click / hold."""

    def __init__(self):
        self.multi = MultiPinch()
        self.pos, self.pinching, self.down, self.up, self.amount = None, False, False, False, 0.0

    @property
    def slots(self):
        return self.multi.slots

    def update(self, hands):
        self.multi.update(hands)
        act = [s for s in self.slots if s.active]
        s = next((x for x in act if x.down), None) or next((x for x in act if x.pinching), None) or (act[0] if act else None)
        self.pos = s.pos.copy() if s else None
        self.amount = s.amount if s else 0.0
        self.pinching = any(x.pinching for x in self.slots)
        self.down = any(x.down for x in self.slots)
        self.up = any(x.up for x in self.slots)


def _import_mp():
    try:
        import mediapipe as mp
        return mp
    except ImportError as e:
        raise RuntimeError("MediaPipe is not installed in this venv (pip install mediapipe)") from e


class HandTracker:
    def __init__(self):
        mp = _import_mp()
        self.mp, self.last_ts = mp, 0
        self.t0 = time.monotonic()
        if hasattr(mp, "solutions"):
            self.mode = "legacy"
            self.h = mp.solutions.hands.Hands(max_num_hands=2, model_complexity=1,
                                              min_detection_confidence=0.5, min_tracking_confidence=0.5)
        else:
            from mediapipe.tasks import python as mpp
            from mediapipe.tasks.python import vision
            self.mode = "tasks"
            opts = vision.HandLandmarkerOptions(
                base_options=mpp.BaseOptions(model_asset_path=ensure_model("hand_landmarker.task", HAND_URL)),
                running_mode=vision.RunningMode.VIDEO, num_hands=2,
                min_hand_detection_confidence=0.5, min_hand_presence_confidence=0.5, min_tracking_confidence=0.5)
            self.h = vision.HandLandmarker.create_from_options(opts)

    def process(self, frame):
        tw = int(config.get("general", "track_width"))
        rgb = cv2.cvtColor(cv2.resize(frame, (tw, int(tw * H / W))), cv2.COLOR_BGR2RGB)
        hands = []
        if self.mode == "legacy":
            res = self.h.process(rgb)
            for lms, hd in zip(res.multi_hand_landmarks or [], res.multi_handedness or []):
                arr = np.array([[p.x * W, p.y * H] for p in lms.landmark], np.float32)
                z = np.array([p.z * W for p in lms.landmark], np.float32)
                hands.append(Hand(arr, hd.classification[0].label, z))
        else:
            ts = max(int((time.monotonic() - self.t0) * 1000), self.last_ts + 1)
            self.last_ts = ts
            res = self.h.detect_for_video(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb), ts)
            for i, lms in enumerate(res.hand_landmarks):
                arr = np.array([[p.x * W, p.y * H] for p in lms], np.float32)
                z = np.array([p.z * W for p in lms], np.float32)
                label = res.handedness[i][0].category_name if res.handedness else ""
                hands.append(Hand(arr, label, z))
        return hands

    def close(self):
        try:
            self.h.close()
        except Exception:
            pass


class FaceTracker:
    def __init__(self):
        mp = _import_mp()
        self.mp, self.last_ts = mp, 0
        self.t0 = time.monotonic()
        if hasattr(mp, "solutions"):
            self.mode = "legacy"
            self.f = mp.solutions.face_mesh.FaceMesh(max_num_faces=1, refine_landmarks=True,
                                                     min_detection_confidence=0.5, min_tracking_confidence=0.5)
        else:
            from mediapipe.tasks import python as mpp
            from mediapipe.tasks.python import vision
            self.mode = "tasks"
            opts = vision.FaceLandmarkerOptions(
                base_options=mpp.BaseOptions(model_asset_path=ensure_model("face_landmarker.task", FACE_URL)),
                running_mode=vision.RunningMode.VIDEO, num_faces=1,
                min_face_detection_confidence=0.5, min_tracking_confidence=0.5)
            self.f = vision.FaceLandmarker.create_from_options(opts)

    def process(self, frame):
        """Returns an N x 2 pixel array (canvas space) or None."""
        rgb = cv2.cvtColor(cv2.resize(frame, (640, 360)), cv2.COLOR_BGR2RGB)
        if self.mode == "legacy":
            res = self.f.process(rgb)
            if not res.multi_face_landmarks:
                return None
            lms = res.multi_face_landmarks[0].landmark
        else:
            ts = max(int((time.monotonic() - self.t0) * 1000), self.last_ts + 1)
            self.last_ts = ts
            res = self.f.detect_for_video(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb), ts)
            if not res.face_landmarks:
                return None
            lms = res.face_landmarks[0]
        return np.array([[p.x * W, p.y * H] for p in lms], np.float32)

    def close(self):
        try:
            self.f.close()
        except Exception:
            pass


class Services:
    """Owns the camera and trackers; starts/stops them to match what the open scene needs."""

    def __init__(self):
        self.cam = Camera()
        self.hand = None
        self.face = None
        self.errors = {}

    def ensure(self, needs):
        if needs.get("camera") and not self.cam.is_open and not self.cam.failed:
            self.cam.open()
        for key, cls, attr in (("hands", HandTracker, "hand"), ("face", FaceTracker, "face")):
            cur = getattr(self, attr)
            if needs.get(key) and cur is None and key not in self.errors:
                try:
                    setattr(self, attr, cls())
                except Exception as e:  # missing package / model / no internet
                    self.errors[key] = str(e)
                    print(f"[{key}] {e}")
            elif not needs.get(key) and cur is not None:
                cur.close()
                setattr(self, attr, None)

    def close(self):
        self.ensure({})
        self.cam.release()
