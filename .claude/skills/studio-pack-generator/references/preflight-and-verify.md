# Preflight and zip check: exact commands

These commands work in both zsh and bash. Set these first:

```bash
PACK="/absolute/path/to/Pack_Name"      # the folder you'll build
PARENT="$(dirname "$PACK")"; NAME="$(basename "$PACK")"
```

If you write your own variants, remember that the Bash tool may run zsh. In
zsh, `$k:a` inside a string is a path modifier (as are `:h`, `:t`, `:r` and
`:e`), not `$k` followed by `:a`, so write `${k}:a`. This once turned ffmpeg
filter labels into file paths and made a joined preview repeat its first
title 12 times. `scripts/pack_items.py` builds its ffmpeg filter in Python
for this reason.

Generator leftovers from an earlier build (`*.bak`, `*__skip-convert`,
`*-generated.item.*`, `0-config.json`, `thumbnail.png`, `0-night-mode.wav`)
are expected. Mention that the folder was built before, but don't report them
as problems.

## A. Preflight report (read-only)

Run A1–A7, then summarize for the user as a short list: what's fine, what's a
problem, and the fix you'd offer. Always include A7's list of things with no
picture of their own. The user should hear about those before the build, not
discover them in the zip.

### A1. What's in the folder

```bash
cd "$PACK" && find . -mindepth 1 ! -name .DS_Store | sort
```

### A2. Layout: one menu folder only

```bash
cd "$PACK" && find . -mindepth 1 -maxdepth 1 \( -type d -o -iname '*.mp3' -o -iname '*.ogg' \
  -o -iname '*.opus' -o -iname '*.wav' -o -iname '*.m4a' \) \
  ! -iname '0-item.*' ! -iname '0-night-mode.*' ! -iname '*.item.*' | sort
```

- **Exactly one line, and it's a folder:** OK.
- **More than one line:** problem. Only the first subfolder (or, with no
  subfolders, the first audio file) would be used, and the rest would be
  dropped without a warning. Offer fix B4.
- **No lines:** there are no stories yet. Offer the tutorial.

### A3. Story audio

```bash
cd "$PACK" && find . -type f \( -iname '*.mp3' -o -iname '*.ogg' -o -iname '*.opus' -o -iname '*.wav' \
  -o -iname '*.m4a' \) ! -iname '0-item.*' ! -iname '*.item.*' ! -iname '0-night-mode.*' | sort \
  | while read -r f; do
      info=$(ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,channels,sample_rate \
             -show_entries format=duration -of csv=p=0 "$f" </dev/null | tr '\n' ' ')
      printf '%s\n   %s| %s\n' "$f" "${info:-NOT READABLE AS AUDIO}" "$(du -h "$f" | cut -f1)"
    done
```

Count the stories, since the zip check compares against this number. Stereo
and 48 kHz are fine because the generator converts them. Flag any file
reported as `NOT READABLE AS AUDIO`.

### A4. Pictures: names, size, transparency

```bash
has_audio() { for e in mp3 MP3 ogg opus wav m4a; do [ -f "$1.$e" ] && return 0; done; return 1; }
cd "$PACK" && find . -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.bmp' \) \
  ! -name 'thumbnail.png' ! -name '*-generated.item.*' | sort | while read -r f; do
    d=$(dirname "$f"); b=$(basename "$f"); stem="${b%.*}"; ext="${b##*.}"
    if [[ "$b" == 0-item.* ]]; then role="menu/cover picture"
    elif [[ "$stem" == *.item ]]; then
      has_audio "$d/${stem%.item}" && role="picture for ${stem%.item}" || role="PROBLEM: no story named ${stem%.item}"
    else
      has_audio "$d/$stem" && role="PROBLEM: ignored, rename to $stem.item.$ext" || role="ignored (not linked to anything)"
    fi
    printf '%s\n   %s | %s | opaque=%s\n' "$f" "$role" \
      "$(magick identify -format '%wx%h' "${f}[0]")" "$(magick identify -format '%[opaque]' "${f}[0]")"
  done
```

