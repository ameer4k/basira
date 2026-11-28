"""Ask Gemini to find every element of a diagram (labels + bounding boxes).

Usage:  python annotate.py heart            -> sheets/heart.elements.json + sheets/heart.review.png
        python annotate.py heart --review   -> only redraw review.png after you hand-edit the JSON
Always open review.png and fix wrong boxes in elements.json by hand (box_2d = [ymin,xmin,ymax,xmax], 0..1000).
"""
import argparse
import json

import cv2

import os

from common import gemini_client, parse_json, sheet_paths

PROMPT = """You annotate an educational diagram from the Palestinian school curriculum for a BLIND student
who will explore the PRINTED diagram with one finger while an AI voice guides them.

Identify every meaningful element a teacher would point at: parts, components, regions, labels,
axes, key points, arrows that carry meaning. 5 to 25 elements. No duplicates.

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
      "neighbors": ["ids of elements directly connected to or next to it"]
    }
  ]
}
box_2d is integers normalised 0..1000 relative to this image and must TIGHTLY cover the element
(include its text label only if the label sits on/next to it)."""


def clamp_box(b):
    b = [max(0, min(1000, int(round(v)))) for v in b]
    ymin, xmin, ymax, xmax = b
    return [min(ymin, ymax), min(xmin, xmax), max(ymin, ymax), max(xmin, xmax)]


def annotate(name):
    from google.genai import types

    p = sheet_paths(name)
    img_bytes = p["diagram"].read_bytes()
    client = gemini_client()
    resp = client.models.generate_content(
        model=os.environ.get("GEMINI_ANNOTATE_MODEL") or os.environ.get("GEMINI_MODEL", "gemini-3.5-flash"),
        contents=[types.Part.from_bytes(data=img_bytes, mime_type="image/png"), PROMPT],
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2),
    )
    data = parse_json(resp.text)
    seen = set()
    for i, el in enumerate(data["elements"]):
        el["box_2d"] = clamp_box(el["box_2d"])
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
