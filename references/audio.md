# Get music and sound effects from EditX

Use this workflow on every styled real estate edit. The agent handles discovery, audition, selection, placement, mixing and export. Keep the user's original dialogue. Honor silence, library-only or specific-track instructions.

## Load EditX each time

Run from the real-estate-reels directory with Python 3, NumPy, FFmpeg and FFprobe. Keep all job files in the project folder, shown here as `$JOB`.

```sh
python3 scripts/editx_audio.py --inventory
```

1. The [selector](../scripts/editx_audio.py) finds EditX beside this skill or under `~/.codex/skills/editx`. Use `EDITX_SKILL` or `--editx /path/to/editx` for another installation. Read the paths in `guides`. Follow “Score the performance” in EditX's SKILL.md, the scene and source notes in references/music.md and “Choose by action”, “Sync cuts and effects” and “Mix and delivery” in references/sound.md. Use its guidance for audio only.
2. Use EditX’s local `assets/music/`, `assets/music/markers/` and `assets/shortlist/` first. The [auditioned cuts](../assets/editx-audio.json) point to existing files and timings. Checksums detect replacements. These cuts are starting options, never a fixed soundtrack. Listen to the chosen passage on each edit.
3. Inspect other available recordings for the actual subject. Inventory lists additional and excluded files separately from usable cuts. When a file is missing, follow the source link beside the matching track in EditX’s music guide or the numbered Drive folder for that WAV under “Choose by action”. Use the connected Drive tools for authorized files. Retrieve the actual audio, check its content and keep it local to the project. If EditX is unavailable, use the saved collection and supplied links. Do not make the user tag or resubmit accessible files.
4. Verify how each new recording was made, audition it and record the appropriate trim and tags in the project library below. Check file metadata as well as recording notes. Pass that index with `--library "$JOB/reel-media.json"`. Repeat for multiple libraries. The selector also reads [the saved library](../assets/media-library.json). Keep unrelated entries intact. Links alone are retrieval hints. The mixer needs actual files.
5. Exclude synthesized audio on every pass. Skip EditX’s generated scores Blue Pencil and Latent, synthetic MP3s, `assets/synth/`, the Kenney interface pack with GameSynth sounds, automated synthesis in EditX's soundtrack renderer and synthetic fallback sounds. Keep unverified origins out of selection. Mute audio embedded in visual overlays. Use only recorded dialogue, music, natural ambience and recorded effects.

## Spot and render the score

For a private edit, use `--private-review` on both planning and mixing to include the user's review recordings. EditX lists its supplied Drive MP3s and WAVs as unverified for publication. For publication omit that option on both commands, use recordings cleared for that use and keep any private audition distinct. Never copy library media into the skill ZIP.

- Compare two suitable passages under the hook, busiest line and ending when available. Keep one cohesive bed. Match mood to delivery and topic. Change passages on a new job when alternatives fit, save the chosen IDs and timings for revisions and respect explicit choices.
- On presenter edits, follow stressed words, list markers, amounts, icon arrivals and the closing action. On a listing, listen to the site sound first. Support a wide reveal, location pin, area and price. Give the voice room between accents. Keep intentional quiet.
- If the visual timeline uses [motion cues](motion.md), pass its JSON for automatic spotting. Otherwise write an `events.json` array such as `[{"at":1.25,"cue":"reveal"},{"at":4.6,"cue":"price"}]` and use `--events` in place of `--graphics`. Times are seconds from the final cut. For a picked effect, include its `id`. Use `--music-id` to lock a bed, `--music-at` to delay it and `--seed` for a repeatable draw. Use `--no-music` or `--no-sfx` for a single layer.
- For tracks with `markers`, read the selected marker file and use EditX’s `scripts/beat_sync.py` with `--beats`, `--music-in`, `--timeline-in`, `--duration` and `--fps` set to the actual cut. Listen for accents and swells. Move music before speech. Keep word and gesture cues locked. Align the effect's audible attack to the picture. The mixer subtracts the `peak` delay automatically.

