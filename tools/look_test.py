"""Offline test of look mode, palm-to-ask, glasses-mic routing and call ducking inside the REAL tracker loop.
Gemini, the microphone and the camera are simulated (no key, no internet). Run: python tools/look_test.py
"""
import json
import pathlib
import sys
import time
import types

import cv2
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import look  # noqa: E402
import tracker  # noqa: E402
from common import load_meta  # noqa: E402

if not (ROOT / "sheets" / "sample_circuit.sheet.png").exists():
    import subprocess
    subprocess.check_call([sys.executable, str(ROOT / "tools" / "make_sample.py")])

SLIDE = np.full((720, 1280, 3), 255, np.uint8)
cv2.putText(SLIDE, "Ohm's Law", (420, 120), cv2.FONT_HERSHEY_SIMPLEX, 2.2, (0, 0, 0), 5)
cv2.putText(SLIDE, "V = I x R", (470, 330), cv2.FONT_HERSHEY_SIMPLEX, 2.0, (0, 0, 0), 4)
for i, v in enumerate([2, 4, 6, 8, 10]):
    cv2.rectangle(SLIDE, (300 + i * 140, 650 - v * 25), (380 + i * 140, 650), (60, 60, 60), -1)

FAKE_ANSWER = {"transcript": "", "kind": "slide", "title": "Ohm's Law",
               "speech": "هاي شريحة عنوانها قانون أوم. فوق مكتوب V = I x R، وتحت رسم أعمدة بيزيد من ٢ لـ ١٠.",
               "text": "Ohm's Law\nV = I x R", "series": [2, 4, 6, 8, 10]}


def session(frame, keys, finger, max_s, looker_fn=None, ask_fn=None, extra=None):
    said, beeps, calls = [], [], {"look": [], "ask": [], "duck": [], "rec": 0}

    class FakeAudio:
        def __init__(self, *a): pass
        def say(self, t, interrupt=False): said.append(t)
        def stop(self): pass
        def speaking(self): return False
        def beep(self, f=880, d=0.06, v=0.35): beeps.append(round(f))
        def success(self): said.append("<ding>")
        def prefetch(self, texts): pass

    class FakeSource:
        def __init__(self, *a, **k): pass
        def read(self):
            time.sleep(0.01)
            return frame.copy()

    state = {"app": None, "t0": time.time(), "keys": dict(keys)}

    class FakeFinger:
        def tips(self, f):
            return finger(state["app"], time.time() - state["t0"]) if state["app"] else []

    def wait_key(_):
        t = time.time() - state["t0"]
        for at in sorted(state["keys"]):
            if t >= at:
                return ord(state["keys"].pop(at))
        return ord("q") if t > max_s else 255

    saved = (tracker.Audio, tracker.Source, tracker.FingerTracker, cv2.imshow, cv2.namedWindow, cv2.waitKey,
             cv2.destroyAllWindows)
    tracker.Audio, tracker.Source, tracker.FingerTracker = FakeAudio, FakeSource, FakeFinger
    cv2.imshow = lambda *a: None
    cv2.namedWindow = lambda *a, **k: None
    cv2.waitKey = wait_key
    cv2.destroyAllWindows = lambda: None
    try:
        args = types.SimpleNamespace(sheet="sample_circuit", source="0", region=None, flip=False, audio_device=None,
                                     announce_delay=0.25, dwell=1.5, mic=None, palm_ask=True, duck_call=False)
        app = tracker.Basira(args)

        def fake_look(fr, mode, wav=None, mime="audio/wav"):
            calls["look"].append((mode, wav, fr.shape))
            return looker_fn(mode) if looker_fn else dict(FAKE_ANSWER)

        def fake_ask(wav, cur=None, mime="audio/wav", frame=None):
            calls["ask"].append(wav)
            calls.setdefault("ask_frames", []).append(None if frame is None else frame.shape)
            return ask_fn() if ask_fn else {"transcript": "وين البطارية", "intent": "find", "target_id": "battery",
                                            "speech": "تمام"}
        app.looker.look = fake_look
        app.brain.ask = fake_ask

        def start_rec():
            calls["rec"] += 1

        app.brain.start_recording = start_rec
        app.brain.stop_recording = lambda: b"RIFFfakewav"

        class Duck:
            ok = True
            def call_muted(self, m):
                calls["duck"].append(m)
                return ["opera.exe"]
        app.ducker = Duck()
        if extra:
            extra(app)
        state["app"] = app
        state["t0"] = time.time()
        app.run()
    finally:
        (tracker.Audio, tracker.Source, tracker.FingerTracker, cv2.imshow, cv2.namedWindow, cv2.waitKey,
         cv2.destroyAllWindows) = saved
    log_path = pathlib.Path(app.log_f.name)
    events = [json.loads(ln) for ln in log_path.read_text(encoding="utf-8").splitlines()]
    log_path.unlink()
    return app, said, beeps, calls, events


results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


notes_before = set((ROOT / "logs").glob("*")) if (ROOT / "logs").exists() else set()

# 1) key L on a slide (no prepared sheet): summary spoken, chart played as tones, lecture notes saved
app, said, beeps, calls, ev = session(SLIDE, {0.3: "l"}, lambda a, t: [], 1.5)
check("look L: Gemini called once with the camera image", len(calls["look"]) == 1 and calls["look"][0][0] == "summary",
      str(calls["look"][:1]))
