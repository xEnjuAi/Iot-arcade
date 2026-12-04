"""Tiny JSON leaderboard (one list per game)."""
import datetime
import json
import config

FILE = config.BASE_DIR / "leaderboards.json"


def _load():
    try:
        return json.loads(FILE.read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def add(game, name, score):
    """Save a score; returns its 1-based rank."""
    data = _load()
    rows = data.setdefault(game, [])
    entry = {"name": name or "Player", "score": int(score), "date": datetime.date.today().isoformat()}
    rows.append(entry)
    rows.sort(key=lambda r: -r["score"])
    data[game] = rows[:100]
    FILE.write_text(json.dumps(data, indent=2), "utf-8")
    return data[game].index(entry) + 1 if entry in data[game] else None


def top(game, n=10):
    return _load().get(game, [])[:n]


def best(game):
    rows = top(game, 1)
    return rows[0]["score"] if rows else 0


def clear(game=None):
    data = {} if game is None else _load()
    if game is not None:
        data.pop(game, None)
    FILE.write_text(json.dumps(data, indent=2), "utf-8")
