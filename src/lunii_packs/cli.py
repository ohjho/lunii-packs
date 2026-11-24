import logging
import os
from pathlib import Path
from typing import Optional

import typer
from typing_extensions import Annotated

from lunii_packs.logging_utils import initialize_logger
from lunii_packs.api.constants import LUNII_V3, V3_KEYS, LUNII_LOGGER
from lunii_packs.api.device_lunii import LuniiDevice, is_lunii
from lunii_packs.api.device_flam import FlamDevice, is_flam
from lunii_packs.api.devices import find_devices
from lunii_packs.api.stories import story_load_db

CLI_VERSION = "2.1.2"

app = typer.Typer(
    add_completion=False,
    help="Lunii Storyteller - Pack Manager (CLI)",
    invoke_without_command=True,
)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"Lunii Storyteller - Pack Manager (CLI), version {CLI_VERSION}")
        raise typer.Exit()


@app.callback(invoke_without_command=True)
def cli_main(
    ctx: typer.Context,
    version: Annotated[
        Optional[bool],
        typer.Option(
            "--version",
            callback=_version_callback,
            is_eager=True,
            help="Show the version and exit.",
        ),
    ] = None,
    verbose: Annotated[bool, typer.Option("--verbose", "-v", help="Verbose mode")] = False,
    find: Annotated[
        bool, typer.Option("--find", "-f", help="Identifying all Lunii storytellers connected")
    ] = False,
    dev: Annotated[
        Optional[Path],
        typer.Option(
            "--dev",
            "-d",
            exists=True,
            file_okay=False,
            dir_okay=True,
            help="Specifies which drive/folder to use for the Lunii Storyteller",
        ),
    ] = None,
    refresh: Annotated[bool, typer.Option("--refresh", "-r", help="Refresh official db from Lunii")] = False,
    info: Annotated[
        bool, typer.Option("--info", "-i", help="Prints information about the storyteller")
    ] = False,
    slist: Annotated[
        bool,
        typer.Option("--list", "-l", help="List all stories available on the Lunii Storyteller"),
    ] = False,
    key_v3: Annotated[
        Path, typer.Option("--key", "-k", help="Device key file for Lunii v3")
    ] = Path(V3_KEYS),
    exp: Annotated[
        Optional[str],
        typer.Option("--pack-export", "-pe", help="Export selected story to an archive (or use ALL)"),
    ] = None,
    imp: Annotated[
        Optional[Path],
        typer.Option(
            "--pack-import",
            "-pi",
            exists=True,
            file_okay=True,
            dir_okay=True,
            help="Import a story archive into the Lunii",
        ),
    ] = None,
    rem: Annotated[
        Optional[str], typer.Option("--pack-remove", "-pr", help="Remove a story from the Lunii")
    ] = None,
) -> None:
    """Lunii / Flam Storyteller - Pack Manager."""

    # Initialize logger
    initialize_logger(logging.INFO)

    # Get main logger
    main_logger = logging.getLogger(LUNII_LOGGER)

    valid_dev_list = find_devices()

    # at least one command is required
    if not any([find, info, slist, exp, imp, rem]):
        typer.echo(ctx.get_help())
        raise typer.Exit()

    # finding connected devices
    if find:
        main_logger.log(logging.INFO, f"Found {len(valid_dev_list)} connected device(s)")

        for one_path in valid_dev_list:
            if is_lunii(one_path):
                one_dev = LuniiDevice(one_path, key_v3)
            elif is_flam(one_path):
                one_dev = FlamDevice(one_path)
            else:
                main_logger.log(logging.ERROR, f"This device is not supported: '{one_path}'")
                return

            main_logger.log(logging.INFO, f'"{one_dev.mount_point}" - {len(one_dev.stories)} stories')
        return

    # selecting default lunii dev
    if valid_dev_list and not dev:
        typer.echo(f"INFO : using Lunii device on {valid_dev_list[0]}")
        dev = valid_dev_list[0]

    if not dev or (not is_lunii(dev) and not is_flam(dev)):
        typer.echo("ERROR : no supported device connected !")
        return

    device_type = "LUNII"

    # using selected device
    if is_lunii(dev):
        my_dev = LuniiDevice(dev, key_v3)
    elif is_flam(dev):
        my_dev = FlamDevice(dev)
        device_type = "FLAM"
    else:
        main_logger.log(logging.ERROR, f"This device is not supported: '{dev}'")
        return

    # feeding official db (from cache or live)
    story_load_db(refresh)

    if info:
        print(my_dev)
        return
    elif slist:
        print(my_dev)
        if verbose:
            print("{:36} | {:<60} | {:6}".format("UUID", "Name", "Source"))
            print("{} | {:<60} | {:6}".format("-" * 36, "-" * 60, "-" * 6))
            for story in my_dev.stories:
                print("{} | {:<60} | {:6}".format(story.str_uuid, story.name, " "))
        else:
            for story in my_dev.stories:
                print(f"> {story.short_uuid} - {story.name}")
    elif exp:
        zip_list = []
        if exp.upper() == "ALL":
            if device_type == "LUNII":
                # full export
                zip_list = my_dev.export_all("./")
            else:
                main_logger.log(
                    logging.ERROR, f"The '{device_type}' device does not support the 'export all' feature"
                )
                return
        else:
            # single to export
            one_zip = my_dev.export_story(exp, "./")
            if one_zip:
                zip_list.append(one_zip)

        if zip_list:
            typer.echo("Successfully exported to :")
            for one_zip in zip_list:
                typer.echo(f"  {one_zip}")
        else:
            typer.echo("   ERROR: Failed to export")
        return
    elif imp:
        # checking for v3 without key
        if is_lunii(dev) and my_dev.device_version == LUNII_V3 and not my_dev.story_key:
            main_logger.log(logging.ERROR, "🛑 Lunii v3 device (fw 3.2.2+) without story keys")
            return

        # the device API expects str paths (as Click passed them), Typer gives Path
        imp = str(imp)
        if os.path.isfile(imp):
            # single story to import
            res = my_dev.import_story(imp)
        elif device_type == "LUNII":
            # directory to import
            res = my_dev.import_dir(imp)
        else:
            main_logger.log(
                logging.ERROR, f"The '{device_type}' device does not support the 'import directory' feature"
            )
            return

        if not res:
            typer.echo("ERROR: Failed to import")
        else:
            typer.echo("Stories imported.")

    elif rem:
        res = my_dev.remove_story(rem)
        if not res:
            typer.echo("ERROR: Failed to remove")
        else:
            typer.echo("Story removed.")

    return


if __name__ == "__main__":
    app()
