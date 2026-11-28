"""Basira learning layer (P3 / Ibrahim): turns exploring a diagram into LEARNING from it.

Everything here is deterministic and offline (no AI calls): it works from the teacher-checked elements.json.
  T  quiz          Basira asks "وين القطب السالب؟" / "حط إصبعك على قطعة موصولة مع المصباح" and the student
                   answers by TOUCH (rest the finger ~1 s). Hints after a while, guided help if stuck, score at the end.
  N  connections   "what is this part connected to?" for the part under the finger (follows wires to real parts).
  R  route / tour  guided walk through the diagram part by part (circuits: along the current, from the + terminal).
  G  graph sound   sonification for line graphs: a tone whose pitch follows the curve's height under the finger.
Voice intents "connections" and "quiz" (brain.py) call the same functions.
Every answer is logged (quiz_answer / quiz_end ...) -> python tools/report.py gives learning evidence.

Hooks in tracker.py (Basira app): self.learn = Learning(self); busy()/update() replace explore() during a quiz,
tick() runs every frame, key() handles the keys above, handle_intent() handles the two voice intents.
"""
import random
import time

import numpy as np

from common import box_center

QUIZ_LEN = 5
ANSWER_REST = 1.0      # s the finger must rest on a part to count as an answer
HINT_AFTER = 18.0      # s without the right answer -> spoken direction hint
HELP_AFTER = 35.0      # s -> Basira guides the finger there (counts as "helped")
EDGE_MARGIN = 15       # 0..1000 units: boxes closer than this count as touching (wire joins)

P = {
    "quiz_intro": "يلا نختبر حالك! رح أسألك عن أجزاء الرسمة، ودوّر عليها بإصبعك. لما تلاقي الجواب، ثبّت إصبعك عليه ثانية.",
    "correct": "صح!",
    "wrong": "لأ، هاد",
    "try_again": "جرّب كمان.",
    "hint": "تلميح:",
    "help": "ولا يهمك، خليني أساعدك.",
    "no_finger": "حط إصبعك على الورقة",
    "next": "السؤال الجاي.",
    "quiz_stop": "وقّفنا الاختبار.",
    "tour_circuit": "رح نمشي مع مسار التيار، من البطارية لكل قطعة بالدارة. حرّك إصبعك مع الصوت.",
    "tour_generic": "رح نمشي على أجزاء الرسمة واحد واحد. حرّك إصبعك مع الصوت.",
    "tour_end": "خلصنا الجولة. هيك بتعرف كل أجزاء الرسمة وكيف موصولة مع بعض.",
    "no_part": "حط إصبعك على جزء من الرسمة، وبعدين اسأل شو موصول فيه.",
    "not_connected": "مش موصول بأجزاء تانية.",
    "sound_on": "صوت الرسم البياني شغّال. حرّك إصبعك من الشمال لليمين، وكل ما يعلى الصوت يعني الخط أعلى.",
    "sound_off": "وقّفت صوت الرسم البياني.",
    "no_curve": "هاي الرسمة ما فيها خط بياني.",
}
AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def ar_num(n):
    return str(n).translate(AR_DIGITS)


def join_ar(labels):
    labels = list(dict.fromkeys(labels))
    if len(labels) <= 1:
        return "".join(labels)
    return "، ".join(labels[:-1]) + " و" + labels[-1]


def direction_words(vx, vy):
    """Same words (and so the same cached audio) as tracker.direction_words."""
    h = "يمين" if vx > 0 else "شمال"
    v = "لتحت" if vy > 0 else "لفوق"
    ax, ay = abs(vx), abs(vy)
    if min(ax, ay) > 0.5 * max(ax, ay):
        return f"{v} و{h}"
    return h if ax > ay else v


def boxes_touch(a, b, margin=EDGE_MARGIN):
    return not (a[2] + margin < b[0] or b[2] + margin < a[0] or a[3] + margin < b[1] or b[3] + margin < a[1])


