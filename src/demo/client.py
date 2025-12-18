import argparse
import os
import threading
from time import sleep

import requests
import uvicorn
from dotenv import load_dotenv

from src.helpers import _require_env

# Load env before importing the app to ensure env vars are available there
load_dotenv()
print("CURRENT_ENV:", _require_env("CURRENT_ENV"))

from src.app import app

DEFAULT_APP_PORT = int(_require_env("DEFAULT_APP_PORT"))


def main():
    parser = _setup_parser()
    args = parser.parse_args()

    app_port = args.app_port

    # Start the app process
    _start_app(int(app_port))
    if args.bootstrap_ip:
        _make_request(
            app_port,
            "/join",
            port=app_port,
            bootstrap_ip=args.bootstrap_ip,
            bootstrap_app_port=args.bootstrap_app_port,
        )

    else:
        _make_request(app_port, "/create", port=app_port)

    # Interactive command loop
    # Note: this client does not implement a leave command because
    # we did not implement any appropriate leave logic in our application for this prototype.
    print("Commands:")
    print("  upload <file_path> [<course_id>] [<tag>]")
    print("  search <course_id> <tag>")
    print("  download <filename>")
    print("  ctrl+c to quit")
    print("Chord commands:")
    chord_commands = [
        "insert <key> <value>",
        "retrieve <key>",
        "remove <key> <value>",
        "leave",
        "find_successor <key>",
    ]
    for cmd in chord_commands:
        print(f"  {cmd}")
    print("Debugging commands:")
    print(
        "  debug <entries | finger_table | successor_list | references | predecessor>"
    )

    while True:
        try:
            do = input(">>> ")
            parts = do.split(" ")
            kwargs = {"app_port": app_port}
            if parts[0] == "upload":
                kwargs["endpoint"] = "/upload"
                kwargs["file_path"] = parts[1]
                kwargs["course_id"] = parts[2]
                kwargs["tag"] = parts[3]

            elif parts[0] == "search":
                kwargs["endpoint"] = "/search"
                kwargs["course_id"] = parts[1]
                kwargs["tag"] = parts[2]

            elif parts[0] == "download":
                kwargs["endpoint"] = "/download"
                kwargs["filename"] = parts[1]

            elif parts[0] in [cmd.split(" ")[0] for cmd in chord_commands]:
                kwargs["endpoint"] = f"/chord/{parts[0]}"
                if parts[0] in ["insert", "remove"]:
                    kwargs["key"] = parts[1]
                    kwargs["value"] = parts[2]
                elif parts[0] in ["retrieve", "find_successor"]:
                    kwargs["key"] = parts[1]

            elif parts[0] == "debug":
                kwargs["endpoint"] = f"/debug/{parts[1]}"

            print("Request kwargs:\n", kwargs)
            response = _make_request(**kwargs)
            print(f"\nResponse ({response.status_code}):\n{response.json()}")
            response.raise_for_status()

        except Exception as e:
            print("Client error:", e)


def _setup_parser():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-p",
        "--app_port",
        type=int,
        default=DEFAULT_APP_PORT,
        help=f"Port number for the app to listen on. Default is {DEFAULT_APP_PORT}.",
    )
    parser.add_argument(
        "-i",
        "--bootstrap_ip",
        help="IP address of an existing node in the Chord network to join. If not provided, a new network will be created.",
    )
    parser.add_argument(
        "-q",
        "--bootstrap_app_port",
        type=int,
        default=DEFAULT_APP_PORT,
        help=f"Application port of the existing node to join the network. Default is {DEFAULT_APP_PORT}.",
    )

    return parser


def _make_request(app_port, endpoint, **kwargs):
    app_url = f"http://127.0.0.1:{app_port}{endpoint}"
    response = requests.get(app_url, params=kwargs)
    return response


def _start_app(app_port):
    config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=int(app_port),
        log_level="info",
    )
    server = uvicorn.Server(config)

    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    # Give the app some time to start
    sleep(2)

    if not thread.is_alive():
        print("Failed to start the app server.")
        os._exit(1)


if __name__ == "__main__":
    main()
