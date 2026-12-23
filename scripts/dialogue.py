#!/usr/bin/env python3
"""Inspect a short reel with FFmpeg. Optionally extract a centered 48 kHz dialogue WAV."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import numpy as np


def inspect(path):
    probe = subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'a:0',
        '-show_entries', 'stream=channels', '-of', 'json', str(path)])
    streams = json.loads(probe)['streams']
    if not streams or streams[0]['channels'] not in (1, 2):
        raise ValueError('Choose a mono or stereo audio stream first.')
    channels = streams[0]['channels']
    raw = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-xerror', '-i', str(path), '-map', '0:a:0',
        '-ar', '48000', '-f', 'f32le', '-'])
    x = np.frombuffer(raw, dtype='<f4').reshape(-1, channels).astype(np.float64)
    if not len(x) or not np.isfinite(x).all():
        raise ValueError('No decodable audio.')
    db = 10 * np.log10(np.maximum(np.mean(x*x, axis=0), 1e-15))
    if db.max() < -65:
        raise ValueError('No audible dialogue detected. Inspect the source.')
    report = dict(channels=channels, seconds=round(len(x)/48000, 3),
                  rms_dbfs=db.round(3).tolist())
    if channels == 1:
        return report, 'left'
    corr = np.corrcoef(x.T)[0, 1] if db.min() > -140 else 0
    gap = abs(db[0]-db[1])
    report.update(gap_db=round(float(gap), 3), correlation=round(float(corr), 6))
    if gap >= 24 and db.min() < -55:
        return report, ('left' if db[0] > db[1] else 'right')
    if gap > 3 or corr < 0.2:
        return report, 'audition'
    return report, 'both'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path, help='Fresh path for a two-channel PCM dialogue WAV')
    parser.add_argument('--use', choices=('auto','left','right','both'), default='auto')
    parser.add_argument('--check', action='store_true', help='Check centered stereo dialogue on export')
    args = parser.parse_args()
    if args.output and (args.check or args.output.suffix.lower() != '.wav' or args.output.exists()):
        parser.error('Use a fresh .wav path for extraction, and run --check separately.')
    report, recommended = inspect(args.source)
    print(json.dumps(dict(report, recommended=recommended), allow_nan=False))
    if args.check:
        if report['channels'] != 2 or report['gap_db'] > 1 or report['correlation'] < 0.5:
            print('Check each channel, dialogue centering and phase by ear.', file=sys.stderr)
            return 1
    if args.output:
        use = recommended if args.use == 'auto' else args.use
        if use == 'audition':
            parser.error('Listen to both channels and select --use left, right or both.')
        if report['channels'] == 1:
            if use == 'right':
                parser.error('Mono input has only one channel.')
            use = 'left'
        # Mix coherent stereo dialogue or copy the good mic. Never boost an empty side.
        ch = {'left':'c0', 'right':'c1', 'both':'0.5*c0+0.5*c1'}[use]
        subprocess.run(['ffmpeg', '-v', 'error', '-n', '-i', str(args.source),
                        '-map','0:a:0','-af',f'pan=stereo|c0={ch}|c1={ch}',
                        '-ar','48000','-c:a','pcm_s24le',str(args.output)], check=True)
        return main_check(args.output)
    return 0


def main_check(path):
    report, _ = inspect(path)
    if report['channels'] != 2 or report['gap_db'] > 0.01 or report['correlation'] < 0.999:
        raise ValueError('Dialogue centering failed. Inspect each channel.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