# ------------------------------------------------------------------ structure of the diagram
class Relations:
    """Which parts are connected to which. Connectors (wires, repeated generic labels) are followed through, so
    'connected to the battery' means the real parts at the other end of the wires, not 'a wire'."""

    def __init__(self, data):
        self.els = {e["id"]: e for e in data["elements"]}
        ids = list(self.els)
        label_count = {}
        for e in self.els.values():
            label_count[e["label_ar"]] = label_count.get(e["label_ar"], 0) + 1
        self.connector = {i for i, e in self.els.items()
                          if "wire" in i.lower() or "wire" in e.get("label_en", "").lower()
                          or label_count[e["label_ar"]] > 1}
        # sub-parts: battery_pos is part of battery (id prefix) or a box mostly inside a bigger part
        self.parent = {}
        for i in ids:
            if i in self.connector:
                continue
            cands = [j for j in ids if j != i and j not in self.connector and
                     (i.startswith(j + "_") or self._inside(self.els[i]["box_2d"], self.els[j]["box_2d"]))]
            if cands:
                self.parent[i] = min(cands, key=lambda j: self._area(self.els[j]["box_2d"]))
        self.adj = {i: set() for i in ids}
        for i, e in self.els.items():
            for j in e.get("neighbors", []):
                if j in self.els and j != i:
                    self.adj[i].add(j)
                    self.adj[j].add(i)
        self.has_connectors = bool(self.connector)
        if self.has_connectors:  # wired diagrams: touching boxes = joined (AI neighbour lists often miss wire joins)
            for a in ids:
                for b in ids:
                    if a < b and boxes_touch(self.els[a]["box_2d"], self.els[b]["box_2d"]):
                        self.adj[a].add(b)
                        self.adj[b].add(a)

    @staticmethod
    def _area(b):
        return max(1, (b[2] - b[0]) * (b[3] - b[1]))

    def _inside(self, small, big):
        y0, x0 = max(small[0], big[0]), max(small[1], big[1])
        y1, x1 = min(small[2], big[2]), min(small[3], big[3])
        inter = max(0, y1 - y0) * max(0, x1 - x0)
        return self._area(big) > self._area(small) and inter >= 0.7 * self._area(small)

    def component(self, eid):
        """The part a touch belongs to: sub-part -> its parent; connector -> None."""
        if eid is None or eid in self.connector:
            return None
        return self.parent.get(eid, eid)

    def components(self):
        return [i for i in self.els if i not in self.connector and i not in self.parent]

    def family(self, eid):
        root = self.component(eid) or eid
        return {root} | {c for c, p in self.parent.items() if p == root}

    def connected(self, eid):
        """Real parts connected to eid (through any chain of wires). For a wire: the parts at its ends."""
        start = {eid} if eid in self.connector else self.family(eid)
        seen, out, stack = set(start), [], list(start)
        while stack:
            cur = stack.pop()
            for n in sorted(self.adj[cur]):
                if n in seen:
                    continue
                seen.add(n)
                if n in self.connector:
                    stack.append(n)
                else:
                    c = self.component(n)
                    if c not in start and c not in out:
                        out.append(c)
        return out

    def path(self, a, b):
        """Shortest chain of real parts from a to b (both included), following connections. [] if none."""
        a, b = self.component(a) or a, self.component(b) or b
        prev, queue = {a: None}, [a]
        while queue:
            cur = queue.pop(0)
            if cur == b:
                out = []
                while cur is not None:
                    out.append(cur)
                    cur = prev[cur]
                return out[::-1]
            for n in self.connected(cur):
                if n not in prev:
                    prev[n] = cur
                    queue.append(n)
        return []

    def paths(self, a, b, limit=2):
        """All shortest chains from a to b (up to `limit`): in a loop circuit there are two sides."""
        a, b = self.component(a) or a, self.component(b) or b
        dist, parents, queue = {a: 0}, {a: []}, [a]
        while queue:
            cur = queue.pop(0)
            for n in self.connected(cur):
                if n not in dist:
                    dist[n], parents[n] = dist[cur] + 1, [cur]
                    queue.append(n)
                elif dist[n] == dist[cur] + 1:
                    parents[n].append(cur)
        if b not in dist:
            return []
        out = []

        def walk(node, tail):
            if len(out) >= limit:
                return
            if node == a:
                out.append([a] + tail)
                return
            for p in parents[node]:
                walk(p, [node] + tail)
        walk(b, [])
        return out

    def tour(self, start=None):
        """Every part once, following connections (depth-first). Circuits start at the battery and go first
        towards the part nearest its + terminal (conventional current)."""
        comps = self.components()
        if not comps:
            return []
        pos_term = next((c for c in self.parent if "pos" in c.lower()), None)
        if start is None or self.component(start) is None:
            start = self.parent[pos_term] if pos_term else comps[0]
        start = self.component(start)
        order, stack = [], [start]
        while stack:
            cur = stack.pop()
            if cur in order:
                continue
            order.append(cur)
            nxt = [n for n in self.connected(cur) if n not in order]
            ref = box_center(self.els[pos_term]["box_2d"]) if (pos_term and cur == start) else \
                box_center(self.els[cur]["box_2d"])
            nxt.sort(key=lambda n: np.hypot(*(np.subtract(box_center(self.els[n]["box_2d"]), ref))))
            stack.extend(reversed(nxt))  # nearest first
        rest = sorted((c for c in comps if c not in order), key=lambda c: (self.els[c]["box_2d"][0],
                                                                         self.els[c]["box_2d"][1]))
        return order + rest


