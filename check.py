#!/usr/bin/env python3
"""Check an installed skill offline. The optional render uses a temporary offline clip."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT / 'scripts'
FONTS = ROOT / 'assets/fonts/libass'


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def run(*cmd, cwd=None):
    result = subprocess.run(cmd, cwd=cwd, capture_output=True)
    if result.returncode:
        lines = result.stderr.decode(errors='replace').strip().splitlines()
        raise RuntimeError(f"{Path(cmd[0]).name} failed. " + ' '.join(lines[-3:]))
    return result.stdout


def check_core():
    require(sys.version_info >= (3, 10), 'Use Python 3.10 or later.')
    import cv2
    import numpy
    import PIL
    from PIL import ImageFont
    print(f'Python {sys.version.split()[0]}, NumPy {numpy.__version__}, '
          f'OpenCV {cv2.__version__}, Pillow {PIL.__version__}')
    scripts = 'captions dialogue score graphics mix_audio pick_media zoom'
    files = ['SKILL.md', 'assets/media-library.json', 'assets/audio/index.json']
    files += [f'scripts/{s}.py' for s in scripts.split()]
    files += [f'references/{s}.md' for s in ('audio', 'caption-tools', 'motion', 'presenter', 'showcase')]
    for name in files:
        require((ROOT / name).is_file(), f'Missing skill file {name}')
    for name in ('Montserrat-Bold', 'Montserrat-ExtraBold', 'InstrumentSerif-Italic'):
        path = FONTS / (name + '.ttf')
        require(path.is_file(), f'Missing font {path.name}')
        ImageFont.truetype(str(path), 32)
    for binary in ('ffmpeg', 'ffprobe'):
        require(shutil.which(binary), f'Install {binary} and add it to PATH.')
        run(binary, '-version')
    for flag, feature in [('-encoders', 'libx264'), ('-encoders', 'aac'), ('-filters', 'ass')]:
        require(feature.encode() in run('ffmpeg', '-hide_banner', flag).split(),
                f'Install FFmpeg with {feature} support.')
    print('Core files, fonts, FFmpeg and ffprobe ready.')


def check_audio():
    import hashlib
    data = json.loads(run(sys.executable, '-B', SCRIPTS / 'score.py', '--inventory'))
    cuts = [t for t in data['tracks'] if t.get('collection') == 'bundled']
    found = {kind: set() for kind in ('music','sfx')}
    for item in cuts:
        path = Path(item['source'])
        require(path.is_relative_to(ROOT/'assets/audio'), 'Pack contains an external file.')
        require(item['origin']=='recorded' and item['synthetic'] is False
                and item['usage']=='cleared', 'Invalid bundled recording declaration.')
        require(hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256'],
                f'Changed audio file {path.name}')
        found[item['kind']].add(path)
    require(all(found.values()), 'Missing music or effects. Restore the bundled recordings.')
    require(not any('bundled' in entry or 'Changed file' in entry for entry in data['unavailable']),
            'Incomplete audio pack. Run scripts/score.py --inventory for details.')
    print(f"Standalone audio ready. {len(found['music'])} music files and {len(found['sfx'])} effects.")


def smoke(work):
    import numpy as np
    # The square is the only moving feature above the labels.
    ff = ('ffmpeg', '-nostdin', '-v', 'error')
    run(*ff, '-f', 'lavfi', '-i', 'color=black:s=216x384:r=12:d=1',
        '-vf', 'drawbox=x=44:y=82:w=20:h=20:c=white:t=fill',
        '-an', '-c:v', 'libx264', 'source.mp4', cwd=work)
    files = {
        'moves': [[0, 1, .5, .4, 'smooth'], [.92, 1.3, .5, .4, 'hold']],
        'graphics': [[0, 1, 'text', 'kiwanja', 'italic', 'pink', 1240, 204, 'rise']],
        'captions': [dict(start=0, end=1, text='Chagua', y=.51, motion='left')]
    }
    for name, data in files.items():
        (work / f'{name}.json').write_text(json.dumps(data), encoding='utf-8')
    run(sys.executable, '-B', SCRIPTS / 'zoom.py', 'source.mp4', 'moves.json',
        'zoomed.mp4', '--graphics', 'graphics.json', cwd=work)
    run(sys.executable, '-B', SCRIPTS / 'captions.py', 'captions.json', 'test', cwd=work)
    shutil.copytree(FONTS, work / 'fonts')
    frames = run(*ff, '-i', 'zoomed.mp4', '-vf', 'ass=test.front.ass:fontsdir=fonts,scale=270:480',
                 '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-', cwd=work)
    images = np.frombuffer(frames, dtype=np.uint8).reshape(-1, 480, 270, 3)
    require(len(images) == 12, f'Expected 12 frames, decoded {len(images)}.')
    x = [np.where(frame[:165, :, 0] > 190)[1] for frame in images[::5]]
    require(all(v.size for v in x) and all(a.mean() - b.mean() > 3 for a, b in zip(x, x[1:])),
            'The test marker did not move through the zoom.')
    white = images[7, 205:275].min(axis=2) > 175
    red, green, _ = images[7, 280:370].transpose(2, 0, 1)
    require(white.sum() > 100 and ((red > 180) & (green < 140)).sum() > 100,
            'The test captions did not render in white and pink.')
    print('Picture passed. Verified 12 frames, zoom movement and both caption layers.')
    (work/'events.json').write_text('[{"at":0.45,"cue":"amount"}]', encoding='utf-8')
    run(sys.executable, '-B', SCRIPTS / 'score.py', '--duration', '1', '--topic', 'land',
        '--mood', 'warm', '--events', 'events.json', '--output', 'plan.json', '--seed', 'check',
        '--bundled-only', cwd=work)
    run(sys.executable, '-B', SCRIPTS / 'mix_audio.py', '-', 'plan.json', 'mixed',
        '--picture', 'zoomed.mp4', cwd=work)
    for stem in ('music', 'sfx'):
        raw = run(*ff, '-i', f'mixed/{stem}.wav', '-ac', '1', '-f', 'f32le', '-', cwd=work)
        samples = np.frombuffer(raw, '<f4')
        require(len(samples)==48000 and np.max(np.abs(samples))>.001, 'Silent or mistimed '+stem)
    run(sys.executable, '-B', SCRIPTS / 'dialogue.py', 'mixed/final.mp4', '--check', cwd=work)
    print('Audio passed. Recorded music and effect audible, stereo checked after AAC encoding.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--smoke', action='store_true', help='Render and inspect a one-second test clip')
    args = parser.parse_args()
    check_core()
    check_audio()
    if args.smoke:
        with tempfile.TemporaryDirectory() as folder:
            smoke(Path(folder))


if __name__ == '__main__':
    try:
        main()
    except ImportError as exc:
        sys.exit(f'Python dependency missing. {exc}. Install NumPy, Pillow and opencv-python-headless.')
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        sys.exit(f'Check failed. {exc}')
