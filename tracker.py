"""Basira main app: camera -> ArUco page tracking -> fingertip -> spoken guidance.

Run:  python tracker.py --sheet heart                 (webcam 0)
      python tracker.py --sheet heart --source 1      (other webcam / phone as webcam)
      python tracker.py --sheet heart --source http://PHONE_IP:8080/video   (IP Webcam app)
      python tracker.py --sheet heart --source screen --region 100,100,900,1600  (WhatsApp call window)

Keys (in the video window):
  SPACE  start / stop recording a voice question     E  explain the whole diagram
  D      describe the element under the finger      1-9  guide to element N (backup if voice fails)
  S      stop guidance / silence                     M  mute beeps     Q  quit
  V      start / stop recording a demo video        P  save a screenshot (both -> recordings/)
Learning modes (learn.py):
  T      quiz: Basira asks, the student answers by touch    N  what is the part under the finger connected to?
  R      guided tour through the diagram (circuits: along the current)    G  graph sound (pitch follows the curve)
Look mode (look.py, any slide / board / page / chart, needs internet):
  L      what is in front of me? (summary, charts explained + played as sound)   K  read the text aloud
  SPACE with no prepared sheet in view -> the question is answered from the camera image
  --palm-ask: hold an OPEN HAND up to ask (speak while it is open, lower it to send) - hands-free for blind users
  --mic "Stereo Mix": listen through the glasses call    --duck-call: keep the call muted except while listening (no echo)
  --converse: after each answer Basira listens again by itself (talk back and forth; silence ends the conversation)
  --listen-always: Basira listens to the student's voice ALL the time (no key, no gesture): just talk to her.
Any prepared sheet is recognised automatically (they all share the same corner markers; the drawing tells them apart).
Every session is logged to logs/session-*.jsonl -> python tools/report.py for test evidence.
"""
import argparse
import json
import os
import queue
import threading
import time
import urllib.request

import cv2
import numpy as np

from audio import Audio
from brain import Brain
from call_audio import CallDucker
from learn import Learning
from look import SAY_CHART, SAY_FAIL, SAY_LOOKING, Looker, play_series, save_note
from scene import Conversation, FrameBuffer, SceneMemory, SheetLibrary, find_call_video
from common import (ARUCO_DICT, CACHE, MODELS, ROOT, box_center, box_contains, diagram_to_sheet, load_elements,
                    load_meta, marker_sheet_corners, open_camera, sheet_to_diagram)

MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
             "hand_landmarker/float16/latest/hand_landmarker.task")

PHRASES = {
    "right": "يمين", "left": "شمال", "up": "لفوق", "down": "لتحت",
    "no_page": "مش شايفة الرسمة منيح، قرّب راسك شوي",
    "no_finger": "حط إصبعك على الورقة",
    "arrived": "وصلت! هاي",
    "listening": "تفضل، بسمعك",
    "thinking": "لحظة",
    "welcome": "أهلاً، أنا بصيرة، مساعدتك بالدراسة. كيف بقدر أساعدك اليوم؟",
    "bye": "إذا احتجت إشي، ارفع إيدك مفتوحة وأنا بسمعك.",
    "abilities": "بقدر أقرألك ورقة أو سلايد، أشرحلك أي رسمة أو رسم بياني، وإذا الرسمة جاهزة بوصّل إصبعك لأي جزء فيها.",
}


def direction_words(vx, vy):
    h = PHRASES["right"] if vx > 0 else PHRASES["left"]
    v = PHRASES["down"] if vy > 0 else PHRASES["up"]
    ax, ay = abs(vx), abs(vy)
    if min(ax, ay) > 0.5 * max(ax, ay):
        return f"{v} و{h}"
    return h if ax > ay else v


LINE_TOL = 30  # 0..1000 units (~1 cm on A4): how close the finger must be to a line element


def polyline_distance(points, x, y):
    """(distance from (x,y) to the polyline, polyline length), all in 0..1000 units."""
    best, length = float("inf"), 0.0
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        dx, dy = x2 - x1, y2 - y1
        seg = (dx * dx + dy * dy) ** 0.5
        length += seg
        t = 0.0 if seg == 0 else max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (seg * seg)))
        px, py = x1 + t * dx, y1 + t * dy
        best = min(best, ((x - px) ** 2 + (y - py) ** 2) ** 0.5)
    return best, length


def to_label(label):
    """'لـ' + label, handling the definite article (البطارية -> للبطارية)."""
    return "لل" + label[2:] if label.startswith("ال") else "لـ" + label


def sheet_found_text(data):
    return f"لقيت رسمة جاهزة: {data.get('title_ar', '')}. حط إصبعك عليها وأنا بحكيلك شو تحت إصبعك."


