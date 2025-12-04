import os
from pathlib import Path

import requests
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse

from chord_adapter import NodeAdapter

app = FastAPI()
node = None

# Configuration
STORAGE_DIR = "storage"
os.makedirs(STORAGE_DIR, exist_ok=True)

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
    node.start()  # Creates network

    return f"Open Chord Node created at {ip}:{port}"


@app.get("/join")
def create_new_node(ip: str, port: int, contact_ip: str, contact_port: int):
    global node
    if port < MIN_PORT or port > MAX_PORT:
        return {"error": f"Port must be between {MIN_PORT} and {MAX_PORT}"}

    node = NodeAdapter(ip, port)
    node.start(contact_ip, contact_port)  # Joins network

    return f"Open Chord Node at {ip}:{port} joined via {contact_ip}:{contact_port}"


@app.get("/upload")
def upload_file(file_path: str, course_id: str = None, tag: str = None):
    global node
    if node is None:
        return {"error": "Node not initialized."}

    path_obj = Path(file_path)
    if not path_obj.exists():
        return {"error": "File not found locally"}

    filename = path_obj.name

    # 1. We store the file LOCALLY on this server (it's already on disk based on input,
    #    but usually in a real server we would accept a file upload via POST).
    #    For this simulation, we assume the file at 'file_path' is what we want to share.

    # 2. We allow the file to be downloaded from this server
    my_ip = node.ip
    my_server_port = node.dht_port + SERVER_PORT_OFFSET
    download_link = f"{my_ip}:{my_server_port}"

    # 3. Put the location in the DHT
    # Key = filename, Value = "IP:PORT"
    node.insert_data(filename, download_link)

    # 4. Handle course_id/tag metadata
    if course_id and tag:
        meta_key = f"{course_id}_{tag}"
        # We append the filename to this tag so we know which files belong to the tag
        # Note: Open Chord insert might overwrite. The manual says retrieval returns a SET.
        # This implies multiple values can exist for one key if implemented correctly,
        # or we might need to handle lists manually.
        # For simplicity, we just insert.
        node.insert_data(meta_key, filename)

    return {
        "message": "File indexed in Open Chord DHT",
        "key": filename,
        "stored_at": download_link,
    }


@app.get("/download")
def download_lookup(filename: str):
    """
    Looks up the file in the DHT, finds the server hosting it, and tells the user where to get it.
    """
    if node is None:
        return {"error": "Node not initialized"}

    # Ask DHT where the file is
    location = node.retrieve_data(filename)

    if not location or "Error" in location:
        return {"error": "File not found in DHT"}

    # location might look like "192.168.0.1:5000;" (semicolon from Java bridge)
    # We take the first one
    target = location.split(";")[0]

    return {
        "filename": filename,
        "found_at": target,
        "download_url": f"http://{target}/get_file?name={filename}",
    }


# Helper endpoint to serve files
@app.get("/get_file")
def serve_file(name: str):
    # In a real app, look in STORAGE_DIR
    # Here we search the current directory or the absolute path provided previously
    # Simplification: assume file is in current dir or STORAGE_DIR
    p = Path(name)
    if p.exists():
        return FileResponse(path=p)
    return {"error": "File not found on disk"}


# Endpoints from your original file that are no longer needed (store, append_key)
# can be removed or kept for legacy compatibility.
