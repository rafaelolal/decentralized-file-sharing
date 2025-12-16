import atexit
import os
import signal
import subprocess
import sys
from time import sleep

import requests
from dotenv import load_dotenv


# from src.helpers import _require_env
def _require_env(name: str) -> str:
    value = os.getenv(name)
    if value is None or value == "":
        raise RuntimeError(
            f"Missing required env var: {name} (set it in .env)"
        )
    return value


load_dotenv()

MIN_PORT = int(_require_env("MIN_PORT"))
MAX_PORT = int(_require_env("MAX_PORT"))
UVICORN_HOST = _require_env("UVICORN_HOST")

app_process = None
app_port = int(_require_env("APP_PORT"))


def start_app_app():
    global app_port

    if app_port < MIN_PORT or app_port > MAX_PORT:
        print(f"Port must be between {MIN_PORT} and {MAX_PORT}")
        sys.exit(1)

    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "src.app:app",
        "--host",
        UVICORN_HOST,
        "--port",
        str(app_port),
    ]

    process = subprocess.Popen(cmd)
    sleep(5)
    return process


def make_request(endpoint, **kwargs):
    global app_port

    app_url = f"http://127.0.0.1:{app_port}{endpoint}"
    resp = requests.get(app_url, params=kwargs)
    return resp.text


def cleanup():
    global app_process

    if app_process is None:
        return

    app_process.terminate()
    try:
        app_process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        app_process.kill()
    finally:
        app_process = None


def signal_handler(signum, frame):
    cleanup()
    raise KeyboardInterrupt


if __name__ == "__main__":
    atexit.register(cleanup)
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    bootstrap_ip = os.getenv("BOOTSTRAP_IP")
    bootstrap_port = os.getenv("BOOTSTRAP_PORT")

    app_process = start_app_app()
    if bootstrap_ip and bootstrap_port:
        make_request(
            "/join",
            port=app_port,
            bootstrap_ip=bootstrap_ip,
            bootstrap_port=int(bootstrap_port),
        )
    else:
        make_request("/create", port=app_port)

    print("Commands:")
    print(f"create [port={app_port}]")
    print(f"join <contact_ip> <contact_port> [port={app_port}]")
    print("upload <file_path> [<course_id>] [<tag>]")
    print("search <course_id> <tag>")
    print("download <filename>")
    print("cleanup")
    while True:
        try:
            do = input(">>> ")

            parts = do.split(" ")

            if parts[0] == "create":
                # if app_process is not None:
                #     print("Already created network on port", app_port)
                #     continue

                if len(parts) > 1:
                    app_port = int(parts[1])

                if not app_process:
                    app_process = start_app_app()

                print(
                    "Got back: ",
                    make_request("/create", port=app_port),
                )

            if parts[0] == "join":
                # if app_process is not None:
                #     print("Already joined network on port", app_port)
                #     continue

                if len(parts) > 3:
                    app_port = int(parts[3])

                bootstrap_ip = parts[1]
                bootstrap_port = int(parts[2])

                if not app_process:
                    app_process = start_app_app()

                print(
                    "Got back: ",
                    make_request(
                        "/join",
                        port=app_port,
                        bootstrap_ip=bootstrap_ip,
                        bootstrap_port=bootstrap_port,
                    ),
                )

            if parts[0] == "upload":
                file_path = parts[1]
                course_id = parts[2]
                tag = parts[3]

                print(
                    "Got back: ",
                    make_request(
                        "/upload",
                        file_path=file_path,
                        course_id=course_id,
                        tag=tag,
                    ),
                )

            if parts[0] == "search":
                course_id = parts[1]
                tag = parts[2]

                print(
                    "Got back: ",
                    make_request(
                        "/search",
                        course_id=course_id,
                        tag=tag,
                    ),
                )

            if parts[0] == "download":
                filename = parts[1]

                print(
                    "Got back: ",
                    make_request(
                        "/download",
                        filename=filename,
                    ),
                )

            if parts[0] == "cleanup":
                cleanup()
                print("Cleaned up.")

        except Exception as e:
            print("Client error:", e)