def sheet_switch_text(data):
    return f"هاي رسمة تانية: {data.get('title_ar', '')}. حط إصبعك عليها."


def speech_texts(data):
    """Every fixed sentence the explore/guide modes can say for this diagram (prefetched -> works with Wi-Fi off)."""
    texts = list(PHRASES.values()) + [data.get("summary_ar", "")]
    texts += [direction_words(x, y) for x in (1, -1) for y in (1, -1)]
    texts += [direction_words(x, 0) for x in (1, -1)] + [direction_words(0, y) for y in (1, -1)]
    texts += [SAY_LOOKING, SAY_CHART, SAY_FAIL, sheet_found_text(data), sheet_switch_text(data)]
    for e in data["elements"]:
        texts += [e["label_ar"], e.get("description_ar", ""),
                  f'تمام، رح أوصلك {to_label(e["label_ar"])}. حرّك إصبعك مع الصوت',
                  f'{PHRASES["arrived"]} {e["label_ar"]}. {e.get("description_ar", "")}']
    return [t for t in dict.fromkeys(texts) if t]


# ---------------------------------------------------------------- sources
class Source:
    def __init__(self, spec, region=None, flip=False):
        self.flip = flip
        self.spec = spec
        self.sct = None
        self.fail_since = None
        self.auto = False
        if spec == "screen":
            import mss
            self.sct = getattr(mss, "MSS", mss.mss)()
            saved = CACHE / "region.txt"
            if not region and saved.exists():
                region = saved.read_text().strip()
                print("Using saved screen region", region)
            if region == "auto":  # find the call video on screen by itself (full screen, moved, resized)
                self.auto, self.auto_t, self.auto_box, self.auto_cand = True, 0.0, None, (None, 0)
                self.mon = self.sct.monitors[1]
            elif region:
                x, y, w, h = [int(v) for v in region.split(",")]
                self.mon = {"left": x, "top": y, "width": w, "height": h}
            else:
                self.mon = self.sct.monitors[1]
        else:
            self._open()
            if not self.cap.isOpened():
                raise SystemExit(f"Cannot open camera source {spec}")

    def _open(self):
        self.cap = open_camera(self.spec)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    def read(self):
        if self.sct and self.auto:
            full = cv2.cvtColor(np.array(self.sct.grab(self.mon)), cv2.COLOR_BGRA2BGR)
            now = time.time()
            if now - self.auto_t > 1.5 or self.auto_box is None and now - self.auto_t > 0.3:
                self.auto_t = now
                box = find_call_video(full)
                if box and box != self.auto_box:  # accept a new box when two checks in a row agree (no jitter)
                    same = self.auto_cand[0] and all(abs(a - b) < 12 for a, b in zip(box, self.auto_cand[0]))
                    self.auto_cand = (box, self.auto_cand[1] + 1 if same else 1)
                    if self.auto_box is None or self.auto_cand[1] >= 2:
                        self.auto_box = box
                        print("[screen] call video found at", box)
            if self.auto_box is None:
                return full
            x, y, w, h = self.auto_box
            frame = full[y:y + h, x:x + w].copy()
        elif self.sct:
            frame = cv2.cvtColor(np.array(self.sct.grab(self.mon)), cv2.COLOR_BGRA2BGR)
        else:
            ok, frame = self.cap.read()
            if not ok:  # camera dropped (phone-as-webcam, USB): retry every 2 s
                self.fail_since = self.fail_since or time.time()
                if time.time() - self.fail_since > 2:
                    print("[camera] reconnecting...")
                    self.cap.release()
                    self._open()
                    self.fail_since = time.time()
                return None
            self.fail_since = None
        return cv2.flip(frame, 1) if self.flip else frame