# ------------------------------------------------------------------ graph sonification
class Sonifier:
    """Pitch follows the height of the plotted curve at the finger's x position (higher line = higher tone)."""

    def __init__(self, data):
        pts = data.get("sonify")
        if not pts:
            lines = [e["line"] for e in data["elements"] if e.get("line")]
            pts = [p for ln in lines for p in ln]
        self.curve = sorted((float(x), float(y)) for x, y in pts) if pts and len(pts) >= 2 else None
        if self.curve:
            ys = [y for _, y in self.curve]
            self.ymin, self.ymax = min(ys), max(ys)
        self.last = 0.0

    def y_at(self, x):
        if not self.curve or x < self.curve[0][0] - 10 or x > self.curve[-1][0] + 10:
            return None
        xs, ys = zip(*self.curve)
        return float(np.interp(x, xs, ys))

    def freq(self, y):
        span = max(1.0, self.ymax - self.ymin)
        return 300 + (self.ymax - y) / span * 900  # y grows downward: top of the graph = high pitch

    def tick(self, audio, pos, now, speaking):
        if pos is None or now - self.last < 0.12:
            return
        y = self.y_at(pos[0])
        if y is None:
            return
        near = abs(pos[1] - y) < 45  # finger on the line itself -> louder
        vol = (0.35 if near else 0.15) * (0.5 if speaking else 1.0)
        audio.beep(self.freq(y), 0.08, vol)
        self.last = now


