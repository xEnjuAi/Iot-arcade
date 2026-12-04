"""Face expressions + hand/face combos from MediaPipe landmarks.

Everything is measured in "eye-distance" units relative to the player's calm
face (calibration), so it works for different face sizes and distances.
Sensitivity values live in config.py -> "expression".
"""
from collections import deque, Counter
import numpy as np
import config

HAPPY, SAD, ANGRY, MOGGING, UWU = "HAPPY", "SAD", "ANGRY", "MOGGING", "UWU"
SHOCKED, THINKER, NO_FACE, NEUTRAL, SUS = "SHOCKED", "THINKER", "NO_FACE", "NEUTRAL", "SUS"
ACTUALLY = "ACTUALLY"

JAW = [172, 136, 150, 149, 176, 148, 152, 377, 400, 378, 379, 365, 397]
MOUTH_OUTLINE = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 185, 40, 39, 37, 0, 267, 269, 270, 409]
BROWS = [70, 63, 105, 66, 107, 300, 293, 334, 296, 336]
EYES = [33, 133, 159, 145, 263, 362, 386, 374]


def _frame(p):
    e = p[263] - p[33]
    iod = float(np.linalg.norm(e)) + 1e-6
    x = e / iod
    y = np.array([-x[1], x[0]])
    o = (p[33] + p[263]) / 2
    return o, x, y, iod


def features(p):
    o, x, y, iod = _frame(p)

    def q(i):
        d = p[i] - o
        return np.array([d @ x, d @ y]) / iod

    ml, mr, lu, ll = q(61), q(291), q(13), q(14)
    return {
        "mouth_w": float(np.linalg.norm(ml - mr)),
        "open": float(abs(ll[1] - lu[1])),
        "lift": float((lu[1] + ll[1]) / 2 - (ml[1] + mr[1]) / 2),
        "brow_l": float(q(159)[1] - q(105)[1]),
        "brow_r": float(q(386)[1] - q(334)[1]),
    }


class ExpressionEngine:
    CAL_FRAMES = 30

    def __init__(self, smooth=None):
        self.base = None
        self.samples = []
        self.hist = deque(maxlen=smooth or config.get("face", "smooth_frames"))
        self.label = NO_FACE

    def reset_calibration(self):
        self.base, self.samples = None, []

    @property
    def calibrated(self):
        return self.base is not None

    def calibrate(self, face):
        """Feed frames while the player keeps a calm face. Returns progress 0..1."""
        if face is not None:
            self.samples.append(features(face))
        if len(self.samples) >= self.CAL_FRAMES:
            self.base = {k: float(np.median([s[k] for s in self.samples])) for k in self.samples[0]}
        return min(1.0, len(self.samples) / self.CAL_FRAMES)

    # ---------------------------------------------------------------- face
    def face_label(self, face):
        t = {k: config.get("expression", k) for k in config._cfg["expression"]}
        f, b = features(face), self.base
        d_w, d_lift, d_open = f["mouth_w"] - b["mouth_w"], f["lift"] - b["lift"], f["open"] - b["open"]
        d_l, d_r = f["brow_l"] - b["brow_l"], f["brow_r"] - b["brow_r"]
        if d_open > t["open_mouth"] and d_w < 0.12:
            return SHOCKED
        if abs(d_l - d_r) > t["brow_up_one"] and max(d_l, d_r) > t["brow_up_one"] * 0.6:
            return SUS
        if d_lift > t["smile_lift"] or d_w > t["smile_width"]:
            return HAPPY
        if (d_l + d_r) / 2 < -t["brow_down"]:
            return ANGRY
        if d_lift < -t["frown_lift"]:
            return SAD
        return NEUTRAL

    # ------------------------------------------------------- hand + face
    def combo_label(self, face, hands):
        if not hands:
            return None
        _, _, _, iod = _frame(face)
        t = {k: config.get("expression", k) for k in config._cfg["expression"]}
        if len(hands) == 2:
            a, b = hands
            fa, fb = a.fingers(), b.fingers()
            if fa[1] and fb[1] and not fa[2] and not fb[2]:
                dist = float(np.linalg.norm(a.lm[8] - b.lm[8]))
                if dist < t["uwu_touch"] * (a.size + b.size) / 2:
                    return UWU
        for h in hands:
            f = h.fingers()
            if f[1] and not f[2]:
                d = min(float(np.linalg.norm(h.lm[8] - face[j])) for j in JAW)
                if d < t["jaw_touch"] * iod:
                    return MOGGING
        for h in hands:                 # ERM, ACTUALLY: one finger straight up, held away from the face
            f = h.fingers()
            v = h.lm[8] - h.lm[5]
            if f[1] and not f[2] and not f[3] and not f[4] and -v[1] > 1.2 * abs(v[0]) and -v[1] > 0.5 * h.size:
                if float(np.linalg.norm(h.lm[8] - face[1])) > t["point_up_far"] * iod:
                    return ACTUALLY
        chin = face[152]
        for h in hands:
            if min(float(np.linalg.norm(h.lm[j] - chin)) for j in (5, 9, 13)) < t["chin_touch"] * iod:
                return THINKER
        return None

    def classify(self, face, hands):
        """One smoothed label per call."""
        if face is None:
            raw = NO_FACE
        elif not self.calibrated:
            raw = NEUTRAL
        else:
            raw = self.combo_label(face, hands) or self.face_label(face)
        self.hist.append(raw)
        top, n = Counter(self.hist).most_common(1)[0]
        if n >= max(1, int(self.hist.maxlen * 0.5)) or raw == NO_FACE and n >= 2:
            self.label = top
        return self.label


def hand_gesture(hands):
    for h in hands:
        g = h.gesture()
        if g:
            return g
    return ""
