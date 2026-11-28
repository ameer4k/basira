"""Scene understanding helpers for Basira (P3).

SheetLibrary  : every prepared sheet uses the same 4 corner markers, so the markers alone can't tell WHICH diagram is in
                front of the camera. Once the page pose is known, the page is warped flat and compared with every
                prepared sheet; the best match becomes the active diagram (circuit, graph, ...).
FrameBuffer   : keeps the last second of frames with a sharpness score; questions use the SHARPEST recent frame
                (head movement blurs glasses video).
Conversation  : short memory of the last turns, so follow-ups ("وشو يعني هاد؟") work like talking to an assistant.
SceneMemory   : what Basira already understood about the thing in front of the student; unchanged scene -> follow-up
                questions are answered from that memory without re-sending the image (faster).
"""
import collections
import time

import cv2
import numpy as np

from common import SHEETS, load_elements, load_meta, sheet_paths

SCALE = 8  # warp the page at 1/8 of the printed sheet resolution for matching


def list_prepared_sheets():
    out = []
    for p in sorted(SHEETS.glob("*.sheet.json")):
        name = p.name[:-len(".sheet.json")]
        if name.startswith("_") or name.endswith("_ai"):
            continue
        paths = sheet_paths(name)
        if paths["elements"].exists() and paths["sheet_png"].exists():
            out.append(name)
    return out


class SheetLibrary:
    def __init__(self, names=None):
        self.sheets = {}
        for name in names or list_prepared_sheets():
            try:
                meta = load_meta(name)
                img = cv2.imread(str(sheet_paths(name)["sheet_png"]), cv2.IMREAD_GRAYSCALE)
                w, h = meta["size"] if "size" in meta else (img.shape[1], img.shape[0])
                small = cv2.resize(img, (w // SCALE, h // SCALE), interpolation=cv2.INTER_AREA)
                self.sheets[name] = {"meta": meta, "data": load_elements(name), "small": self._prep(small, meta)}
            except Exception as e:  # noqa: BLE001
                print(f"[sheets] skip {name}: {e}")

    @staticmethod
    def _mask(meta, shape):
        """Compare only the diagram area (markers and margins are identical on every sheet)."""
        m = np.zeros(shape, np.uint8)
        x, y, w, h = (int(v / SCALE) for v in meta["diagram_rect"])
        m[y:y + h, x:x + w] = 1
        return m.astype(bool)

    def _prep(self, small, meta):
        g = cv2.GaussianBlur(small, (5, 5), 0).astype(np.float32)
        return g, self._mask(meta, small.shape)

    def identify(self, frame, H, meta):
        """Which prepared sheet is in view? -> (name, score, runner_up_score). H maps frame -> sheet pixels."""
        if not self.sheets:
            return None, 0.0, 0.0
        sw, sh = (meta["size"] if "size" in meta else (3508, 2480))
        S = np.diag([1.0 / SCALE, 1.0 / SCALE, 1.0])
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        flat = cv2.warpPerspective(gray, S @ H, (sw // SCALE, sh // SCALE), flags=cv2.INTER_AREA, borderValue=255)
        flat = cv2.GaussianBlur(flat, (5, 5), 0).astype(np.float32)
        scores = []
        for name, s in self.sheets.items():
            ref, mask = s["small"]
            if ref.shape != flat.shape:
                continue
            a, b = flat[mask], ref[mask]
            a, b = a - a.mean(), b - b.mean()
            den = float(np.sqrt((a * a).sum() * (b * b).sum())) or 1.0
            scores.append((float((a * b).sum() / den), name))
        if not scores:
            return None, 0.0, 0.0
        scores.sort(reverse=True)
        second = scores[1][0] if len(scores) > 1 else 0.0
        return scores[0][1], scores[0][0], second


class FrameBuffer:
    def __init__(self, keep=20):
        self.buf = collections.deque(maxlen=keep)

    @staticmethod
    def sharpness(frame):
        g = cv2.cvtColor(cv2.resize(frame, (320, int(320 * frame.shape[0] / frame.shape[1]))), cv2.COLOR_BGR2GRAY)
        return float(cv2.Laplacian(g, cv2.CV_64F).var())

    def push(self, frame, t=None):
        self.buf.append((t or time.time(), frame, self.sharpness(frame)))

    def best(self, window=1.0):
        if not self.buf:
            return None
        now = self.buf[-1][0]
        recent = [b for b in self.buf if now - b[0] <= window] or [self.buf[-1]]
        return max(recent, key=lambda b: b[2])[1].copy()


class Conversation:
    def __init__(self, turns=6):
        self.turns = collections.deque(maxlen=turns * 2)

    def add(self, who, text):
        if text:
            self.turns.append((who, str(text).strip()))

    def text(self):
        if not self.turns:
            return ""
        lines = [("Student: " if w == "student" else "Basira: ") + t for w, t in self.turns]
        return "Recent conversation (oldest first):\n" + "\n".join(lines)

    def clear(self):
        self.turns.clear()


def thumb(frame):
    return cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (32, 24), interpolation=cv2.INTER_AREA).astype(np.float32)


class SceneMemory:
    """Remember what Basira understood about the current scene; reuse it while the view hasn't changed."""

    def __init__(self, max_age=120.0, max_diff=14.0):
        self.max_age, self.max_diff = max_age, max_diff
        self.thumb, self.t, self.notes = None, 0.0, ""

    def remember(self, frame, result):
        parts = [f"kind: {result.get('kind', '')}", f"title: {result.get('title', '')}",
                 f"what Basira said: {result.get('speech', '')}"]
        if result.get("text"):
            parts.append(f"visible text: {result['text']}")
        if result.get("series"):
            parts.append(f"chart data: {result['series']}")
        self.thumb, self.t, self.notes = thumb(frame), time.time(), "\n".join(parts)

    def same_scene(self, frame):
        if self.thumb is None or time.time() - self.t > self.max_age:
            return False
        return float(np.abs(thumb(frame) - self.thumb).mean()) < self.max_diff

    def forget(self):
        self.thumb, self.notes = None, ""
