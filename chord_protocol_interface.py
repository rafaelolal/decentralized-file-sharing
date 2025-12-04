import os
import sys
from pathlib import Path

import requests
from fastapi import FastAPI, File, UploadFile

from chord_adapter import NodeAdapter
from data_store import DataStore

app = FastAPI()
node = None
data_store = DataStore()

# Configuration
REPLICA_COUNT = 3
STORAGE_DIR = "storage"

# Application port range
SERVER_PORT_OFFSET = 1000
MIN_PORT = 49152
MAX_PORT = 65535 - SERVER_PORT_OFFSET


@app.get("/create")
def create_first_node(ip, port: int):
    if port < MIN_PORT or port > MAX_PORT:
        return {"error": f"Port must be between {MIN_PORT} and {MAX_PORT}"}

    global node
    node = NodeAdapter(ip, port)
    node.start()

    return f"Node created at {ip}:{port}"


@app.get("/join")
def create_new_node(ip: str, port: int, contact_ip: str, contact_port: int):
    if port < MIN_PORT or port > MAX_PORT:
        return {"error": f"Port must be between {MIN_PORT} and {MAX_PORT}"}

    node = NodeAdapter(ip, port)
    node.start(contact_ip, contact_port)

    return f"Node create at {ip}:{port} joined the ring via {contact_ip}:{contact_port}"


@app.get("/upload")
def upload_file(file_path: str, course_id: str = None, tag: str = None):
    global node
    print("my node in upload_file:", node)
    if node is None:
        return {
            "error": "Node not initialized. Please create or join a node first."
        }

    # Step 1: Store course_id and tag mapping if provided

    file_path = Path(file_path)
    file_name = file_path.name
    print("my file path:", file_path)
    if course_id is not None and tag is not None:
        course_id_tag = f"{course_id}_{tag}"
        key = node.hash(course_id_tag)
        successor = node.search(key)

        print("my successor in upload_file:", successor)

        if successor is None:
            return {
                "error": f"No successor found for course_id and tag with key {key}."
            }

        ip, port = successor
        print(
            "my ip and port in upload_file:",
            ip,
            type(ip),
            port,
            type(port),
            node.node.ip,
            type(node.node.ip),
            node.node.port,
            type(node.node.port),
        )
        if ip == node.node.ip and port == node.node.port:
            append_key(key, file_name)

        else:
            server_port = port + SERVER_PORT_OFFSET
            url = f"http://{ip}:{server_port}/append_key"
            data = {"key": key, "value": file_name}
            print("my data in upload_file:", data)
            try:
                resp = requests.get(url, params=data, timeout=10)
                resp.raise_for_status()
                print("my resp in upload_file:", resp.json())

            except requests.RequestException as e:
                print("my exception e in upload_file:", e)
                return {
                    "error": f"Failed to store key-value pair at {ip}:{server_port}",
                    "details": str(e),
                }

    ##########

    # Step 2 and 3
    # 2. Generate replicas and find successors
    # 3. Send file to successors

    for i in range(REPLICA_COUNT):
        print("my for replica i:", i)
        file_name = f"{file_path.stem}_replica{i}{file_path.suffix}"
        key = node.hash(file_name)
        successor = node.search(key)

        print("my successor in upload_file replica:", successor)
        if successor is None:
            return {
                "error": f"No successor found for file '{file_name}' with key {key}."
            }

        ip, port = successor
        server_port = port + SERVER_PORT_OFFSET
        # Validate file exists
        if not file_path.is_file():
            return {"error": f"File does not exist: {file_path}"}

        url = f"http://{ip}:{server_port}/store"
        try:
            with open(file_path, "rb") as fh:
                print("my file opened:", fh)

                if ip == node.node.ip and port == node.node.port:
                    store_file(key, fh)
                    continue

                resp = requests.post(
                    url,
                    data={"key": key},
                    files={
                        "file": (
                            file_path.name,
                            fh,
                            "application/octet-stream",
                        )
                    },
                    timeout=10,
                )
                resp.raise_for_status()

        except requests.RequestException as e:
            return {
                "error": f"Failed to send file {file_name} to {ip}:{server_port}",
                "details": str(e),
            }

    return {
        "filename": file_path,
        "key": key,
        "successor_ip": successor[0],
        "successor_port": successor[1],
    }


@app.get("/append_key")
def append_key(key: int, value: str):
    print("my key and value in append_key:", key, value)
    global data_store
    if key in data_store:
        data_store[key].append(value)

    else:
        data_store[key] = [value]

    print("my data_store in append_key:", data_store)
    print("my store store", data_store.store)

    return {"message": f"Key {key} updated with appended value '{value}'."}


@app.get("/put_key")
def put_key(key: int, value: str):
    global data_store
    data_store[key] = value
    return {"message": f"Key {key} stored with value '{value}'."}


@app.post("/store")
def store_file(key: int, file: UploadFile = File(...)):
    print("my storing file with key:", key)
    file_path = os.path.join(STORAGE_DIR, f"stored_file_{key}")
    try:
        with open(file_path, "wb") as fh:
            print("my file in store file", file)
            fh.write(file.read())
    except IOError as e:
        return {"error": f"Failed to store file: {str(e)}"}

    return {"message": f"File stored as {file_path} with key {key}."}
