"""Shared paths, sheet metadata and coordinate helpers for Basira."""
import json
import os
import pathlib
import sys

import cv2

# Windows consoles may not be UTF-8: never crash on printing Arabic.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

ROOT = pathlib.Path(__file__).resolve().parent

# Local secrets/settings: .env in the repo root (git-ignored), e.g. GEMINI_API_KEY=... / GEMINI_MODEL=...
_env = ROOT / ".env"
if _env.exists():
    for _line in _env.read_text(encoding="utf-8-sig").splitlines():
        if "=" in _line and not _line.lstrip().startswith("#"):
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip())
SHEETS = ROOT / "sheets"
CACHE = ROOT / "cache"
MODELS = ROOT / "models"
for _d in (SHEETS, CACHE, MODELS):
    _d.mkdir(exist_ok=True)

ARUCO_DICT = cv2.aruco.DICT_4X4_50
MARKER_IDS = (0, 1, 2, 3)  # top-left, top-right, bottom-right, bottom-left

DEFAULT_MODELS = ["gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.7-flash", "gemini-3.8-flash",
                  "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
_RETRYABLE = ("503", "429", "404", "UNAVAILABLE", "RESOURCE_EXHAUSTED", "NOT_FOUND", "overloaded", "high demand")


def open_camera(spec):
    """Camera index ('0') or stream URL. DirectShow on Windows opens webcams much faster."""
    if str(spec).isdigit():
        if sys.platform == "win32":
            return cv2.VideoCapture(int(spec), cv2.CAP_DSHOW)
        return cv2.VideoCapture(int(spec))
    return cv2.VideoCapture(spec)


def sheet_paths(name):
    return {
        "sheet_png": SHEETS / f"{name}.sheet.png",
        "meta": SHEETS / f"{name}.sheet.json",
        "diagram": SHEETS / f"{name}.diagram.png",
        "elements": SHEETS / f"{name}.elements.json",
        "review": SHEETS / f"{name}.review.png",
    }


def load_meta(name):
    with open(sheet_paths(name)["meta"], encoding="utf-8") as f:
        return json.load(f)


def load_elements(name):
    with open(sheet_paths(name)["elements"], encoding="utf-8") as f:
        return json.load(f)


def marker_sheet_corners(meta):
    """{marker_id: [(x,y) TL, TR, BR, BL]} in sheet pixels (same order ArUco returns)."""
    out = {}
    for mid, (x, y, s) in meta["markers"].items():
        out[int(mid)] = [(x, y), (x + s, y), (x + s, y + s), (x, y + s)]
    return out


def sheet_to_diagram(pt, meta):
    """Sheet pixel -> diagram coords normalised 0..1000 (x, y)."""
    dx, dy, dw, dh = meta["diagram_rect"]
    return ((pt[0] - dx) / dw * 1000.0, (pt[1] - dy) / dh * 1000.0)


def diagram_to_sheet(pt, meta):
    dx, dy, dw, dh = meta["diagram_rect"]
    return (dx + pt[0] / 1000.0 * dw, dy + pt[1] / 1000.0 * dh)


def box_contains(box, x, y, margin=0):
    ymin, xmin, ymax, xmax = box
    return xmin - margin <= x <= xmax + margin and ymin - margin <= y <= ymax + margin


def box_center(box):
    ymin, xmin, ymax, xmax = box
    return ((xmin + xmax) / 2.0, (ymin + ymax) / 2.0)


def set_env_value(key, value):
    """Write/replace KEY=value in .env (keeps other lines)."""
    lines = _env.read_text(encoding="utf-8-sig").splitlines() if _env.exists() else []
    lines = [ln for ln in lines if not ln.startswith(key + "=")] + [f"{key}={value}"]
    _env.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.environ[key] = value


def gemini_client(timeout_s=60, attempts=2):
    """Gemini client with a hard timeout and few retries (free-tier 429s must not hang the demo)."""
    from google import genai
    from google.genai import types

    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
        raise SystemExit("Set GEMINI_API_KEY first (https://aistudio.google.com/apikey)")
    try:
        opts = types.HttpOptions(timeout=int(timeout_s * 1000),
                                 retry_options=types.HttpRetryOptions(attempts=attempts))
    except Exception:  # noqa: BLE001  (older SDKs without retry options)
        opts = types.HttpOptions(timeout=int(timeout_s * 1000))
    return genai.Client(http_options=opts)


def model_chain(kind="fast"):
    """Primary model first, then saved fallbacks, then known defaults (no duplicates)."""
    primary = os.environ.get("GEMINI_ANNOTATE_MODEL") if kind == "annotate" else None
    chain = [primary, os.environ.get("GEMINI_MODEL")]
    chain += [m.strip() for m in os.environ.get("GEMINI_FALLBACKS", "").split(",")] + DEFAULT_MODELS
    out = []
    for m in chain:
        if m and m not in out:
            out.append(m)
    return out


def generate(client, contents, config=None, kind="fast", alt_config=None, passes=2):
    """generate_content with automatic fallback when a model is busy (503), rate-limited (429) or retired (404).
    If a model rejects `config` (400, e.g. no thinking control on lite models) it is retried with `alt_config`.
    Returns (response, model_used)."""
    import time

    last = None
    for attempt in range(passes):
        for m in model_chain(kind):
            for cfg in ([config, alt_config] if alt_config is not None else [config]):
                try:
                    return client.models.generate_content(model=m, contents=contents, config=cfg), m
                except Exception as e:  # noqa: BLE001
                    msg = str(e)
                    if ("400" in msg or "INVALID_ARGUMENT" in msg) and cfg is config and alt_config is not None:
                        continue  # same model, simpler config
                    if any(code in msg for code in _RETRYABLE):
                        print(f"[gemini] {m}: {msg[:40]}... -> next model")
                        last = e
                        break
                    raise
        if attempt + 1 < passes:
            time.sleep(4)  # free-tier per-minute quota: brief pause, then one more pass
    raise last


def parse_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(text)
