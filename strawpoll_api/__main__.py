from __future__ import annotations

import argparse

from strawpoll_api.api import run_server


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Strawpoll API server.")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface to bind.")
    parser.add_argument("--port", default=8000, type=int, help="Port to listen on.")
    parser.add_argument(
        "--database",
        default="data/polls.sqlite3",
        help="SQLite database path. Use ':memory:' for a temporary database.",
    )
    args = parser.parse_args()

    run_server(host=args.host, port=args.port, database_path=args.database)


if __name__ == "__main__":
    main()
