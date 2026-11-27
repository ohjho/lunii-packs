# Authoring rules: how studio-pack-generator reads a story folder

Checked against the studio-pack-generator 0.5.15 source and a real build
(November 2026). File references are to
[jersou/studio-pack-generator](https://github.com/jersou/studio-pack-generator)
unless they start with `src/lunii_packs/` (this repo).

## Layout

- **The folder you build is the pack, and it holds only the cover.** Its
  `0-item.png` and `0-item.mp3` are what the Lunii shows and says when the
  pack is chosen. Its `metadata.json` sets the pack's title.
- **Put exactly one menu folder inside the pack folder, with everything else
  inside that.** The generator uses only the *first* subfolder of the pack
  folder (or, if it has no subfolders, only the first audio file). Anything
  else at that level is dropped without a warning. See
  [known-issues.md](known-issues.md#2-only-the-first-subfolder-of-the-pack-folder-is-used).
- **Inside a menu folder, each audio file is a story and each subfolder is
  another menu.** Stories and menus can be mixed at the same level, and menus
  can nest as deep as you like.
- **A menu that's the only choice at its level opens by itself.** The single
  top menu always does, so its name works as a spoken prompt, e.g.
  `1-Pick_a_story` says "Pick a story" right after the cover.

How it plays on the device:

1. Pick the pack: the cover picture shows and its title is spoken.
2. Press OK: the top menu opens and says its name.
3. Turn the wheel through the choices. Each shows its picture and says its title.
4. OK on a menu opens it. OK on a story plays it; pause works, the wheel doesn't.
5. When a story ends, the device returns to the list with that story still
   selected. The generator's `--select-next-story-at-end` moves to the next one instead.
6. Home goes back up a level.

Example:

```
Aesop_Fables/                                 ← the pack (cover only)
├── metadata.json                             ← {"title": "Aesop's Fables"}
├── 0-item.png                                ← cover picture
└── 1-Pick_a_story/                           ← the one menu; says "Pick a story"
    ├── 1-the_fox_and_the_crow.mp3            ← a story
    ├── 1-the_fox_and_the_crow.item.png       ← its picture
    ├── 2-the_goose_that_laid_the_golden_eggs.mp3
    ├── 2-the_goose_that_laid_the_golden_eggs.item.png
    └── 3-the_grasshopper/                    ← a submenu
        ├── 0-item.png                        ← the submenu's picture
        ├── 1-the_ants_and_the_grasshopper.mp3
        └── 2-owl_and_the_grasshopper.mp3
```

## Names and titles

Spoken titles and generated pictures come from file and folder names
(`getTitle` in `generate/gen_missing_items.ts`, regex `^[0-9]* *-? *(.*)$`):

| Name | Title |
|---|---|
| `1-the_fox_and_the_crow.mp3` | the fox and the crow |
| `Bedtime_Stories/` | Bedtime Stories |
| `Bedtime-Stories/` | Bedtime-Stories (the hyphen stays) |
| `12 - Three Little Pigs.mp3` | Three Little Pigs |
| `1-3_Little_Pigs.mp3` | 3 Little Pigs |
| `3_Little_Pigs.mp3` | Little Pigs (the 3 is read as an order number) |

- All leading digits, then spaces and one optional `-`, are removed. They only set the order.
- `_` becomes a space. A `-` anywhere else is kept.
- Ordering is natural (`10-` comes after `9-`), so no zero padding is needed.
- Names without spaces work fine. Use `_` wherever a space should be heard.
- **The pack's title** stored in `story.json` (what apps list) is the pack
  folder's name exactly as written, underscores included, unless
  `metadata.json` sets `title`. Its keys are `title`, `description`, `format`,
  `version` and `nightMode`, all optional.
- **The cover's spoken title and generated picture** (when there's no
  `0-item.mp3` or `0-item.png` in the pack folder) come from the **folder
  name**, not from `metadata.json`: `Aesop_Fables` is read "Aesop Fables" even
  if the title is "Aesop's Fables". Record `0-item.mp3` to say it differently.
- **A single story's title** can be overridden with `<story>-metadata.json`
  next to its MP3, containing `{"title": "..."}`. The generated spoken title
  and text picture use it too.

## Picture and narration files

| For | Picture | Spoken title | Where |
|---|---|---|---|
| Pack cover | `0-item.png` | `0-item.mp3` | in the pack folder |
| A menu | `0-item.png` | `0-item.mp3` | **inside** that menu's folder |
| A story | `<story>.item.png` | `<story>.item.mp3` | **next to** the story, same base name |

- Pictures can be png, jpg, jpeg or bmp. Audio can be mp3, ogg, opus, wav or m4a (`utils/utils.ts`).
- **`<story>.png` without `.item` is ignored**, and a plain text picture is
  generated instead.
- Anything missing is generated: spoken titles by text-to-speech, pictures by
  ImageMagick (the title as text), and story pictures from the MP3's embedded
  cover art when there is one (skip with `-m`). Generated files are written
  into your folder and never overwritten on later runs.
- **Missing pictures are easy to overlook**, especially the top menu's
  `0-item.png`: that menu opens by itself, but its picture is on screen while
  its name is spoken. `scripts/pack_items.py report` lists everything that
  will get a generated picture or spoken title (preflight A7).

## Pictures on the device

1. The generator fits each picture inside 320×240, then trims or pads it to
   300×220 on a black background (`-resize 320x240 -background black -gravity
   center -extent 300x220`, `utils/convert_image.ts`). A square picture loses
   a thin strip at the top and bottom and gets black bars at the sides.
2. Importing to a Lunii stretches it to 320×240 and converts it to **16 shades
   of gray** (`src/lunii_packs/api/convert_image.py`).

So:

- Color is lost, and colors of similar brightness (red on green) blend together.
- **Transparent areas turn black.** Dark outlines on a transparent background
  disappear, so flatten such pictures onto white first.
- Simple, high-contrast pictures with bold shapes work best. Landscape 4:3 fills the screen.
- Keep important detail away from the top and bottom edges of square pictures.

## Audio

- The generator converts every story and spoken title to **mono 44.1 kHz MP3**
  and evens out loudness (EBU R128 with a true-peak limiter,
  `utils/convert_audio.ts`). `--skip-audio-convert` turns this off.
- `lunii-packs` keeps mono MP3s as they are (it only strips tags) and
  transcodes anything else with ffmpeg (`src/lunii_packs/api/convert_audio.py`).
- **Neither tool limits file size, length or count.** The only check is free
  space on the device (`src/lunii_packs/api/device_lunii.py`, "Not enough space left").

## Narration voices

Which engine speaks the generated titles (`generate/basic_tts.ts`):

- **macOS:** `pico2wave` if it's installed, otherwise `say`. `say` is called
  without `-v`, so it speaks with the **macOS system voice**. `--lang` doesn't change it.
- **Linux:** `pico2wave`. **Windows:** Windows TTS, or `pico2wave` through WSL.

Ways to get a better voice:

1. **A Premium or Enhanced macOS voice (free).** In System Settings →
   Accessibility → Spoken Content → System voice → Manage Voices…, download an
   English voice marked "(Premium)" or "(Enhanced)", then select it as the
   System voice. To see which are installed: `say -v '?' | grep -i -E 'premium|enhanced'`.
2. **OpenAI TTS (paid; titles are sent to OpenAI).** `--use-open-ai-tts` (`-e`)
   reads the key from `OPENAI_API_KEY`. Avoid `--open-ai-api-key`, which puts
   the key on the command line. `--open-ai-voice` is one of alloy, echo, fable,
   onyx (default), nova or shimmer. `--open-ai-model` is `tts-1` (default) or `tts-1-hd`.
3. **Coqui TTS (local, heavy).** `pip install coqui-tts` (a Python package),
   then `--use-coqui-tts`. The default model (`xtts_v2`) is multilingual and
   defaults to **French**, so add `--coqui-tts-language-idx en`. The voice is
   set with `--coqui-tts-speaker-idx` (default "Abrahan Mack"). CUDA needs an
   NVIDIA GPU, so on a Mac it runs on the CPU.
4. **Record your own.** Drop in `0-item.mp3` or `<story>.item.mp3`, and nothing
   is generated for those titles.

None of these engines can be installed with Homebrew. There's no picoTTS
formula, and Homebrew's `espeak-ng` isn't supported by the generator (checked
November 2026).

Switching voices doesn't change narration that was already generated. See
[known-issues.md](known-issues.md#4-cached-narration-ignores-voice-changes).