# ---------------------------------------------------------------- vision
class PageTracker:
    def __init__(self, meta):
        self.meta = meta
        self.sheet_corners = marker_sheet_corners(meta)
        params = cv2.aruco.DetectorParameters()
        self.det = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(ARUCO_DICT), params)
        self.H = None          # frame -> sheet
        self.last_seen = 0.0
        self.n_markers = 0

    def update(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        corners, ids, _ = self.det.detectMarkers(gray)
        src, dst = [], []
        self.n_markers = 0
        if ids is not None:
            for c, i in zip(corners, ids.flatten()):
                if int(i) in self.sheet_corners:
                    self.n_markers += 1
                    src.extend(c.reshape(4, 2).tolist())
                    dst.extend(self.sheet_corners[int(i)])
        if len(src) >= 4:
            method = cv2.RANSAC if len(src) >= 8 else 0
            H, _ = cv2.findHomography(np.float32(src), np.float32(dst), method, 8.0)
            if H is not None:
                self.H = H
                self.last_seen = time.time()
        if time.time() - self.last_seen > 0.6:   # keep last pose briefly (finger may hide a marker)
            self.H = None
        return corners, ids

    def frame_to_diagram(self, pt):
        p = cv2.perspectiveTransform(np.float32([[pt]]), self.H)[0][0]
        return sheet_to_diagram(p, self.meta)

    def diagram_to_frame(self, pt):
        s = diagram_to_sheet(pt, self.meta)
        p = cv2.perspectiveTransform(np.float32([[s]]), np.linalg.inv(self.H))[0][0]
        return int(p[0]), int(p[1])


class FingerTracker:
    def __init__(self):
        from mediapipe.tasks.python import BaseOptions, vision

        path = MODELS / "hand_landmarker.task"
        if not path.exists():
            print("Downloading hand model...")
            urllib.request.urlretrieve(MODEL_URL, path)
        opts = vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(path)),
            running_mode=vision.RunningMode.VIDEO, num_hands=2,
            min_hand_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.lm = vision.HandLandmarker.create_from_options(opts)
        self.t0 = time.monotonic()
        self.last_ts = -1

    def tips(self, frame):
        """All index fingertips: [{x, y, pointing, score}] in frame pixels.
        pointing = index finger extended while the other fingers are curled (the touching hand)."""
        import mediapipe as mp

        ts = int((time.monotonic() - self.t0) * 1000)
        if ts <= self.last_ts:
            ts = self.last_ts + 1
        self.last_ts = ts
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = self.lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ts)
        h, w = frame.shape[:2]
        out = []
        for hand in res.hand_landmarks or []:
            p = np.array([[l.x * w, l.y * h] for l in hand])
            d = lambda i: float(np.linalg.norm(p[i] - p[0]))  # noqa: E731  distance from wrist
            extended = d(8) > 1.15 * d(6)
            curled = max(d(12), d(16), d(20)) < 0.95 * d(8)
            is_open = all(d(tip) > 1.1 * d(pip) for tip, pip in ((8, 6), (12, 10), (16, 14), (20, 18)))
            out.append({"x": float(p[8][0]), "y": float(p[8][1]), "pointing": bool(extended and curled),
                        "open": bool(is_open), "score": d(8) / max(d(12), 1e-3)})
        return out

    def tip(self, frame):
        t = self.tips(frame)
        return (t[0]["x"], t[0]["y"]) if t else None


