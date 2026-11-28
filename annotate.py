"""Ask Gemini to find every element of a diagram (labels + bounding boxes).

Usage:  python annotate.py heart            -> sheets/heart.elements.json + sheets/heart.review.png
        python annotate.py heart --review   -> only redraw review.png after you hand-edit the JSON
Always open review.png and fix wrong boxes in elements.json by hand (box_2d = [ymin,xmin,ymax,xmax], 0..1000).
"""
import argparse
import json

import cv2
import numpy as np

from common import generate, gemini_client, parse_json, sheet_paths

PROMPT = """You annotate an educational diagram from the Palestinian school curriculum for a BLIND student
who will explore the PRINTED diagram with one finger while an AI voice guides them.

Identify every meaningful element a teacher would point at, at FINE granularity, because the student explores
by touch and needs to know what is under the finger everywhere on the drawing:
- every component or organ/part, AND its important sub-parts (e.g. the positive and negative terminals of a
  battery, the chambers of the heart, the axes and key points of a graph);
- every connecting line, wire segment, vessel or arrow between two parts as its OWN element
  (one element per straight segment, named after what it connects);
- text labels belong to the part they name (do not create separate elements for label text).
8 to 30 elements. No duplicates, no element covering the whole image.

Return ONLY JSON with this exact shape:
{
  "title_ar": "short Arabic title",
  "summary_ar": "3-5 short sentences in simple Palestinian Arabic explaining the whole diagram, describing the layout spatially (what is at the top, bottom, left, right) without visual words like 'look' or 'you can see'",
  "elements": [
    {
      "id": "short_snake_case_english_id",
      "label_ar": "Arabic name as a teacher would say it",
      "label_en": "English name",
      "box_2d": [ymin, xmin, ymax, xmax],
      "description_ar": "1-2 short sentences in simple Palestinian Arabic: what it is and its role",
      "neighbors": ["ids of elements directly connected to or next to it"],
      "line": [[x, y], [x, y], ...]   // ONLY for diagonal or curved lines/curves/arrows: 2-12 points along it, x,y in 0..1000; omit otherwise
    }
  ]
}
box_2d is integers normalised 0..1000 relative to this image and must TIGHTLY cover the element
(include its text label only if the label sits on/next to it)."""


MIN_SIZE = 40  # a fingertip is ~1.5 cm: thin wires/lines get a touchable box (units of 0..1000)


def clamp_box(b):
    b = [max(0, min(1000, int(round(v)))) for v in b]
    ymin, xmin, ymax, xmax = b
    ymin, ymax = min(ymin, ymax), max(ymin, ymax)
    xmin, xmax = min(xmin, xmax), max(xmin, xmax)
    if ymax - ymin < MIN_SIZE:
        c = (ymin + ymax) / 2
        ymin, ymax = max(0, int(c - MIN_SIZE / 2)), min(1000, int(c + MIN_SIZE / 2))
    if xmax - xmin < MIN_SIZE:
        c = (xmin + xmax) / 2
        xmin, xmax = max(0, int(c - MIN_SIZE / 2)), min(1000, int(c + MIN_SIZE / 2))
    return [ymin, xmin, ymax, xmax]


def annotate(name):
    from google.genai import types

    p = sheet_paths(name)
    img_bytes = p["diagram"].read_bytes()
    client = gemini_client()
    resp, model = generate(
        client,
        contents=[types.Part.from_bytes(data=img_bytes, mime_type="image/png"), PROMPT],
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2),
        kind="annotate",
    )
    print(f"[annotate] model: {model}")
    data = parse_json(resp.text)
    seen = set()
    for i, el in enumerate(data["elements"]):
        el["box_2d"] = clamp_box(el["box_2d"])
        if el.get("line") and not (isinstance(el["line"], list) and len(el["line"]) >= 2):
            el.pop("line")
        if not el.get("id") or el["id"] in seen:
            el["id"] = f"el_{i}"
        seen.add(el["id"])
        el.setdefault("neighbors", [])
    with open(p["elements"], "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"{len(data['elements'])} elements -> {p['elements']}")


def review(name):
    p = sheet_paths(name)
    img = cv2.imread(str(p["diagram"]))
    h, w = img.shape[:2]
    data = json.load(open(p["elements"], encoding="utf-8"))
    for i, el in enumerate(data["elements"]):
        ymin, xmin, ymax, xmax = el["box_2d"]
        p1 = (int(xmin / 1000 * w), int(ymin / 1000 * h))
        p2 = (int(xmax / 1000 * w), int(ymax / 1000 * h))
        if el.get("line"):
            pts = np.int32([[x / 1000 * w, y / 1000 * h] for x, y in el["line"]])
            cv2.polylines(img, [pts], False, (0, 0, 255), 5)
        else:
            cv2.rectangle(img, p1, p2, (0, 0, 255), 3)
        cv2.putText(img, f"{i + 1}:{el.get('label_en', el['id'])}", (p1[0] + 4, p1[1] + 28),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 200), 2)
    cv2.imwrite(str(p["review"]), img)
    print(f"Check this image: {p['review']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--review", action="store_true", help="only redraw review.png")
    a = ap.parse_args()
    if not a.review:
        annotate(a.name)
    review(a.name)
