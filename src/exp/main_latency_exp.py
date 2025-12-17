import os
import sys
from time import sleep, time

from dotenv import load_dotenv

from src.exp.exp_helpers import (
    get_public_ip,
    make_request,
    start_app_in_thread,
)
from src.helpers import _require_env

load_dotenv()
print("CURRENT_ENV:", _require_env("CURRENT_ENV"))


from src.app import app

public_ip = get_public_ip()

app_port = int(sys.argv[1])
wait_time = int(sys.argv[2])
log_level = sys.argv[3]
total_keys = int(sys.argv[4])

_server, _thread = start_app_in_thread(app, app_port, log_level)

log_path = "logs/latency_exp.log"
log_file = open(log_path, "w")

status, body = make_request(app_port, "/create", port=app_port)
if status != 200:
    sys.exit(1)

sleep(wait_time // 3)

for i in range(total_keys):
    key = f"key_{i}"
    value = f"value_{i}"

    try:
        log_file.write(f"{time()}: Inserting ({key}, {value})\n")
        status, body = make_request(
            app_port, "/chord/insert", key=key, value=value
        )
        if status != 200:
            log_file.write(
                f"{time()}: Failed to insert ({key}, {value}): {body}\n"
            )
        else:
            log_file.write(f"{time()}: Inserted ({key}, {value})\n")

    except Exception as e:
        log_file.write(f"{time()}: Error during insert for {key}: {e}\n")

sleep(wait_time // 3)

for i in range(total_keys):
    key = f"key_{i}"

    try:
        status, body = make_request(app_port, "/chord/find_successor", key=key)
        if status != 200:
            log_file.write(
                f"{time()}: Failed to find successor for {key}: {body}\n"
            )
        else:
            successor_info = body
            log_file.write(
                f"{time()}: Successor for {key}: {successor_info}\n"
            )

        log_file.write(f"{time()}: Retrieving value for {key}\n")
        status, body = make_request(app_port, "/chord/retrieve", key=key)
        if status != 200:
            log_file.write(
                f"{time()}: Failed to retrieve value for {key}: {body}\n"
            )
        else:
            if isinstance(body, dict):
                retrieved_value = body.get("value")
            else:
                retrieved_value = body
            log_file.write(
                f"{time()}: Retrieved for {key}: {retrieved_value}\n"
            )

    except Exception as e:
        log_file.write(f"{time()}: Error during retrieve for {key}: {e}\n")

log_file.close()
_server.should_exit = True