# ---------------------------------------------------------------- app
class Basira:
    def __init__(self, args):
        self.meta = load_meta(args.sheet)
        self.data = load_elements(args.sheet)
        self.els = self.data["elements"]
        self.src = Source(args.source, args.region, args.flip)
        self.page = PageTracker(self.meta)
        self.finger = FingerTracker()
        self.audio = Audio(args.audio_device)
        self.brain = Brain(self.data, mic=getattr(args, "mic", None) or os.environ.get("BASIRA_MIC"))
        self.looker = Looker()
        self.last_frame = None
        self.palm_ask = getattr(args, "palm_ask", False)
        self.palm_since = None
        self.palm_rec = False
        self.rec_t0 = 0.0
        self.ducker = CallDucker(getattr(args, "duck_call", False))
        self.library = SheetLibrary()
        self.sheet_name = args.sheet
        self.sheet_check = 0.0
        self.sheet_votes = (None, 0)
        self.frames = FrameBuffer()
        self.convo = Conversation()
        self.scene = SceneMemory()
        self.converse = getattr(args, "converse", False)
        self.follow_up = False
        self.auto_rec = False
        self.heard = False
        self.last_voice = 0.0
        self.noise = 0.0
        self.last_speaking = 0.0
        self.sheet_announced = None   # tell the student once when a prepared diagram comes into view
        self.listen_wait = 6.0        # seconds of silence before an automatic listen gives up
        self.last_tick = 0.0
        self.listen_always = getattr(args, "listen_always", False)
        self.call_mute_state = None
        self.floor = 150.0
        self.first_voice = 0.0
        if self.ducker.ok and not self.listen_always:
            print("[call audio] call muted on the laptop except while listening:", self.ducker.call_muted(True))
        self.results = queue.Queue()
        self.recording = False
        self.mute_beeps = False
        self.announce_delay = args.announce_delay
        self.dwell = args.dwell
        self.writer = None
        self.ai_calls = 0
        self.pending = 0           # AI requests in flight: no new question until they are answered
        self.palm_block = 0.0      # no palm question until this time (after an answer has been spoken)
        self.find_t0 = None
        self.find_via = None
        self.fps = 0.0
        self._t_prev = time.time()
        (ROOT / "logs").mkdir(exist_ok=True)
        (ROOT / "recordings").mkdir(exist_ok=True)
        self.log_f = open(ROOT / "logs" / time.strftime("session-%Y%m%d-%H%M%S.jsonl"), "a", encoding="utf-8")
        self.log("start", sheet=args.sheet, source=args.source)

        self.ema = None
        self.cur = None            # element id under finger (debounced)
        self.cur_since = 0.0
        self.announced = None
        self.described = None
        self.none_since = time.time()
        self.target = None
        self.last_beep = 0.0
        self.last_dir = 0.0
        self.last_nofinger = 0.0
        self.page_lost_said = False

        self.learn = Learning(self)  # quiz / connections / tour / graph sound (learn.py)
        self.audio.prefetch(speech_texts(self.data) + self.learn.speech_texts())
        self.audio.say(PHRASES["welcome"])
        if self.listen_always:
            pass  # greet, then always_tick listens to the student's voice all the time
        elif self.converse:
            self.follow_up = True  # open the conversation: greet, then listen for what the student needs
            self.listen_wait = 8.0  # more time after the greeting (to pick up the paper, turn to the slide...)
        else:
            self.audio.say(PHRASES["abilities"])

    def log(self, ev, **kw):
        self.log_f.write(json.dumps({"t": round(time.time(), 2), "ev": ev, **kw}, ensure_ascii=False) + "\n")
        self.log_f.flush()

    def pick_tip(self, tips):
        """Choose the touching finger: on the page first, then pointing, then most extended."""
        best, best_key = None, None
        for t in tips:
            dx, dy = self.page.frame_to_diagram((t["x"], t["y"]))
            on_page = -60 <= dx <= 1060 and -60 <= dy <= 1060
            if not on_page:
                continue
            key = (t["pointing"], t["score"])
            if best_key is None or key > best_key:
                best, best_key = (t["x"], t["y"]), key
        return best

    def el(self, eid):
        return next((e for e in self.els if e["id"] == eid), None)

    def hit(self, x, y):
        """Element under the finger. Elements may have an optional "line": [[x,y],...] polyline (0..1000);
        those only count when the finger is within LINE_TOL of the line, not anywhere in their bounding box."""
        best, best_area = None, None
        for e in self.els:
            if e.get("line"):
                d, length = polyline_distance(e["line"], x, y)
                if d > LINE_TOL:
                    continue
                area = length * 2 * LINE_TOL
            else:
                if not box_contains(e["box_2d"], x, y, margin=12):
                    continue
                area = (e["box_2d"][2] - e["box_2d"][0]) * (e["box_2d"][3] - e["box_2d"][1])
            if best_area is None or area < best_area:
                best, best_area = e["id"], area
        return best

    def on_target(self, t, pos, eid):
        if eid == self.target:
            return True
        if t.get("line"):
            return polyline_distance(t["line"], *pos)[0] <= LINE_TOL
        return box_contains(t["box_2d"], *pos)

    # ----- behaviours
    def explore(self, eid, now):
        if eid != self.cur:
            self.cur, self.cur_since = eid, now
        if eid is None:
            if now - self.none_since > 0.7:
                self.announced = self.described = None
            return
        self.none_since = now
        dwell = now - self.cur_since
        if eid != self.announced and dwell > self.announce_delay:
            self.audio.say(self.el(eid)["label_ar"], interrupt=True)
            self.announced, self.described = eid, None
            self.log("announce", el=eid)
        elif eid == self.announced and eid != self.described and dwell > self.dwell:
            self.audio.say(self.el(eid).get("description_ar", ""))
            self.described = eid

    def guide(self, pos, eid, now):
        t = self.el(self.target)
        if pos is None:
            if now - self.last_nofinger > 5:
                self.audio.say(PHRASES["no_finger"])
                self.last_nofinger = now
            return
        if self.on_target(t, pos, eid):
            self.audio.stop()
            self.audio.success()
            self.audio.say(f'{PHRASES["arrived"]} {t["label_ar"]}. {t.get("description_ar", "")}')
            self.announced = self.described = self.cur = self.target
            if self.find_t0:
                self.log("find_success", el=self.target, seconds=round(now - self.find_t0, 2), via=self.find_via)
            self.target = None
            self.find_t0 = None
            return
        cx, cy = box_center(t["box_2d"])
        vx, vy = cx - pos[0], cy - pos[1]
        dist = min(1.0, float(np.hypot(vx, vy)) / 1000.0)
        interval = 0.07 + dist * 0.8
        if not self.mute_beeps and now - self.last_beep > interval:
            self.audio.beep(450 + (1 - dist) * 900, 0.05, 0.3)
            self.last_beep = now
        if now - self.last_dir > 2.8 and not self.audio.speaking():
            self.audio.say(direction_words(vx, vy))
            self.last_dir = now

    def start_find(self, eid, announce=True, via="key"):
        self.target = eid
        self.last_dir = 0
        self.find_t0 = time.time()
        self.find_via = via
        self.log("find_start", el=eid, via=via)
        if announce:
            self.audio.say(f'تمام، رح أوصلك {to_label(self.el(eid)["label_ar"])}. حرّك إصبعك مع الصوت', interrupt=True)

    def handle_result(self, r):
        if r.get("_look"):
            return self.handle_look(r)
        if "error" in r:
            print("[brain]", r["error"])
            self.log("error", where="brain", msg=r["error"][:300])
            self.audio.say("ما فهمت عليك، عيد السؤال لو سمحت", interrupt=True)
            return
        print("[student]", r.get("transcript"), "->", r.get("intent"), r.get("target_id"))
        self.log("answer", transcript=r.get("transcript"), intent=r.get("intent"),
                 target=r.get("target_id"), latency=r.get("_latency"))
        if r.get("intent") == "ignore" or not (r.get("speech") or r.get("target_id")):
            self.log("ignored", transcript=r.get("transcript"))  # background talk / noise: stay quiet
            return
        self.convo.add("student", r.get("transcript"))
        self.convo.add("basira", r.get("speech"))
        intent = r.get("intent")
        if intent == "stop":
            self.target = None
            self.learn.stop()
        if self.learn.handle_intent(r):  # "connections" / "quiz": answered from the checked diagram data
            return
        if intent == "find" and r.get("target_id"):
            self.start_find(r["target_id"], announce=False, via="voice")
        self.audio.say(r.get("speech", ""), interrupt=True)

    def toggle_record(self):
        if self.recording and self.auto_rec and self.listen_always:
            self.discard_listen()  # a manual question (SPACE) replaces the background listening
        if not self.recording:
            self.audio.stop()
            if self.ducker.ok:
                self.ducker.call_muted(False)  # let the student's voice (glasses mic) play, so Basira can hear it
            self.brain.start_recording()
            self.recording = True
            self.rec_t0 = time.time()
            self.audio.beep(660, 0.08)
            return
        self.recording = False
        wav = self.brain.stop_recording()
        if self.ducker.ok and not self.listen_always:
            self.ducker.call_muted(True)
        self.audio.beep(440, 0.08)
        self.dispatch_question(wav)

    def dispatch_question(self, wav):
        if not wav:
            return
        # a prepared sheet in view -> diagram tutor; anything else (slide, board, page...) -> look at the camera image
        if self.page.H is None and self.last_frame is not None:
            return self.look("question", wav)
        self.follow_up = self.converse
        self.audio.say(PHRASES["thinking"])
        cur = self.cur
        frame = self.frames.best(1.0)
        self.pending += 1
        history = self.convo.text()

        self.ai_calls += 1  # shown on screen: the only live AI use is a spoken question

        def work():
            try:
                t0 = time.time()
                r = self.brain.ask(wav, cur, frame=frame, history=history)
                r["_latency"] = round(time.time() - t0, 2)
                self.results.put(r)
            except Exception as e:  # noqa: BLE001
                self.results.put({"error": str(e)})
        threading.Thread(target=work, daemon=True).start()

    # ----- look mode: any slide / board / page / chart (one still frame, only when asked)
    def look(self, mode, wav=None, force_image=False):
        if self.last_frame is None:
            return
        frame = self.frames.best(1.0)
        self.target = None
        self.learn.stop()
        # same thing still in front of the camera + a follow-up question -> answer from memory (faster, no upload)
        reuse = mode == "question" and not force_image and self.scene.same_scene(frame)
        notes = self.scene.notes if reuse else None
        history = self.convo.text()
        self.follow_up = self.converse and wav is not None
        self.audio.say(PHRASES["thinking"] if reuse else SAY_LOOKING, interrupt=True)
        self.ai_calls += 1
        self.pending += 1
        self.log("look_start", mode=mode, voice=bool(wav), from_memory=reuse)

        def work():
            t0 = time.time()
            try:
                r = self.looker.look(None if reuse else frame, mode, wav, history=history, scene=notes)
            except Exception as e:  # noqa: BLE001
                r = {"error": str(e)}
            r.update(_look=True, _mode=mode, _latency=round(time.time() - t0, 2), _frame=frame, _reuse=reuse, _wav=wav)
            self.results.put(r)
        threading.Thread(target=work, daemon=True).start()

    def handle_look(self, r):
        if "error" in r:
            print("[look]", r["error"])
            self.log("error", where="look", msg=str(r["error"])[:300])
            self.audio.say(SAY_FAIL, interrupt=True)
            return
        if r.get("ignore") or (r.get("_mode") == "question" and not r.get("speech")):
            self.log("ignored", transcript=r.get("transcript"))  # background talk / noise: stay quiet
            return
        if r.get("_reuse") and r.get("need_image"):  # memory wasn't enough: look again with the image
            self.log("look_refresh")
            return self.look(r["_mode"], r.get("_wav"), force_image=True)
        print(f"[look:{r['_mode']}] {r.get('kind')} | {r.get('title')} | {r.get('speech')}")
        self.audio.say(r.get("speech", ""), interrupt=True)
        self.convo.add("student", r.get("transcript") or {"summary": "شو قدامي؟", "read": "اقرأ"}.get(r["_mode"], ""))
        self.convo.add("basira", r.get("speech"))
        if not r.get("_reuse"):
            self.scene.remember(r["_frame"], r)
        if len(r.get("series", [])) >= 3:
            self.audio.say(SAY_CHART)
            play_series(self.audio, r["series"])
        try:
            notes = save_note(r["_frame"], r, r["_mode"])
            print("[look] saved to", notes)
        except Exception as e:  # noqa: BLE001
            print("[look] notes:", e)
        self.log("look", mode=r["_mode"], kind=r.get("kind"), title=r.get("title"), transcript=r.get("transcript"),
                 points=len(r.get("series", [])), latency=r.get("_latency"), from_memory=r.get("_reuse"))

    def recognise_sheet(self, frame):
        """All sheets share the same markers: tell them apart by the drawing, switch the active diagram if needed."""
        name, score, second = self.library.identify(frame, self.page.H, self.meta)
        if name == self.sheet_name and score >= 0.35 and self.sheet_announced != name and not self.recording:
            self.sheet_announced = name  # a prepared diagram just came into view: say what it is and how to use it
            self.audio.say(sheet_found_text(self.data))
            self.log("sheet_found", sheet=name, score=round(score, 3))
        if not name or score < 0.35 or score - second < 0.1 or name == self.sheet_name:
            self.sheet_votes = (None, 0)
            return
        votes = self.sheet_votes[1] + 1 if self.sheet_votes[0] == name else 1
        self.sheet_votes = (name, votes)
        if votes >= 2:
            self.switch_sheet(name, score)

    def switch_sheet(self, name, score=0.0):
        s = self.library.sheets[name]
        self.sheet_name, self.meta, self.data = name, s["meta"], s["data"]
        self.els = self.data["elements"]
        self.page.meta = self.meta
        self.brain.elements = self.data
        self.learn.stop()
        self.learn = Learning(self)
        self.target = self.cur = self.announced = self.described = None
        self.scene.forget()
        self.sheet_votes = (None, 0)
        self.audio.prefetch(speech_texts(self.data) + self.learn.speech_texts())
        self.sheet_announced = name
        self.audio.say(sheet_switch_text(self.data), interrupt=True)
        self.log("sheet_switch", sheet=name, score=round(score, 3))
        print(f"[sheets] now: {name} ({score:.2f})")

    def converse_tick(self, now):
        """Talk back and forth: after an answer, listen again by itself; stop on silence."""
        if self.audio.speaking():
            self.last_speaking = now
        if not self.recording:
            if (self.follow_up and not self.pending and not self.audio.speaking()
                    and now - self.last_speaking > 0.5 and now > self.palm_block - 2.0):
                self.follow_up = False
                self.auto_rec, self.heard, self.noise = True, False, 0.0
                self.log("listen_again")
                self.toggle_record()
            return
        if not self.auto_rec:
            return
        lvl = self.brain.level()
        if now - self.rec_t0 < 0.3:
            self.noise = max(self.noise, lvl)
            return
        if lvl > max(400.0, 3 * self.noise):
            self.heard, self.last_voice = True, now
        if self.heard and now - self.last_voice > 1.2 or now - self.rec_t0 > 15:
            self.auto_rec = False
            self.toggle_record()  # send the follow-up question
        elif not self.heard and now - self.rec_t0 > self.listen_wait:
            self.listen_wait = 6.0
            self.auto_rec = False  # silence: the conversation ends quietly
            self.recording = False
            self.brain.stop_recording()
            if self.ducker.ok:
                self.ducker.call_muted(True)
            self.audio.beep(330, 0.08)
            self.audio.say(PHRASES["bye"])
            self.log("conversation_end")

    # ----- always listening: the student just talks, any phrasing, any time
    def user_talking(self):
        return self.recording and (not self.auto_rec or self.heard)

    def start_listen(self):
        self.brain.start_recording()
        self.recording, self.auto_rec, self.heard = True, True, False
        self.rec_t0 = time.time()

    def discard_listen(self):
        self.brain.stop_recording()
        self.recording = self.auto_rec = self.heard = False

    def send_listen(self):
        offset = max(0.0, self.first_voice - self.rec_t0 - 0.4)  # keep 0.4 s before the first word
        wav = self.brain.stop_recording(start_offset=offset)
        self.recording = self.auto_rec = self.heard = False
        self.audio.beep(440, 0.05, 0.2)  # "got it"
        self.log("heard", seconds=round(self.last_voice - self.first_voice, 2))
        self.dispatch_question(wav)

    def always_tick(self, now):
        speaking = self.audio.speaking()
        if speaking:
            self.last_speaking = now
        if self.ducker.ok and speaking != self.call_mute_state:  # call muted only while Basira talks (no echo)
            self.ducker.call_muted(speaking)
            self.call_mute_state = speaking
        busy = speaking or self.pending or now - self.last_speaking < 0.4
        if self.recording and self.auto_rec and busy and not self.heard:
            self.discard_listen()  # never record Basira's own voice or ticks
            return
        if busy or (self.recording and not self.auto_rec):
            return
        if not self.recording:
            self.start_listen()
            return
        lvl = self.brain.level()
        if now - self.rec_t0 < 0.25:
            return
        thr = max(350.0, 2.5 * self.floor)
        if lvl > thr:
            if not self.heard:
                self.first_voice = now
            self.heard, self.last_voice = True, now
        elif not self.heard:
            self.floor = 0.97 * self.floor + 0.03 * lvl  # learn the background noise
        if self.heard and (now - self.last_voice > 1.0 or now - self.first_voice > 20):
            if self.last_voice - self.first_voice < 0.35:
                self.discard_listen()  # a click or a cough, not a sentence
            else:
                self.send_listen()
        elif not self.heard and now - self.rec_t0 > 10:
            self.discard_listen()  # nothing said: restart quietly (keeps the recording short)

    def palm_tick(self, tips, now):
        """Hands-free asking: hold an open hand up ~0.8 s -> listening; lower/close it -> the question is sent."""
        open_now = any(t.get("open") for t in tips)
        if open_now:
            self.palm_since = self.palm_since or now
        idle = not self.pending and not self.audio.speaking() and now > self.palm_block
        if not self.recording:
            if open_now and idle and now - self.palm_since > 1.0:
                self.palm_rec = True
                self.log("palm_ask")
                self.toggle_record()
        elif self.palm_rec:
            if (not open_now and now - self.rec_t0 > 1.2) or now - self.rec_t0 > 15:
                self.palm_rec = False
                self.toggle_record()
        if not open_now:
            self.palm_since = None

    # ----- drawing
    def draw(self, frame, corners, ids, tip, pos, eid):
        if ids is not None:
            cv2.aruco.drawDetectedMarkers(frame, corners, ids)
        if self.page.H is not None:
            for e in self.els:
                ymin, xmin, ymax, xmax = e["box_2d"]
                corners = e["line"] if e.get("line") else [(xmin, ymin), (xmax, ymin), (xmax, ymax), (xmin, ymax)]
                pts = np.int32([self.page.diagram_to_frame(p) for p in corners])
                col = (0, 200, 0) if e["id"] == eid else (0, 165, 255) if e["id"] == self.target else (200, 120, 0)
                cv2.polylines(frame, [pts], not e.get("line"), col, 3 if col != (200, 120, 0) else 1)
            if self.target and pos is not None and tip is not None:
                c = self.page.diagram_to_frame(box_center(self.el(self.target)["box_2d"]))
                cv2.arrowedLine(frame, (int(tip[0]), int(tip[1])), c, (0, 165, 255), 3, tipLength=0.08)
        if tip is not None:
            cv2.circle(frame, (int(tip[0]), int(tip[1])), 10, (0, 0, 255), -1)
        status = f"page:{'OK' if self.page.H is not None else '--'} markers:{self.page.n_markers}"
        status += f"  on:{self.el(eid)['label_en'] if eid else '-'}"
        if self.target:
            status += f"  TARGET:{self.el(self.target)['label_en']}"
        status += self.learn.status()
        if self.recording:
            status += "  [MIC" + (" palm" if self.palm_rec else " auto" if self.auto_rec else "") + "]"
        status += f"  {self.sheet_name}"
        if self.writer is not None:
            status += "  [VIDEO]"
        status += f"  {self.fps:4.1f}fps"
        cv2.rectangle(frame, (0, 0), (frame.shape[1], 36), (0, 0, 0), -1)
        cv2.putText(frame, status, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        self.learn.draw(frame, self.page if self.page.H is not None else None)  # traced "why" + AI-call counter

    def run(self):
        win = "Basira"
        cv2.namedWindow(win, cv2.WINDOW_NORMAL)
        while True:
            frame = self.src.read()
            if frame is None:
                time.sleep(0.01)
                continue
            now = time.time()
            self.last_frame = frame.copy()  # clean image (before the overlay) for look mode
            self.frames.push(self.last_frame, now)
            corners, ids = self.page.update(frame)
            tips = self.finger.tips(frame)
            tip = pos = eid = None
            self.fps = 0.9 * self.fps + 0.1 / max(now - self._t_prev, 1e-3)
            self._t_prev = now
            if self.page.H is not None and now - self.sheet_check > 0.7:
                self.sheet_check = now
                self.recognise_sheet(frame)
            if self.page.H is not None:
                tip = self.pick_tip(tips)
                self.page_lost_said = False
                if tip is not None:
                    raw = self.page.frame_to_diagram(tip)
                    self.ema = raw if self.ema is None else (0.6 * raw[0] + 0.4 * self.ema[0],
                                                             0.6 * raw[1] + 0.4 * self.ema[1])
                    pos = self.ema
                    eid = self.hit(*pos)
                else:
                    self.ema = None
            # no "can't see the paper" message: Basira expects anything in front of the camera (slides, pages, ...)

            if self.palm_ask:
                self.palm_tick(tips, now)
            if self.listen_always:
                self.always_tick(now)
            else:
                self.converse_tick(now)
            if self.pending and not self.audio.speaking() and now - self.last_tick > 1.5:
                self.last_tick = now  # soft tick while waiting for the AI: the student knows Basira is working
                self.audio.beep(520, 0.03, 0.12)
            if self.target and not self.user_talking():
                self.guide(pos, eid, now)
            elif self.learn.busy() and not self.user_talking():  # quiz: the student answers by touch
                self.learn.update(pos, eid, now)
            elif not self.user_talking():
                self.explore(eid, now)
            self.learn.tick(pos, eid, now)  # tour progression + graph sound

            while not self.user_talking() and not self.results.empty():  # never talk while the student talks
                self.pending = max(0, self.pending - 1)
                self.handle_result(self.results.get())
                self.palm_block = time.time() + 2.5

            self.draw(frame, corners, ids, tip, pos, eid)
            if self.writer is not None:
                self.writer.write(frame)
            cv2.imshow(win, frame)
            k = cv2.waitKey(1) & 0xFF
            if k in (ord("q"), 27):
                break
            if k == ord("v"):
                self.toggle_video(frame)
            elif k == ord("p"):
                path = ROOT / "recordings" / time.strftime("shot-%H%M%S.png")
                cv2.imwrite(str(path), frame)
                print("Saved", path)
            if k == ord(" ") and (self.recording or not self.pending):
                self.toggle_record()
            elif k == ord("l"):
                self.look("summary")
            elif k == ord("k"):
                self.look("read")
            elif k == ord("e"):
                self.target = None
                self.audio.say(self.data.get("summary_ar", ""), interrupt=True)
            elif k == ord("d") and self.cur:
                self.audio.say(self.el(self.cur).get("description_ar", ""), interrupt=True)
            elif k == ord("s"):
                self.target = None
                self.follow_up = False
                if self.recording and self.auto_rec:
                    self.auto_rec = self.recording = False
                    self.brain.stop_recording()
                self.learn.stop()
                self.audio.stop()
            elif k == ord("m"):
                self.mute_beeps = not self.mute_beeps
            elif self.learn.key(k):
                pass
            elif ord("1") <= k <= ord("9") and k - ord("1") < len(self.els):
                self.start_find(self.els[k - ord("1")]["id"])
        if self.writer is not None:
            self.writer.release()
        self.log("end")
        self.log_f.close()
        cv2.destroyAllWindows()

    def toggle_video(self, frame):
        if self.writer is None:
            path = ROOT / "recordings" / time.strftime("demo-%H%M%S.mp4")
            h, w = frame.shape[:2]
            self.writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 20, (w, h))
            print("Recording ->", path)
        else:
            self.writer.release()
            self.writer = None
            print("Recording saved")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", required=True)
    ap.add_argument("--source", default="0", help="webcam index, video URL, or 'screen'")
    ap.add_argument("--region", help="x,y,w,h screen region when --source screen, or 'auto' to find the call video")
    ap.add_argument("--flip", action="store_true", help="mirror the image")
    ap.add_argument("--audio-device", help="pygame output device name (see: python audio.py --list)")
    ap.add_argument("--announce-delay", type=float, default=0.25, help="s the finger must rest before a name is spoken")
    ap.add_argument("--dwell", type=float, default=2.5, help="s on the same part before its description is spoken")
    ap.add_argument("--mic", help='input device name part, e.g. "Stereo Mix" to listen through the glasses call')
    ap.add_argument("--palm-ask", action="store_true", help="hold an open hand up to ask a question (hands-free)")
    ap.add_argument("--converse", action="store_true", help="after each answer, listen again (talk back and forth)")
    ap.add_argument("--listen-always", action="store_true", help="listen to the student's voice all the time")
    ap.add_argument("--duck-call", action="store_true",
                    help="keep the call muted on the laptop except while listening (no echo with Stereo Mix)")
    Basira(ap.parse_args()).run()
