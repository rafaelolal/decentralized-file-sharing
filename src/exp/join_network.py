import os
import sys
from time import sleep

from dotenv import load_dotenv

from src.exp.exp_helpers import (
    get_public_ip,
    make_request,
    start_app_in_thread,
    stop_app_in_thread,
)

load_dotenv()

from src.app import app

public_ip = get_public_ip()

app_port = int(sys.argv[1])
bootstrap_ip = sys.argv[2]
bootstrap_app_port = int(sys.argv[3])
wait_time = int(sys.argv[4])
log_level = sys.argv[5]

_server, _thread = start_app_in_thread(app, app_port, log_level)

try:
    status, body = make_request(
        app_port,
        "/join",
        port=app_port,
        bootstrap_ip=bootstrap_ip,
        bootstrap_app_port=bootstrap_app_port,
    )

    if status != 200:
        print(
            f"Failed to join Chord network at {public_ip}:{app_port} via {bootstrap_ip}:{bootstrap_app_port}:\n{body}",
            file=sys.stderr,
        )
        os._exit(1)

    sleep(wait_time)

finally:
    stop_app_in_thread(_server, _thread, 5)
    os._exit(0)
