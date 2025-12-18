"""
FastAPI application for interacting with a Chord distributed hash table using the ChordAdapter.

This application provides endpoints to create and join a Chord network, as well as upload files to the network.
"""

import os
import socket
from pathlib import Path
from time import time

import requests
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from src.helpers import _require_env

from .adapter import ChordAdapter

# TODO: Should eventually use this if we ever polish the app more, that way
# newly connected nodes automatically share files they already have and
# so on... But those features are not implemented yet.
# from src.data_store import DataStore

# Environment variables
CHORD_IP_MODE = _require_env("CHORD_IP_MODE")
STORAGE_DIR = _require_env("STORAGE_DIR")
CHORD_PORT_OFFSET = int(_require_env("CHORD_PORT_OFFSET"))

# Global app state
app = FastAPI()
chord = None
# TODO: Use DataStore instead of simple dict
local_files = {}
app_port = None

# Decide what IP to use for the OpenChord nodes
if CHORD_IP_MODE == "local":
    chord_ip = "127.0.0.1"
elif CHORD_IP_MODE == "public":
    chord_ip = requests.get("https://api.ipify.org").text
elif CHORD_IP_MODE == "network":
    chord_ip = socket.gethostbyname(socket.gethostname())
else:
    raise Exception(
        "Invalid CHORD_IP_MODE. Use one of: local, public, network"
    )


@app.get("/create")
def create(port: int):
    """Create a new Chord network node on the specified port."""

    global chord
    global app_port

    app_port = port
    chord = ChordAdapter(chord_ip, app_port, CHORD_PORT_OFFSET)
    try:
        _ = chord.start()
    except Exception as e:
        print(
            f"Failed to create Chord network at '{chord_ip}:{chord.chord_port}'",
            e,
        )
        os._exit(1)

    return f"Chord network created at '{chord_ip}:{chord.chord_port}'"


@app.get("/join")
def join(port: int, bootstrap_ip: str, bootstrap_app_port: int):
    """
    Join an existing Chord network node using the specified bootstrap node.
    """

    global chord
    global app_port

    app_port = port
    chord = ChordAdapter(chord_ip, app_port, CHORD_PORT_OFFSET)
    try:
        _ = chord.start(bootstrap_ip, bootstrap_app_port)
    except Exception as e:
        print(
            f"Failed to join Chord network at '{chord_ip}:{app_port}' via '{bootstrap_ip}:{bootstrap_app_port}'",
            e,
        )
        os._exit(1)

    return f"Chord node created at '{chord_ip}:{app_port}' joining network via '{bootstrap_ip}:{bootstrap_app_port}'"


@app.get("/upload")
def upload(file_path: str, course_id: str = None, tag: str = None):
    """
    Upload a file to the Chord network and index it in the DHT.

    It will create three replicas of the file, insert them into the DHT with a key based on
    the course ID and tag, and store the file either locally or on a remote Chord node
    depending on the node responsible for the file.
    """

    global chord

    path_obj = Path(file_path)
    only_filename = path_obj.stem
    file_extension = path_obj.suffix
    meta_key = f"{course_id}_{tag}"

    for i in range(3):
        time_hash = int(time())
        replica_name = f"{meta_key}_{only_filename}_{time_hash}_replica_{i}{file_extension}"

        result = chord.insert(meta_key, replica_name)
        if result is None:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to insert data into DHT with key '{meta_key}' and replica name '{replica_name}'",
            )

        storage_url = chord.find_successor(replica_name)
        if storage_url is None:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to find Chord node responsible for the file in DHT while uploading replica '{replica_name}'",
            )

        storage_url_parts = (
            storage_url.replace("ocsocket://", "").replace("/", "").split(":")
        )
        storage_url_ip = storage_url_parts[0]
        storage_url_port = storage_url_parts[1]
        storage_url_app_port = int(storage_url_port) - CHORD_PORT_OFFSET

        if storage_url_ip == chord_ip and app_port == storage_url_app_port:
            with open(file_path, "rb") as f:
                store(file=UploadFile(filename=replica_name, file=f))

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
                        detail=f"Failed to store file on remote Chord node:\n{response.json()}",
                    )

    return f"File '{only_filename}' uploaded and indexed in DHT with key '{meta_key}'"


