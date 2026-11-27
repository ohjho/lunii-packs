# Known issues with studio-pack-generator

Found while building a real pack with version 0.5.15 (the latest on JSR, and
the same code as GitHub `main`) in November 2026.

## 1. The plain run command fails: `Unknown export './data-uri'`

```
error: Unknown export './data-uri' for '@zip-js/zip-js@2.25.0'.
    at https://jsr.io/@jersou/studio-pack-generator/0.5.15/utils/zip.ts:7:8
```

**Cause:** `utils/zip.ts` imports `jsr:@zip-js/zip-js@^2.7.52/data-uri`. The
`^2.7.52` range lets Deno pick the newest 2.x, but zip-js removed its
`./data-uri` export in 2.8.0. The last version that has it is 2.7.73. It fails
while loading, before any file is touched.

**Fix (the skill always uses this):** [`../deno.json`](../deno.json) maps that
one import to 2.7.73:

```json
{ "imports": { "jsr:@zip-js/zip-js@^2.7.52/data-uri": "jsr:@zip-js/zip-js@2.7.73/data-uri" } }
```

```bash
deno run -A --no-lock --config "<skill dir>/deno.json" jsr:@jersou/studio-pack-generator "<pack folder>"
```

- `--no-lock` stops Deno from writing a `deno.lock` next to the config.
- The mapping only matches that exact import, so if a future release changes
  it, the mapping stops applying and does no harm.

**Has it been fixed upstream?**

```bash
v=$(curl -s https://jsr.io/@jersou/studio-pack-generator/meta.json | python3 -I -c "import json,sys; print(json.load(sys.stdin)['latest'])")
echo "latest: $v"; curl -s "https://jsr.io/@jersou/studio-pack-generator/$v/utils/zip.ts" | grep zip-js
```

If it no longer imports `@^2.7…/data-uri`, the pin isn't needed, though it's harmless.

**To test loading without running anything:**

```bash
deno info --no-lock --config "<skill dir>/deno.json" jsr:@jersou/studio-pack-generator 2>&1 \
  | sed 's/\x1b\[[0-9;]*m//g' | grep -E '^error|zip-js/[0-9]' | sort -u | head
```

You should see `zip-js/2.7.73` paths and no `error` line. (A plain
`grep error` also matches file names like `assertion_error.ts`.)

## 2. Only the first subfolder of the pack folder is used

**Cause:** `folderToPack` in `serialize/converter.ts` gives the cover exactly
one option: the first subfolder of the pack folder, or the first audio file if
there are no subfolders. Everything else at that level is ignored, with no
warning.

**Symptom:** the build succeeds, but stories are missing from the zip. With
two MP3s next to `3-the_grasshopper/` in the pack folder, the zip contained
only the grasshopper stories.

**Fix:** put one menu folder inside the pack folder, with all stories and
submenus inside it (see [authoring-rules.md](authoring-rules.md#layout)).
Preflight checks for this, and the zip check after building catches it if it
slips through.

## 3. The generator changes your folder in place

After a run, the story folder contains:

| File | What it is |
|---|---|
| `<file>.bak` | The original of every MP3, picture or narration it converted (e.g. the original stereo 48 kHz MP3s) |
| `<file>__skip-convert` | An empty marker. Files with one aren't converted again |
| `<story>-generated.item.mp3`, `…-generated.item.wav.bak` | Generated spoken title of a story |
| `0-item.mp3` + `0-item.wav.bak` | Generated spoken title of a menu or the cover (the `.wav.bak` shows it was generated) |
| `<story>-generated.item.png` | Generated picture, when none was supplied |
| `0-night-mode.wav` | Generated even when night mode is off. Harmless |
| `0-config.json` | A record of the options used for the build |
| `thumbnail.png` | The pack thumbnail |

- **Your MP3s and pictures are replaced by converted versions** (mono MP3s,
  300×220 pictures). The originals are kept as `.bak`.
- `.bak` files and markers don't match the generator's audio or picture
  patterns, so later runs ignore them. Re-running is fast and safe.
- **To regenerate something,** delete the generated file plus its `.bak` and
  `__skip-convert` marker.
- **To restore an original,** rename its `.bak` back.

The `.bak` files only cover what the generator converts. Preflight backs up
its own changes (renames, white backgrounds, moves) to a backup folder the
user confirms: `<parent>/_originals/<pack>/` by default, or
`<parent>/_session<N+1>/_originals/<pack>/` when the parent has session
folders (preflight B0).

## 4. Cached narration ignores voice changes

Generated titles are cached in `~/.Studio-Pack-Generator/TTS-cache`, keyed by
engine and title text, not by voice (`generate/basic_tts.ts`). Generated
narration files in the folder are also never overwritten. After switching the
macOS system voice (or the engine), you'd hear the old voice unless you:

1. Delete the generated narration in the pack: `*-generated.item.*` files, and
   `0-item.mp3` **only where a `0-item.wav.bak` sits next to it**. Without
   that `.bak`, `0-item.mp3` was recorded by the user, so keep it. Delete the
   matching `.bak` and `__skip-convert` files too.
2. Run with `--skip-read-tts-cache`.

## 5. The zip's timestamp is in UTC

The output is `<pack folder>--YYYY-MM-DD--HH-MM-SS.zip`, saved next to the
pack folder. The time comes from `toISOString()`, so it's UTC, not local time.

## 6. Harmless messages in the log

- `WARNING: The convert command is deprecated in IMv7` means the generator
  still calls `convert`. It works.
- `checkImageFormat of … : Format is KO` only means the picture isn't 320×240
  yet, so it will be converted.
- `Error opening output file …/<story>.item.png` followed by `Invalid argument`
  means that story has no picture and its MP3 has no embedded cover art to
  extract, so a text picture is generated instead (preflight A7 lists these).
