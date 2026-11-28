"""P2 evidence: how accurate is Gemini at finding diagram parts? Compares AI boxes with the
hand-checked sample circuit (ground truth). Appends results to docs/eval_annotation.md.

Usage: python tools/eval_annotation.py
"""
import hashlib
import json
import os
import pathlib
import shutil
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.stdout.reconfigure(line_buffering=True)
sys.path.insert(0, str(ROOT))
import annotate  # noqa: E402
from common import load_elements, sheet_paths  # noqa: E402


def iou(a, b):
    ay0, ax0, ay1, ax1 = a
    by0, bx0, by1, bx1 = b
    iw = max(0, min(ax1, bx1) - max(ax0, bx0))
    ih = max(0, min(ay1, by1) - max(ay0, by0))
    inter = iw * ih
    union = (ay1 - ay0) * (ax1 - ax0) + (by1 - by0) * (bx1 - bx0) - inter
    return inter / union if union else 0.0


def contains_center(box, gt):
    cy, cx = (gt[0] + gt[2]) / 2, (gt[1] + gt[3]) / 2
    return box[0] <= cy <= box[2] and box[1] <= cx <= box[3]


src, dst = sheet_paths("sample_circuit"), sheet_paths("sample_circuit_ai")
if not src["elements"].exists():
    raise SystemExit("Run tools/make_sample.py first")
shutil.copy(src["diagram"], dst["diagram"])
shutil.copy(src["meta"], dst["meta"])
t0 = time.time()
annotate.annotate("sample_circuit_ai")
annotate.review("sample_circuit_ai")
dt = time.time() - t0

gt = load_elements("sample_circuit")["elements"]
ai = load_elements("sample_circuit_ai")["elements"]
rows, found = [], 0
for g in gt:
    best = max(ai, key=lambda a: iou(a["box_2d"], g["box_2d"]), default=None)
    best_iou = iou(best["box_2d"], g["box_2d"]) if best else 0
    ok = best is not None and (best_iou >= 0.3 or contains_center(best["box_2d"], g["box_2d"]))
    found += ok
    rows.append((g["label_en"], g["id"], best["label_ar"] if best else "-", best_iou, ok))

model = os.environ.get("GEMINI_ANNOTATE_MODEL") or os.environ.get("GEMINI_MODEL", "?")
prompt_v = hashlib.md5(annotate.PROMPT.encode()).hexdigest()[:6]
lines = [f"\n## {time.strftime('%Y-%m-%d %H:%M')} · model `{model}` · prompt `{prompt_v}` · {dt:.1f}s",
         f"Ground-truth parts found: **{found}/{len(gt)} ({100 * found / len(gt):.0f}%)**, AI returned {len(ai)} elements.",
         "", "| part (ground truth) | AI label (best match) | IoU | found |", "|---|---|---|---|"]
lines += [f"| {lab} (`{gid}`) | {ai_lab} | {i:.2f} | {'✓' if ok else '✗'} |" for lab, gid, ai_lab, i, ok in rows]
out = ROOT / "docs" / "eval_annotation.md"
if not out.exists():
    out.write_text("# Annotation accuracy log (P2)\nAI boxes vs. the hand-checked sample circuit. "
                   "'found' = IoU >= 0.3 or the AI box contains the part's centre.\n", encoding="utf-8")
with open(out, "a", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
print(f"\nReview image: {sheet_paths('sample_circuit_ai')['review']}")
print(json.dumps({"found": found, "total": len(gt)}))
