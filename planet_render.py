"""Procedural spinning planets (no image files needed).
render(name, phi) -> 400x400 BGRA picture of the planet rotated by phi radians."""
import math
import cv2
import numpy as np

R = 200
TW, TH = 768, 384
_tex, _geo = {}, {}


def _noise(seed, octaves=5, base=(4, 8)):
    """Smooth noise that wraps left-to-right (so the planet has no seam)."""
    rng = np.random.RandomState(seed)
    out, amp, tot = np.zeros((TH, TW), np.float32), 1.0, 0.0
    for o in range(octaves):
        gh, gw = base[0] * 2 ** o, base[1] * 2 ** o
        g = rng.rand(gh, gw).astype(np.float32)
        g3 = np.tile(g, (1, 3))
        big = cv2.resize(g3, (TW * 3, TH), interpolation=cv2.INTER_CUBIC)[:, TW:TW * 2]
        out += big * amp
        tot += amp
        amp *= 0.5
    out /= tot
    return (out - out.min()) / (out.max() - out.min() + 1e-6)


def _mix(c1, c2, t):
    return np.array(c1, np.float32) * (1 - t[..., None]) + np.array(c2, np.float32) * t[..., None]


def _bands(lat, n, freq, warp, colors):
    t = 0.5 + 0.5 * np.sin(lat * math.pi * freq + n * warp)
    img = _mix(colors[0], colors[1], t)
    t2 = np.clip((n - 0.45) * 3, 0, 1) * 0.5
    return _mix(img, colors[2], t2) if len(colors) > 2 else img


def _make_texture(name):
    n1, n2, n3 = _noise(1), _noise(2, 6, (6, 12)), _noise(3, 4)
    lat = np.repeat(np.linspace(-1, 1, TH)[:, None], TW, axis=1)
    if name == "Jupiter":
        img = _bands(lat, n1, 7.5, 2.2, [(238, 218, 186), (196, 134, 86), (140, 86, 58)])
        spot = np.zeros((TH, TW), np.uint8)
        cv2.ellipse(spot, (int(TW * 0.62), int(TH * 0.64)), (62, 34), 0, 0, 360, 255, -1)
        spot = cv2.GaussianBlur(spot, (31, 31), 0).astype(np.float32)[..., None] / 255
        img = img * (1 - spot) + np.array((205, 82, 52), np.float32) * spot
    elif name == "Saturn":
        img = _bands(lat, n1, 9, 1.2, [(236, 214, 160), (206, 176, 118)])
    elif name == "Uranus":
        img = _bands(lat, n1, 3, 0.5, [(170, 232, 236), (140, 214, 226)])
    elif name == "Neptune":
        img = _bands(lat, n1, 5, 1.0, [(62, 100, 226), (40, 70, 190)])
        streak = np.clip((n2 - 0.62) * 6, 0, 1)[..., None]
        img = img * (1 - streak * 0.7) + np.array((220, 235, 255), np.float32) * streak * 0.7
    elif name == "Venus":
        img = _bands(lat, n1, 4, 3.5, [(236, 206, 140), (210, 170, 100), (250, 232, 180)])
    elif name == "Earth":
        land = np.clip((n1 - 0.52) * 7, 0, 1)
        sea = _mix((22, 70, 160), (40, 110, 200), n3)
        green = _mix((52, 130, 62), (130, 140, 70), np.clip(np.abs(lat) * 1.4, 0, 1))
        desert = _mix((190, 160, 96), (150, 120, 70), n3)
        ground = _mix(green, desert, np.clip((n3 - 0.55) * 4, 0, 1) * (1 - np.abs(lat)))
        img = sea * (1 - land[..., None]) + ground * land[..., None]
        ice = np.clip((np.abs(lat) - 0.82) * 14, 0, 1)[..., None]
        img = img * (1 - ice) + np.array((245, 248, 255), np.float32) * ice
        cloud = np.clip((n2 - 0.55) * 5, 0, 1)[..., None] * 0.75
        img = img * (1 - cloud) + np.array((255, 255, 255), np.float32) * cloud
    elif name == "Mars":
        img = _mix((196, 98, 60), (160, 80, 52), n1)
        dark = np.clip((n2 - 0.55) * 4, 0, 1)[..., None] * 0.55
        img = img * (1 - dark) + np.array((96, 54, 42), np.float32) * dark
        ice = np.clip((np.abs(lat) - 0.9) * 20, 0, 1)[..., None]
        img = img * (1 - ice) + np.array((245, 245, 250), np.float32) * ice
    elif name == "Mercury":
        img = _mix((160, 158, 156), (110, 108, 108), n1)
        rng = np.random.RandomState(9)
        for _ in range(110):
            x, y, r = rng.randint(0, TW), rng.randint(20, TH - 20), rng.randint(4, 22)
            cv2.circle(img, (x, y), r, (86, 84, 84), -1, cv2.LINE_AA)
            cv2.circle(img, (x - 1, y - 1), r, (190, 188, 184), 1, cv2.LINE_AA)
    else:  # Sun
        img = _mix((255, 140, 20), (255, 224, 110), n2)
        spots = np.clip((n3 - 0.66) * 7, 0, 1)[..., None] * 0.7
        img = img * (1 - spots) + np.array((190, 70, 10), np.float32) * spots
    return np.clip(img, 0, 255).astype(np.float32)


ATMO = {"Earth": (120, 170, 255), "Venus": (255, 224, 160), "Mars": (255, 160, 110), "Jupiter": (255, 220, 180),
        "Saturn": (255, 230, 170), "Uranus": (170, 240, 255), "Neptune": (110, 150, 255), "Sun": (255, 170, 60)}


def _geometry():
    if not _geo:
        ys, xs = (np.mgrid[-R:R, -R:R].astype(np.float32) + 0.5)
        d2 = (xs / R) ** 2 + (ys / R) ** 2
        z = np.sqrt(np.clip(1 - d2, 0, 1))
        light = np.array((-0.5, -0.42, 0.76), np.float32)
        light /= np.linalg.norm(light)
        lam = np.clip((xs / R) * light[0] + (ys / R) * light[1] + z * light[2], 0, 1)
        _geo.update(lon=np.arctan2(xs / R, z), lat=np.arcsin(np.clip(ys / R, -1, 1)), z=z, lam=lam,
                    alpha=np.clip((1 - np.sqrt(d2)) * R, 0, 1))
    return _geo


def render(name, phi):
    g = _geometry()
    if name not in _tex:
        _tex[name] = _make_texture(name)
    mapx = (((g["lon"] + phi) / (2 * math.pi)) % 1.0 * TW).astype(np.float32)
    mapy = ((g["lat"] + math.pi / 2) / math.pi * (TH - 1)).astype(np.float32)
    rgb = cv2.remap(_tex[name], mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    if name == "Sun":
        shade = (0.78 + 0.3 * g["z"])[..., None]
    else:
        shade = (0.16 + 0.95 * g["lam"])[..., None]
    rim = ((1 - g["z"]) ** 3)[..., None] * np.array(ATMO.get(name, (0, 0, 0)), np.float32) * (0.55 if name != "Sun" else 0.9)
    out = np.clip(rgb * shade + rim, 0, 255)
    bgra = np.dstack([out[..., ::-1], g["alpha"] * 255]).astype(np.uint8)
    return bgra
