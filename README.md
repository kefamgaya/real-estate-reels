![Real Estate Reels by Kepha14. A pin marks a sample plot as the Swahili captions animate.](docs/preview.gif)

# Real Estate Reels

An editing skill for AI agents working with property videos. Give the agent a talking-head clip, a plot tour or both. It selects a presenter or listing edit, times camera moves to the speech, and adds pink and white captions. It uses [EditX](https://github.com/kefamgaya/EditX) to find recorded background music and sound effects.

[Install](#install-both-skills) · [Try a reel](#try-a-reel) · [Audio](#how-the-audio-works) · [Troubleshooting](#troubleshooting) · [Skill instructions](SKILL.md)

## Give this to your AI agent

Copy the following message into an agent with Git access and a terminal.

> Install real-estate-reels from https://github.com/kefamgaya/real-estate-reels. Read the README and inspect install.py first. Use my agent’s skills directory. Preserve existing installations. Use a Python 3.10+ virtual environment for requirements.txt and check FFmpeg and ffprobe. If I have access to https://github.com/kefamgaya/EditX, install both skills and run the installed check.py with --require-editx --smoke. Otherwise use --only-reels and run check.py --smoke. Report the install paths and test result. Use recorded audio only. Keep client media local.

**Real Estate Reels is public.** [EditX](https://github.com/kefamgaya/EditX) is a separate, private companion. The public skill includes fonts, camera moves, captions, motion graphics and audio mixing with your own recordings. An agent without a skill registry can use a local checkout by reading [SKILL.md](SKILL.md) and following the linked guides.

## Public quick start

For Codex on macOS or Linux, run these commands with Python 3.10+, Git and FFmpeg installed. No GitHub sign-in is required.

```sh
git clone https://github.com/kefamgaya/real-estate-reels.git
cd real-estate-reels
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python install.py --only-reels
python "${CODEX_HOME:-$HOME/.codex}/skills/real-estate-reels/check.py" --smoke
```

For Windows or a custom skills directory, use the corresponding commands below with `--only-reels` on the install command and `--smoke` alone on the check. Reload your agent after installation.

## Install both skills

This option requires read access to the private EditX repository or an existing local copy. Keep credentials in your Git credential manager. You need Git, Python 3.10 or later and FFmpeg with `ffprobe`, `libx264`, AAC and the `ass` subtitle filter. The Python dependencies are NumPy, OpenCV and Pillow. The fonts are included.

### Codex on macOS or Linux

Run these commands in a working folder outside your skills directory.

```sh
git clone https://github.com/kefamgaya/real-estate-reels.git
cd real-estate-reels
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt

skills="${CODEX_HOME:-$HOME/.codex}/skills"
python install.py --dest "$skills"
python "$skills/real-estate-reels/check.py" --require-editx --smoke
```

### Windows PowerShell

```powershell
git clone https://github.com/kefamgaya/real-estate-reels.git
Set-Location real-estate-reels
py -3 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
$base = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$skills = Join-Path $base "skills"
& $python install.py --dest $skills
& $python (Join-Path $skills "real-estate-reels/check.py") --require-editx --smoke
```

Keep the virtual environment. Run the editing scripts with its Python interpreter. Reload the agent or begin a fresh session to discover the two skills.

### Other agents and offline installs

Use the same Python environment. Set `--dest` to the **parent folder** where your agent looks for skills. The installer creates two sibling folders, each with a `SKILL.md` entry point.

```text
<skills directory>/
├── real-estate-reels/
│   ├── SKILL.md
│   ├── check.py
│   ├── assets/
│   ├── references/
│   └── scripts/
└── editx/
    ├── SKILL.md
    ├── assets/
    └── references/
```

| Situation | Command from the repository root |
| --- | --- |
| Custom skills directory | `python install.py --dest /path/to/skills` |
| EditX already downloaded | `python install.py --dest /path/to/skills --editx-source /path/to/EditX` |
| Only the reel skill | `python install.py --dest /path/to/skills --only-reels` |
| Test a standalone install | `python /path/to/skills/real-estate-reels/check.py --smoke` |

The [installer](install.py) uses the local reel files and a [tested revision of EditX](https://github.com/kefamgaya/EditX/tree/1b22b8f9bc2e06ee3ba4de3c04378552e0f3df91). It skips an existing skill with the expected name and stops on a conflicting folder. For an offline setup, obtain both checkouts and the Python dependencies in advance. You can also point `EDITX_SKILL` to an existing EditX folder.

### Verify the installation

The [offline check](check.py) loads the fonts and dependencies, checks the FFmpeg codecs, and reports the EditX path and eligible cuts. With the tested revision it finds **two music excerpts and five effects cuts**. The `--smoke` option renders 12 silent test frames and measures zoom movement and both caption colors. It needs no client video. The `--require-editx` option makes a missing library fail the check.

## Try a reel

**Presenter advice**

> Use $real-estate-reels on this Swahili video. Keep the speaker’s voice, reveal each step as she counts, and push in when she says an amount. Export a vertical MP4 and keep the editable cues.

**Land or deal showcase**

> Use $real-estate-reels to edit this plot tour. Match the road and site shots to the spoken claims. Tell me exactly where more footage would help. Keep “starting from” with the price and leave the final invitation readable.

**An edit plan before rendering**

> Read the real-estate-reels skill and give me a timecoded camera, caption, B-roll and audio plan for this clip. Wait for me to request the render.

| Editing decision | Guide |
| --- | --- |
| Presenter framing, hand gestures and timed push-ins | [Presenter](references/presenter.md) |
| Land footage, access roads, plans and prices | [Showcase](references/showcase.md) |
| Eased zooms, list circles, prices and icons | [Motion timeline](references/motion.md) |
| Montserrat Bold and ExtraBold, Instrument Serif Italic, pink `#FF4097` and white `#FFFFFF` | [Captions](references/caption-tools.md) |
| Selecting recordings, timing effects, ducking and checking both channels | [Audio workflow](references/audio.md) |

## How the audio works

Use **real-estate-reels** as the entry point for property work. It reads EditX’s guides, looks up existing recordings and excludes synthesized audio. The companion stays separate so its library can be managed independently. The reel workflow keeps the voice centered, times effects to visible events and writes separate dialogue, music, effects and mix files.

Run `python scripts/editx_audio.py --inventory` to see available recordings and missing assets. With a custom install, run it from the **installed** real-estate-reels folder. The [cut list](assets/editx-audio.json) contains timings and file fingerprints. The audio files remain in EditX.

The supplied EditX selections have unverified publication rights. For a private audition, use `--private-review` on both selection and mixing. For a publishable edit, use recordings cleared for that project. See the [project library format](references/audio.md#accept-links-without-making-the-user-tag-them) to supply your own. Keep footage, transcripts, private links and exports outside Git.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Git says the repository is missing | Check read access to the private EditX repository. Use `--only-reels` if EditX is unavailable. |
| Python cannot import `cv2`, `PIL` or `numpy` | Use the virtual environment’s Python for both pip and the agent’s scripts. |
| No `ass` filter or `libx264` encoder | Check `ffmpeg -filters` and `ffmpeg -encoders`. Install a build with libass and x264. |
| EditX reports zero cuts | Check the path, run the inventory command and inspect `unavailable`. Files changed since review need a new audition. |
| A voice comes through one ear | Run `python scripts/dialogue.py cut.mp4` on the clean recording. Follow the [channel repair steps](references/audio.md#keep-speech-in-both-ears) before mixing. |
| A second install skips a folder | Existing skills are preserved. For an update, pull the checkout with `git pull --ff-only`, install to a fresh directory, test it, and back up your prior skill and media index before switching. |

## Fonts and media

The font files include the [Montserrat license](assets/fonts/Montserrat-OFL.txt) and [Instrument Serif license](assets/fonts/InstrumentSerif-OFL.txt). The animated example above uses a fictional parcel diagram. This repository contains no client footage, reference stills or soundtrack files.
