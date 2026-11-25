# Preflight and zip check: exact commands

These commands work in both zsh and bash. Set these first:

```bash
PACK="/absolute/path/to/Pack_Name"      # the folder you'll build
PARENT="$(dirname "$PACK")"; NAME="$(basename "$PACK")"
```

Generator leftovers from an earlier build (`*.bak`, `*__skip-convert`,
`*-generated.item.*`, `0-config.json`, `thumbnail.png`, `0-night-mode.wav`)
are expected. Mention that the folder was built before, but don't report them
as problems.

## A. Preflight report (read-only)

Run A1–A6, then summarize for the user as a short list: what's fine, what's a
problem, and the fix you'd offer.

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
say -v '?' 2>/dev/null | grep -i -E 'premium|enhanced' || echo "no Premium/Enhanced voices installed"
[ -n "${OPENAI_API_KEY:-}" ] && echo "OPENAI_API_KEY is set" || echo "OPENAI_API_KEY not set"
cd "$PACK" && find . \( -name '*-generated.item.*' -o -name '0-item.wav.bak' \) ! -name '*__skip-convert' | sort
```

Never print the key's value. Report which engine and voice will speak the
titles. If narration was generated before (the last command lists files), say
that it will be reused as is. Then offer, with `AskUserQuestion`:

- **Keep the current voice.** Offer to play a sample first. It's audible, so
  ask: `say "Pick a story"`.
- **Switch to a Premium macOS voice.** The user downloads it and sets it as the
  System voice (steps in
  [authoring-rules.md](authoring-rules.md#narration-voices)). Then play a
  sample, and do the narration reset below.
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

## B. Fixes (only the ones the user picked)

Offer the fixes that apply in one multi-select `AskUserQuestion`. Apply them in
order: B0, then B1, B2, B3 and B4. Then run A2–A5 again to confirm.

### B0. Back up first (always)

Copy every file a fix will change into `<parent>/_originals/<pack>/`, keeping
the folder structure. `--ignore-existing` keeps an earlier backup (the older
original) if there is one:

```bash
cd "$PARENT" && printf '%s\0' "$NAME/<file 1>" "$NAME/<sub>/<file 2>" \
  | rsync -a --ignore-existing --from0 --files-from=- ./ "_originals/"
find "$PARENT/_originals/$NAME" -type f | sort     # show what was backed up
```

For B4 (moving files), save the layout before the move instead of copying the files:

```bash
mkdir -p "$PARENT/_originals/$NAME" && (cd "$PACK" && find . -mindepth 1 | sort) \
  > "$PARENT/_originals/$NAME/layout-before-move.txt"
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
