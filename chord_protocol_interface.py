import os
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
        server_port = port + SERVER_PORT_OFFSET
        url = f"http://{ip}:{server_port}/append_key"
        data = {"key": key, "value": file_name}
        print("my data in upload_file:", data)
        try:
            resp = requests.get(url, params=data)
            resp.raise_for_status()

        except requests.RequestException as e:
            return {
                "error": f"Failed to store key-value pair at {ip}:{server_port}",
                "details": str(e),
            }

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
    global data_store
    if key in data_store:
        data_store[key].append(value)

    else:
        data_store[key] = [value]

    return {"message": f"Key {key} updated with appended value '{value}'."}


@app.get("/put_key")
def put_key(key: int, value: str):
    global data_store
    data_store[key] = value
    return {"message": f"Key {key} stored with value '{value}'."}


@app.post("/store")
def store_file(key: int, file: UploadFile = File(...)):
    file_path = os.path.join(STORAGE_DIR, f"stored_file_{key}")
    try:
        with open(file_path, "wb") as fh:
            fh.write(file.file.read())
    except IOError as e:
        return {"error": f"Failed to store file: {str(e)}"}

    return {"message": f"File stored as {file_path} with key {key}."}