Example for a private review. Set the actual duration, topic and mood. Use new output paths for each revision. Prepare the clean speech stem as described below.

```sh
python3 scripts/editx_audio.py --topic advice --mood confident --duration 32.4 \
  --graphics "$JOB/cues.json" --private-review --output "$JOB/plan.json"
python3 scripts/mix_audio.py "$JOB/voice.wav" "$JOB/plan.json" "$JOB/review" \
  --picture "$JOB/picture.mp4" --private-review
python3 scripts/dialogue.py "$JOB/review/final.mp4" --check
```

Inspect the plan before mixing. Check `unmatched` and `unavailable`, audition alternatives, and refine cue times or gain. The selector favors cleared matches and randomizes among equal fits. With no match, the plan explains the gap and the selector exits 1. Keep usable layers. Respect the user's original audio when no addition fits. Never fill gaps with generated sound.

The [mixer](../scripts/mix_audio.py) takes a centered dialogue WAV and the plan. It writes 48 kHz stereo dialogue, music, effects, mix and an exact cue log to a fresh directory. With a matching H.264 picture, it replaces the existing sound with the new mix in final.mp4. Leave off `--picture` for audio alone. The bed starts about 19 dB under speech, fades at the boundaries and ducks around marked amounts and invitations. Adjust `duck` with rows of start seconds, end seconds and positive dB reduction. Check each rendered layer, voice clarity, peak level and both ears. Keep stems with the project. Mention the track, effects and any usage limitations at handoff.

## Keep speech in both ears

From the skill directory, use [the dialogue helper](../scripts/dialogue.py) on the timed dialogue before adding any other sound. It needs NumPy, FFmpeg and FFprobe. Use a fresh WAV path. The first command inspects the mic, the second saves a centered dialogue stem and the third checks the exported mix.

```sh
python3 scripts/dialogue.py cut.mp4
python3 scripts/dialogue.py cut.mp4 --output voice.wav
python3 scripts/dialogue.py final.mp4 --check
```

For a single active mic with a silent partner, copy the clean side to both channels. The helper can identify a near-silent side or a mono input. For two active mics, an ambient channel, strong imbalance or phase problems, audition each channel and use `--use left` or `--use right` for the clean voice. Use `--use both` for coherent matching dialogue. Retain separate speakers and intentional stereo ambience on their own tracks. Do not fold an already mixed soundtrack into the dialogue stem.

Check the centered stem by itself. Deliver two-channel AAC at 48 kHz. Check the actual encoded output left alone, right alone and in mono, including the last word. The export check flags a level gap above 1 dB or weak correlation for spoken reels. Check for speech on each side even when balanced music masks an empty mic channel. Fix a failed check at the dialogue stem and re-export. Aim near −14 LUFS integrated for this style with peaks below −1 dBTP.

## Accept links without making the user tag them

First check the user's current instructions, project media and [saved library](../assets/media-library.json). Respect a named track or a request for clean dialogue. When given links, resolve each accessible file or folder using the appropriate service. Audition the actual sound before selection. A page, preview, expired link or mislabeled file does not establish that the media is usable. For inaccessible choices, identify the exact missing file and ask for an accessible link only when needed.

Build an index from the available material. Resolve local paths relative to the library JSON file. Keep stable share links for retrieval, then give the mixer downloaded local paths. Record an excerpt with `in` and `duration` in seconds. For effects, also set `peak` to the audible attack offset from the trimmed start. Optional `gain_db` adjusts a cue. Keep expiring access tokens and credentials out of shared files and responses. Use a project-local `reel-media.json` for this job. When the user supplies links as a reusable collection for this skill, merge stable references and tags into `assets/media-library.json` alongside existing entries, preserving unrelated tracks. For future jobs, combine that collection with current project tracks after filtering for availability, duplicates and the user's scope. Keep private client material project-local.

Record one object per selectable asset. Mark audio with `"origin":"recorded"` and `"synthetic":false` only after checking its source. Set usage to `cleared` for approved uses or `review` for private listening. Unknown audio is excluded. Use visual effects with their audio muted. IDs must be unique. Example format only, with illustrative paths and tags.

