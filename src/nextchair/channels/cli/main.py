"""Command line for the shop owner."""

import argparse
from collections.abc import Sequence
from pathlib import Path

from nextchair import bootstrap
from nextchair.channels.cli.demo import read_demo
from nextchair.channels.cli.seed_file import read_catalog
from nextchair.config import Settings


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="nextchair")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate", help="create or update the database tables")
    seed = commands.add_parser("seed", help="load services, professionals and working hours")
    seed.add_argument("file", type=Path)
    demo = commands.add_parser("demo", help="load invented customers for development")
    demo.add_argument("file", type=Path)
    arguments = parser.parse_args(argv)

    settings = Settings()
    if arguments.command == "migrate":
        bootstrap.upgrade_database(settings)
    elif arguments.command == "demo":
        bootstrap.demo_loader(settings)(read_demo(arguments.file))
    else:
        bootstrap.catalog_writer(settings).save(read_catalog(arguments.file))
    print("Done.")
