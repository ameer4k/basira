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


def session(frame, keys, finger, max_s, looker_fn=None, ask_fn=None, extra=None, converse=False, level=None,
            listen_always=False):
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
                                     announce_delay=0.25, dwell=1.5, mic=None, palm_ask=True, duck_call=False,
                                     converse=converse, listen_always=listen_always)
        app = tracker.Basira(args)

        def fake_look(fr, mode, wav=None, mime="audio/wav", history="", scene=None):
            calls["look"].append((mode, wav, None if fr is None else fr.shape))
            calls.setdefault("look_ctx", []).append({"history": history, "scene": scene})
            if looker_fn:
                try:
                    return looker_fn(mode, fr)
                except TypeError:
                    return looker_fn(mode)
            return dict(FAKE_ANSWER)

        def fake_ask(wav, cur=None, mime="audio/wav", frame=None, history=""):
            calls["ask"].append(wav)
            calls.setdefault("ask_frames", []).append(None if frame is None else frame.shape)
            return ask_fn() if ask_fn else {"transcript": "وين البطارية", "intent": "find", "target_id": "battery",
                                            "speech": "تمام"}
        app.looker.look = fake_look
        app.brain.ask = fake_ask

        def start_rec():
            calls["rec"] += 1

        app.brain.start_recording = start_rec
        app.brain.stop_recording = lambda start_offset=0.0: b"RIFFfakewav"
        if level:
            app.brain.level = lambda seconds=0.25: level(time.time() - app.rec_t0)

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

# 7) a DIFFERENT prepared sheet (graph) while Basira was started on the circuit: recognised and switched
gimg = cv2.imread(str(ROOT / "sheets" / "sample_graph.sheet.png"))
graph_frame = cv2.warpPerspective(gimg, M, (1280, 720), borderValue=(90, 90, 90))
gmeta = load_meta("sample_graph")


def on_heating_line(app_, t):
    if t < 2.0:
        return []
    from common import diagram_to_sheet
    sx, sy = diagram_to_sheet((330, 480), gmeta)  # middle of the rising heating line
    x, y = cv2.perspectiveTransform(np.float32([[[sx, sy]]]), M)[0][0]
    return [{"x": float(x), "y": float(y), "pointing": True, "open": False, "score": 2.0}]


app, said, beeps, calls, ev = session(graph_frame, {}, on_heating_line, 3.5)
sw = [e for e in ev if e["ev"] == "sheet_switch"]
check("sheets: graph recognised although started on the circuit", sw and app.sheet_name == "sample_graph", str(sw))
ann = [e["el"] for e in ev if e["ev"] == "announce"]
check("sheets: finger on the graph names GRAPH parts, not circuit parts", ann and ann[0] == "heating_line", str(ann))

# 8) conversation opens by itself: greeting -> Basira listens -> student talks -> question sent -> answer ->
#    Basira listens again -> follow-up sent with the conversation history, answered from scene memory (no upload)
def speech_then_silence(dt):
    return 1500.0 if 0.5 < dt < 1.4 else 20.0


app, said, beeps, calls, ev = session(SLIDE, {}, lambda a, t: [], 7.0, converse=True, level=speech_then_silence)
check("conversation: starts with «كيف بقدر أساعدك اليوم؟» and listens without any key",
      tracker.PHRASES["welcome"] in said and calls["rec"] >= 1 and calls["look"], f"rec={calls['rec']}")
check("conversation: Basira listens again after answering", calls["rec"] >= 2, f"rec={calls['rec']}")
check("conversation: follow-up sent after the student stops talking", len(calls["look"]) >= 2, str(calls["look"]))
ctx = calls.get("look_ctx", [])
check("conversation: follow-up includes the earlier turns", len(ctx) >= 2 and "Basira:" in ctx[1]["history"],
      str(ctx[1:2])[:200])
check("speed: same scene -> follow-up answered from memory without re-sending the image",
      len(calls["look"]) >= 2 and calls["look"][1][2] is None and ctx[1]["scene"], str(calls["look"][:2]))
for p in set((ROOT / "logs").glob("*")) - notes_before:
    p.unlink()

# 9) nobody talks after the greeting: the conversation ends quietly, nothing is sent
app, said, beeps, calls, ev = session(SLIDE, {}, lambda a, t: [], 10.0, converse=True, level=lambda dt: 10.0)
check("conversation: silence ends it (no empty question sent)", any(e["ev"] == "conversation_end" for e in ev)
      and not calls["look"], str([e["ev"] for e in ev][-5:]))
check("conversation: ends with a friendly hint how to call Basira again", tracker.PHRASES["bye"] in said, "")
for p in set((ROOT / "logs").glob("*")) - notes_before:
    p.unlink()

