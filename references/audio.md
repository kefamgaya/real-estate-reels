# Recorded music and sound effects

Run this workflow for every styled reel. Use the available recordings and local tools. No other editing skill, account, web access or remote sound library is required.

## 1. Protect the real voice

Finish the speech cut first. Keep picture and sound linked, preserve the last syllable and listen through every join. Keep different speakers and intentional location ambience on separate tracks. Mark the final duration, first clear word, gestures, list items, numbers, changes of subject and closing action. Keep these times fixed when choosing music.

Listen to the left and right channels separately. A two-channel file may contain a voice on only one side. On a single-mic take, send the clean mic to both ears. A second quiet channel may be a safety take. Never boost an empty channel. For two coherent channels, check that summing them preserves the voice. Never center an already mixed soundtrack as a shortcut.

In the examples, run commands from the directory containing SKILL.md and set `JOB` to a writable project folder. Use fresh filenames. In a hosted session, locate the actual resources, use available file tools and return the media in the conversation. Do not depend on a desktop path.

```sh
python scripts/dialogue.py "$JOB/cut.mp4"
python scripts/dialogue.py "$JOB/cut.mp4" --output "$JOB/voice.wav"
```

The [dialogue helper](../scripts/dialogue.py) can recognize a nearly empty side. For ambiguous inputs, listen before choosing `--use left`, `--use right` or `--use both`. Skip this step for a genuinely silent property tour.

## 2. Find recordings without a second skill

Run `python scripts/score.py --inventory --bundled-only` to list the included music and effects. They are already trimmed and tagged. Read [the index](../assets/audio/index.json) for cue names, start times, durations, attack offsets and file fingerprints. Missing optional sources must never stop selection of other layers.

1. Respect the user's specific track, silence, no-music, no-effects or library-only instructions. Keep recordings the user already approved across revisions. Use only real recorded music, voices, effects and ambience. Exclude synthesizers, MIDI, generated tones, artificial swells, generated speech and files of uncertain origin. Mute incidental sound on imported overlays.
2. If the user supplies audio, check project files, attachments and the [saved index](../assets/media-library.json). For a link, use authorized file access, retrieve the recording, listen to it and keep a local project copy. A link, title or extension alone cannot establish content or rights. Do not send private video to a sound provider.
3. If EditX is explicitly available, its known recordings can be considered with `--editx /path/to/editx --private-review` for a private audition. Never install it to complete a reel. Never require its guides, scripts, private links, synthesized library or default renderer. When an optional recording is missing, incompatible or unavailable for publication, choose the included alternative for that layer. If the user locked a specific missing recording, flag it and keep that layer open.
4. Use the included [piano performances](../assets/audio/music/SOURCES.md) and [recorded effects](../assets/audio/foley/SOURCES.md) for any remaining matching cues. These sources carry CC0 dedications. If nothing fits a particular moment, preserve speech and natural sound. Do not fabricate a replacement.

## 3. Choose a score by ear

Match the energy of the delivery to the action on screen. Compare two passages at similar loudness under the hook, densest sentence and payoff. Choose one coherent bed. Randomize only between equally good fits. Use a new passage if the previous reel would sound repetitive. Preserve the selected IDs for subsequent edits.

| Story | Starting choice | What to listen for |
| --- | --- | --- |
| Calm education, document advice, reflective land tour | `prelude-c-major` | Warm arpeggios under speech, space around qualifications |
| Brisk explanation, friendly pitch or a sequence of features | `prelude-f-sharp-major` | Short piano attacks that leave consonants audible |
| Strong emotion or sensitive information | Drop the bed or use location sound | A quiet moment that gives the statement space |
| A particular genre requested by the user | A matching approved recording | Use an authentic recording and preserve its character |

The two included excerpts last about 45 seconds each. For longer videos, score a section, end on a phrase and let ambience carry another section. A second suitable recording can follow at a genuine change of subject. Do not force an arbitrary loop. For a short clip, slide the musical passage to the reveal and choose the cleanest ending.

## 4. Time each effect

Work from the most important moment back toward the hook. Cut a music excerpt, find its first pulse, phrase changes, loud notes and quiet pockets. Inspect `timeline_beats` for candidate piano attacks, then listen. Irregular phrases do not need a rigid tempo. The music moves to the spoken action. Never move a price or gesture to make a downbeat fit.

