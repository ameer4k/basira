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

SYSTEM = """You are "Basira" (بصيرة), a warm, patient voice study assistant for a BLIND Palestinian student, who is
exploring a PRINTED diagram with one finger right now. (You also read slides, pages and charts for them; if they ask
what you can do or talk about something else, answer naturally.) Below is the diagram data: elements with ids, Arabic labels,
descriptions and positions (box_2d = [ymin,xmin,ymax,xmax], 0..1000, y grows downward, x grows to the right).

DIAGRAM:
{diagram}

{history}
You are in a live spoken conversation: be warm and personal like a friendly tutor, keep the conversation going
(use the recent turns above for follow-ups like «وشو يعني هاد؟»), and when useful end with one short offer or
question (e.g. «بدك أوصلك عليها؟», «بدك أختبرك؟»).

The student's finger is currently on: {current}.

You ALSO get an IMAGE: what is in front of the student RIGHT NOW (from their glasses or phone camera).
The prepared diagram above may or may not be what they are asking about. Decide from the question AND the image:
- If they ask about the prepared diagram or one of its parts, use the diagram data (intents find / explain_all /
  connections / quiz as below).
- If they hold up, point at or ask about ANYTHING ELSE in the image (another paper or drawing, a slide, a book page,
  a chart, a screen, an object), use intent "answer" and answer from the IMAGE, accurately: say what it is and
  explain or read what they ask, in up to 5 sentences. NEVER describe the prepared diagram when they are showing
  something else. If text or details are too small or blurred, say so and tell them how to move.
- If they don't say which one, answer about what is biggest and closest to the camera in the image.

Listen to the student's spoken question (Arabic, probably Palestinian dialect) and return ONLY JSON:
{{
  "transcript": "what the student said",
  "intent": "find" (wants to locate an element) | "explain_all" (wants the whole diagram explained) | "connections" (asks what a part is connected to / what is next to it, e.g. "شو موصول فيها؟" "وين بيروح هاد السلك؟") | "quiz" (wants to be tested, e.g. "اختبرني" "اسألني أسئلة") | "answer" (any other question or request) | "stop" (cancel guidance) | "ignore" (the audio is NOT the student talking to you: silence, noise, other people talking to each other, a lecture or TV in the background; then speech must be ""),
  "target_id": "element id when intent is find, or when intent is connections and the student names a part; else null",
  "speech": "your spoken reply"
}}
Rules for "speech": Palestinian Arabic dialect, at most 2 short sentences (explain_all may use 4),
simple words for a school student, never use visual words like "شوف" or "زي ما انت شايف";
use touch and position words (فوق، تحت، يمين، شمال، جنب). For find, reply with a short confirmation
like "تمام، رح أوصلك للبطارية، حرّك إصبعك مع الصوت". If the question is unrelated to the diagram,
still answer it briefly and helpfully as a tutor. Never invent facts: if you are not sure, say
"مش متأكد، الأحسن تسأل معلمك" instead of guessing."""


def find_mic(name):
    """Input device index whose name contains `name` (e.g. "Stereo Mix" = the glasses call audio), else None."""
    if not name:
        return None
    import sounddevice as sd

    cands = [(i, d) for i, d in enumerate(sd.query_devices())
             if d["max_input_channels"] > 0 and name.lower() in d["name"].lower()]
    if not cands:
        print(f"[mic] no input device matching '{name}', using the default microphone")
        return None
    cands.sort(key=lambda c: c[1]["hostapi"])  # MME first: it resamples, so any rate opens
    print(f"[mic] using '{cands[0][1]['name']}'")
    return cands[0][0]


class Brain:
    def __init__(self, elements, mic=None):
        self.elements = elements
        self._frames = []
        self._stream = None
        self._lock = threading.Lock()
        self._client = None
        self.mic = find_mic(mic)
        self._sr, self._ch = MIC_SR, 1

    # ---------- mic ----------
    def start_recording(self):
        import sounddevice as sd

        self._frames = []

        def cb(indata, frames, t, status):
            with self._lock:
                self._frames.append(indata.copy())

        try:
            self._sr, self._ch = MIC_SR, 1
            self._stream = sd.InputStream(device=self.mic, samplerate=MIC_SR, channels=1, dtype="int16", callback=cb)
        except Exception:  # noqa: BLE001  (some devices, e.g. Stereo Mix on WASAPI, only open at their own rate)
            info = sd.query_devices(self.mic, "input")
            self._sr = int(info["default_samplerate"])
            self._ch = max(1, min(2, int(info["max_input_channels"])))
            self._stream = sd.InputStream(device=self.mic, samplerate=self._sr, channels=self._ch, dtype="int16",
                                          callback=cb)
        self._stream.start()

    def stop_recording(self, start_offset=0.0):
        """Stop and return a WAV. start_offset (s) drops leading silence (always-listening mode)."""
        if self._stream is None:
            return None
        self._stream.stop()
        self._stream.close()
        self._stream = None
        with self._lock:
            if not self._frames:
                return None
            pcm = np.concatenate(self._frames)
        if start_offset > 0:
            pcm = pcm[int(start_offset * self._sr):]
        if pcm.ndim > 1 and pcm.shape[1] > 1:  # stereo device -> mono
            pcm = pcm.astype(np.int32).mean(axis=1).astype(np.int16)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(self._sr)
            w.writeframes(pcm.tobytes())
        return buf.getvalue()

    # ---------- reasoning ----------
    def level(self, seconds=0.25):
        """Loudness (RMS) of the last `seconds` of the recording: used to detect when the student stops talking."""
        with self._lock:
            if not self._frames:
                return 0.0
            need, chunks = int(self._sr * seconds), []
            for f in reversed(self._frames):
                chunks.append(f)
                need -= len(f)
                if need <= 0:
                    break
        a = np.concatenate(chunks[::-1]).astype(np.float32)
        return float(np.sqrt((a * a).mean())) if a.size else 0.0

    def ask(self, wav_bytes, current_id=None, mime="audio/wav", frame=None, history=""):
        from google.genai import types

        if self._client is None:
            self._client = gemini_client()
        cur = "nothing"
        if current_id:
            el = next((e for e in self.elements["elements"] if e["id"] == current_id), None)
            if el:
                cur = f'{el["id"]} ({el["label_ar"]})'
        prompt = SYSTEM.format(diagram=json.dumps(self.elements, ensure_ascii=False), current=cur, history=history)
        contents = [types.Part.from_bytes(data=wav_bytes, mime_type=mime), prompt]
        if frame is not None:  # what is in front of the student now, so questions about other things work too
            from look import encode_frame
            contents.insert(0, types.Part.from_bytes(data=encode_frame(frame), mime_type="image/jpeg"))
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
