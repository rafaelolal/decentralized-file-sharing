import atexit
import signal
import subprocess
import sys
from time import sleep

import requests

DEFAULT_PORT = 8123
PORT_OFFSET = 100
MIN_PORT = 8000
# -2* because we need space for two other services beyond the API server itself
MAX_PORT = 9000 - 2 * PORT_OFFSET

server_process = None
server_port = DEFAULT_PORT


def start_app_server():
    global server_port

    if server_port < MIN_PORT or server_port > MAX_PORT:
        print(f"Port must be between {MIN_PORT} and {MAX_PORT}")
        sys.exit(1)

    cmd = [
        "uvicorn",
        "src.app:app",
        "--host",
        "0.0.0.0",
        "--port",
        str(server_port),
    ]

    process = subprocess.Popen(cmd)
    sleep(5)
    return process


def make_request(endpoint, **kwargs):
    global server_port

    server_url = f"http://127.0.0.1:{server_port}{endpoint}"
    resp = requests.get(server_url, params=kwargs)
    return resp.text


def cleanup():
    global server_process

    if server_process is None:
        return

    server_process.terminate()
    try:
        server_process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        server_process.kill()
    finally:
        server_process = None


def signal_handler(signum, frame):
    cleanup()
    raise KeyboardInterrupt


if __name__ == "__main__":
    atexit.register(cleanup)
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    if len(sys.argv) == 4:
        bootstrap_ip = sys.argv[1]
        bootstrap_port = int(sys.argv[2])
        server_port = int(sys.argv[3])
        server_process = start_app_server()
        make_request(
            "/join",
            bootstrap_ip=bootstrap_ip,
            bootstrap_port=bootstrap_port,
        )

    if len(sys.argv) == 2:
        server_port = int(sys.argv[1])
        server_process = start_app_server()
        make_request("/create", port=server_port)

    print("Commands:")
    print(f"create [port={server_port}]")
    print(f"join <contact_ip> <contact_port> [port={server_port}]")
    print("upload <file_path> [<course_id>] [<tag>]")
    print("search <course_id> <tag>")
    print("download <filename>")
    print("cleanup")
    while True:
        try:
            do = input(">>> ")

            parts = do.split(" ")

            if parts[0] == "create":
                # if server_process is not None:
                #     print("Already created network on port", server_port)
                #     continue

                if len(parts) > 1:
                    server_port = int(parts[1])

                if not server_process:
                    server_process = start_app_server()

                print(
                    "Got back: ",
                    make_request("/create", port=server_port),
                )

            if parts[0] == "join":
                # if server_process is not None:
                #     print("Already joined network on port", server_port)
                #     continue

                if len(parts) > 3:
                    server_port = int(parts[3])

                bootstrap_ip = parts[1]
                bootstrap_port = int(parts[2])

                if not server_process:
                    server_process = start_app_server()

                print(
                    "Got back: ",
                    make_request(
                        "/join",
                        port=server_port,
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