| Visible event | Included recording | Starting timing |
| --- | --- | --- |
| A headline, list entry or amount | `key-tap` | Around 0.13 s after a headline starts, 0.19 s after a list entrance, 0.11 s after an amount appears |
| Pin, icon or invitation | `switch-click` | At the marker's landing, typically 0.15 s after entry |
| A real image appears | `shutter` | With the photo change, once per sequence |
| Zoom out, site reveal, change of section | `stick-swish` | Let the audible sweep peak as the move settles |
| Deed, site plan or map | `page-turn` | Let the turn resolve as the document becomes readable |

Keep quick clusters separate from quiet bridges. On a presenter reel, follow the first finger count, the main amount and the final action. On a showcase, preserve useful site sound and prioritize the entrance, property reveal, road, area and price. Avoid an effect for every word, and skip a hit if an existing musical accent already does the job.

The [selector](../scripts/score.py) can spot events from the [motion timeline](motion.md). Choose the actual topic, mood and cut duration in seconds. This example uses the included pack only.

```sh
python scripts/score.py --topic advice --mood confident --duration 32.4 \
  --graphics "$JOB/cues.json" --moves "$JOB/moves.json" --bundled-only \
  --output "$JOB/plan.json"
```

Omit either timeline if it is unavailable. For hand-timed events use `--events "$JOB/events.json"` instead of `--graphics` and `--moves`. The following example locks the price and lets a transition move by up to 50 ms toward a nearby musical accent.

```json
[
  {"at":1.25,"cue":"reveal","move_ms":50},
  {"at":3.10,"cue":"pin"},
  {"at":5.40,"cue":"amount","id":"key-tap","gain_db":-2}
]
```

- `at` is the desired audible attack. `in` is a trim measured from the recording start. `peak` is the attack offset within that trim. The [mixer](../scripts/mix_audio.py) automatically begins playback at `at - peak`. Do not subtract the offset twice. A cue crossing the opening is trimmed.
- `--music-id` selects a particular compatible passage. `--music-at` delays it. Use `--no-music`, `--no-sfx`, or `--seed` as needed. For speech alone, use the centered dialogue directly.
- Inspect the chosen recordings, `unmatched` and `unavailable` before rendering. If there is no selection, the helper writes the gaps and exits 1. Adapt the cue or leave the gap quiet. Never describe an unrendered suggestion as a completed mix.

## 5. Export and verify

Use a clean, aligned H.264 picture and matching dialogue stem. For a silent tour substitute a single hyphen for the first argument, in place of the WAV. This uses the plan duration and the recordings alone. For audio-only output, omit `--picture`.

```sh
python scripts/mix_audio.py "$JOB/voice.wav" "$JOB/plan.json" "$JOB/mix" \
  --picture "$JOB/picture.mp4"
python scripts/dialogue.py "$JOB/mix/final.mp4" --check
```

The mixer replaces the picture’s existing sound. Start music roughly 19 dB below speech. Match effect levels by ear against nearby speech. Use the plan's `duck` rows to reduce music around prices, names and the final action. Each row gives start, end and positive dB reduction. Listen through the first word, every transition, dense speech and the ending. Correct any masked syllable or abrupt tail.

Check 48 kHz stereo AAC, left alone, right alone and mono. Aim around −14 LUFS integrated and below −1 dBTP on the encoded file. The check flags a level gap over 1 dB or weak correlation. Inspect the dialogue stem separately to catch music hiding an empty mic. Retain the dialogue, music, effects, mix WAVs and cue log for revisions. Return the finished MP4 and mention recording choices and any omitted layer.

## Add a project library

Use `--library "$JOB/reel-media.json"` instead of `--bundled-only` for user recordings with automatic local fallback. Repeat the flag for more indexes. Use `--no-bundled` for library-only requests. Keep project-specific files, permissions and expiring links out of the skill. Record local paths relative to the JSON file or as absolute paths. Tag by topic, mood, cue and actual usage permission after listening. Example only.

```json
{
  "tracks": [
    {"id":"guitar","kind":"music","source":"media/guitar.wav","origin":"recorded","synthetic":false,"usage":"cleared","topics":["land"],"moods":["warm"],"in":4,"duration":38},
    {"id":"gate","kind":"sfx","source":"media/gate.wav","origin":"recorded","synthetic":false,"usage":"cleared","cues":["reveal"],"peak":0.12}
  ]
}
```

For each effect use a matching event name. Record approved publication use as `cleared`. Use `review` for authorized private auditions only and pass `--private-review` to both commands. Unknown permission and synthetic flags are excluded. The [single-asset selector](../scripts/pick_media.py) also supports a specific supplied voice take or a silent visual overlay. Verify the exact speaker, line, subject and property. Keep the original speaker by default.
