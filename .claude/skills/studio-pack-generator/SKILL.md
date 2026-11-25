---
name: studio-pack-generator
description: Builds a Lunii "Studio"-format story pack (.zip) from a folder of MP3s and optional pictures with studio-pack-generator, run through Deno from JSR (no clone or install) with a bundled dependency pin. Covers the whole authoring flow - a tutorial that explains and creates the story-folder layout when the user has no folder yet, a preflight that checks the folder and offers fixes (picture names, transparent backgrounds, pack title, the one-menu-folder layout, narration voice, grayscale preview), the build itself (command line or web GUI), and a check of the finished zip. Use it whenever the user wants to build, generate, or create a custom Lunii story pack from their own audio, asks how to lay out or name a story folder, asks about pack pictures or the voice that reads menu titles, mentions "studio-pack-generator" by name, asks to turn an MP3 into a Lunii story, or wants its GUI. Always check for Deno, ffmpeg and ImageMagick first - if Deno is missing, stop and tell the user to run `brew install deno`.
compatibility: Requires Deno, ffmpeg (ffprobe) and ImageMagick (magick) on PATH. Recommended install is `brew install deno ffmpeg imagemagick` (macOS/Homebrew). Do not suggest curl-based installers or other package managers unless the user says they're not on Homebrew.
---

# studio-pack-generator

Builds a Lunii story pack with
[studio-pack-generator](https://github.com/jersou/studio-pack-generator): a
folder of MP3s and pictures goes in, and a STUdio-format pack `.zip` comes
out. It always runs straight from Deno's JSR registry with the bundled
[`deno.json`](deno.json). Never clone it, install it globally, or leave out
the `--config`.

Supporting files (paths relative to this skill's base directory, `<skill dir>` below):

- [references/authoring-rules.md](references/authoring-rules.md): how the
  generator reads a folder (layout, names, pictures, audio, voices). **Read it
  before advising on layout.** The generator drops content without warning
  when the layout is wrong.
- [references/known-issues.md](references/known-issues.md): quirks found the
  hard way: the zip-js pin, the first-subfolder rule, in-place edits, the narration cache.
- [references/tutorial.md](references/tutorial.md): walkthrough for users with no folder yet.
- [references/preflight-and-verify.md](references/preflight-and-verify.md):
  the exact commands for preflight, fixes, the preview and the zip check.

## Step 1: Check the tools

```bash
deno --version; command -v ffprobe magick
```

- **Deno missing** (command not found): **stop here.** Don't install it
  yourself, and don't fall back to a `curl | sh` installer or another package
  manager. Tell the user:
  > Deno isn't installed. Install it with `brew install deno`, then let me know and I'll pick this back up.
- **`ffprobe` or `magick` missing:** stop too, and tell the user to run
  `brew install ffmpeg imagemagick` (the generator and preflight both use them).

Then end your turn and wait for the user to confirm.

## Step 2: Is there a story folder?

- If the user gave a folder with audio in it, go to Step 3.
- If they have no folder yet, the folder is empty, or they ask how to set one
  up, offer the tutorial with `AskUserQuestion` ("Walk me through it" / "I'll
  set it up myself"). If they accept, follow
  [references/tutorial.md](references/tutorial.md). It ends with the user
  adding their files, then continues here at Step 3.
- If they decline, ask for the folder's path.

## Step 3: Command line or web GUI

Ask with `AskUserQuestion` (single choice):

- **"Command line"**: build the folder into a pack in one go.
- **"Web GUI"**: launch the local browser-based builder.

Skip this if the user already said which. Both modes need the folder path,
because preflight runs on it first.

## Step 4: Preflight (before every build, in both modes)

Follow [references/preflight-and-verify.md](references/preflight-and-verify.md):

1. **Run the read-only report (A1–A6)** and summarize it: layout (one menu
   folder only), story audio, picture names and transparency, pack title, and
   narration voice.
2. **Offer the fixes that apply** in one multi-select `AskUserQuestion`:
   rename story pictures to `.item.png`, put transparent pictures on white,
   add the pack title to `metadata.json`, move everything into one menu
   folder. Also offer the **grayscale preview** (C) whenever there are pictures.
3. **Back up before changing anything (B0):** copy the files each chosen fix
   touches to `<parent>/_originals/<pack>/`. Then apply only the fixes the
   user picked, and run the report again to confirm.
4. **Voice (A6):** say which voice will read the menu titles, and offer to
   keep it, switch to a Premium macOS voice, or (only if `OPENAI_API_KEY` is
   set) use OpenAI TTS. If the voice changes, reset the generated narration
   and plan to run with `--skip-read-tts-cache`.

## Step 5: Ask before building (always)

The generator rewrites files inside the user's folder, so never run it
without an explicit go-ahead. Tell the user what it will do:

- convert their MP3s (to mono) and pictures (to 300×220) in place, keeping each original as `<file>.bak`;
- generate any missing spoken titles and pictures, plus `__skip-convert`
  markers, `0-config.json` and `thumbnail.png`;
- write `<folder>--<UTC date and time>.zip` next to the folder.

Then ask with `AskUserQuestion` ("Build it" / "Not yet").

## Step 6: Build

Command line:

```bash
deno run -A --no-lock --config "<skill dir>/deno.json" jsr:@jersou/studio-pack-generator "<pack folder>"
```

Add `--skip-read-tts-cache` and/or `-e --open-ai-voice <voice>` if Step 4
called for them. It runs to completion (the first run also downloads its
dependencies) and ends with
`Done (… sec) : <folder> → <folder>--YYYY-MM-DD--HH-MM-SS.zip`.

Web GUI (keeps running, so start it in the background, using your bash tool's
background option if it has one):

```bash
nohup deno run -A --no-lock --config "<skill dir>/deno.json" jsr:@jersou/studio-pack-generator --gui \
  > /tmp/studio-pack-generator.log 2>&1 &
```

Tell the user to open `http://localhost:5555` (a tab may open by itself) and
build the folder that was preflighted. The log is at `/tmp/studio-pack-generator.log`.
Do Step 7 once they say the build is done.

If loading fails with `Unknown export './data-uri'`, the `--config` was left
out. For any other loading error, see
[known-issues.md](references/known-issues.md#1-the-plain-run-command-fails-unknown-export-data-uri).

## Step 7: Check the zip (after every build)

Run the zip check (section D of
[references/preflight-and-verify.md](references/preflight-and-verify.md)).
Show the menu tree and confirm that the number of stories matches the audio
files in the folder and that no files are missing. If stories are missing,
the cause is almost always the first-subfolder rule.

## Putting the pack on the device

This skill only builds the pack. To install it, use this repo's CLI:

```bash
uv run lunii-packs --pack-import "<pack folder>--YYYY-MM-DD--HH-MM-SS.zip"   # add --key <file> for a Lunii v3 (fw 3.2.2+)
```

If `lunii-packs --list` finds no device on a Mac with an Apple chip, see the
Apple-chip note under "Worth knowing" in the repo's README. A Lunii that
wouldn't mount on an M2 Mac worked from an Intel Mac, and Lunii's support
article covers it.

## Notes

- `-A` grants all permissions, which the generator needs: it reads and writes
  the folder, downloads its dependencies, and serves the GUI.
- Runs after the first one are faster, because Deno caches the module and
  the generator caches spoken titles.
