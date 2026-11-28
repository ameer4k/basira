"""Is Basira ready to run with Wi-Fi OFF? (venue Wi-Fi is the #1 live-demo risk)

Usage: python tools/offline_check.py                 # check every diagram
       python tools/offline_check.py sample_circuit  # one diagram
       python tools/offline_check.py --fill          # (online) generate every missing sentence now
Checks that every fixed sentence Basira can say (names, descriptions, guidance, quiz, connections, tour)
is already in the speech cache, and that the hand model is downloaded. Only voice QUESTIONS (SPACE)
still need internet; everything else (touch, guide, keys 1-9, E, D, T, N, R, G) then works offline.
"""
import argparse
import asyncio
import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from audio import RATE, VOICE, tts_path  # noqa: E402
from common import MODELS, SHEETS, load_elements  # noqa: E402
from learn import Learning  # noqa: E402
from tracker import speech_texts  # noqa: E402


async def fill(texts, workers=4):
    import edge_tts

    sem = asyncio.Semaphore(workers)
    done = {"ok": 0, "fail": 0}

    async def one(t):
        async with sem:
            path = tts_path(t)
            tmp = path.with_suffix(".part")
            try:
                await edge_tts.Communicate(t, VOICE, rate=RATE).save(str(tmp))
                tmp.replace(path)
                done["ok"] += 1
            except Exception as e:  # noqa: BLE001
                done["fail"] += 1
                print("  [tts]", str(e)[:80])
    await asyncio.gather(*(one(t) for t in texts))
    return done


ap = argparse.ArgumentParser()
ap.add_argument("sheets", nargs="*")
ap.add_argument("--fill", action="store_true", help="generate missing sentences (needs internet)")
a = ap.parse_args()
names = a.sheets or sorted(p.name[:-len(".elements.json")] for p in SHEETS.glob("*.elements.json")
                           if not p.name.startswith("_") and "_ai." not in p.name)
all_ok = True
for name in names:
    data = load_elements(name)
    texts = list(dict.fromkeys(speech_texts(data) + Learning(types.SimpleNamespace(data=data)).speech_texts()))
    missing = [t for t in texts if not tts_path(t).exists()]
    if missing and a.fill:
        print(f"{name}: generating {len(missing)} sentences...")
        r = asyncio.run(fill(missing))
        print(f"  generated {r['ok']}, failed {r['fail']}")
        missing = [t for t in texts if not tts_path(t).exists()]
    mark = "OK " if not missing else "MISSING"
    print(f"[{mark}] {name}: {len(texts) - len(missing)}/{len(texts)} sentences cached")
    for t in missing[:5]:
        print("      e.g.", t[:70])
    all_ok &= not missing
hand = (MODELS / "hand_landmarker.task").exists()
print(f"[{'OK ' if hand else 'MISSING'}] hand model (models/hand_landmarker.task)"
      + ("" if hand else ": run tracker.py or camera_check.py once while online"))
all_ok &= hand
print()
if all_ok:
    print("READY FOR WI-FI OFF. Only voice questions (SPACE) need internet: use keys 1-9 / E / D / T / N / R / G.")
else:
    print("NOT READY: run  python tools/offline_check.py --fill  while online" if not a.fill else "Still missing items (see above).")
sys.exit(0 if all_ok else 1)
