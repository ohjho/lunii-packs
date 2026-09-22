# lunii-packs

A `uv`-runnable, Typer-based CLI to inspect, export, import and remove story
packs on Lunii / Flam storytellers.

This is a repackaging of
[o-daneel/Lunii.PACKS](https://github.com/o-daneel/Lunii.PACKS) (originally a
Click-based, `requirements.txt` + venv project) into a standard
`pyproject.toml` package with a Typer CLI, so it can be run with `uv` without
a manual virtualenv, and installed as a standalone `lunii-packs` command.

## Usage

Run directly from a checkout, no venv setup needed:

```
uv run lunii-packs --help
uv run lunii-packs --find
uv run lunii-packs --info
uv run lunii-packs --list
```

Or install it as a global tool:

```
uv tool install .
lunii-packs --help
```

Or run it straight from a repo URL with no local clone at all:

```
uvx --from git+https://github.com/ohjho/uv-lunii-packs-cli lunii-packs --help
```

Note: exporting/importing audio may transcode via `ffmpeg`, which must be on
your `PATH` separately (e.g. `brew install ffmpeg`).

## Creating packs: studio-pack-generator

`lunii-packs` moves packs on and off a device — it has no authoring UI and
can't build a pack from raw audio. [studio-pack-generator][spg] covers that
half: point it at a folder of MP3s (or an RSS feed) and it emits a
STUdio-format pack `.zip`, either from the command line or from a local web
GUI. It stops at the generated file, though, and has nothing to say about
getting it onto the hardware.

The two compose into an end-to-end path:

```
MP3 folder  --[ studio-pack-generator ]-->  STUdio .zip  --[ lunii-packs ]-->  Lunii / Flam
   author                 GUI or CLI                          --pack-import        device
```

```
deno -A jsr:@jersou/studio-pack-generator "My Story"   # build the pack
uv run lunii-packs --pack-import "My Story.zip"        # install it
```

A Claude Code skill for the generator side ships in
`.claude/skills/studio-pack-generator/`, so the authoring step can be driven
from the same session as the import step.

Worth knowing before you rely on this:

- Detection is by content, not filename. `lunii-packs` treats a `.zip`/`.7z`
  as a STUdio pack only when `story.json` is at the **archive root** and some
  entry sits under `assets/`; otherwise it falls through to the Lunii pack
  formats and will most likely reject the file. If a generated pack is
  refused, check the archive isn't wrapped in a top-level folder.
- Audio must be MP3, or `ffmpeg` must be on your `PATH` — a STUdio pack with
  non-MP3 assets is rejected outright when transcoding isn't available.
  studio-pack-generator emits MP3 by default, but `--skip-audio-convert`
  can leave other formats in place.
- Importing to a Lunii v3 (fw 3.2.2+) needs a device key file via `--key`;
  the import aborts without one. v1/v2 and Flam don't.

[spg]: https://github.com/jersou/studio-pack-generator
