import json
import os
import subprocess
import sys
import threading
from time import sleep

import requests
import uvicorn


def get_public_ip():
    public_ip_response = requests.get("https://api.ipify.org")
    if public_ip_response.status_code != 200:
        print("Failed to get public IP address")
        os._exit(1)
    return public_ip_response.text


def make_request(app_port, endpoint, **kwargs):
    url = f"http://127.0.0.1:{app_port}{endpoint}"
    response = requests.get(url, params=kwargs)
    if response.status_code != 200:
        return (
            response.status_code,
            f"Failed request to '{url}'\nkwargs: {kwargs}\n{response.text}",
        )

    # Some endpoints return JSON, others return plain strings.
    try:
        return response.status_code, response.json()
    except Exception:
        return response.status_code, response.text


def start_app_in_thread(app, app_port, log_level):
    config = uvicorn.Config(
        app, host="0.0.0.0", port=app_port, log_level=log_level, lifespan="off"
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    # Give the app some time to start
    sleep(2)

    return server, thread


def start_machine(
    machine,
    file_name,
    *args,
):
    ip = machine["ip"]
    commands = [
        f"cd p4-final-victoria-rafael-project4",
        f"source .venv/bin/activate",
        f"python -u -m src.exp.{file_name} {' '.join(map(str, args))}",
    ]
    cmd = f'ssh -o StrictHostKeyChecking=no {ip} "{" && ".join(commands)}"'
    result = subprocess.run(
        cmd, capture_output=True, text=True, shell=True, timeout=60
    )
    print(
        f"Starting machine: '{machine['ip']}' - '{file_name} {' '.join(map(str, args))}':",
    )

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            shell=True,
            timeout=180,
        )
        print("STDOUT:\n", result.stdout)
        print("STDERR:\n", result.stderr)

    except subprocess.TimeoutExpired as e:
        print("TIMEOUT reached.")
        if e.stdout:
            print("PARTIAL STDOUT:\n", e.stdout)
        if e.stderr:
            print("PARTIAL STDERR:\n", e.stderr)


def get_machines_from_file(machines_file):
    with open(machines_file, "r") as f:
        machines = json.load(f)
    return machines


def stop_app_in_thread(server, thread, timeout):
    server.should_exit = True
    server.force_exit = True
    thread.join(timeout=timeout)
