"""End-to-end smoke test on THIS laptop (no printed sheet, no API key, no hand needed).

Usage: python tools/smoke_test.py [--camera 0]
Checks: hand model download + inference, Arabic TTS generation, camera frame, and a full
simulated session (explore -> describe -> guided find -> success) using the real tracker logic.
"""
import argparse
import pathlib
import sys
import time
import traceback
import types

import cv2
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

results = []


def check(name):
    def deco(fn):
        t0 = time.time()
        try:
            msg = fn() or ""
            results.append((name, True, f"{msg} ({time.time() - t0:.1f}s)"))
        except Exception as e:  # noqa: BLE001
            results.append((name, False, f"{type(e).__name__}: {e}"))
            traceback.print_exc()
        return fn
    return deco


ap = argparse.ArgumentParser()
ap.add_argument("--camera", default="0")
args = ap.parse_args()

import tracker  # noqa: E402
from common import box_center, diagram_to_sheet, load_elements, load_meta, open_camera  # noqa: E402


@check("hand model + inference")
def _():
    ft = tracker.FingerTracker()
    out = ft.tips(np.full((480, 640, 3), 255, np.uint8))
    return f"model OK, blank frame -> {len(out)} hands"


@check("Arabic TTS (edge-tts)")
def _():
    from audio import Audio
    a = Audio()
    p = a.tts_file("اختبار الصوت")
    size = p.stat().st_size
    assert size > 1000, "empty audio"
    return f"{size} bytes"


@check("camera frame")
def _():
    cap = open_camera(args.camera)
    ok, f = cap.read()
    cap.release()
    assert ok, f"camera {args.camera} gave no frame"
    return f"{f.shape[1]}x{f.shape[0]}"


@check("GUI toolkit (tkinter)")
def _():
    import tkinter
    return f"Tk {tkinter.TkVersion}"


@check("sample sheet present")
def _():
    if not (ROOT / "sheets" / "sample_circuit.elements.json").exists():
        import subprocess
        subprocess.check_call([sys.executable, str(ROOT / "tools" / "make_sample.py")])
    return "sheets/sample_circuit.*"


@check("simulated session (explore + guide)")
def _():
    said = []

    class FakeAudio:
        def __init__(self, *a): pass
        def say(self, t, interrupt=False): said.append(t)
        def stop(self): pass
        def speaking(self): return False
        def beep(self, *a, **k): pass
        def success(self): said.append("<ding>")
        def prefetch(self, t): pass

    meta = load_meta("sample_circuit")
    els = {e["id"]: e for e in load_elements("sample_circuit")["elements"]}
    sheet = cv2.imread(str(ROOT / "sheets" / "sample_circuit.sheet.png"))
    H, W = sheet.shape[:2]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [W, 0], [W, H], [0, H]]),
                                    np.float32([[200, 80], [1110, 130], [1050, 700], [150, 650]]))
    frame = cv2.warpPerspective(sheet, M, (1280, 720), borderValue=(90, 90, 90))

    def to_frame(pt):
        s = diagram_to_sheet(pt, meta)
        return cv2.perspectiveTransform(np.float32([[s]]), M)[0][0]

    tgt = box_center(els["battery_neg"]["box_2d"])
    script = [box_center(els["bulb"]["box_2d"])] * 40 + [(500, 500)] * 15
    script += [(500 + (tgt[0] - 500) * i / 40, 500 + (tgt[1] - 500) * i / 40) for i in range(41)] + [tgt] * 30

    class FakeSource:
        def __init__(self, *a, **k): pass
        def read(self):
            time.sleep(0.05)
            return frame.copy()

    class FakeFinger:
        def __init__(self): self.i = 0
        def tips(self, f):
            x, y = to_frame(script[min(self.i, len(script) - 1)])
            self.i += 1
            return [{"x": float(x), "y": float(y), "pointing": True, "score": 2.0}]

    keys = {"n": 0}

    def wait_key(_):
        keys["n"] += 1
        if keys["n"] == 56:
            return ord("3")
        return ord("q") if keys["n"] > 140 else 255

    saved = (tracker.Audio, tracker.Source, tracker.FingerTracker, cv2.imshow, cv2.namedWindow, cv2.waitKey,
             cv2.destroyAllWindows)
    tracker.Audio, tracker.Source, tracker.FingerTracker = FakeAudio, FakeSource, FakeFinger
    cv2.imshow = lambda *a: None
    cv2.namedWindow = lambda *a, **k: None
    cv2.waitKey = wait_key
    cv2.destroyAllWindows = lambda: None
    try:
        app = tracker.Basira(types.SimpleNamespace(sheet="sample_circuit", source="0", region=None, flip=False,
                                                   audio_device=None, announce_delay=0.25, dwell=1.5))
        app.run()
    finally:
        (tracker.Audio, tracker.Source, tracker.FingerTracker, cv2.imshow, cv2.namedWindow, cv2.waitKey,
         cv2.destroyAllWindows) = saved
    assert "المصباح" in said, f"bulb not announced: {said}"
    assert "<ding>" in said, f"guided find did not succeed: {said}"
    return "bulb announced + described, guided to negative terminal"


print("\n==== SMOKE TEST ====")
for name, ok, msg in results:
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {msg}")
print("ALL PASSED" if all(ok for _, ok, _ in results) else "SOME CHECKS FAILED")
sys.exit(0 if all(ok for _, ok, _ in results) else 1)
