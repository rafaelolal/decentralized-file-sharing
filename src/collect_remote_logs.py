import json
import subprocess
import sys
import threading
from pathlib import Path

# Configuration
# Adjust this path to where you want to store logs locally
LOCAL_LOG_DESTINATION = Path("./remote_logs/")
# Adjust this path to the actual path on the remote VMs
REMOTE_LOG_DIR = "~/p4-final-victoria-rafael-project4/logs/"


def collect_log_from_server(server):
    ip = server["ip"]
    location = server["location"]

    print(f"Collecting logs from {location} ({ip})...")

    dest_path = LOCAL_LOG_DESTINATION
    dest_path.mkdir(parents=True, exist_ok=True)

    # Construct the SCP command
    # -r for recursive copy
    # -o StrictHostKeyChecking=no to avoid interactive prompts for new hosts
    cmd = f"scp -r -o StrictHostKeyChecking=no {ip}:{REMOTE_LOG_DIR}* {dest_path}"

    result = subprocess.run(cmd, capture_output=True, text=True, shell=True)

    if result.returncode == 0:
        print(f"Successfully collected logs from {ip}")

    else:
        print(f"Failed to collect logs from {ip}.")
        print(f"Stderr: {result.stderr}")


if __name__ == "__main__":
    # Ensure local destination exists
    LOCAL_LOG_DESTINATION.mkdir(parents=True, exist_ok=True)

    try:
        with open("global_servers.json", "r") as f:
            servers = json.load(f)
    except FileNotFoundError:
        print("Error: global_servers.json not found.")
        sys.exit(1)

    if not servers:
        print("No servers found to collect logs from.")
        sys.exit(0)

    threads = []
    for server in servers:
        t = threading.Thread(target=collect_log_from_server, args=(server,))
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    print("Log collection complete.")
