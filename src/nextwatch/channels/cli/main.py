"""Command line: the terminal chat, the API and the database commands."""

import argparse
from collections.abc import Sequence
from datetime import timedelta
from pathlib import Path
from uuid import UUID, uuid4

from nextwatch import bootstrap
from nextwatch.channels.cli.chat import run_chat
from nextwatch.channels.cli.seed_file import read_catalogue
from nextwatch.config import Settings
from nextwatch.domain.value_objects.ids import UserId

# Where to watch and the scores change; a week is fresh enough for both.
REFRESH_DAYS = 7


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nextwatch")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate", help="create or update the database tables")
    seed = commands.add_parser("seed", help="load movies and series")
    seed.add_argument("file", type=Path)
    posters = commands.add_parser("posters", help="fetch or renew what TMDB says about titles")
    posters.add_argument(
        "--days", type=int, default=REFRESH_DAYS, help="renew answers older than this (0: all)"
    )
    commands.add_parser("embed", help="prepare titles for search by meaning")
    api = commands.add_parser("api", help="serve the web chat's API on this computer")
    api.add_argument("--port", type=int, default=8000)
    chat = commands.add_parser("chat", help="talk to the assistant")
    # The identity is set here, never taken from what is typed in the chat (FR-01).
    chat.add_argument("--user", type=UUID, help="account ID; omit to be a new user")
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    arguments = build_parser().parse_args(argv)
    settings = Settings()
    if arguments.command == "chat":
        _chat(settings, arguments.user)
        return
    if arguments.command == "api":
        bootstrap.serve_api(settings, arguments.port)
        return
    if arguments.command == "posters":
        found = bootstrap.posters(settings, timedelta(days=arguments.days))
        print(f"{found} titles updated. Restart the API to show them.")
    elif arguments.command == "embed":
        print(f"{bootstrap.embed_catalogue(settings)} titles embedded.")
    elif arguments.command == "migrate":
        bootstrap.upgrade_database(settings)
    else:
        print(f"{bootstrap.seed(settings, read_catalogue(arguments.file))} titles loaded.")
    print("Done.")


def _chat(settings: Settings, user: UUID | None) -> None:
    user_id = UserId(user or uuid4())
    if user is None:
        print(f"To come back as the same user: nextwatch chat --user {user_id}")
    with bootstrap.open_app(settings) as app:
        app.memory.register(user_id)
        run_chat(app.chat, user_id)
