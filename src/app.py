import os
import socket
import threading
from pathlib import Path
from time import time

import requests
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from .adapter import ChordAdapter
from .data_store import DataStore
from .helpers import _require_env

load_dotenv()

APP_TIMEOUT_SECONDS = int(_require_env("APP_TIMEOUT_SECONDS"))
CHORD_IP_MODE = _require_env("CHORD_IP_MODE")
PUBLIC_IP_URL = _require_env("PUBLIC_IP_URL")
STORAGE_DIR = _require_env("STORAGE_DIR")
CHORD_PORT_OFFSET = int(_require_env("CHORD_PORT_OFFSET"))

print(f"App configured to self-destruct in {APP_TIMEOUT_SECONDS} seconds")
threading.Timer(APP_TIMEOUT_SECONDS, os.kill, args=[os.getpid(), 9]).start()

# Prefer explicit IP if set; otherwise derive it from CHORD_IP_MODE
chord_ip = os.getenv("CHORD_IP")
if chord_ip is None or chord_ip == "":
    if CHORD_IP_MODE == "local":
        chord_ip = "127.0.0.1"
    elif CHORD_IP_MODE == "public":
        chord_ip = requests.get(PUBLIC_IP_URL).text
    elif CHORD_IP_MODE in {"network", "hostname"}:
        chord_ip = socket.gethostbyname(socket.gethostname())
    else:
        raise RuntimeError(
            "Invalid CHORD_IP_MODE. Use one of: local, public, network, hostname"
        )


app = FastAPI()
chord = None
data_store = DataStore()
app_port = None

os.makedirs(STORAGE_DIR, exist_ok=True)


@app.get("/create")
def create_network(port: int):
    global chord
    global app_port

    app_port = port
    chord = ChordAdapter(chord_ip, app_port)
    result = chord.start()
    if result is None:
        raise HTTPException(
            status_code=500, detail="Failed to create Chord network"
        )

    return f"Open Chord Node created at {chord_ip}:{chord.chord_port}"


@app.get("/join")
def join_network(port: int, bootstrap_ip: str, bootstrap_port: int):
    global chord
    global app_port

    app_port = port
    chord = ChordAdapter(chord_ip, app_port)
    result = chord.start(bootstrap_ip, bootstrap_port)
    if result is None:
        raise HTTPException(
            status_code=500, detail="Failed to join Chord network"
        )

    return f"Open Chord Node at {chord_ip}:{app_port} joined via {bootstrap_ip}:{bootstrap_port}"


@app.get("/upload")
def upload_file(file_path: str, course_id: str = None, tag: str = None):
    global chord

    path_obj = Path(file_path)
    only_filename = path_obj.stem
    file_extension = path_obj.suffix
    meta_key = f"{course_id}_{tag}"

    for i in range(3):
        time_hash = int(time())
        replica_name = f"{meta_key}_{only_filename}_{time_hash}_replica_{i}{file_extension}"

        result = chord.insert_data(meta_key, replica_name)
        if result is None:
            raise HTTPException(
                status_code=500, detail="Failed to insert data into DHT"
            )

        storage_url = chord.find_successor(replica_name)
        if storage_url is None:
            raise HTTPException(
                status_code=500,
                detail="Failed to find node responsible for the file in DHT while uploading",
            )

        storage_url_parts = (
            storage_url.replace("ocsocket://", "").replace("/", "").split(":")
        )
        storage_url_ip = storage_url_parts[0]
        storage_url_port = storage_url_parts[1]
        storage_url_app_port = int(storage_url_port) - CHORD_PORT_OFFSET

        if storage_url_ip == chord_ip and app_port == storage_url_app_port:
            with open(file_path, "rb") as f:
                store_file(file=UploadFile(filename=replica_name, file=f))

        else:
            remote_storage_url = f"{storage_url_ip}:{storage_url_app_port}"
            with open(file_path, "rb") as f:
                response = requests.post(
                    f"http://{remote_storage_url}/store",
                    files={"file": (replica_name, f)},
                )
                if response.status_code != 200:
                    raise HTTPException(
                        status_code=500,
                        detail=f"Failed to store file on remote node: {response.text}",
                    )

    return (
        f"File {only_filename} uploaded and indexed in DHT with key {meta_key}"
    )


@app.post("/store")
def store_file(file: UploadFile = File(...)):
    """
    Stores the uploaded file in local storage and indexes it in the DHT.
    """
    global chord

    # TODO: allow more flexibility for STORAGE_DIR
    file_location = Path().cwd() / STORAGE_DIR / file.filename

    # Save file to disk
    with open(file_location, "wb") as f:
        f.write(file.file.read())

    # Index file in DHT
    data_store[file.filename] = str(file_location)

    return {"detail": f"File '{file.filename}' saved at '{file_location}'"}


@app.get("/download")
def download(filename: str):
    global chord
    storage_url = chord.find_successor(filename)
    if storage_url is None:
        raise HTTPException(
            status_code=500,
            detail="Failed to find node responsible for the file in DHT while downloading",
        )

    storage_url = storage_url.replace("ocsocket://", "")

    if not storage_url:
        raise HTTPException(status_code=404, detail="File not found in DHT")

    storage_url_parts = storage_url.replace("/", "").split(":")
    storage_url_ip = storage_url_parts[0]
    storage_url_port = storage_url_parts[1]
    storage_url_app_port = int(storage_url_port) - CHORD_PORT_OFFSET

    if storage_url_ip == chord_ip and app_port == storage_url_app_port:
        file_path = data_store[filename]
        if not file_path or not Path(file_path).exists():
            raise HTTPException(status_code=404, detail="File not found")

        filename = Path(filename)
        only_filename = filename.name
        file_extension = filename.suffix
        download_path = (
            Path().cwd()
            / STORAGE_DIR
            / f"downloaded_{only_filename}{file_extension}"
        )

        with open(file_path, "rb") as source_file:
            with open(download_path, "wb") as dest_file:
                dest_file.write(source_file.read())

    else:
        remote_storage_url = f"{storage_url_ip}:{storage_url_app_port}"
        response = requests.get(
            f"http://{remote_storage_url}/get_file", params={"name": filename}
        )
        if response.status_code != 200:
            raise HTTPException(
                status_code=404,
                detail=f"File could not be retrieved from storage node: {response.text}",
            )

        filename = Path(filename)
        only_filename = filename.name
        file_extension = filename.suffix
        file_path = (
            Path().cwd()
            / STORAGE_DIR
            / f"downloaded_{only_filename}{file_extension}"
        )

        with open(file_path, "wb") as f:
            f.write(response.content)

    return {"detail": f"File '{filename}' downloaded successfully"}


# Helper endpoint to serve files
@app.get("/get_file")
def get_file(name: str):
    print("my data store contents", data_store.store)
    file_path = data_store[name]
    if not file_path or not Path(file_path).exists():
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(path=file_path, filename=name)


@app.get("/search")
def search_file(course_id: str, tag: str):
    global chord

    meta_key = f"{course_id}_{tag}"
    all_values = chord.retrieve_data(meta_key)
    if all_values is None or len(all_values) == 0:
        raise HTTPException(
            status_code=404, detail="No files found for the given key"
        )

    all_values = all_values.strip("[]").split(", ")
    return all_values
