#!/usr/bin/env python3
"""Plan recorded background music and timed effects using local resources."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys
from types import SimpleNamespace

from pick_media import choose, label

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return path.read_text(encoding='utf-8-sig')


def library(path, extra, bundled=True, bundled_only=False):
    """Load local libraries. All external sources are optional and explicit."""
    tracks, skipped, ids = [], [], set()
    guides = {'audio': str(ROOT/'references/audio.md')}
    if path:
        path = path.expanduser().resolve()

    def add(item, collection):
        key = item['id']
        if key in ids:
            raise ValueError(f'Duplicate recording ID: {key}')
        ids.add(key)
        tracks.append(dict(item, collection=collection))

    indices = [] if bundled_only else [*extra, ROOT/'assets/media-library.json']
    for index in indices:
        if not index.is_file():
            skipped.append(f'Library unavailable: {index.name}')
            continue
        for asset in json.loads(read(index))['tracks']:
            if asset['kind'] not in ('music','sfx'):
                continue
            name = asset['source']
            if '://' in name:
                skipped.append(f"Resolve {asset['id']} to a local recording before use.")
                continue
            local = Path(name).expanduser()
            if not local.is_absolute():
                local = index.parent/local
            if not local.is_file():
                skipped.append(f"Unavailable recording {asset['id']}")
                continue
            add(dict(asset, source=str(local.resolve())), 'user')

    packs = []
    if path:
        packs.append(('editx', path/'assets', ROOT/'assets/editx-audio.json'))
    if bundled:
        packs.append(('bundled', ROOT/'assets/audio', ROOT/'assets/audio/index.json'))
    for name, folder, manifest in packs:
        if not manifest.is_file():
            skipped.append(f'Missing {name} index')
            continue
        for rec in json.loads(read(manifest))['recordings']:
            file = folder / rec['file']
            if not file.is_file():
                skipped.append(f"Missing {name} recording {file.name}")
                continue
            if hashlib.sha256(file.read_bytes()).hexdigest() != rec['sha256']:
                skipped.append(f"Changed file needs fresh review: {file.name}")
                continue
            for cut in rec['cuts']:
                item = dict(cut, kind=rec['kind'], origin='recorded', synthetic=False,
                            usage=rec['usage'], source=str(file.resolve()), notes=rec['notes'],
                            sha256=rec['sha256'])
                markers = folder/'music'/'markers'/(file.stem+'.json')
                if rec['kind'] == 'music' and markers.is_file():
                    item['beats'] = json.loads(read(markers))
                add(item, name)
    return dict(editx=str(path) if path else None, guides=guides, tracks=tracks, unavailable=skipped)


def from_graphics(visuals):
    """Keep one accent per meaningful change. Never move the speech."""
    result = []
    for start, end, kind, *args in sorted(visuals, key=lambda row: row[0]):
        if kind == 'number':
            cue, delay = 'list', .19
        elif kind == 'amount':
            cue, delay = 'amount', .11
        elif kind == 'icon':
            cue, delay = {'pin':'pin', 'plane':'cta', 'doc':'document'}.get(args[0],'icon'), .15
        elif kind == 'text' and args[-1] == 'hero' and start < 2:
            cue, delay = 'title', .13
        else:
            continue
        at = round(start + min(delay, (end-start)*.5), 5)
        if not result or at-result[-1]['at'] >= .65:
            result.append({'at':at, 'cue':cue})
    return result


def seconds(x):
    val = float(x)
    if not math.isfinite(val) or val < 0:
        raise ValueError('Times must be finite and nonnegative.')
    return val


def plan(data, args):
    rng = random.Random(args.seed)
    chosen, gaps, duck = [], [], []
    duration = seconds(args.duration)
    if duration <= 0:
        raise ValueError('Provide the cut duration in seconds.')

    def add(kind, event):
        at = seconds(event['at'])
        if at >= duration:
            raise ValueError(f'Event at {at} is outside the cut.')
        cue = event.get('cue')
        requested = event.get('id')
        config = SimpleNamespace(kind=kind, topic=args.topic, mood=args.mood, cue=cue,
                                 seed=rng.randrange(2**63), exclude=[], private_review=args.private_review)
        pool = [t for t in data['tracks'] if t['kind']==kind and (not requested or requested==t['id'])]
        # Preserve explicit user choices and resolve each missing layer independently.
        for collection in ('user', 'editx', 'bundled'):
            subset = [t for t in pool if t['collection'] == collection and
                      (t.get('usage') == 'cleared' or (args.private_review and t.get('usage')=='review'))]
            if collection == 'user' and not requested:
                cleared = [t for t in subset if t.get('usage')=='cleared']
                if cleared and choose(dict(tracks=cleared), config):
                    subset = cleared
            # Avoid a premature music fade when a passage covering the full cut fits.
            if kind == 'music':
                full = [t for t in subset if seconds(t.get('duration',duration)) >= duration-at]
                if full and choose(dict(tracks=full),config):
                    subset = full
            while subset:
                t = choose(dict(tracks=subset),config)
                if not t:
                    break
                subset.remove(t)
                start = seconds(t.get('in',0))
                peak = seconds(t.get('peak',0)) if kind=='sfx' else 0.
                if t.get('duration') is not None:
                    length = seconds(t['duration'])
                else:
                    length = seconds(subprocess.check_output(['ffprobe','-v','error','-protocol_whitelist','file','-show_entries',
                                     'format=duration','-of','csv=p=0',t['source']]))-start
                length = min(length, duration-at+peak)
                if length <= peak or (kind=='music' and length < min(1.,duration)):
                    continue
                item = dict(t, at=at, peak=peak, duration=round(length,6),
                            gain_db=float(event.get('gain_db',t.get('gain_db',0))))
                item['in'] = start
                if cue:
                    item['cue'] = cue
                if 'beats' in item:
                    item['timeline_beats'] = [round(at + b - start, 6) for b in item['beats']
                                               if start <= b < start+length]
                chosen.append(item)
                return
        gaps.append({'kind':kind,'cue':cue,'at':at,'id':requested})

    if not args.no_music:
        add('music',dict(at=args.music_at,id=args.music_id))
    events = []
    if args.events:
        events = json.loads(read(args.events))
    elif args.graphics:
        events = from_graphics(json.loads(read(args.graphics)))
    if args.moves and not args.events and not args.no_sfx:
        moves = json.loads(read(args.moves))
        for a, b in zip(moves, moves[1:]):
            if (a[4] != 'hold' and abs(a[1]-b[1]) >= .23 and .1 <= b[0]-a[0] <= .75
                    and b[0] < duration and all(abs(e['at']-b[0]) > .85 for e in events)):
                events.append({'at': b[0], 'cue': 'zoom'})
        events.sort(key=lambda e: e['at'])
    if not args.no_sfx:
        for evt in events:
            evt['at'] = seconds(evt['at'])
            # Only explicitly flexible accents can follow nearby music beats.
            if chosen and chosen[0]['kind']=='music' and evt.get('move_ms'):
                radius = min(seconds(evt['move_ms']), 200)/1000
                beats = [b for b in chosen[0].get('timeline_beats',[])
                         if abs(b-evt['at']) <= radius and b < duration]
                if beats:
                    evt['at'] = min(beats, key=lambda b: abs(b-evt['at']))
            evt['cue'] = label(evt['cue'])
            add('sfx',evt)
            if evt['cue'] in ('price','amount','terms','cta','area'):
                duck.append([max(0.,round(evt['at']-.19,5)), min(duration,round(evt['at']+.95,5)),3])
        if not events:
            gaps.append({'kind':'sfx','reason':'Supply timed --events or --graphics if accents are wanted.'})
    return dict(duration=duration,tracks=chosen,duck=duck,unmatched=gaps,unavailable=data['unavailable'],
                usage='review' if any(t['usage']=='review' for t in chosen) else 'cleared')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--editx',type=Path,help='Optional existing EditX directory for private review')
    parser.add_argument('--moves',type=Path,help='Optional camera keys for isolated zoom accents')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--no-bundled',action='store_true',help='Restrict selection to supplied libraries')
    source.add_argument('--bundled-only',action='store_true',help='Use only the included recordings')
    parser.add_argument('--library',type=Path,action='append',default=[],help='Optional local project index')
    parser.add_argument('--inventory',action='store_true',help='Show paths, indexed cuts and exclusions')
    parser.add_argument('--topic',type=label)
    parser.add_argument('--mood',type=label)
    parser.add_argument('--duration',type=float)
    parser.add_argument('--seed')
    parser.add_argument('--music-id')
    parser.add_argument('--music-at',type=float,default=0)
    parser.add_argument('--no-music',action='store_true')
    parser.add_argument('--no-sfx',action='store_true')
    parser.add_argument('--private-review',action='store_true')
    parser.add_argument('--output',type=Path,help='New JSON file, otherwise stdout')
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--events',type=Path,help='Explicit JSON array of cue and at values')
    group.add_argument('--graphics',type=Path,help='Reel graphics JSON for automatic spotting')
    args=parser.parse_args()
    if not args.inventory and not (args.topic and args.mood and args.duration):
        parser.error('Use --inventory, or supply --duration, --topic and --mood.')
    try:
        external = args.editx or (Path(os.environ['EDITX_SKILL']) if os.environ.get('EDITX_SKILL') else None)
        data = library(None if args.bundled_only else external, args.library, not args.no_bundled, args.bundled_only)
        result = data if args.inventory else plan(data, args)
        body = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
        if args.output:
            with args.output.open('x', encoding='utf-8') as f:
                print(body,file=f)
        else:
            print(body)
        if not args.inventory and not result['tracks']:
            print('No matching recordings. Check the report and available user media.',file=sys.stderr)
            return 1
    except (OSError, ValueError, TypeError, KeyError, IndexError, argparse.ArgumentTypeError,
            subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    return 0


if __name__=='__main__':
    sys.exit(main())
