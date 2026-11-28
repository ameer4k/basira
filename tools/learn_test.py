"""Offline test of the learning modes (learn.py) inside the REAL tracker loop. No camera, no API key, no audio.

Usage: python tools/learn_test.py        -> must print LEARN TEST PASSED
Simulates a finger on the printed sample sheets and checks: quiz (wrong answer, correct answers, hint,
guided help, score), connections (key N and voice intent), guided tour, and graph sound (rising pitch).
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

import learn  # noqa: E402
import tracker  # noqa: E402
from common import box_center, diagram_to_sheet, load_meta  # noqa: E402

for name, script in (("sample_circuit", "make_sample.py"), ("sample_graph", "make_sample_graph.py")):
    if not (ROOT / "sheets" / f"{name}.sheet.png").exists():
        import subprocess
        subprocess.check_call([sys.executable, str(ROOT / "tools" / script)])


def session(sheet, keys, oracle, max_s, stop_when=None):
    """Run the real Basira loop on a synthetic camera view of `sheet`.
    keys: {seconds: key}; oracle(app, t) -> finger position in diagram coords (0..1000) or None."""
    said, beeps = [], []

    class FakeAudio:
        def __init__(self, *a): pass
        def say(self, t, interrupt=False): said.append(t)
        def stop(self): pass
        def speaking(self): return False
        def beep(self, f=880, d=0.06, v=0.35): beeps.append(round(f))
        def success(self): said.append("<ding>")
        def prefetch(self, texts): said.extend([])

    meta = load_meta(sheet)
    img = cv2.imread(str(ROOT / "sheets" / f"{sheet}.sheet.png"))
    H, W = img.shape[:2]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [W, 0], [W, H], [0, H]]),
                                    np.float32([[200, 80], [1110, 130], [1050, 700], [150, 650]]))
    frame = cv2.warpPerspective(img, M, (1280, 720), borderValue=(90, 90, 90))
    state = {"app": None, "t0": time.time(), "keys": dict(keys)}

    class FakeSource:
        def __init__(self, *a, **k): pass
        def read(self):
            time.sleep(0.01)
            return frame.copy()

    class FakeFinger:
        def tips(self, f):
            pos = oracle(state["app"], time.time() - state["t0"]) if state["app"] else None
            if pos is None:
                return []
            s = diagram_to_sheet(pos, meta)
            x, y = cv2.perspectiveTransform(np.float32([[s]]), M)[0][0]
            return [{"x": float(x), "y": float(y), "pointing": True, "score": 2.0}]

    def wait_key(_):
        t = time.time() - state["t0"]
        for at in sorted(state["keys"]):
            if t >= at:
                return ord(state["keys"].pop(at))
        if t > max_s or (stop_when and state["app"] and stop_when(state["app"], said)):
            return ord("q")
        return 255

    saved = (tracker.Audio, tracker.Source, tracker.FingerTracker, cv2.imshow, cv2.namedWindow, cv2.waitKey,
             cv2.destroyAllWindows)
    tracker.Audio, tracker.Source, tracker.FingerTracker = FakeAudio, FakeSource, FakeFinger
    cv2.imshow = lambda *a: None
    cv2.namedWindow = lambda *a, **k: None
    cv2.waitKey = wait_key
    cv2.destroyAllWindows = lambda: None
    try:
        app = tracker.Basira(types.SimpleNamespace(sheet=sheet, source="0", region=None, flip=False,
                                                   audio_device=None, announce_delay=0.25, dwell=1.5))
        state["app"] = app
        state["t0"] = time.time()
        app.run()
    finally:
        (tracker.Audio, tracker.Source, tracker.FingerTracker, cv2.imshow, cv2.namedWindow, cv2.waitKey,
         cv2.destroyAllWindows) = saved
    log_path = pathlib.Path(app.log_f.name)
    events = [json.loads(ln) for ln in log_path.read_text(encoding="utf-8").splitlines()]
    log_path.unlink()  # test sessions must not pollute the peer-test evidence
    return app, said, beeps, events


def center(app, eid):
    return box_center(app.learn.rel.els[eid]["box_2d"])


results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


# 1) quiz: first answer wrong, then right; one question never answered -> hint + guided help; score at the end
learn.HINT_AFTER, learn.HELP_AFTER = 1.5, 3.0
plan = {}


def quiz_oracle(app, t):
    q = app.learn.quiz
    if app.target:                                   # guided help in progress: follow the beeps to the target
        return center(app, app.target)
    if not q or q["i"] < 0 or q["next_at"] is not None:
        return None
    i = q["i"]
    kind, eid = q["qs"][i]
    plan.setdefault(i, t)
    dt = t - plan[i]
    if i == 1:                                       # student stuck on question 2: finger rests on an empty spot
        return (500.0, 500.0)
    if kind == "find":
        right = eid
    else:
        right = app.learn.rel.connected(eid)[0]
    if i == 0 and dt < 1.6:                          # question 1: rests on a wrong part first
        ok_set = {eid} if kind == "find" else set(app.learn.rel.connected(eid)) | {eid}
        wrong = next(c for c in app.learn.rel.components() if c not in ok_set and c != right
                     and app.learn.rel.component(c) != right)
        plan["wrong"] = (kind, eid, wrong)
        return center(app, wrong)
    return center(app, right)


app, said, beeps, ev = session("sample_circuit", {0.3: "t"}, quiz_oracle, 60,
                               stop_when=lambda a, s: any(x.startswith("خلصنا!") for x in s))
answers = [e for e in ev if e["ev"] == "quiz_answer"]
end = [e for e in ev if e["ev"] == "quiz_end"]
check("quiz: 5 questions answered", len(answers) == 5, f"{len(answers)} answers")
check("quiz: wrong answer named and corrected", any(s.startswith("لأ، هاد") for s in said)
      and answers and answers[0]["correct"] and answers[0]["attempts"] == 1, str(answers[:1]))
check("quiz: hint then guided help on the stuck question", "تلميح:" in said and len(answers) > 1
      and answers[1]["helped"], str(answers[1:2]))
check("quiz: score spoken (4 of 5 alone)", end and end[-1]["ok"] == 4 and "خلصنا! جاوبت صح ٤ من ٥ لحالك. برافو عليك!"
      in said, str(end))
kind0, tgt0, wrong0 = plan["wrong"]
L0 = app.learn
why0 = L0.where_text(tgt0) if kind0 == "find" else L0.not_conn_text(tgt0, wrong0)
check("quiz: wrong answer EXPLAINED from the diagram structure", why0 in said, f"{kind0} {tgt0} {wrong0}: {why0}")
wrong_ev = [e for e in ev if e["ev"] == "quiz_wrong"]
check("quiz: explanation logged (quiz_wrong)", wrong_ev and wrong_ev[0]["touched"] == wrong0, str(wrong_ev[:1]))
summ = getattr(L0, "last_summary", None)
summ_text = summ.read_text(encoding="utf-8") if summ and summ.exists() else ""
check("quiz: teacher summary written", "Score: 4/5" in summ_text and "To revise:" in summ_text, summ_text[:200])
if summ and summ.exists():
    summ.unlink()
# overlay: traced path + AI-call counter are drawn on the live frame
img = cv2.imread(str(ROOT / "sheets" / "sample_circuit.sheet.png"))
Hs, Ws = img.shape[:2]
Mx = cv2.getPerspectiveTransform(np.float32([[0, 0], [Ws, 0], [Ws, Hs], [0, Hs]]),
                                 np.float32([[200, 80], [1110, 130], [1050, 700], [150, 650]]))
fr = cv2.warpPerspective(img, Mx, (1280, 720), borderValue=(90, 90, 90))
app.page.update(fr)
L0.highlight(app.learn.rel.paths("bulb", "switch")[0], time.time(), "WHY: test")
before = fr.copy()
L0.draw(fr, app.page)
magenta = int(np.sum((fr[:, :, 0] == 255) & (fr[:, :, 1] == 0) & (fr[:, :, 2] == 255)))
check("overlay: reasoning path drawn + footer", magenta > 500 and not np.array_equal(fr[-5:], before[-5:]),
      f"magenta px {magenta}")
check("overlay: AI-call counter starts at 0", getattr(app, "ai_calls", None) == 0, "")
check("quiz: names not announced while answering", sum(1 for s in said if s in ("المصباح", "المقاومة", "المفتاح"))
      == 0, "")

# 2) connections: key N with the finger on the bulb, and the voice intent for the battery
app, said, beeps, ev = session("sample_circuit", {1.2: "n"}, lambda a, t: center(a, "bulb"), 2.0)
check("connections (key N): bulb", "المصباح موصول مع المقاومة والبطارية." in said, str(said[-3:]))
said.clear()
app.log = lambda *a, **k: None  # session log is closed after run()
app.handle_result({"transcript": "شو موصول بالبطارية؟", "intent": "connections", "target_id": "battery",
                   "speech": "SHOULD-NOT-BE-SPOKEN"})
check("connections (voice intent): battery", "البطارية موصولة مع المصباح والمفتاح." in said
      and "SHOULD-NOT-BE-SPOKEN" not in said, str(said))

# 3) tour: follows the circuit from the battery; finger follows the guidance
app, said, beeps, ev = session("sample_circuit", {0.3: "r"},
                               lambda a, t: center(a, a.target) if a.target else None, 30,
                               stop_when=lambda a, s: learn.P["tour_end"] in s)
order = [e["el"] for e in ev if e["ev"] == "find_success" and e.get("via") == "tour"]
check("tour: battery -> bulb -> resistor -> switch", order == ["battery", "bulb", "resistor", "switch"], str(order))

# 4) graph sound: finger slides left -> right along the time axis; pitch rises then stays flat
app, said, beeps, ev = session("sample_graph", {0.2: "g"},
                               lambda a, t: (float(np.interp(t, [0.5, 3.5], [150, 900])), 500.0), 4.0)
tones = [b for b in beeps if b >= 300]
check("graph sound: turned on", learn.P["sound_on"] in said, "")
check("graph sound: pitch rises along the heating line", len(tones) > 10 and tones[-1] > tones[0] + 500,
      f"{tones[:3]}...{tones[-3:]}")
check("graph sound: flat while boiling", len(tones) > 5 and abs(tones[-1] - tones[-4]) <= 20, str(tones[-5:]))

# 5) every quiz / connection sentence is in the prefetch list (so it works with Wi-Fi off)
from common import load_elements  # noqa: E402
for sheet in ("sample_circuit", "sample_graph"):
    data = load_elements(sheet)
    L = learn.Learning(types.SimpleNamespace(data=data))
    texts = set(tracker.speech_texts(data) + L.speech_texts())
    need = [L.q_find(c) for c in L.rel.els] + [L.connections_text(c) for c in L.rel.els]
    need += [L.where_text(c) for c in L.rel.components()]
    if L.rel.has_connectors:  # connection questions (and their explanations) exist only in wired diagrams
        need += [L.not_conn_text(a, b) for a in L.rel.components() for b in L.rel.components()]
    check(f"prefetch covers learning sentences ({sheet})", all(n in texts for n in need), "")

print("\n==== LEARN TEST ====")
for name, ok, detail in results:
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"   -> {detail}"))
ok = all(r[1] for r in results)
print("LEARN TEST PASSED" if ok else "LEARN TEST FAILED")
sys.exit(0 if ok else 1)
