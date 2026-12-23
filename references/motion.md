# Camera moves and kinetic type

Use [zoom.py](../scripts/zoom.py) to animate a clean cut before any screen-fixed subtitles. Its optional [graphics module](../scripts/graphics.py) can draw the whole title pass or a few accents for a later [ASS pass](caption-tools.md). Avoid doubling the same words.

## Prepare the shot

Use an upright, square-pixel, constant-rate Rec.709 SDR source with the output aspect ratio and synchronized audio. Bake in rotation, tone-map HDR and conform variable frame rates first. Keep detail for the tightest crop. For a 1.35× close-up delivered at 1080 × 1920, aim for a source at least 1458 × 2592. With less detail, use a gentler move and check skin, edges and signs.

Use Python with NumPy and OpenCV, plus FFmpeg on PATH. Include Pillow 10 or newer for graphics. Set SKILL to the installed skill folder. Use a new output name.

## Time the camera

In moves.json, each key gives seconds on the edited timeline, zoom, horizontal and vertical pivot fractions and easing toward the next key. Use strictly increasing times. The pivot stays in place as the picture changes size. Anchor near the eyes for a presenter or on a relevant feature for a listing. Keep enough of the property visible to show access and surroundings.

This sample starts tight, pulls out to reveal a gesture, drifts slightly and pushes back in. Replace all timings with the actual speech and movement.

```json
[
  [0,1.35,0.5,0.31,"out"],
  [0.5,1,0.5,0.31,"smooth"],
  [0.94,1.03,0.5,0.31,"smooth"],
  [1.32,1.32,0.5,0.30,"hold"]
]
```

Use `smooth` for a gentle start and landing, `out` for a fast start that settles, `linear` for constant speed or `hold` for a fixed shot until the next key. A change after a hold is a cut. The final key holds to the end. Inspect several frames inside each zoom for smooth travel.

## Time the graphics

Each row of cues.json gives the start second, end second, effect and its arguments. Use the actual spoken words, amounts and currency. Values below are a format example only.

```json
[
  [0,1.03,"number",1],
  [0,1.03,"text","Malipo ya","extra","white",1115,95,"left"],
  [0.28,1.03,"text","kwanza","italic","pink",1266,205,"rise"],
  [1.05,2,"amount","130,000","Sh"],
  [1.08,2,"icon","doc"]
]
```

| Effect | Arguments and use |
|---|---|
| text | One line, face (`bold`, `extra`, `italic`), color (`pink` or `white`), vertical center in pixels, size, motion. Choose `word` for dialogue, `rise`, `left`, `right`, `drop` for entrances, or `hero`, `pop`, `shrink` for a stressed word. |
| number | Integer 1–99. A white list number draws on with a pink circle beside the speaker. |
| icon | One of `doc`, `hall`, `pin` or `plane` for a document, institution, location or share action. |
| amount | Exact value as a string and an explicit currency prefix. The figure appears above a drawn underline. Keep any “from” or “up to” in a separate line around y=1040 for the full amount hold. |
| rays | x and y in pixels for three emphasis strokes. |
| underline | x and y in pixels, then half the line width. Allow 0.39 seconds for the stroke. |

```sh
python3 "$SKILL/scripts/zoom.py" clean.mp4 moves.json styled.mp4 --graphics cues.json
```

Omit `--graphics cues.json` for camera only. That mode also accepts `--width` and `--height`. Graphics use a 1080 × 1920 canvas and the bundled fonts. Text is centered with a soft shadow. Keep italic accents short and use upright figures for legibility. Numbers and icons use left-side space near (166, 713). Check this area for faces and hands. Amounts use the lower center around y=1209. Stagger the main text and pictogram, and keep the letters stationary after arrival. For different positions, alternate layouts or custom colors, use the editable ASS pass or a compositor.

Keep the JSON files with the edit. Check the rendered words at phone size, compare the opening, midpoint and end of each push against fixed background details, and listen through the last frame.