# ------------------------------------------------------------------ the learning modes
class Learning:
    def __init__(self, app, seed=None):
        self.app = app
        self.data = app.data
        self.rel = Relations(self.data)
        self.son = Sonifier(self.data)
        self.rng = random.Random(seed)
        self.sound_on = False
        self.quiz = None
        self.tour_q = None
        self.tour_wait = 0.0

    # ----- texts (all prefetched so the modes work with Wi-Fi off)
    def lab(self, eid):
        return self.rel.els[eid]["label_ar"]

    def q_find(self, eid):
        return f"وين {self.lab(eid)}؟ دوّر عليه بإصبعك."

    def q_conn(self, eid):
        return f"حط إصبعك على قطعة موصولة مع {self.lab(eid)}."

    def connections_text(self, eid):
        out = self.rel.connected(eid)
        if eid in self.rel.connector:
            return f"هاد {self.lab(eid)}، بيوصل بين {join_ar(self.lab(o) for o in out)}." if out else self.lab(eid)
        if not out:
            return f"{self.lab(eid)} {P['not_connected']}"
        fem = self.lab(eid).split("،")[0].strip().endswith("ة")
        verb = ("موصولة مع" if fem else "موصول مع") if self.rel.has_connectors else ("جنبها" if fem else "جنبه")
        return f"{self.lab(eid)} {verb} {join_ar(self.lab(o) for o in out)}."

    def en(self, eid):
        return self.rel.els[eid].get("label_en", eid)

    def _pos(self, eid):
        """Where a part is on the page, in words (same orientation the finger feels)."""
        x, y = box_center(self.rel.els[eid]["box_2d"])
        v = "فوق" if y < 333 else "تحت" if y > 666 else ""
        h = "على الشمال" if x < 333 else "على اليمين" if x > 666 else ""
        if v and h:
            return f"{v} {h}", f"{'top' if v == 'فوق' else 'bottom'} {'left' if x < 333 else 'right'}"
        if v:
            return f"{v} بالنص", f"{'top' if v == 'فوق' else 'bottom'} centre"
        if h:
            return h, "left" if x < 333 else "right"
        return "بالنص", "centre"

    def where_text(self, eid):
        """Why-feedback for a wrong find answer: where the right part is and what it sits between."""
        pos, _ = self._pos(eid)
        par = self.rel.parent.get(eid)
        if par:
            sib = next((c for c, p in self.rel.parent.items() if p == par and c != eid), None)
            rel = ""
            if sib:
                (x1, y1), (x2, y2) = box_center(self.rel.els[eid]["box_2d"]), box_center(self.rel.els[sib]["box_2d"])
                side = ("تحت" if y1 > y2 else "فوق") if abs(y1 - y2) >= abs(x1 - x2) else ("يمين" if x1 > x2 else "شمال")
                rel = f"، {side} {self.lab(sib)}"
            return f"{self.lab(eid)} جزء من {self.lab(par)}{rel}."
        if self.rel.has_connectors:
            near = self.rel.connected(eid)
        else:
            near = [n for n in sorted(self.rel.adj[eid]) if n not in self.rel.connector]
        rel = ""
        if len(near) == 2:
            rel = f"، بين {self.lab(near[0])} و{self.lab(near[1])}"
        elif near:
            rel = f"، جنب {self.lab(near[0])}"
        return f"{self.lab(eid)} {pos}{rel}."

    def not_conn_text(self, target, touched):
        """Why-feedback for a wrong connection answer: the real chain of parts between the two."""
        t, x = self.rel.component(target) or target, self.rel.component(touched) or touched
        if t == x:
            if self.lab(t).endswith("ة"):
                return f"هاي {self.lab(t)} نفسها. بدنا قطعة موصولة فيها."
            return f"هاد {self.lab(t)} نفسه. بدنا قطعة موصولة فيه."
        chains = self.rel.paths(t, x)
        fem = self.lab(x).endswith("ة")
        verb = "مش موصولة مباشرة مع" if fem else "مش موصول مباشرة مع"
        if len(chains) >= 2 and all(len(c) > 2 for c in chains):  # a loop: there is something on both sides
            a, b = (join_ar(self.lab(m) for m in c[1:-1]) for c in chains[:2])
            return f"{self.lab(x)} {verb} {self.lab(t)}، بينهم {a} من جهة، و{b} من الجهة التانية."
        chain = chains[0] if chains else []
        if len(chain) > 2:
            return f"{self.lab(x)} {verb} {self.lab(t)}، بينهم {join_ar(self.lab(m) for m in chain[1:-1])}."
        return f"{self.lab(x)} {'مش موصولة مع' if fem else 'مش موصول مع'} {self.lab(t)}."

    def correct_text(self, eid):
        return f"{P['correct']} هاد {self.lab(eid)}."

    def wrong_text(self, eid):
        return f"{P['wrong']} {self.lab(eid)}."

    def score_text(self, ok, total):
        return f"خلصنا! جاوبت صح {ar_num(ok)} من {ar_num(total)} لحالك. برافو عليك!"

    def speech_texts(self):
        t = list(P.values())
        for i in self.rel.els:
            t += [self.lab(i), self.connections_text(i), self.q_find(i), self.correct_text(i), self.wrong_text(i)]
        for c in self.rel.components():
            t.append(self.q_conn(c))
            if self.rel.has_connectors:  # connection questions only exist in wired diagrams
                t += [self.not_conn_text(c, x) for x in self.rel.components()]
        finds = self.rel.components() + list(self.rel.parent)
        t += [self.where_text(e) for e in finds]
        t += [self.score_text(k, n) for n in range(1, QUIZ_LEN + 1) for k in range(n + 1)]
        return t

    # ----- keys / voice
    def key(self, k):
        if k == ord("t"):
            self.stop_quiz(silent=True) if self.quiz else self.start_quiz()
        elif k == ord("n"):
            self.say_connections(self.app.cur)
        elif k == ord("r"):
            self.start_tour(self.app.cur)
        elif k == ord("g"):
            self.toggle_sound()
        else:
            return False
        return True

    def handle_intent(self, r):
        intent = r.get("intent")
        if intent == "connections":
            self.say_connections(r.get("target_id") or self.app.cur)
        elif intent == "quiz":
            self.start_quiz()
        else:
            return False
        return True

    def stop(self):
        self.stop_quiz(silent=True)
        self.tour_q = None

    def busy(self):
        return self.quiz is not None

    def status(self):
        s = ""
        if self.quiz:
            s += f"  QUIZ {self.quiz['i'] + 1}/{len(self.quiz['qs'])} ok:{self.quiz['ok']}"
        if self.tour_q is not None:
            s += f"  TOUR({len(self.tour_q)} left)"
        if self.sound_on:
            s += "  GRAPH-SOUND"
        return s

    # ----- connections
    def say_connections(self, eid):
        if not eid:
            self.app.audio.say(P["no_part"], interrupt=True)
            return
        text = self.connections_text(eid)
        self.app.audio.say(text, interrupt=True)
        out = self.rel.connected(eid)
        self.app.log("connections", el=eid, out=out)
        # draw a star from the part to everything it connects to
        star = []
        for o in out:
            star += [eid, o]
        self.highlight(star or [eid], time.time(), f"{self.en(eid)} connected to: {', '.join(self.en(o) for o in out) or '-'}")

    # ----- tour
    def start_tour(self, start=None):
        self.stop_quiz(silent=True)
        order = self.rel.tour(start if not self.rel.has_connectors else None)
        if not order:
            return
        self.app.audio.say(P["tour_circuit"] if self.rel.has_connectors else P["tour_generic"], interrupt=True)
        self.app.log("tour_start", order=order)
        self.tour_q = order
        self.tour_wait = time.time() + 0.5

    def _tour_tick(self, now):
        if self.tour_q is None or self.app.target or self.app.audio.speaking() or now < self.tour_wait:
            return
        if not self.tour_q:
            self.tour_q = None
            self.app.audio.say(P["tour_end"])
            self.app.log("tour_end")
            return
        nxt = self.tour_q.pop(0)
        self.app.start_find(nxt, announce=True, via="tour")
        self.tour_wait = now + 1.2

    # ----- graph sound
    def toggle_sound(self):
        if not self.son.curve:
            self.app.audio.say(P["no_curve"], interrupt=True)
            return
        self.sound_on = not self.sound_on
        self.app.audio.say(P["sound_on"] if self.sound_on else P["sound_off"], interrupt=True)
        self.app.log("graph_sound", on=self.sound_on)

    # ----- quiz
    def make_questions(self):
        comps = self.rel.components()
        finds = comps + [c for c in self.rel.parent]  # sub-parts (battery poles) are good find questions
        self.rng.shuffle(finds)
        conns = [c for c in comps if self.rel.has_connectors and self.rel.connected(c)]
        self.rng.shuffle(conns)
        n_conn = min(2, len(conns))
        qs = [("find", e) for e in finds[:QUIZ_LEN - n_conn]] + [("conn", e) for e in conns[:n_conn]]
        self.rng.shuffle(qs)
        return qs[:QUIZ_LEN]

    def start_quiz(self):
        self.tour_q = None
        self.app.target = None
        qs = self.make_questions()
        if not qs:
            return
        self.quiz = {"qs": qs, "i": -1, "ok": 0, "asked_at": 0.0, "rest_el": None, "rest_since": 0.0,
                     "judged": None, "attempts": 0, "hinted": False, "helped": False, "next_at": time.time(),
                     "confusions": [], "results": [], "started": time.strftime("%H:%M")}
        self.app.audio.say(P["quiz_intro"], interrupt=True)
        self.app.log("quiz_start", n=len(qs), questions=[f"{k}:{e}" for k, e in qs])

    def stop_quiz(self, silent=False):
        if self.quiz:
            self.app.log("quiz_end", ok=self.quiz["ok"], total=self.quiz["i"] + 1, stopped=True)
            if not silent:
                self.app.audio.say(P["quiz_stop"], interrupt=True)
        self.quiz = None

    def _ask(self, now):
        q = self.quiz
        q["i"] += 1
        if q["i"] >= len(q["qs"]):
            total = len(q["qs"])
            self.app.audio.say(self.score_text(q["ok"], total))
            self.app.log("quiz_end", ok=q["ok"], total=total, stopped=False)
            self.teacher_summary(q)
            self.quiz = None
            return
        kind, eid = q["qs"][q["i"]]
        q.update(asked_at=now, rest_el=None, judged=None, attempts=0, hinted=False, helped=False, next_at=None,
                 nudged=False, confusions=[])
        if q["i"] > 0:
            self.app.audio.say(P["next"])
        self.app.audio.say(self.q_find(eid) if kind == "find" else self.q_conn(eid))

    def explain_wrong(self, kind, target, touched, pos):
        """Wrong answer -> say WHY, from the diagram's structure (no AI), and show the reasoning on screen."""
        audio, now = self.app.audio, time.time()
        audio.say(self.wrong_text(touched), interrupt=True)
        if kind == "find":
            audio.say(self.where_text(target))
            _, pos_en = self._pos(target)
            self.highlight([touched, target], now, f"WHY: touched {self.en(touched)}; the answer {self.en(target)} "
                                                   f"is at the {pos_en}")
            reason = "position"
        else:
            audio.say(self.not_conn_text(target, touched))
            chains = self.rel.paths(target, touched)
            chain = chains[0] + chains[1][::-1][1:] if len(chains) >= 2 else (chains[0] if chains else [])
            mids = [" + ".join(self.en(m) for m in c[1:-1]) for c in chains[:2] if len(c) > 2]
            self.highlight(chain or [target, touched], now,
                           f"WHY: {self.en(self.rel.component(touched) or touched)} is not directly connected to "
                           f"{self.en(target)}" + (f"; in between: {' (one side), '.join(mids)}"
                                                   + (" (other side)" if len(mids) > 1 else "") if mids else ""))
            reason = "path:" + ">".join(chain)
        audio.say(P["try_again"])
        self.app.log("quiz_wrong", kind=kind, el=target, touched=touched, reason=reason)

    def teacher_summary(self, q):
        """Plain-text summary for the teacher: what the student knows and what they confuse."""
        lines = [f"Basira quiz summary  {time.strftime('%Y-%m-%d %H:%M')}  diagram: {self.data.get('title_ar', '')}",
                 f"Score: {q['ok']}/{len(q['qs'])} correct without help", ""]
        for i, r in enumerate(q["results"], 1):
            ask = f"find {self.en(r['el'])}" if r["kind"] == "find" else f"part connected to {self.en(r['el'])}"
            res = "correct" if r["correct"] else ("guided by Basira" if r["helped"] else "wrong")
            conf = f"; first touched {', '.join(self.en(c) for c in r['confused_with'])}" if r["confused_with"] else ""
            lines.append(f"{i}. {ask}: {res} in {r['seconds']} s{conf}")
        weak = [r for r in q["results"] if not r["correct"] or r["confused_with"]]
        lines += ["", "To revise: " + (", ".join(sorted({self.en(r['el']) for r in weak})) if weak else "nothing, all correct")]
        text = "\n".join(lines)
        print("\n" + text + "\n")
        try:
            from common import ROOT
            (ROOT / "logs").mkdir(exist_ok=True)
            path = ROOT / "logs" / time.strftime("quiz-summary-%H%M%S.txt")
            path.write_text(text + "\n", encoding="utf-8")
            self.last_summary = path
        except Exception as e:  # noqa: BLE001
            print("[summary]", e)
        self.app.log("quiz_summary", weak=[r["el"] for r in weak])

    # ----- on-screen transparency (for judges and teachers): traced reasoning + AI-call counter
    def highlight(self, ids, now, why_en):
        """Light up these parts AND the real wires between consecutive ones (follows the drawn circuit)."""
        ids = [i for i in ids if i]
        lit = list(dict.fromkeys(ids))
        for a, b in zip(ids, ids[1:]):
            for w in self.rel.connector:
                if {a, b} <= set(self.rel.connected(w)) and w not in lit:
                    lit.append(w)
        self.hl = (lit, now + 6.0)
        self.why = (why_en, now + 8.0)

    def draw(self, frame, page):
        import cv2

        now = time.time()
        h, w = frame.shape[:2]
        ids, until = getattr(self, "hl", ([], 0))
        if page is not None and ids and now < until:
            for i in ids:
                e = self.rel.els[i]
                ymin, xmin, ymax, xmax = e["box_2d"]
                if e.get("line"):
                    pts = e["line"]
                elif i in self.rel.connector:  # a wire: draw along its long axis
                    cy, cx = (ymin + ymax) / 2, (xmin + xmax) / 2
                    pts = [(xmin, cy), (xmax, cy)] if xmax - xmin >= ymax - ymin else [(cx, ymin), (cx, ymax)]
                else:
                    pts = [(xmin, ymin), (xmax, ymin), (xmax, ymax), (xmin, ymax)]
                fp = np.int32([page.diagram_to_frame(p) for p in pts])
                cv2.polylines(frame, [fp], len(pts) == 4, (255, 0, 255), 6)
        why, why_until = getattr(self, "why", ("", 0))
        calls = getattr(self.app, "ai_calls", 0)
        foot = f"AI calls this session: {calls}   |   tracking, guidance, quiz and explanations run locally (no AI)"
        rows = ([why] if why and now < why_until else []) + [foot]
        top = h - 30 * len(rows) - 8
        cv2.rectangle(frame, (0, top), (w, h), (0, 0, 0), -1)
        for k, txt in enumerate(rows):
            col = (255, 0, 255) if k == 0 and len(rows) == 2 else (180, 255, 180)
            cv2.putText(frame, txt[:110], (10, top + 24 + 30 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.6, col, 2)

    def _correct(self, kind, target, touched):
        if kind == "find":
            return touched == target or self.rel.parent.get(touched) == target
        comp = self.rel.component(touched)
        return comp is not None and comp in self.rel.connected(target)

    def _finish(self, now, correct):
        q = self.quiz
        kind, eid = q["qs"][q["i"]]
        if correct and not q["helped"]:
            q["ok"] += 1
        self.app.log("quiz_answer", el=eid, kind=kind, correct=correct, helped=q["helped"],
                     attempts=q["attempts"], seconds=round(now - q["asked_at"], 2), confused_with=q["confusions"])
        q["results"].append({"kind": kind, "el": eid, "correct": correct and not q["helped"], "helped": q["helped"],
                             "attempts": q["attempts"], "seconds": round(now - q["asked_at"], 1),
                             "confused_with": list(q["confusions"])})
        if correct:
            self.highlight([eid] if kind == "find" else [eid, self.rel.component(q["judged"])], now,
                           f"CORRECT: {self.en(eid) if kind == 'find' else self.en(eid) + ' <-> ' + self.en(self.rel.component(q['judged']))}")
        q["next_at"] = now + 0.8

    def update(self, pos, eid, now):
        """Called instead of explore() while a quiz runs."""
        q = self.quiz
        audio = self.app.audio
        if q["next_at"] is not None:                 # between questions: wait for speech to finish
            if now >= q["next_at"] and not audio.speaking():
                self._ask(now)
            return
        kind, target = q["qs"][q["i"]]
        if q["helped"]:                              # Basira guided the finger there: question is done
            self._finish(now, correct=False)
            return
        if eid != q["rest_el"]:
            q["rest_el"], q["rest_since"] = eid, now
            if eid is not None:
                audio.beep(330 if eid in self.rel.connector else 520, 0.03, 0.25)  # "you are on something"
        elif eid is not None and eid != q["judged"] and now - q["rest_since"] >= ANSWER_REST:
            q["judged"] = eid
            if self._correct(kind, target, eid):
                audio.success()
                audio.say(self.correct_text(target if kind == "find" else self.rel.component(eid)), interrupt=True)
                self._finish(now, correct=True)
                return
            if eid not in self.rel.connector:       # resting on a wire is not an answer
                q["attempts"] += 1
                q["confusions"].append(eid)
                self.explain_wrong(kind, target, eid, pos)
        waited = now - q["asked_at"]
        if pos is None and waited > HINT_AFTER and not q.get("nudged") and not audio.speaking():
            q["nudged"] = True                       # no finger on the page: no direction to give yet
            audio.say(P["no_finger"])
        if not q["hinted"] and (waited > HINT_AFTER or q["attempts"] >= 2) and pos is not None \
                and not audio.speaking():
            q["hinted"] = True
            dest = target if kind == "find" else (self.rel.connected(target) or [target])[0]
            cx, cy = box_center(self.rel.els[dest]["box_2d"])
            audio.say(P["hint"])
            audio.say(direction_words(cx - pos[0], cy - pos[1]))
        elif waited > HELP_AFTER and not audio.speaking():
            q["helped"] = True
            dest = target if kind == "find" else (self.rel.connected(target) or [target])[0]
            audio.say(P["help"], interrupt=True)
            self.app.start_find(dest, announce=False, via="quiz_help")

    def tick(self, pos, eid, now):
        """Every frame: tour progression and graph sound."""
        self._tour_tick(now)
        if self.sound_on:
            self.son.tick(self.app.audio, pos, now, self.app.audio.speaking())
