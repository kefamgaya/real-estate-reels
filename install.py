#!/usr/bin/env python3
"""Install Real Estate Reels from this folder without a network connection."""
import argparse
import os
from pathlib import Path
import shutil
import tempfile

SOURCE = Path(__file__).resolve().parent
NAME = 'real-estate-reels'
FILES = ('SKILL.md', 'agents', 'assets', 'references', 'scripts', 'check.py', 'requirements.txt')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    base = Path(os.environ.get('CODEX_HOME') or '~/.codex').expanduser()
    parser.add_argument('--dest', type=Path, default=base/'skills', help='Parent of the installed skill')
    parser.add_argument('--only-reels', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    root = args.dest.expanduser().resolve()
    target = root/NAME
    if target.exists() or target.is_symlink():
        manifest = target/'SKILL.md'
        if manifest.is_file() and 'name: real-estate-reels' in manifest.read_text(encoding='utf-8').splitlines():
            print(f'Keeping existing skill at {target}. Use a fresh destination to test a new version.')
            return
        parser.error(f'Destination already exists: {target}')
    if any((SOURCE/part) == root or (SOURCE/part) in root.parents for part in FILES):
        parser.error('Choose a directory outside the skill resources.')
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.reels-', dir=root) as staging:
        work = Path(staging)/NAME
        work.mkdir()
        for rel in FILES:
            path = SOURCE/rel
            if path.is_dir():
                shutil.copytree(path, work/rel, ignore=shutil.ignore_patterns(
                    '.git','__pycache__','*.pyc','.DS_Store','.env*'))
            else:
                shutil.copy2(path, work/rel)
        if target.exists() or target.is_symlink():
            parser.error('Destination appeared during installation.')
        work.rename(target)
    print(f'Installed {target}. Run check.py --smoke there, then reload the agent.')


if __name__ == '__main__':
    main()
