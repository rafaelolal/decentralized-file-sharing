import os
import subprocess
import sys
import threading
import time

import requests

# Configuration for where Open Chord is located
JAVA_BIN = "java"
# Assuming you compile OpenChordBridge and place it in the root
# You must adjust CLASSPATH to include open-chord jar, log4j, and the config dir
OC_DIR = os.getcwd()  # Or path to Open Chord folder
CLASSPATH = f"{OC_DIR}:{OC_DIR}/openchord_1.0.5.jar"
# Note: On Linux/Mac use ':' as separator, on Windows use ';'


class NodeAdapter:
    def __init__(self, ip, port):
        self.ip = ip
        self.dht_port = port  # Port for Chord P2P
        self.bridge_port = port + 1000  # Port for Java HTTP API
        self.process = None

    def start_java_process(self):
        cmd = [
            JAVA_BIN,
            "-cp",
            CLASSPATH,
            "OpenChordBridge",
            str(self.bridge_port),
        ]

        print(f"Starting Java Bridge: {' '.join(cmd)}")
        # Start Java in background
        self.process = subprocess.Popen(cmd)

        # Give Java a second to start up
        time.sleep(2)

    def start(self, contact_ip=None, contact_port=None):
        self.start_java_process()

        base_url = f"http://127.0.0.1:{self.bridge_port}"

        try:
            if not contact_ip and not contact_port:
                # Create
                print(f"Creating network on {self.ip}:{self.dht_port}")
                requests.get(
                    f"{base_url}/create",
                    params={"ip": self.ip, "port": self.dht_port},
                )
            else:
                # Join
                print(f"Joining network via {contact_ip}:{contact_port}")
                requests.get(
                    f"{base_url}/join",
                    params={
                        "ip": self.ip,
                        "port": self.dht_port,
                        "contact_ip": contact_ip,
                        "contact_port": contact_port,
                    },
                )
        except requests.exceptions.RequestException as e:
            print(f"Failed to communicate with Java Bridge: {e}")

    # Open Chord does not expose 'find_successor' easily via API.
    # Instead, we perform the storage action directly.
    # We will repurpose this to return None because we will handle storage logic
    # by trusting the DHT's internal routing, OR we store the IP of the file holder.
    def insert_data(self, key_str, value_str):
        base_url = f"http://127.0.0.1:{self.bridge_port}"
        requests.get(
            f"{base_url}/insert", params={"key": key_str, "value": value_str}
        )

    def retrieve_data(self, key_str):
        base_url = f"http://127.0.0.1:{self.bridge_port}"
        resp = requests.get(f"{base_url}/retrieve", params={"key": key_str})
        return resp.text

    def hash(self, key: str) -> str:
        # Open Chord handles hashing internally using StringKey.
        # We just return the string as the key identifier for the wrapper.
        return key