@app.post("/store")
def store(file: UploadFile = File(...)):
    """
    Stores the uploaded file in local storage and indexes it in the local_file dictionary

    This endpoint is only used internally by the upload endpoint. After the node responsible for
    a certain file replica is determined, upload sends that file to the respective node via this endpoint.
    Then, this node will store the file in its local system and also update the local_files dictionary to
    keep track of the file's path
    """

    global chord

    # TODO: allow more flexibility for STORAGE_DIR
    file_location = Path().cwd() / STORAGE_DIR / file.filename
    file_location.parent.mkdir(parents=True, exist_ok=True)
    # Save file to disk
    with open(file_location, "wb") as f:
        f.write(file.file.read())

    # Index file in DHT
    local_files[file.filename] = str(file_location)

    return f"File '{file.filename}' saved at '{file_location}'"


@app.get("/download")
def download(filename: str):
    """
    Downloads a file from the Chord network.

    This works by first finding the Chord node responsible for the file using the DHT. If the file is stored on the local node,
    it is read from local storage and saved to a download location. If the file is stored on a
    remote node, it is fetched via an HTTP request to the remote node's `/get_file` endpoint and then saved locally.
    """

    global chord
    storage_url = chord.find_successor(filename)
    if storage_url is None:
        raise HTTPException(
            status_code=500,
            detail="Failed to find node responsible for the file in DHT while downloading",
        )

    storage_url = storage_url.replace("ocsocket://", "")

    if not storage_url:
        raise HTTPException(
            status_code=404, detail=f"Failed to find file '{filename}' in DHT"
        )

    storage_url_parts = storage_url.replace("/", "").split(":")
    storage_url_ip = storage_url_parts[0]
    storage_url_port = storage_url_parts[1]
    storage_url_app_port = int(storage_url_port) - CHORD_PORT_OFFSET

    if storage_url_ip == chord_ip and app_port == storage_url_app_port:
        file_path = local_files.get(filename)
        if not file_path or not Path(file_path).exists():
            raise HTTPException(
                status_code=404,
                detail=f"Failed to find file locally when downloading with name '{filename}' and path '{file_path}'",
            )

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
                detail=f"Failed to download file from remote Chord node with key '{filename}' and URL '{remote_storage_url}':\n{response.json()}",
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

    return f"File '{filename}' downloaded successfully"


@app.get("/get_file")
def get_file(name: str):
    """
    Retrieves a file from the local storage of the node.

    This endpoint is only used internally by the download endpoint.
    """

    file_path = local_files.get(name)
    if not file_path or not Path(file_path).exists():
        raise HTTPException(
            status_code=404,
            detail=f"Failed to find file locally when getting file with name '{name}' and path '{file_path}'",
        )

    return FileResponse(path=file_path, filename=name)


@app.get("/search")
def search(course_id: str, tag: str):
    """
    Searches the Chord network for files associated with a specific course ID and tag.

    This is our implementation of querying the network for a specific file.
    Chord cannot query for an exact file name. Thus all files must be associated with at
    least a course and a specific tag. Then the user can query for this metadata, see all files
    associated with it, and then choose the appropriate file themselves.
    """

    global chord

    meta_key = f"{course_id}_{tag}"
    all_values = chord.retrieve(meta_key)
    all_values = all_values.strip("[]").split(", ")
    if all_values == [""]:
        raise HTTPException(
            status_code=404,
            detail=f"Failed to find any entries in DHT for key '{meta_key}'",
        )

    return all_values


# This endpoint provides direct access to Chord operations for debugging and testing purposes.
@app.get("/chord/{action}")
def chord_action(action: str, key: str = None, value: str = None):
    global chord

    if action == "insert":
        return chord.insert(key, value)
    elif action == "retrieve":
        return chord.retrieve(key)
    elif action == "remove":
        return chord.remove(key, value)
    elif action == "leave":
        return chord.leave()
    elif action == "find_successor":
        return chord.find_successor(key)

    raise HTTPException(
        status_code=400,
        detail=f"Invalid Chord action '{action}'",
    )


# This endpoint provides metadata stored by OpenChord regarding a specific node. This is for debugging only.
@app.get("/debug/{action}")
def debug_action(action: str):
    global chord

    if action == "entries":
        return chord._print_entries()
    elif action == "finger_table":
        return chord._print_finger_table()
    elif action == "successor_list":
        return chord._print_successor_list()
    elif action == "references":
        return chord._print_references()
    elif action == "predecessor":
        return chord._print_predecessor()

    raise HTTPException(
        status_code=400,
        detail=f"Invalid debug action '{action}'",
    )
