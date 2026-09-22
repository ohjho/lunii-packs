---
name: studio-pack-generator
description: Launches studio-pack-generator, a Deno-based tool that converts a folder of MP3s (and optional images) into a Lunii "Studio"-format story pack, always via `deno -A jsr:@jersou/studio-pack-generator` with no local clone or install. Use this skill whenever the user wants to build, generate, or create a custom Lunii story pack from their own audio, mentions "studio-pack-generator" by name, asks to import an MP3 as a Lunii story, or wants to launch its GUI/web interface. Always run the Deno pre-flight check before doing anything else — if Deno isn't installed, stop immediately and tell the user to run `brew install deno` rather than trying another install method.
compatibility: Requires Deno on PATH. Recommended install is `brew install deno` (macOS/Homebrew). Do not suggest curl-based installers or other package managers unless the user says they're not on Homebrew.
---

# studio-pack-generator launcher

Launches [studio-pack-generator](https://github.com/jersou/studio-pack-generator),
which turns a folder of MP3s into a Lunii Studio-format story pack (a `.zip`).
It never needs a local clone or build step — always run it straight from
Deno's JSR registry, per Step 3 below.

## Step 1 — Pre-flight: check Deno is installed

Before doing anything else, run:

```bash
deno --version
```

- **If this succeeds** → continue to Step 2.
- **If Deno is not found** (command not found / not on PATH) → **stop here**.
  Do not try to install Deno yourself, and do not fall back to a `curl | sh`
  installer or any other package manager. Just tell the user:

  > Deno isn't installed. Install it with `brew install deno`, then let me
  > know and I'll pick this back up.

  Then end your turn and wait for the user to confirm before proceeding —
  don't attempt Step 2 or 3 yet.

## Step 2 — Ask CLI or GUI

Once Deno is confirmed present, ask the user which mode they want. Prefer
the `AskUserQuestion` tool (single-select, 2 options) over asking in prose:

- **"Command line"** — point it at a specific folder of MP3s and generate
  the pack in one shot
- **"Web GUI"** — launch the local browser-based builder instead

Skip the question if the user already said which one they want, or already
gave you a folder to use — infer from context and go straight to Step 3.

## Step 3 — Run it

Always invoke via the `jsr:` path — never clone the repo, never install it
globally, never assume a cached local copy exists:

**CLI mode:**
```bash
deno -A jsr:@jersou/studio-pack-generator "<Story folder>"
```
Ask for the folder path first if you don't already have one — it should
point at a directory containing the MP3s (optionally organized into
subfolders, one per story). This command runs to completion and produces a
pack `.zip` next to the input folder; report the output path back to the
user when it finishes.

**GUI mode:**
```bash
deno -A jsr:@jersou/studio-pack-generator --gui
```
This starts a local web server on `http://localhost:5555` and keeps running
(it does not exit on its own) — launch it in the background rather than
blocking the conversation:
```bash
nohup deno -A jsr:@jersou/studio-pack-generator --gui > /tmp/studio-pack-generator.log 2>&1 &
```
If your bash tool offers a native "run in background" option, prefer that
over `nohup`. Once it's up, tell the user to open `http://localhost:5555`
(it may also open a browser tab on its own). Mention that the log is at
`/tmp/studio-pack-generator.log` if anything looks wrong.

## Notes

- `-A` grants all permissions (filesystem + network). This is required: the
  tool reads/writes audio files, fetches its own dependencies from JSR on
  first run, and — in GUI mode — serves a local web server.
- First run will be a little slower than later ones, since Deno downloads
  and caches the module and its dependencies the first time it's invoked.
- This skill only *builds* the pack — it doesn't transfer it to the Lunii
  device. That's a separate step (e.g. via STUdio or Lunii.QT); don't try to
  fold device transfer into this skill.
