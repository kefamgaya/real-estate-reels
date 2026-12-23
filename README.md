![Real Estate Reels by Kepha14. A pin marks a sample plot as the Swahili captions animate.](docs/preview.gif)

# Real Estate Reels

A standalone skill for editing vertical property videos. Give it a presenter clip or a land tour. It identifies useful site footage, times camera moves and pink-and-white captions to the speech, and mixes recorded music and sound effects.

**[Download the ChatGPT skill ZIP](https://github.com/kefamgaya/real-estate-reels/releases/latest/download/real-estate-reels.zip)** · [Skill instructions](SKILL.md) · [Audio guide](references/audio.md) · [Local installation](#install-on-a-computer)

## Install in ChatGPT

1. Download **real-estate-reels.zip** from the link above. Keep it zipped.
2. If skill uploads are enabled in your workspace, go to **Plugins → Skills → Add → Upload from your computer**. Choose the ZIP and follow the review prompts.
3. Start a chat, attach your footage if your workspace supports it, and ask for the edit below.

> Use Real Estate Reels to edit my attached clip. Keep the original language. Time the zooms to my gestures, use pink and white captions and add recorded music and effects from the skill. Check the voice in both ears.

The upload contains the instructions, fonts, recordings and helper scripts. It needs no second skill, GitHub login, Drive connection or audio-generation service. You do not need to run the desktop installer inside ChatGPT.

Workspace administrators can control access to uploads. See [OpenAI’s ChatGPT Skills guide](https://help.openai.com/en/articles/20001066-skills-in-chatgpt). Producing a finished MP4 requires an environment that can read the footage and run a video editor. If your session cannot render media, the skill can still prepare a timed edit plan and captions. Installing a skill does not add an execution environment.

## What comes with the skill

| Included | How it works |
| --- | --- |
| Presenter and listing workflows | Keep the explanation on camera, or match the specific plot, access road and terms to the actual site footage. |
| Camera and type | Animate continuous pushes and pullbacks. Use Montserrat Bold and ExtraBold with pink Instrument Serif Italic accents. |
| Two instrumental passages | Recorded Bach piano performances by Kimiko Ishizaka. Choose measured arpeggios or a brighter rhythm. [Music sources](assets/audio/music/SOURCES.md) |
| Five recorded effects | Mechanical key tap, switch click, camera shutter, page turn and stick swish. [Recording sources](assets/audio/foley/SOURCES.md) |
| Audio controls | Spot cues, lower music around amounts, center a one-sided mic and check the exported channels. A silent land tour can use recorded music and effects with no narration. |

Both piano excerpts and all five effects come from sources marked CC0. No synthesized audio is used. Your own approved recordings can take priority. If an optional library is unavailable, the skill can supply music and effects independently for each missing layer. The complete workflow is in [the sound guide](references/audio.md).

## Install on a computer

For an agent that can run shell commands, paste this prompt.

> Install the standalone real-estate-reels skill from https://github.com/kefamgaya/real-estate-reels. Read README.md and inspect install.py. Use my agent’s skills directory and preserve existing installations. Prepare the Python dependencies in a virtual environment, check FFmpeg and run the installed check.py --smoke. Report the install path, render result, music count and effects count. Do not install any companion skills.

The helpers use Python 3.10+, NumPy, Pillow, OpenCV, FFmpeg and ffprobe. Use an FFmpeg build with libx264, AAC, libass and ebur128. Clone or extract the repository once. The installer copies local files and never fetches a companion. For a fully offline install, have the runtime dependencies available in advance.

### macOS or Linux

```sh
git clone https://github.com/kefamgaya/real-estate-reels.git
cd real-estate-reels
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
skills="${CODEX_HOME:-$HOME/.codex}/skills"
python install.py --dest "$skills"
python "$skills/real-estate-reels/check.py" --smoke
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
& $python (Join-Path $skills "real-estate-reels/check.py") --smoke
```

For another host, change `--dest` to the parent of its skills folders. Keep the virtual environment and use its interpreter for the helpers. Reload the agent after installation. An agent with no registry can read [SKILL.md](SKILL.md) directly from a local checkout.

The [offline check](check.py) loads the fonts, validates recording fingerprints and checks the codecs. The smoke test renders a temporary 12-frame pattern, measures zoom movement and caption colors, mixes a recorded piano excerpt and a physical click, then checks the AAC channels. No personal footage is involved.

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

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Skill upload is unavailable | Check your workspace’s skill settings or use the local installation above. |
| Music or effects are missing | From the skill folder run `python scripts/score.py --inventory --bundled-only`. Restore the full package if a file is missing or changed. |
| Voice comes through one ear | Inspect the original mic before mixing with `python scripts/dialogue.py cut.mp4`. Follow the [channel instructions](references/audio.md#1-protect-the-real-voice). |
| Python cannot import cv2, PIL or numpy | Use the same virtual environment for pip, the check and the renderer. |
| FFmpeg lacks a filter or encoder | Inspect `ffmpeg -filters` and `ffmpeg -encoders` for ass, ebur128 and libx264. |
| An existing installation is skipped | The installer preserves existing skills. Test the updated package in a fresh folder and back up your local media index before switching. |

## Media and privacy

See [Montserrat](assets/fonts/Montserrat-OFL.txt) and [Instrument Serif](assets/fonts/InstrumentSerif-OFL.txt) for font licenses. The demo uses an illustrative parcel diagram. No client footage, private tracks or credentials are included. Store project files, media indexes and exports outside the repository.