- `PROBLEM: ignored, rename to …`: offer fix B1.
- `opaque=False`: the picture has transparency, which turns black on the
  Lunii. Offer fix B2, and the preview (C) to show why.
- Non-4:3 sizes are fine, but mention the black bars and the trimmed top and bottom.

### A5. Pack title

```bash
[ -f "$PACK/metadata.json" ] && python3 -I -m json.tool "$PACK/metadata.json" || echo "no metadata.json"
```

If there's no `metadata.json` (or no `title` in it), apps will list the pack
as `$NAME` exactly as written. Offer fix B3.

### A6. Narration voice

```bash
command -v pico2wave >/dev/null && echo "engine: pico2wave" || echo "engine: macOS say (system voice)"
defaults read com.apple.Accessibility SpokenContentDefaultVoiceSelectionsByLanguage 2>/dev/null \
  | grep voiceId || echo "system voice: macOS default"
say -v '?' 2>/dev/null | grep -i -E 'premium|enhanced' || echo "no Premium/Enhanced voices installed"
[ -n "${OPENAI_API_KEY:-}" ] && echo "OPENAI_API_KEY is set" || echo "OPENAI_API_KEY not set"
cd "$PACK" && find . \( -name '*-generated.item.*' -o -name '0-item.wav.bak' \) ! -name '*__skip-convert' | sort
```

Never print the key's value. Report which engine and voice will speak the
titles. If narration was generated before (the last command lists files), say
that it will be reused as is. Then offer, with `AskUserQuestion`:

- **Keep the current voice.** Then offer the title preview (E), which plays
  the pack's real titles in this voice.
