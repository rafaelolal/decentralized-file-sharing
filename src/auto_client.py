import atexit
import itertools
import logging
import os
import random
import signal
import subprocess
import sys
import time
from time import sleep
from typing import Optional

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


# Sample data
SAMPLE_FILES = [
    "sample_files/image.jpg",
    "sample_files/large_pdf.pdf",
    "sample_files/presentation.pptx",
    "sample_files/regular_pdf.pdf",
    "sample_files/text.txt",
    "sample_files/video.mp4",
]

COURSES = ["c1", "c2", "c3", "c4"]
TAGS = ["t1", "t2", "t3"]
# If empty, join, otherwise create
CREATE = sys.argv[1:]


def setup_logging(port: int, public_ip: str) -> str:
    log_dir = os.getenv("LOG_DIR", "logs")
    os.makedirs(log_dir, exist_ok=True)

    log_file = os.path.join(log_dir, f"client_{public_ip}_{port}.log")

    # Remove existing handlers to avoid duplicate logs
    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(message)s",
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout),
        ],
    )

    return log_file


def start_app(
    port: int, host: str, min_port: int, max_port: int, log_file: str
) -> subprocess.Popen:
    if port < min_port or port > max_port:
        raise SystemExit(f"APP_PORT must be between {min_port} and {max_port}")

    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "src.app:app",
        "--host",
        host,
        "--port",
        str(port),
    ]

    # When running via remote ssh, stdout/stderr are often buffered/captured.
    # Write uvicorn output to the same log file to make failures debuggable.
    uvicorn_out = open(log_file, "a", buffering=1)
    env = os.environ.copy()
    env.setdefault("PYTHONUNBUFFERED", "1")
    process = subprocess.Popen(
        cmd, stdout=uvicorn_out, stderr=uvicorn_out, env=env
    )
    logging.info(
        f"[*] Started app process on port {port} (PID: {process.pid})"
    )
    time.sleep(float(os.getenv("APP_STARTUP_SLEEP_SECONDS", "5")))
    return process


def make_request(app_port: int, endpoint: str, **kwargs) -> str:
    try:
        app_url = f"http://127.0.0.1:{app_port}{endpoint}"
        resp = requests.get(app_url, params=kwargs, timeout=5)
        return resp.text
    except requests.exceptions.RequestException as e:
        return f"Request failed at {endpoint} with {kwargs}: {e}"


def cleanup(process: Optional[subprocess.Popen]) -> None:
    if process is None:
        return

    logging.info("[*] Cleaning up app process...")
    process.terminate()
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        process.kill()


def join_or_create_network(
    app_port: int, bootstrap_ip: Optional[str], bootstrap_port: Optional[int]
) -> None:
    if CREATE:
        logging.info("[*] Creating new network...")
        res = make_request(app_port, "/create", port=app_port)
        logging.info(f"[*] Created network: {res}")

    else:
        logging.info(
            f"[*] Joining network via {bootstrap_ip}:{bootstrap_port}..."
        )
        res = make_request(
            app_port,
            "/join",
            port=app_port,
            bootstrap_ip=bootstrap_ip,
            bootstrap_port=bootstrap_port,
        )
        logging.info(f"[*] Joined network: {res}")


def perform_predictable_actions(app_port: int) -> None:
    # --- 1. UPLOAD PHASE ---
    logging.info("[*] --- Starting Upload Phase ---")
    combinations = list(itertools.product(COURSES, TAGS))
    files_to_upload = SAMPLE_FILES * 2  # Each file uploaded twice

    if len(files_to_upload) != len(combinations):
        logging.error(
            f"Mismatch between files to upload ({len(files_to_upload)}) and combinations ({len(combinations)})"
        )
        return

    for i in range(len(files_to_upload)):
        file_path = files_to_upload[i]
        course_id, tag = combinations[i]
        logging.info(f"  [UPLOAD] Uploading {file_path} to {course_id}/{tag}")
        res = make_request(
            app_port,
            "/upload",
            file_path=file_path,
            course_id=course_id,
            tag=tag,
        )
        logging.info(f"    -> Response: {res}")
        time.sleep(2)  # Stagger requests

    logging.info("[*] --- Upload Phase Complete ---")
    time.sleep(5)  # Wait for uploads to propagate

    # --- 2. SEARCH AND DOWNLOAD PHASE ---
    logging.info("[*] --- Starting Search and Download Phase ---")
    for course_id, tag in combinations:
        logging.info(f"  [SEARCH] Searching for {course_id}/{tag}")
        search_res = make_request(
            app_port, "/search", course_id=course_id, tag=tag
        )
        logging.info(f"    -> Response: {search_res}")

        try:
            # The result is a string like "['file1.txt', 'file2.txt']"
            # We need to parse it into a Python list of strings.
            # A simple eval is risky, but we trust the app for this auto-client.
            # A safer method would use ast.literal_eval.
            import ast

            available_files = ast.literal_eval(search_res)
            if isinstance(available_files, list) and available_files:
                file_to_download = random.choice(available_files)
                logging.info(
                    f"  [DOWNLOAD] Downloading random file: {file_to_download}"
                )
                download_res = make_request(
                    app_port, "/download", filename=file_to_download
                )
                logging.info(f"    -> Response: {download_res}")
            else:
                logging.warning(
                    f"    -> No files found or invalid format for {course_id}/{tag}"
                )
        except (ValueError, SyntaxError) as e:
            logging.error(f"    -> Failed to parse search result: {e}")

        time.sleep(2)  # Stagger requests

    logging.info("[*] --- All predictable actions complete. ---")


if __name__ == "__main__":
    load_dotenv()

    app_port = int(_require_env("APP_PORT"))
    min_port = int(_require_env("MIN_PORT"))
    max_port = int(_require_env("MAX_PORT"))
    host = _require_env("UVICORN_HOST")
    bootstrap_ip = os.getenv("BOOTSTRAP_IP")
    bootstrap_port = int(os.getenv("BOOTSTRAP_PORT"))
    public_ip = requests.get("https://api.ipify.org").text

    log_file = setup_logging(app_port, public_ip)

    process: Optional[subprocess.Popen] = None

    def _handle_signal(signum, frame):
        logging.info("\n[*] Signal received, exiting...")
        cleanup(process)
        raise SystemExit(0)

    atexit.register(lambda: cleanup(process))
    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    process = start_app(app_port, host, min_port, max_port, log_file)
    join_or_create_network(app_port, bootstrap_ip, bootstrap_port)

    print("my create value in auto client is ", CREATE)
    if CREATE != "":
        print("my waiting for 3 seconds on create node")
        sleep(3)  # Wait a bit before starting actions

    perform_predictable_actions(app_port)

    logging.info(
        "[*] Actions complete. Client is now idle and will remain connected to the network."
    )
    time.sleep(120)
    print("[*] Exiting now after idling.")
    sys.exit(0)
