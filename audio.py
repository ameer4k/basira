"""Arabic TTS (edge-tts, cached) + proximity beeps, played via pygame.

Set BASIRA_AUDIO_DEVICE to an output device name (e.g. "CABLE Input (VB-Audio Virtual Cable)")
to send all sound into the WhatsApp call for the glasses. Run `python audio.py --list` to see names.
"""
import asyncio
import hashlib
import os
import queue
import sys
import threading
import time

import numpy as np

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

from common import CACHE  # noqa: E402

VOICE = os.environ.get("BASIRA_VOICE", "ar-JO-SanaNeural")  # Jordanian = closest to Palestinian
RATE = os.environ.get("BASIRA_RATE", "+5%")
SR = 44100
TTS_DIR = CACHE / "tts"
TTS_DIR.mkdir(exist_ok=True)


def tts_path(text):
    """Cache file for a sentence (same voice + rate -> same file). Used by tools/offline_check.py too."""
    h = hashlib.md5(f"{VOICE}|{RATE}|{text}".encode()).hexdigest()
    return TTS_DIR / f"{h}.mp3"


class Audio:
    def __init__(self, device=None):
        device = device or os.environ.get("BASIRA_AUDIO_DEVICE") or None
        pygame.mixer.pre_init(frequency=SR, size=-16, channels=2, buffer=512)
        if device:
            pygame.mixer.init(frequency=SR, size=-16, channels=2, buffer=512, devicename=device)
        else:
            pygame.mixer.init(frequency=SR, size=-16, channels=2, buffer=512)
        pygame.mixer.set_num_channels(16)
        self._loop = asyncio.new_event_loop()
        threading.Thread(target=self._loop.run_forever, daemon=True).start()
        self._q = queue.Queue()
        self._stop_flag = threading.Event()
        self._beeps = {}
        threading.Thread(target=self._worker, daemon=True).start()

    # ---------- TTS ----------
    def _path(self, text):
        return tts_path(text)

    async def _gen(self, text, path):
        import edge_tts

        tmp = path.with_suffix(".part")
        await edge_tts.Communicate(text, VOICE, rate=RATE).save(str(tmp))
        tmp.replace(path)

    def tts_file(self, text):
        path = self._path(text)
        if not path.exists():
            asyncio.run_coroutine_threadsafe(self._gen(text, path), self._loop).result(timeout=20)
        return path

    def prefetch(self, texts):
        def run():
            for t in texts:
                try:
                    self.tts_file(t)
                except Exception as e:  # noqa: BLE001
                    print("[tts prefetch]", e)
        threading.Thread(target=run, daemon=True).start()

    def say(self, text, interrupt=False):
        if not text:
            return
        if interrupt:
            self.stop()
        self._q.put(text)

    def stop(self):
        with self._q.mutex:
            self._q.queue.clear()
        self._stop_flag.set()
        pygame.mixer.music.stop()

    def speaking(self):
        return pygame.mixer.music.get_busy() or not self._q.empty()

    def _worker(self):
        while True:
            text = self._q.get()
            self._stop_flag.clear()
            try:
                path = self.tts_file(text)
                if self._stop_flag.is_set():
                    continue
                pygame.mixer.music.load(str(path))
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy() and not self._stop_flag.is_set():
                    time.sleep(0.02)
            except Exception as e:  # noqa: BLE001
                print("[tts]", e)

    # ---------- beeps ----------
    def beep(self, freq=880, dur=0.06, vol=0.35):
        key = (int(freq) // 20 * 20, round(dur, 2), round(vol, 2))
        snd = self._beeps.get(key)
        if snd is None:
            t = np.arange(int(SR * key[1])) / SR
            env = np.minimum(1, np.minimum(t, key[1] - t) / 0.005)
            wave = (np.sin(2 * np.pi * key[0] * t) * env * key[2] * 32767).astype(np.int16)
            snd = pygame.mixer.Sound(buffer=np.column_stack([wave, wave]).tobytes())
            self._beeps[key] = snd
        snd.play()

    def success(self):
        self.beep(1046, 0.09)
        threading.Timer(0.11, lambda: self.beep(1568, 0.14)).start()


if __name__ == "__main__":
    if "--list" in sys.argv:
        # These are the exact names --audio-device / BASIRA_AUDIO_DEVICE expect (SDL output devices).
        import pygame._sdl2.audio as sdl2_audio
        pygame.mixer.init()
        for name in sdl2_audio.get_audio_device_names(False):
            print(name)
        pygame.mixer.quit()
        sys.exit()
    a = Audio()
    a.say("أهلا، أنا بصيرة. حط إصبعك على الورقة وأنا بحكيلك شو تحته.")
    for i in range(8):
        a.beep(500 + i * 90)
        time.sleep(0.15)
    a.success()
    time.sleep(6)
