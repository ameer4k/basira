# Raised-line (tactile) copy in 15 minutes (P3)

Flat ink paper is Basira's honest weakness: the student explores by sound and position only. A raised-line copy lets
them **feel** the wires and the curve while Basira talks. Schools for the blind use swell paper; for today we make one by hand.

## Materials (any one works)
- **Low-temperature hot-glue gun** (best today: hard in ~1 minute)
- yarn / string + a glue stick or clear tape
- small textured stickers or bits of felt / sandpaper for component symbols (optional)
- 3D / puffy fabric paint looks best but needs **hours** to dry, so not for today

## Steps (sample_circuit)
1. Print `sheets/sample_circuit.sheet.png` at **100% / actual size**. Keep one flat copy as the backup.
2. Trace **only the lines**: the 8 wire segments, then the outlines of the battery, bulb, resistor and switch. Thin beads, not blobs.
3. Optional: a different texture per part (felt on the bulb, a sandpaper square on the battery) so parts feel different.
4. **Do not touch the 4 black corner squares** (markers) or the white border around them, or tracking breaks.
5. Let it cool fully (2 minutes) **before anyone touches it**: hot glue burns, and the tester is blindfolded.
6. Check: `python tools/camera_check.py --source <cam>` → 4 markers, `min_px ≥ 35`. Shiny glue can reflect a ceiling light;
   if markers flicker, tilt the page or the light a little.

For the graph sheet: trace the axes and the temperature curve. With graph sound (key G) the student feels the line and hears it rise.

## In the pitch
"Basira works on flat paper, and on raised-line copies like this one, which we made today with a glue gun for under a dollar.
Schools for the blind already print swell paper; Basira adds the voice."
