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
