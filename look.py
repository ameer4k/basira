"""Basira "look" mode (P3): understand ANYTHING in front of the student, not only prepared sheets.

Lecture slides on a screen or projector, whiteboards, printed pages, book pages, charts, tables, posters.
One still frame from the glasses / phone camera (only when the student asks) + the spoken question
-> one Gemini vision call -> Arabic answer: what it is, the title, a summary, the text read aloud,
charts explained (axes, trend, extremes, takeaway) and, for line/bar charts, the data played as sound.
Every look is saved to the student's lecture notes (logs/lecture-notes-YYYYMMDD.md + the image).

Keys in tracker.py: L = what is in front of me (summary) · K = read the text aloud.
SPACE / open palm with no prepared sheet in view = ask any question about what is in front of you.
"""
import json
import threading
import time

import cv2
import numpy as np

from common import ROOT, gemini_client, generate, parse_json

PROMPT = """You are "Basira" (بصيرة), a voice study assistant for a BLIND Palestinian university or school student.
Your purpose: make the VISUAL material of their courses accessible: lecture slides, whiteboards, printed and book
pages, charts, tables, diagrams, screens. You can also guide their finger on prepared tactile/printed diagrams, quiz
them, and keep accessible lecture notes for them.
The image is what is in front of the student RIGHT NOW, from their smart-glasses or phone camera. It may be tilted,
partly cut off or photographed from an angle. It may also be irrelevant (they may just be talking to you).

The student cannot see. Describe visuals so a blind person can build a mental picture: overall layout first (what
is where), then details; shapes and how parts connect; for charts, the shape of the data in words (rises, falls,
peaks) with the real numbers; colour only when it carries meaning (e.g. a red line = danger). Never say "as you can
see" or point with "هون/هاد" without saying where.

TASK: {task}
{history}
{scene}
This is a live spoken conversation: be warm and personal like a friendly tutor, use the recent turns for follow-ups,
and when useful end with one short offer (e.g. «بدك أقرألك النص كله؟», «بدك أشرحلك الرسم أكتر؟»).

Rules:
- Speak simple, natural Palestinian Arabic, like a helpful classmate. If the material is in English, keep technical
  terms and quoted text in English, and explain them in Arabic.
- Be strictly accurate: say only what is really visible. If something is too small, blurred, reflected or cut off,
  say which part you cannot read and how to fix it (e.g. «قرّب شوي», «لف راسك شوي لليمين»). Never guess numbers.
- Follow the layout: title first, then top to bottom; say where things are (فوق، تحت، يمين، شمال، بالنص).
- Charts/graphs: chart type, what each axis or bar means (with units), the overall trend, the highest and lowest
  values, and the one key takeaway. Tables: rows and columns, headers, the key comparison. Diagrams: the main parts
  and how they connect. Equations: read them in words.
- Never use sight words like «شوف» or «زي ما انت شايف». No preamble; start with what it is.

Return ONLY JSON:
{{"transcript": "what the student asked, or an empty string",
  "kind": "slide|board|page|chart|table|diagram|screen|other",
  "title": "the title or main topic, in its original language",
  "speech": "what Basira says aloud, in Arabic",
  "text": "the important visible text, verbatim and short (original language)",
  "series": [],
  "need_image": false,
  "ignore": false}}
"ignore": true (and speech "") ONLY if the audio is clearly NOT the student talking to you: silence, noise, other
people talking to each other, or a lecturer / TV in the background. Basira listens all the time, so this matters.
"need_image": true ONLY if you were given scene notes instead of an image and they are not enough to answer.
"series": ONLY if the image contains a line chart or bar chart, up to 24 numbers giving its data from left to right
(read as accurately as possible, same order as the x-axis); otherwise an empty list."""

TASKS = {
    "summary": "The student asked «شو قدامي؟». Say what it is and its title, then summarise the main points in at most "
               "5 short sentences. If there is a chart, table or diagram, explain it as described below.",
    "read": "The student asked you to READ it aloud. Read the visible text in reading order, accurately (title, then "
            "bullets or paragraphs). If it is long, read the first 8 lines and say roughly how much is left.",
    "question": "Listen to what the student says (Arabic, probably Palestinian dialect, possibly mixed with English) and "
                "respond like a helpful assistant in a live conversation. If they ask about what is in front of them, "
                "answer from the image in at most 5 sentences unless they ask for more. If they are just talking "
                "(greeting, «شو بتقدري تعملي؟», «معي ورقة», «بدي أفهم السلايد»), answer naturally, say what you can do "
                "for that, and tell them how to show it (e.g. «امسك الورقة قدامك على بعد ٣٠ سانتي تقريباً», «لف راسك "
                "باتجاه الشاشة»); do not describe the image unless it is relevant. If the image is too blurred or the "
                "thing is not in view, say so kindly and guide them.",
}
SAY_LOOKING = "لحظة، عم بطّلع"
SAY_CHART = "وهيك شكل الرسم البياني بالصوت:"
SAY_FAIL = "ما قدرت أطّلع هالمرة، جرّب كمان مرة"
MAX_SIDE = 1600


