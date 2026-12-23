#!/usr/bin/env python3
"""Copy the reel skill and its optional EditX companion into a skills directory."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

SOURCE = Path(__file__).resolve().parent
EDITX = 'https://github.com/kefamgaya/EditX.git'
EDITX_REV = '1b22b8f9bc2e06ee3ba4de3c04378552e0f3df91'
FILES = ('SKILL.md', 'agents', 'assets', 'references', 'scripts')


def verify(folder, name):
    manifest = folder / 'SKILL.md'
    if not manifest.is_file() or not re.search(
        rf'^name:[ \t]*{re.escape(name)}[ \t]*$', manifest.read_text(encoding='utf-8'), re.M
    ):
        raise ValueError(f'{folder} does not contain the expected {name} skill. Nothing was replaced.')


def copy_skill(src, target, name):
    verify(src, name)
    target.mkdir()
    extra = ('check.py', 'requirements.txt') if name == 'real-estate-reels' else (
        'README.md', 'music.html', 'examples', 'tests')
    for rel in FILES + extra:
        path = src / rel
        if path.is_dir():
            shutil.copytree(path, target/rel, ignore=shutil.ignore_patterns(
                '.git', '__pycache__', '*.pyc', '.DS_Store', '.env*'))
        elif path.is_file():
            shutil.copy2(path, target/rel)
        elif rel in FILES or name == 'real-estate-reels':
            raise ValueError(f'Missing skill component: {path}')
    verify(target, name)


def fetch_editx(dest):
    if not shutil.which('git'):
        raise ValueError('Git is required to fetch EditX. Use --editx-source for a local copy.')
    subprocess.run(['git', 'clone', '--quiet', '--no-checkout', EDITX, str(dest)], check=True)
    subprocess.run(['git', '-C', str(dest), 'checkout', '--quiet', '--detach', EDITX_REV], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    base = Path(os.environ.get('CODEX_HOME') or '~/.codex').expanduser()
    parser.add_argument('--dest', type=Path, default=base/'skills',
                        help='Parent directory of the installed skills, default CODEX_HOME/skills')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--only-reels', action='store_true', help='Skip the separate EditX installation')
    mode.add_argument('--editx-source', type=Path, help='Use an existing local EditX checkout offline')
    args = parser.parse_args()
    root = args.dest.expanduser().resolve()
    names = ['real-estate-reels'] if args.only_reels else ['real-estate-reels', 'editx']
    try:
        todo = []
        for name in names:
            target = root/name
            if target.exists() or target.is_symlink():
                verify(target, name)
                print(f'Keeping existing skill at {target}')
            else:
                todo.append(name)
        root.mkdir(parents=True, exist_ok=True)
        # Stage every requested skill before publishing either to the agent.
        with tempfile.TemporaryDirectory(prefix='.reel-install-', dir=root) as tmp:
            work = Path(tmp)
            for name in todo:
                src = SOURCE
                if name == 'editx':
                    if args.editx_source:
                        src = args.editx_source.expanduser().resolve()
                    else:
                        src = work/'checkout'
                        fetch_editx(src)
                if root == src or any((src/part) == root or (src/part) in root.parents
                                      for part in ('agents','assets','references','scripts')):
                    raise ValueError('Choose a skills directory outside the skill source.')
                copy_skill(src, work/name, name)
            for name in todo:
                target = root/name
                if target.exists() or target.is_symlink():
                    raise ValueError(f'Destination appeared during installation: {target}')
                (work/name).rename(target)
                print(f'Installed {target}')
        print('Run check.py from the installed real-estate-reels directory, then reload your agent.')
    except subprocess.CalledProcessError:
        parser.error('Check Git read access to kefamgaya/EditX, use --editx-source, or use --only-reels.')
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
