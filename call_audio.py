"""Glasses-call audio routing without echo (Windows).

Setup (glasses mode): WhatsApp's microphone = "Stereo Mix" (everything the laptop plays), so Basira's voice reaches the
glasses. Basira's own microphone = Stereo Mix too, so it hears the student through the glasses microphone.
Echo problem: if the laptop also plays the call audio, the student's own voice goes back into the call.
Fix: Basira keeps the call's audio session (browser / WhatsApp app) MUTED on the laptop, and un-mutes it only while it
is listening to a question. Basira's voice is a different process, so it is never muted.
Needs pycaw (Windows only). Without it, everything else still works and this does nothing.
"""
import sys

CALL_APPS = ("opera", "chrome", "msedge", "firefox", "brave", "whatsapp")


class CallDucker:
    def __init__(self, enabled=True, apps=CALL_APPS):
        self.ok = False
        self.apps = apps
        if not enabled or sys.platform != "win32":
            return
        try:
            from pycaw.pycaw import AudioUtilities  # noqa: F401
            self.ok = True
        except Exception as e:  # noqa: BLE001
            print("[call audio] pycaw not available, echo control off:", e)

    def _sessions(self):
        from pycaw.pycaw import AudioUtilities

        for s in AudioUtilities.GetAllSessions():
            try:
                name = s.Process.name().lower() if s.Process else ""
            except Exception:  # noqa: BLE001
                name = ""
            if name and name.startswith(self.apps):
                yield name, s

    def call_muted(self, muted):
        """Mute (True) or un-mute (False) the call's sound on the laptop. Returns the app names touched."""
        if not self.ok:
            return []
        touched = []
        try:
            for name, s in self._sessions():
                s.SimpleAudioVolume.SetMute(1 if muted else 0, None)
                touched.append(name)
        except Exception as e:  # noqa: BLE001
            print("[call audio]", e)
        return sorted(set(touched))
