import atexit
import logging
import os
import random
import signal
import subprocess
import sys
import time
from time import sleep

import requests

# Configuration
DEFAULT_PORT = 8123
PORT_OFFSET = 100
MIN_PORT = 8000
MAX_PORT = 9000 - 2 * PORT_OFFSET

# Sample data
SAMPLE_FILES = [
    "sample_files/image.jpg",
    "sample_files/large_pdf.pdf",
    "sample_files/presentation.pptx",
    "sample_files/regular_pdf.pdf",
    "sample_files/text.txt",
    "sample_files/video.mp4",
]

COURSES = ["CS101", "MATH202", "PHYS101", "ENG100", "HIST300"]
TAGS = ["notes", "homework", "exam", "syllabus", "project"]

# Global State
server_process = None
server_port = DEFAULT_PORT
bootstrap_info = None  # (ip, port) if joining
is_connected = False
public_ip = requests.get("https://api.ipify.org").text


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


def start_app_server():
    global server_port

    if server_port < MIN_PORT or server_port > MAX_PORT:
        logging.error(f"Port must be between {MIN_PORT} and {MAX_PORT}")
        sys.exit(1)

    cmd = [
        "uvicorn",
        "src.app:app",
        "--host",
        "0.0.0.0",
        "--port",
        str(server_port),
    ]

    # Redirect output to devnull to keep console clean, or remove stdout/stderr args to see logs
    process = subprocess.Popen(
        cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    logging.info(
        f"[*] Started server process on port {server_port} (PID: {process.pid})"
    )
    sleep(5)  # Wait for uvicorn to start
    return process


def make_request(endpoint, **kwargs):
    global server_port
    try:
        server_url = f"http://127.0.0.1:{server_port}{endpoint}"
        resp = requests.get(server_url, params=kwargs, timeout=5)
        return resp.text
    except requests.exceptions.RequestException as e:
        return f"Request failed: {e}"


def cleanup():
    global server_process, is_connected

    if server_process is None:
        return

    logging.info("[*] Cleaning up server process...")
    server_process.terminate()
    try:
        server_process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        server_process.kill()
    finally:
        server_process = None
        is_connected = False


def signal_handler(signum, frame):
    logging.info("\n[*] Signal received, exiting...")
    cleanup()
    sys.exit(0)


def join_network():
    global server_process, is_connected, bootstrap_info, server_port

    if server_process is None:
        server_process = start_app_server()

    if bootstrap_info:
        # Join existing network
        b_ip, b_port = bootstrap_info
        logging.info(f"[*] Joining network via {b_ip}:{b_port}...")
        res = make_request(
            "/join",
            port=server_port,
            bootstrap_ip=b_ip,
            bootstrap_port=b_port,
        )
    else:
        # Create new network
        logging.info("[*] Creating new network...")
        res = make_request("/create", port=server_port)

    logging.info(f"[*] Network status: {res}")
    is_connected = True


def leave_network():
    global server_process, is_connected
    logging.info("[*] Leaving network (simulating churn)...")
    cleanup()
    is_connected = False


def perform_random_action():
    if not is_connected:
        return

    action = random.choice(["upload", "search", "download"])

    if action == "upload":
        file_path = random.choice(SAMPLE_FILES)
        course_id = random.choice(COURSES)
        tag = random.choice(TAGS)
        logging.info(f"[ACTION] Uploading {file_path} for {course_id} ({tag})")
        # Note: In a real scenario, file_path needs to exist.
        # Here we assume the server handles dummy paths or creates content.
        res = make_request(
            "/upload", file_path=file_path, course_id=course_id, tag=tag
        )
        logging.info(f"   -> {res}")

    elif action == "search":
        course_id = random.choice(COURSES)
        tag = random.choice(TAGS)
        logging.info(f"[ACTION] Searching for {course_id} ({tag})")
        res = make_request("/search", course_id=course_id, tag=tag)
        logging.info(f"   -> {res}")

    elif action == "download":
        filename = random.choice(SAMPLE_FILES)
        logging.info(f"[ACTION] Downloading {filename}")
        res = make_request("/download", filename=filename)
        logging.info(f"   -> {res}")


if __name__ == "__main__":
    atexit.register(cleanup)
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Parse Arguments
    if len(sys.argv) == 5:
        # Join Mode: python auto_client.py <bootstrap_ip> <bootstrap_port> <my_port> <location>
        bootstrap_ip = sys.argv[1]
        bootstrap_port = int(sys.argv[2])
        server_port = int(sys.argv[3])
        location = sys.argv[4]
        bootstrap_info = (bootstrap_ip, bootstrap_port)
    elif len(sys.argv) == 3:
        # Create Mode: python auto_client.py <my_port> <location>
        server_port = int(sys.argv[1])
        location = sys.argv[2]
        bootstrap_info = None
    else:
        print("Usage:")
        print("  Create: python auto_client.py <port> <location>")
        print(
            "  Join:   python auto_client.py <bootstrap_ip> <bootstrap_port> <port> <location>"
        )
        sys.exit(1)

    # Setup logging
    setup_logging(server_port, public_ip, location)

    # Initial Connection
    join_network()

    last_action_time = time.time()
    last_churn_time = time.time()

    # Timers
    ACTION_INTERVAL = 10
    CHURN_INTERVAL = 45  # Leave/Rejoin every 45 seconds
    REJOIN_DELAY = 45  # Wait 45 seconds before rejoining

    logging.info(
        f"[*] Auto-client started. Action every {ACTION_INTERVAL}s, Churn every {CHURN_INTERVAL}s."
    )

    while True:
        current_time = time.time()

        # Handle Churn (Leave/Rejoin)
        if current_time - last_churn_time > CHURN_INTERVAL:
            leave_network()
            sleep(REJOIN_DELAY)
            join_network()
            last_churn_time = time.time()
            last_action_time = (
                time.time()
            )  # Reset action timer so we don't act immediately
            continue

        # Handle Random Actions
        if is_connected and (
            current_time - last_action_time > ACTION_INTERVAL
        ):
            perform_random_action()
            last_action_time = time.time()

        sleep(1)
