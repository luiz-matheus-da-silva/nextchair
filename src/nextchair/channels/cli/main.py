"""Command line: the terminal chat and the shop owner's commands."""

import argparse
from collections.abc import Sequence
from pathlib import Path
from uuid import UUID, uuid4

from nextchair import bootstrap
from nextchair.channels.cli.chat import run_chat
from nextchair.channels.cli.demo import demo_customer_id, read_demo
from nextchair.channels.cli.seed_file import read_catalog
from nextchair.config import Settings
from nextchair.domain.value_objects.ids import CustomerId


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nextchair")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate", help="create or update the database tables")
    seed = commands.add_parser("seed", help="load services, professionals and working hours")
    seed.add_argument("file", type=Path)
    demo = commands.add_parser("demo", help="load invented customers for development")
    demo.add_argument("file", type=Path)
    chat = commands.add_parser("chat", help="talk to the assistant")
    # The identity is set here, never taken from what is typed in the chat (FR-01).
    chat.add_argument("--customer", type=UUID, help="customer ID; omit to be a new customer")
    api = commands.add_parser("api", help="serve the web chat's API on this computer")
    api.add_argument("--port", type=int, default=8000)
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    arguments = build_parser().parse_args(argv)

    settings = Settings()
    if arguments.command == "chat":
        _chat(settings, arguments.customer)
        return
    if arguments.command == "api":
        bootstrap.serve_api(settings, arguments.port)
        return
    if arguments.command == "migrate":
        bootstrap.upgrade_database(settings)
    elif arguments.command == "demo":
        demo = read_demo(arguments.file)
        bootstrap.demo_loader(settings)(demo)
        for person in demo.customers:
            print(f"{demo_customer_id(person.name)}  {person.name}")
    else:
        bootstrap.catalog_writer(settings).save(read_catalog(arguments.file))
    print("Done.")


def _chat(settings: Settings, customer: UUID | None) -> None:
    customer_id = CustomerId(customer or uuid4())
    if customer is None:
        print(f"To come back as the same customer: nextchair chat --customer {customer_id}")
    with bootstrap.open_conversation(settings) as conversation:
        run_chat(conversation, customer_id)
