"""P2: verify the Gemini key and pick working models automatically (free tier). Saves choices to .env.

Picks the newest available text model ("flash", then "flash-lite") for live questions and the
newest "pro" model (else the same flash) for once-per-diagram labelling. Usage: python tools/check_gemini.py
"""
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from common import gemini_client, set_env_value  # noqa: E402

client = gemini_client(timeout_s=30, attempts=1)
SKIP = ("image", "tts", "audio", "live", "embed", "omni", "vision", "thinking")


def version(name):
    m = re.search(r"gemini-(\d+(?:\.\d+)?)", name)
    return float(m.group(1)) if m else 0.0


try:
    names = [m.name.replace("models/", "") for m in client.models.list()]
except Exception as e:  # noqa: BLE001
    print("Could not list models:", e)
    names = []
usable = [n for n in names if n.startswith("gemini") and not any(s in n for s in SKIP)]
flash = sorted([n for n in usable if "flash" in n and "lite" not in n], key=version, reverse=True)
lite = sorted([n for n in usable if "flash-lite" in n], key=version, reverse=True)
pro = sorted([n for n in usable if "pro" in n], key=version, reverse=True)
sys.stdout.reconfigure(line_buffering=True)
print(f"Key OK. {len(names)} models visible. Candidates -> flash: {flash[:4]} lite: {lite[:2]} pro: {pro[:2]}")


def try_model(m):
    t0 = time.time()
    r = client.models.generate_content(model=m, contents="Reply with one Arabic word meaning hello.")
    return time.time() - t0, (r.text or "").strip()[:40]


GONE = set()


def pick(cands, env_key):
    seen = []
    for m in cands:
        if not m or m in seen:
            continue
        seen.append(m)
        try:
            dt, txt = try_model(m)
            print(f"  [OK]   {m:28s} {dt:4.1f}s  -> {txt}")
            set_env_value(env_key, m)
            return m
        except Exception as e:  # noqa: BLE001
            if "404" in str(e):
                GONE.add(m)
            print(f"  [FAIL] {m:28s} {str(e)[:110]}")
    return None


print("\nFast model (voice questions):")
fast = pick(flash + lite, "GEMINI_MODEL")
print("\nAnnotation model (once per diagram, accuracy matters):")
ann = pick(pro[:3] + [fast], "GEMINI_ANNOTATE_MODEL")
# fallbacks: fast lite models first (separate free-tier quota, low latency), then other flash models
fallbacks = [m for m in lite[:2] + flash[:4] if m not in GONE and m != fast]
set_env_value("GEMINI_FALLBACKS", ",".join(fallbacks))
print(f"Fallbacks: {fallbacks}")
print(f"\nSaved to .env -> GEMINI_MODEL={fast}  GEMINI_ANNOTATE_MODEL={ann}")
print("GEMINI CHECK PASSED" if fast else "GEMINI CHECK FAILED")
sys.exit(0 if fast else 1)