- **Switch to a Premium macOS voice.** The user downloads it and sets it as the
  System voice (steps in
  [authoring-rules.md](authoring-rules.md#narration-voices)). Check the
  `voiceId` line again, do the narration reset below, and offer the title
  preview (E) in the new voice.
- **Use OpenAI TTS.** Only offer this if `OPENAI_API_KEY` is set. It's paid and
  sends the titles to OpenAI. Ask which voice (alloy, echo, fable, onyx, nova,
  shimmer), then add `-e --open-ai-voice <voice>` to the run, and do the
  narration reset below.

**Narration reset (only when the voice or engine changes):** show the list
first, then delete only generated narration. Keep any `0-item.mp3` that has no
`0-item.wav.bak` next to it, because the user recorded that one:

```bash
cd "$PACK" && find . \( -name '*-generated.item.mp3' -o -name '*-generated.item.mp3__skip-convert' \
  -o -name '*-generated.item.wav.bak' \) -print     # review, then repeat with -delete
cd "$PACK" && find . -name '0-item.wav.bak' | while read -r w; do
  d=$(dirname "$w"); echo "$d/0-item.mp3 (+ its marker and $w)"; done   # review, then rm those three files
```

Then add `--skip-read-tts-cache` to the run command (see
[known-issues.md](known-issues.md#4-cached-narration-ignores-voice-changes)).

### A7. What the generator will make up (missing pictures and spoken titles)

```bash
python3 -I "<skill dir>/scripts/pack_items.py" report "$PACK"
```

This walks the folder the way the generator does (it mirrors
`generate/gen_missing_items.ts`). For the cover, each menu and each story, it
says where the picture and the spoken title will come from: the user's file,
the MP3's embedded cover art, an earlier build, or generated during this build.
The summary at the end lists:

- **`no picture of their own`:** name each one in your summary, with the file
  to add (the script prints the path). The generator fills these with a plain
  picture of the title's text. That includes the top menu: it opens by itself,
  but its picture is on screen while its name is spoken. The user can add a
  picture or accept the text one, so it's not a blocker, but they decide
  before the build.
- **`spoken titles the generator speaks`:** what the voice (A6) will read.
  The title preview (E) renders exactly these.
- **`DROPPED from the pack`:** anything the first-subfolder rule drops (same as A2).

A cover with no `0-item.mp3` is read from the **folder name**
(`Aesop_Fables` → "Aesop Fables"), not from `metadata.json`'s title. Mention
it if the two differ. The user can record `0-item.mp3` instead.

## B. Fixes (only the ones the user picked)

Offer the fixes that apply in one multi-select `AskUserQuestion`. Apply them in
order: B0, then B1, B2, B3 and B4. Then run A2–A5 again to confirm.

### B0. Back up first (always)

Name the backup folder in the fix question so the user can change it. The
default is `<parent>/_originals/`. If the pack's parent already has
`_session<N>` folders (some users keep one per authoring session), propose
`<parent>/_session<N+1>/_originals/` instead. Use whatever the user says:

```bash
BACKUP="$PARENT/_originals"      # or the user's choice, e.g. "$PARENT/_session2/_originals"
```

Copy every file a fix will change into `$BACKUP/$NAME/`, keeping the folder
structure. `--ignore-existing` keeps an earlier backup (the older original)
if there is one:

```bash
cd "$PARENT" && printf '%s\0' "$NAME/<file 1>" "$NAME/<sub>/<file 2>" \
  | rsync -a --ignore-existing --from0 --files-from=- ./ "$BACKUP/"
find "$BACKUP/$NAME" -type f | sort     # show what was backed up
```

For B4 (moving files), save the layout before the move instead of copying the files:

```bash
mkdir -p "$BACKUP/$NAME" && (cd "$PACK" && find . -mindepth 1 | sort) \
  > "$BACKUP/$NAME/layout-before-move.txt"
```

### B1. Rename story pictures to `.item`

For each picture A4 flagged as `rename to …`:

```bash
mv -n "$PACK/<dir>/<story>.png" "$PACK/<dir>/<story>.item.png"
```

### B2. Put transparent pictures on white

For each picture with `opaque=False`:

```bash
magick "$PACK/<picture>.png" -background white -alpha remove -alpha off "$PACK/<picture>.png"
```

### B3. Pack title

If there's no `metadata.json`, write `$PACK/metadata.json` with the Write tool
as `{"title": "<title the user chose>"}`. If it exists, change only its
`title` with the Edit tool.

### B4. Move everything into one menu folder

Ask for the menu folder's name. It's spoken when the menu opens, so suggest
`1-Pick_a_story` or similar. Then move everything except the cover's files,
including each story's `.item.*`, `-metadata.json`, `.bak` and marker files:

```bash
MENU="1-Pick_a_story"; mkdir "$PACK/$MENU" && cd "$PACK" && \
find . -mindepth 1 -maxdepth 1 ! -name .DS_Store ! -name metadata.json ! -name thumbnail.png \
  ! -name 0-config.json ! -name '0-item.*' ! -name '0-night-mode.*' ! -name "$MENU" -print0 \
  | xargs -0 -I{} mv -n {} "$MENU"/
```

Run A2 again: it must now print exactly `./<MENU>`.

## C. Grayscale preview

This shows how each picture will look on the device: the generator's trim to
300×220 on black, then 16 shades of gray. It renders into a temp folder,
never inside the pack:

```bash
OUT=$(mktemp -d) && cd "$PACK" && i=0 && \
find . -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.bmp' \) \
  ! -name 'thumbnail.png' | sort | while read -r f; do
    i=$((i+1)); n=$(printf %02d "$i")
    magick "${f}[0]" -resize 320x240 -background black -gravity center -extent 300x220 \
      -resize '320x240!' -colorspace Gray -depth 4 "$OUT/$n.png" && echo "$n  $f"
  done
magick montage "$OUT"/[0-9]*.png -tile 3x -geometry +6+6 -background '#888' "$OUT/sheet.png" && echo "$OUT/sheet.png"
```

Open `sheet.png` with the Read tool to look at it, then tell the user its full
path and which number is which picture. If you offer B2, render the white
version too for comparison: add `-background white -alpha remove` right after
`"${f}[0]"`, using a second temp folder.

## D. Zip check (after every build)

```bash
ZIP="/absolute/path/to/Pack_Name--YYYY-MM-DD--HH-MM-SS.zip"; X=$(mktemp -d)
unzip -tq "$ZIP"
unzip -Z1 "$ZIP" | sed 's|/.*|/|' | sort -u       # expect: assets/  story.json  thumbnail.png
unzip -q "$ZIP" -d "$X" && python3 -I - "$X" <<'EOF'
import json, os, sys
root = sys.argv[1]
sj = json.load(open(os.path.join(root, "story.json")))
have = set(os.listdir(os.path.join(root, "assets")))
st = {n["uuid"]: n for n in sj["stageNodes"]}
ac = {a["id"]: a for a in sj["actionNodes"]}
stories = 0
def walk(uuid, depth):
    global stories
    n = st[uuid]
    is_story = n["controlSettings"].get("pause")
    if is_story:
        stories += 1
        note = f"  > plays {n['duration'] / 60000:.1f} min" if n.get("duration") else "  > story"
    else:
        note = "  (opens by itself)" if n["controlSettings"].get("autoplay") else ""
    print(f"{'    ' * depth}{n['name']}{note}")
    if is_story:
        return                              # don't follow the "back to the list" link
    t = n.get("okTransition")
    if t:
        for o in ac[t["actionNode"]]["options"]:
            walk(o, depth + 1)
print("title:", sj.get("title"))
walk(next(u for u, n in st.items() if n.get("squareOne")), 0)
refd = {n.get(k) for n in st.values() for k in ("image", "audio") if n.get(k)}
print("stories in pack:", stories)
print("missing assets:", sorted(refd - have) or "none")
print("unused files in assets/:", sorted(have - refd) or "none")
EOF
```

Pass when:

- `unzip -tq` reports no errors.
- The root has `story.json` and `assets/`, and nothing is wrapped in an extra
  folder. That's what `lunii-packs` needs to recognize it.
- `stories in pack` equals the story count from A3. If it's lower, the
  first-subfolder rule has dropped some
  ([known-issues.md](known-issues.md#2-only-the-first-subfolder-of-the-pack-folder-is-used)).
- `missing assets: none`.

Show the user the menu tree. Durations in `story.json` are in milliseconds,
and the script converts them to minutes.

### D2. Voice check (if the title preview ran)

```bash
python3 -I "<skill dir>/scripts/pack_items.py" verify "$PACK" "$OUT"     # $OUT: the preview the user approved
```

This byte-compares the generator's raw narration (`0-item.wav.bak`,
`*-generated.item.wav.bak`) with the preview. Every line should say `MATCH`.
`DIFF` means the build used another voice or reused old narration. If so, do
the narration reset (A6) and rebuild with `--skip-read-tts-cache`.

## E. Title preview (listen before building)

Offer this once the voice is settled (A6), and again after every voice
change. It renders every title from A7's list with the generator's exact
command, `say -o <file> --file-format WAVE --data-format LEF32@22050 "<title>"`
(no `-v`, so it uses the system voice), so what the user hears is what will
be in the pack. Playing is audible, so ask first:

```bash
OUT="<your scratch or temp dir>/titles-<voice>"     # one folder per voice, to compare
python3 -I "<skill dir>/scripts/pack_items.py" preview "$PACK" "$OUT"
afplay "$OUT/all-titles.wav"                        # once the user says yes
```

- The script prints the numbered titles in menu order, the system voice it
  found, and `all-titles.wav` (every title, with 0.6 s gaps). If the joined
  file's length doesn't add up, it stops with `ERROR`. Don't play it then.
- Give the user the full paths of `all-titles.wav` and the `NN.wav` files.
  For another voice, render into a new `titles-<voice>` folder and keep the
  old one for comparison.
- Titles marked `earlier build's file is reused` won't change unless you do
  the narration reset (A6).
- To change a title, rename the file or folder, add `<story>-metadata.json`
  with `{"title": "..."}`, or record `<story>.item.mp3` / `0-item.mp3`. Then
  run A7 and E again.
- This works only with the `say` engine, and the script refuses if
  `pico2wave` is installed. Don't preview OpenAI voices this way, because
  each title would be a paid call.