# 9b) a prepared diagram comes into view: Basira says once what it is and how to use it
app, said, beeps, calls, ev = session(sheet_frame, {}, lambda a, t: [], 2.0)
check("sheet in view: announced once («لقيت رسمة جاهزة: …»)",
      said.count(tracker.sheet_found_text(app.data)) == 1, str([x for x in said if "رسمة" in x]))

# 12) ALWAYS LISTENING: no key, no gesture; the student just talks, in any words
app, said, beeps, calls, ev = session(SLIDE, {}, lambda a, t: [], 7.0, listen_always=True, level=speech_then_silence)
check("always listening: a spoken request is answered with no key and no gesture",
      len(calls["look"]) >= 1 and calls["look"][0][0] == "question" and calls["look"][0][1], str(calls["look"][:1]))
check("always listening: keeps listening after the answer (second request handled)", len(calls["look"]) >= 2,
      str(len(calls["look"])))
check("always listening: no «can't see the paper» message when looking at a slide",
      not any("الرسمة منيح" in x or "الورقة" in x for x in said), str([x for x in said if "ورق" in x or "رسمة" in x]))
for p in set((ROOT / "logs").glob("*")) - notes_before:
    p.unlink()

app, said, beeps, calls, ev = session(SLIDE, {}, lambda a, t: [], 12.0, listen_always=True, level=lambda dt: 10.0)
check("always listening: silence -> nothing sent, no chatter", not calls["look"] and tracker.PHRASES["bye"] not in said,
      str(said[-3:]))


def ignore_fn(mode, fr):
    return {"transcript": "(two people chatting)", "speech": "", "ignore": True, "kind": "other", "series": []}


app, said, beeps, calls, ev = session(SLIDE, {}, lambda a, t: [], 4.0, listen_always=True, level=speech_then_silence,
                                      looker_fn=ignore_fn)
check("always listening: background talk is ignored (stays quiet)", any(e["ev"] == "ignored" for e in ev)
      and said[-1] != "", str([e["ev"] for e in ev][-4:]))
for p in set((ROOT / "logs").glob("*")) - notes_before:
    p.unlink()


def finger_on_bulb(app_, t):
    if t < 0.5:
        return []
    from common import box_center, diagram_to_sheet
    el = next(e for e in app_.els if e["id"] == "bulb")
    sx, sy = diagram_to_sheet(box_center(el["box_2d"]), meta)
    x, y = cv2.perspectiveTransform(np.float32([[[sx, sy]]]), M)[0][0]
    return [{"x": float(x), "y": float(y), "pointing": True, "open": False, "score": 2.0}]


app, said, beeps, calls, ev = session(sheet_frame, {}, finger_on_bulb, 3.0, listen_always=True,
                                      level=lambda dt: 10.0)
check("always listening: touch exploration still names parts while listening", "المصباح" in said, str(said[-4:]))

# 10) memory not enough -> Basira looks again with the image by itself
def needs(mode, fr):
    if fr is None:
        return dict(FAKE_ANSWER, need_image=True, speech="لحظة، خليني أطّلع من جديد")
    return dict(FAKE_ANSWER, series=[])


app, said, beeps, calls, ev = session(SLIDE, {0.3: "l", 1.0: " ", 1.5: " "}, lambda a, t: [], 3.5, looker_fn=needs)
modes = [(c[0], c[2] is None) for c in calls["look"]]
check("speed: memory not enough -> automatic re-look WITH the image", modes[-2:] == [("question", True),
                                                                                  ("question", False)], str(modes))
for p in set((ROOT / "logs").glob("*")) - notes_before:
    p.unlink()

# 11) glasses call video found on screen automatically (full screen, maximised, no call)
from scene import find_call_video  # noqa: E402


def call_screen(full_screen=True):
    scr = np.full((1080, 1920, 3), 12, np.uint8)  # black call background
    if not full_screen:
        scr[:70] = 67   # browser bar
        scr[1030:] = 170  # taskbar
    vid = cv2.resize(sheet_frame, (608, 1080 - (0 if full_screen else 200)))
    x0, y0 = 656, 0 if full_screen else 90
    scr[y0:y0 + vid.shape[0], x0:x0 + 608] = vid
    scr[820:1000, 1650:1880] = 120  # self view
    cv2.circle(scr, (960, 1010 if full_screen else 980), 30, (60, 60, 200), -1)  # hang-up button
    return scr, (x0, y0, 608, vid.shape[0])


for fs in (True, False):
    scr, truth = call_screen(fs)
    box = find_call_video(scr)
    ok = box and all(abs(a - b) <= 12 for a, b in zip(box, truth))
    check(f"call video found on screen ({'full screen' if fs else 'maximised window'})", ok, f"{box} vs {truth}")
desk = cv2.resize(SLIDE, (1920, 1080))
check("no call on screen -> no video area (keeps the last one)", find_call_video(desk) is None, "")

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
