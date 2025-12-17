import sys
import threading
from time import sleep, time

import requests
import uvicorn
from dotenv import load_dotenv

load_dotenv()

from src.app import app

app_port = int(sys.argv[1])
wait_time = int(sys.argv[2])
log_level = sys.argv[3]
total_keys = int(sys.argv[4])

config = uvicorn.run(app, host="0.0.0.0", port=app_port, log_level=log_level)
server = uvicorn.Server(config)

thread = threading.Thread(target=server.run, daemon=True)
thread.start()

log_path = "logs/latency_exp.log"
log_file = open(log_path, "w")

sleep(wait_time)

insert_url = f"http://127.0.0.1:{app_port}/chord/insert"
for i in range(total_keys):
    key = f"key_{i}"
    value = f"value_{i}"

    try:
        log_file.write(f"{time()}: Inserting ({key}, {value})\n")
        insert_response = requests.get(
            insert_url, params={"key": key, "value": value}
        )
        insert_response.raise_for_status()
        log_file.write(f"{time()}: Inserted ({key}, {value})\n")

    except Exception as e:
        log_file.write(f"{time()}: Error during insert for {key}: {e}\n")

sleep(wait_time)

retrieve_url = f"http://127.0.0.1:{app_port}/chord/retrieve"
find_successor_url = f"http://127.0.0.1:{app_port}/chord/find_successor"
for i in range(total_keys):
    key = f"key_{i}"

    try:
        find_successor_response = requests.get(
            find_successor_url, params={"key": key}
        )
        find_successor_response.raise_for_status()
        successor_info = find_successor_response.text
        log_file.write(f"{time()}: Successor for {key}: {successor_info}\n")

        log_file.write(f"{time()}: Retrieving value for {key}\n")
        retrieve_response = requests.get(retrieve_url, params={"key": key})
        retrieve_response.raise_for_status()
        retrieved_value = retrieve_response.json().get("value")
        log_file.write(f"{time()}: Retrieved for {key}: {retrieved_value}\n")

    except Exception as e:
        log_file.write(f"{time()}: Error during retrieve for {key}: {e}\n")

log_file.close()
