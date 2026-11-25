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

```mermaid
flowchart LR
    subgraph spg["studio-pack-generator &mdash; authoring"]
        direction LR
        src["MP3 folder<br/><i>or RSS feed</i>"] -- "GUI or CLI" --> zip["STUdio pack<br/><code>.zip</code>"]
    end

    subgraph lp["lunii-packs &mdash; this repo"]
        direction LR
        dev["Lunii / Flam<br/>device"]
    end

    zip -- "<code>--pack-import</code>" --> dev

    classDef artifact fill:#eef2ff,stroke:#6366f1,stroke-width:1px,color:#1e1b4b
    classDef hardware fill:#ecfdf5,stroke:#10b981,stroke-width:1px,color:#064e3b
    class src,zip artifact
    class dev hardware

    style spg fill:none,stroke:#94a3b8,stroke-width:1px,stroke-dasharray:4 3,color:#64748b
    style lp  fill:none,stroke:#94a3b8,stroke-width:1px,stroke-dasharray:4 3,color:#64748b
```

```
# build the pack (from the repo root; --config pins a dependency, see below)
deno run -A --no-lock --config .claude/skills/studio-pack-generator/deno.json \
  jsr:@jersou/studio-pack-generator "My_Story"            # → My_Story--<UTC date>.zip

# install it
uv run lunii-packs --pack-import "My_Story--<UTC date>.zip"
```

A Claude Code skill for the generator side ships in
`.claude/skills/studio-pack-generator/`, so the authoring step can be driven
from the same session as the import step. It walks you through laying out a
story folder, checks the folder and offers fixes before building, and checks
the finished zip. Its `references/` folder documents how the generator reads
a folder (`authoring-rules.md`) and the quirks found so far (`known-issues.md`).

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
- studio-pack-generator 0.5.15 (the latest as of November 2026) fails to start
  with `Unknown export './data-uri' for '@zip-js/zip-js@…'`: zip-js removed
  that export in 2.8.0. The `--config` above points at a small import map that
  pins zip-js to 2.7.73. See the skill's `references/known-issues.md`.
- The generator only uses the **first subfolder** of the folder you build (or
  its first MP3 if it has no subfolders) and drops everything else at that
  level without a warning. Put the cover files (`0-item.png`,
  `metadata.json`) in the pack folder, and all stories and submenus inside a
  single menu folder within it. See the skill's `references/authoring-rules.md`.
- On Macs with Apple chips, the Lunii may not mount at all, and then
  `--list` finds nothing. In our testing, a Lunii (USB ID `0483:a341`) never
  mounted on an M2 Max MacBook Pro but mounted normally on a 2016 Intel
  MacBook Pro. Lunii's support article
  [M1 processor for macOS](https://support.lunii.com/hc/en-us/articles/4417715896337-M1-processor-for-macOS)
  says older Lunii firmware isn't detected on Apple-chip Macs, and recommends
  updating the firmware with Luniistore from Windows, Linux or an Intel Mac.
  We haven't tested whether that fixes it. To see how far macOS gets, run
  `diskutil list external` (no external disk means it didn't mount) and
  `ioreg -p IOService -w0 -r -c IOUSBHostDevice | grep -E 'Lunii|IOUSBMassStorage|IOSCSI|IOMedia'`.
  A working mount shows an `IOMedia` entry under the Lunii.

[spg]: https://github.com/jersou/studio-pack-generator