check("look L: 'لحظة' then the answer spoken", look.SAY_LOOKING in said and FAKE_ANSWER["speech"] in said, str(said[-3:]))
check("look L: chart data played as rising tones", look.SAY_CHART in said and len([b for b in beeps if b >= 300]) >= 5
      and beeps[-1] > beeps[-5], str(beeps[-6:]))
look_ev = [e for e in ev if e["ev"] == "look"]
check("look L: logged (kind, title, latency)", look_ev and look_ev[0]["title"] == "Ohm's Law", str(look_ev))
check("look L: AI-call counter +1", app.ai_calls == 1, str(app.ai_calls))
new = set((ROOT / "logs").glob("*")) - notes_before
md = [p for p in new if p.suffix == ".md"]
jpg = [p for p in new if p.suffix == ".jpg"]
check("look L: lecture notes + image saved", md and jpg and "Ohm's Law" in md[0].read_text(encoding="utf-8"),
      str(new))
for p in new:  # tests must not leave notes behind
    if p.suffix in (".jpg",):
        p.unlink()
if md:
    txt = md[0].read_text(encoding="utf-8")
    if txt.count("## ") == 1:
        md[0].unlink()

# 2) key K = read mode
app, said, beeps, calls, ev = session(SLIDE, {0.3: "k"}, lambda a, t: [], 1.2)
check("look K: read mode", calls["look"] and calls["look"][0][0] == "read", str(calls["look"]))
for p in set((ROOT / "logs").glob("*")) - notes_before:
    p.unlink()

# 3) palm-to-ask on a slide: open hand 1.5 s -> listening (call un-muted) -> hand down -> question sent to LOOK
def palm(app_, t):
    if 0.3 < t < 2.4:
        return [{"x": 600.0, "y": 400.0, "pointing": False, "open": True, "score": 1.0}]
    return []


app, said, beeps, calls, ev = session(SLIDE, {}, palm, 3.6)
check("palm: open hand starts listening once", calls["rec"] == 1 and any(e["ev"] == "palm_ask" for e in ev),
      f"rec={calls['rec']}")
check("palm: hand down sends the question to look mode with the audio",
      calls["look"] and calls["look"][0][0] == "question" and calls["look"][0][1] == b"RIFFfakewav" and not calls["ask"],
      str(calls))
check("echo fix: call un-muted only while listening, then muted again", calls["duck"] == [False, True], str(calls["duck"]))
for p in set((ROOT / "logs").glob("*")) - notes_before:
    p.unlink()

# 4) SPACE with the prepared sheet in view -> diagram tutor (Brain), not look
meta = load_meta("sample_circuit")
img = cv2.imread(str(ROOT / "sheets" / "sample_circuit.sheet.png"))
H_, W_ = img.shape[:2]
M = cv2.getPerspectiveTransform(np.float32([[0, 0], [W_, 0], [W_, H_], [0, H_]]),
                                np.float32([[200, 80], [1110, 130], [1050, 700], [150, 650]]))
sheet_frame = cv2.warpPerspective(img, M, (1280, 720), borderValue=(90, 90, 90))
app, said, beeps, calls, ev = session(sheet_frame, {0.4: " ", 1.0: " "}, lambda a, t: [], 2.0)
check("SPACE on a prepared sheet -> diagram brain", calls["ask"] and not calls["look"], str(calls))
check("SPACE on a prepared sheet -> the brain ALSO gets the camera image (questions about other things)",
      calls.get("ask_frames") and calls["ask_frames"][0] is not None, str(calls.get("ask_frames")))

# 4b) open hand kept up while an answer is still coming: no second question, no overlap
def slow(mode):
    time.sleep(2.0)
    return dict(FAKE_ANSWER, series=[])


def palm_twice(app_, t):
    if 0.3 < t < 2.0 or 2.6 < t < 4.6:
        return [{"x": 600.0, "y": 400.0, "pointing": False, "open": True, "score": 1.0}]
    return []


app, said, beeps, calls, ev = session(SLIDE, {}, palm_twice, 5.0, looker_fn=slow)
check("palm: no new question while the previous one is being answered", calls["rec"] == 1 and len(calls["look"]) == 1,
      f"rec={calls['rec']} looks={len(calls['look'])}")
for p in set((ROOT / "logs").glob("*")) - notes_before:
    p.unlink()

# 5) Gemini failure -> friendly message, no crash
def boom(mode):
    raise RuntimeError("503 UNAVAILABLE")


app, said, beeps, calls, ev = session(SLIDE, {0.3: "l"}, lambda a, t: [], 1.2, looker_fn=boom)
check("look: Gemini error -> spoken fallback, app keeps running", look.SAY_FAIL in said, str(said[-2:]))

# 6) frame encoding keeps slide text readable (long side <= 1600, JPEG)
big = cv2.resize(SLIDE, (2560, 1440))
jpg_bytes = look.encode_frame(big)
dec = cv2.imdecode(np.frombuffer(jpg_bytes, np.uint8), cv2.IMREAD_COLOR)
check("frame encoding: JPEG, long side 1600", dec is not None and max(dec.shape[:2]) == 1600, str(dec.shape))
check("series cleaning: drops non-numbers, max 24", look.clean_series(["1", 2, None, "x", float("nan")] + [3] * 30)
      == [1.0, 2.0] + [3.0] * 22, "")

print("\n==== LOOK TEST ====")
for name, ok, detail in results:
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"   -> {detail}"))
ok = all(r[1] for r in results)
print("LOOK TEST PASSED" if ok else "LOOK TEST FAILED")
sys.exit(0 if ok else 1)
