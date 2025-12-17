import os
import sys
from time import sleep, time

from dotenv import load_dotenv

from src.exp.exp_helpers import (
    get_public_ip,
    make_request,
    start_app_in_thread,
    stop_app_in_thread,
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

try:
    status, body = make_request(app_port, "/create", port=app_port)
    if status != 200:
        os._exit(1)

    sleep(wait_time // 2)

    for i in range(total_keys):
        key = f"key_{i}"
        value = f"value_{i}"

        try:
            print(f"{time()}: Inserting ({key}, {value})")
            status, body = make_request(
                app_port, "/chord/insert", key=key, value=value
            )
            if status != 200:
                print(f"{time()}: Failed to insert ({key}, {value}): {body}")
            else:
                print(f"{time()}: Inserted ({key}, {value})")

        except Exception as e:
            print(f"{time()}: Error during insert for {key}: {e}")

    # sleep(wait_time // 3)

    for i in range(total_keys):
        key = f"key_{i}"

        try:
            status, body = make_request(
                app_port, "/chord/find_successor", key=key
            )
            if status != 200:
                print(f"{time()}: Failed to find successor for {key}: {body}")
            else:
                successor_info = body
                print(f"{time()}: Successor for {key}: {successor_info}")

            print(f"{time()}: Retrieving value for {key}")
            status, body = make_request(app_port, "/chord/retrieve", key=key)
            if status != 200:
                print(f"{time()}: Failed to retrieve value for {key}: {body}")
            else:
                if isinstance(body, dict):
                    retrieved_value = body.get("value")
                else:
                    retrieved_value = body
                print(f"{time()}: Retrieved for {key}: {retrieved_value}")

        except Exception as e:
            print(f"{time()}: Error during retrieve for {key}: {e}")

finally:
    stop_app_in_thread(_server, _thread, 5)
    os._exit(0)