```json
{
  "tracks": [
    {"id":"field-a","kind":"music","origin":"recorded","synthetic":false,"usage":"cleared","source":"media/field-a.wav","topics":["land"],"moods":["calm","hopeful"]},
    {"id":"lift-2","kind":"sfx","origin":"recorded","synthetic":false,"usage":"cleared","source":"media/lift-2.wav","topics":["any"],"moods":["hopeful"],"cues":["reveal","rise"]},
    {"id":"light-flash","kind":"effect","source":"media/flash.mov","topics":["land"],"moods":["energetic"],"cues":["whip"]},
    {"id":"take-b","kind":"voice","origin":"recorded","synthetic":false,"usage":"cleared","source":"media/take-b.wav","topics":["land"],"moods":["hopeful"],"cues":["site7-line4-en"]}
  ]
}
```

Classify vocal pops, breaths, exclamations or spoken sound effects as SFX when they serve as accents. Choose a voice take only when the user wants a voice track and the recording has the correct speaker, language, exact words and property. A narration take's cue ID refers to one approved line. Keep the existing presenter by default. Tag visual overlays and transitions as kind `effect`. Preview them, confirm their direction and compositing method, then match their event to the movement in the cut. Keep locked effects, natural speech and other mandatory media out of random selection.

## Match first, randomize second

Infer a topic from the story and mood from delivery, pacing, light and intended response. Use the same vocabulary for the job and the library. A speaker can be calm while discussing a deal. Examples are starting points.

| Story and delivery | Music to audition | SFX opportunities |
|---|---|---|
| Confident agent advice | Clean rhythmic pulse with space for speech | Soft tick on an icon, swish on a title exchange |
| Quiet land tour | Warm, spacious instrumental | Subtle ambient texture, soft rise into a wide view |
| Development possibilities | Building cinematic rhythm | Low impact on a reveal, restrained machinery on a concept |
| Energetic offer | Brisk, clear beat | Short sweep into the location, light accent on a price |

For individual assets or visual effects, pass the actual index path to [the selector](../scripts/pick_media.py).

```sh
python3 scripts/pick_media.py /path/to/reel-media.json --kind music --topic land --mood hopeful
python3 scripts/pick_media.py /path/to/reel-media.json --kind sfx --topic land --mood hopeful --cue reveal
python3 scripts/pick_media.py /path/to/reel-media.json --kind effect --topic land --mood energetic --cue whip
```

The helper only selects metadata. By default it accepts only checked and cleared recordings. Add `--private-review` to allow reviewed recordings tagged `review` for a separate private audition. It never bypasses the recorded-audio filter. It rejects conflicting tags, prefers exact matches over generic tags, then draws randomly among ties. Missing tags, `any` or `*` are generic. Use them only for genuinely flexible tracks. Voice, visual effects and SFX need an explicit matching cue. For another variation use `--exclude` followed by previous IDs if alternatives exist. For reproducibility save the chosen IDs and timing. An optional `--seed` repeats a choice for an unchanged index. Keep approved picks across revisions unless the direction changes.

Exit 0 gives a selected track. Exit 1 means no suitable track. Exit 2 means invalid arguments or index. Correct malformed entries, then retry. If a selection is unusable, exclude its ID and try the remaining eligible pool. Stop when exhausted. Do not invent audio links or claim a track was mixed when only suggested.

## Mix to the picture

Use one coherent bed through related shots. Time a soft sweep to peak as a visible zoom settles, or a short tick to the completion of an icon. Pick a few accents and leave space between them. Leave the visual accent silent if a recorded effect is unavailable. Respect any library-only or dialogue-only request. Let a sentence begin over the preceding aerial if it bridges the cut. Place accents at the moment the word, icon or reveal lands. Avoid a sound on every caption. Duck competing frequencies and volume around dialogue, keep important numbers clear and avoid clipping. Audition the actual export on headphones and at low volume. Trim or fade the tail deliberately.
