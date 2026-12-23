#!/usr/bin/env python3
"""Mix recorded local cues against centered dialogue. Requires NumPy, FFmpeg and FFprobe.

All times are in seconds. A cue's 'at' is its timeline target. 'peak' is
the SFX attack offset measured from the source trim ('in'). Never loop.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile
import wave

import numpy as np

from pick_media import excluded_source

RATE = 48000
FF = ['ffmpeg', '-nostdin', '-hide_banner', '-n', '-xerror']


def local(value):
    p = Path(value).expanduser().resolve(strict=True)
    if not p.is_file() or excluded_source(p):
        raise ValueError(f'Unavailable or excluded recording: {p}')
    return str(p)


def number(value, low=0, high=math.inf):
    if type(value) not in (float, int) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f'Invalid numeric value: {value!r}')
    return value


def gain(db):
    return 10 ** (db / 20)


def rms(y):
    return float(np.sqrt(np.mean(y ** 2, dtype=np.float64)))


def info(path, stream):
    raw = subprocess.check_output(['ffprobe', '-v', 'error', '-protocol_whitelist', 'file',
                                   '-select_streams', stream, '-show_streams', '-of', 'json', path])
    data = json.loads(raw)['streams']
    if not data:
        raise ValueError(f'Missing {stream} stream: {path}')
    return data[0]


def read(path, start=0, duration=None, speech=False):
    if info(path, 'a:0')['channels'] not in (1, 2):
        raise ValueError('Prepare mono or stereo sources first.')
    cmd = FF + ['-v', 'error', '-protocol_whitelist', 'file', '-ss', str(start), '-i', path]
    if duration is not None:
        cmd += ['-t', str(duration)]
    raw = subprocess.check_output(cmd + ['-map', '0:a:0', '-f', 'f32le', '-ar', str(RATE), '-ac', '2', '-'])
    x = np.frombuffer(raw, dtype='<f4').reshape(-1, 2)
    if not len(x) or not np.isfinite(x).all():
        raise ValueError(f'Empty or invalid trim: {path}')
    if speech and rms(x[:, 0] - x[:, 1]) > 0.1 * rms(x):
        raise ValueError('Center the speech with dialogue.py before mixing.')
    mono = x.mean(axis=1)
    if rms(mono) < 1e-4:
        raise ValueError(f'Empty or cancelling channels: {path}')
    return mono


def fade(y, attack, release):
    for signal, seconds in [(y, attack), (y[::-1], release)]:
        n = min(round(seconds * RATE), len(y) // 3)
        signal[:n] *= np.linspace(0, 1, n)


def arrange(voice, plan, private):
    music, sfx = np.zeros_like(voice), np.zeros_like(voice)
    length, level = len(voice) / RATE, rms(voice)
    music_only = level == 0
    if music_only:
        level = gain(-18)
    cues = []
    checked = {}
    for event in plan['tracks']:
        kind = event['kind']
        if not event['id'] or kind not in ('music', 'sfx'):
            raise ValueError('Each track requires a nonempty id and a music or sfx kind.')
        if event['origin'] != 'recorded' or event['synthetic'] is not False:
            raise ValueError('Only verified recordings are accepted.')
        if event['usage'] != 'cleared' and not (private and event['usage'] == 'review'):
            raise ValueError('Review recordings require --private-review. Unknown usage is excluded.')
        path = local(event['source'])
        if event.get('sha256'):
            if path not in checked:
                checked[path] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
            if checked[path] != event['sha256']:
                raise ValueError(f'Recording changed since review: {path}')
        at = round(number(event['at'], 0, length) * RATE)
        duration = number(event['duration'], 1 / RATE)
        offset = round(number(event['peak'], 0, duration) * RATE)
        if at >= len(voice) or (kind == 'music' and offset):
            raise ValueError('Target must be in the cut. Music begins at its target with zero peak offset.')
        start = max(0, at - offset)
        skip = max(0, offset - at)
        source_in = number(event['in']) + skip / RATE
        y = read(path, source_in, min(duration - skip / RATE, length - start / RATE))
        y = y[:len(voice)-start]
        if len(y) <= at - start or len(y) < 16:
            raise ValueError(f"Missing attack or unusably short cue: {event['id']}")
        if kind == 'music':
            target, scale = music, level * gain(0 if music_only else -19) / rms(y)
            fade(y, .25, .85)
        else:
            # Retain natural transients without making a keyboard hit as loud as speech.
            target = sfx
            scale = min(level * gain(-9) / rms(y), level * 2.45 / float(abs(y).max()))
            fade(y, .00025, .008)
        scale *= gain(number(event.get('gain_db', 0), -60, 12))
        target[start:start+len(y)] += y * scale
        cues.append(dict(event, source=path, source_in_s=source_in, start_sample=start,
                         target_sample=at, samples=len(y), scale_before_master=scale))
    for a, b, reduction in plan.get('duck', []):
        i, j = round(number(a, 0, length) * RATE), round(number(b, 0, length) * RATE)
        if j <= i:
            raise ValueError('Invalid duck interval.')
        lo, hi = max(0, i - 4800), min(len(music), j + 9600)
        music[lo:hi] *= np.interp(np.arange(lo, hi), [lo, i, j, hi],
                                  [1, gain(number(reduction, 0, 60)), gain(reduction), 1])
    return {'dialogue': voice, 'music': music, 'sfx': sfx, 'mix': voice + music + sfx}, cues


def meter(path):
    result = subprocess.run(FF + ['-protocol_whitelist', 'file', '-i', str(path), '-vn',
                                   '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                            stderr=subprocess.PIPE, text=True, check=True)
    summary = result.stderr.split('Summary:')[-1]
    values = re.search(r'I:\s+([-\d.]+) LUFS.*?Peak:\s+([-\d.]+) dBFS', summary, re.S)
    if not values:
        raise ValueError('Cannot measure loudness or true peak.')
    return tuple(map(float, values.groups()))


def stereo(path, x):
    if abs(x).max() >= 1:
        raise ValueError('Excess level. Reduce the gain of overlapping cues.')
    with wave.open(str(path), 'wb') as w:
        w.setparams((2, 2, RATE, 0, 'NONE', ''))
        w.writeframes(np.repeat(np.rint(x*32767).astype('<i2'), 2).tobytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('voice', help='Centered dialogue WAV, or - for a silent tour without speech')
    ap.add_argument('plan', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--private-review', action='store_true')
    ap.add_argument('--picture', help='H.264 picture matching the dialogue duration')
    args = ap.parse_args()
    if args.out.exists():
        ap.error('Choose a fresh output directory.')
    plan = json.loads(args.plan.read_text(encoding='utf-8-sig'))
    if args.voice == '-':
        duration = number(plan.get('duration'), 0.1, 3600)
        voice = np.zeros(round(duration * RATE), dtype=np.float32)
        if not plan['tracks']:
            ap.error('No tracks selected. Keep the original silent picture.')
    else:
        voice = read(local(args.voice), speech=True)
        if 'duration' in plan and abs(len(voice)/RATE - number(plan['duration'])) > .05:
            ap.error('Plan the score against the actual voice duration.')
    if args.picture:
        video = local(args.picture)
        v = info(video, 'v:0')
        if v['codec_name'] != 'h264' or abs(float(v['duration'])-len(voice)/RATE) > .05:
            ap.error('Use an H.264 cut matching the dialogue within 50 ms.')
    tracks, cues = arrange(voice, plan, args.private_review)
    if not np.any(tracks['mix']):
        ap.error('No audible layer left to mix.')
    args.out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=args.out) as folder:
        tmp = Path(folder)
        # A shared gain keeps the saved stems additive. Measure AAC too, since encoding can overshoot.
        g = .87 / max(float(abs(x).max()) for x in tracks.values())
        stereo(tmp/'measure.wav', tracks['mix'] * g)
        lufs, peak = meter(tmp/'measure.wav')
        g *= gain(min(-14 - lufs, -2 - peak, .8))
        for n in range(3):
            w, a = tmp/f'{n}.wav', tmp/f'{n}.m4a'
            stereo(w, tracks['mix'] * g)
            subprocess.run(FF + ['-v', 'error', '-i', str(w), '-c:a', 'aac', '-b:a', '224k',
                                 str(a)], check=True)
            lufs, peak = meter(a)
            if peak <= -1.1:
                break
            g *= gain(-1.6 - peak)
        else:
            raise ValueError('AAC peak too high. Reduce overlapping cues.')
        for name, y in tracks.items():
            stereo(tmp/(name+'.wav'), y*g)
        if args.picture:
            subprocess.run(FF + ['-v', 'error', '-protocol_whitelist', 'file', '-i', video,
                                 '-i', str(a), '-map', '0:v:0', '-map', '1:a:0', '-c', 'copy',
                                 '-movflags', '+faststart', str(tmp/'final.mp4')], check=True)
        data = dict(plan, tracks=cues, sample_rate=RATE, master_gain=g, aac_lufs=lufs,
                    aac_dbtp=peak, private_review=args.private_review)
        (tmp/'cues.json').write_text(json.dumps(data, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
        for path in [tmp/(name+'.wav') for name in tracks] + [tmp/'cues.json', tmp/'final.mp4']:
            if path.exists():
                path.rename(args.out/path.name)
    print(f'{args.out}   {len(cues)} cues   {lufs} LUFS   {peak} dBTP')


if __name__ == '__main__':
    try:
        main()
    except (OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError) as e:
        raise SystemExit(f'Mix failed: {e}')
