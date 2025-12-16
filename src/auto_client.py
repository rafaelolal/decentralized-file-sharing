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

import requests
from dotenv import load_dotenv

from .helpers import _require_env

load_dotenv()


MIN_PORT = int(_require_env("MIN_PORT"))
MAX_PORT = int(_require_env("MAX_PORT"))
UVICORN_HOST = _require_env("UVICORN_HOST")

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

# Global State
app_process = None
app_port = int(_require_env("APP_PORT"))
bootstrap_info = None  # (ip, port) if joining
is_connected = False
location = _require_env("LOCATION")

public_ip = os.getenv("PUBLIC_IP")
if public_ip is None or public_ip == "":
    public_ip_url = _require_env("PUBLIC_IP_URL")
    public_ip = requests.get(public_ip_url).text


def setup_logging(port, public_ip, location):
    log_dir = "log"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    log_file = os.path.join(
        log_dir, f"client_{location}_{public_ip}_{port}.log"
    )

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


def start_app_app():
    global app_port

    if app_port < MIN_PORT or app_port > MAX_PORT:
        logging.error(f"Port must be between {MIN_PORT} and {MAX_PORT}")
        sys.exit(1)

    cmd = [
        "uvicorn",
        "src.app:app",
        "--host",
        UVICORN_HOST,
        "--port",
        str(app_port),
    ]

    # Redirect output to devnull to keep console clean, or remove stdout/stderr args to see logs
    process = subprocess.Popen(
        cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    logging.info(
        f"[*] Started app process on port {app_port} (PID: {process.pid})"
    )
    sleep(5)  # Wait for uvicorn to start
    return process


def make_request(endpoint, **kwargs):
    global app_port
    try:
        app_url = f"http://127.0.0.1:{app_port}{endpoint}"
        resp = requests.get(app_url, params=kwargs, timeout=5)
        return resp.text
    except requests.exceptions.RequestException as e:
        return f"Request failed at {endpoint} with {kwargs}: {e}"


def cleanup():
    global app_process, is_connected

    if app_process is None:
        return

    logging.info("[*] Cleaning up app process...")
    app_process.terminate()
    try:
        app_process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        app_process.kill()
    finally:
        app_process = None
        is_connected = False


def signal_handler(signum, frame):
    logging.info("\n[*] Signal received, exiting...")
    cleanup()
    sys.exit(0)


def join_network():
    global app_process, is_connected, bootstrap_info, app_port

    if app_process is None:
        app_process = start_app_app()

    if bootstrap_info:
        # Join existing network
        b_ip, b_port = bootstrap_info
        logging.info(f"[*] Joining network via {b_ip}:{b_port}...")
        res = make_request(
            "/join",
            port=app_port,
            bootstrap_ip=b_ip,
            bootstrap_port=b_port,
        )
    else:
        # Create new network
        logging.info("[*] Creating new network...")
        res = make_request("/create", port=app_port)

    logging.info(f"[*] Network status: {res}")
    is_connected = True


def leave_network():
    global app_process, is_connected
    logging.info("[*] Leaving network (simulating churn)...")
    cleanup()
    is_connected = False


def perform_predictable_actions():
    """
    Performs a predictable sequence of uploads, searches, and downloads.
    """
    if not is_connected:
        logging.error("[!] Not connected to the network. Aborting actions.")
        return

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
            "/upload", file_path=file_path, course_id=course_id, tag=tag
        )
        logging.info(f"    -> Response: {res}")
        time.sleep(2)  # Stagger requests

    logging.info("[*] --- Upload Phase Complete ---")
    time.sleep(5)  # Wait for uploads to propagate

    # --- 2. SEARCH AND DOWNLOAD PHASE ---
    logging.info("[*] --- Starting Search and Download Phase ---")
    for course_id, tag in combinations:
        logging.info(f"  [SEARCH] Searching for {course_id}/{tag}")
        search_res = make_request("/search", course_id=course_id, tag=tag)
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
                    "/download", filename=file_to_download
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
    atexit.register(cleanup)
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    bootstrap_ip = os.getenv("BOOTSTRAP_IP")
    bootstrap_port = os.getenv("BOOTSTRAP_PORT")
    if bootstrap_ip and bootstrap_port:
        bootstrap_info = (bootstrap_ip, int(bootstrap_port))
    else:
        bootstrap_info = None

    # Setup logging
    setup_logging(app_port, public_ip, location)

    # Initial Connection
    join_network()

    sleep(15)  # Wait for network stabilization

    # Perform the predictable sequence of actions
    perform_predictable_actions()

    # Keep the client running to serve content
    logging.info(
        "[*] Actions complete. Client is now idle and will remain connected to the network for the next two minutes."
    )
    time.sleep(120)
    # exit client
    sys.exit(67)
