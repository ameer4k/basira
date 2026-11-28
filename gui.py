"""Basira control panel: the whole workflow in one window, no command line.

Start it with Basira.bat (Windows) or:  python gui.py
Tabs: 1 Setup & checks · 2 Diagrams (make sheet → AI labels → review → print) · 3 Run Basira · 4 Evidence
Every action runs the same tested scripts in the background and streams their output to the log below.
"""
import base64
import json
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

import cv2

from common import CACHE, ROOT, SHEETS, set_env_value, sheet_paths

PY = sys.executable.replace("pythonw.exe", "python.exe")
IS_WIN = sys.platform == "win32"


def open_path(path):
    """Open a file with the default app (image viewer, Notepad, ...)."""
    path = str(path)
    if IS_WIN:
        os.startfile(path)  # noqa: S606
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


def list_sheets():
    return sorted(p.name[:-len(".sheet.json")] for p in SHEETS.glob("*.sheet.json")
                  if not p.name.startswith("_") and not p.name.endswith("_ai.sheet.json") and (SHEETS / p.name.replace(".sheet.json", ".elements.json")).exists())


def audio_devices():
    try:
        out = subprocess.run([PY, "audio.py", "--list"], cwd=ROOT, capture_output=True, text=True, timeout=20,
                             encoding="utf-8", errors="replace")
        return [ln.strip() for ln in out.stdout.splitlines() if ln.strip()]
    except Exception:  # noqa: BLE001
        return []


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Basira · بصيرة: control panel")
        self.geometry("1100x760")
        self.minsize(900, 640)
        self.q = queue.Queue()
        self.procs = {}
        self.preview_img = None
        style = ttk.Style(self)
        try:
            style.theme_use("vista" if IS_WIN else "clam")
        except tk.TclError:
            pass
        style.configure("Big.TButton", font=("Segoe UI", 12, "bold"), padding=10)
        style.configure("H.TLabel", font=("Segoe UI", 13, "bold"))

        top = ttk.Frame(self, padding=(10, 8))
        top.pack(fill="x")
        ttk.Label(top, text="Basira · بصيرة", font=("Segoe UI", 18, "bold")).pack(side="left")
        ttk.Label(top, text="   AI that lets blind students explore science diagrams by touch",
                  font=("Segoe UI", 10)).pack(side="left")
        self.status = ttk.Label(top, text="", foreground="#0a6")
        self.status.pack(side="right")

        pan = ttk.PanedWindow(self, orient="vertical")
        pan.pack(fill="both", expand=True, padx=8, pady=4)
        self.nb = ttk.Notebook(pan)
        pan.add(self.nb, weight=4)
        logf = ttk.Frame(pan)
        pan.add(logf, weight=2)
        self.log = tk.Text(logf, height=10, wrap="word", font=("Consolas", 9), bg="#111", fg="#ddd")
        sb = ttk.Scrollbar(logf, command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        self.log.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self.build_setup()
        self.build_diagrams()
        self.build_run()
        self.build_evidence()
        self.refresh_status()
        self.after(100, self.pump)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # ------------------------------------------------------------------ infra
    def write(self, text):
        self.log.insert("end", text)
        self.log.see("end")

    def pump(self):
        try:
            while True:
                item = self.q.get_nowait()
                if callable(item):
                    item()
                else:
                    self.write(item)
        except queue.Empty:
            pass
        self.after(100, self.pump)

    def run(self, name, args, done=None, keep=False):
        """Run `python <args>` in the repo folder; stream output to the log; call done(returncode) on the UI thread."""
        if name in self.procs and self.procs[name].poll() is None:
            messagebox.showinfo("Basira", f"'{name}' is already running.")
            return
        self.q.put(f"\n▶ {name}: python {' '.join(args)}\n")
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
        kw = {"creationflags": 0x08000000} if IS_WIN else {}  # CREATE_NO_WINDOW: no empty console windows
        p = subprocess.Popen([PY] + args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                             text=True, encoding="utf-8", errors="replace", bufsize=1, **kw)
        self.procs[name] = p

        def reader():
            for line in p.stdout:
                if "AIza" not in line:
                    self.q.put(line)
            rc = p.wait()
            self.q.put(f"■ {name} finished (exit {rc})\n")
            if done:
                self.q.put(lambda: done(rc))
        threading.Thread(target=reader, daemon=True).start()

    def stop(self, name):
        p = self.procs.get(name)
        if p and p.poll() is None:
            p.terminate()
            self.write(f"■ {name} stopped\n")

    def on_close(self):
        for p in self.procs.values():
            if p.poll() is None:
                p.terminate()
        self.destroy()

    def refresh_status(self):
        key = os.environ.get("GEMINI_API_KEY")
        env = ROOT / ".env"
        if not key and env.exists():
            key = any(ln.startswith("GEMINI_API_KEY=") for ln in env.read_text(encoding="utf-8-sig").splitlines())
        model = ""
        if env.exists():
            for ln in env.read_text(encoding="utf-8-sig").splitlines():
                if ln.startswith("GEMINI_MODEL="):
                    model = ln.split("=", 1)[1]
        self.key_lbl.configure(text=("✓ Gemini key saved" + (f"  ·  model: {model}" if model else ""))
                               if key else "✗ No Gemini key yet", foreground="#0a6" if key else "#c00")
        sheets = list_sheets()
        self.status.configure(text=f"{len(sheets)} diagram(s) ready")
        for combo in (self.sheet_combo, self.run_sheet):
            combo["values"] = sheets
            if sheets and combo.get() not in sheets:
                combo.set(sheets[0])

    # ------------------------------------------------------------------ tab 1
    def build_setup(self):
        f = ttk.Frame(self.nb, padding=14)
        self.nb.add(f, text="  1 · Setup & checks  ")
        ttk.Label(f, text="Gemini API key (free tier: aistudio.google.com/apikey)", style="H.TLabel").grid(
            row=0, column=0, columnspan=3, sticky="w")
        self.key_lbl = ttk.Label(f, text="")
        self.key_lbl.grid(row=1, column=0, columnspan=3, sticky="w", pady=(2, 8))
        ttk.Button(f, text="Paste / change key…", command=self.set_key).grid(row=2, column=0, sticky="w")
        ttk.Button(f, text="Check key & pick models", command=lambda: self.run(
            "check_gemini", ["tools/check_gemini.py"], done=lambda rc: self.refresh_status())).grid(
            row=2, column=1, sticky="w", padx=8)

        ttk.Label(f, text="Laptop checks", style="H.TLabel").grid(row=3, column=0, columnspan=3, sticky="w",
                                                                  pady=(20, 4))
        ttk.Button(f, text="Self-test (page tracking maths)", command=lambda: self.run(
            "selftest", ["selftest.py"])).grid(row=4, column=0, sticky="w")
        ttk.Button(f, text="Smoke test (hand model · voice · camera · session)", command=lambda: self.run(
            "smoke", ["tools/smoke_test.py", "--camera", self.cam.get().split()[0] if self.cam.get()[0].isdigit()
                      else "0"])).grid(row=4, column=1, sticky="w", padx=8)
        ttk.Button(f, text="List cameras", command=lambda: self.run(
            "cameras", ["tools/camera_check.py", "--list"])).grid(row=5, column=0, sticky="w", pady=6)
        ttk.Button(f, text="Hear Basira's voice", command=lambda: self.run(
            "voice", ["audio.py"])).grid(row=5, column=1, sticky="w", padx=8, pady=6)
        ttk.Button(f, text="Learning-mode test (quiz · tour · graph sound)", command=lambda: self.run(
            "learn_test", ["tools/learn_test.py"])).grid(row=6, column=0, sticky="w")
        ttk.Button(f, text="Wi-Fi-off check (+ cache all speech while online)", command=lambda: self.run(
            "offline_check", ["tools/offline_check.py", "--fill"])).grid(row=6, column=1, sticky="w", padx=8)
        ttk.Label(f, text="Everything prints to the log below. Green ✓ = ready.", foreground="#666").grid(
            row=7, column=0, columnspan=3, sticky="w", pady=(18, 0))

    def set_key(self):
        k = simpledialog.askstring("Gemini key", "Paste your Gemini API key (it stays in .env on this laptop):",
                                   show="•", parent=self)
        if not k:
            return
        k = k.strip()
        if len(k) < 30 or " " in k:
            messagebox.showerror("Basira", "That doesn't look like an API key.")
            return
        set_env_value("GEMINI_API_KEY", k)
        self.refresh_status()
        self.run("check_gemini", ["tools/check_gemini.py"], done=lambda rc: self.refresh_status())

    # ------------------------------------------------------------------ tab 2
    def build_diagrams(self):
        f = ttk.Frame(self.nb, padding=14)
        self.nb.add(f, text="  2 · Diagrams  ")
        left = ttk.Frame(f)
        left.pack(side="left", fill="y")
        ttk.Label(left, text="Make a new diagram", style="H.TLabel").pack(anchor="w")
        ttk.Button(left, text="➊ Choose image + AI labels…", style="Big.TButton",
                   command=self.new_diagram).pack(fill="x", pady=(4, 2))
        ttk.Label(left, text="Photo/scan of a textbook diagram → printable\nsheet → Gemini finds every part (≈30 s)",
                  foreground="#666").pack(anchor="w")
        ttk.Button(left, text="Sample: electric circuit", command=lambda: self.run(
            "sample", ["tools/make_sample.py"], done=lambda rc: self.after_new("sample_circuit"))).pack(
            fill="x", pady=(10, 2))
        ttk.Button(left, text="Sample: line graph", command=lambda: self.run(
            "sample", ["tools/make_sample_graph.py"], done=lambda rc: self.after_new("sample_graph"))).pack(fill="x")

        ttk.Label(left, text="Selected diagram", style="H.TLabel").pack(anchor="w", pady=(22, 4))
        self.sheet_combo = ttk.Combobox(left, state="readonly", width=28)
        self.sheet_combo.pack(fill="x")
        self.sheet_combo.bind("<<ComboboxSelected>>", lambda e: self.show_review())
        for text, cmd in [("➋ Review AI labels (picture)", self.show_review),
                          ("✎ Edit labels / descriptions", self.edit_elements),
                          ("↻ Redraw review after editing", self.redraw_review),
                          ("↺ Re-run AI labelling", self.relabel),
                          ("➌ Open sheet to PRINT (A4, 100%)", self.print_sheet)]:
            ttk.Button(left, text=text, command=cmd).pack(fill="x", pady=2)
        ttk.Label(left, text="Teacher check: every box should sit on its part,\n"
                             "and every Arabic name should be right.", foreground="#666").pack(anchor="w", pady=8)

        self.preview = ttk.Label(f, text="Review image appears here", anchor="center")
        self.preview.pack(side="left", fill="both", expand=True, padx=(14, 0))
        self._resize_job = None
        self.preview.bind("<Configure>", lambda e: self._debounced_preview())
        self.elems = ttk.Treeview(f, columns=("ar",), show="tree headings", height=20)
        self.elems.heading("#0", text="part")
        self.elems.heading("ar", text="الاسم")
        self.elems.column("#0", width=150)
        self.elems.column("ar", width=150, anchor="e")
        self.elems.pack(side="right", fill="y")

    def _debounced_preview(self):
        if self._resize_job:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(300, self.show_review)

    def new_diagram(self):
        path = filedialog.askopenfilename(title="Diagram image", filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp")])
        if not path:
            return
        name = simpledialog.askstring("Name", "Short English name for this diagram (e.g. heart, cell, circuit2):",
                                      parent=self)
        if not name:
            return
        name = "".join(c for c in name.strip().lower().replace(" ", "_") if c.isalnum() or c == "_")
        self.run("make_sheet", ["make_sheet.py", path, "--name", name],
                 done=lambda rc: rc == 0 and self.run("annotate", ["annotate.py", name],
                                                      done=lambda rc2: self.after_new(name)))

    def after_new(self, name):
        self.refresh_status()
        if name in list_sheets():
            self.sheet_combo.set(name)
            self.run_sheet.set(name)
            if not sheet_paths(name)["review"].exists():
                self.redraw_review()
            else:
                self.show_review()

    def current(self):
        s = self.sheet_combo.get()
        if not s:
            messagebox.showinfo("Basira", "Make or choose a diagram first.")
        return s

    def show_review(self):
        s = self.sheet_combo.get()
        if not s:
            return
        p = sheet_paths(s)
        img = cv2.imread(str(p["review"] if p["review"].exists() else p["diagram"]))
        if img is not None:
            w = max(300, self.preview.winfo_width() or 600)
            h = max(300, self.preview.winfo_height() or 450)
            sc = min(w / img.shape[1], h / img.shape[0])
            img = cv2.resize(img, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
            ok, buf = cv2.imencode(".png", img)
            self.preview_img = tk.PhotoImage(data=base64.b64encode(buf.tobytes()))
            self.preview.configure(image=self.preview_img, text="")
        self.elems.delete(*self.elems.get_children())
        try:
            data = json.loads(p["elements"].read_text(encoding="utf-8"))
            for i, e in enumerate(data["elements"], 1):
                self.elems.insert("", "end", text=f"{i}. {e.get('label_en', e['id'])}", values=(e["label_ar"],))
        except Exception:  # noqa: BLE001
            pass

    def edit_elements(self):
        s = self.current()
        if s:
            open_path(sheet_paths(s)["elements"])
            self.write("Edit the JSON (label_ar, description_ar, box_2d = [ymin,xmin,ymax,xmax] 0..1000), save, "
                       "then press 'Redraw review'.\n")

    def redraw_review(self):
        s = self.current()
        if s:
            self.run("review", ["annotate.py", s, "--review"], done=lambda rc: self.show_review())

    def relabel(self):
        s = self.current()
        if s and messagebox.askyesno("Basira", f"Replace the labels of '{s}' with a fresh AI labelling?"):
            self.run("annotate", ["annotate.py", s], done=lambda rc: self.show_review())

    def print_sheet(self):
        s = self.current()
        if s:
            open_path(sheet_paths(s)["sheet_png"])
            self.write("Print at 100% / Actual size on A4 (NOT 'fit to page').\n")

    # ------------------------------------------------------------------ tab 3
    def build_run(self):
        f = ttk.Frame(self.nb, padding=14)
        self.nb.add(f, text="  3 · Run Basira  ")
        g = ttk.Frame(f)
        g.pack(anchor="w")
        ttk.Label(g, text="Diagram").grid(row=0, column=0, sticky="w")
        self.run_sheet = ttk.Combobox(g, state="readonly", width=30)
        self.run_sheet.grid(row=0, column=1, sticky="w", padx=8, pady=4)
        ttk.Label(g, text="Camera").grid(row=1, column=0, sticky="w")
        ip_file = CACHE / "phone_ip.txt"
        ip = ip_file.read_text().strip() if ip_file.exists() else "PHONE_IP"
        self.cam = ttk.Combobox(g, width=44, values=[
            "0  laptop webcam", f"droid:{ip}  phone over Wi-Fi (DroidCam app: edit the IP)",
            "1  phone via DroidCam PC client / USB (or Iriun)", "2  other camera", "screen  glasses (WhatsApp call)"])
        self.cam.set("0  laptop webcam")
        self.cam.grid(row=1, column=1, sticky="w", padx=8, pady=4)
        ttk.Button(g, text="Pick call area (glasses)…", command=lambda: self.run(
            "pick_region", ["tools/pick_region.py"], keep=True)).grid(row=1, column=2, sticky="w")
        ttk.Label(g, text="Voice output").grid(row=2, column=0, sticky="w")
        self.dev = ttk.Combobox(g, width=30, values=["default speakers"])
        self.dev.set("default speakers")
        self.dev.grid(row=2, column=1, sticky="w", padx=8, pady=4)
        ttk.Button(g, text="Load devices", command=lambda: self.dev.configure(
            values=["default speakers"] + audio_devices())).grid(row=2, column=2, sticky="w")
        ttk.Label(g, text="Name delay (s)").grid(row=3, column=0, sticky="w")
        self.delay = tk.DoubleVar(value=0.25)
        ttk.Scale(g, from_=0.1, to=1.0, variable=self.delay, length=220).grid(row=3, column=1, sticky="w", padx=8)
        ttk.Label(g, textvariable=self._fmt(self.delay, "{:.2f} s")).grid(row=3, column=2, sticky="w")
        ttk.Label(g, text="Explain after (s)").grid(row=4, column=0, sticky="w")
        self.dwell = tk.DoubleVar(value=2.5)
        ttk.Scale(g, from_=1.0, to=5.0, variable=self.dwell, length=220).grid(row=4, column=1, sticky="w", padx=8)
        ttk.Label(g, textvariable=self._fmt(self.dwell, "{:.1f} s")).grid(row=4, column=2, sticky="w")

        b = ttk.Frame(f)
        b.pack(anchor="w", pady=14)
        ttk.Button(b, text="▶  START BASIRA", style="Big.TButton", command=self.start_tracker).pack(side="left")
        ttk.Button(b, text="■  Stop", command=lambda: self.stop("basira")).pack(side="left", padx=10)
        ttk.Button(b, text="Camera check", command=self.camera_check).pack(side="left")
        keys = ("In the Basira video window:   SPACE ask a question (press again to send) · E explain the whole diagram "
                "· D describe the part under the finger · 1-9 guide to part N · S stop · M mute beeps "
                "· V record demo video · P screenshot · Q quit\n"
                "Learning modes:   T quiz (Basira asks, the student answers by touch) · N what is this part connected to? "
                "· R guided tour (circuits: along the current) · G graph sound (pitch follows the curve)")
        ttk.Label(f, text=keys, wraplength=900, foreground="#444").pack(anchor="w")
        ttk.Label(f, text="Tips: print at 100%, keep all 4 corner squares visible, good light, one finger on the page.",
                  foreground="#666").pack(anchor="w", pady=(8, 0))

    def _fmt(self, var, pattern):
        out = tk.StringVar(value=pattern.format(var.get()))
        var.trace_add("write", lambda *a: out.set(pattern.format(var.get())))
        return out

    def source(self):
        return self.cam.get().split()[0] if self.cam.get() else "0"

    def start_tracker(self):
        s = self.run_sheet.get()
        if not s:
            messagebox.showinfo("Basira", "Make or choose a diagram first (tab 2).")
            return
        src = self.source()
        if not self.phone_ok(src):
            return
        if src == "screen" and not (CACHE / "region.txt").exists():
            messagebox.showinfo("Basira", "First press 'Pick call area (glasses)…' and drag over the call video.")
            return
        args = ["tracker.py", "--sheet", s, "--source", src,
                "--announce-delay", f"{self.delay.get():.2f}", "--dwell", f"{self.dwell.get():.1f}"]
        if self.dev.get() and self.dev.get() != "default speakers":
            args += ["--audio-device", self.dev.get()]
        self.run("basira", args, keep=True)

    def phone_ok(self, src):
        """droid:IP: make sure a real IP was typed, and remember it for next time."""
        if not src.lower().startswith("droid:"):
            return True
        ip = src.split(":", 1)[1]
        if not ip or "PHONE_IP" in ip:
            messagebox.showinfo("Basira", "Open the DroidCam app on the phone and type its 'WiFi IP' in the Camera box,\n"
                                "e.g.  droid:192.168.1.23   (phone and laptop on the same Wi-Fi or hotspot).")
            return False
        (CACHE / "phone_ip.txt").write_text(ip)
        return True

    def camera_check(self):
        src = self.source()
        if not self.phone_ok(src):
            return
        if src == "screen":
            self.run("screen_check", ["tools/screen_check.py", "--live"], keep=True)
        else:
            self.run("camera_check", ["tools/camera_check.py", "--source", src], keep=True)

    # ------------------------------------------------------------------ tab 4
    def build_evidence(self):
        f = ttk.Frame(self.nb, padding=14)
        self.nb.add(f, text="  4 · Evidence  ")
        ttk.Label(f, text="Numbers for the pitch (all measured, nothing invented)", style="H.TLabel").pack(anchor="w")
        for text, args in [("Peer-test report (time to find a part, success rate)", ["tools/report.py"]),
                           ("AI labelling accuracy test (≈30 s)", ["tools/eval_annotation.py"]),
                           ("Voice-question test (10 spoken questions, ≈1 min)", ["tools/eval_brain.py"])]:
            ttk.Button(f, text=text, command=lambda a=args, t=text: self.run(t.split(" (")[0], a)).pack(
                anchor="w", pady=3, fill="x")
        ttk.Label(f, text="Documents", style="H.TLabel").pack(anchor="w", pady=(18, 4))
        row = ttk.Frame(f)
        row.pack(anchor="w")
        for name in ["EVIDENCE.md", "PROMPT_LOG.md", "PITCH_NOTES.md", "AI_ETHICS.md", "VALIDATION_KIT.md",
                     "JUDGING.md"]:
            ttk.Button(row, text=name, command=lambda n=name: open_path(ROOT / "docs" / n)).pack(side="left", padx=2)
        ttk.Button(f, text="Open recordings folder (demo videos, screenshots)",
                   command=lambda: open_path(ROOT / "recordings")).pack(anchor="w", pady=(14, 0))


if __name__ == "__main__":
    (ROOT / "recordings").mkdir(exist_ok=True)
    App().mainloop()
