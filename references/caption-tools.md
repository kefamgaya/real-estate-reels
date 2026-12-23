# Timed caption layers

For an editable FFmpeg and libass pass, [captions.py](../scripts/captions.py) converts manually arranged word or phrase events to two ASS layers. Use a compositor for precise subject isolation, ground tracking, drawn graphics or custom easing. Render camera moves first so a screen-fixed caption stays the same size through a zoom.

## Typography

Use the supplied fonts under `assets/fonts/libass`. This directory includes static 700 and 800 weight cuts of Montserrat for compatibility with libass, plus Instrument Serif Italic. For other renderers, use `assets/fonts/Montserrat-Variable.ttf` and the same italic file. Both OFL notices are in `assets/fonts`.

| Style | Look and use | Default entrance |
|---|---|---|
| `speech` | White Montserrat Bold for live dialogue | Holds in place |
| `caps` | Tracked white ExtraBold for a short all-caps label | Fades |
| `light` | Smaller white Montserrat for supporting words | Holds in place |
| `heavy` | Large pink ExtraBold for a headline | Slides from the left |
| `accent` | Pink ExtraBold for a price, unit or count | Settles from 112% |
| `serif`, `script` | Pink Instrument Serif Italic for a short expressive word | Rises |

Use pink #FF4097 and white #FFFFFF. Adjust size, line breaks and contrast after checking the brightest frame. Give a number or deadline a stable hold. Keep regular speech simple between feature moments.

## Event format

Write a UTF-8 JSON array in the project. Place each line in its own event with the actual final-cut time in seconds, start inclusive and end exclusive. Use a shared end for lines in a stack and consecutive intervals for replacements. Example only.

```json
[
  {"start":0.00,"end":1.55,"text":"Your next","style":"light","y":0.55,"motion":"left"},
  {"start":0.23,"end":1.55,"text":"move","style":"serif","y":0.62},
  {"start":1.55,"end":1.82,"text":"starts"},
  {"start":1.82,"end":2.30,"text":"here."}
]
```

- `x` and `y` are center coordinates as fractions of width and height, defaulting to 0.5 and 0.53. Use `size` on a 1080 × 1920 canvas. Optional overrides are `font` (family), `italic` (boolean), `color` (six-digit RGB) and `angle` (degrees).
- `motion` accepts `hold`, `fade`, `left`, `right`, `rise`, `drop`, `settle` or `shrink`. Side names refer to the entry side. Shrink starts at 140% so preview it for clipping. Timing precision is 0.01 seconds.
- `layer` defaults to `front`. Select `back` for a headline under a synchronized foreground cutout. If using front alone, position all lines in clear space.

## Render

Set SKILL to the skill directory and run from the project folder. Pick a new prefix for each revision. The helper replaces both ASS files with that prefix.

```sh
python3 "$SKILL/scripts/captions.py" events.json edit01
FONTS="$SKILL/assets/fonts/libass"
ffmpeg -i cut.mp4 -vf "ass=edit01.front.ass:fontsdir='$FONTS'" -c:v libx264 -crf 17 -c:a copy captioned.mp4
```

For rear text use a matching, full-frame transparent cutout with the same crop, zoom, dimensions, timebase and real alpha.

```sh
ffmpeg -i cut.mp4 -i person-alpha.mov -filter_complex "[0:v]ass=edit01.back.ass:fontsdir='$FONTS'[rear];[rear][1:v]overlay=eof_action=pass,ass=edit01.front.ass:fontsdir='$FONTS'[v]" -map "[v]" -map "0:a?" -c:v libx264 -crf 17 -c:a copy layered.mp4
```

Check FFmpeg's `fontselect` lines for the intended cuts. A successful encode can silently substitute another face. Preview the first moving frames and the settled type on a phone-size crop. Correct missing glyphs, awkward spacing, collisions or matte edges before delivery.
