#!/usr/bin/env python3
"""Make editable ASS layers from timed caption events on a 1080 x 1920 canvas."""
import argparse
import json
from pathlib import Path
import re

PINK = "FF4097"
WHITE = "FFFFFF"

# Use static Montserrat cuts in assets/fonts/libass. Variable fonts can fall back.
# Family, size, weight, italic, RGB, letter spacing, shadow depth.
PRESETS = {
    "speech": ("Montserrat", 105, 700, False, WHITE, -1.3, 3),
    "caps": ("Montserrat ExtraBold", 58, 800, False, WHITE, 3, 2),
    "heavy": ("Montserrat ExtraBold", 147, 800, False, PINK, -3, 3),
    "light": ("Montserrat", 86, 700, False, WHITE, 0, 2),
    "serif": ("Instrument Serif", 185, 400, True, PINK, 0, 3),
    "accent": ("Montserrat ExtraBold", 156, 800, False, PINK, -3, 3),
    "script": ("Instrument Serif", 165, 400, True, PINK, 0, 3),
}
HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Reel,Montserrat,88,&H00FFFFFF,&H00FFFFFF,&H82000000,&H61000000,0,0,0,0,100,100,0,0,1,1.5,3,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def stamp(ticks):
    seconds, cs = divmod(ticks, 100)
    minutes, sec = divmod(seconds, 60)
    h, minute = divmod(minutes, 60)
    return f"{h}:{minute:02}:{sec:02}.{cs:02}"


def numeric(value, low, high):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not low <= value <= high:
        raise ValueError(f"{value!r} must be a number between {low} and {high}")
    return value


def render(e):
    if not isinstance(e, dict):
        raise ValueError("each event must be an object")
    allowed = {"text","start","end","style","layer","x","y","motion","size","color","font","angle","italic"}
    if e.keys() - allowed:
        raise ValueError(f"unknown fields {sorted(e.keys()-allowed)}")
    words = e["text"]
    if not isinstance(words, str) or not words.strip() or re.search(r'[{}\\\r\n]', words):
        raise ValueError("use a single nonempty plain text line without ASS control characters")
    start, end = (round(numeric(e[k], 0, 35999)*100) for k in ("start","end"))
    if end <= start:
        raise ValueError("end must follow start by at least one centisecond")
    style = e.get("style","speech")
    if style not in PRESETS:
        raise ValueError(f"unknown style {style!r}")
    font, size, weight, italic, rgb, spacing, shadow = PRESETS[style]
    italic = e.get("italic", italic)
    if not isinstance(italic, bool):
        raise ValueError("italic must be a boolean")
    font = e.get("font",font)
    if not isinstance(font,str) or not font.strip() or re.search(r'[,{}\\\r\n]',font):
        raise ValueError("provide a plain font family name")
    size = round(numeric(e.get("size",size),10,600))
    rgb = e.get("color",rgb).lstrip("#")
    if not re.fullmatch(r"[a-fA-F0-9]{6}",rgb):
        raise ValueError("expected six-digit RGB color")
    bgr = rgb[4:] + rgb[2:4] + rgb[:2]
    layer = e.get("layer","front")
    if layer not in ("front","back"):
        raise ValueError("layer must be front or back")
    x = round(numeric(e.get("x",.5),0,1)*1080)
    y = round(numeric(e.get("y",.53),0,1)*1920)
    angle = numeric(e.get("angle",0),-360,360)
    default_motion = {"caps":"fade", "heavy":"left", "serif":"rise",
                      "script":"rise", "accent":"settle"}
    motion = e.get("motion", default_motion.get(style, "hold"))
    dur = (end-start)*10
    entry = min(160, dur//3)
    tags = rf"\an5\fn{font}\fs{size}\b{weight}\i{int(italic)}\fsp{spacing}\1c&H{bgr}&\shad{shadow}\frz{angle}"
    dest = rf"\pos({x},{y})"
    if motion in ("left","right","rise","drop"):
        dx,dy = {"left":(-155,0),"right":(155,0),"rise":(0,110),"drop":(0,-95)}[motion]
        dest = rf"\move({x+dx},{y+dy},{x},{y},0,{entry})\blur10\t(0,{entry},0.55,\blur0.5)\fad({min(50,entry)},0)"
    elif motion == "settle":
        dest += rf"\fscx112\fscy112\t(0,{min(260, dur//3)},0.48,\fscx100\fscy100)\fad({min(40,entry)},0)"
    elif motion == "shrink":
        dest += rf"\fscx140\fscy140\t(0,{min(530,int(dur*.75))},0.55,\fscx100\fscy100)"
    elif motion == "fade":
        dest += rf"\fad({min(70,entry)},{min(45,entry)})"
    elif motion != "hold":
        raise ValueError(f"unknown motion {motion!r}")
    row = f"Dialogue: 0,{stamp(start)},{stamp(end)},Reel,,0,0,0,,{{{tags}{dest}}}{words.strip()}"
    return layer,row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("events",type=Path)
    parser.add_argument("prefix",type=Path,help="creates PREFIX.front.ass and PREFIX.back.ass")
    args = parser.parse_args()
    output = {"front":[], "back":[]}
    where = "input"
    try:
        events = json.loads(args.events.read_text(encoding="utf-8-sig"))
        if not isinstance(events,list) or not events:
            raise ValueError("expected a nonempty JSON array of caption events")
        for i,event in enumerate(events):
            where = f"event {i+1}"
            layer,row = render(event)
            output[layer].append(row)
        where = "output"
        for layer,rows in output.items():
            path = Path(f"{args.prefix}.{layer}.ass")
            path.write_text(HEADER+"\n".join(rows)+"\n",encoding="utf-8")
            print(f"{path} ({len(rows)} events)")
    except (ValueError,TypeError,AttributeError,KeyError,OSError) as exc:
        parser.error(f"{where} - {exc}")


if __name__ == "__main__":
    main()
