from fastapi import FastAPI

from chord_adapter import NodeAdapter
import os
import requests
from .data_store import DataStore

app = FastAPI()
node = None
data_store = DataStore()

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
    if node is None:
        return {"error": "Node not initialized. Please create or join a node first."}

    if course_id is not None and tag is not None:
        course_id_tag = f"{course_id}_{tag}"
        key = node.hash(course_id_tag)
        successor = node.search(key)

    key = node.hash(file_path)
    successor = node.search(key)

    if successor is None:
        return {"error": f"No successor found for file '{file_path}' with key {key}."}

    ip, port = successor
    server_port = port + SERVER_PORT_OFFSET
    # Validate file exists
    if not os.path.isfile(file_path):
        return {"error": f"File does not exist: {file_path}"}

    url = f"http://{ip}:{server_port}/store"
    try:
        with open(file_path, "rb") as fh:
            files = {"file": (os.path.basename(file_path), fh)}
            data = 
            resp = requests.post(url, files=files, data=data, timeout=10)
            resp.raise_for_status()
    except requests.RequestException as e:
        return {"error": f"Failed to send file to {ip}:{server_port}", "details": str(e)}

    return {
        "filename": file_path,
        "key": key,
        "successor_ip": successor[0],
        "successor_port": successor[1]
    }

@app.get("/put_key")
def put_key(key: int, value: str):
    global data_store
    data_store[key] = value
    return {"message": f"Key {key} stored with value '{value}'."}

@app.post("/store")
def store_file(key: int, file: bytes = None):
    if file is None:
        return {"error": "No file provided."}

    storage_dir = "storage"
    try:
        os.makedirs(storage_dir, exist_ok=True)
    except OSError as e:
        return {"error": f"Failed to create storage directory: {str(e)}"}

    filename = os.path.join(storage_dir, f"stored_file_{key}")
    try:
        with open(filename, "wb") as fh:
            fh.write(file)
    except IOError as e:
        return {"error": f"Failed to store file: {str(e)}"}

    return {"message": f"File stored as {filename} with key {key}."}