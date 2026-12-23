#!/usr/bin/env python3
"""Choose one matching media asset from a local JSON index without fetching media."""

import argparse
import json
import random
import sys
from pathlib import Path

KINDS = ("music", "sfx", "voice", "effect")
GENERIC = {"*", "any"}


def excluded_source(value):
    """Block known generated collections without blocking user folders named sfx."""
    src = str(value).casefold().replace(chr(92), "/")
    known = ("assets/synth/", "16-blue-pencil", "17-latent", "gamesynth",
             "editx/assets/sfx/", "real-estate-reels/assets/sound/", "terrace.m4a")
    return src.startswith(("assets/sfx/", "assets/sound/")) or any(k in src for k in known)


def label(value):
    value = value.strip().casefold()
    if not value or value in GENERIC:
        raise argparse.ArgumentTypeError("provide a concrete tag")
    return value


def choose(library, args):
    if not isinstance(library, dict) or not isinstance(library.get("tracks"), list):
        raise ValueError("expected an object with a tracks array")

    seen = set()
    best = []
    high = -1
    for index, track in enumerate(library["tracks"]):
        where = f"tracks[{index}]"
        if not isinstance(track, dict):
            raise ValueError(f"{where} must be an object")
        for field in ("id", "source"):
            if not isinstance(track.get(field), str) or not track[field].strip():
                raise ValueError(f"{where}.{field} must be a nonempty string")
        if track["id"] in seen:
            raise ValueError(f"{where} has a duplicate id")
        seen.add(track["id"])
        if track.get("kind") not in KINDS:
            raise ValueError(f"{where}.kind must be music, sfx, effect or voice")

        eligible = track["kind"] == args.kind and track["id"] not in args.exclude
        # Only choose reviewed recordings. Visual effects must be applied silently.
        if track["kind"] != "effect":
            if (track.get("origin") != "recorded" or track.get("synthetic") is not False
                    or excluded_source(track["source"])):
                eligible = False
            if track.get("usage") != "cleared" and not (
                    args.private_review and track.get("usage") == "review"):
                eligible = False
        score = 0
        for field, wanted in (("topics", args.topic), ("moods", args.mood), ("cues", args.cue)):
            values = track.get(field, [])
            if not isinstance(values, list) or any(
                not isinstance(tag, str) or not tag.strip() for tag in values
            ):
                raise ValueError(f"{where}.{field} must be an array of nonempty strings")
            tags = {tag.strip().casefold() for tag in values}
            if wanted is None:
                continue
            if wanted in tags:
                score += 1
            elif field == "cues" and args.kind != "music":
                # Generic cues cannot guarantee a matching effect or spoken line.
                eligible = False
            elif tags and not tags.intersection(GENERIC):
                eligible = False

        if eligible and score >= high:
            if score > high:
                best = []
                high = score
            best.append(track)

    return random.Random(args.seed).choice(best) if best else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    parser.add_argument("--kind", required=True, choices=KINDS)
    parser.add_argument("--topic", required=True, type=label)
    parser.add_argument("--mood", required=True, type=label)
    parser.add_argument("--cue", type=label, help="exact event or line ID, required for sfx, effect and voice")
    parser.add_argument("--private-review", action="store_true",
                        help="also consider user recordings marked for private review")
    parser.add_argument("--seed", help="repeat a choice with the same inputs and track order")
    parser.add_argument("--exclude", nargs="+", action="extend", default=[], metavar="ID")
    args = parser.parse_args()
    if args.kind != "music" and not args.cue:
        parser.error("--cue is required for sfx, effect and voice")

    try:
        track = choose(json.loads(args.library.read_text(encoding="utf-8-sig")), args)
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "invalid", "error": str(error)}), file=sys.stderr)
        return 2
    if track is None:
        print(json.dumps({"status": "no_match"}))
        return 1
    print(json.dumps({"status": "ok", "track": track}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