def encode_frame(frame):
    """BGR frame -> JPEG bytes, at most MAX_SIDE pixels on the long side (enough to read slide text)."""
    h, w = frame.shape[:2]
    s = min(1.0, MAX_SIDE / max(h, w))
    if s < 1.0:
        frame = cv2.resize(frame, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 88])
    if not ok:
        raise RuntimeError("could not encode the camera frame")
    return buf.tobytes()


def clean_series(values, limit=24):
    out = []
    for v in values or []:
        try:
            f = float(v)
        except (TypeError, ValueError):
            continue
        if np.isfinite(f):
            out.append(f)
    return out[:limit]


class Looker:
    def __init__(self):
        self._client = None
        self.last_model = None

    def look(self, frame, mode="summary", wav_bytes=None, mime="audio/wav", history="", scene=None):
        """frame=None + scene=notes -> answer from what Basira already understood (faster, no image upload)."""
        from google.genai import types

        if self._client is None:
            self._client = gemini_client()
        scene_txt = ""
        if frame is None and scene:
            scene_txt = ("NO IMAGE this time: the student is still looking at the same thing you analysed a moment ago. "
                         "Your notes about it:\n" + scene + "\nAnswer from these notes; if they are not enough, set "
                         "need_image to true and say «لحظة، خليني أطّلع من جديد».")
        prompt = PROMPT.format(task=TASKS.get(mode, TASKS["summary"]), history=history, scene=scene_txt)
        contents = [] if frame is None else [types.Part.from_bytes(data=encode_frame(frame), mime_type="image/jpeg")]
        if wav_bytes:
            contents.append(types.Part.from_bytes(data=wav_bytes, mime_type=mime))
        contents.append(prompt)
        cfg = dict(response_mime_type="application/json", temperature=0.2)
        fast = types.GenerateContentConfig(**cfg, thinking_config=types.ThinkingConfig(thinking_budget=0))
        resp, model = generate(self._client, contents, fast, alt_config=types.GenerateContentConfig(**cfg))
        self.last_model = model
        out = parse_json(resp.text)
        if isinstance(out, list):
            out = next((o for o in out if isinstance(o, dict)), {})
        out["series"] = clean_series(out.get("series"))
        out.setdefault("speech", "")
        return out


def play_series(audio, series, wait_speech=True):
    """Auditory graph: one tone per data point, low = small value, high = large value."""
    if len(series) < 3:
        return

    def run():
        t0 = time.time()
        while wait_speech and audio.speaking() and time.time() - t0 < 30:
            time.sleep(0.05)
        lo, hi = min(series), max(series)
        span = (hi - lo) or 1.0
        for v in series:
            audio.beep(300 + (v - lo) / span * 900, 0.13, 0.35)
            time.sleep(0.17)
    threading.Thread(target=run, daemon=True).start()


def save_note(frame, result, mode):
    """Accessible lecture notes for the student (and teacher): every look, with its image, in one Markdown file."""
    logs = ROOT / "logs"
    logs.mkdir(exist_ok=True)
    stamp = time.strftime("%H%M%S")
    img_name = f"look-{time.strftime('%Y%m%d')}-{stamp}.jpg"
    cv2.imwrite(str(logs / img_name), frame)
    notes = logs / time.strftime("lecture-notes-%Y%m%d.md")
    lines = [f"## {time.strftime('%H:%M')} · {result.get('kind', '')} · {result.get('title', '')}".rstrip(" ·"),
             f"![{mode}]({img_name})", ""]
    if result.get("transcript"):
        lines.append(f"**Question:** {result['transcript']}")
    lines.append(f"**Basira:** {result.get('speech', '')}")
    if result.get("text"):
        lines += ["", "**Text on it:**", "", "> " + str(result["text"]).replace("\n", "\n> ")]
    if result.get("series"):
        lines.append(f"\n**Chart data (read by AI, approximate):** {', '.join(f'{v:g}' for v in result['series'])}")
    with open(notes, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n\n")
    return notes


def summary_line(result):
    return json.dumps({k: result.get(k) for k in ("kind", "title")}, ensure_ascii=False)
