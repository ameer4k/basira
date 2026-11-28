"""Push-to-talk voice questions -> one Gemini call (speech-to-intent-to-answer).

Returns {"transcript","intent":"find|explain_all|answer|stop","target_id","speech"}.
"""
import io
import json
import threading
import wave

import numpy as np

from common import generate, gemini_client, parse_json

MIC_SR = 16000

SYSTEM = """You are "Basira" (بصيرة), a warm, patient tutor for a BLIND Palestinian school student who is
exploring a PRINTED diagram with one finger. Below is the diagram data: elements with ids, Arabic labels,
descriptions and positions (box_2d = [ymin,xmin,ymax,xmax], 0..1000, y grows downward, x grows to the right).

DIAGRAM:
{diagram}

The student's finger is currently on: {current}.

Listen to the student's spoken question (Arabic, probably Palestinian dialect) and return ONLY JSON:
{{
  "transcript": "what the student said",
  "intent": "find" (wants to locate an element) | "explain_all" (wants the whole diagram explained) | "connections" (asks what a part is connected to / what is next to it, e.g. "شو موصول فيها؟" "وين بيروح هاد السلك؟") | "quiz" (wants to be tested, e.g. "اختبرني" "اسألني أسئلة") | "answer" (any other question) | "stop" (cancel guidance),
  "target_id": "element id when intent is find, or when intent is connections and the student names a part; else null",
  "speech": "your spoken reply"
}}
Rules for "speech": Palestinian Arabic dialect, at most 2 short sentences (explain_all may use 4),
simple words for a school student, never use visual words like "شوف" or "زي ما انت شايف";
use touch and position words (فوق، تحت، يمين، شمال، جنب). For find, reply with a short confirmation
like "تمام، رح أوصلك للبطارية، حرّك إصبعك مع الصوت". If the question is unrelated to the diagram,
still answer it briefly and helpfully as a tutor. Never invent facts: if you are not sure, say
"مش متأكد، الأحسن تسأل معلمك" instead of guessing."""


class Brain:
    def __init__(self, elements):
        self.elements = elements
        self._frames = []
        self._stream = None
        self._lock = threading.Lock()
        self._client = None

    # ---------- mic ----------
    def start_recording(self):
        import sounddevice as sd

        self._frames = []

        def cb(indata, frames, t, status):
            with self._lock:
                self._frames.append(indata.copy())

        self._stream = sd.InputStream(samplerate=MIC_SR, channels=1, dtype="int16", callback=cb)
        self._stream.start()

    def stop_recording(self):
        if self._stream is None:
            return None
        self._stream.stop()
        self._stream.close()
        self._stream = None
        with self._lock:
            if not self._frames:
                return None
            pcm = np.concatenate(self._frames)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(MIC_SR)
            w.writeframes(pcm.tobytes())
        return buf.getvalue()

    # ---------- reasoning ----------
    def ask(self, wav_bytes, current_id=None, mime="audio/wav"):
        from google.genai import types

        if self._client is None:
            self._client = gemini_client()
        cur = "nothing"
        if current_id:
            el = next((e for e in self.elements["elements"] if e["id"] == current_id), None)
            if el:
                cur = f'{el["id"]} ({el["label_ar"]})'
        prompt = SYSTEM.format(diagram=json.dumps(self.elements, ensure_ascii=False), current=cur)
        contents = [types.Part.from_bytes(data=wav_bytes, mime_type=mime), prompt]
        cfg = dict(response_mime_type="application/json", temperature=0.3)
        fast_cfg = types.GenerateContentConfig(**cfg, thinking_config=types.ThinkingConfig(thinking_budget=0))
        resp, model = generate(self._client, contents, fast_cfg, alt_config=types.GenerateContentConfig(**cfg))
        self.last_model = model
        out = parse_json(resp.text)
        if isinstance(out, list):  # some lite models wrap the object in a list
            out = next((o for o in out if isinstance(o, dict)), {})
        ids = {e["id"] for e in self.elements["elements"]}
        if out.get("target_id") not in ids:
            out["target_id"] = None
            if out.get("intent") == "find":
                out["intent"] = "answer"
        return out
